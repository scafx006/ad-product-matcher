"""Fetch a landing page and find its main product image."""

from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin

import httpx

TIMEOUT_SECONDS = 15
USER_AGENT = "Mozilla/5.0 (compatible; ad-product-matcher/0.1)"
META_KEYS = ("og:image", "og:image:url", "twitter:image")


class _ImageFinder(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.first_img: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key in META_KEYS and a.get("content"):
                self.meta.setdefault(key, a["content"])
        elif tag == "img" and self.first_img is None and a.get("src"):
            self.first_img = a["src"]


def extract_product_image_url(html: str, page_url: str) -> str | None:
    """Prefer og:image, then twitter:image, then the first <img>. Returns an absolute URL."""
    finder = _ImageFinder()
    finder.feed(html)
    for key in META_KEYS:
        if key in finder.meta:
            return urljoin(page_url, finder.meta[key])
    if finder.first_img:
        return urljoin(page_url, finder.first_img)
    return None


def fetch_bytes(url: str) -> bytes:
    resp = httpx.get(
        url,
        timeout=TIMEOUT_SECONDS,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )
    resp.raise_for_status()
    return resp.content


def fetch_text(url: str) -> str:
    return fetch_bytes(url).decode("utf-8", errors="replace")
