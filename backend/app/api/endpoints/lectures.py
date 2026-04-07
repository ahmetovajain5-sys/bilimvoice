from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import StreamingResponse
from typing import List, Optional
from sqlalchemy.orm import Session
from app.schemas import lecture as lecture_schema
from app.models.lecture import Lecture
from app.models.user import User
from app.services.upload import save_upload_file
from app.services.export import generate_lecture_pdf, generate_lecture_docx
from app.worker import process_lecture
from app.api import deps

router = APIRouter()

@router.post("/", response_model=lecture_schema.Lecture)
async def create_upload_lecture(
    title: str = Form(...),
    target_language: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    video_url: Optional[str] = Form(None),
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    if not file and not video_url:
        raise HTTPException(status_code=400, detail="Either file or video_url must be provided")
        
    file_path = None
    file_type = "video" # Default type for URL
    
    if file:
        # Save file
        file_path = await save_upload_file(file)
        file_type = file.content_type
    
    # Create DB entry
    db_lecture = Lecture(
        title=title,
        file_path=file_path,
        source_url=video_url,
        file_type=file_type,
        status="pending",
        target_language=target_language,
        user_id=current_user.id
    )
    db.add(db_lecture)
    db.commit()
    db.refresh(db_lecture)
    
    # Trigger background task
    process_lecture.delay(db_lecture.id)
    
    return db_lecture

@router.get("/", response_model=List[lecture_schema.Lecture])
def read_lectures(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    if current_user.is_superuser:
        lectures = db.query(Lecture).offset(skip).limit(limit).all()
    else:
        lectures = db.query(Lecture).filter(Lecture.user_id == current_user.id).offset(skip).limit(limit).all()
    return lectures

@router.get("/{lecture_id}", response_model=lecture_schema.Lecture)
def read_lecture(
    lecture_id: int, 
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if lecture is None:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if not current_user.is_superuser and lecture.user_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    return lecture

@router.delete("/{lecture_id}", response_model=lecture_schema.Lecture)
def delete_lecture(
    lecture_id: int, 
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if lecture is None:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if not current_user.is_superuser and lecture.user_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    
    db.delete(lecture)
    db.commit()
    return lecture

@router.get("/{lecture_id}/export/pdf")
def export_lecture_pdf(
    lecture_id: int, 
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if lecture is None:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if not current_user.is_superuser and lecture.user_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
        
    pdf_buffer = generate_lecture_pdf(lecture)
    
    return StreamingResponse(
        pdf_buffer, 
        media_type="application/pdf", 
        headers={
            "Content-Disposition": f"attachment; filename=lecture_{lecture_id}.pdf",
            "Access-Control-Expose-Headers": "Content-Disposition"
        }
    )

@router.get("/{lecture_id}/export/docx")
def export_lecture_docx(
    lecture_id: int, 
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if lecture is None:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if not current_user.is_superuser and lecture.user_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
        
    docx_buffer = generate_lecture_docx(lecture)
    
    return StreamingResponse(
        docx_buffer, 
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=lecture_{lecture_id}.docx",
            "Access-Control-Expose-Headers": "Content-Disposition"
        }
    )
