
import sys
import os
# Add current directory to path so we can import app
sys.path.append(os.getcwd())

from app.db.session import SessionLocal
from app.models.lecture import Lecture
# Import User model to avoid InvalidRequestError for relationships
from app.models.user import User 
from app.worker import process_lecture

db = SessionLocal()
lecture_id = 17
lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()

if lecture:
    print(f"Resetting lecture {lecture_id} status from {lecture.status} to pending...")
    lecture.status = "pending"
    # Clear error notes if any
    if lecture.notes and str(lecture.notes).startswith("Error:"):
        lecture.notes = None
    db.commit()
    
    print("Triggering background task...")
    process_lecture.delay(lecture_id)
    print("Done.")
else:
    print(f"Lecture {lecture_id} not found.")
db.close()
