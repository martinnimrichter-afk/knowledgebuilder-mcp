"""Shared utilities for knowledgebuilder-mcp."""

from __future__ import annotations

import re
import unicodedata


def slugify(text: str, max_len: int = 60) -> str:
    """Convert text to a filesystem-safe slug."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[\s_]+", "-", text).strip("-")
    return text[:max_len] or "untitled"


def truncate(text: str, max_chars: int = 200_000) -> tuple[str, bool]:
    """Truncate text preserving head and tail. Returns (text, was_truncated)."""
    if len(text) <= max_chars:
        return text, False
    head = max_chars // 2
    tail = max_chars - head - 60
    result = (
        text[:head]
        + "\n\n... [truncated] ...\n\n"
        + text[-tail:]
    )
    return result, True


def url_to_slug(url: str, max_len: int = 50) -> str:
    """Extract a slug from a URL path."""
    try:
        from urllib.parse import urlparse

        u = urlparse(url)
        parts = u.path.strip("/").split("/")
        name = "_".join(p for p in parts if p) or u.netloc or "page"
        name = re.sub(r"[^a-zA-Z0-9_-]", "_", name).strip("_").lower()
        return (name[:max_len] if name else "page") or "page"
    except Exception:
        return "page"
