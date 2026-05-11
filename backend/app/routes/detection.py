from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
import json
import time

from app.database import get_db, Upload, DetectionResult
from app.models.schemas import DetectionResponse
from app.services.image_detector import ImageDetector
from app.services.video_detector import VideoDetector
from app.utils.validators import validate_file_upload, get_unique_filename
from app.utils.storage import FileStorage

router = APIRouter(prefix="/api/detect", tags=["detection"])

# Initialize detectors
image_detector = ImageDetector()
video_detector = VideoDetector()

@router.post("/image")
async def detect_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
) -> DetectionResponse:
    """Detect deepfake in uploaded image"""
    start_time = time.time()

    # Validate file
    is_valid, error = validate_file_upload(file, "image")
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # Generate unique filename
        unique_filename = get_unique_filename(file.filename, "image")

        # Save file
        file_path = FileStorage.save_file(file, unique_filename)

        # Save to database
        db_upload = Upload(
            filename=unique_filename,
            original_filename=file.filename,
            file_type="image",
            file_path=file_path,
            file_size=FileStorage.get_file_size(file_path),
            processing_status="processing"
        )
        db.add(db_upload)
        db.commit()
        db.refresh(db_upload)

        # Run detection
        detection_result = image_detector.detect(file_path)

        # Save detection results
        risk_level = detection_result.get("risk_level", "unknown")
        is_deepfake = detection_result.get("is_deepfake", False)
        confidence = detection_result.get("confidence", 0.0)

        db_result = DetectionResult(
            upload_id=db_upload.id,
            file_type="image",
            is_deepfake=is_deepfake,
            confidence=confidence,
            risk_level=risk_level,
            details=json.dumps(detection_result)
        )
        db.add(db_result)

        # Update upload status
        db_upload.processing_status = "completed"
        db.commit()

        processing_time = time.time() - start_time

        return DetectionResponse(
            is_deepfake=is_deepfake,
            confidence=confidence,
            risk_level=risk_level,
            details=detection_result,
            processing_time=processing_time
        )

    except Exception as e:
        db.rollback()
        # Clean up file
        try:
            FileStorage.delete_file(file_path)
        except:
            pass
        raise HTTPException(status_code=500, detail=f"Detection error: {str(e)}")

@router.post("/video")
async def detect_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
) -> DetectionResponse:
    """Detect deepfake in uploaded video"""
    start_time = time.time()

    # Validate file
    is_valid, error = validate_file_upload(file, "video")
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # Generate unique filename
        unique_filename = get_unique_filename(file.filename, "video")

        # Save file
        file_path = FileStorage.save_file(file, unique_filename)

        # Save to database
        db_upload = Upload(
            filename=unique_filename,
            original_filename=file.filename,
            file_type="video",
            file_path=file_path,
            file_size=FileStorage.get_file_size(file_path),
            processing_status="processing"
        )
        db.add(db_upload)
        db.commit()
        db.refresh(db_upload)

        # Run detection
        detection_result = video_detector.detect(file_path)

        # Save detection results
        risk_level = detection_result.get("risk_level", "unknown")
        is_deepfake = detection_result.get("is_deepfake", False)
        confidence = detection_result.get("confidence", 0.0)

        db_result = DetectionResult(
            upload_id=db_upload.id,
            file_type="video",
            is_deepfake=is_deepfake,
            confidence=confidence,
            risk_level=risk_level,
            details=json.dumps(detection_result)
        )
        db.add(db_result)

        # Update upload status
        db_upload.processing_status = "completed"
        db.commit()

        processing_time = time.time() - start_time

        return DetectionResponse(
            is_deepfake=is_deepfake,
            confidence=confidence,
            risk_level=risk_level,
            details=detection_result,
            processing_time=processing_time
        )

    except Exception as e:
        db.rollback()
        # Clean up file
        try:
            FileStorage.delete_file(file_path)
        except:
            pass
        raise HTTPException(status_code=500, detail=f"Detection error: {str(e)}")
