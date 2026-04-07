import ffmpeg
import os
from pathlib import Path
import logging
import yt_dlp
import uuid
from typing import List

logger = logging.getLogger(__name__)

def download_media(url: str, output_dir: str = "uploads") -> str:
    """
    Downloads media from a URL using yt-dlp.
    Returns the path to the downloaded file.
    """
    try:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        filename = f"{uuid.uuid4()}"
        output_template = os.path.join(output_dir, f"{filename}.%(ext)s")
        
        ydl_opts = {
            'format': 'bestaudio/best', # Prefer audio since we transcribe it
            'outtmpl': output_template,
            'noplaylist': True,
            'quiet': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            downloaded_filename = ydl.prepare_filename(info)
            return downloaded_filename
            
    except Exception as e:
        logger.error(f"Error downloading media: {e}")
        raise e

def extract_audio(input_path: str) -> str:
    """
    Extracts audio from a video file or converts audio to a standard format (mp3).
    Returns the path to the extracted audio file.
    """
    try:
        input_file = Path(input_path)
        output_path = input_file.with_suffix('.mp3')
        
        # If it's already mp3, just return it (or verify it)
        if input_file.suffix.lower() == '.mp3':
            return str(input_path)

        stream = ffmpeg.input(str(input_file))
        stream = ffmpeg.output(stream, str(output_path), acodec='libmp3lame', q=4, loglevel="error")
        ffmpeg.run(stream, overwrite_output=True)
        
        return str(output_path)
    except ffmpeg.Error as e:
        logger.error(f"FFmpeg error: {e.stderr.decode() if e.stderr else str(e)}")
        raise e
    except Exception as e:
        logger.error(f"Error extracting audio: {e}")
        raise e

def split_audio(input_path: str, chunk_duration_sec: int = 600) -> List[str]:
    """
    Splits audio into chunks of specified duration.
    Returns list of paths to chunk files.
    """
    try:
        input_file = Path(input_path)
        output_dir = input_file.parent / f"{input_file.stem}_chunks"
        if not output_dir.exists():
            output_dir.mkdir(exist_ok=True)
        
        output_pattern = output_dir / "chunk_%03d.mp3"
        
        # Use segment muxer to split
        # ffmpeg -i input.mp3 -f segment -segment_time 600 -c copy out%03d.mp3
        # Note: input needs to be re-encoded to ensure keyframes at split points if strict timing is needed,
        # but c='copy' is faster. For Whisper, slight inexactness is usually fine.
        # To be safer, we re-encode to mp3.
        stream = ffmpeg.input(str(input_file))
        stream = ffmpeg.output(
            stream, 
            str(output_pattern), 
            f="segment", 
            segment_time=chunk_duration_sec, 
            acodec='libmp3lame',
            loglevel="error"
        )
        ffmpeg.run(stream, overwrite_output=True)
        
        # Return sorted list of files
        chunks = sorted([str(p) for p in output_dir.glob("chunk_*.mp3")])
        logger.info(f"Split audio into {len(chunks)} chunks")
        return chunks
    except ffmpeg.Error as e:
        logger.error(f"FFmpeg split error: {e.stderr.decode() if e.stderr else str(e)}")
        raise e
    except Exception as e:
        logger.error(f"Error splitting audio: {e}")
        raise e
