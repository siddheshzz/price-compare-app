import re
import time

import httpx

USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")


class RetailerBlocked(RuntimeError):
    """Raised when a retailer denies access (403/captcha). We stop, never bypass."""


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


def fetch_html(url: str, delay: float = 1.0) -> str:
    """Plain low-volume GET. Raises RetailerBlocked on 403/captcha/robot-wall."""
    time.sleep(delay)
    with httpx.Client(timeout=25, follow_redirects=True,
                      headers={"User-Agent": USER_AGENT, "Accept-Language": "en-IN,en;q=0.9"}) as client:
        r = client.get(url)
    body = r.text or ""
    if r.status_code == 403 or re.search(
            r"enter the characters|robot check|verify you are human", body, re.I):
        raise RetailerBlocked(f"access denied (status {r.status_code}) for {url}")
    r.raise_for_status()
    return body
