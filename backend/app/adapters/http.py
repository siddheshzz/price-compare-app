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

    def _headers(self, extra: dict | None = None) -> dict:
        headers = {"User-Agent": self._settings.user_agent, "Accept-Language": "en-IN,en;q=0.9"}
        if extra:
            headers.update(extra)
        return headers

    def _send(self, method: str, url: str, delay: float | None = None, **kwargs):
        time.sleep(self._settings.http_delay_s if delay is None else delay)
        headers = self._headers(kwargs.pop("headers", None))
        with httpx.Client(
            timeout=self._settings.http_timeout_s, follow_redirects=True, headers=headers
        ) as client:
            r = client.request(method, url, **kwargs)
        if r.status_code == 403 or re.search(
            r"enter the characters|robot check|verify you are human", r.text or "", re.I
        ):
            raise RetailerBlocked(f"access denied (status {r.status_code}) for {url}")
        r.raise_for_status()
        return r

    def fetch_html(self, url: str, delay: float | None = None) -> str:
        """Plain low-volume GET. Raises RetailerBlocked on 403/captcha/robot-wall."""
        return self._send("GET", url, delay=delay).text or ""

    def fetch_json(self, url: str, params: dict | None = None, headers: dict | None = None):
        """GET a JSON endpoint the site itself uses (observed in browser)."""
        return self._send("GET", url, params=params, headers=headers).json()

    def post_json(self, url: str, payload: dict, headers: dict | None = None):
        return self._send("POST", url, json=payload, headers=headers).json()

    def post_form(self, url: str, data: dict, headers: dict | None = None):
        return self._send("POST", url, data=data, headers=headers)


def fetch_html(url: str, delay: float = 1.0) -> str:
    """Back-compat convenience wrapper using default settings."""
    return HttpFetcher(get_settings()).fetch_html(url, delay=delay)


def fetch_json(url: str, params: dict | None = None, headers: dict | None = None):
    """Module-level convenience wrapper (used by adapter fetch_* helpers)."""
    return HttpFetcher(get_settings()).fetch_json(url, params=params, headers=headers)


def post_json(url: str, payload: dict, headers: dict | None = None):
    """Module-level convenience wrapper (used by adapter fetch_* helpers)."""
    return HttpFetcher(get_settings()).post_json(url, payload, headers=headers)
