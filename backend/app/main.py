from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import json
import time
from datetime import datetime
from app.config import settings
from app.database import get_db, engine, Base, Upload, DetectionResult
from app.models.schemas import UploadResponse, DetectionResponse, ErrorResponse
from app.utils.validators import validate_file_upload, get_unique_filename
from app.utils.storage import FileStorage
from app.routes.detection import router as detection_router
from app.routes.social_media import router as social_media_router

# Create tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Deepfake Detection API",
    description="API for detecting deepfakes in videos, images, and audio",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure upload directory exists
FileStorage.ensure_upload_dir()

# Serve downloaded social media files as static assets
import os
os.makedirs("uploads/social_media", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Deepfake Detection API",
        "version": "1.0.0",
        "endpoints": [
            "POST /api/upload/image - Upload image for detection",
            "POST /api/upload/video - Upload video for detection",
            "POST /api/upload/audio - Upload audio for detection",
            "POST /api/detect/image - Detect deepfake in image",
            "POST /api/detect/video - Detect deepfake in video",
            "POST /api/detect/audio - Detect deepfake in audio",
            "GET /api/results/{id} - Get detection results",
            "GET /api/uploads - Get all uploads",
            "POST /api/social-media/initialize - Initialize Instagram connection",
            "POST /api/social-media/search - Search social media",
            "POST /api/social-media/analyze/{search_id} - Analyze search results",
            "GET /api/social-media/alerts - Get deepfake alerts",
            "GET /api/social-media/searches - Get search history",
            "GET /api/social-media/search/{search_id}/media - Get media for search",
            "GET /api/social-media/stats - Get statistics",
        ]
    }

@app.post("/api/upload/image", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload an image for deepfake detection"""
    # Validate file
    is_valid, error = validate_file_upload(file, "image")
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # Generate unique filename
        unique_filename = get_unique_filename(file.filename, "image")

        # Save file
        file_path = FileStorage.save_file(file, unique_filename)

        # Get file size
        file_size = FileStorage.get_file_size(file_path)

        # Save to database
        db_upload = Upload(
            filename=unique_filename,
            original_filename=file.filename,
            file_type="image",
            file_path=file_path,
            file_size=file_size,
            processing_status="uploaded"
        )
        db.add(db_upload)
        db.commit()
        db.refresh(db_upload)

        return UploadResponse.from_orm(db_upload)

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.post("/api/upload/video", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a video for deepfake detection"""
    # Validate file
    is_valid, error = validate_file_upload(file, "video")
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # Generate unique filename
        unique_filename = get_unique_filename(file.filename, "video")

        # Save file
        file_path = FileStorage.save_file(file, unique_filename)

        # Get file size
        file_size = FileStorage.get_file_size(file_path)

        # Save to database
        db_upload = Upload(
            filename=unique_filename,
            original_filename=file.filename,
            file_type="video",
            file_path=file_path,
            file_size=file_size,
            processing_status="uploaded"
        )
        db.add(db_upload)
        db.commit()
        db.refresh(db_upload)

        return UploadResponse.from_orm(db_upload)

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.post("/api/upload/audio", response_model=UploadResponse)
async def upload_audio(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload an audio file for deepfake detection"""
    # Validate file
    is_valid, error = validate_file_upload(file, "audio")
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # Generate unique filename
        unique_filename = get_unique_filename(file.filename, "audio")

        # Save file
        file_path = FileStorage.save_file(file, unique_filename)

        # Get file size
        file_size = FileStorage.get_file_size(file_path)

        # Save to database
        db_upload = Upload(
            filename=unique_filename,
            original_filename=file.filename,
            file_type="audio",
            file_path=file_path,
            file_size=file_size,
            processing_status="uploaded"
        )
        db.add(db_upload)
        db.commit()
        db.refresh(db_upload)

        return UploadResponse.from_orm(db_upload)

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.get("/api/uploads")
async def get_uploads(db: Session = Depends(get_db)):
    """Get all uploads with their detection results"""
    uploads = db.query(Upload).all()
    results = []

    for upload in uploads:
        detection = db.query(DetectionResult).filter(
            DetectionResult.upload_id == upload.id
        ).first()

        result = {
            "id": upload.id,
            "filename": upload.filename,
            "original_filename": upload.original_filename,
            "file_type": upload.file_type,
            "file_size": upload.file_size,
            "uploaded_at": upload.uploaded_at,
            "processing_status": upload.processing_status,
            "detection": {
                "is_deepfake": detection.is_deepfake if detection else None,
                "confidence": detection.confidence if detection else None,
                "risk_level": detection.risk_level if detection else None,
            } if detection else None
        }
        results.append(result)

    return results

@app.get("/api/results/{upload_id}")
async def get_results(upload_id: int, db: Session = Depends(get_db)):
    """Get detection results for a specific upload"""
    upload = db.query(Upload).filter(Upload.id == upload_id).first()
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")

    detection = db.query(DetectionResult).filter(
        DetectionResult.upload_id == upload_id
    ).first()

    if not detection:
        return {
            "id": upload.id,
            "filename": upload.filename,
            "file_type": upload.file_type,
            "processing_status": upload.processing_status,
            "detection": None
        }

    return {
        "id": upload.id,
        "filename": upload.filename,
        "file_type": upload.file_type,
        "processing_status": upload.processing_status,
        "detection": {
            "is_deepfake": detection.is_deepfake,
            "confidence": detection.confidence,
            "risk_level": detection.risk_level,
            "details": json.loads(detection.details) if detection.details else {}
        }
    }

# Include detection routes
app.include_router(detection_router)
app.include_router(social_media_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
