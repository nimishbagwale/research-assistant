import pytest

from tools import papers

S2_URL = papers.S2_URL
OPENALEX_URL = papers.OPENALEX_URL
ARXIV_URL = papers.ARXIV_URL
PUBMED_SEARCH_URL = papers.PUBMED_SEARCH_URL
PUBMED_FETCH_URL = papers.PUBMED_FETCH_URL

S2_PAYLOAD = {
    "data": [
        {
            "paperId": "abc",
            "title": "Attention Is All You Need",
            "year": 2017,
            "venue": "NeurIPS",
            "abstract": "The dominant sequence transduction models are based on recurrent networks.",
            "citationCount": 100000,
            "openAccessPdf": {"url": "https://arxiv.org/pdf/1706.03762"},
            "externalIds": {"DOI": "10.5555/3295222.3295349", "ArXiv": "1706.03762"},
            "url": "https://www.semanticscholar.org/paper/abc",
            "authors": [{"name": "Ashish Vaswani"}, {"name": "Noam Shazeer"}],
            "tldr": {"text": "A model built only on attention."},
        }
    ]
}

OPENALEX_PAYLOAD = {
    "results": [
        {
            "id": "https://openalex.org/W1",
            "doi": "https://doi.org/10.1000/xyz",
            "title": "Retrieval Augmented Generation Survey",
            "publication_year": 2024,
            "cited_by_count": 42,
            "abstract_inverted_index": {"Retrieval": [0], "helps": [1], "models": [2], "answer": [3]},
            "best_oa_location": {"pdf_url": "https://example.org/rag.pdf"},
            "primary_location": {"source": {"display_name": "Journal of Testing"}},
            "authorships": [{"author": {"display_name": "Ana Silva"}}],
        }
    ]
}

ARXIV_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/1706.03762v7</id>
    <published>2017-06-12T17:57:34Z</published>
    <title>Attention Is All You
      Need</title>
    <summary>The dominant sequence transduction models.</summary>
    <author><name>Ashish Vaswani</name></author>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2005.11401v4</id>
    <published>2020-05-22T00:00:00Z</published>
    <title>Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks</title>
    <summary>Large pre-trained language models store knowledge.</summary>
    <author><name>Patrick Lewis</name></author>
  </entry>
</feed>"""


PUBMED_XML = """<?xml version="1.0"?>
<PubmedArticleSet>
  <PubmedArticle>
    <MedlineCitation>
      <PMID Version="1">12345</PMID>
      <Article>
        <Journal>
          <JournalIssue><PubDate><Year>2022</Year></PubDate></JournalIssue>
          <Title>Cell Metabolism</Title>
        </Journal>
        <ArticleTitle>Metabolic effects of <i>intermittent</i> fasting</ArticleTitle>
        <Abstract>
          <AbstractText Label="BACKGROUND">Fasting changes metabolism.</AbstractText>
          <AbstractText Label="RESULTS">Insulin sensitivity improved.</AbstractText>
        </Abstract>
        <AuthorList>
          <Author><LastName>Smith</LastName><Initials>J</Initials></Author>
          <Author><LastName>Lee</LastName><Initials>K</Initials></Author>
        </AuthorList>
      </Article>
    </MedlineCitation>
    <PubmedData>
      <ArticleIdList>
        <ArticleId IdType="pubmed">12345</ArticleId>
        <ArticleId IdType="doi">10.1000/fast</ArticleId>
      </ArticleIdList>
    </PubmedData>
  </PubmedArticle>
  <PubmedBookArticle><BookDocument><PMID>999</PMID></BookDocument></PubmedBookArticle>
