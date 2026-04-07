import os
import shutil
import asyncio
from pathlib import Path
from fastapi import UploadFile
import aiofiles
from app.core.config import settings
from app.services.storage import storage

import uuid

UPLOAD_DIR = Path("/app/uploads")  # Path inside Docker container

async def save_upload_file(upload_file: UploadFile) -> str:
    # Generate unique filename to avoid collisions
    ext = os.path.splitext(upload_file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{ext}"

    # Check if S3 is configured
    if settings.AWS_ACCESS_KEY_ID and settings.S3_BUCKET_NAME:
        # Run in thread pool to avoid blocking event loop
        loop = asyncio.get_running_loop()
        success = await loop.run_in_executor(
            None, 
            storage.upload_fileobj, 
            upload_file.file, 
            unique_filename
        )
        
        if success:
             return f"s3://{settings.S3_BUCKET_NAME}/{unique_filename}"
        # If S3 fails, fall back to local storage or raise error? 
        # For now, let's fall back to local storage with a warning or just proceed.
        # But usually we want consistency. Let's assume if S3 is configured, we want S3.
        # However, for robustness, we can fall back.

    # Local storage fallback
    # Create directory if it doesn't exist
    if not UPLOAD_DIR.exists():
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    
    file_path = UPLOAD_DIR / unique_filename
    
    # Reset file pointer if it was read for S3 (though upload_fileobj usually handles it)
    await upload_file.seek(0)

    async with aiofiles.open(file_path, 'wb') as out_file:
        while content := await upload_file.read(1024 * 1024):  # Read 1MB chunks
            await out_file.write(content)
            
    return str(file_path)
