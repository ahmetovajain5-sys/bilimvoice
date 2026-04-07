from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class LectureBase(BaseModel):
    title: str

class LectureCreate(LectureBase):
    pass

class Lecture(LectureBase):
    id: int
    status: str
    transcription: Optional[str] = None
    summary: Optional[str] = None
    notes: Optional[str] = None
    quiz: Optional[str] = None
    language: Optional[str] = None
    target_language: Optional[str] = None
    translation: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
