import os
import shutil
from pathlib import Path
from fastapi import UploadFile

from app.config import settings

class FileStorage:
    """Handle file storage operations"""

    @staticmethod
    def save_file(file: UploadFile, unique_filename: str) -> str:
        """
        Save uploaded file to disk.
        Returns: file path
        """
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            return file_path
        except Exception as e:
            raise Exception(f"Error saving file: {str(e)}")

    @staticmethod
    def delete_file(file_path: str) -> bool:
        """Delete file from disk"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception as e:
            print(f"Error deleting file {file_path}: {str(e)}")
            return False

    @staticmethod
    def get_file_size(file_path: str) -> int:
        """Get file size in bytes"""
        try:
            return os.path.getsize(file_path)
        except Exception:
            return 0

    @staticmethod
    def ensure_upload_dir():
        """Ensure upload directory exists"""
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
