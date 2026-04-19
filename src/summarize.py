"""LLM summarization with auto-detect provider chain."""

from __future__ import annotations

import json
import os
import sys
import urllib.request


def summarize(text: str, topic: str, provider: str | None = None) -> str | None:
    """
    Summarize extracted text into structured knowledge about a topic.
    Auto-detects available LLM provider if not specified.
    Returns structured markdown or None if no provider available.
    """
    if provider:
        return _call_provider(provider, text, topic)

    # Auto-detect chain
    for name, detector in _DETECT_CHAIN:
        if detector():
            result = _call_provider(name, text, topic)
            if result:
                return result

    return None


_SUMMARY_PROMPT = """You are a knowledge extraction assistant. Extract key facts and information about "{topic}" from the following text.

Rules:
- Output structured markdown with clear headers (##)
- Include only factual, verified information from the source
- Organize by subtopics (e.g., ## Description, ## Habitat, ## Diet, etc.)
- Be concise but comprehensive
- Do not add information not present in the source text
- Do not include navigation, ads, or irrelevant content

Source text:
{text}"""


def _build_prompt(text: str, topic: str) -> str:
    # Limit input to avoid token overflow
    max_chars = 6000
    trimmed = text[:max_chars] if len(text) > max_chars else text
    return _SUMMARY_PROMPT.format(topic=topic, text=trimmed)


# -- Provider implementations --


def _ollama_available() -> bool:
    try:
        url = os.environ.get("OLLAMA_URL", "http://localhost:11434")
        req = urllib.request.Request(f"{url}/api/tags")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read())
            return len(data.get("models", [])) > 0
    except Exception:
        return False


def _call_ollama(text: str, topic: str) -> str | None:
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    model = os.environ.get("OLLAMA_MODEL", "")

    if not model:
        # Pick first available model
        try:
            req = urllib.request.Request(f"{url}/api/tags")
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read())
                models = data.get("models", [])
                if not models:
                    return None
                model = models[0]["name"]
        except Exception:
            return None

    payload = {
        "model": model,
        "prompt": _build_prompt(text, topic),
        "stream": False,
        "options": {"num_predict": 4096, "temperature": 0.1},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{url}/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
            return result.get("response", "")
    except Exception as e:
        print(f"  [ollama] error: {e}", file=sys.stderr)
        return None


def _openai_compatible(
    api_key: str, base_url: str, model: str, text: str, topic: str
) -> str | None:
    """Call any OpenAI-compatible API (Grok, NIM, OpenAI)."""
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": _build_prompt(text, topic)},
        ],
        "max_tokens": 4096,
        "temperature": 0.1,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
            return result["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"  [openai-compat] error: {e}", file=sys.stderr)
        return None


def _gemini_available() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def _call_gemini(text: str, topic: str) -> str | None:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return None

    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    payload = {
        "contents": [{"parts": [{"text": _build_prompt(text, topic)}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 4096},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
            candidates = result.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts:
                    return parts[0].get("text", "")
        return None
    except Exception as e:
        print(f"  [gemini] error: {e}", file=sys.stderr)
        return None


def _xai_available() -> bool:
    return bool(os.environ.get("XAI_API_KEY"))


def _call_xai(text: str, topic: str) -> str | None:
    api_key = os.environ.get("XAI_API_KEY", "")
    model = os.environ.get("XAI_MODEL", "grok-3-mini-fast")
    return _openai_compatible(
        api_key, "https://api.x.ai/v1", model, text, topic
    )


def _nim_available() -> bool:
    return bool(os.environ.get("NIM_API_KEY"))


def _call_nim(text: str, topic: str) -> str | None:
    api_key = os.environ.get("NIM_API_KEY", "")
    model = os.environ.get("NIM_MODEL", "meta/llama-3.1-70b-instruct")
    return _openai_compatible(
        api_key, "https://integrate.api.nvidia.com/v1", model, text, topic
    )


def _openai_available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def _call_openai(text: str, topic: str) -> str | None:
    api_key = os.environ.get("OPENAI_API_KEY", "")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    return _openai_compatible(
        api_key, "https://api.openai.com/v1", model, text, topic
    )


def _anthropic_available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _call_anthropic(text: str, topic: str) -> str | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

    payload = {
        "model": model,
        "max_tokens": 4096,
        "messages": [
            {"role": "user", "content": _build_prompt(text, topic)},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=data,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
            content = result.get("content", [])
            if content:
                return content[0].get("text", "")
        return None
    except Exception as e:
        print(f"  [anthropic] error: {e}", file=sys.stderr)
        return None


def _call_provider(name: str, text: str, topic: str) -> str | None:
    providers = {
        "ollama": _call_ollama,
        "gemini": _call_gemini,
        "xai": _call_xai,
        "grok": _call_xai,
        "nim": _call_nim,
        "openai": _call_openai,
        "anthropic": _call_anthropic,
    }
    fn = providers.get(name.lower())
    if fn:
        return fn(text, topic)
    return None


def get_active_provider() -> str | None:
    """Return the name of the first available provider, or None."""
    for name, detector in _DETECT_CHAIN:
        if detector():
            return name
    return None


# Detection chain — order matters
_DETECT_CHAIN: list[tuple[str, callable]] = [
    ("ollama", _ollama_available),
    ("gemini", _gemini_available),
    ("xai", _xai_available),
    ("nim", _nim_available),
    ("openai", _openai_available),
    ("anthropic", _anthropic_available),
]
