"""Authentication middleware for Movies API."""
import hashlib
import json
import logging
from typing import Optional

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import httpx

from src.core.config import settings
from src.core.auth_client import AuthClient
from src.db.redis import redis

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    """Middleware for JWT token verification with graceful degradation."""

    async def dispatch(self, request: Request, call_next):
        """
        Process request and verify JWT token if present.

        Implements graceful degradation:
        - If Auth service is available: verify token and cache result
        - If Auth service is unavailable: use cached data if available
        - If no cached data: allow access to public endpoints
        """
        # Extract token from Authorization header
        auth_header = request.headers.get("authorization", "")
        token = None
        
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

        # If no token, continue without authentication
        if not token:
            request.state.user = None
            response = await call_next(request)
            return response

        # Try to verify token
        user_info = await self._verify_token_with_cache(token, request)

        # Store user info in request state
        request.state.user = user_info

        # Continue processing request
        response = await call_next(request)
        return response

    async def _verify_token_with_cache(
        self, token: str, request: Request
    ) -> Optional[dict]:
        """
        Verify token with caching and graceful degradation.

        Args:
            token: JWT access token
            request: FastAPI Request object

        Returns:
            User info dict or None
        """
        # Generate cache key from token hash
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        cache_key = f"auth:token:{token_hash}"

        # Try to get from cache first
        cached_data = await self._get_from_cache(cache_key)
        if cached_data:
            logger.debug("Token verification result from cache")
            return cached_data

        # Try to verify with Auth service
        try:
            # Get request_id for propagation
            request_id = getattr(request.state, "request_id", None)
            
            async with AuthClient() as auth_client:
                user_info = await auth_client.verify_token(token, request_id)
                
                if user_info:
                    # Cache the result
                    await self._save_to_cache(cache_key, user_info)
                    return user_info
                else:
                    # Token is invalid
                    return None

        except (httpx.TimeoutException, httpx.HTTPError) as e:
            logger.error(f"Auth service unavailable: {str(e)}")
            
            # Graceful degradation: check if we have cached data
            if settings.graceful_degradation_enabled:
                logger.warning(
                    "Auth service unavailable - using graceful degradation"
                )
                # Try to get from cache again (might have expired data)
                cached_data = await self._get_from_cache(
                    cache_key, ignore_ttl=True
                )
                if cached_data:
                    logger.info(
                        "Using cached token data due to Auth service unavailability"
                    )
                    return cached_data
                else:
                    logger.warning(
                        "No cached data available - allowing public access"
                    )
                    return None
            else:
                # No graceful degradation - fail
                return None

        except Exception as e:
            logger.error(f"Unexpected error during token verification: {str(e)}")
            return None

    async def _get_from_cache(
        self, key: str, ignore_ttl: bool = False
    ) -> Optional[dict]:
        """
        Get data from Redis cache.

        Args:
            key: Cache key
            ignore_ttl: If True, return data even if expired

        Returns:
            Cached data or None
        """
        try:
            if not redis.redis:
                return None

            data = await redis.redis.get(key)
            if data:
                return json.loads(data)
            return None

        except Exception as e:
            logger.error(f"Error reading from cache: {str(e)}")
            return None

    async def _save_to_cache(self, key: str, data: dict) -> None:
        """
        Save data to Redis cache.

        Args:
            key: Cache key
            data: Data to cache
        """
        try:
            if not redis.redis:
                return

            await redis.redis.setex(
                key,
                settings.auth_cache_ttl,
                json.dumps(data),
            )
            logger.debug(f"Cached token verification result for {settings.auth_cache_ttl}s")

        except Exception as e:
            logger.error(f"Error saving to cache: {str(e)}")
