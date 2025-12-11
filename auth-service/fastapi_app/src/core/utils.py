"""Utility functions for the auth service."""
import logging

logger = logging.getLogger(__name__)


def detect_device_type(user_agent: str) -> str:
    """Detect device type from User-Agent string.
    
    Args:
        user_agent: User-Agent header string
        
    Returns:
        Device type: 'mobile', 'tablet', 'smart', 'desktop', or 'other'
    """
    if not user_agent:
        return 'other'
    
    ua_lower = user_agent.lower()
    
    # Check for mobile devices
    if any(keyword in ua_lower for keyword in ['mobile', 'android', 'iphone']):
        return 'mobile'
    
    # Check for tablets
    if any(keyword in ua_lower for keyword in ['tablet', 'ipad']):
        return 'tablet'
    
    # Check for smart TV and similar devices
    if any(keyword in ua_lower for keyword in ['smart', 'tv', 'smarttv']):
        return 'smart'
    
    # Check for desktop operating systems
    desktop_keywords = ['windows', 'macintosh', 'linux', 'x11']
    if any(keyword in ua_lower for keyword in desktop_keywords):
        return 'desktop'
    
    # Default to 'other' for unknown devices
    return 'other'
