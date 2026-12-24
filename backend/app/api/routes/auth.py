"""Authentication endpoints: login, logout, and current user."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import create_access_token, get_current_user
from app.core.config import Settings, get_settings
from app.core.rbac import UserRole
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas import AuthResponse, LoginRequest, UserOut
from app.services.audit import log_audit_event
from pydantic import BaseModel, Field

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=256)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new public user account",
)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Create a standard public/student account (role is enforced server-side)."""
    email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        role=UserRole.STUDENT,
        can_publish=False,
        is_active=True,
    )
    db.add(user)
    db.flush()

    token = create_access_token(user, settings)
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    log_audit_event(
        db,
        actor=user,
        action="auth.register",
        target_type="user",
        target_id=user.id,
        details="Public user self-registered (role=student).",
    )
    db.commit()
    db.refresh(user)
    return AuthResponse(access_token=token, user=serialize_user(user))


def serialize_user(user: User) -> UserOut:
    """Convert ORM User to safe public response schema (never exposes hash)."""
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        can_publish=user.can_publish,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/login", response_model=AuthResponse, summary="Sign in to CampusSeal")
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Authenticate email/password with Argon2id and issue a signed JWT cookie + token."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))

    if not user or not verify_password(payload.password, user.hashed_password):
        log_audit_event(
            db,
            actor=None,
            actor_email_override=normalized_email,
            action="auth.login_failed",
            target_type="user",
            target_id=normalized_email,
            details="Invalid credentials.",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    token = create_access_token(user, settings)
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )

    log_audit_event(
        db,
        actor=user,
        action="auth.login",
        target_type="user",
        target_id=user.id,
        details=f"Signed in with role '{user.role.value}'.",
    )
    db.commit()

    return AuthResponse(access_token=token, user=serialize_user(user))


@router.post("/logout", summary="Sign out of CampusSeal")
def logout(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Clear the HttpOnly session cookie and record the logout event."""
    response.delete_cookie(key=settings.cookie_name, path="/")
    log_audit_event(
        db,
        actor=current_user,
        action="auth.logout",
        target_type="user",
        target_id=current_user.id,
        details="User signed out.",
    )
    db.commit()
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=UserOut, summary="Get current authenticated user")
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's profile derived from server-side DB state."""
    return serialize_user(current_user)
