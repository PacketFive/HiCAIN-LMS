"""Authentication service – JWT tokens, password hashing, email verification."""

import random
import string
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.models import User, UserRole
from app.utils.logger import get_logger

log = get_logger(__name__)
bearer = HTTPBearer(auto_error=False)


# ── Password helpers ──────────────────────────────────────────────────────────


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


# ── JWT ───────────────────────────────────────────────────────────────────────


def create_access_token(user_id: str, role: str) -> str:
    exp = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode({"sub": user_id, "role": role, "exp": exp, "type": "access"}, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(user_id: str) -> str:
    exp = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
    return jwt.encode({"sub": user_id, "exp": exp, "type": "refresh"}, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    """Decode and verify a JWT. Raises JWTError on failure."""
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])


# ── Email verification codes ─────────────────────────────────────────────────


def generate_verification_code() -> tuple[str, datetime]:
    code = "".join(random.choices(string.digits, k=6))
    expires_at = datetime.now(UTC) + timedelta(minutes=30)
    return code, expires_at


# ── FastAPI dependencies ──────────────────────────────────────────────────────


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    exc = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing token", headers={"WWW-Authenticate": "Bearer"})
    if not credentials:
        raise exc
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise exc
        user_id: str = payload["sub"]
    except (JWTError, KeyError):
        raise exc from None

    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))  # noqa: E712
    user = result.scalar_one_or_none()
    if not user:
        raise exc
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Email address not verified")
    return user


async def require_instructor(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Instructors, TAs, CAs, and admins can manage course content."""
    if current_user.role not in (
        UserRole.instructor,
        UserRole.teaching_assistant,
        UserRole.course_admin,
        UserRole.admin,
    ):
        raise HTTPException(status_code=403, detail="Instructor role required")
    return current_user


async def require_ta(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Teaching Assistants, Instructors, Course Admins, and Admins."""
    if current_user.role not in (
        UserRole.teaching_assistant,
        UserRole.instructor,
        UserRole.course_admin,
        UserRole.admin,
    ):
        raise HTTPException(status_code=403, detail="Teaching Assistant role required")
    return current_user


async def require_ra(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Research Assistants, Instructors, and Admins can contribute content."""
    if current_user.role not in (
        UserRole.research_assistant,
        UserRole.instructor,
        UserRole.admin,
    ):
        raise HTTPException(status_code=403, detail="Research Assistant role required")
    return current_user


async def require_course_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Course Admins and LMS Admins can manage enrolments and course settings."""
    if current_user.role not in (UserRole.course_admin, UserRole.admin):
        raise HTTPException(status_code=403, detail="Course Admin role required")
    return current_user


async def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Admin role required")
    return current_user
