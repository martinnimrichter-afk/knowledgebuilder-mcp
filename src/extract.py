"""Web page text extraction. Trafilatura primary, BS4/HTMLParser fallback."""

from __future__ import annotations

import re
import sys
import urllib.request
from html.parser import HTMLParser

try:
    from trafilatura import extract as traf_extract
    from trafilatura import fetch_url as traf_fetch

    TRAFILATURA_OK = True
except ImportError:
    TRAFILATURA_OK = False
    print(
        "  [WARN] trafilatura not installed — using fallback parser",
        file=sys.stderr,
    )

try:
    from bs4 import BeautifulSoup

    BS4_OK = True
except ImportError:
    BS4_OK = False


class _TextExtractor(HTMLParser):
    """Simple HTML text extractor (fallback)."""

    SKIP_TAGS = frozenset(
        {
            "script", "style", "noscript", "nav", "footer",
            "header", "aside", "form", "button", "svg", "iframe",
        }
    )

    def __init__(self) -> None:
        super().__init__()
        self.text_parts: list[str] = []
        self.skip_depth: int = 0
        self.title: str = ""
        self._in_title: bool = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and not self.title:
            self.title = data.strip()
        if self.skip_depth == 0:
            text = data.strip()
            if text and len(text) > 1:
                self.text_parts.append(text)

    def get_text(self) -> str:
        return "\n".join(self.text_parts)


def fetch_page(url: str) -> tuple[str | None, str | None]:
    """Download an HTML page. Returns (html_string, final_url) or (None, None)."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; KnowledgeBuilder/1.0)",
            "Accept": "text/html,application/xhtml+xml,*/*",
            "Accept-Language": "en,cs;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            content_type = response.headers.get("Content-Type", "")
            if "text/html" not in content_type and "xhtml" not in content_type:
                return None, None
            charset = "utf-8"
            if "charset=" in content_type:
                charset = (
                    content_type.split("charset=")[-1].strip().split(";")[0].strip()
                )
            raw = response.read()
            return raw.decode(charset, errors="replace"), response.geturl()
    except Exception:
        return None, None


def extract_text(url: str) -> dict[str, str | int | None]:
    """
    Extract main text content from a URL.
    Returns {"url", "title", "text", "chars"} or {"url", "error"}.
    """
    html, final_url = fetch_page(url)
    if html is None:
        return {"url": url, "error": "Failed to fetch or not HTML", "text": "", "title": None, "chars": 0}

    effective_url = final_url or url

    # Try trafilatura first
    traf_text, traf_title = _extract_trafilatura(effective_url, html)

    if traf_text and len(traf_text.strip()) >= 200:
        text = re.sub(r"\n{3,}", "\n\n", traf_text).strip()
        title = traf_title or effective_url
        return {"url": effective_url, "title": title, "text": text, "chars": len(text)}

    # Fallback to HTML parser
    fb_text, fb_title = _extract_fallback(html)

    if traf_text and len(traf_text) > len(fb_text):
        text = re.sub(r"\n{3,}", "\n\n", traf_text).strip()
        title = traf_title or fb_title or effective_url
    else:
        text = re.sub(r"\n{3,}", "\n\n", fb_text).strip()
        title = fb_title or traf_title or effective_url

    if not text or len(text.strip()) < 50:
        return {"url": effective_url, "error": "Too little text extracted", "text": "", "title": title, "chars": 0}

    return {"url": effective_url, "title": title, "text": text, "chars": len(text)}


def _extract_trafilatura(
    url: str, html: str | None = None
) -> tuple[str | None, str | None]:
    """Primary extraction via trafilatura."""
    if not TRAFILATURA_OK:
        return None, None
    try:
        downloaded = html or traf_fetch(url)
        if not downloaded:
            return None, None
        text = traf_extract(
            downloaded,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
            favor_precision=False,
        )
        title = None
        if BS4_OK and downloaded:
            try:
                soup = BeautifulSoup(downloaded, "html.parser")
                t = soup.find("title")
                if t:
                    title = t.get_text(strip=True)
            except Exception:
                pass
        return text, title
    except Exception:
        return None, None


def _extract_fallback(html: str) -> tuple[str, str | None]:
    """Fallback extraction via HTMLParser."""
    te = _TextExtractor()
    te.feed(html)
    return te.get_text(), te.title or None
