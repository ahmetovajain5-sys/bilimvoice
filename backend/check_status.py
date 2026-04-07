
import sys
import os
sys.path.append(os.getcwd())
from app.db.session import SessionLocal
from app.models.lecture import Lecture
from app.models.user import User

db = SessionLocal()
lecture = db.query(Lecture).filter(Lecture.id == 17).first()
if lecture:
    print(f"Status: {lecture.status}")
    print(f"Transcription length: {len(lecture.transcription) if lecture.transcription else 0}")
    print(f"Summary length: {len(lecture.summary) if lecture.summary else 0}")
    print(f"Notes: {lecture.notes}")
db.close()
