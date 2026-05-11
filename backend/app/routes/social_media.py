"""Social media platform routes — search, auto-detect, dashboard"""
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.database import get_db, SocialMediaSearch, ExtractedMedia, SocialMediaDetectionResult, SocialMediaAlert
from app.services.multi_platform_scraper import scraper
from app.services.image_detector import ImageDetector
from app.services.video_detector import VideoDetector
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/social-media", tags=["social-media"])
image_detector = ImageDetector()
video_detector = VideoDetector()


class SearchQuery(BaseModel):
    platform: str
    search_query: str
    search_type: str = 'keyword'
    limit: int = 20


def _run_detection(media_type: str, filepath: str) -> dict:
    """Run deepfake detection on a downloaded file. Returns result dict."""
    try:
        if media_type == 'image':
            return image_detector.detect(filepath)
        elif media_type == 'video':
            return video_detector.detect(filepath)
    except Exception as e:
        logger.error(f"Detection error on {filepath}: {e}")
    return {"is_deepfake": False, "confidence": 0.0, "risk_level": "unknown"}


@router.post("/initialize")
async def initialize_platforms(db: Session = Depends(get_db)):
    try:
        results = scraper.initialize_all()
        initialized_platforms = [p for p, status in results.items() if status]
        if not initialized_platforms:
            raise HTTPException(status_code=500, detail="Failed to initialize any platforms")
        return {"status": "success", "message": f"Initialized: {', '.join(initialized_platforms)}", "platforms": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/supported-platforms")
async def get_supported_platforms():
    return {
        "status": "success",
        "platforms": scraper.supported_platforms,
        "count": len(scraper.supported_platforms),
        "details": {p: scraper.get_platform_info(p) for p in scraper.supported_platforms}
    }


@router.get("/platform-info/{platform}")
async def get_platform_info(platform: str):
    info = scraper.get_platform_info(platform)
    if not info:
        raise HTTPException(status_code=404, detail=f"Unknown platform: {platform}. Supported: {', '.join(scraper.supported_platforms)}")
    return {"status": "success", "platform": platform, "info": info}


@router.post("/search")
async def search_and_detect(query: SearchQuery, db: Session = Depends(get_db)):
    """
    Search platform, download media, run deepfake detection — all in one step.
    Returns per-item detection results immediately.
    """
    if query.platform.lower() not in scraper.supported_platforms:
        raise HTTPException(status_code=400, detail=f"Unsupported platform. Supported: {', '.join(scraper.supported_platforms)}")

    try:
        # 1. Create search record
        search = SocialMediaSearch(
            platform=query.platform.lower(),
            search_query=query.search_query,
            search_type=query.search_type,
            total_media_found=0,
            last_searched=datetime.utcnow()
        )
        db.add(search)
        db.commit()
        db.refresh(search)

        # 2. Scrape + download
        downloaded_media = scraper.batch_search_and_download(
            platform=query.platform,
            search_query=query.search_query,
            search_type=query.search_type,
            limit=query.limit
        )

        # 3. Save extracted media & run detection on each item
        deepfakes_detected = 0
        detection_results = []

        for media_info in downloaded_media:
            try:
                media_url = media_info.get('url', '')

                # Deduplication: compare base URL only (ignore query params that vary between scrapes)
                base_url = media_url.split('?')[0]
                existing = db.query(ExtractedMedia).filter(
                    func.instr(ExtractedMedia.media_url, base_url) > 0
                ).first()
                if existing:
                    logger.info(f"Skipping duplicate URL: {base_url}")
                    continue

                filepath = media_info.get('filepath')
                media_type = media_info.get('media_type', 'image')

                # Re-detect media type from actual filepath if needed
                if filepath and media_type in ('unknown', None):
                    ext = os.path.splitext(filepath)[1].lower()
                    if ext in ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'):
                        media_type = 'image'
                    elif ext in ('.mp4', '.mov', '.avi', '.mkv', '.webm'):
                        media_type = 'video'
                    else:
                        media_type = 'image'

                extracted = ExtractedMedia(
                    search_id=search.id,
                    platform=media_info.get('platform', query.platform.lower()),
                    media_id=f"{search.id}_{media_info.get('media_id', '')}",
                    media_url=media_url,
                    media_type=media_type,
                    author=media_info.get('author', 'unknown'),
                    caption=media_info.get('caption', media_info.get('title', '')),
                    downloaded_path=filepath,
                    processing_status='processing'
                )
                db.add(extracted)
                db.commit()
                db.refresh(extracted)

                detection = {"is_deepfake": False, "confidence": 0.0, "risk_level": "unknown"}
                if filepath and media_type in ('image', 'video'):
                    detection = _run_detection(media_type, filepath)

                is_deepfake = detection.get('is_deepfake', False)
                confidence = detection.get('confidence', 0.0)
                risk_level = detection.get('risk_level', 'unknown')

                # Save detection result
                db_result = SocialMediaDetectionResult(
                    media_id=extracted.id,
                    is_deepfake=is_deepfake,
                    confidence=confidence,
                    risk_level=risk_level,
                    details=f"{media_info.get('platform')}|{media_info.get('author', 'unknown')}"
                )
                db.add(db_result)
                db.flush()  # BUG 2 fix: flush so db_result.id is populated before alert

                # Create alert for deepfakes
                if is_deepfake:
                    deepfakes_detected += 1
                    alert = SocialMediaAlert(
                        detection_result_id=db_result.id,
                        platform=media_info.get('platform', query.platform.lower()),
                        author=media_info.get('author', 'unknown'),
                        media_url=media_url
                    )
                    db.add(alert)

                extracted.processing_status = 'completed'
                db.commit()

                detection_results.append({
                    "media_id": extracted.id,
                    "url": media_url,
                    "media_type": media_type,
                    "platform": media_info.get('platform', query.platform.lower()),
                    "author": media_info.get('author', 'unknown'),
                    "caption": media_info.get('caption', ''),
                    "is_deepfake": is_deepfake,
                    "confidence": round(confidence * 100, 1),
                    "risk_level": risk_level,
                    "filepath": filepath,
                })

            except Exception as e:
                logger.error(f"Error processing media item: {e}")
                # BUG 10 fix: mark the row as failed if it was inserted
                try:
                    if 'extracted' in dir() and extracted.id:
                        extracted.processing_status = 'failed'
                        db.commit()
                except Exception:
                    pass
                db.rollback()
                continue

        search.total_media_found = len(detection_results)
        db.commit()

        total = len(detection_results)
        detection_rate = f"{(deepfakes_detected / total * 100):.1f}%" if total > 0 else "0%"

        return {
            "status": "success",
            "search_id": search.id,
            "platform": query.platform.lower(),
            "search_query": query.search_query,
            "media_count": total,
            "deepfakes_detected": deepfakes_detected,
            "detection_rate": detection_rate,
            "message": f"Analyzed {total} items — {deepfakes_detected} deepfake(s) detected",
            "results": detection_results,
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts")
async def get_alerts(platform: Optional[str] = None, unread_only: bool = False, limit: int = 50, db: Session = Depends(get_db)):
    try:
        q = db.query(SocialMediaAlert)
        if platform:
            q = q.filter(SocialMediaAlert.platform == platform.lower())
        if unread_only:
            q = q.filter(SocialMediaAlert.is_read == False)
        alerts = q.order_by(SocialMediaAlert.created_at.desc()).limit(limit).all()
        return {
            "status": "success",
            "alert_count": len(alerts),
            "alerts": [{
                "id": a.id,
                "platform": a.platform,
                "author": a.author,
                "media_url": a.media_url,
                "is_read": a.is_read,
                "created_at": a.created_at.isoformat() if a.created_at else None
            } for a in alerts]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/alerts/{alert_id}/read")
async def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    try:
        alert = db.query(SocialMediaAlert).filter(SocialMediaAlert.id == alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        alert.is_read = True
        db.commit()
        return {"status": "success", "message": "Alert marked as read"}
    except HTTPException:
        raise  # BUG 3 fix: don't swallow HTTPException as 500
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/media")
async def get_media_gallery(
    platform: Optional[str] = None,
    deepfakes_only: bool = False,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Return all downloaded media items with their detection results — one row per unique URL."""
    # Subquery: pick only the best (latest completed) row per unique media_url
    dedup_sub = (
        db.query(func.max(ExtractedMedia.id).label("max_id"))
        .filter(
            ExtractedMedia.downloaded_path.isnot(None),
            ExtractedMedia.processing_status == "completed",
        )
        .group_by(ExtractedMedia.media_url)
        .subquery()
    )

    query = db.query(ExtractedMedia).join(
        dedup_sub, ExtractedMedia.id == dedup_sub.c.max_id
    )

    if platform:
        query = query.filter(ExtractedMedia.platform == platform.lower())

    if deepfakes_only:
        query = query.join(
            SocialMediaDetectionResult,
            SocialMediaDetectionResult.media_id == ExtractedMedia.id
        ).filter(SocialMediaDetectionResult.is_deepfake == True)

    media_items = query.order_by(ExtractedMedia.extracted_at.desc()).limit(limit).all()

    results = []
    for item in media_items:
        detection = db.query(SocialMediaDetectionResult).filter(
            SocialMediaDetectionResult.media_id == item.id
        ).first()

        local_url = None
        if item.downloaded_path:
            rel = item.downloaded_path.replace("\\", "/").lstrip("/")
            local_url = f"http://localhost:8000/{rel}"

        results.append({
            "id": item.id,
            "platform": item.platform,
            "author": item.author,
            "caption": item.caption,
            "media_type": item.media_type,
            "media_url": item.media_url,
            "local_url": local_url,
            "downloaded_path": item.downloaded_path,
            "created_at": item.extracted_at.isoformat() if item.extracted_at else None,
            "is_deepfake": detection.is_deepfake if detection else None,
            "confidence": round(detection.confidence * 100, 1) if detection else None,
            "risk_level": detection.risk_level if detection else "unknown",
        })

    return {"status": "success", "count": len(results), "media": results}


@router.get("/searches")
async def get_search_history(limit: int = 50, db: Session = Depends(get_db)):
    try:
        searches = db.query(SocialMediaSearch).order_by(SocialMediaSearch.created_at.desc()).limit(limit).all()
        return {
            "status": "success",
            "search_count": len(searches),
            "searches": [{
                "id": s.id,
                "platform": s.platform,
                "search_query": s.search_query,
                "search_type": s.search_type,
                "total_media_found": s.total_media_found,
                "created_at": s.created_at.isoformat() if s.created_at else None
            } for s in searches]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    try:
        total_searches = db.query(SocialMediaSearch).count()
        total_media = db.query(ExtractedMedia).count()
        total_deepfakes = db.query(SocialMediaDetectionResult).filter(SocialMediaDetectionResult.is_deepfake == True).count()
        total_alerts = db.query(SocialMediaAlert).count()
        platform_counts = {}
        for search in db.query(SocialMediaSearch).all():
            platform_counts[search.platform] = platform_counts.get(search.platform, 0) + 1
        return {
            "status": "success",
            "statistics": {
                "total_searches": total_searches,
                "total_media_collected": total_media,
                "total_deepfakes_detected": total_deepfakes,
                "detection_rate": f"{(total_deepfakes / total_media * 100):.1f}%" if total_media > 0 else "0%",
                "total_alerts": total_alerts,
                "platform_breakdown": platform_counts
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
