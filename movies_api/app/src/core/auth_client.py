"""HTTP client for Auth service integration."""
import logging
from typing import Optional

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)


class AuthClient:
    """Client for communicating with Auth service."""

    def __init__(self):
        """Initialize Auth client."""
        self.base_url = settings.auth_service_url
        self.timeout = 5.0  # 5 seconds timeout
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """Async context manager entry."""
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()

    async def verify_token(
        self, token: str, request_id: Optional[str] = None
    ) -> Optional[dict]:
        """
        Verify JWT token with Auth service.

        Args:
            token: JWT access token
            request_id: x-request-id for tracing (optional)

        Returns:
            User information dict if token is valid, None otherwise
            Dict contains: user_id, login, roles, is_superuser

        Raises:
            httpx.TimeoutException: If request times out
            httpx.HTTPError: If HTTP error occurs
        """
        if not self._client:
            raise RuntimeError(
                "AuthClient not initialized. Use async context manager."
            )

        try:
            # Подготовка headers с x-request-id для propagation
            headers = {"Authorization": f"Bearer {token}"}
            if request_id:
                headers["x-request-id"] = request_id
                logger.debug(f"Propagating x-request-id: {request_id}")

            response = await self._client.get(
                "/api/v1/auth/verify",
                headers=headers,
            )

            if response.status_code == 200:
                data = response.json()
                logger.info(f"Token verified for user: {data.get('login')}")
                return data
            elif response.status_code == 401:
                logger.warning("Token verification failed: invalid or expired token")
                return None
            elif response.status_code == 403:
                logger.warning("Token verification failed: user is not active")
                return None
            else:
                logger.error(
                    f"Unexpected response from Auth service: {response.status_code}"
                )
                return None

        except httpx.TimeoutException:
            logger.error(
                f"Timeout while verifying token with Auth service at {self.base_url}"
            )
            raise
        except httpx.HTTPError as e:
            logger.error(f"HTTP error while verifying token: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error while verifying token: {str(e)}")
            raise


# Global auth client instance
_auth_client: Optional[AuthClient] = None


def get_auth_client() -> AuthClient:
    """Get global Auth client instance."""
    global _auth_client
    if _auth_client is None:
        _auth_client = AuthClient()
    return _auth_client
