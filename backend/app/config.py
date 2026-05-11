import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Database
    DATABASE_URL = os.getenv(
        "DATABASE_URL", "sqlite:///./deepfake_detection.db"
    )

    # Server
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))

    # Storage
    UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
    MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "524288000"))  # 500MB

    # Models
    MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR", "./models")
    USE_GPU = os.getenv("USE_GPU", "True").lower() == "true"

    # Processing
    VIDEO_SAMPLING_RATE = int(os.getenv("VIDEO_SAMPLING_RATE", "1"))
    VIDEO_MAX_DURATION = int(os.getenv("VIDEO_MAX_DURATION", "600"))

    def __init__(self):
        os.makedirs(self.UPLOAD_DIR, exist_ok=True)
        os.makedirs(self.MODEL_CACHE_DIR, exist_ok=True)

settings = Settings()
