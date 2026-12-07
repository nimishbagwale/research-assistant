import pytest
import requests
from selenium.common.exceptions import WebDriverException

from fixture_server import FixtureServer, create_app
from tools import browser, webSurfing

MARKER = "Latency dropped across all regions"


@pytest.fixture(scope="module")
def server():
    instance = FixtureServer(create_app())
    instance.start()
    yield instance
    instance.stop()


@pytest.fixture(scope="module")
def chrome():
    try:
        with browser._session.acquire():
            pass
    except WebDriverException as exc:
        pytest.skip(f"Chrome unavailable: {browser._describe(exc)}")
    yield
    browser.shutdown()


@pytest.fixture(autouse=True)
def allow_loopback(monkeypatch):
    monkeypatch.setattr(browser, "validate_url", lambda url: url)


def test_plain_http_sees_only_an_empty_shell(server):
    html = requests.get(f"{server.base_url}/dynamic", timeout=5).text
    static_text = webSurfing._clean_html(html, 5000)
    assert MARKER not in static_text
    assert len(static_text) < webSurfing.MIN_STATIC_CHARS


@pytest.mark.integration
def test_browser_renders_javascript_content(server, chrome):
    page = browser.fetch(f"{server.base_url}/dynamic")
    assert page.ok
    assert page.title == "Dynamic report"
    assert MARKER in page.text
    assert "Home Pricing Docs" not in page.text
    assert page.links == [f"{server.base_url}/reports/42"]


@pytest.mark.integration
def test_browser_extracts_static_pages_too(server, chrome):
    page = browser.fetch(f"{server.base_url}/static-page")
    assert page.ok
    assert page.text.startswith("Static report")
    assert page.links == [f"{server.base_url}/reports/7"]


@pytest.mark.integration
def test_browser_dismisses_consent_banner(server, chrome):
    page = browser.fetch(f"{server.base_url}/consent")
    assert page.ok
    assert MARKER in page.text
    assert "We use cookies" not in page.text


@pytest.mark.integration
def test_fetch_page_falls_back_to_browser_for_js_pages(server, chrome, monkeypatch):
    monkeypatch.setattr(browser, "ENABLED", True)
    text = webSurfing.fetch_page(f"{server.base_url}/dynamic")
    assert MARKER in text


@pytest.mark.integration
def test_fetch_page_skips_browser_when_static_content_is_enough(server, chrome, monkeypatch):
    monkeypatch.setattr(browser, "ENABLED", True)
    calls = []
    monkeypatch.setattr(browser, "fetch", lambda *a, **k: calls.append(a) or None)
    text = webSurfing.fetch_page(f"{server.base_url}/static-page")
    assert MARKER in text
    assert calls == []


@pytest.mark.integration
def test_driver_is_reused_across_fetches(server, chrome):
    browser.fetch(f"{server.base_url}/static-page")
    first = browser._session._driver
    browser.fetch(f"{server.base_url}/dynamic")
    assert browser._session._driver is first