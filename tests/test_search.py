"""Tests for search module."""

from src.search import _resolve_ddg_url, _filter_results


def test_resolve_ddg_url_redirect():
    url = "//duckduckgo.com/l/?uddg=https%3A%2F%2Fen.wikipedia.org%2Fwiki%2FFrog&rut=abc"
    result = _resolve_ddg_url(url)
    assert result == "https://en.wikipedia.org/wiki/Frog"


def test_resolve_ddg_url_direct():
    url = "https://example.com/page"
    result = _resolve_ddg_url(url)
    assert result == "https://example.com/page"


def test_resolve_ddg_url_empty():
    assert _resolve_ddg_url("") is None
    assert _resolve_ddg_url(None) is None


def test_filter_results_skips_social_media():
    results = [
        {"url": "https://facebook.com/frogs", "title": "Frogs on FB"},
        {"url": "https://example.com/frogs", "title": "Real Frogs"},
    ]
    filtered = _filter_results(results, 10)
    assert len(filtered) == 1
    assert filtered[0]["url"] == "https://example.com/frogs"


def test_filter_results_skips_pdfs():
    results = [
        {"url": "https://example.com/doc.pdf", "title": "PDF Doc"},
        {"url": "https://example.com/page", "title": "HTML Page"},
    ]
    filtered = _filter_results(results, 10)
    assert len(filtered) == 1


def test_filter_results_domain_diversity():
    results = [
        {"url": "https://example.com/a", "title": "A"},
        {"url": "https://example.com/b", "title": "B"},
        {"url": "https://example.com/c", "title": "C"},
        {"url": "https://other.com/d", "title": "D"},
    ]
    filtered = _filter_results(results, 10)
    # Max 2 per domain
    example_count = sum(1 for r in filtered if "example.com" in r["url"])
    assert example_count <= 2
    assert any("other.com" in r["url"] for r in filtered)
