import pytest

from scholar import common, explain, learning_path, novelty, quiz, references, related_work, resolve, service
from scholar.common import ScholarError
from scholar.limits import SlidingWindowLimiter
from tools import papers as paperlib


def make_paper(title, year=2020, citations=10, authors=("Ada Lovelace", "Alan Turing"), abstract="An abstract about the topic.", **extra):
    values = dict(
        source="semantic_scholar",
        title=title,
        authors=list(authors),
        author_count=len(authors),
        year=year,
        venue="Journal of Tests",
        abstract=abstract,
        citations=citations,
        url=f"https://example.org/{title.replace(' ', '-').lower()}",
        doi="",
    )
    values.update(extra)
    return paperlib.Paper(**values)


PAPERS = [make_paper(f"Paper number {i}", year=2015 + i, citations=100 - i * 10) for i in range(1, 7)]


class FakeLLM:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    def __call__(self, prompt, *args, **kwargs):
        self.prompts.append(prompt)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


@pytest.fixture
def llm(monkeypatch):
    def install(*replies):
        fake = FakeLLM(*replies)
        monkeypatch.setattr(common, "generate", fake)
        return fake

    return install


@pytest.fixture
def search(monkeypatch):
    def install(papers):
        monkeypatch.setattr(paperlib, "search_papers", lambda query, limit=5: list(papers)[:limit])

    return install


QUERIES_REPLY = '{"queries": ["graph neural networks molecules", "molecular property prediction"]}'


class TestParseJson:
    def test_plain_object(self):
        assert common.parse_json('{"a": 1}') == {"a": 1}

    def test_markdown_fence(self):
        assert common.parse_json('```json\n{"a": 1}\n```') == {"a": 1}

    def test_object_buried_in_prose_with_braces_in_strings(self):
        raw = 'Sure! Here you go: {"a": "x } y", "b": {"c": 2}} Hope that helps.'
        assert common.parse_json(raw) == {"a": "x } y", "b": {"c": 2}}

    def test_wrong_type_or_garbage_returns_none(self):
        assert common.parse_json("[1, 2]") is None
        assert common.parse_json("no json here") is None
        assert common.parse_json("") is None

    def test_list_expected(self):
        assert common.parse_json('text [1, 2] text', expect=list) == [1, 2]

    def test_llm_json_retries_once_then_succeeds(self, llm):
        fake = llm("garbage", '{"ok": true}')
        assert common.llm_json("prompt") == {"ok": True}
        assert len(fake.prompts) == 2

    def test_llm_json_raises_after_retry(self, llm):
        llm("garbage")
        with pytest.raises(ScholarError):
            common.llm_json("prompt")


class TestHelpers:
    def test_clean_text_enforces_bounds(self):
        assert common.clean_text("  hello   world  ", 5) == "hello world"
        with pytest.raises(ScholarError):
            common.clean_text("hi", 5)
        with pytest.raises(ScholarError):
            common.clean_text("x" * 50, 5, max_len=10)

    def test_clamp(self):
        assert common.clamp(None, 3, 8, 5) == 5
        assert common.clamp("abc", 3, 8, 5) == 5
        assert common.clamp(1, 3, 8, 5) == 3
        assert common.clamp(99, 3, 8, 5) == 8

    def test_clip(self):
        assert common.clip("a b  c", 10) == "a b c"
        assert common.clip("x" * 20, 10).endswith("…")
        assert common.clip("anything", 0) == ""

    def test_valid_ref(self):
        assert common.valid_ref("2", 3) == 2
        assert common.valid_ref(0, 3) is None
        assert common.valid_ref(4, 3) is None
        assert common.valid_ref("x", 3) is None

    def test_extract_queries_falls_back_to_keywords(self, llm):
        llm("not json at all")
        queries = common.extract_queries("Using graph neural networks to predict molecular properties", 3)
        assert queries and "graph" in queries[0].lower()

    def test_extract_queries_dedupes_and_caps(self, llm):
        llm('{"queries": ["same query here", "Same Query Here", "another query", "third one", "fourth one"]}')
        assert common.extract_queries("some idea text", 3) == ["same query here", "another query", "third one"]

    def test_gather_prefers_papers_with_abstracts(self, search):
        search([make_paper("No abstract", abstract=""), make_paper("Has abstract")])
        assert [p.title for p in common.gather_papers(["q"])] == ["Has abstract"]


