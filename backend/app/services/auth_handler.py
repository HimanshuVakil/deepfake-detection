"""Enhanced Instagram authentication with challenge handling"""

import logging
from typing import Optional, Tuple
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, ChallengeRequired, SelectContactPointRecoveryForm

logger = logging.getLogger(__name__)

class InstagramAuthHandler:
    """Handles Instagram authentication with challenge support"""
    
    @staticmethod
    def login_with_recovery(username: str, password: str, max_attempts: int = 1) -> Tuple[Optional[Client], str]:
        """
        Attempt Instagram login with challenge handling
        
        Args:
            username: Instagram username
            password: Instagram password  
            max_attempts: Maximum login attempts
            
        Returns:
            Tuple[Optional[Client], str]: (client or None, error_message or empty)
        """
        client = None
        
        for attempt in range(max_attempts):
            try:
                logger.info(f"Login attempt {attempt + 1}/{max_attempts} for {username}")
                client = Client()
                client.login(username, password)
                logger.info(f"Successfully logged in as {username}")
                return client, ""
                
            except ChallengeRequired as e:
                logger.warning(f"Challenge required on attempt {attempt + 1}: {str(e)}")
                
                # Try to resolve challenge if possible
                try:
                    # Instagram is asking for verification
                    # In headless environment, we can only advise user
                    error_msg = (
                        "Instagram Challenge Required: Your account needs verification.\n\n"
                        "To fix this:\n"
                        "1. Visit https://instagram.com on your browser\n"
                        "2. Log in with your credentials\n"
                        "3. Complete any verification Instagram requests\n"
                        "4. Once verified, try again\n\n"
                        "If Instagram asks to verify your email, phone, or answer security questions - complete those steps."
                    )
                    return None, error_msg
                except Exception as e:
                    logger.error(f"Failed to handle challenge: {str(e)}")
                    return None, f"Challenge handling failed: {str(e)}"
                    
            except SelectContactPointRecoveryForm as e:
                logger.warning(f"Recovery method required: {str(e)}")
                return None, (
                    "Instagram Recovery Required: Your account needs account recovery.\n\n"
                    "To fix this:\n"
                    "1. Go to https://instagram.com/accounts/login/\n"
                    "2. Click 'Need help signing in?'\n"
                    "3. Enter your username\n"
                    "4. Complete the recovery process\n"
                    "5. Try again"
                )
                
            except LoginRequired as e:
                logger.error(f"Login failed - credentials invalid: {str(e)}")
                return None, (
                    "Login Failed: Credentials are incorrect or account is locked.\n\n"
                    "Please verify:\n"
                    "1. Username is spelled correctly\n"
                    "2. Password is correct (case-sensitive)\n"
                    "3. Account is not locked or suspended\n"
                    "4. Two-factor authentication is not enabled"
                )
                
            except Exception as e:
                error_type = type(e).__name__
                error_msg_str = str(e)
                logger.error(f"Login error [{error_type}] on attempt {attempt + 1}: {error_msg_str}")
                
                # Determine specific error
                if "429" in error_msg_str or "too many requests" in error_msg_str.lower():
                    return None, (
                        "Rate Limited: Too many login attempts.\n\n"
                        "Please wait 30 minutes and try again.\n"
                        "You can use a different network (VPN, mobile hotspot) to reset your IP."
                    )
                elif "invalid" in error_msg_str.lower() or "incorrect" in error_msg_str.lower():
                    return None, (
                        "Login Failed: Invalid credentials.\n\n"
                        "Please verify your username and password are correct."
                    )
                elif "2fa" in error_msg_str.lower() or "two.factor" in error_msg_str.lower():
                    return None, (
                        "Two-Factor Authentication Enabled.\n\n"
                        "To use this app:\n"
                        "1. Go to Instagram Settings → Security → Two-Factor Authentication\n"
                        "2. Disable it temporarily\n"
                        "3. Try again\n"
                        "4. Re-enable 2FA after testing (optional)"
                    )
                elif "checkpoint" in error_msg_str.lower():
                    return None, (
                        "Instagram Checkpoint: Account restricted for verification.\n\n"
                        "To fix this:\n"
                        "1. Visit https://instagram.com on your browser\n"
                        "2. Log in and complete the checkpoint challenge\n"
                        "3. Try again"
                    )
                elif "connection" in error_msg_str.lower() or "timeout" in error_msg_str.lower():
                    return None, (
                        "Network Connection Error.\n\n"
                        "Please check:\n"
                        "1. Internet connection is working\n"
                        "2. Instagram.com loads in your browser\n"
                        "3. Firewall is not blocking Instagram\n"
                        "4. VPN (if using) is not causing issues"
                    )
                elif "ssl" in error_msg_str.lower() or "certificate" in error_msg_str.lower():
                    return None, (
                        "SSL/Certificate Error.\n\n"
                        "This usually means:\n"
                        "1. Outdated system certificates\n"
                        "2. Firewall intercepting HTTPS\n"
                        "3. Man-in-the-middle attack detection\n\n"
                        "Try:\n"
                        "- Restarting your system\n"
                        "- Disabling VPN/proxy\n"
                        "- Connecting to different network"
                    )
                elif "not found" in error_msg_str.lower() or "404" in error_msg_str:
                    return None, (
                        "Username Not Found.\n\n"
                        "Please verify the username is spelled correctly and exists."
                    )
                else:
                    # Unknown error - return the actual message for debugging
                    return None, f"Login Error: {error_msg_str[:150]}"
        
        return None, "Max login attempts exceeded"
