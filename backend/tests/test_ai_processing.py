import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.ai_processing import (
    generate_summary,
    generate_notes,
    generate_quiz,
    translate_text,
    build_language_instruction,
    get_language_name,
    deduplicate_translated_text,
)


# ---------------------------------------------------------------------------
# Language helpers
# ---------------------------------------------------------------------------

class TestGetLanguageName:
    def test_known_code(self):
        assert get_language_name("ru") == "Russian"
        assert get_language_name("en") == "English"
        assert get_language_name("kk") == "Kazakh"

    def test_case_insensitive(self):
        assert get_language_name("RU") == "Russian"
        assert get_language_name("En") == "English"

    def test_unknown_code_returns_code(self):
        assert get_language_name("pt") == "pt"

    def test_auto_returns_empty(self):
        assert get_language_name("auto") == ""

    def test_none_returns_empty(self):
        assert get_language_name(None) == ""
        assert get_language_name("") == ""


class TestBuildLanguageInstruction:
    def test_russian(self):
        result = build_language_instruction("ru")
        assert "Russian" in result
        assert "MUST respond ONLY in Russian" in result

    def test_english(self):
        result = build_language_instruction("en")
        assert "English" in result
        assert "MUST respond ONLY in English" in result

    def test_auto_returns_empty(self):
        assert build_language_instruction("auto") == ""

    def test_none_returns_empty(self):
        assert build_language_instruction(None) == ""


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

class TestDeduplicateTranslatedText:
    def test_consecutive_duplicate_lines(self):
        # Lines without sentence-ending punctuation stay as separate lines
        text = "Line one\nLine one\nLine two"
        result = deduplicate_translated_text(text)
        assert result == "Line one\nLine two"

    def test_consecutive_duplicate_words_triple(self):
        text = "hello hello hello world"
        result = deduplicate_translated_text(text)
        assert "hello hello hello" not in result
        assert "world" in result

    def test_consecutive_duplicate_words_double_long(self):
        text = "quantum quantum mechanics"
        result = deduplicate_translated_text(text)
        assert result == "quantum mechanics"

    def test_short_word_double_not_removed(self):
        # Words shorter than 4 chars with only 2 repeats should stay
        text = "the the cat"
        result = deduplicate_translated_text(text)
        assert "the the" in result  # "the" is 3 chars, below threshold

    def test_consecutive_duplicate_sentences(self):
        text = "First sentence. First sentence. Second sentence."
        result = deduplicate_translated_text(text)
        assert result.count("First sentence.") == 1
        assert "Second sentence." in result

    def test_multiple_blank_lines_collapsed(self):
        text = "Para one.\n\n\n\nPara two."
        result = deduplicate_translated_text(text)
        assert "\n\n\n" not in result
        assert "Para one." in result
        assert "Para two." in result

    def test_empty_string(self):
        assert deduplicate_translated_text("") == ""

    def test_none_passthrough(self):
        assert deduplicate_translated_text(None) is None

    def test_no_duplication_unchanged(self):
        text = "The quick brown fox jumps over the lazy dog."
        assert deduplicate_translated_text(text) == text


# ---------------------------------------------------------------------------
# Gemini generation functions -- mock the model
# ---------------------------------------------------------------------------

def _make_mock_model():
    """Create a mock Gemini GenerativeModel with async generate_content."""
    model = MagicMock()
    response = MagicMock()
    response.text = "Mocked AI output."
    model.generate_content_async = AsyncMock(return_value=response)
    return model


class TestGenerateSummary:
    @pytest.mark.asyncio
    async def test_language_instruction_injected(self):
        mock_model = _make_mock_model()
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model):
            await generate_summary("Some lecture text", target_language="ru")

            # Verify model was called
            mock_model.generate_content_async.assert_called_once()
            prompt = mock_model.generate_content_async.call_args[0][0]

            # The prompt must contain the Russian language enforcement
            assert "MUST respond ONLY in Russian" in prompt

    @pytest.mark.asyncio
    async def test_no_language_gives_empty_instruction(self):
        mock_model = _make_mock_model()
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model):
            await generate_summary("Some lecture text", target_language=None)

            prompt = mock_model.generate_content_async.call_args[0][0]
            assert "MUST respond ONLY" not in prompt

    @pytest.mark.asyncio
    async def test_returns_model_output(self):
        mock_model = _make_mock_model()
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model):
            result = await generate_summary("Text", target_language="en")
            assert result == "Mocked AI output."

    @pytest.mark.asyncio
    async def test_no_api_key_returns_fallback(self):
        with patch("app.services.ai_processing.get_gemini_model", return_value=None):
            result = await generate_summary("Text")
            assert "not configured" in result.lower()


