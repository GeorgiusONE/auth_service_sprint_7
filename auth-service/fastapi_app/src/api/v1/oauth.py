"""OAuth endpoints for social authentication."""
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_from_token
from src.db.postgres import get_db
from src.db.redis_db import get_redis
from src.models.entity import User
from src.models.schemas import (
    MessageResponse,
    OAuthLoginResponse,
    SocialAccountResponse,
    TokenResponse,
)
from src.services.auth import AuthService
from src.services.oauth import OAuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/oauth/google", tags=["OAuth"])


async def get_oauth_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> OAuthService:
    """Get OAuth service instance."""
    return OAuthService(db=db, redis=redis)


async def get_auth_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> AuthService:
    """Get Auth service instance."""
    return AuthService(db=db, redis=redis)


@router.get(
    "/login",
    response_model=OAuthLoginResponse,
    summary="Initiate Google OAuth login",
    description="Generate Google OAuth authorization URL for user login",
    responses={
        200: {
            "description": "Authorization URL generated successfully",
            "model": OAuthLoginResponse,
        },
        500: {"description": "Internal server error"},
    },
)
async def google_login(
    request: Request,
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> OAuthLoginResponse:
    """Initiate Google OAuth login flow.

    Returns authorization URL that client should redirect user to.
    """
    try:
        # Generate callback URL
        redirect_uri = str(
            request.url_for("google_callback")
        )

        # Get authorization URL and state
        authorization_url, state = await oauth_service.get_authorization_url(
            redirect_uri
        )

        logger.info("Google OAuth login initiated")

        return OAuthLoginResponse(
            authorization_url=authorization_url, state=state
        )
    except Exception as e:
        logger.error(f"Error initiating Google OAuth: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initiate OAuth login",
        )


@router.get(
    "/callback",
    response_model=TokenResponse,
    summary="Google OAuth callback",
    description="Handle callback from Google OAuth and return JWT tokens",
    responses={
        200: {
            "description": "Login successful, JWT tokens returned",
            "model": TokenResponse,
        },
        400: {"description": "Invalid state or authorization code"},
        500: {"description": "Internal server error"},
    },
)
async def google_callback(
    code: str,
    state: str,
    request: Request,
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Handle Google OAuth callback.

    Exchanges authorization code for tokens, creates/finds user,
    and returns JWT tokens for authentication.
    """
    try:
        # Verify state for CSRF protection
        if not await oauth_service.verify_state(state):
            logger.warning(f"Invalid OAuth state received: {state}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid state parameter",
            )

        # Generate callback URL (must match the one used in login)
        redirect_uri = str(request.url_for("google_callback"))

        # Exchange code for token
        token = await oauth_service.exchange_code_for_token(
            code, redirect_uri
        )

        # Get user info from Google
        google_user_info = await oauth_service.get_user_info(token)

        # Find or create user
        user, is_new = await oauth_service.find_or_create_user(
            google_user_info, token
        )

        # Generate JWT tokens
        tokens = await auth_service.create_tokens(
            user=user,
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
        )

        logger.info(
            f"Google OAuth callback successful for user: {user.login} "
            f"(new_user: {is_new})"
        )

        return tokens

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in Google OAuth callback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to complete OAuth login",
        )


@router.post(
    "/link",
    response_model=MessageResponse,
    summary="Link Google account",
    description="Link Google account to current authenticated user",
    responses={
        200: {
            "description": "Google account linked successfully",
            "model": MessageResponse,
        },
        400: {"description": "Invalid state or already linked to another user"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def link_google_account(
    code: str,
    state: str,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user_from_token)],
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> MessageResponse:
    """Link Google account to current user.

    Requires authentication. Links Google account to the currently
    logged-in user.
    """
    try:
        # Verify state
        if not await oauth_service.verify_state(state):
            logger.warning(f"Invalid OAuth state for link: {state}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid state parameter",
            )

        # Generate callback URL
        redirect_uri = str(request.url_for("google_callback"))

        # Exchange code for token
        token = await oauth_service.exchange_code_for_token(
            code, redirect_uri
        )

        # Get user info
        google_user_info = await oauth_service.get_user_info(token)

        # Link account
        await oauth_service.link_social_account(
            user_id=current_user.id,
            google_user_info=google_user_info,
            token=token,
        )

        logger.info(
            f"Google account linked to user: {current_user.login} "
            f"(ID: {current_user.id})"
        )

        return MessageResponse(message="Google account linked successfully")

    except ValueError as e:
        logger.warning(f"Failed to link Google account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error linking Google account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to link Google account",
        )


@router.delete(
    "/unlink",
    response_model=MessageResponse,
    summary="Unlink Google account",
    description="Unlink Google account from current authenticated user",
    responses={
        200: {
            "description": "Google account unlinked successfully",
            "model": MessageResponse,
        },
        401: {"description": "Not authenticated"},
        404: {"description": "Google account not linked"},
        500: {"description": "Internal server error"},
    },
)
async def unlink_google_account(
    current_user: Annotated[User, Depends(get_current_user_from_token)],
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> MessageResponse:
    """Unlink Google account from current user.

    Requires authentication. Removes the link between the user's account
    and their Google account.
    """
    try:
        await oauth_service.unlink_social_account(
            user_id=current_user.id, provider="google"
        )

        logger.info(
            f"Google account unlinked from user: {current_user.login} "
            f"(ID: {current_user.id})"
        )

        return MessageResponse(message="Google account unlinked successfully")

    except Exception as e:
        logger.error(f"Error unlinking Google account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Google account not found or already unlinked",
        )


@router.get(
    "/accounts",
    response_model=list[SocialAccountResponse],
    summary="Get linked social accounts",
    description="Get all social accounts linked to current user",
    responses={
        200: {
            "description": "List of linked social accounts",
            "model": list[SocialAccountResponse],
        },
        401: {"description": "Not authenticated"},
    },
)
async def get_social_accounts(
    current_user: Annotated[User, Depends(get_current_user_from_token)],
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> list[SocialAccountResponse]:
    """Get all social accounts linked to current user.

    Returns list of all OAuth providers linked to the user's account.
    """
    try:
        social_accounts = await oauth_service.get_user_social_accounts(
            current_user.id
        )

        return [
            SocialAccountResponse(
                id=account.id,
                provider=account.provider,
                email=account.email,
                created_at=account.created_at,
            )
            for account in social_accounts
        ]

    except Exception as e:
        logger.error(f"Error getting social accounts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve social accounts",
        )
