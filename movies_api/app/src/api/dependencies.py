"""Dependencies for API endpoints."""
from typing import Optional

from fastapi import HTTPException, Request, status


def get_current_user(request: Request) -> Optional[dict]:
    """
    Get current authenticated user from request state.

    This dependency extracts user information that was set by
    the AuthMiddleware during token verification.

    Args:
        request: FastAPI request object

    Returns:
        User info dict with user_id, login, roles, is_superuser
        or None if not authenticated

    Raises:
        HTTPException: 401 if authentication is required but not provided
    """
    user = getattr(request.state, "user", None)
    return user


def require_auth(request: Request) -> dict:
    """
    Require authentication for endpoint.

    Args:
        request: FastAPI request object

    Returns:
        User info dict

    Raises:
        HTTPException: 401 if not authenticated
    """
    user = get_current_user(request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_role(role_name: str):
    """
    Create a dependency that requires a specific role.

    Args:
        role_name: Name of the required role

    Returns:
        Dependency function that checks for the role

    Example:
        @router.get("/admin", dependencies=[Depends(require_role("admin"))])
        async def admin_endpoint():
            ...
    """
    def check_role(request: Request) -> dict:
        user = require_auth(request)
        roles = user.get("roles", [])
        
        if role_name not in roles and not user.get("is_superuser", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' required",
            )
        return user
    
    return check_role
