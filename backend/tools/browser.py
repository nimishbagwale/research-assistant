import atexit
import ipaddress
import os
import re
import socket
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

ENABLED = os.getenv("USE_SELENIUM", "false").lower() == "true"
PAGE_TIMEOUT = int(os.getenv("SELENIUM_TIMEOUT", "12"))
REMOTE_URL = os.getenv("SELENIUM_REMOTE_URL", "").strip()
RENDER_TIMEOUT = 4
MIN_TEXT_CHARS = 300
MAX_PAGES_PER_DRIVER = 25
MAX_LINKS = 10

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
NOISE_TAGS = ["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]
CONTENT_SELECTORS = ["article", "main", "[role='main']", "#content", ".content"]
CONSENT_SELECTORS = [
    "#onetrust-accept-btn-handler",
    "button[id*='accept' i]",
    "button[aria-label*='accept' i]",
    "button[class*='accept' i]",
]


@dataclass
class PageResult:
    url: str
    title: str = ""
    text: str = ""
    links: list = field(default_factory=list)
    elapsed: float = 0.0
    error: str | None = None

    @property
    def ok(self):
        return self.error is None and bool(self.text)


def validate_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"unsupported url: {url}")
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror as exc:
        raise ValueError(f"unresolvable host: {parsed.hostname}") from exc
    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved:
            raise ValueError(f"blocked address: {parsed.hostname}")
    return url


def _best_root(soup):
    for selector in CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node and len(node.get_text(" ", strip=True)) >= MIN_TEXT_CHARS:
            return node
    return soup.body or soup


def extract_content(html, base_url, max_chars):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(NOISE_TAGS):
        tag.decompose()
    root = _best_root(soup)
    text = re.sub(r"\s+", " ", root.get_text(" ", strip=True)).strip()
    links = []
    for anchor in root.find_all("a", href=True):
        href = urljoin(base_url, anchor["href"])
        if urlparse(href).scheme in ("http", "https") and href not in links:
            links.append(href)
        if len(links) >= MAX_LINKS:
            break
    return text[:max_chars], links


def _build_options():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-extensions")
    options.add_argument("--window-size=1366,900")
    options.add_argument("--lang=en-US")
    options.add_argument(f"--user-agent={USER_AGENT}")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option(
        "prefs",
        {
            "profile.managed_default_content_settings.images": 2,
            "profile.default_content_setting_values.notifications": 2,
        },
    )
    options.page_load_strategy = "eager"
    binary = os.getenv("CHROME_BIN")
    if binary:
        options.binary_location = binary
    return options


class BrowserSession:
    def __init__(self):
        self._lock = threading.Lock()
        self._driver = None
        self._pages_served = 0

    def _start(self):
        options = _build_options()
        if REMOTE_URL:
            self._driver = webdriver.Remote(command_executor=REMOTE_URL, options=options)
        else:
            self._driver = webdriver.Chrome(options=options)
        self._pages_served = 0

    def _stop(self):
        driver, self._driver = self._driver, None
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass

    @contextmanager
    def acquire(self):
        with self._lock:
            if self._driver is not None and self._pages_served >= MAX_PAGES_PER_DRIVER:
                self._stop()
            if self._driver is None:
                self._start()
            self._pages_served += 1
            try:
                yield self._driver
            except WebDriverException:
                self._stop()
                raise

    def close(self):
        with self._lock:
            self._stop()


_session = BrowserSession()


def _wait_for_render(driver):
    script = "return document.body ? document.body.innerText.trim().length : 0"
    try:
        WebDriverWait(driver, RENDER_TIMEOUT, poll_frequency=0.25).until(
            lambda d: d.execute_script(script) >= MIN_TEXT_CHARS
        )
    except TimeoutException:
        pass


def _dismiss_consent(driver):
    for selector in CONSENT_SELECTORS:
        try:
            visible = [b for b in driver.find_elements(By.CSS_SELECTOR, selector) if b.is_displayed()]
            if visible:
                visible[0].click()
                return
        except WebDriverException:
            continue


def _load(url, max_chars):
    with _session.acquire() as driver:
        driver.set_page_load_timeout(PAGE_TIMEOUT)
        try:
            driver.get(url)
        except TimeoutException:
            pass
        _wait_for_render(driver)
        _dismiss_consent(driver)
        html = driver.page_source
        final_url = driver.current_url
        title = driver.title
    validate_url(final_url)
    text, links = extract_content(html, final_url, max_chars)
    return PageResult(url=final_url, title=title, text=text, links=links)


def _describe(exc):
    message = str(exc).strip()
    return message.splitlines()[0] if message else type(exc).__name__


def fetch(url, max_chars=3000):
    started = time.monotonic()
    try:
        validate_url(url)
        try:
            page = _load(url, max_chars)
        except WebDriverException:
            page = _load(url, max_chars)
    except (ValueError, WebDriverException) as exc:
        return PageResult(url=url, elapsed=time.monotonic() - started, error=_describe(exc))
    page.elapsed = time.monotonic() - started
    return page


def shutdown():
    _session.close()


atexit.register(shutdown)