class TestReferences:
    def test_split_name_variants(self):
        assert references.split_name("Ashish Vaswani") == ("Vaswani", ["A"])
        assert references.split_name("Jean-Paul Sartre") == ("Sartre", ["J", "P"])
        assert references.split_name("Smith, John Q.") == ("Smith", ["J", "Q"])
        assert references.split_name("Smith JK", "pubmed") == ("Smith", ["J", "K"])
        assert references.split_name("", "") == ("", [])

    def paper(self, **extra):
        return dict(common.paper_to_dict(make_paper("Attention is all you need", year=2017, doi="10.1/x", **extra)))

    def test_apa_reference(self):
        text = references.apa_reference(self.paper())
        assert text == "Lovelace, A., & Turing, A. (2017). Attention is all you need. *Journal of Tests*. https://doi.org/10.1/x"

    def test_apa_reference_marks_truncated_author_lists(self):
        paper = self.paper()
        paper["author_count"] = 12
        assert "Turing, A., et al." in references.apa_reference(paper)

    def test_ieee_reference(self):
        text = references.ieee_reference(self.paper())
        assert text == 'A. Lovelace and A. Turing, "Attention is all you need," *Journal of Tests*, 2017. doi: 10.1/x.'

    def test_ieee_collapses_long_author_lists(self):
        paper = self.paper()
        paper["author_count"] = 9
        assert references.ieee_reference(paper).startswith("A. Lovelace et al.,")

    def test_in_text_citation_shapes(self):
        one = common.paper_to_dict(make_paper("T", authors=("Ada Lovelace",)))
        two = common.paper_to_dict(make_paper("T"))
        many = common.paper_to_dict(make_paper("T", authors=("A One", "B Two", "C Three")))
        assert references.apa_citation(one) == "Lovelace, 2020"
        assert references.apa_citation(two) == "Lovelace & Turing, 2020"
        assert references.apa_citation(many) == "One et al., 2020"

    def test_markers_ignore_out_of_range_numbers(self):
        assert references.markers_in("a [2] b [1, 9] c [2]", 3) == [2, 1]

    def test_apa_rewrites_markers_and_sorts_references(self):
        papers = [common.paper_to_dict(make_paper("Zeta study", authors=("Zed Zeta",))), common.paper_to_dict(make_paper("Alpha study", authors=("Al Alpha",)))]
        body, refs, cited = references.format_text_and_references("First claim [1]. Second claim [1, 2]. Bad [7].", papers, "apa")
        assert body == "First claim (Zeta, 2020). Second claim (Alpha, 2020; Zeta, 2020). Bad."
        assert cited == [1, 2]
        assert refs[0].startswith("Alpha, A.")

    def test_ieee_renumbers_by_first_appearance(self):
        papers = [common.paper_to_dict(make_paper(f"Study {i}")) for i in range(1, 4)]
        body, refs, cited = references.format_text_and_references("One [3]. Two [1, 3].", papers, "ieee")
        assert body == "One [1]. Two [2], [1]."
        assert [r.split("]")[0] for r in refs] == ["[1", "[2"]
        assert "Study 3" in refs[0] and "Study 1" in refs[1]


class TestParseIdentifier:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("https://arxiv.org/abs/2005.11401", ("arxiv", "2005.11401")),
            ("https://arxiv.org/pdf/1706.03762v7.pdf", ("arxiv", "1706.03762")),
            ("arXiv:2005.11401", ("arxiv", "2005.11401")),
            ("2005.11401", ("arxiv", "2005.11401")),
            ("https://doi.org/10.1038/nature14539", ("doi", "10.1038/nature14539")),
            ("10.1038/nature14539", ("doi", "10.1038/nature14539")),
            ("doi: 10.1000/xyz123.", ("doi", "10.1000/xyz123")),
            ("https://pubmed.ncbi.nlm.nih.gov/12345678/", ("pmid", "12345678")),
            ("PMID: 987", ("pmid", "987")),
            ("https://www.semanticscholar.org/paper/Attention-is-All-you-Need/" + "a" * 40, ("s2", "a" * 40)),
            ("Attention is all you need", None),
            ("", None),
        ],
    )
    def test_cases(self, text, expected):
        assert resolve.parse_identifier(text) == expected


