"""Pydantic request and response schemas for CampusSeal API."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.rbac import UserRole
from app.models.circular import CircularStatus


# ---------- Departments ----------
class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=20)


class DepartmentOut(BaseModel):
    id: int
    name: str
    code: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Auth & Users ----------
class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=256)


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=256)
    role: UserRole = UserRole.FACULTY
    department_id: int | None = None
    can_publish: bool = False


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    department_id: int | None = None
    can_publish: bool | None = None
    is_active: bool | None = None


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: UserRole
    department_id: int | None
    department_name: str | None = None
    can_publish: bool
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Signing Keys ----------
class SigningKeyCreate(BaseModel):
    owner_user_id: int | None = None
    is_development_key: bool = True


class SigningKeyUpdate(BaseModel):
    is_trusted: bool | None = None
    is_active: bool | None = None


class SigningKeyOut(BaseModel):
    id: int
    key_id: str
    owner_user_id: int
    owner_name: str
    algorithm: str
    public_key_pem: str
    key_fingerprint: str
    is_development_key: bool
    is_trusted: bool
    is_active: bool
    created_at: datetime


# ---------- Circulars & Signatures ----------
class CircularOut(BaseModel):
    id: int
    circular_code: str
    title: str
    description: str
    category: str
    department_id: int
    department_name: str
    created_by_id: int
    creator_name: str
    approved_by_name: str | None = None
    published_by_name: str | None = None
    original_filename: str
    file_size_bytes: int
    sha256_hash: str
    version: int
    parent_circular_id: int | None = None
    status: CircularStatus
    issue_date: date
    expiry_date: date | None = None
    is_signed: bool
    signing_key_id: str | None = None
    signed_by_name: str | None = None
    signature_algorithm: str | None = None
    signed_at: datetime | None = None
    revocation_reason: str | None = None
    revoked_at: datetime | None = None
    verification_url: str
    created_at: datetime
    approved_at: datetime | None = None
    published_at: datetime | None = None


class RevokeRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


class SignRequest(BaseModel):
    signing_key_id: str | None = None


# ---------- Verification ----------
class VerificationResponse(BaseModel):
    result: str
    message: str
    signature_valid: bool | None = None
    uploaded_sha256: str | None = None
    circular_code: str | None = None
    title: str | None = None
    department_name: str | None = None
    publisher_name: str | None = None
    category: str | None = None
    issue_date: date | None = None
    published_at: datetime | None = None
    expiry_date: date | None = None
    status: CircularStatus | None = None
    signing_key_id: str | None = None
    key_fingerprint: str | None = None
    signature_algorithm: str | None = None
    is_trusted_key: bool | None = None
    is_revoked: bool = False
    revocation_reason: str | None = None
    revoked_at: datetime | None = None
    verification_url: str | None = None


# ---------- Stats & Logs ----------
class DashboardStatsOut(BaseModel):
    total_circulars: int
    published_circulars: int
    pending_approval: int
    draft_circulars: int
    revoked_circulars: int
    total_users: int
    total_faculty: int
    total_students: int
    trusted_keys: int
    verification_counts: dict[str, int]
    recent_verifications: list[dict]


class AuditLogOut(BaseModel):
    id: int
    actor_user_id: int | None
    actor_email: str
    action: str
    target_type: str
    target_id: str
    details: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
