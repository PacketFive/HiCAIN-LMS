"""Auth routes – register, verify-email, login, refresh, me."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.models import User, UserRole
from app.core.schemas import (
    GoogleCallbackResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserUpdate,
    VerifyEmailRequest,
)
from app.services.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_verification_code,
    get_current_user,
    hash_password,
    verify_password,
)
from app.services.email import send_verification_email
from app.utils.logger import get_logger

router = APIRouter(prefix="/auth", tags=["auth"])
log = get_logger(__name__)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Register a new learner account. Sends a verification code by email."""
    # Check uniqueness
    existing = await db.execute(select(User).where((User.username == body.username) | (User.email == body.email)))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Username or email already registered")

    code, expires_at = generate_verification_code()
    user = User(
        username=body.username,
        email=body.email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        verification_code=code,
        code_expires_at=expires_at,
    )
    db.add(user)
    await db.flush()
    await send_verification_email(body.email, code)
    log.info("Registered new user: %s (%s)", body.username, body.email)
    return {"message": "Registration successful. Check your email for the verification code."}


@router.post("/verify-email")
async def verify_email(
    body: VerifyEmailRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Verify email with the 6-digit code."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user or user.verification_code != body.code:
        raise HTTPException(status_code=400, detail="Invalid verification code")
    if user.code_expires_at and user.code_expires_at < datetime.now(UTC):
        raise HTTPException(status_code=400, detail="Verification code expired")
    user.email_verified = True
    user.verification_code = None
    user.code_expires_at = None
    log.info("Email verified for user: %s", user.username)
    return {"message": "Email verified successfully. You can now log in."}


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Authenticate and receive JWT access + refresh tokens."""
    result = await db.execute(select(User).where(User.username == body.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Email not verified – check your inbox")

    access = create_access_token(user.id, user.role)
    refresh = create_refresh_token(user.id)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    body: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Exchange a refresh token for a new access token."""
    from jose import JWTError
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid refresh token") from None

    result = await db.execute(select(User).where(User.id == payload["sub"]))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return TokenResponse(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserOut)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Return the authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserOut)
async def update_me(
    body: UserUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Update profile fields."""
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(current_user, field, value)
    return current_user


# ── Google OAuth2 SSO ─────────────────────────────────────────────────────────

import hashlib
import secrets
import urllib.parse

import httpx

_GOOGLE_AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO  = "https://www.googleapis.com/oauth2/v3/userinfo"
_GOOGLE_SCOPES    = "openid email profile"


@router.get("/google", summary="Initiate Google SSO login")
async def google_login() -> dict:
    """
    Returns the Google OAuth2 authorization URL.
    The frontend should redirect the browser to ``redirect_url``.

    Requires ``LMS_GOOGLE_CLIENT_ID`` and ``LMS_GOOGLE_CLIENT_SECRET`` to be set.
    """
    if not settings.google_client_id:
        raise HTTPException(status_code=501, detail="Google SSO is not configured on this server")

    state = secrets.token_urlsafe(32)
    params = {
        "client_id":     settings.google_client_id,
        "redirect_uri":  settings.google_redirect_uri,
        "response_type": "code",
        "scope":         _GOOGLE_SCOPES,
        "state":         state,
        "access_type":   "offline",
        "prompt":        "select_account",
    }
    url = _GOOGLE_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return {"redirect_url": url, "state": state}


@router.get("/google/callback", response_model=GoogleCallbackResponse, summary="Google SSO callback")
async def google_callback(
    code: str,
    state: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> GoogleCallbackResponse:
    """
    Handles the redirect from Google after the user grants consent.

    - Exchanges the ``code`` for tokens.
    - Fetches the Google user profile.
    - If a user with this ``google_id`` exists → logs them in.
    - If the email is already registered with a local account → links the Google ID.
    - Otherwise → creates a new account (email pre-verified, role=learner).
    - Returns HiCAIN LMS JWT tokens.
    """
    if not settings.google_client_id:
        raise HTTPException(status_code=501, detail="Google SSO is not configured on this server")

    # ── Exchange authorisation code for Google tokens ─────────────────────────
    async with httpx.AsyncClient(timeout=15) as client:
        token_resp = await client.post(
            _GOOGLE_TOKEN_URL,
            data={
                "code":          code,
                "client_id":     settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri":  settings.google_redirect_uri,
                "grant_type":    "authorization_code",
            },
        )
    if token_resp.status_code != 200:
        log.warning("Google token exchange failed: %s", token_resp.text)
        raise HTTPException(status_code=400, detail="Failed to exchange Google authorisation code")

    google_tokens = token_resp.json()
    g_access_token = google_tokens.get("access_token")
    if not g_access_token:
        raise HTTPException(status_code=400, detail="No access token returned by Google")

    # ── Fetch Google user profile ─────────────────────────────────────────────
    async with httpx.AsyncClient(timeout=15) as client:
        info_resp = await client.get(
            _GOOGLE_USERINFO,
            headers={"Authorization": f"Bearer {g_access_token}"},
        )
    if info_resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to retrieve Google user profile")

    ginfo = info_resp.json()
    google_id: str = ginfo["sub"]
    email: str     = ginfo.get("email", "")
    full_name: str = ginfo.get("name", "")
    avatar_url: str | None = ginfo.get("picture")
    email_verified_by_google: bool = ginfo.get("email_verified", False)

    if not email:
        raise HTTPException(status_code=400, detail="Google account did not provide an email address")

    # ── Find or create user ───────────────────────────────────────────────────
    is_new_user = False

    # 1. Look up by google_id (returning user)
    result = await db.execute(select(User).where(User.google_id == google_id))
    user = result.scalar_one_or_none()

    if user is None:
        # 2. Look up by email (existing local account → link Google)
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is not None:
            # Link Google ID to existing account
            user.google_id = google_id
            user.oauth_provider = "google"
            if avatar_url and not user.avatar_url:
                user.avatar_url = avatar_url
            log.info("Linked Google SSO to existing account: %s", user.username)
        else:
            # 3. Create a new account
            is_new_user = True
            # Derive a unique username from the email local-part
            base_username = email.split("@")[0].lower()
            base_username = "".join(c for c in base_username if c.isalnum() or c in "-_")[:40] or "user"
            username = base_username
            # Ensure uniqueness by appending a short hash if needed
            existing_uname = await db.execute(select(User).where(User.username == username))
            if existing_uname.scalar_one_or_none():
                username = f"{base_username}{hashlib.sha1(google_id.encode()).hexdigest()[:6]}"

            user = User(
                username=username,
                email=email,
                hashed_password=None,          # SSO-only account — no local password
                full_name=full_name or None,
                avatar_url=avatar_url,
                role=UserRole.learner,
                is_active=True,
                email_verified=email_verified_by_google,
                oauth_provider="google",
                google_id=google_id,
            )
            db.add(user)
            await db.flush()
            log.info("Created new account via Google SSO: %s (%s)", user.username, email)

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    # ── Issue HiCAIN LMS JWT tokens ───────────────────────────────────────────
    access  = create_access_token(user.id, user.role)
    refresh = create_refresh_token(user.id)
    return GoogleCallbackResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        is_new_user=is_new_user,
    )
