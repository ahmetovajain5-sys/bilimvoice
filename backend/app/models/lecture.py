from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class Lecture(Base):
    __tablename__ = "lectures"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    file_path = Column(String, nullable=True)
    source_url = Column(String, nullable=True)
    file_type = Column(String)  # audio or video
    status = Column(String, default="pending")  # pending, processing, completed, error
    
    transcription = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    structured_text = Column(Text, nullable=True)
    quiz = Column(Text, nullable=True)
    
    language = Column(String, default="auto") # Source language
    target_language = Column(String, nullable=True) # Target language for translation
    translation = Column(Text, nullable=True) # Translated transcription
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    user_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="lectures")
