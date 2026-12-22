import os
import re
import threading
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from urllib.parse import quote

import requests

S2_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
S2_PAPER_URL = "https://api.semanticscholar.org/graph/v1/paper/"
S2_FIELDS = "title,year,venue,abstract,citationCount,openAccessPdf,externalIds,url,authors,tldr"
OPENALEX_URL = "https://api.openalex.org/works"
OPENALEX_SELECT = (
    "id,doi,title,publication_year,cited_by_count,abstract_inverted_index,"
    "best_oa_location,open_access,primary_location,authorships"
)
PUBMED_SEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_FETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
ARXIV_URL = "https://export.arxiv.org/api/query"
ARXIV_NS = {"a": "http://www.w3.org/2005/Atom"}
USER_AGENT = "research-assistant/1.0 (+https://github.com/nimishbagwale/research-assistant)"

TIMEOUT = 10
MAX_ATTEMPTS = 3
RETRYABLE = (429, 500, 502, 503, 504)
CACHE_TTL = 24 * 3600
CACHE_MAX = 256
ABSTRACT_CHARS = 700
MAX_AUTHORS = 6

BIOMEDICAL_PATTERN = re.compile(
    r"\b(health|medical|medicine|disease|diseases|cancer|tumou?rs?|diabetes|diabetic|obesity|metabolism|metabolic|"
    r"fasting|diet|dietary|nutrition|nutrients?|drugs?|therapy|therapeutic|clinical|patients?|vaccines?|virus|viral|"
    r"infection|protein|proteins|genes?|genetic|genome|brain|neuro\w*|sleep|cardio\w*|heart|blood|insulin|immune|"
    r"immunity|inflammation|symptoms?|treatment|syndrome|depression|anxiety|exercise|vitamins?|microbiome|"
    r"hormones?|aging|ageing|longevity)\b",
    re.IGNORECASE,
)

ACADEMIC_PATTERN = re.compile(
    r"\b(papers?|arxiv|preprints?|literature|journals?|peer[- ]reviewed|citations?|"
    r"state[- ]of[- ]the[- ]art|sota|doi|et al|scholarly|academic|systematic review|meta[- ]analysis)\b",
    re.IGNORECASE,
)


STOPWORDS = frozenset(
    """a an the of in on for to and or is are was were be been with by at as from that this these those it its
    how what which who why when does do did can could will would should about into between over under using
    use find summarise summarize analyse analyze explain give tell me show latest recent most key main covering
    clear answer findings overview impact please scientific evidence research paper papers study studies
    literature""".split()
)


def _env(name):
    return os.getenv(name, "").strip().strip('"').strip("'")


def is_biomedical_query(text):
    return bool(text) and BIOMEDICAL_PATTERN.search(text) is not None


def keywords(query, max_terms=10):
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]*", query or "")
    seen, kept = set(), []
    for token in tokens:
        lowered = token.lower()
        if lowered in STOPWORDS or lowered in seen:
            continue
        seen.add(lowered)
        kept.append(token)
    return (kept or tokens)[:max_terms]


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    return None


def should_search_papers(task, original_query="", goal="", preference="auto"):
    if preference == "off":
        return False
    if preference == "always":
        return True
    flag = _as_bool((task or {}).get("needs_papers"))
    if flag is not None:
        return flag
    return is_academic_query(original_query) or is_academic_query(goal)


def enabled():
    return os.getenv("PAPER_SEARCH", "true").strip().lower() != "false"


def is_academic_query(text):
    return bool(text) and ACADEMIC_PATTERN.search(text) is not None


class Throttle:
    def __init__(self, interval):
        self.interval = interval
        self._lock = threading.Lock()
        self._next_slot = 0.0

    def wait(self):
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next_slot)
            self._next_slot = start + self.interval
        if start > now:
            time.sleep(start - now)


_S2_THROTTLE = Throttle(1.1)
_OPENALEX_THROTTLE = Throttle(0.2)
_ARXIV_THROTTLE = Throttle(3.1)
_PUBMED_THROTTLE = Throttle(0.4)


