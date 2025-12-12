"""OAuth provider abstraction layer.
"""
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Optional, Type

from authlib.integrations.httpx_client import AsyncOAuth2Client
from pydantic import BaseModel

from src.core.config import settings

logger = logging.getLogger(__name__)


class OAuthUserInfo(BaseModel):
    """Generic OAuth user information."""

    provider_user_id: str
    email: str
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    picture: Optional[str] = None


class OAuthProvider(ABC):
    """Base class for OAuth providers.
    
    """

    def __init__(self, provider_name: str):
        """Initialize OAuth provider.
        
        Args:
            provider_name: Name of the provider (e.g., 'google', 'facebook')
        """
        self.provider_name = provider_name
        self.client_id = self._get_client_id()
        self.client_secret = self._get_client_secret()

    @abstractmethod
    def _get_client_id(self) -> str:
        """Get OAuth client ID from settings.
        
        Returns:
            Client ID for this provider
        """
        pass

    @abstractmethod
    def _get_client_secret(self) -> str:
        """Get OAuth client secret from settings.
        
        Returns:
            Client secret for this provider
        """
        pass

    @abstractmethod
    def get_authorize_url(self) -> str:
        """Get OAuth authorization URL.
        
        Returns:
            Authorization URL for this provider
        """
        pass

    @abstractmethod
    def get_token_url(self) -> str:
        """Get OAuth token exchange URL.
        
        Returns:
            Token URL for this provider
        """
        pass

    @abstractmethod
    def get_userinfo_url(self) -> str:
        """Get user info API URL.
        
        Returns:
            User info URL for this provider
        """
        pass

    @abstractmethod
    def get_scope(self) -> str:
        """Get OAuth scope.
        
        Returns:
            Scope string for this provider
        """
        pass

    @abstractmethod
    async def parse_user_info(self, user_data: dict) -> OAuthUserInfo:
        """Parse provider-specific user data to generic format.
        
        Args:
            user_data: Raw user data from provider API
            
        Returns:
            Normalized user information
        """
        pass

    async def create_authorization_url(
        self, redirect_uri: str, state: str
    ) -> str:
        """Create authorization URL with state.
        
        Args:
            redirect_uri: Callback URL
            state: CSRF protection state
            
        Returns:
            Complete authorization URL
        """
        client = AsyncOAuth2Client(
            client_id=self.client_id,
            client_secret=self.client_secret,
            redirect_uri=redirect_uri,
        )

        authorization_url, _ = client.create_authorization_url(
            self.get_authorize_url(),
            scope=self.get_scope(),
            state=state,
        )

        logger.info(
            f"Generated {self.provider_name} authorization URL with state: {state}"
        )

        return authorization_url

    async def exchange_code_for_token(
        self, code: str, redirect_uri: str
    ) -> dict:
        """Exchange authorization code for access token.
        
        Args:
            code: Authorization code from provider
            redirect_uri: Callback URL (must match the one used in auth)
            
        Returns:
            Token dictionary with access_token, refresh_token, etc.
        """
        client = AsyncOAuth2Client(
            client_id=self.client_id,
            client_secret=self.client_secret,
            redirect_uri=redirect_uri,
        )

        token = await client.fetch_token(
            self.get_token_url(),
            code=code,
        )

        logger.info(
            f"Successfully exchanged code for access token: {self.provider_name}"
        )

        return token

    async def get_user_info(self, token: dict) -> OAuthUserInfo:
        """Get user info from provider.
        
        Args:
            token: Token dictionary with access_token
            
        Returns:
            Normalized user information
        """
        client = AsyncOAuth2Client(
            client_id=self.client_id,
            client_secret=self.client_secret,
            token=token,
        )

        resp = await client.get(self.get_userinfo_url())
        user_data = resp.json()

        logger.info(
            f"Retrieved user info from {self.provider_name}: "
            f"{user_data.get('email')}"
        )

        return await self.parse_user_info(user_data)


class GoogleOAuthProvider(OAuthProvider):
    """Google OAuth 2.0 provider implementation."""

    def __init__(self):
        """Initialize Google OAuth provider."""
        super().__init__("google")

    def _get_client_id(self) -> str:
        """Get Google client ID from settings."""
        return settings.google_client_id

    def _get_client_secret(self) -> str:
        """Get Google client secret from settings."""
        return settings.google_client_secret

    def get_authorize_url(self) -> str:
        """Get Google authorization URL."""
        return "https://accounts.google.com/o/oauth2/v2/auth"

    def get_token_url(self) -> str:
        """Get Google token exchange URL."""
        return "https://oauth2.googleapis.com/token"

    def get_userinfo_url(self) -> str:
        """Get Google user info API URL."""
        return "https://www.googleapis.com/oauth2/v1/userinfo"

    def get_scope(self) -> str:
        """Get Google OAuth scope."""
        return "openid email profile"

    async def parse_user_info(self, user_data: dict) -> OAuthUserInfo:
        """Parse Google user data to generic format.
        
        Args:
            user_data: Raw user data from Google API
            
        Returns:
            Normalized user information
        """
        return OAuthUserInfo(
            provider_user_id=user_data["id"],
            email=user_data["email"],
            given_name=user_data.get("given_name"),
            family_name=user_data.get("family_name"),
            picture=user_data.get("picture"),
        )


# Registry of all available OAuth providers
_PROVIDERS: Dict[str, Type[OAuthProvider]] = {}


def register_provider(provider_class: Type[OAuthProvider]) -> None:
    """Register an OAuth provider.
    
    Args:
        provider_class: Provider class to register
    """
    # Create instance to get provider name
    instance = provider_class()
    _PROVIDERS[instance.provider_name] = provider_class
    logger.info(f"Registered OAuth provider: {instance.provider_name}")


def get_provider(provider_name: str) -> OAuthProvider:
    """Get OAuth provider by name.
    
    Args:
        provider_name: Name of the provider (e.g., 'google', 'facebook')
        
    Returns:
        OAuth provider instance
        
    Raises:
        ValueError: If provider not found
    """
    provider_class = _PROVIDERS.get(provider_name)
    if not provider_class:
        raise ValueError(
            f"Unknown OAuth provider: {provider_name}. "
            f"Available providers: {', '.join(_PROVIDERS.keys())}"
        )
    
    return provider_class()


def get_available_providers() -> list[str]:
    """Get list of available OAuth providers.
    
    Returns:
        List of provider names
    """
    return list(_PROVIDERS.keys())


# Register available providers
register_provider(GoogleOAuthProvider)
