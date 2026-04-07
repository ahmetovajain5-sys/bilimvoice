import google.generativeai as genai
from app.core.config import settings
from app.core.prompts import (
    SUMMARY_SYSTEM_PROMPT, SUMMARY_USER_PROMPT,
    NOTES_SYSTEM_PROMPT, NOTES_USER_PROMPT,
    TRANSLATION_SYSTEM_PROMPT, TRANSLATION_USER_PROMPT,
    QUIZ_SYSTEM_PROMPT, QUIZ_USER_PROMPT
)
import logging
import asyncio
import re
from typing import List

logger = logging.getLogger(__name__)

MAX_CHUNK_SIZE = 12000

# Maps ISO 639-1 codes to full language names for use in prompts
LANGUAGE_MAP = {
    "ru": "Russian",
    "en": "English",
    "kk": "Kazakh",
    "uk": "Ukrainian",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "tr": "Turkish",
    "zh": "Chinese",
    "ar": "Arabic",
    "ko": "Korean",
    "ja": "Japanese",
}


def get_language_name(lang_code: str) -> str:
    """Convert an ISO language code to a full name. Falls back to the code itself."""
    if not lang_code or lang_code == "auto":
        return ""
    return LANGUAGE_MAP.get(lang_code.lower(), lang_code)


def build_language_instruction(lang_code: str) -> str:
    """
    Build an explicit language enforcement directive for AI prompts.
    Returns an empty string only when the language is truly unknown.
    """
    name = get_language_name(lang_code)
    if not name:
        return ""
    return (
        f"IMPORTANT: You MUST respond ONLY in {name}. "
        f"Do not switch to any other language. "
        f"All headings, explanations, and content must be entirely in {name}."
    )


def clean_text(text: str) -> str:
    """Basic text cleaning: removes excessive whitespace and normalization."""
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' +', ' ', text)
    return text.strip()


