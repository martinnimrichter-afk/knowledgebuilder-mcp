# knowledgebuilder-mcp — Design Spec

**Date:** 2026-04-19
**Status:** Approved

## Overview

MCP server (stdio) that builds local knowledge bases from web sources. One command: `build_kb("common frog")` → searches the web, extracts text, optionally summarizes via AI, stores into queryable local KB.

## Architecture

```
MCP Tools (stdio)
├── build_kb(topic, max_sources)     — main pipeline
├── add_source(kb_name, url)         — manual URL addition
├── query_kb(kb_name, question)      — fulltext search in KB
├── list_kbs()                       — list all KBs
├── kb_status(kb_name)               — status of specific KB
└── delete_kb(kb_name)               — delete KB

Pipeline: Search → Filter → Extract → Summarize → Store → Report
```

## LLM Provider Chain (auto-detect)

1. Ollama (localhost:11434) — no key needed
2. Gemini — `GEMINI_API_KEY`
3. Grok/xAI — `XAI_API_KEY`
4. NVIDIA NIM — `NIM_API_KEY`
5. OpenAI — `OPENAI_API_KEY`
6. Anthropic — `ANTHROPIC_API_KEY`
7. No AI — raw extracted text (always works)

Override: `KB_LLM_PROVIDER=gemini`

## KB Store Format

```
~/knowledgebases/{slug}/
├── kb.json              — metadata + source index
├── 001_{slug}.md        — structured extract per source
├── 002_{slug}.md
└── ...
```

## File Structure

```
knowledgebuilder-mcp/
├── src/
│   ├── server.py          — FastMCP entrypoint + tools
│   ├── orchestrator.py    — build pipeline
│   ├── search.py          — DuckDuckGo scraping
│   ├── extract.py         — trafilatura + BS4 fallback
│   ├── summarize.py       — LLM provider chain
│   ├── store.py           — KB CRUD + fulltext query
│   └── utils.py           — slugify, truncate
├── tests/
├── README.md
├── LICENSE (MIT)
├── pyproject.toml
└── mcp-config.example.json
```

## Dependencies

Required: mcp>=1.2.0, trafilatura>=1.6.0, beautifulsoup4>=4.12.0, requests>=2.28.0
Optional: google-genai, openai, anthropic (for cloud LLM providers)

## Out of Scope

- Vector embeddings (future tier)
- Web UI
- PDF extraction
- Authentication