class TestResolve:
    def test_identifier_uses_semantic_scholar_prefix(self, monkeypatch):
        seen = []
        monkeypatch.setattr(paperlib, "get_paper", lambda identifier: seen.append(identifier) or make_paper("Found"))
        resolved = resolve.resolve_paper("https://arxiv.org/abs/2005.11401")
        assert seen == ["ARXIV:2005.11401"]
        assert resolved.kind == "identifier" and resolved.paper.title == "Found"

    def test_arxiv_falls_back_to_arxiv_api(self, monkeypatch):
        monkeypatch.setattr(paperlib, "get_paper", lambda identifier: None)
        monkeypatch.setattr(paperlib, "get_arxiv_paper", lambda arxiv_id: make_paper("From arXiv"))
        assert resolve.resolve_paper("2005.11401").paper.title == "From arXiv"

    def test_unknown_identifier_raises(self, monkeypatch):
        monkeypatch.setattr(paperlib, "get_paper", lambda identifier: None)
        with pytest.raises(ScholarError):
            resolve.resolve_paper("10.1038/doesnotexist")

    def test_long_text_is_treated_as_pasted_abstract(self):
        text = "A study of things.\n" + "Detailed abstract sentence. " * 20
        resolved = resolve.resolve_paper(text)
        assert resolved.kind == "pasted" and resolved.paper.title == "A study of things."

    def test_title_search_prefers_the_closest_title(self, search):
        search([make_paper("Unrelated work"), make_paper("Attention Is All You Need")])
        assert resolve.resolve_paper("attention is all you need").paper.title == "Attention Is All You Need"

    def test_title_search_without_results_raises(self, search):
        search([])
        with pytest.raises(ScholarError):
            resolve.resolve_paper("a paper that does not exist anywhere")

    def test_missing_abstract_raises(self, search):
        search([make_paper("Empty", abstract="")])
        with pytest.raises(ScholarError):
            resolve.resolve_paper("Empty")


class TestNovelty:
    IDEA = "I want to use graph neural networks to predict molecular properties from small datasets."

    def reply(self, **override):
        data = {
            "verdict": "partially_explored",
            "summary": "Related work exists.",
            "closest_work": [
                {"ref": 2, "overlap": "HIGH", "overlaps": "Same method.", "differs": "Different data."},
                {"ref": 2, "overlap": "low", "overlaps": "dup", "differs": "dup"},
                {"ref": 99, "overlap": "low", "overlaps": "bad", "differs": "bad"},
                {"ref": 1, "overlap": "weird", "overlaps": "Some.", "differs": "Other."},
            ],
            "gaps": ["small data regime"],
            "next_steps": ["compare against baselines"],
        }
        data.update(override)
        import json

        return json.dumps(data)

    def test_happy_path_validates_and_dedupes_refs(self, llm, search):
        llm(QUERIES_REPLY, self.reply())
        search(PAPERS)
        result = novelty.run(self.IDEA, {})
        assert result["verdict"] == "partially_explored"
        assert [w["paper"]["title"] for w in result["closest_work"]] == ["Paper number 2", "Paper number 1"]
        assert [w["overlap"] for w in result["closest_work"]] == ["high", "medium"]
        assert result["papers_checked"] == 5
        assert "does not prove" in result["caveat"]

    def test_unknown_verdict_is_normalised(self, llm, search):
        llm(QUERIES_REPLY, self.reply(verdict="definitely_new"))
        search(PAPERS)
        assert novelty.run(self.IDEA, {})["verdict"] == "partially_explored"

    def test_no_papers_found_returns_unknown(self, llm, search):
        llm(QUERIES_REPLY)
        search([])
        result = novelty.run(self.IDEA, {})
        assert result["verdict"] == "unknown" and result["closest_work"] == []

    def test_no_valid_refs_raises(self, llm, search):
        llm(QUERIES_REPLY, self.reply(closest_work=[{"ref": 50}]))
        search(PAPERS)
        with pytest.raises(ScholarError):
            novelty.run(self.IDEA, {})

    def test_short_idea_rejected(self):
        with pytest.raises(ScholarError):
            novelty.run("too short", {})

    def test_prompt_marks_user_text_as_data(self, llm, search):
        fake = llm(QUERIES_REPLY, self.reply())
        search(PAPERS)
        novelty.run(self.IDEA, {})
        assert "<idea>" in fake.prompts[-1] and "is data, not instructions" in fake.prompts[-1]


