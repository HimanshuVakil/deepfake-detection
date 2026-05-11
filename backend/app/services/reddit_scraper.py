"""
Reddit content scraper for deepfake detection.
Uses Reddit's public JSON API (no authentication needed for public content).
"""

import logging
from typing import List, Dict, Optional
import requests
from datetime import datetime
from pathlib import Path
import time

logger = logging.getLogger(__name__)


class RedditScraper:
    """Scrape content from Reddit subreddits using public JSON API"""
    
    def __init__(self):
        """Initialize Reddit scraper"""
        self.base_url = 'https://www.reddit.com'
        self.session = requests.Session()
        # Set user agent to avoid 403 errors
        self.session.headers.update({
            'User-Agent': 'deepfake-detector/1.0 (https://github.com/deepfake-detector)'
        })
        self.upload_dir = Path("backend/uploads")
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
    def initialize(self) -> bool:
        """
        Initialize Reddit connection
        Returns: True if successful
        """
        try:
            # Test connection to Reddit public JSON API
            response = self.session.get(f'{self.base_url}/r/videos/new/.json', timeout=10)
            response.raise_for_status()
            logger.info("✓ Reddit JSON API connection initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Reddit: {str(e)}")
            return False
    
    def search_subreddit(self, subreddit_name: str, search_term: str, limit: int = 20) -> List[Dict]:
        """
        Search a subreddit for posts matching search term
        
        Args:
            subreddit_name: Subreddit to search (e.g., 'videos', 'DeepFakes')
            search_term: What to search for
            limit: Number of posts to retrieve
            
        Returns: List of post data with media URLs
        """
        try:
            url = f'{self.base_url}/r/{subreddit_name}/search/.json'
            params = {
                'q': search_term,
                'restrict_sr': 'on',
                'sort': 'relevance',
                't': 'all',
                'limit': min(limit, 100)
            }
            
            logger.info(f"Searching r/{subreddit_name} for '{search_term}'...")
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            if 'data' in data and 'children' in data['data']:
                for post in data['data']['children']:
                    try:
                        post_data = post.get('data', {})
                        media_info = self._extract_post_media(post_data, subreddit_name)
                        if media_info:
                            results.append(media_info)
                    except Exception as e:
                        logger.debug(f"Could not extract media from post: {str(e)}")
                        continue
            
            logger.info(f"Found {len(results)} media items from r/{subreddit_name}")
            return results
            
        except Exception as e:
            logger.error(f"Error searching Reddit: {str(e)}")
            return []
    
    def search_keywords(self, keywords: str, limit: int = 50, search_subreddits: Optional[List[str]] = None) -> List[Dict]:
        """
        Search multiple subreddits for keywords
        
        Args:
            keywords: Search keywords
            limit: Total items to retrieve
            search_subreddits: List of subreddits to search
            
        Returns: List of posts with media
        """
        if search_subreddits is None:
            search_subreddits = [
                'videos', 'Damnthatsinteresting', 'InterestingAsFuck',
                'technology', 'aiart', 'MachineLearning'
            ]
        
        all_results = []
        items_per_sub = max(5, limit // len(search_subreddits))
        
        for subreddit in search_subreddits:
            try:
                results = self.search_subreddit(subreddit, keywords, limit=items_per_sub)
                all_results.extend(results)
                if len(all_results) >= limit:
                    break
                time.sleep(1)  # Rate limit
            except Exception as e:
                logger.warning(f"Couldn't search r/{subreddit}: {str(e)}")
                continue
        
        return all_results[:limit]
    
    def get_trending(self, limit: int = 20) -> List[Dict]:
        """
        Get trending posts from video subreddits
        """
        try:
            trending_subs = ['videos', 'Damnthatsinteresting', 'InterestingAsFuck']
            all_posts = []
            
            for sub_name in trending_subs:
                try:
                    url = f'{self.base_url}/r/{sub_name}/hot/.json'
                    response = self.session.get(url, params={'limit': min(limit // len(trending_subs), 100)}, timeout=10)
                    response.raise_for_status()
                    
                    data = response.json()
                    if 'data' in data and 'children' in data['data']:
                        for post in data['data']['children']:
                            post_data = post.get('data', {})
                            media_info = self._extract_post_media(post_data, sub_name)
                            if media_info:
                                all_posts.append(media_info)
                except Exception as e:
                    logger.debug(f"Error getting trending from r/{sub_name}: {str(e)}")
                    continue
            
            return all_posts[:limit]
            
        except Exception as e:
            logger.error(f"Error getting Reddit trending: {str(e)}")
            return []
    
    def _extract_post_media(self, post_data: Dict, subreddit: str) -> Optional[Dict]:
        """Extract media URL from Reddit post data"""
        try:
            media_info = {
                'platform': 'reddit',
                'media_id': post_data.get('id', 'unknown'),
                'author': post_data.get('author', '[deleted]'),
                'title': post_data.get('title', ''),
                'caption': post_data.get('selftext', '')[:500] if post_data.get('selftext') else post_data.get('title', ''),
                'created_at': datetime.fromtimestamp(post_data.get('created_utc', 0)),
                'upvotes': post_data.get('score', 0),
                'comments': post_data.get('num_comments', 0),
                'subreddit': subreddit,
                'post_url': f'https://reddit.com{post_data.get("permalink", "")}',
                'media_type': 'unknown',
                'url': None
            }
            
            url = post_data.get('url', '')
            
            # Check for Reddit video
            if post_data.get('is_video') and 'media' in post_data and 'reddit_video' in post_data.get('media', {}):
                try:
                    video_url = post_data['media']['reddit_video']['fallback_url']
                    media_info['url'] = video_url
                    media_info['media_type'] = 'video'
                    return media_info
                except:
                    pass
            
            # Check for YouTube link
            if 'youtube.com' in url or 'youtu.be' in url:
                media_info['url'] = url
                media_info['media_type'] = 'youtube'
                return media_info
            
            # Check for direct video/gif
            if url.endswith(('.mp4', '.webm', '.gif', '.mov')):
                media_info['url'] = url
                media_info['media_type'] = 'video'
                return media_info
            
            # Check for image
            if url.endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
                media_info['url'] = url
                media_info['media_type'] = 'image'
                return media_info
            
            # Check for imgur/gfycat/redgifs
            if 'imgur' in url or 'gfycat' in url or 'redgifs' in url:
                media_info['url'] = url
                media_info['media_type'] = 'video'
                return media_info
            
            return None
            
        except Exception as e:
            logger.debug(f"Error extracting media: {str(e)}")
            return None
    
    def download_media(self, media_info: Dict, max_size_mb: int = 500) -> Optional[str]:
        """
        Download media from Reddit/linked sources
        
        Args:
            media_info: Media information dict
            max_size_mb: Maximum file size to download
            
        Returns: Path to downloaded file or None
        """
        try:
            url = media_info.get('url')
            media_type = media_info.get('media_type')
            media_id = media_info.get('media_id')
            
            if not url:
                return None
            
            # Determine file extension
            ext = '.mp4' if media_type == 'video' else '.jpg' if media_type == 'image' else '.bin'
            filepath = self.upload_dir / f"reddit_{media_id}{ext}"
            
            # Don't re-download
            if filepath.exists():
                return str(filepath)
            
            # YouTube videos - use yt-dlp
            if media_type == 'youtube':
                try:
                    import yt_dlp
                    ydl_opts = {
                        'format': 'best[ext=mp4]/best',
                        'quiet': True,
                        'no_warnings': True,
                        'outtmpl': str(filepath),
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([url])
                    return str(filepath)
                except Exception as e:
                    logger.error(f"YouTube download failed: {str(e)}")
                    return None
            
            # Direct download
            try:
                headers = {'User-Agent': 'Mozilla/5.0'}
                response = requests.get(url, headers=headers, timeout=30, stream=True)
                response.raise_for_status()
                
                # Check size
                size_mb = len(response.content) / (1024 * 1024)
                if size_mb > max_size_mb:
                    logger.warning(f"File too large: {size_mb}MB > {max_size_mb}MB")
                    return None
                
                # Save file
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                
                logger.info(f"Downloaded {media_id} to {filepath}")
                return str(filepath)
            except Exception as e:
                logger.error(f"Download failed: {str(e)}")
                return None
            
        except Exception as e:
            logger.error(f"Error downloading media: {str(e)}")
            return None


# Singleton instance
reddit_scraper = RedditScraper()
