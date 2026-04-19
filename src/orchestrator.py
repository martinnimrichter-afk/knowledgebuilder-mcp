"""Build pipeline orchestrator — ties search, extract, summarize, store together."""

from __future__ import annotations

import os
import sys
import time

from . import extract, search, store, summarize


def build_knowledge_base(
    topic: str,
    max_sources: int = 10,
    provider: str | None = None,
) -> dict:
    """
    Main pipeline: search → extract → summarize → store.
    Returns a report dict with results.
    """
    override = os.environ.get("KB_LLM_PROVIDER", "").strip()
    if override:
        provider = override

    log = _Logger(topic)

    # 1. Create KB
    log.info("Creating knowledge base...")
    kb_dir = store.create_kb(topic)
    log.info(f"KB directory: {kb_dir}")

    # 2. Search
    log.info(f"Searching web for: {topic}")
    search_results = search.search_web(topic, max_results=max_sources + 5)
    log.info(f"Found {len(search_results)} search results")

    if not search_results:
        return {
            "topic": topic,
            "kb_path": str(kb_dir),
            "error": "No search results found. Try a different topic or add sources manually.",
            "sources_added": 0,
        }

    # 3. Extract + Summarize + Store
    active_provider = provider or summarize.get_active_provider()
    log.info(
        f"LLM provider: {active_provider or 'none (raw text mode)'}"
    )

    sources_added = 0
    errors: list[dict] = []

    for i, result in enumerate(search_results):
        if sources_added >= max_sources:
            break

        url = result["url"]
        log.info(f"[{sources_added + 1}/{max_sources}] Extracting: {url}")

        # Extract
        extracted = extract.extract_text(url)
        if extracted.get("error") or not extracted.get("text"):
            log.info(f"  Skipped: {extracted.get('error', 'no text')}")
            errors.append({"url": url, "error": extracted.get("error", "no text")})
            continue

        raw_text = extracted["text"]
        title = extracted.get("title") or url

        # Summarize (if provider available)
        final_text = raw_text
        was_summarized = False

        if active_provider:
            log.info(f"  Summarizing with {active_provider}...")
            summary = summarize.summarize(raw_text, topic, provider=active_provider)
            if summary and len(summary.strip()) > 50:
                final_text = summary
                was_summarized = True
                log.info(f"  Summarized: {len(raw_text)} → {len(final_text)} chars")
            else:
                log.info("  Summarization failed, using raw text")

        # Store
        source_entry = store.add_source(
            kb_dir,
            url=url,
            title=title,
            text=final_text,
            summarized=was_summarized,
            provider=active_provider if was_summarized else None,
        )
        sources_added += 1
        log.info(f"  Saved: {source_entry['file']} ({source_entry['chars']} chars)")

        # Be polite to web servers
        time.sleep(0.5)

    # 4. Report
    kb_meta = store.get_kb(topic)
    report = {
        "topic": topic,
        "kb_name": kb_meta["name"] if kb_meta else "",
        "kb_path": str(kb_dir),
        "sources_added": sources_added,
        "total_chars": kb_meta["total_chars"] if kb_meta else 0,
        "llm_provider": active_provider,
        "summarized": active_provider is not None,
        "errors": errors,
        "search_results_found": len(search_results),
    }

    log.info(
        f"Done! {sources_added} sources, "
        f"{report['total_chars']:,} chars total"
    )
    return report


class _Logger:
    """Simple stderr logger for pipeline progress."""

    def __init__(self, topic: str) -> None:
        self.topic = topic

    def info(self, msg: str) -> None:
        print(f"  [kb:{self.topic}] {msg}", file=sys.stderr)