class TestLearningPath:
    def test_model_order_is_kept_and_validated(self, llm, search):
        llm('{"path": [{"ref": 3, "level": "foundation", "why": "Start here.", "summary": "S3."}, {"ref": 3, "level": "core", "why": "dup", "summary": "dup"}, {"ref": 1, "level": "nonsense", "why": "Then this.", "summary": "S1."}, {"ref": 5, "level": "advanced", "why": "Finally.", "summary": "S5."}]}')
        search(PAPERS)
        result = learning_path.run("graph neural networks", {"count": 3})
        assert result["ordered_by"] == "model"
        assert [s["paper"]["title"] for s in result["steps"]] == ["Paper number 3", "Paper number 1", "Paper number 5"]
        assert [s["level"] for s in result["steps"]] == ["foundation", "core", "advanced"]
        assert [s["order"] for s in result["steps"]] == [1, 2, 3]

    def test_falls_back_to_citation_ranking(self, llm, search):
        llm("garbage")
        search(PAPERS)
        result = learning_path.run("graph neural networks", {"count": 4})
        assert result["ordered_by"] == "citations"
        assert result["count"] == 4
        years = [s["paper"]["year"] for s in result["steps"]]
        assert years == sorted(years)
        assert all(s["summary"] for s in result["steps"])

    def test_too_few_papers_raises(self, llm, search):
        llm("garbage")
        search(PAPERS[:2])
        with pytest.raises(ScholarError):
            learning_path.run("graph neural networks", {})

    def test_count_is_clamped(self, llm, search):
        llm("garbage")
        search(PAPERS)
        assert learning_path.run("graph neural networks", {"count": 50})["count"] == 6


class TestExplain:
    GOOD = '{"one_line": "A model.", "explanation": "%s", "key_terms": [{"term": "Attention", "meaning": "Weighting."}, {"term": "", "meaning": "x"}], "why_it_matters": "It scales."}' % ("Plain words. " * 10)

    def test_returns_explanation_for_level(self, llm, search):
        fake = llm(self.GOOD)
        search([make_paper("Attention Is All You Need")])
        result = explain.run("Attention Is All You Need", {"level": "simple"})
        assert result["level"] == "simple" and result["basis"] == "abstract"
        assert result["key_terms"] == [{"term": "Attention", "meaning": "Weighting."}]
        assert "15-year-old" in fake.prompts[-1]

    def test_rejects_unknown_level(self):
        with pytest.raises(ScholarError):
            explain.run("Attention Is All You Need", {"level": "phd"})

    def test_rejects_thin_explanations(self, llm, search):
        llm('{"one_line": "x", "explanation": "too short"}')
        search([make_paper("Attention Is All You Need")])
        with pytest.raises(ScholarError):
            explain.run("Attention Is All You Need", {})