@dataclass
class Paper:
    source: str
    title: str
    authors: list = field(default_factory=list)
    year: int | None = None
    venue: str = ""
    abstract: str = ""
    tldr: str = ""
    citations: int | None = None
    url: str = ""
    pdf_url: str = ""
    doi: str = ""
    arxiv_id: str = ""
    author_count: int = 0

    @property
    def identifiers(self):
        found = {"title:" + re.sub(r"[^a-z0-9]", "", self.title.lower())}
        if self.doi:
            found.add("doi:" + self.doi.lower())
        if self.arxiv_id:
            found.add("arxiv:" + re.sub(r"v\d+$", "", self.arxiv_id.lower()))
        return found


def _backoff(response, attempt):
    retry_after = response.headers.get("Retry-After") if response is not None else None
    try:
        return min(float(retry_after), 10.0)
    except (TypeError, ValueError):
        return min(2.0 ** attempt, 10.0)


def _request(url, params, throttle, headers=None):
    merged = {"User-Agent": USER_AGENT}
    if headers:
        merged.update(headers)
    for attempt in range(MAX_ATTEMPTS):
        throttle.wait()
        try:
            response = requests.get(url, params=params, headers=merged, timeout=TIMEOUT)
        except requests.RequestException:
            response = None
        if response is not None and response.status_code == 200:
            return response
        if response is not None and response.status_code not in RETRYABLE:
            return None
        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(_backoff(response, attempt))
    return None


def _json(response):
    try:
        return response.json()
    except ValueError:
        return {}


def _from_semantic_scholar(item):
    external = item.get("externalIds") or {}
    arxiv_id = external.get("ArXiv") or ""
    pdf_url = (item.get("openAccessPdf") or {}).get("url") or ""
    if not pdf_url and arxiv_id:
        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}"
    return Paper(
        source="semantic_scholar",
        title=(item.get("title") or "").strip(),
        authors=[a.get("name", "") for a in item.get("authors") or []][:MAX_AUTHORS],
        author_count=len(item.get("authors") or []),
        year=item.get("year"),
        venue=item.get("venue") or "",
        abstract=(item.get("abstract") or "").strip(),
        tldr=((item.get("tldr") or {}).get("text") or "").strip(),
        citations=item.get("citationCount"),
        url=item.get("url") or "",
        pdf_url=pdf_url,
        doi=external.get("DOI") or "",
        arxiv_id=arxiv_id,
    )


def _rebuild_abstract(index):
    if not index:
        return ""
    slots = {}
    for word, positions in index.items():
        for position in positions:
            slots[position] = word
    return " ".join(slots[i] for i in sorted(slots))


