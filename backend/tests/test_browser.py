import pytest

from tools import browser

PAGE = """
<html><head><title>Sample</title><script>var x = 1;</script></head>
<body>
<nav>Home About Contact</nav>
<header>Site banner</header>
<article>
  <h1>Headline</h1>
  <p>{body}</p>
  <a href="/docs">Docs</a>
  <a href="/docs">Docs again</a>
  <a href="https://example.org/ref">Ref</a>
  <a href="mailto:hi@example.org">Mail</a>
</article>
<footer>Copyright</footer>
</body></html>
""".format(body="Selenium renders JavaScript pages. " * 20)


def test_extract_prefers_article_and_strips_noise():
    text, _ = browser.extract_content(PAGE, "https://example.com/post", 5000)
    assert text.startswith("Headline")
    assert "Home About Contact" not in text
    assert "Copyright" not in text
    assert "var x" not in text


def test_extract_resolves_and_dedupes_links():
    _, links = browser.extract_content(PAGE, "https://example.com/post", 5000)
    assert links == ["https://example.com/docs", "https://example.org/ref"]


def test_extract_truncates_text():
    text, _ = browser.extract_content(PAGE, "https://example.com/post", 100)
    assert len(text) == 100


def test_extract_falls_back_to_body_when_no_main_block():
    html = "<html><body><p>short page</p></body></html>"
    text, links = browser.extract_content(html, "https://example.com", 500)
    assert text == "short page"
    assert links == []


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/file",
        "file:///etc/passwd",
        "http://127.0.0.1:8000/admin",
        "http://localhost/",
        "http://169.254.169.254/latest/meta-data",
    ],
)
def test_validate_url_rejects_unsafe_targets(url):
    with pytest.raises(ValueError):
        browser.validate_url(url)


def test_fetch_returns_error_result_instead_of_raising():
    page = browser.fetch("http://127.0.0.1:9/")
    assert not page.ok
    assert "blocked address" in page.error


def test_page_result_ok_requires_text_and_no_error():
    assert browser.PageResult(url="u", text="body").ok
    assert not browser.PageResult(url="u", text="").ok
    assert not browser.PageResult(url="u", text="body", error="boom").ok