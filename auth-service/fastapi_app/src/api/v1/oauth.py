"""OAuth endpoints for social authentication."""
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status, Path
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
from src.services.oauth_providers import get_available_providers

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/oauth", tags=["OAuth"])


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
    "/{provider}/login",
    response_model=OAuthLoginResponse,
    summary="Initiate OAuth login",
    description="Generate OAuth authorization URL for user login with any provider",
    responses={
        200: {
            "description": "Authorization URL generated successfully",
            "model": OAuthLoginResponse,
        },
        400: {"description": "Unknown OAuth provider"},
        500: {"description": "Internal server error"},
    },
)
async def oauth_login(
    provider: Annotated[str, Path(description="OAuth provider name (e.g., 'google', 'facebook')")],
    request: Request,
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> OAuthLoginResponse:
    """Initiate OAuth login flow for any provider.

    Returns authorization URL that client should redirect user to.
    """
    try:
        # Generate callback URL
        redirect_uri = str(
            request.url_for("oauth_callback", provider=provider)
        )

        # Get authorization URL and state
        authorization_url, state = await oauth_service.get_authorization_url(
            provider_name=provider,
            redirect_uri=redirect_uri
        )

        logger.info(f"{provider} OAuth login initiated")

        return OAuthLoginResponse(
            authorization_url=authorization_url, state=state
        )
    except ValueError as e:
        logger.error(f"Unknown OAuth provider: {provider}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error initiating {provider} OAuth: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initiate OAuth login",
        )


@router.get(
    "/{provider}/callback",
    response_model=TokenResponse,
    summary="OAuth callback",
    description="Handle callback from OAuth provider and return JWT tokens",
    responses={
        200: {
            "description": "Login successful, JWT tokens returned",
            "model": TokenResponse,
        },
        400: {"description": "Invalid state or authorization code"},
        500: {"description": "Internal server error"},
    },
)
async def oauth_callback(
    provider: Annotated[str, Path(description="OAuth provider name")],
    code: str,
    state: str,
    request: Request,
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Handle OAuth callback from any provider.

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
        redirect_uri = str(request.url_for("oauth_callback", provider=provider))

        # Exchange code for token
        token = await oauth_service.exchange_code_for_token(
            provider_name=provider,
            code=code,
            redirect_uri=redirect_uri
        )

        # Get user info from provider
        user_info = await oauth_service.get_user_info(
            provider_name=provider,
            token=token
        )

        # Find or create user
        user, is_new = await oauth_service.find_or_create_user(
            provider_name=provider,
            user_info=user_info,
            token=token
        )

        # Generate JWT tokens
        tokens = await auth_service.create_tokens(
            user=user,
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
        )

        logger.info(
            f"{provider} OAuth callback successful for user: {user.login} "
            f"(new_user: {is_new})"
        )

        return tokens

    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Unknown OAuth provider in callback: {provider}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error in {provider} OAuth callback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to complete OAuth login",
        )


@router.post(
    "/{provider}/link",
    response_model=MessageResponse,
    summary="Link OAuth account",
    description="Link OAuth account to current authenticated user",
    responses={
        200: {
            "description": "OAuth account linked successfully",
            "model": MessageResponse,
        },
        400: {"description": "Invalid state or already linked to another user"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def link_oauth_account(
    provider: Annotated[str, Path(description="OAuth provider name")],
    code: str,
    state: str,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user_from_token)],
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> MessageResponse:
    """Link OAuth account to current user.

    Requires authentication. Links OAuth account to the currently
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
        redirect_uri = str(request.url_for("oauth_callback", provider=provider))

        # Exchange code for token
        token = await oauth_service.exchange_code_for_token(
            provider_name=provider,
            code=code,
            redirect_uri=redirect_uri
        )

        # Get user info
        user_info = await oauth_service.get_user_info(
            provider_name=provider,
            token=token
        )

        # Link account
        await oauth_service.link_social_account(
            user_id=current_user.id,
            provider_name=provider,
            user_info=user_info,
            token=token,
        )

        logger.info(
            f"{provider} account linked to user: {current_user.login} "
            f"(ID: {current_user.id})"
        )

        return MessageResponse(message=f"{provider} account linked successfully")

    except ValueError as e:
        logger.warning(f"Failed to link {provider} account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error linking {provider} account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to link {provider} account",
        )


@router.delete(
    "/{provider}/unlink",
    response_model=MessageResponse,
    summary="Unlink OAuth account",
    description="Unlink OAuth account from current authenticated user",
    responses={
        200: {
            "description": "OAuth account unlinked successfully",
            "model": MessageResponse,
        },
        401: {"description": "Not authenticated"},
        404: {"description": "OAuth account not linked"},
        500: {"description": "Internal server error"},
    },
)
async def unlink_oauth_account(
    provider: Annotated[str, Path(description="OAuth provider name")],
    current_user: Annotated[User, Depends(get_current_user_from_token)],
    oauth_service: Annotated[OAuthService, Depends(get_oauth_service)],
) -> MessageResponse:
    """Unlink OAuth account from current user.

    Requires authentication. Removes the link between the user's account
    and their OAuth account.
    """
    try:
        await oauth_service.unlink_social_account(
            user_id=current_user.id, provider=provider
        )

        logger.info(
            f"{provider} account unlinked from user: {current_user.login} "
            f"(ID: {current_user.id})"
        )

        return MessageResponse(message=f"{provider} account unlinked successfully")

    except Exception as e:
        logger.error(f"Error unlinking {provider} account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{provider} account not found or already unlinked",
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
