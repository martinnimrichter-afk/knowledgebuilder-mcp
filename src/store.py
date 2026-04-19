"""Knowledge base storage — markdown files + JSON index."""

from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .utils import slugify


def get_kb_root() -> Path:
    """Root directory for all knowledge bases."""
    override = os.environ.get("KB_ROOT", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / "knowledgebases"


def list_kbs() -> list[dict]:
    """List all knowledge bases with metadata."""
    root = get_kb_root()
    if not root.exists():
        return []

    kbs = []
    for d in sorted(root.iterdir()):
        if not d.is_dir():
            continue
        meta_path = d / "kb.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                kbs.append(meta)
            except Exception:
                kbs.append({"name": d.name, "topic": d.name, "error": "corrupt kb.json"})
        else:
            kbs.append({"name": d.name, "topic": d.name, "sources": [], "total_sources": 0})
    return kbs


def get_kb(name: str) -> dict | None:
    """Get metadata for a specific knowledge base."""
    kb_dir = get_kb_root() / slugify(name)
    meta_path = kb_dir / "kb.json"
    if not meta_path.exists():
        # Try exact name match
        kb_dir = get_kb_root() / name
        meta_path = kb_dir / "kb.json"
        if not meta_path.exists():
            return None
    return json.loads(meta_path.read_text(encoding="utf-8"))


def create_kb(topic: str) -> Path:
    """Create a new knowledge base directory. Returns the path."""
    slug = slugify(topic)
    kb_dir = get_kb_root() / slug
    kb_dir.mkdir(parents=True, exist_ok=True)

    meta_path = kb_dir / "kb.json"
    if not meta_path.exists():
        meta = {
            "name": slug,
            "topic": topic,
            "created": datetime.now(timezone.utc).isoformat(),
            "updated": datetime.now(timezone.utc).isoformat(),
            "sources": [],
            "total_sources": 0,
            "total_chars": 0,
            "llm_provider": None,
        }
        meta_path.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return kb_dir


def add_source(
    kb_dir: Path,
    url: str,
    title: str,
    text: str,
    summarized: bool = False,
    provider: str | None = None,
) -> dict:
    """Add a source document to the knowledge base."""
    meta_path = kb_dir / "kb.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    idx = len(meta["sources"]) + 1
    from .utils import url_to_slug

    filename = f"{idx:03d}_{url_to_slug(url, 40)}.md"

    # Write the source markdown file
    header = f"# {title}\n\n"
    header += f"**Source:** {url}\n"
    header += f"**Extracted:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
    if summarized and provider:
        header += f"**Summarized by:** {provider}\n"
    header += "\n---\n\n"

    (kb_dir / filename).write_text(header + text, encoding="utf-8")

    # Update metadata
    source_entry = {
        "file": filename,
        "url": url,
        "title": title,
        "chars": len(text),
        "summarized": summarized,
        "added": datetime.now(timezone.utc).isoformat(),
    }
    meta["sources"].append(source_entry)
    meta["total_sources"] = len(meta["sources"])
    meta["total_chars"] = sum(s["chars"] for s in meta["sources"])
    meta["updated"] = datetime.now(timezone.utc).isoformat()
    if provider:
        meta["llm_provider"] = provider

    meta_path.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return source_entry


def query_kb(name: str, question: str) -> list[dict]:
    """
    Simple fulltext search across all sources in a KB.
    Returns matching excerpts with source info.
    """
    kb_dir = get_kb_root() / slugify(name)
    if not kb_dir.exists():
        kb_dir = get_kb_root() / name
        if not kb_dir.exists():
            return []

    question_lower = question.lower()
    keywords = [w for w in question_lower.split() if len(w) > 2]

    results: list[dict] = []

    for md_file in sorted(kb_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        content_lower = content.lower()

        # Score by keyword matches
        score = sum(1 for kw in keywords if kw in content_lower)
        if score == 0:
            continue

        # Extract relevant paragraphs
        paragraphs = content.split("\n\n")
        relevant = []
        for para in paragraphs:
            para_lower = para.lower()
            if any(kw in para_lower for kw in keywords):
                cleaned = para.strip()
                if cleaned and len(cleaned) > 20:
                    relevant.append(cleaned)

        if relevant:
            results.append(
                {
                    "file": md_file.name,
                    "score": score,
                    "excerpts": relevant[:5],
                }
            )

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def delete_kb(name: str) -> bool:
    """Delete a knowledge base entirely."""
    kb_dir = get_kb_root() / slugify(name)
    if not kb_dir.exists():
        kb_dir = get_kb_root() / name
        if not kb_dir.exists():
            return False
    shutil.rmtree(kb_dir)
    return True
