"""knowledgebuilder-mcp — MCP server entrypoint."""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from . import orchestrator, store, summarize

mcp = FastMCP(
    "knowledgebuilder",
    instructions=(
        "Build local knowledge bases from web sources. "
        "Use build_kb to create a knowledge base about any topic — "
        "it searches the web, extracts content, optionally summarizes via AI, "
        "and stores everything locally as queryable markdown files. "
        "Use query_kb to search within a knowledge base. "
        "Use add_source to manually add URLs to an existing knowledge base."
    ),
)


@mcp.tool()
def build_kb(topic: str, max_sources: int = 10) -> str:
    """
    Build a knowledge base about a topic. Searches the web, extracts text,
    optionally summarizes with AI, and stores locally.

    Args:
        topic: The topic to research (e.g., "common frog", "quantum computing basics")
        max_sources: Maximum number of web sources to include (default 10, max 20)
    """
    max_sources = min(max(1, max_sources), 20)
    report = orchestrator.build_knowledge_base(topic, max_sources=max_sources)
    return json.dumps(report, ensure_ascii=False, indent=2)


@mcp.tool()
def add_source(kb_name: str, url: str) -> str:
    """
    Add a specific URL to an existing knowledge base.

    Args:
        kb_name: Name of the knowledge base (as shown by list_kbs)
        url: URL to extract and add
    """
    from . import extract

    kb_meta = store.get_kb(kb_name)
    if not kb_meta:
        return json.dumps({"error": f"Knowledge base '{kb_name}' not found"})

    kb_dir = store.get_kb_root() / kb_meta["name"]

    extracted = extract.extract_text(url)
    if extracted.get("error") or not extracted.get("text"):
        return json.dumps(
            {"error": f"Failed to extract: {extracted.get('error', 'unknown')}"}
        )

    # Try to summarize
    active_provider = summarize.get_active_provider()
    text = extracted["text"]
    was_summarized = False

    if active_provider:
        summary = summarize.summarize(text, kb_meta["topic"], provider=active_provider)
        if summary and len(summary.strip()) > 50:
            text = summary
            was_summarized = True

    entry = store.add_source(
        kb_dir,
        url=url,
        title=extracted.get("title") or url,
        text=text,
        summarized=was_summarized,
        provider=active_provider if was_summarized else None,
    )
    return json.dumps(
        {"ok": True, "source": entry, "summarized": was_summarized},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def query_kb(kb_name: str, question: str) -> str:
    """
    Search within a knowledge base for information.

    Args:
        kb_name: Name of the knowledge base to search
        question: What you want to know (e.g., "what does it eat?")
    """
    results = store.query_kb(kb_name, question)
    if not results:
        return json.dumps({"results": [], "message": "No matching content found."})
    return json.dumps({"results": results}, ensure_ascii=False, indent=2)


@mcp.tool()
def list_kbs() -> str:
    """List all available knowledge bases."""
    kbs = store.list_kbs()
    return json.dumps({"knowledge_bases": kbs}, ensure_ascii=False, indent=2)


@mcp.tool()
def kb_status(kb_name: str) -> str:
    """
    Get detailed status of a knowledge base.

    Args:
        kb_name: Name of the knowledge base
    """
    meta = store.get_kb(kb_name)
    if not meta:
        return json.dumps({"error": f"Knowledge base '{kb_name}' not found"})

    # Add provider info
    meta["active_llm_provider"] = summarize.get_active_provider()
    meta["kb_root"] = str(store.get_kb_root())
    return json.dumps(meta, ensure_ascii=False, indent=2)


@mcp.tool()
def delete_kb(kb_name: str) -> str:
    """
    Delete a knowledge base and all its files.

    Args:
        kb_name: Name of the knowledge base to delete
    """
    deleted = store.delete_kb(kb_name)
    if deleted:
        return json.dumps({"ok": True, "deleted": kb_name})
    return json.dumps({"error": f"Knowledge base '{kb_name}' not found"})


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