class TestGenerateNotes:
    @pytest.mark.asyncio
    async def test_language_instruction_injected(self):
        mock_model = _make_mock_model()
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model):
            await generate_notes("Some lecture text", target_language="kk")

            prompt = mock_model.generate_content_async.call_args[0][0]
            assert "MUST respond ONLY in Kazakh" in prompt

    @pytest.mark.asyncio
    async def test_no_api_key_returns_fallback(self):
        with patch("app.services.ai_processing.get_gemini_model", return_value=None):
            result = await generate_notes("Text")
            assert "not configured" in result.lower()


class TestGenerateQuiz:
    @pytest.mark.asyncio
    async def test_language_instruction_injected(self):
        mock_model = _make_mock_model()
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model):
            await generate_quiz("Some lecture text", target_language="en")

            prompt = mock_model.generate_content_async.call_args[0][0]
            assert "MUST respond ONLY in English" in prompt

    @pytest.mark.asyncio
    async def test_no_api_key_returns_fallback(self):
        with patch("app.services.ai_processing.get_gemini_model", return_value=None):
            result = await generate_quiz("Text")
            assert "not configured" in result.lower()


class TestTranslateText:
    @pytest.mark.asyncio
    async def test_target_language_in_prompt(self):
        mock_model = _make_mock_model()
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model):
            await translate_text("Hello world", target_language="Russian")

            prompt = mock_model.generate_content_async.call_args[0][0]
            assert "Russian" in prompt

    @pytest.mark.asyncio
    async def test_deduplication_applied(self):
        """Verify post-processing dedup runs on the merged translation output."""
        mock_model = MagicMock()
        call_count = 0

        async def side_effect(prompt):
            nonlocal call_count
            call_count += 1
            resp = MagicMock()
            if call_count == 1:
                resp.text = "First paragraph. Overlap sentence."
            else:
                resp.text = "Overlap sentence. Second paragraph."
            return resp

        mock_model.generate_content_async = side_effect

        # Mock split_text to guarantee two chunks
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model), \
             patch("app.services.ai_processing.split_text", return_value=["chunk A", "chunk B"]):
            result = await translate_text("any text", target_language="English")
            # "Overlap sentence." should appear only once after dedup
            assert result.count("Overlap sentence.") == 1

    @pytest.mark.asyncio
    async def test_no_api_key_returns_fallback(self):
        with patch("app.services.ai_processing.get_gemini_model", return_value=None):
            result = await translate_text("Text", "English")
            assert "not configured" in result.lower()


# ---------------------------------------------------------------------------
# Chunk merging
# ---------------------------------------------------------------------------

class TestChunkMerging:
    @pytest.mark.asyncio
    async def test_multiple_chunks_merged(self):
        """When split_text returns multiple chunks, all are processed and joined."""
        mock_model = MagicMock()
        call_index = 0

        async def side_effect(prompt):
            nonlocal call_index
            call_index += 1
            resp = MagicMock()
            resp.text = f"Chunk {call_index} output."
            return resp

        mock_model.generate_content_async = side_effect

        # Mock split_text directly to guarantee two chunks, since the default
        # chunk_size parameter is bound at import time and cannot be patched.
        with patch("app.services.ai_processing.get_gemini_model", return_value=mock_model), \
             patch("app.services.ai_processing.split_text", return_value=["chunk A", "chunk B"]):
            result = await generate_summary("any text", target_language="en")
            assert "Chunk 1 output." in result
            assert "Chunk 2 output." in result
