"""
Tests for pure utility functions in ai_processing that require no API mocking.
Can be run standalone: python -m pytest tests/test_ai_utils.py -v
"""
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.ai_processing import (
    split_text,
    clean_text,
    deduplicate_translated_text,
    get_language_name,
    build_language_instruction,
)


# ---------------------------------------------------------------------------
# clean_text
# ---------------------------------------------------------------------------

def test_clean_text_collapses_whitespace():
    raw = "Hello   world.\n\n\nThis is a test."
    assert clean_text(raw) == "Hello world.\n\nThis is a test."


def test_clean_text_strips_edges():
    assert clean_text("  hello  ") == "hello"


def test_clean_text_empty():
    assert clean_text("") == ""


# ---------------------------------------------------------------------------
# split_text
# ---------------------------------------------------------------------------

def test_split_text_short_passthrough():
    text = "Short text."
    chunks = split_text(text, chunk_size=1000)
    assert chunks == [text]


def test_split_text_respects_chunk_size():
    text = "Sentence one. " * 100 + "\n" + "Sentence two. " * 100
    chunks = split_text(text, chunk_size=100)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 100


def test_split_text_preserves_all_content():
    words = ["word"] * 500
    text = " ".join(words)
    chunks = split_text(text, chunk_size=200)
    merged = "".join(chunks)
    # Every word should still be present
    assert merged.count("word") == 500


# ---------------------------------------------------------------------------
# deduplicate_translated_text
# ---------------------------------------------------------------------------

def test_dedup_consecutive_lines():
    # Non-punctuated lines: dedup removes the duplicate, keeps structure
    assert deduplicate_translated_text("Line A\nLine A\nLine B") == "Line A\nLine B"


def test_dedup_triple_word():
    result = deduplicate_translated_text("hello hello hello world")
    assert "hello hello hello" not in result
    assert "world" in result


def test_dedup_double_long_word():
    assert deduplicate_translated_text("quantum quantum mechanics") == "quantum mechanics"


def test_dedup_sentences():
    text = "First. First. Second."
    result = deduplicate_translated_text(text)
    assert result.count("First.") == 1
    assert "Second." in result


def test_dedup_blank_line_collapse():
    result = deduplicate_translated_text("A\n\n\n\nB")
    assert "\n\n\n" not in result


def test_dedup_none():
    assert deduplicate_translated_text(None) is None


def test_dedup_empty():
    assert deduplicate_translated_text("") == ""


def test_dedup_no_change():
    text = "The quick brown fox."
    assert deduplicate_translated_text(text) == text


# ---------------------------------------------------------------------------
# get_language_name
# ---------------------------------------------------------------------------

def test_language_name_known():
    assert get_language_name("ru") == "Russian"
    assert get_language_name("en") == "English"
    assert get_language_name("kk") == "Kazakh"


def test_language_name_unknown_passthrough():
    assert get_language_name("pt") == "pt"


def test_language_name_auto():
    assert get_language_name("auto") == ""


def test_language_name_none():
    assert get_language_name(None) == ""


# ---------------------------------------------------------------------------
# build_language_instruction
# ---------------------------------------------------------------------------

def test_instruction_contains_language():
    result = build_language_instruction("ru")
    assert "Russian" in result
    assert "MUST" in result


def test_instruction_empty_for_auto():
    assert build_language_instruction("auto") == ""


def test_instruction_empty_for_none():
    assert build_language_instruction(None) == ""


# ---------------------------------------------------------------------------
# Runnable standalone
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import pytest as _pytest
    _pytest.main([__file__, "-v"])
