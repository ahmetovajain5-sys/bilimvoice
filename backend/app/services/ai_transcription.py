import google.generativeai as genai
from app.core.config import settings
import logging
import os
import json
from typing import Dict, Any
from app.services.media import split_audio

logger = logging.getLogger(__name__)

# Gemini File API limit is 2GB, but we still split large files for robustness and processing time
MAX_FILE_SIZE_BYTES = 200 * 1024 * 1024  # 200MB limit before splitting, just in case

async def transcribe_audio(file_path: str) -> Dict[str, Any]:
    """
    Transcribe audio file using Gemini 1.5 Flash.
    Handles large files by splitting them if necessary.
    Returns a dictionary with 'text' and 'language'.
    """
    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set. Using mock transcription.")
        return {
            "text": "Это пример транскрипции (Mock). GEMINI_API_KEY не установлен. В этом видео рассказывается о принципах квантовой механики.",
            "language": "ru"
        }
    
    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-flash-latest')
    
    try:
        file_size = os.path.getsize(file_path)
        
        if file_size > MAX_FILE_SIZE_BYTES:
            logger.info(f"File size {file_size} exceeds limit. Splitting...")
            # Split into 10-minute chunks
            chunks = split_audio(file_path, chunk_duration_sec=600)
            
            full_text = ""
            detected_language = "auto"
            
            for i, chunk_path in enumerate(chunks):
                logger.info(f"Transcribing chunk {i+1}/{len(chunks)}: {chunk_path}")
                
                # Upload file to Gemini
                uploaded_file = genai.upload_file(chunk_path)
                
                # Prompt for transcription and language detection
                prompt = """
                Transcribe the following audio file verbatim. 
                Also detect the main language of the audio.
                Return the result as a JSON object with keys: "text" (the transcription) and "language" (the 2-letter ISO language code, e.g. "en", "ru", "kk").
                Do not include Markdown formatting in the JSON output, just the raw JSON string.
                """
                
                response = model.generate_content([prompt, uploaded_file])
                
                # Parse JSON response
                try:
                    # Clean up response text if it contains markdown code blocks
                    response_text = response.text.replace('```json', '').replace('```', '').strip()
                    result = json.loads(response_text)
                    chunk_text = result.get("text", "")
                    if i == 0:
                        detected_language = result.get("language", "auto")
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse JSON from Gemini response: {response.text}")
                    chunk_text = response.text
                    if i == 0:
                        detected_language = "auto"

                full_text += chunk_text + " "
                
                # Cleanup uploaded file from Gemini (optional but good practice if not needed)
                # uploaded_file.delete() # SDK might not have explicit delete on the object wrapper immediately accessible or needed for free tier limits management manually
                
                # Cleanup chunk file
                try:
                    os.remove(chunk_path)
                except OSError:
                    pass
            
            # Cleanup chunks directory if empty
            try:
                chunks_dir = os.path.dirname(chunks[0])
                if not os.listdir(chunks_dir):
                    os.rmdir(chunks_dir)
            except OSError:
                pass
                
            return {
                "text": full_text.strip(),
                "language": detected_language
            }
            
        else:
            logger.info(f"Transcribing file: {file_path}")
            
            # Upload file to Gemini
            uploaded_file = genai.upload_file(file_path)
            
            # Prompt for transcription and language detection
            prompt = """
            Transcribe the following audio file verbatim. 
            Also detect the main language of the audio.
            Return the result as a JSON object with keys: "text" (the transcription) and "language" (the 2-letter ISO language code, e.g. "en", "ru", "kk").
            Do not include Markdown formatting in the JSON output, just the raw JSON string.
            """
            
            response = model.generate_content([prompt, uploaded_file])
            
            try:
                response_text = response.text.replace('```json', '').replace('```', '').strip()
                result = json.loads(response_text)
                return {
                    "text": result.get("text", ""),
                    "language": result.get("language", "auto")
                }
            except json.JSONDecodeError:
                logger.error(f"Failed to parse JSON from Gemini response: {response.text}")
                return {
                    "text": response.text,
                    "language": "auto"
                }
            
    except Exception as e:
        logger.error(f"Error in transcription: {e}")
        raise e
