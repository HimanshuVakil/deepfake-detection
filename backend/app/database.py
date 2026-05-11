from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from app.config import settings

# Database setup
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Database Models
class Upload(Base):
    __tablename__ = "uploads"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    original_filename = Column(String)
    file_type = Column(String)  # 'video', 'image', 'audio'
    file_path = Column(String)
    file_size = Column(Integer)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processing_status = Column(String, default="uploaded")  # uploaded, processing, completed, failed

class DetectionResult(Base):
    __tablename__ = "detection_results"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, index=True)
    file_type = Column(String)  # 'video', 'image', 'audio'
    is_deepfake = Column(Boolean)
    confidence = Column(Float)  # 0.0 to 1.0
    risk_level = Column(String)  # 'low', 'medium', 'high'
    details = Column(Text)  # JSON string with detailed results
    created_at = Column(DateTime, default=datetime.utcnow)

# Social Media Models
class SocialMediaSearch(Base):
    __tablename__ = "social_media_searches"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String, index=True)  # 'instagram', 'facebook'
    search_query = Column(String, index=True)  # hashtag or keyword
    search_type = Column(String)  # 'hashtag', 'keyword'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_searched = Column(DateTime, nullable=True)
    total_media_found = Column(Integer, default=0)

class ExtractedMedia(Base):
    __tablename__ = "extracted_media"

    id = Column(Integer, primary_key=True, index=True)
    search_id = Column(Integer, index=True)  # Reference to SocialMediaSearch
    platform = Column(String)  # 'instagram', 'facebook'
    media_id = Column(String, unique=True, index=True)  # ID from platform
    media_url = Column(String)
    media_type = Column(String)  # 'image', 'video'
    author = Column(String)
    caption = Column(Text, nullable=True)
    downloaded_path = Column(String, nullable=True)
    extracted_at = Column(DateTime, default=datetime.utcnow)
    processing_status = Column(String, default="pending")  # pending, processing, completed, failed

class SocialMediaDetectionResult(Base):
    __tablename__ = "social_media_detection_results"

    id = Column(Integer, primary_key=True, index=True)
    media_id = Column(Integer, index=True)  # Reference to ExtractedMedia
    is_deepfake = Column(Boolean)
    confidence = Column(Float)  # 0.0 to 1.0
    risk_level = Column(String)  # 'low', 'medium', 'high'
    details = Column(Text)  # JSON string with detailed results
    detected_at = Column(DateTime, default=datetime.utcnow)

class SocialMediaAlert(Base):
    __tablename__ = "social_media_alerts"

    id = Column(Integer, primary_key=True, index=True)
    detection_result_id = Column(Integer, index=True)  # Reference to SocialMediaDetectionResult
    platform = Column(String)
    author = Column(String)
    media_url = Column(String)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)
