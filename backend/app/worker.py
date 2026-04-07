import time
import asyncio
import os
from pathlib import Path
from celery import Celery
from asgiref.sync import async_to_sync
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.lecture import Lecture
from app.models.user import User  # Import User to ensure SQLAlchemy registry is populated
from app.services.ai_transcription import transcribe_audio
from app.services.ai_processing import (
    generate_summary,
    generate_notes,
    generate_quiz,
    translate_text
)
from app.services.media import extract_audio, download_media
from app.services.storage import storage

celery_app = Celery(
    "worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

@celery_app.task(name="process_lecture")
def process_lecture(lecture_id: int):
    db = SessionLocal()
    lecture = None
    temp_download_path = None
    
    try:
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            return "Lecture not found"
        
        # Update status to processing
        lecture.status = "processing"
        db.commit()
        
        # 0. Media Processing (Download if needed, then Extract Audio)
        if lecture.source_url and not lecture.file_path:
             try:
                 # Download to 'uploads' directory
                 lecture.file_path = download_media(lecture.source_url, output_dir="uploads")
                 db.commit()
             except Exception as e:
                 lecture.status = "error"
                 lecture.notes = f"Failed to download media: {str(e)}"
                 db.commit()
                 return f"Failed to download media: {str(e)}"

        # Handle S3 paths
        local_file_path = lecture.file_path
        
        if local_file_path and local_file_path.startswith("s3://"):
             try:
                 # s3://bucket/key
                 parts = local_file_path.replace("s3://", "").split("/", 1)
                 if len(parts) == 2:
                     bucket, key = parts
                     # Download to temp
                     temp_dir = Path("/app/temp_downloads")
                     temp_dir.mkdir(exist_ok=True, parents=True)
                     temp_download_path = str(temp_dir / os.path.basename(key))
                     
                     if storage.download_file(key, temp_download_path):
                         local_file_path = temp_download_path
                     else:
                         raise Exception("Failed to download file from S3")
             except Exception as e:
                 lecture.status = "error"
                 lecture.notes = f"S3 Download Error: {str(e)}"
                 db.commit()
                 return f"S3 Download Error: {str(e)}"

        # This will be synchronous as ffmpeg-python runs a subprocess
        audio_path = extract_audio(local_file_path)

        # 1. Transcription (Whisper)
        # Note: We need to run async functions in sync Celery task
        # Using async_to_sync wrapper
        transcription_data = async_to_sync(transcribe_audio)(audio_path)
        
        if isinstance(transcription_data, dict):
            transcription_text = transcription_data.get("text", "")
            detected_language = transcription_data.get("language", "auto")
        else:
            transcription_text = str(transcription_data)
            detected_language = "auto"
            
        lecture.transcription = transcription_text
        lecture.language = detected_language
        db.commit()

        # Determine language for content generation.
        # Use the detected source language so summaries/notes/quiz match the lecture.
        # Fall back to "ru" when detection fails, since most lectures are in Russian.
        generation_language = detected_language
        if not generation_language or generation_language == "auto":
            generation_language = "ru"

        # 2. Summary (GPT)
        summary_result = async_to_sync(generate_summary)(transcription_text, generation_language)
        lecture.summary = summary_result
        
        # 3. Notes (GPT)
        notes_result = async_to_sync(generate_notes)(transcription_text, generation_language)
        lecture.notes = notes_result

        # 4. Quiz (GPT)
        quiz_result = async_to_sync(generate_quiz)(transcription_text, generation_language)
        lecture.quiz = quiz_result

        # 5. Translation (GPT) - Optional
        if lecture.target_language:
             translation_result = async_to_sync(translate_text)(transcription_text, lecture.target_language)
             lecture.translation = translation_result

        lecture.status = "completed"
        
        db.commit()
        return f"Lecture {lecture_id} processed successfully"
        
    except Exception as e:
        if lecture:
            lecture.status = "error"
            # Log error in notes for debugging
            lecture.notes = f"Error: {str(e)}" 
            db.commit()
        return f"Error processing lecture: {str(e)}"
    finally:
        # Cleanup temp download
        if temp_download_path and os.path.exists(temp_download_path):
            try:
                os.remove(temp_download_path)
            except:
                pass
        db.close()
