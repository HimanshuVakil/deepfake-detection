import os
from fastapi import UploadFile

from app.config import settings

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/x-msvideo", "video/x-matroska"}
ALLOWED_AUDIO_TYPES = {"audio/mpeg", "audio/wav", "audio/ogg", "audio/flac"}

def validate_file_upload(file: UploadFile, file_type: str) -> tuple[bool, str]:
    """
    Validate uploaded file based on type and size.
    Returns: (is_valid, error_message)
    """
    # Check file size
    if file.size and file.size > settings.MAX_FILE_SIZE:
        return False, f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE / 1024 / 1024}MB"

    # Check content type
    if file_type == "image":
        if file.content_type not in ALLOWED_IMAGE_TYPES:
            return False, f"Invalid image type. Allowed: {', '.join(ALLOWED_IMAGE_TYPES)}"
    elif file_type == "video":
        if file.content_type not in ALLOWED_VIDEO_TYPES:
            return False, f"Invalid video type. Allowed: {', '.join(ALLOWED_VIDEO_TYPES)}"
    elif file_type == "audio":
        if file.content_type not in ALLOWED_AUDIO_TYPES:
            return False, f"Invalid audio type. Allowed: {', '.join(ALLOWED_AUDIO_TYPES)}"
    else:
        return False, f"Unknown file type: {file_type}"

    return True, ""

def get_file_extension(filename: str) -> str:
    """Get file extension"""
    return os.path.splitext(filename)[1].lower()

def get_unique_filename(filename: str, file_type: str) -> str:
    """Generate unique filename with timestamp"""
    import time
    base_name = os.path.splitext(filename)[0]
    ext = get_file_extension(filename)
    timestamp = int(time.time())
    return f"{file_type}_{timestamp}_{base_name}{ext}"