</PubmedArticleSet>"""

PUBMED_SEARCH_PAYLOAD = {"esearchresult": {"idlist": ["12345"]}}


class FakeResponse:
    def __init__(self, status=200, payload=None, text="", headers=None):
        self.status_code = status
        self._payload = payload if payload is not None else {}
        self.text = text
        self.headers = headers or {}

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    papers._cache.clear()
    monkeypatch.setattr(papers.time, "sleep", lambda seconds: None)
    for throttle in (papers._S2_THROTTLE, papers._OPENALEX_THROTTLE, papers._ARXIV_THROTTLE, papers._PUBMED_THROTTLE):
        monkeypatch.setattr(throttle, "interval", 0)
        monkeypatch.setattr(throttle, "_next_slot", 0.0)
    for name in ("SEMANTIC_SCHOLAR", "OPEN_ALEX_KEY", "NCBI_API_KEY", "PAPER_SEARCH"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def fake_http(monkeypatch):
    calls = []
    routes = {}

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append({"url": url, "params": params, "headers": headers})
        handler = routes.get(url)
        if handler is None:
            return FakeResponse(404)
        return handler.pop(0) if isinstance(handler, list) else handler

    monkeypatch.setattr(papers.requests, "get", fake_get)
    return routes, calls


def calls_to(calls, url):
    return [c for c in calls if c["url"] == url]


def test_semantic_scholar_results_are_parsed(fake_http):
    routes, _ = fake_http
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    result = papers.search_papers("attention transformer", limit=1)
    assert len(result) == 1
    paper = result[0]
    assert paper.title == "Attention Is All You Need"
    assert paper.pdf_url == "https://arxiv.org/pdf/1706.03762"
    assert paper.doi == "10.5555/3295222.3295349"
    assert paper.authors == ["Ashish Vaswani", "Noam Shazeer"]
    assert paper.tldr.startswith("A model")


def test_semantic_scholar_key_is_sent_as_header(fake_http, monkeypatch):
    routes, calls = fake_http
    monkeypatch.setenv("SEMANTIC_SCHOLAR", '"secret-key"')
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    papers.search_papers("attention", limit=1)
    assert calls[0]["headers"]["x-api-key"] == "secret-key"


def test_requests_work_without_a_key(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    papers.search_papers("attention", limit=1)
    assert "x-api-key" not in calls[0]["headers"]


def test_retries_on_rate_limit_then_succeeds(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = [FakeResponse(429), FakeResponse(payload=S2_PAYLOAD)]
    result = papers.search_papers("attention", limit=1)
    assert len(result) == 1
    assert len(calls_to(calls, S2_URL)) == 2


def test_request_gives_up_after_max_attempts(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(503)
    response = papers._request(S2_URL, {}, papers._S2_THROTTLE)
    assert response is None
    assert len(calls) == papers.MAX_ATTEMPTS


def test_non_retryable_error_is_not_retried(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(400)
    assert papers._request(S2_URL, {}, papers._S2_THROTTLE) is None
    assert len(calls) == 1


def test_openalex_is_skipped_without_a_key(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(payload={"data": []})
    routes[ARXIV_URL] = FakeResponse(text="<feed xmlns='http://www.w3.org/2005/Atom'/>")
    papers.search_papers("retrieval augmented generation", limit=3)
    assert calls_to(calls, OPENALEX_URL) == []


def test_openalex_fallback_rebuilds_abstract_and_uses_bearer_key(fake_http, monkeypatch):
    routes, calls = fake_http
    monkeypatch.setenv("OPEN_ALEX_KEY", "oa-key")
    routes[S2_URL] = FakeResponse(payload={"data": []})
    routes[OPENALEX_URL] = FakeResponse(payload=OPENALEX_PAYLOAD)
    routes[ARXIV_URL] = FakeResponse(text="<feed xmlns='http://www.w3.org/2005/Atom'/>")
    result = papers.search_papers("retrieval augmented generation", limit=3)
    assert result[0].abstract == "Retrieval helps models answer"
    assert result[0].doi == "10.1000/xyz"
    assert result[0].pdf_url == "https://example.org/rag.pdf"
    assert calls_to(calls, OPENALEX_URL)[0]["headers"]["Authorization"] == "Bearer oa-key"


def test_arxiv_entries_are_parsed(fake_http):
    routes, _ = fake_http
    routes[S2_URL] = FakeResponse(503)
    routes[ARXIV_URL] = FakeResponse(text=ARXIV_XML)
    result = papers.search_papers("attention transformer", limit=5)
    assert [p.title for p in result][0] == "Attention Is All You Need"
    assert result[0].pdf_url == "https://arxiv.org/pdf/1706.03762v7"
    assert result[0].year == 2017
    assert result[1].arxiv_id == "2005.11401v4"


def test_duplicates_across_sources_are_merged(fake_http):
    routes, _ = fake_http
    s2_only_title = {"data": [dict(S2_PAYLOAD["data"][0], openAccessPdf=None, externalIds={"ArXiv": "1706.03762"})]}
    routes[S2_URL] = FakeResponse(payload=s2_only_title)
    routes[ARXIV_URL] = FakeResponse(text=ARXIV_XML)
    result = papers.search_papers("attention transformer", limit=5)
    titles = [p.title for p in result]
    assert titles.count("Attention Is All You Need") == 1
    assert len(result) == 2
    assert result[0].pdf_url


def test_repeat_queries_are_served_from_cache(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    first = papers.search_papers("attention", limit=1)
    second = papers.search_papers("  Attention ", limit=1)
    assert [p.title for p in first] == [p.title for p in second]
    assert len(calls_to(calls, S2_URL)) == 1


def test_failed_searches_are_not_cached(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = [FakeResponse(400), FakeResponse(payload=S2_PAYLOAD)]
    routes[ARXIV_URL] = FakeResponse(503)
    assert papers.search_papers("attention", limit=1) == []
    assert len(papers.search_papers("attention", limit=1)) == 1


def test_disabled_by_environment_makes_no_requests(fake_http, monkeypatch):
    _, calls = fake_http
    monkeypatch.setenv("PAPER_SEARCH", "false")
    assert papers.search_papers("attention") == []
    assert calls == []


def test_formatted_output_contains_the_fields_the_agent_needs(fake_http):
    routes, _ = fake_http
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    text = papers.search_papers_text("attention", limit=1)
    assert "Title: Attention Is All You Need" in text
    assert "URL: https://www.semanticscholar.org/paper/abc" in text
    assert "PDF: https://arxiv.org/pdf/1706.03762" in text
    assert "100000 citations" in text


@pytest.mark.parametrize(
    "text,expected",
    [
        ("find recent papers on retrieval augmented generation", True),
        ("state of the art in image segmentation", True),
        ("summarise the arXiv preprint on diffusion models", True),
        ("best stocks to invest in and their growth factors", False),
        ("research assistant for travel plans", False),
        ("", False),
    ],
)
def test_academic_query_detection(text, expected):
    assert papers.is_academic_query(text) is expected


def test_throttle_spaces_requests_apart(monkeypatch):
    slept = []
    monkeypatch.setattr(papers.time, "sleep", slept.append)
    throttle = papers.Throttle(1.0)
    throttle.wait()
    throttle.wait()
    throttle.wait()
    assert len(slept) == 2
    assert slept[0] == pytest.approx(1.0, abs=0.2)
    assert slept[1] == pytest.approx(2.0, abs=0.2)


def test_keywords_drop_filler_words_and_duplicates():
    goal = "Find scientific evidence on the effects of intermittent fasting on metabolism and metabolic health"
    assert papers.keywords(goal) == ["effects", "intermittent", "fasting", "metabolism", "metabolic", "health"]


def test_keywords_fall_back_to_all_tokens_when_everything_is_filler():
    assert papers.keywords("find the answer") == ["find", "the", "answer"]


def test_semantic_scholar_query_uses_keywords_only(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    papers.search_papers("Find the effects of intermittent fasting on metabolism", limit=1)
    assert calls_to(calls, S2_URL)[0]["params"]["query"] == "effects intermittent fasting metabolism"


def test_arxiv_query_ands_the_keywords_not_filler(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(503)
    routes[ARXIV_URL] = FakeResponse(text=ARXIV_XML)
    papers.search_papers("Find the effects of intermittent fasting on metabolism", limit=2)
    query = calls_to(calls, ARXIV_URL)[0]["params"]["search_query"]
    assert query == "all:effects AND all:intermittent AND all:fasting AND all:metabolism"


@pytest.mark.parametrize(
    "task,query,goal,expected",
    [
        ({"needs_papers": True}, "best stocks", "find stocks", True),
        ({"needs_papers": False}, "recent papers on rag", "find papers on rag", False),
        ({"needs_papers": "true"}, "x", "y", True),
        ({"needs_papers": "False"}, "x", "y", False),
        ({}, "recent papers on rag", "find rag work", True),
        ({}, "best stocks to buy", "find stocks", False),
        ({"needs_papers": None}, "best stocks to buy", "find stocks", False),
        ({"needs_papers": "maybe"}, "state of the art in segmentation", "find sota", True),
        (None, "hello", "greet", False),
    ],
)
def test_planner_flag_wins_and_keywords_are_the_fallback(task, query, goal, expected):
    assert papers.should_search_papers(task, query, goal) is expected


def test_pubmed_results_are_parsed_and_book_entries_ignored(fake_http):
    routes, calls = fake_http
    routes[PUBMED_SEARCH_URL] = FakeResponse(payload=PUBMED_SEARCH_PAYLOAD)
    routes[PUBMED_FETCH_URL] = FakeResponse(text=PUBMED_XML)
    result = papers.search_papers("effects of intermittent fasting on metabolism", limit=1)
    assert len(result) == 1
    paper = result[0]
    assert paper.title == "Metabolic effects of intermittent fasting"
    assert paper.authors == ["Smith J", "Lee K"]
    assert paper.year == 2022
    assert paper.venue == "Cell Metabolism"
    assert paper.doi == "10.1000/fast"
    assert paper.url == "https://pubmed.ncbi.nlm.nih.gov/12345/"
    assert paper.abstract == "BACKGROUND: Fasting changes metabolism. RESULTS: Insulin sensitivity improved."
    assert calls_to(calls, S2_URL) == []


def test_pubmed_is_skipped_for_non_biomedical_queries(fake_http):
    routes, calls = fake_http
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    papers.search_papers("retrieval augmented generation", limit=1)
    assert calls_to(calls, PUBMED_SEARCH_URL) == []


def test_pubmed_without_hits_skips_fetch_and_falls_back_to_semantic_scholar(fake_http):
    routes, calls = fake_http
    routes[PUBMED_SEARCH_URL] = FakeResponse(payload={"esearchresult": {"idlist": []}})
    routes[S2_URL] = FakeResponse(payload=S2_PAYLOAD)
    result = papers.search_papers("effects of fasting on metabolism", limit=1)
    assert calls_to(calls, PUBMED_FETCH_URL) == []
    assert result[0].title == "Attention Is All You Need"


def test_pubmed_key_is_sent_and_speeds_up_the_throttle(fake_http, monkeypatch):
    routes, calls = fake_http
    monkeypatch.setenv("NCBI_API_KEY", "ncbi-key")
    routes[PUBMED_SEARCH_URL] = FakeResponse(payload=PUBMED_SEARCH_PAYLOAD)
    routes[PUBMED_FETCH_URL] = FakeResponse(text=PUBMED_XML)
    papers.search_papers("effects of intermittent fasting on metabolism", limit=1)
    assert calls_to(calls, PUBMED_SEARCH_URL)[0]["params"]["api_key"] == "ncbi-key"
    assert calls_to(calls, PUBMED_FETCH_URL)[0]["params"]["api_key"] == "ncbi-key"
    assert papers._PUBMED_THROTTLE.interval == 0.12


def test_pubmed_without_key_uses_the_slower_throttle(fake_http):
    routes, calls = fake_http
    routes[PUBMED_SEARCH_URL] = FakeResponse(payload=PUBMED_SEARCH_PAYLOAD)
    routes[PUBMED_FETCH_URL] = FakeResponse(text=PUBMED_XML)
    papers.search_papers("effects of intermittent fasting on metabolism", limit=1)
    assert "api_key" not in calls_to(calls, PUBMED_SEARCH_URL)[0]["params"]
    assert papers._PUBMED_THROTTLE.interval == 0.4


@pytest.mark.parametrize(
    "text,expected",
    [
        ("effects of intermittent fasting on metabolism", True),
        ("does vitamin d reduce depression", True),
        ("retrieval augmented generation for question answering", False),
        ("best stocks to invest in", False),
        ("", False),
    ],
)
def test_biomedical_query_detection(text, expected):
    assert papers.is_biomedical_query(text) is expected


@pytest.mark.parametrize(
    "task,preference,expected",
    [
        ({"needs_papers": False}, "always", True),
        ({"needs_papers": True}, "off", False),
        ({}, "off", False),
        ({}, "always", True),
        ({"needs_papers": True}, "auto", True),
        ({"needs_papers": False}, "auto", False),
        ({"needs_papers": True}, "unknown", True),
    ],
)
def test_user_preference_overrides_the_planner(task, preference, expected):
    assert papers.should_search_papers(task, "best stocks", "find stocks", preference) is expected