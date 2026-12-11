"""Outbound HTTP for adapters: one polite, injectable fetcher.

Adapters receive an HttpFetcher (built from Settings in the composition
root) instead of calling httpx/fetch_html globals — tests can substitute
a fake fetcher without touching retailer code.
"""
import re
import time

import httpx

from ..config import Settings, get_settings
from ..ports.retailers import RetailerBlocked

__all__ = ["RetailerBlocked", "HttpFetcher", "parse_inr", "fetch_html"]


def parse_inr(text) -> int | None:
    if text is None:
        return None
    m = re.search(r"[\d,]+(?:\.\d+)?", str(text).replace("₹", ""))
    if not m:
        return None
    try:
        return int(round(float(m.group(0).replace(",", ""))))
    except ValueError:
        return None


class HttpFetcher:
    def __init__(self, settings: Settings):
        self._settings = settings

    def fetch_html(self, url: str, delay: float | None = None) -> str:
        """Plain low-volume GET. Raises RetailerBlocked on 403/captcha/robot-wall."""
        time.sleep(self._settings.http_delay_s if delay is None else delay)
        headers = {"User-Agent": self._settings.user_agent,
                   "Accept-Language": "en-IN,en;q=0.9"}
        with httpx.Client(timeout=self._settings.http_timeout_s,
                          follow_redirects=True, headers=headers) as client:
            r = client.get(url)
        body = r.text or ""
        if r.status_code == 403 or re.search(
                r"enter the characters|robot check|verify you are human", body, re.I):
            raise RetailerBlocked(f"access denied (status {r.status_code}) for {url}")
        r.raise_for_status()
        return body


def fetch_html(url: str, delay: float = 1.0) -> str:
    """Back-compat convenience wrapper using default settings."""
    return HttpFetcher(get_settings()).fetch_html(url, delay=delay)
