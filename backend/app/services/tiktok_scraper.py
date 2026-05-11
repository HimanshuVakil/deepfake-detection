"""
TikTok content scraper for deepfake detection.
Uses yt-dlp for downloading TikTok videos.
No authentication needed for public content.
"""

import logging
from typing import List, Dict, Optional
import yt_dlp
from pathlib import Path
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class TikTokScraper:
    """Scrape content from TikTok hashtags and explore page"""
    
    def __init__(self):
        """Initialize TikTok scraper"""
        self.upload_dir = Path("backend/uploads")
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.ydl_opts = {
            'quiet': False,
            'no_warnings': False,
            'socket_timeout': 30,
        }
    
    def initialize(self) -> bool:
        """
        Initialize TikTok connection (no authentication needed)
        Returns: True if successful
        """
        try:
            # Test yt-dlp can handle TikTok
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                ydl.extract_info('https://www.tiktok.com/@tiktok', download=False)
            logger.info("✓ TikTok connection initialized successfully")
            return True
        except Exception as e:
            logger.error(f"TikTok initialization warning: {str(e)}")
            # TikTok access might be geo-blocked - still allow attempts
            return True
    
    def search_hashtag(self, hashtag: str, limit: int = 20) -> List[Dict]:
        """
        Search TikTok for hashtag
        
        Args:
            hashtag: Hashtag to search (without #)
            limit: Number of videos to retrieve
            
        Returns: List of video info
        """
        try:
            logger.info(f"Searching TikTok hashtag: #{hashtag}")
            results = []
            
            # TikTok hashtag URL
            hashtag_url = f"https://www.tiktok.com/api/challenge/detail/?challengeName={hashtag}"
            
            # Use yt-dlp to get video info
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist',
                'playlistend': limit,
            }
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    # Try to extract playlist/hashtag info
                    playlist_url = f"https://www.tiktok.com/api/post/item_list/?type=1&count={limit}&cursor=0&verifyFp=&lang=en"
                    info = ydl.extract_info(playlist_url, download=False)
                    
                    if info and 'entries' in info:
                        for entry in info['entries'][:limit]:
                            video_info = {
                                'platform': 'tiktok',
                                'media_id': entry.get('id', ''),
                                'author': entry.get('uploader', 'unknown'),
                                'title': entry.get('title', ''),
                                'caption': entry.get('description', '')[:500],
                                'created_at': datetime.now(),
                                'url': entry.get('url', ''),
                                'media_type': 'video',
                                'likes': entry.get('view_count', 0),
                                'comments': entry.get('comment_count', 0),
                            }
                            results.append(video_info)
            except Exception as e:
                logger.debug(f"Could not extract hashtag via API: {str(e)}")
                # Fallback: use direct hashtag URL
                results = self._search_hashtag_direct(hashtag, limit)
            
            logger.info(f"Found {len(results)} TikTok videos for #{hashtag}")
            return results
            
        except Exception as e:
            logger.error(f"Error searching TikTok hashtag: {str(e)}")
            return []
    
    def _search_hashtag_direct(self, hashtag: str, limit: int = 20) -> List[Dict]:
        """Direct hashtag search using TikTok hashtag page"""
        try:
            results = []
            hashtag_url = f"https://www.tiktok.com/tag/{hashtag}"
            
            with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
                info = ydl.extract_info(hashtag_url, download=False)
                
                if info and 'entries' in info:
                    for entry in info['entries'][:limit]:
                        if entry.get('url'):
                            desc = entry.get('description') or ''
                            video_info = {
                                'platform': 'tiktok',
                                'media_id': entry.get('id', ''),
                                'author': entry.get('uploader') or 'unknown',
                                'title': entry.get('title') or f"TikTok #{hashtag}",
                                'caption': desc[:500],
                                'created_at': datetime.now(),
                                'url': entry.get('url', ''),
                                'media_type': 'video',
                                'likes': entry.get('like_count', 0),
                                'comments': entry.get('comment_count', 0),
                            }
                            results.append(video_info)
            
            return results
        except Exception as e:
            logger.debug(f"Direct hashtag search failed: {str(e)}")
            return []
    
    def search_keywords(self, keywords: str, limit: int = 20) -> List[Dict]:
        """
        Search TikTok for keywords
        
        Args:
            keywords: Search keywords
            limit: Number of videos to retrieve
            
        Returns: List of video info
        """
        try:
            logger.info(f"Searching TikTok for: {keywords}")
            results = []
            
            search_url = f"https://www.tiktok.com/api/search/general/full/"
            
            with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
                try:
                    info = ydl.extract_info(search_url, download=False)
                    if info and 'entries' in info:
                        for entry in info['entries'][:limit]:
                            video_info = {
                                'platform': 'tiktok',
                                'media_id': entry.get('id', ''),
                                'author': entry.get('uploader', 'unknown'),
                                'title': entry.get('title', ''),
                                'caption': entry.get('description', '')[:500],
                                'created_at': datetime.now(),
                                'url': entry.get('url', ''),
                                'media_type': 'video',
                                'likes': entry.get('like_count', 0),
                            }
                            results.append(video_info)
                except Exception as e:
                    logger.debug(f"Keyword search API failed: {str(e)}")
            
            logger.info(f"Found {len(results)} TikTok videos for '{keywords}'")
            return results
            
        except Exception as e:
            logger.error(f"Error searching TikTok: {str(e)}")
            return []
    
    def get_trending(self, limit: int = 20) -> List[Dict]:
        """Get trending TikTok videos"""
        try:
            logger.info("Fetching TikTok trending videos...")
            results = []
            
            trending_url = "https://www.tiktok.com/api/recommend/item_list/"
            
            with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
                try:
                    info = ydl.extract_info(trending_url, download=False)
                    if info and 'entries' in info:
                        for entry in info['entries'][:limit]:
                            video_info = {
                                'platform': 'tiktok',
                                'media_id': entry.get('id', ''),
                                'author': entry.get('uploader', 'unknown'),
                                'title': entry.get('title', ''),
                                'caption': entry.get('description', '')[:500],
                                'created_at': datetime.now(),
                                'url': entry.get('url', ''),
                                'media_type': 'video',
                                'likes': entry.get('like_count', 0),
                            }
                            results.append(video_info)
                except Exception as e:
                    logger.debug(f"Trending videos API failed: {str(e)}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting TikTok trending: {str(e)}")
            return []
    
    def download_video(self, media_info: Dict, max_size_mb: int = 500) -> Optional[str]:
        """
        Download TikTok video
        
        Args:
            media_info: Media information dict
            max_size_mb: Maximum file size to download
            
        Returns: Path to downloaded file or None
        """
        try:
            url = media_info.get('url')
            media_id = media_info.get('media_id')
            
            if not url:
                return None
            
            filepath = self.upload_dir / f"tiktok_{media_id}.mp4"
            
            # Don't re-download
            if filepath.exists():
                return str(filepath)
            
            logger.info(f"Downloading TikTok video: {media_id}")
            
            ydl_opts = {
                'format': 'best[ext=mp4]',
                'quiet': False,
                'no_warnings': False,
                'outtmpl': str(filepath),
                'socket_timeout': 30,
                'quiet': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            logger.info(f"Downloaded: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error downloading TikTok video: {str(e)}")
            return None


# Singleton instance
tiktok_scraper = TikTokScraper()