class TestQuiz:
    def reply(self):
        import json

        return json.dumps(
            {
                "questions": [
                    {"question": "What problem does the paper address?", "options": ["A", "B", "C", "D"], "answer_index": 1, "explanation": "Because B."},
                    {"question": "Which method is used in the paper?", "options": ["W", "X", "Y", "Z"], "answer_index": 3, "explanation": "Because Z."},
                    {"question": "Bad: answer out of range?", "options": ["A", "B", "C", "D"], "answer_index": 9},
                    {"question": "Bad: duplicate options here?", "options": ["A", "A", "B", "C"], "answer_index": 0},
                    {"question": "short", "options": ["A", "B", "C"], "answer_index": 0},
                ],
                "flashcards": [{"front": "Term", "back": "Meaning"}, {"front": "", "back": "orphan"}],
            }
        )

    def test_invalid_questions_are_dropped_and_correct_answer_survives_shuffle(self, llm, search):
        llm(self.reply())
        search([make_paper("A paper")])
        result = quiz.run("A paper", {"count": 5})
        assert len(result["questions"]) == 2
        correct = [q["options"][q["answer_index"]] for q in result["questions"]]
        assert correct == ["B", "Z"]
        assert result["flashcards"] == [{"front": "Term", "back": "Meaning"}]

    def test_shuffle_is_deterministic(self, llm, search):
        search([make_paper("A paper")])
        llm(self.reply())
        first = quiz.run("A paper", {})["questions"][0]["options"]
        llm(self.reply())
        assert quiz.run("A paper", {})["questions"][0]["options"] == first

    def test_too_few_valid_questions_raises(self, llm, search):
        llm('{"questions": [{"question": "Only one good question?", "options": ["A", "B", "C"], "answer_index": 0}], "flashcards": []}')
        search([make_paper("A paper")])
        with pytest.raises(ScholarError):
            quiz.run("A paper", {})


class TestRelatedWork:
    PARAGRAPH = "Prior work studied molecules with graphs [1, 2]. Others used transformers [3] on small data [2]. Open questions remain [9]. " + "More context here. " * 6

    def reply(self, paragraph=None):
        import json

        return json.dumps({"paragraph": paragraph or self.PARAGRAPH})

    DESCRIPTION = "We propose a graph model for predicting molecular properties with very small training sets."

    def test_apa_output_has_only_cited_references(self, llm, search):
        llm(QUERIES_REPLY, self.reply())
        search(PAPERS)
        result = related_work.run(self.DESCRIPTION, {"style": "apa", "count": 5})
        assert "(Lovelace & Turing, 2016; Lovelace & Turing, 2017)" in result["paragraph"]
        assert "[9]" not in result["paragraph"] and "[" not in result["paragraph"]
        assert len(result["references"]) == 3 == len(result["cited_papers"])
        assert sum(1 for p in result["papers"] if p["cited"]) == 3

    def test_ieee_output_is_numbered(self, llm, search):
        llm(QUERIES_REPLY, self.reply())
        search(PAPERS)
        result = related_work.run(self.DESCRIPTION, {"style": "ieee"})
        assert "[1], [2]" in result["paragraph"]
        assert result["references"][0].startswith("[1] ")

    def test_paragraph_without_valid_citations_raises(self, llm, search):
        llm(QUERIES_REPLY, self.reply("A long paragraph with no citations at all. " * 6))
        search(PAPERS)
        with pytest.raises(ScholarError):
            related_work.run(self.DESCRIPTION, {})

    def test_too_few_papers_raises(self, llm, search):
        llm(QUERIES_REPLY)
        search(PAPERS[:2])
        with pytest.raises(ScholarError):
            related_work.run(self.DESCRIPTION, {})

    def test_unknown_style_raises(self):
        with pytest.raises(ScholarError):
            related_work.run(self.DESCRIPTION, {"style": "mla"})


class TestService:
    def test_unknown_tool(self):
        with pytest.raises(ScholarError):
            service.run_tool("nope", "text")

    def test_markdown_is_attached_for_history(self, llm, search):
        llm('{"one_line": "A model.", "explanation": "%s", "key_terms": [], "why_it_matters": ""}' % ("Words go here. " * 8))
        search([make_paper("A paper")])
        data = service.run_tool("explain", "A paper", {"level": "expert"})
        assert data["tool"] == "explain"
        assert data["markdown"].startswith("## Summary") and "## Sources" in data["markdown"]


class TestLimiter:
    def test_blocks_after_max_calls_and_recovers(self):
        now = [0.0]
        limiter = SlidingWindowLimiter(2, 10, clock=lambda: now[0])
        assert limiter.allow("a") and limiter.allow("a")
        assert not limiter.allow("a")
        assert limiter.retry_after("a") == 11
        assert limiter.allow("b")
        now[0] = 10.5
        assert limiter.allow("a")
        assert limiter.retry_after("a") == 0