"""Trusted RSA-3072 public-key registry endpoints (Admin only)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import require_roles
from app.core.config import Settings, get_settings
from app.core.crypto import generate_rsa_keypair
from app.core.rbac import UserRole
from app.db.session import get_db
from app.models.signing_key import SigningKey
from app.models.user import User
from app.schemas import SigningKeyCreate, SigningKeyOut, SigningKeyUpdate
from app.services.audit import log_audit_event

router = APIRouter(prefix="/keys", tags=["signing keys"])


def _serialize_key(key: SigningKey) -> SigningKeyOut:
    """Expose ONLY public key metadata — private key path/PEM never leaves server."""
    return SigningKeyOut(
        id=key.id,
        key_id=key.key_id,
        owner_user_id=key.owner_user_id,
        owner_name=key.owner.full_name if key.owner else "Unknown",
        algorithm=key.algorithm,
        public_key_pem=key.public_key_pem,
        key_fingerprint=key.key_fingerprint,
        is_development_key=key.is_development_key,
        is_trusted=key.is_trusted,
        is_active=key.is_active,
        created_at=key.created_at,
    )


@router.get("", response_model=list[SigningKeyOut], summary="List trusted public signing keys")
def list_signing_keys(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.FACULTY)),
) -> list[SigningKeyOut]:
    """Admin sees all keys; faculty see only their own keys."""
    stmt = select(SigningKey).order_by(SigningKey.created_at.desc())
    if current_user.role == UserRole.FACULTY:
        stmt = stmt.where(SigningKey.owner_user_id == current_user.id)
    keys = db.scalars(stmt).all()
    return [_serialize_key(k) for k in keys]


@router.post(
    "",
    response_model=SigningKeyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a new RSA-3072 signing key pair (Admin only)",
)
def create_signing_key(
    payload: SigningKeyCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> SigningKeyOut:
    """Generate a server-side RSA 3072-bit key pair and register its public key."""
    owner_id = payload.owner_user_id or admin.id
    owner = db.scalar(select(User).where(User.id == owner_id))
    if not owner or owner.role not in (UserRole.ADMIN, UserRole.FACULTY):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Signing keys can only belong to Admin or Faculty accounts.",
        )

    generated = generate_rsa_keypair(
        settings.keys_dir,
        is_development_key=payload.is_development_key,
    )
    signing_key = SigningKey(
        key_id=generated["key_id"],
        owner_user_id=owner.id,
        algorithm=generated["algorithm"],
        public_key_pem=generated["public_key_pem"],
        private_key_filename=generated["private_key_filename"],
        key_fingerprint=generated["key_fingerprint"],
        is_development_key=payload.is_development_key,
        is_trusted=True,
        is_active=True,
    )
    db.add(signing_key)
    db.flush()
    log_audit_event(
        db,
        actor=admin,
        action="key.generate",
        target_type="signing_key",
        target_id=signing_key.key_id,
        details=f"Generated RSA-3072 key for {owner.email} (dev={signing_key.is_development_key}).",
    )
    db.commit()
    db.refresh(signing_key)
    return _serialize_key(signing_key)


@router.patch(
    "/{key_id}",
    response_model=SigningKeyOut,
    summary="Update trust or active status of a signing key (Admin only)",
)
def update_signing_key(
    key_id: int,
    payload: SigningKeyUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> SigningKeyOut:
    """Allow admins to mark a key untrusted or deactivate compromised keys."""
    key = db.scalar(select(SigningKey).where(SigningKey.id == key_id))
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signing key not found.")

    if payload.is_trusted is not None:
        key.is_trusted = payload.is_trusted
    if payload.is_active is not None:
        key.is_active = payload.is_active

    log_audit_event(
        db,
        actor=admin,
        action="key.update",
        target_type="signing_key",
        target_id=key.key_id,
        details=f"Updated trust={key.is_trusted}, active={key.is_active}.",
    )
    db.commit()
    db.refresh(key)
    return _serialize_key(key)
