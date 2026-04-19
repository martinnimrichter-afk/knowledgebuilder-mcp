"""Tests for utils module."""

from src.utils import slugify, truncate, url_to_slug


def test_slugify_basic():
    assert slugify("Common Frog") == "common-frog"


def test_slugify_special_chars():
    assert slugify("Žába obecná!") == "zaba-obecna"


def test_slugify_max_len():
    result = slugify("a" * 100, max_len=10)
    assert len(result) <= 10


def test_slugify_empty():
    assert slugify("") == "untitled"


def test_truncate_short():
    text, was_truncated = truncate("short text", 1000)
    assert text == "short text"
    assert was_truncated is False


def test_truncate_long():
    text = "x" * 10_000
    result, was_truncated = truncate(text, 1000)
    assert was_truncated is True
    assert len(result) < 10_000
    assert "truncated" in result


def test_url_to_slug():
    assert url_to_slug("https://en.wikipedia.org/wiki/Common_frog") == "wiki_common_frog"


def test_url_to_slug_empty():
    assert url_to_slug("") == "page"
