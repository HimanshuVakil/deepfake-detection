"""
YouTube content scraper for deepfake detection.
Uses yt-dlp for downloading videos.
No authentication needed for public content.
"""

import logging
from typing import List, Dict, Optional
import yt_dlp
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class YouTubeScraper:
    """Scrape content from YouTube channels and search"""
    
    def __init__(self):
        """Initialize YouTube scraper"""
        self.upload_dir = Path("backend/uploads")
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    def initialize(self) -> bool:
        """
        Initialize YouTube connection (no authentication needed for public content)
        Returns: True if successful
        """
        try:
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                # Test connection
                ydl.extract_info('https://www.youtube.com/@YouTube', download=False)
            logger.info("✓ YouTube connection initialized successfully")
            return True
        except Exception as e:
            logger.warning(f"YouTube initialization: {str(e)}")
            # Still allow attempts even if test fails
            return True
    
    def search_videos(self, keywords: str, limit: int = 20) -> List[Dict]:
        """
        Search YouTube for videos
        
        Args:
            keywords: Search keywords
            limit: Number of videos to retrieve
            
        Returns: List of video info
        """
        try:
            logger.info(f"Searching YouTube for: {keywords}")
            results = []
            
            search_url = f"ytsearch{min(limit, 50)}:{keywords}"
            
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist',
                'skip_download': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                try:
                    info = ydl.extract_info(search_url, download=False)
                    
                    if info and 'entries' in info:
                        for entry in info['entries'][:limit]:
                            try:
                                if not entry:
                                    continue
                                video_id = entry.get('id', '')
                                desc = entry.get('description') or ''
                                video_info = {
                                    'platform': 'youtube',
                                    'media_id': video_id,
                                    'author': entry.get('uploader') or entry.get('channel') or 'unknown',
                                    'title': entry.get('title', ''),
                                    'caption': desc[:500],
                                    'created_at': datetime.now(),
                                    'url': entry.get('url') or f"https://www.youtube.com/watch?v={video_id}",
                                    'media_type': 'video',
                                    'duration': entry.get('duration', 0),
                                    'views': entry.get('view_count', 0),
                                    'likes': entry.get('like_count', 0),
                                }
                                results.append(video_info)
                            except Exception as e:
                                logger.debug(f"Error processing video: {str(e)}")
                                continue
                except Exception as e:
                    logger.error(f"yt-dlp search error: {str(e)}")
            
            logger.info(f"Found {len(results)} YouTube videos for '{keywords}'")
            return results
            
        except Exception as e:
            logger.error(f"Error searching YouTube: {str(e)}")
            return []
    
    def get_channel_videos(self, channel_url: str, limit: int = 20) -> List[Dict]:
        """
        Get latest videos from a YouTube channel
        
        Args:
            channel_url: Channel URL (e.g., https://www.youtube.com/@channelname)
            limit: Number of videos to retrieve
            
        Returns: List of video info
        """
        try:
            logger.info(f"Fetching videos from: {channel_url}")
            results = []
            
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist',
                'playlistend': limit,
                'skip_download': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                try:
                    info = ydl.extract_info(channel_url, download=False)
                    
                    if info and 'entries' in info:
                        for entry in info['entries'][:limit]:
                            if not entry:
                                continue
                            try:
                                desc = entry.get('description') or ''
                                video_info = {
                                    'platform': 'youtube',
                                    'media_id': entry.get('id', ''),
                                    'author': info.get('uploader') or info.get('channel') or 'unknown',
                                    'title': entry.get('title', ''),
                                    'caption': desc[:500],
                                    'created_at': datetime.now(),
                                    'url': f"https://www.youtube.com/watch?v={entry.get('id')}",
                                    'media_type': 'video',
                                    'duration': entry.get('duration', 0),
                                    'channel': channel_url,
                                }
                                results.append(video_info)
                            except Exception as e:
                                logger.debug(f"Error processing video: {str(e)}")
                                continue
                except Exception as e:
                    logger.error(f"Channel extraction error: {str(e)}")
            
            logger.info(f"Found {len(results)} videos from channel")
            return results
            
        except Exception as e:
            logger.error(f"Error getting channel videos: {str(e)}")
            return []
    
    def search_playlists(self, keywords: str, limit: int = 10) -> List[Dict]:
        """Search YouTube playlists (often contain compilation videos)"""
        try:
            logger.info(f"Searching YouTube playlists for: {keywords}")
            results = []
            
            search_url = f"ytsearchplaylist{min(limit, 50)}:{keywords}"
            
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist',
                'playlistend': 5,
                'skip_download': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                try:
                    info = ydl.extract_info(search_url, download=False)
                    
                    if info and 'entries' in info:
                        for entry in info['entries'][:limit]:
                            try:
                                video_info = {
                                    'platform': 'youtube_playlist',
                                    'media_id': entry.get('id', ''),
                                    'title': entry.get('title', ''),
                                    'url': entry.get('url', ''),
                                    'media_type': 'playlist',
                                    'video_count': entry.get('playlist_count', 0),
                                }
                                results.append(video_info)
                            except Exception as e:
                                logger.debug(f"Error processing playlist: {str(e)}")
                except Exception as e:
                    logger.debug(f"Playlist search error: {str(e)}")
            
            logger.info(f"Found {len(results)} YouTube playlists")
            return results
            
        except Exception as e:
            logger.error(f"Error searching playlists: {str(e)}")
            return []
    
    def download_video(self, media_info: Dict, max_size_mb: int = 1000) -> Optional[str]:
        """
        Download YouTube video
        
        Args:
            media_info: Media information dict
            max_size_mb: Maximum file size to download
            
        Returns: Path to downloaded file or None
        """
        try:
            url = media_info.get('url')
            media_id = media_info.get('media_id')
            
            if not url and media_id:
                url = f"https://www.youtube.com/watch?v={media_id}"
            
            if not url:
                return None
            
            filepath = self.upload_dir / f"youtube_{media_id}.mp4"
            
            # Don't re-download
            if filepath.exists():
                return str(filepath)
            
            logger.info(f"Downloading YouTube video: {media_id}")
            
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
            logger.error(f"Error downloading YouTube video: {str(e)}")
            return None


# Singleton instance
youtube_scraper = YouTubeScraper()