def split_text(text: str, chunk_size: int = MAX_CHUNK_SIZE) -> List[str]:
    """
    Splits text into chunks of specified size, respecting sentence boundaries where possible.
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    current_chunk = ""

    paragraphs = text.split('\n')

    for paragraph in paragraphs:
        if len(current_chunk) + len(paragraph) < chunk_size:
            current_chunk += paragraph + "\n"
        else:
            if len(paragraph) > chunk_size:
                sentences = paragraph.split('. ')
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) < chunk_size:
                        current_chunk += sentence + ". "
                    else:
                        if current_chunk:
                            chunks.append(current_chunk)
                        current_chunk = sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = paragraph + "\n"

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def deduplicate_translated_text(text: str) -> str:
    """
    Remove duplicated content from translated text that was assembled from
    independently translated chunks.

    Handles four types of duplication:
    1. Consecutive duplicate lines (exact match)
    2. Consecutive duplicate words within a line ("hello hello hello" -> "hello")
    3. Consecutive duplicate sentences within a paragraph
    4. Overlapping sentences across chunk boundaries (last sentence of one
       paragraph equals first sentence of the next)
    """
    if not text:
        return text

    # 1. Remove consecutive duplicate lines
    lines = text.split('\n')
    deduped_lines = []
    prev_line = None
    for line in lines:
        stripped = line.strip()
        if stripped == "" and (prev_line == "" if prev_line is not None else False):
            continue
        if stripped and stripped == prev_line:
            continue
        deduped_lines.append(line)
        prev_line = stripped
    text = '\n'.join(deduped_lines)

    # 2. Remove consecutive duplicate words (e.g. "hello hello hello" -> "hello")
    text = re.sub(r'\b(\w+)(\s+\1){2,}\b', r'\1', text)  # 3+ repeats
    text = re.sub(r'\b(\w{4,})(\s+\1)\b', r'\1', text)    # 2 repeats for words 4+ chars

    # Helper: split a paragraph into sentences
    def _split_sentences(paragraph: str) -> list:
        return re.split(r'(?<=[.!?])\s+', paragraph)

    # 3. Remove consecutive duplicate sentences within each paragraph
    def dedup_sentences(paragraph: str) -> str:
        parts = _split_sentences(paragraph)
        if len(parts) <= 1:
            return paragraph
        result = [parts[0]]
        for part in parts[1:]:
            if part.strip() != result[-1].strip():
                result.append(part)
        return ' '.join(result)

    paragraphs = text.split('\n\n')
    paragraphs = [dedup_sentences(p) for p in paragraphs]

    # 4. Remove overlap across paragraph (chunk) boundaries:
    #    if the last sentence of paragraph N equals the first sentence
    #    of paragraph N+1, drop it from paragraph N+1.
    for i in range(1, len(paragraphs)):
        prev_sentences = _split_sentences(paragraphs[i - 1])
        curr_sentences = _split_sentences(paragraphs[i])
        if len(prev_sentences) > 0 and len(curr_sentences) > 0:
            if prev_sentences[-1].strip() == curr_sentences[0].strip():
                paragraphs[i] = ' '.join(curr_sentences[1:]) if len(curr_sentences) > 1 else ''

    # Filter out empty paragraphs left after overlap removal
    paragraphs = [p for p in paragraphs if p.strip()]
    text = '\n\n'.join(paragraphs)

    return text.strip()


async def process_chunk(model, system_prompt: str, user_prompt_template: str, text_chunk: str, **kwargs) -> str:
    """Process a single chunk of text with Gemini API."""
    try:
        logger.info(f"Processing chunk of size {len(text_chunk)} chars with Gemini")

        full_prompt = f"{system_prompt.format(**kwargs)}\n\n{user_prompt_template.format(text=text_chunk, **kwargs)}"

        response = await model.generate_content_async(full_prompt)
        content = response.text

        logger.info(f"Chunk processed. Output size: {len(content)} chars")
        return content
    except Exception as e:
        logger.error(f"Error processing chunk: {e}")
        return f"[Error processing part: {e}]"


def get_gemini_model():
    if not settings.GEMINI_API_KEY:
        return None
    genai.configure(api_key=settings.GEMINI_API_KEY)
    return genai.GenerativeModel('gemini-flash-latest')


async def generate_summary(text: str, target_language: str = None) -> str:
    """Generate summary using Gemini."""
    model = get_gemini_model()
    if not model:
        return "API key not configured. Cannot generate summary."

    text = clean_text(text)
    chunks = split_text(text)

    lang_instruction = build_language_instruction(target_language)

    results = []
    for i, chunk in enumerate(chunks):
        logger.info(f"Generating summary for chunk {i+1}/{len(chunks)}")
        content = await process_chunk(
            model, SUMMARY_SYSTEM_PROMPT, SUMMARY_USER_PROMPT, chunk,
            language_instruction=lang_instruction
        )
        results.append(content)

    return "\n\n".join(results)


async def generate_notes(text: str, target_language: str = None) -> str:
    """Generate study notes using Gemini."""
    model = get_gemini_model()
    if not model:
        return "API key not configured. Cannot generate notes."

    text = clean_text(text)
    chunks = split_text(text)

    lang_instruction = build_language_instruction(target_language)

    results = []
    for i, chunk in enumerate(chunks):
        logger.info(f"Generating notes for chunk {i+1}/{len(chunks)}")
        content = await process_chunk(
            model, NOTES_SYSTEM_PROMPT, NOTES_USER_PROMPT, chunk,
            language_instruction=lang_instruction
        )
        results.append(content)

    return "\n\n".join(results)


async def generate_quiz(text: str, target_language: str = None) -> str:
    """Generate quiz using Gemini."""
    model = get_gemini_model()
    if not model:
        return "API key not configured. Cannot generate quiz."

    text = clean_text(text)
    chunks = split_text(text)

    lang_instruction = build_language_instruction(target_language)

    results = []
    for i, chunk in enumerate(chunks):
        logger.info(f"Generating quiz for chunk {i+1}/{len(chunks)}")
        content = await process_chunk(
            model, QUIZ_SYSTEM_PROMPT, QUIZ_USER_PROMPT, chunk,
            language_instruction=lang_instruction
        )
        results.append(content)

    return "\n\n".join(results)


async def translate_text(text: str, target_language: str) -> str:
    """Translate text using Gemini, with post-processing to remove duplications."""
    model = get_gemini_model()
    if not model:
        return f"API key not configured. Cannot translate to {target_language}."

    text = clean_text(text)
    chunks = split_text(text)

    results = []
    for i, chunk in enumerate(chunks):
        logger.info(f"Translating chunk {i+1}/{len(chunks)} to {target_language}")
        content = await process_chunk(
            model,
            TRANSLATION_SYSTEM_PROMPT,
            TRANSLATION_USER_PROMPT,
            chunk,
            target_language=target_language
        )
        results.append(content)

    merged = "\n\n".join(results)

    # Post-process: remove duplicated content from chunk boundaries
    return deduplicate_translated_text(merged)