def _from_openalex(item):
    doi = (item.get("doi") or "").replace("https://doi.org/", "")
    location = item.get("best_oa_location") or {}
    pdf_url = location.get("pdf_url") or (item.get("open_access") or {}).get("oa_url") or ""
    source = ((item.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
    all_authors = [(a.get("author") or {}).get("display_name", "") for a in item.get("authorships") or []]
    authors = all_authors[:MAX_AUTHORS]
    return Paper(
        source="openalex",
        title=(item.get("title") or "").strip(),
        authors=authors,
        author_count=len(all_authors),
        year=item.get("publication_year"),
        venue=source,
        abstract=_rebuild_abstract(item.get("abstract_inverted_index")),
        citations=item.get("cited_by_count"),
        url=item.get("doi") or item.get("id") or "",
        pdf_url=pdf_url,
        doi=doi,
    )


def _from_arxiv(entry):
    abs_url = entry.findtext("a:id", "", ARXIV_NS).strip()
    arxiv_id = abs_url.rsplit("/abs/", 1)[-1]
    published = entry.findtext("a:published", "", ARXIV_NS)
    all_authors = [a.findtext("a:name", "", ARXIV_NS) for a in entry.findall("a:author", ARXIV_NS)]
    return Paper(
        source="arxiv",
        title=" ".join(entry.findtext("a:title", "", ARXIV_NS).split()),
        authors=all_authors[:MAX_AUTHORS],
        author_count=len(all_authors),
        year=int(published[:4]) if published[:4].isdigit() else None,
        venue="arXiv",
        abstract=" ".join(entry.findtext("a:summary", "", ARXIV_NS).split()),
        url=abs_url,
        pdf_url=f"https://arxiv.org/pdf/{arxiv_id}",
        arxiv_id=arxiv_id,
    )


def _node_text(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def _from_pubmed(article):
    citation = article.find("MedlineCitation")
    body = citation.find("Article") if citation is not None else None
    if body is None:
        return None
    pmid = _node_text(citation.find("PMID"))
    abstract = []
    for part in body.findall("Abstract/AbstractText"):
        label, text = part.get("Label"), _node_text(part)
        abstract.append(f"{label}: {text}" if label else text)
    authors = []
    for author in body.findall("AuthorList/Author"):
        last = _node_text(author.find("LastName"))
        if last:
            authors.append(f"{last} {_node_text(author.find('Initials'))}".strip())
    pub_date = body.find("Journal/JournalIssue/PubDate")
    year = ""
    if pub_date is not None:
        year = _node_text(pub_date.find("Year")) or _node_text(pub_date.find("MedlineDate"))[:4]
    doi = next(
        (_node_text(i) for i in article.findall("PubmedData/ArticleIdList/ArticleId") if i.get("IdType") == "doi"),
        "",
    )
    return Paper(
        source="pubmed",
        title=_node_text(body.find("ArticleTitle")),
        authors=authors[:MAX_AUTHORS],
        author_count=len(authors),
        year=int(year) if year.isdigit() else None,
        venue=_node_text(body.find("Journal/Title")),
        abstract=" ".join(abstract),
        url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
        doi=doi,
    )


def _pubmed(query, limit):
    key = _env("NCBI_API_KEY")
    _PUBMED_THROTTLE.interval = 0.12 if key else 0.4
    common = {"tool": "research-assistant"}
    if key:
        common["api_key"] = key
    search_params = dict(common, db="pubmed", term=" ".join(keywords(query)) or query,
                         retmax=limit, retmode="json", sort="relevance")
    search = _request(PUBMED_SEARCH_URL, search_params, _PUBMED_THROTTLE)
    if search is None:
        return []
    ids = (_json(search).get("esearchresult") or {}).get("idlist") or []
    if not ids:
        return []
    fetch_params = dict(common, db="pubmed", id=",".join(ids), retmode="xml")
    fetched = _request(PUBMED_FETCH_URL, fetch_params, _PUBMED_THROTTLE)
    if fetched is None:
        return []
    try:
        root = ET.fromstring(fetched.text)
    except ET.ParseError:
        return []
    return [p for p in map(_from_pubmed, root.findall("PubmedArticle")) if p and p.title]


def _semantic_scholar(query, limit):
    key = _env("SEMANTIC_SCHOLAR")
    headers = {"x-api-key": key} if key else None
    params = {"query": " ".join(keywords(query)) or query, "limit": limit, "fields": S2_FIELDS}
    response = _request(S2_URL, params, _S2_THROTTLE, headers)
    if response is None:
        return []
    return [p for p in map(_from_semantic_scholar, _json(response).get("data") or []) if p.title]


def _openalex(query, limit):
    key = _env("OPEN_ALEX_KEY")
    if not key:
        return []
    params = {"search": query, "per_page": limit, "select": OPENALEX_SELECT}
    response = _request(OPENALEX_URL, params, _OPENALEX_THROTTLE, {"Authorization": f"Bearer {key}"})
    if response is None:
        return []
    return [p for p in map(_from_openalex, _json(response).get("results") or []) if p.title]


def _arxiv(query, limit):
    terms = keywords(query, max_terms=6)
    if not terms:
        return []
    params = {
        "search_query": " AND ".join(f"all:{t}" for t in terms),
        "start": 0,
        "max_results": limit,
        "sortBy": "relevance",
    }
    response = _request(ARXIV_URL, params, _ARXIV_THROTTLE)
    if response is None:
        return []
    try:
        root = ET.fromstring(response.text)
    except ET.ParseError:
        return []
    return [p for p in map(_from_arxiv, root.findall("a:entry", ARXIV_NS)) if p.title]


def _fill_missing(target, other):
    for name in ("abstract", "tldr", "pdf_url", "doi", "arxiv_id", "venue", "url", "year", "citations"):
        if not getattr(target, name) and getattr(other, name):
            setattr(target, name, getattr(other, name))


def _merge(existing, incoming):
    merged = list(existing)
    for paper in incoming:
        match = next((p for p in merged if p.identifiers & paper.identifiers), None)
        if match:
            _fill_missing(match, paper)
        else:
            merged.append(paper)
    return merged


_cache = {}
_cache_lock = threading.Lock()


def _cache_get(key):
    with _cache_lock:
        entry = _cache.get(key)
        if entry and time.monotonic() - entry[0] < CACHE_TTL:
            return list(entry[1])
        _cache.pop(key, None)
    return None


def _cache_put(key, papers):
    with _cache_lock:
        if len(_cache) >= CACHE_MAX:
            oldest = min(_cache, key=lambda k: _cache[k][0])
            _cache.pop(oldest)
        _cache[key] = (time.monotonic(), list(papers))


def search_papers(query, limit=5):
    query = " ".join((query or "").split())
    if not query or not enabled():
        return []
    cache_key = (query.lower(), limit)
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached
    papers = []
    sources = [_semantic_scholar, _openalex, _arxiv]
    if is_biomedical_query(query):
        sources.insert(0, _pubmed)
    for fetch in sources:
        if len(papers) >= limit:
            break
        papers = _merge(papers, fetch(query, limit))
    papers = papers[:limit]
    if papers:
        _cache_put(cache_key, papers)
    return papers


def merge_papers(existing, incoming):
    return _merge(existing, incoming)


def get_paper(identifier):
    key = _env("SEMANTIC_SCHOLAR")
    headers = {"x-api-key": key} if key else None
    url = S2_PAPER_URL + quote(identifier, safe=":/")
    response = _request(url, {"fields": S2_FIELDS}, _S2_THROTTLE, headers)
    if response is None:
        return None
    paper = _from_semantic_scholar(_json(response))
    return paper if paper.title else None


def get_arxiv_paper(arxiv_id):
    response = _request(ARXIV_URL, {"id_list": arxiv_id, "max_results": 1}, _ARXIV_THROTTLE)
    if response is None:
        return None
    try:
        root = ET.fromstring(response.text)
    except ET.ParseError:
        return None
    entries = [p for p in map(_from_arxiv, root.findall("a:entry", ARXIV_NS)) if p.title]
    return entries[0] if entries else None


def format_papers(papers):
    blocks = []
    for paper in papers:
        lines = [f"Title: {paper.title}"]
        if paper.authors:
            lines.append("Authors: " + ", ".join(a for a in paper.authors if a))
        facts = [
            str(paper.year) if paper.year else "",
            paper.venue,
            f"{paper.citations} citations" if paper.citations is not None else "",
        ]
        facts = [f for f in facts if f]
        if facts:
            lines.append("Published: " + " | ".join(facts))
        lines.append(f"URL: {paper.url or paper.pdf_url}")
        if paper.pdf_url:
            lines.append(f"PDF: {paper.pdf_url}")
        if paper.tldr:
            lines.append(f"TLDR: {paper.tldr}")
        if paper.abstract:
            lines.append(f"Abstract: {paper.abstract[:ABSTRACT_CHARS]}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def search_papers_text(query, limit=5):
    return format_papers(search_papers(query, limit))