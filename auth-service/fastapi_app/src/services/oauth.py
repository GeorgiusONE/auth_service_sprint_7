"""OAuth service for social authentication."""
import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple
from uuid import UUID

from authlib.integrations.httpx_client import AsyncOAuth2Client
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.config import settings
from src.core.exceptions import UserNotFoundError
from src.models.entity import SocialAccount, User, UserRole
from src.models.schemas import GoogleUserInfo

logger = logging.getLogger(__name__)


class OAuthService:
    """Service for OAuth operations."""

    def __init__(self, db: AsyncSession, redis: Redis):
        """Initialize OAuth service.

        Args:
            db: Database session
            redis: Redis client
        """
        self.db = db
        self.redis = redis

    async def get_authorization_url(
        self, redirect_uri: str
    ) -> Tuple[str, str]:
        """Generate Google OAuth authorization URL.

        Args:
            redirect_uri: Callback URL for OAuth

        Returns:
            Tuple of (authorization_url, state)
        """
        # Generate state for CSRF protection
        state = secrets.token_urlsafe(32)

        # Save state to Redis with TTL (5 minutes)
        await self.redis.setex(f"oauth:state:{state}", 300, "valid")

        # Create OAuth client
        client = AsyncOAuth2Client(
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=redirect_uri,
        )

        # Generate authorization URL
        authorization_url, _ = client.create_authorization_url(
            "https://accounts.google.com/o/oauth2/v2/auth",
            scope="openid email profile",
            state=state,
        )

        logger.info(f"Generated OAuth authorization URL with state: {state}")

        return authorization_url, state

    async def verify_state(self, state: str) -> bool:
        """Verify OAuth state for CSRF protection.

        Args:
            state: State parameter from OAuth callback

        Returns:
            True if state is valid, False otherwise
        """
        stored_state = await self.redis.get(f"oauth:state:{state}")
        if stored_state:
            # Delete state after verification (one-time use)
            await self.redis.delete(f"oauth:state:{state}")
            logger.info(f"OAuth state verified: {state}")
            return True

        logger.warning(f"Invalid OAuth state: {state}")
        return False

    async def exchange_code_for_token(
        self, code: str, redirect_uri: str
    ) -> dict:
        """Exchange authorization code for access token.

        Args:
            code: Authorization code from Google
            redirect_uri: Callback URL (must match the one used in auth)

        Returns:
            Token dictionary with access_token, refresh_token, etc.
        """
        client = AsyncOAuth2Client(
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=redirect_uri,
        )

        token = await client.fetch_token(
            "https://oauth2.googleapis.com/token",
            code=code,
        )

        logger.info("Successfully exchanged code for access token")

        return token

    async def get_user_info(self, token: dict) -> GoogleUserInfo:
        """Get user info from Google.

        Args:
            token: Token dictionary with access_token

        Returns:
            Google user information
        """
        client = AsyncOAuth2Client(
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            token=token,
        )

        resp = await client.get(
            "https://www.googleapis.com/oauth2/v1/userinfo"
        )
        user_info = resp.json()

        logger.info(f"Retrieved user info from Google: {user_info.get('email')}")

        return GoogleUserInfo(**user_info)

    async def find_or_create_user(
        self, google_user_info: GoogleUserInfo, token: dict
    ) -> Tuple[User, bool]:
        """Find existing user or create new one.

        Args:
            google_user_info: User information from Google
            token: OAuth token dictionary

        Returns:
            Tuple of (User, is_new_user)
        """
        # Check if social account exists
        stmt = (
            select(SocialAccount)
            .options(
                selectinload(SocialAccount.user).selectinload(User.user_roles)
            )
            .where(
                SocialAccount.provider == "google",
                SocialAccount.provider_user_id == google_user_info.id,
            )
        )
        result = await self.db.execute(stmt)
        social_account = result.scalar_one_or_none()

        if social_account:
            # User already exists - update token
            user = social_account.user
            social_account.access_token = token.get("access_token")
            social_account.refresh_token = token.get("refresh_token")
            expires_in = token.get("expires_in", 3600)
            social_account.token_expires_at = datetime.utcnow() + timedelta(
                seconds=expires_in
            )
            social_account.updated_at = datetime.utcnow()
            await self.db.commit()

            logger.info(
                f"Existing user logged in via Google: {user.login} "
                f"(ID: {user.id})"
            )

            return user, False

        # Check if user with this email exists
        stmt = (
            select(User)
            .options(selectinload(User.user_roles))
            .where(User.login == google_user_info.email)
        )
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        is_new_user = False
        if not user:
            # Create new user
            user = User(
                login=google_user_info.email,
                password=secrets.token_urlsafe(32),  # Random password
                first_name=google_user_info.given_name or "",
                last_name=google_user_info.family_name or "",
            )
            self.db.add(user)
            await self.db.flush()
            is_new_user = True

            logger.info(
                f"New user created via Google: {user.login} (ID: {user.id})"
            )

        # Create social account
        expires_in = token.get("expires_in", 3600)
        new_social_account = SocialAccount(
            user_id=user.id,
            provider="google",
            provider_user_id=google_user_info.id,
            email=google_user_info.email,
            access_token=token.get("access_token"),
            refresh_token=token.get("refresh_token"),
            token_expires_at=datetime.utcnow() + timedelta(seconds=expires_in),
        )
        self.db.add(new_social_account)
        await self.db.commit()
        await self.db.refresh(user)

        logger.info(
            f"Google account linked to user: {user.login} (ID: {user.id})"
        )

        return user, is_new_user

    async def link_social_account(
        self, user_id: UUID, google_user_info: GoogleUserInfo, token: dict
    ) -> SocialAccount:
        """Link Google account to existing user.

        Args:
            user_id: User ID to link account to
            google_user_info: User information from Google
            token: OAuth token dictionary

        Returns:
            Created or updated social account

        Raises:
            ValueError: If Google account is already linked to another user
        """
        # Check if already linked
        stmt = select(SocialAccount).where(
            SocialAccount.provider == "google",
            SocialAccount.provider_user_id == google_user_info.id,
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            if existing.user_id != user_id:
                logger.warning(
                    f"Attempt to link Google account already linked to "
                    f"another user: {google_user_info.email}"
                )
                raise ValueError(
                    "This Google account is already linked to another user"
                )

            # Update existing link
            existing.access_token = token.get("access_token")
            existing.refresh_token = token.get("refresh_token")
            expires_in = token.get("expires_in", 3600)
            existing.token_expires_at = datetime.utcnow() + timedelta(
                seconds=expires_in
            )
            existing.updated_at = datetime.utcnow()
            await self.db.commit()

            logger.info(
                f"Updated existing Google link for user: {user_id}"
            )

            return existing

        # Create new link
        expires_in = token.get("expires_in", 3600)
        social_account = SocialAccount(
            user_id=user_id,
            provider="google",
            provider_user_id=google_user_info.id,
            email=google_user_info.email,
            access_token=token.get("access_token"),
            refresh_token=token.get("refresh_token"),
            token_expires_at=datetime.utcnow() + timedelta(seconds=expires_in),
        )
        self.db.add(social_account)
        await self.db.commit()

        logger.info(f"Google account linked to user: {user_id}")

        return social_account

    async def unlink_social_account(
        self, user_id: UUID, provider: str
    ) -> None:
        """Unlink social account from user.

        Args:
            user_id: User ID
            provider: OAuth provider name (e.g., 'google')

        Raises:
            UserNotFoundError: If social account not found
        """
        stmt = select(SocialAccount).where(
            SocialAccount.user_id == user_id,
            SocialAccount.provider == provider,
        )
        result = await self.db.execute(stmt)
        social_account = result.scalar_one_or_none()

        if not social_account:
            logger.warning(
                f"Attempt to unlink non-existent social account: "
                f"user_id={user_id}, provider={provider}"
            )
            raise UserNotFoundError()

        await self.db.delete(social_account)
        await self.db.commit()

        logger.info(
            f"Social account unlinked: user_id={user_id}, provider={provider}"
        )

    async def get_user_social_accounts(
        self, user_id: UUID
    ) -> list[SocialAccount]:
        """Get all social accounts for a user.

        Args:
            user_id: User ID

        Returns:
            List of social accounts
        """
        stmt = select(SocialAccount).where(SocialAccount.user_id == user_id)
        result = await self.db.execute(stmt)
        social_accounts = result.scalars().all()

        return list(social_accounts)
