"""Clerk JWT verification middleware for FastAPI.

Every protected route calls `get_current_user` as a dependency.
In development (CLERK_SECRET_KEY not set) the middleware passes through
with a dev identity so local testing without Clerk still works.
"""

import httpx
from functools import lru_cache
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from src.core.config import settings

_bearer = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    """Fetch Clerk JWKS — cached for the process lifetime (refreshed on restart)."""
    if not settings.clerk_jwks_url:
        return {}
    resp = httpx.get(settings.clerk_jwks_url, timeout=10)
    resp.raise_for_status()
    return resp.json()


class CurrentUser:
    def __init__(self, user_id: str, email: str, role: str = "viewer"):
        self.user_id = user_id
        self.email = email
        self.role = role


_DEV_USER = CurrentUser(user_id="dev", email="dev@local", role="admin")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> CurrentUser:
    # Dev mode — Clerk not configured, allow everything
    if not settings.clerk_secret_key:
        return _DEV_USER

    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")

    token = credentials.credentials
    jwks = _get_jwks()

    try:
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            options={"verify_aud": False},
        )
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))

    user_id: str = payload.get("sub", "")
    email: str = (
        payload.get("email")
        or payload.get("primary_email_address", "")
        or ""
    )
    # Map Clerk metadata role; default viewer
    role: str = payload.get("public_metadata", {}).get("role", "viewer")

    return CurrentUser(user_id=user_id, email=email, role=role)


def require_role(*roles: str):
    """Dependency factory that enforces role membership."""
    async def _check(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return _check
