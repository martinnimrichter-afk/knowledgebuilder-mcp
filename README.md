# knowledgebuilder-mcp

An MCP server that builds local knowledge bases from web sources. One command — complete knowledge base.

```
"Build me a knowledge base about common frogs"
    → searches the web
    → extracts content from 10+ sources
    → summarizes with AI (optional)
    → stores as queryable local markdown files
```

## Features

- **Zero-config start** — works without any API keys (raw text extraction)
- **6 LLM providers** — Ollama, Gemini, Grok/xAI, NVIDIA NIM, OpenAI, Anthropic
- **Auto-detect** — automatically uses the first available LLM provider
- **Local storage** — markdown files + JSON index, no vendor lock-in
- **Fulltext search** — query your knowledge bases with natural language
- **Manual additions** — add specific URLs to any knowledge base

## Quick Start

### 1. Install

```bash
git clone https://github.com/martinnimrichter/knowledgebuilder-mcp.git
cd knowledgebuilder-mcp
pip install -e .
```

### 2. Configure your MCP client

Add to your MCP client config (Claude Code, Cursor, etc.):

```json
{
  "mcpServers": {
    "knowledgebuilder": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/path/to/knowledgebuilder-mcp"
    }
  }
}
```

### 3. Use it

In your AI assistant:

```
"Build me a knowledge base about quantum computing"
"What does the quantum computing KB say about qubits?"
"Add this URL to the quantum computing KB: https://example.com/article"
"List all my knowledge bases"
```

## MCP Tools

| Tool | Description |
|------|-------------|
| `build_kb(topic, max_sources)` | Build a new KB — searches web, extracts, summarizes, stores |
| `query_kb(kb_name, question)` | Search within a knowledge base |
| `add_source(kb_name, url)` | Manually add a URL to an existing KB |
| `list_kbs()` | List all knowledge bases |
| `kb_status(kb_name)` | Detailed status of a KB |
| `delete_kb(kb_name)` | Delete a KB and all its files |

## LLM Provider Chain

The server auto-detects available LLM providers in this order:

| Priority | Provider | Env Variable | Notes |
|----------|----------|-------------|-------|
| 1 | Ollama | — | Local, no key needed. Set `OLLAMA_MODEL` to pick model |
| 2 | Gemini | `GEMINI_API_KEY` | Free tier available |
| 3 | Grok/xAI | `XAI_API_KEY` | Set `XAI_MODEL` to pick model |
| 4 | NVIDIA NIM | `NIM_API_KEY` | Set `NIM_MODEL` to pick model |
| 5 | OpenAI | `OPENAI_API_KEY` | Set `OPENAI_MODEL` to pick model |
| 6 | Anthropic | `ANTHROPIC_API_KEY` | Set `ANTHROPIC_MODEL` to pick model |
| 7 | None | — | Raw extracted text, no summarization |

Override auto-detection: set `KB_LLM_PROVIDER=gemini` (or any provider name).

**No LLM? No problem.** Without any provider, you still get clean extracted text from web sources — just without AI summarization.

## Storage Format

Knowledge bases are stored as plain files:

```
~/knowledgebases/
└── common-frog/
    ├── kb.json              # metadata + source index
    ├── 001_wikipedia.md     # extracted/summarized content
    ├── 002_amphibiaweb.md
    └── 003_nhm_uk.md
```

- **Readable** — open in any text editor
- **Portable** — copy, share, version control
- **No database** — just files

Change storage location: set `KB_ROOT=/your/path`.

## Configuration

All configuration is via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `KB_ROOT` | `~/knowledgebases` | Where to store knowledge bases |
| `KB_LLM_PROVIDER` | auto-detect | Force a specific LLM provider |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | first available | Ollama model to use |
| `GEMINI_API_KEY` | — | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model |
| `XAI_API_KEY` | — | xAI/Grok API key |
| `XAI_MODEL` | `grok-3-mini-fast` | Grok model |
| `NIM_API_KEY` | — | NVIDIA NIM API key |
| `NIM_MODEL` | `meta/llama-3.1-70b-instruct` | NIM model |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-20250514` | Anthropic model |

## How It Works

```
build_kb("common frog")
         │
         ▼
   [1] Search ── DuckDuckGo (no API key needed)
         │
         ▼
   [2] Filter ── remove duplicates, social media, paywalls
         │
         ▼
   [3] Extract ── trafilatura + BeautifulSoup fallback
         │
         ▼
   [4] Summarize ── LLM structures key facts (optional)
         │
         ▼
   [5] Store ── markdown files + JSON index
         │
         ▼
   [6] Report ── sources added, chars, provider used
```

## Background

I've been a solo IT guy at a healthcare facility for 30 years. Outpatient clinics, operating rooms, ultrasound, IVF, cytogenetics — a lot of specialized software, a lot of medical devices, a lot of documentation nobody reads until something breaks.

We recently decided to go deep on AI — hybrid setup with local models (Ollama on dedicated GPU servers) and cloud APIs for peak load. The goal is AI-assisted workflows across every department: clinical decision support, document processing, internal knowledge bases, the whole thing.

The problem: to build useful knowledge bases, I needed to process a massive amount of documentation — vendor manuals, clinical guidelines, regulatory docs, API references. I looked for a tool that could just take a topic and build a local knowledge base automatically. Searched GitHub, tried a few things. Nothing did exactly this — some tools search the web, some extract text, some store knowledge, but nothing tied it all together into one command.

So I described what I needed, and Claude Code built it. I want to be upfront about this: **the entire codebase was written by AI** (Claude Opus). I'm the one who had the idea, defined the requirements, tested it, and decided what stays and what goes — but every line of code was generated by the AI. I'm not a developer. I'm an IT guy who knows what he needs.

I've used a lot of open-source tools from GitHub over the years. This is my way of giving something back. If it helps someone in a similar situation — someone who needs to process a lot of documentation and wants a simple, local-first solution — then it was worth publishing.

## Requirements

- Python 3.10+
- `mcp>=1.2.0`
- `trafilatura>=1.6.0`
- `beautifulsoup4>=4.12.0`
- `requests>=2.28.0`

## License

MIT
