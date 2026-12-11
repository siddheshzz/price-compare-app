"""Browser fetcher for JS-only retailers (e.g. Samsung India).

Implements the same fetch_html shape as HttpFetcher, but renders the page
in a plain headless Chromium (Playwright): normal navigation, no stealth
plugins, no fingerprint spoofing, and RetailerBlocked raised if a bot wall
appears. Playwright is imported lazily so the rest of the system works
without a browser binary installed. Requires: pip install playwright &&
playwright install chromium.
"""

import re
import time

from ..config import Settings
from ..ports.retailers import RetailerBlocked


class BrowserFetcher:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._pw = None
        self._browser = None

    def _ensure_browser(self):
        if self._browser is not None:
            return self._browser
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as e:
            raise RetailerBlocked(
                "playwright not installed (pip install playwright && playwright install chromium)"
            ) from e
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        return self._browser

    def fetch_html(self, url: str, delay: float | None = None, wait_ms: int = 4000) -> str:
        time.sleep(self._settings.http_delay_s if delay is None else delay)
        browser = self._ensure_browser()
        ctx = browser.new_context(
            user_agent=self._settings.user_agent,
            locale="en-IN",
            viewport={"width": 1400, "height": 900},
        )
        page = ctx.new_page()
        try:
            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=int(self._settings.http_timeout_s * 1000),
            )
            page.wait_for_timeout(wait_ms)
            html = page.content()
        finally:
            ctx.close()
        if re.search(r"access denied|verify you are human|robot check", html[:8000], re.I):
            raise RetailerBlocked(f"access denied (bot wall) for {url}")
        return html

    def close(self):
        if self._browser is not None:
            self._browser.close()
            self._pw.stop()
            self._browser = None
            self._pw = None
