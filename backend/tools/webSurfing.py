from settings import TAVILY_KEY as tavily_key
import requests
from bs4 import BeautifulSoup


MIN_STATIC_CHARS = 300
BLOCKED_MESSAGE = "Could not fetch page: blocked by a bot check"
BLOCK_MARKERS = (
    "checking your browser",
    "recaptcha",
    "just a moment",
    "verify you are human",
    "are you a robot",
    "enable javascript and cookies",
    "attention required",
    "unusual traffic",
    "access denied",
)
BLOCK_PAGE_MAX_CHARS = 1500


def _looks_blocked(text: str) -> bool:
    if not text or len(text) > BLOCK_PAGE_MAX_CHARS:
        return False
    lowered = text.lower()
    return any(marker in lowered for marker in BLOCK_MARKERS)


def _clean_html(html: str, max_chars: int) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)[:max_chars]


def _browser():
    try:
        from tools import browser
    except ImportError:
        return None
    return browser if browser.ENABLED else None


def fetch_page(url: str, max_chars: int = 3000) -> str:
    text, error = "", None
    try:
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        text = _clean_html(res.text, max_chars)
    except Exception as e:
        error = e
    if _looks_blocked(text):
        return BLOCKED_MESSAGE
    if len(text) < MIN_STATIC_CHARS:
        browser = _browser()
        if browser:
            page = browser.fetch(url, max_chars)
            if page.ok and not _looks_blocked(page.text):
                return page.text
    if text:
        return text
    return f"Could not fetch page: {error or 'empty response'}"


def browse_page(url: str, max_chars: int = 3000) -> str:
    browser = _browser()
    if browser is None:
        return fetch_page(url, max_chars)
    page = browser.fetch(url, max_chars)
    if not page.ok:
        return f"Could not load page: {page.error or 'no readable content'}"
    if _looks_blocked(page.text):
        return BLOCKED_MESSAGE
    links = "\n".join(page.links[:5])
    return f"Title: {page.title}\nURL: {page.url}\nContent: {page.text}\nLinks:\n{links}"


def _format_ddgs(results, max_results):
    formatted = []
    for r in results[:2]:
        url = r.get('href', '')
        snippet = r.get('body', '')
        page_content = fetch_page(url)
        entry = (
            f"Title: {r.get('title', '')}\n"
            f"URL: {url}\n"
            f"Snippet: {snippet}"
        )
        if not page_content.startswith("Could not fetch page"):
            entry += f"\nFull content: {page_content}"
        formatted.append(entry)
    for r in results[2:max_results]:
        formatted.append(
            f"Title: {r.get('title', '')}\n"
            f"URL: {r.get('href', '')}\n"
            f"Snippet: {r.get('body', '')}"
        )
    return "\n\n---\n\n".join(formatted)


def _search_ddgs(query: str, max_results: int) -> str | None:
    """Try DuckDuckGo. Returns result string or None on failure."""
    try:
        # FIX: try new package name first, fall back to the old one
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if results:
            return _format_ddgs(results, max_results)
        print("[DDGS] No results found.")
        return None
    except Exception as e:
        print(f"[DDGS failed] {e}")
        return None


def _search_tavily(query: str, max_results: int) -> str | None:
    """Try Tavily. Returns result string or None on failure."""
    if not tavily_key:
        return None
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=tavily_key)
        results = client.search(query, max_results=max_results)
        formatted = []
        for r in results.get("results", []):
            formatted.append(
                f"Title: {r.get('title', '')}\n"
                f"Snippet: {r.get('content', '')}\n"
                f"URL: {r.get('url', '')}"
            )
        if formatted:
            return "\n\n".join(formatted)
        print("[Tavily] No results found.")
        return None
    except Exception as e:
        print(f"[Tavily failed] {e}")
        return None


def _search_google_scrape(query: str, max_results: int) -> str | None:
    """Last-resort: scrape Google search snippets (no key needed)."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124.0.0.0 Safari/537.36"
        }
        url = f"https://www.google.com/search?q={requests.utils.quote(query)}&num={max_results}"
        res = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(res.text, "html.parser")
        formatted = []
        for g in soup.select("div.g")[:max_results]:
            title_el = g.select_one("h3")
            link_el = g.select_one("a")
            snippet_el = g.select_one("div.VwiC3b, span.aCOpRe, div[data-sncf]")
            title = title_el.get_text() if title_el else ""
            link = link_el["href"] if link_el and link_el.get("href", "").startswith("http") else ""
            snippet = snippet_el.get_text() if snippet_el else ""
            if title or snippet:
                formatted.append(f"Title: {title}\nURL: {link}\nSnippet: {snippet}")
        if formatted:
            return "\n\n---\n\n".join(formatted)
        print("[Google scrape] No results parsed.")
        return None
    except Exception as e:
        print(f"[Google scrape failed] {e}")
        return None


def search_web(query: str, max_results: int = 4) -> str:
    """
    Search with a fallback chain: DDGS -> Tavily.
    # FIX: Google scrape removed from the chain. Google blocks datacenter IPs (Render),
    # so it always returned "No results parsed" and only added latency.
    Always returns a non-empty string (or a clear failure message).
    """
    result = _search_ddgs(query, max_results)
    if result:
        return result

    print("[Fallback] Trying Tavily...")
    result = _search_tavily(query, max_results)
    if result:
        return result

    return f"Search failed: all providers exhausted for query: {query}"