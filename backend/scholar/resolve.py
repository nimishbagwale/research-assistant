import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from scholar.common import ScholarError
from tools import papers as paperlib

PASTED_MIN_CHARS = 300

ARXIV_URL = re.compile(r"arxiv\.org/(?:abs|pdf)/([a-z\-]+(?:\.[A-Z]{2})?/\d{7}|\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?", re.I)
ARXIV_BARE = re.compile(r"^(?:arxiv:)?\s*(\d{4}\.\d{4,5})(?:v\d+)?$", re.I)
DOI_URL = re.compile(r"doi\.org/(10\.\d{4,9}/\S+)", re.I)
DOI_BARE = re.compile(r"^(?:doi:\s*)?(10\.\d{4,9}/\S+)$", re.I)
PUBMED_URL = re.compile(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", re.I)
PMID_BARE = re.compile(r"^pmid:\s*(\d+)$", re.I)
S2_URL = re.compile(r"semanticscholar\.org/paper/(?:[^/\s]+/)?([0-9a-f]{40})", re.I)


@dataclass
class Resolved:
    paper: paperlib.Paper
    kind: str


def parse_identifier(text):
    text = (text or "").strip()
    if not text or len(text) > 300 or "\n" in text:
        return None
    for pattern, kind in ((ARXIV_URL, "arxiv"), (ARXIV_BARE, "arxiv")):
        match = pattern.search(text) if pattern is ARXIV_URL else pattern.match(text)
        if match:
            return kind, match.group(1)
    for pattern in (DOI_URL, DOI_BARE):
        match = pattern.search(text) if pattern is DOI_URL else pattern.match(text)
        if match:
            return "doi", match.group(1).rstrip(".,;)")
    for pattern in (PUBMED_URL, PMID_BARE):
        match = pattern.search(text) if pattern is PUBMED_URL else pattern.match(text)
        if match:
            return "pmid", match.group(1)
    match = S2_URL.search(text)
    if match:
        return "s2", match.group(1)
    return None


def _similarity(a, b):
    def norm(value):
        return re.sub(r"[^a-z0-9 ]", "", (value or "").lower())

    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def _fetch_identified(kind, value):
    prefix = {"arxiv": "ARXIV:", "doi": "DOI:", "pmid": "PMID:", "s2": ""}[kind]
    paper = paperlib.get_paper(prefix + value)
    if paper is None and kind == "arxiv":
        paper = paperlib.get_arxiv_paper(value)
    return paper


def resolve_paper(text):
    text = (text or "").strip()
    identified = parse_identifier(text)
    if identified:
        paper = _fetch_identified(*identified)
        if paper is None:
            raise ScholarError("I could not find that paper. Check the link or ID, or paste its abstract instead.")
        resolved = Resolved(paper, "identifier")
    elif len(text) >= PASTED_MIN_CHARS:
        title = text.split("\n", 1)[0].strip()[:120]
        resolved = Resolved(paperlib.Paper(source="pasted", title=title or "Pasted text", abstract=text), "pasted")
    else:
        results = paperlib.search_papers(text, 3)
        if not results:
            raise ScholarError("I could not find a matching paper. Try the exact title, an arXiv or DOI link, or paste the abstract.")
        best = max(results, key=lambda paper: _similarity(text, paper.title))
        resolved = Resolved(best, "title")
    if not (resolved.paper.abstract or resolved.paper.tldr):
        raise ScholarError("That paper has no abstract available. Please paste its abstract and try again.")
    return resolved
