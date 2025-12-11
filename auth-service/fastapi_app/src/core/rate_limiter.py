"""Rate limiting configuration and utilities."""
import logging
from typing import Optional

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from src.core.config import settings

logger = logging.getLogger(__name__)


def get_user_identifier(request: Request) -> str:
    """
    Get user identifier for rate limiting.
    
    For authenticated requests, uses user_id from JWT token.
    For unauthenticated requests, uses IP address.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User identifier string (user_id or IP address)
    """
    # Try to get user_id from request state (set by auth middleware)
    user_id = getattr(request.state, "user_id", None)
    
    if user_id:
        # Authenticated request - use user_id
        identifier = f"user:{user_id}"
        logger.debug(f"Rate limit identifier: {identifier}")
        return identifier
    
    # Unauthenticated request - use IP address
    ip_address = get_remote_address(request)
    identifier = f"ip:{ip_address}"
    logger.debug(f"Rate limit identifier: {identifier}")
    return identifier


def get_ip_address(request: Request) -> str:
    """
    Get client IP address for rate limiting.
    
    Always uses IP address regardless of authentication status.
    Useful for public endpoints like login/signup.
    
    Args:
        request: FastAPI request object
        
    Returns:
        IP address string
    """
    ip_address = get_remote_address(request)
    logger.debug(f"Rate limit IP: {ip_address}")
    return ip_address


def create_limiter() -> Optional[Limiter]:
    """
    Create and configure rate limiter instance.
    
    Returns:
        Limiter instance if rate limiting is enabled, None otherwise
    """
    if not settings.rate_limit_enabled:
        logger.warning("Rate limiting is disabled")
        return None
    
    try:
        # Create limiter with Redis storage
        limiter = Limiter(
            key_func=get_user_identifier,
            storage_uri=settings.redis_url,
            storage_options={
                "socket_connect_timeout": 5,
                "socket_timeout": 5,
            },
            # Use in-memory storage as fallback if Redis is unavailable
            in_memory_fallback_enabled=True,
            # Add headers to response
            headers_enabled=True,
        )
        
        logger.info(
            f"Rate limiter initialized with Redis backend: {settings.redis_host}:{settings.redis_port}"
        )
        return limiter
        
    except Exception as e:
        logger.error(f"Failed to initialize rate limiter: {e}")
        logger.warning("Rate limiting will be disabled")
        return None


# Global limiter instance
limiter = create_limiter()
