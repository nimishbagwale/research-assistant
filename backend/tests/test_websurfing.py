import pytest

from tools import webSurfing

CAPTCHA = (
    "Checking your browser - reCAPTCHA Checking your browser before accessing pmc.ncbi.nlm.nih.gov ... "
    "Click here if you are not automatically redirected after 5 seconds."
)


class FakePage:
    def __init__(self, text):
        self.text = text


@pytest.mark.parametrize(
    "text,expected",
    [
        (CAPTCHA, True),
        ("Just a moment... Enable JavaScript and cookies to continue", True),
        ("Access Denied. You don't have permission to access this page.", True),
        ("", False),
        ("Intermittent fasting improves insulin sensitivity in several trials.", False),
        ("reCAPTCHA " + "regular article text " * 200, False),
    ],
)
def test_bot_check_detection(text, expected):
    assert webSurfing._looks_blocked(text) is expected


def test_blocked_page_is_dropped_and_the_browser_is_not_used(monkeypatch):
    monkeypatch.setattr(webSurfing.requests, "get", lambda *a, **k: FakePage(f"<html><body>{CAPTCHA}</body></html>"))
    monkeypatch.setattr(webSurfing, "_browser", lambda: pytest.fail("browser must not run for bot checks"))
    assert webSurfing.fetch_page("https://example.org/article") == webSurfing.BLOCKED_MESSAGE


def test_normal_pages_are_still_returned(monkeypatch):
    body = "Fasting study results. " * 40
    monkeypatch.setattr(webSurfing.requests, "get", lambda *a, **k: FakePage(f"<html><body><p>{body}</p></body></html>"))
    assert webSurfing.fetch_page("https://example.org/article").startswith("Fasting study results.")


def test_search_results_omit_full_content_for_blocked_pages(monkeypatch):
    monkeypatch.setattr(webSurfing, "fetch_page", lambda url: webSurfing.BLOCKED_MESSAGE)
    results = [{"title": "PMC article", "href": "https://pmc.ncbi.nlm.nih.gov/articles/PMC1/", "body": "A rapid review of fasting."}]
    text = webSurfing._format_ddgs(results, 3)
    assert "Snippet: A rapid review of fasting." in text
    assert "Full content" not in text


def test_search_results_keep_full_content_for_readable_pages(monkeypatch):
    monkeypatch.setattr(webSurfing, "fetch_page", lambda url: "Readable article text")
    results = [{"title": "Healthline", "href": "https://example.org/a", "body": "Summary"}]
    assert "Full content: Readable article text" in webSurfing._format_ddgs(results, 3)