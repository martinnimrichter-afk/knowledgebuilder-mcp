"""Web search via DuckDuckGo HTML scraping. No API key required."""

from __future__ import annotations

import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser


def _resolve_ddg_url(href: str) -> str | None:
    """Extract the real URL from a DuckDuckGo redirect link."""
    if not href:
        return None
    # DDG wraps URLs: //duckduckgo.com/l/?uddg=https%3A%2F%2F...
    if "uddg=" in href:
        try:
            parsed = urllib.parse.urlparse(href if "://" in href else "https:" + href)
            params = urllib.parse.parse_qs(parsed.query)
            real_urls = params.get("uddg", [])
            if real_urls:
                return real_urls[0]
        except Exception:
            pass
    # Direct URL (not a redirect)
    if href.startswith(("http://", "https://")):
        return href
    return None


class _DDGResultParser(HTMLParser):
    """Parse DuckDuckGo HTML search results."""

    def __init__(self) -> None:
        super().__init__()
        self.results: list[dict[str, str]] = []
        self._in_result = False
        self._current: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "a" and "result__a" in (attrs_dict.get("class") or ""):
            href = attrs_dict.get("href", "")
            real_url = _resolve_ddg_url(href)
            if real_url:
                self._current = {"url": real_url, "title": ""}
                self._in_result = True

    def handle_data(self, data: str) -> None:
        if self._in_result and self._current.get("url"):
            self._current["title"] = (
                self._current.get("title", "") + data
            ).strip()

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_result:
            self._in_result = False
            if self._current.get("url") and self._current.get("title"):
                self.results.append(self._current)
            self._current = {}


# Domains to skip (social media, paywalls, aggregators)
_SKIP_DOMAINS = re.compile(
    r"(facebook\.com|twitter\.com|x\.com|instagram\.com|tiktok\.com|"
    r"pinterest\.com|reddit\.com|youtube\.com|linkedin\.com|"
    r"amazon\.com|ebay\.com|quora\.com)",
    re.IGNORECASE,
)

_SKIP_EXTENSIONS = re.compile(
    r"\.(pdf|zip|png|jpg|jpeg|gif|svg|mp4|mp3|doc|docx|xls|xlsx)$",
    re.IGNORECASE,
)


def search_web(query: str, max_results: int = 15) -> list[dict[str, str]]:
    """
    Search DuckDuckGo for a query. Returns list of {"url", "title"}.
    Falls back to DuckDuckGo Lite if main page fails.
    """
    results = _search_ddg_lite(query, max_results)
    if not results:
        results = _search_ddg_html(query, max_results)
    return _filter_results(results, max_results)


def _search_ddg_html(query: str, max_results: int) -> list[dict[str, str]]:
    """Search via DuckDuckGo HTML version."""
    encoded = urllib.parse.urlencode({"q": query})
    url = f"https://html.duckduckgo.com/html/?{encoded}"
    return _fetch_and_parse(url, max_results)


def _search_ddg_lite(query: str, max_results: int) -> list[dict[str, str]]:
    """Search via DuckDuckGo Lite (simpler HTML, more reliable)."""
    encoded = urllib.parse.urlencode({"q": query})
    url = f"https://lite.duckduckgo.com/lite/?{encoded}"
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            html = response.read().decode("utf-8", errors="replace")

        # Lite version has simpler structure — extract links from result rows
        results: list[dict[str, str]] = []
        # Pattern: <a rel="nofollow" href="URL" class='result-link'>TITLE</a>
        link_pattern = re.compile(
            r'<a[^>]+href=["\']([^"\']+)["\'][^>]*class=["\']result-link["\'][^>]*>([^<]+)</a>',
            re.IGNORECASE,
        )
        for match in link_pattern.finditer(html):
            href, title = match.group(1), match.group(2).strip()
            if href.startswith(("http://", "https://")) and title:
                results.append({"url": href, "title": title})
            if len(results) >= max_results:
                break

        # Fallback: any external link in the page
        if not results:
            generic_pattern = re.compile(
                r'<a[^>]+href=["\'](https?://[^"\']+)["\'][^>]*>([^<]{5,})</a>',
                re.IGNORECASE,
            )
            seen_urls: set[str] = set()
            for match in generic_pattern.finditer(html):
                href, title = match.group(1), match.group(2).strip()
                if "duckduckgo.com" in href:
                    continue
                if href not in seen_urls:
                    seen_urls.add(href)
                    results.append({"url": href, "title": title})
                if len(results) >= max_results:
                    break

        return results
    except Exception:
        return []


def _fetch_and_parse(url: str, max_results: int) -> list[dict[str, str]]:
    """Fetch a DDG page and parse results."""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            html = response.read().decode("utf-8", errors="replace")

        parser = _DDGResultParser()
        parser.feed(html)
        return parser.results[:max_results]
    except Exception:
        return []


def _filter_results(
    results: list[dict[str, str]], max_results: int
) -> list[dict[str, str]]:
    """Filter out unwanted domains and file types."""
    filtered: list[dict[str, str]] = []
    domain_counts: dict[str, int] = {}

    for r in results:
        url = r["url"]
        try:
            domain = urllib.parse.urlparse(url).netloc
        except Exception:
            continue

        if _SKIP_DOMAINS.search(domain):
            continue
        if _SKIP_EXTENSIONS.search(url):
            continue
        # Max 2 results per domain for diversity
        if domain_counts.get(domain, 0) >= 2:
            continue

        domain_counts[domain] = domain_counts.get(domain, 0) + 1
        filtered.append(r)

        if len(filtered) >= max_results:
            break

    return filtered
