"""Tests for store module."""

import json
import os
import shutil
import tempfile

import pytest

from src.store import add_source, create_kb, delete_kb, get_kb, list_kbs, query_kb


@pytest.fixture(autouse=True)
def temp_kb_root(monkeypatch, tmp_path):
    """Use a temporary directory for all KB operations."""
    monkeypatch.setenv("KB_ROOT", str(tmp_path))
    return tmp_path


def test_create_kb(temp_kb_root):
    kb_dir = create_kb("Test Topic")
    assert kb_dir.exists()
    meta = json.loads((kb_dir / "kb.json").read_text())
    assert meta["topic"] == "Test Topic"
    assert meta["total_sources"] == 0


def test_list_kbs_empty(temp_kb_root):
    assert list_kbs() == []


def test_list_kbs_with_entries(temp_kb_root):
    create_kb("Topic One")
    create_kb("Topic Two")
    kbs = list_kbs()
    assert len(kbs) == 2


def test_get_kb(temp_kb_root):
    create_kb("My Topic")
    meta = get_kb("My Topic")
    assert meta is not None
    assert meta["topic"] == "My Topic"


def test_get_kb_not_found(temp_kb_root):
    assert get_kb("nonexistent") is None


def test_add_source(temp_kb_root):
    kb_dir = create_kb("Frogs")
    entry = add_source(
        kb_dir,
        url="https://example.com/frog",
        title="About Frogs",
        text="Frogs are amphibians that eat insects.",
        summarized=False,
    )
    assert entry["file"].endswith(".md")
    assert entry["chars"] > 0

    meta = get_kb("Frogs")
    assert meta["total_sources"] == 1


def test_query_kb(temp_kb_root):
    kb_dir = create_kb("Frogs")
    add_source(
        kb_dir,
        url="https://example.com/frog",
        title="About Frogs",
        text="Frogs are amphibians. They eat insects and worms. They live near water.",
    )
    add_source(
        kb_dir,
        url="https://example.com/habitat",
        title="Frog Habitat",
        text="Frogs prefer wet environments like ponds, marshes and streams.",
    )

    results = query_kb("frogs", "eat insects")
    assert len(results) >= 1
    assert results[0]["score"] > 0


def test_query_kb_no_match(temp_kb_root):
    kb_dir = create_kb("Frogs")
    add_source(kb_dir, url="https://x.com", title="T", text="Frogs live near water.")
    results = query_kb("frogs", "quantum physics")
    assert len(results) == 0


def test_delete_kb(temp_kb_root):
    create_kb("To Delete")
    assert delete_kb("To Delete") is True
    assert get_kb("To Delete") is None


def test_delete_kb_not_found(temp_kb_root):
    assert delete_kb("nonexistent") is False
