"""Dashboard statistics and audit log endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import require_roles
from app.core.rbac import UserRole
from app.db.session import get_db
from app.models.circular import Circular, CircularStatus
from app.models.logs import AuditLog, VerificationLog
from app.models.signing_key import SigningKey
from app.models.user import User
from app.schemas import AuditLogOut, DashboardStatsOut

router = APIRouter(tags=["dashboard & audit"])


@router.get(
    "/dashboard/stats",
    response_model=DashboardStatsOut,
    summary="Get portal analytics & verification statistics (Admin/Faculty)",
)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(UserRole.ADMIN, UserRole.FACULTY)),
) -> DashboardStatsOut:
    """Aggregate live circular, user, key, and verification statistics."""
    total_circulars = db.scalar(select(func.count(Circular.id))) or 0
    published = db.scalar(
        select(func.count(Circular.id)).where(Circular.status == CircularStatus.PUBLISHED)
    ) or 0
    pending = db.scalar(
        select(func.count(Circular.id)).where(Circular.status == CircularStatus.PENDING_APPROVAL)
    ) or 0
    drafts = db.scalar(
        select(func.count(Circular.id)).where(Circular.status == CircularStatus.DRAFT)
    ) or 0
    revoked = db.scalar(
        select(func.count(Circular.id)).where(Circular.status == CircularStatus.REVOKED)
    ) or 0

    total_users = db.scalar(select(func.count(User.id))) or 0
    total_faculty = db.scalar(
        select(func.count(User.id)).where(User.role == UserRole.FACULTY)
    ) or 0
    total_students = db.scalar(
        select(func.count(User.id)).where(User.role == UserRole.STUDENT)
    ) or 0
    trusted_keys = db.scalar(
        select(func.count(SigningKey.id)).where(
            SigningKey.is_trusted.is_(True),
            SigningKey.is_active.is_(True),
        )
    ) or 0

    counts: dict[str, int] = {
        "AUTHENTIC": 0,
        "TAMPERED": 0,
        "UNTRUSTED SIGNER": 0,
        "REVOKED": 0,
        "INVALID DOCUMENT": 0,
    }
    for result_label, qty in db.execute(
        select(VerificationLog.result, func.count(VerificationLog.id)).group_by(
            VerificationLog.result
        )
    ).all():
        counts[result_label] = qty

    recent_rows = db.scalars(
        select(VerificationLog).order_by(VerificationLog.verified_at.desc()).limit(8)
    ).all()
    recent_verifications = [
        {
            "id": row.id,
            "circular_code": row.circular_code_queried or "N/A",
            "method": row.method,
            "result": row.result,
            "verified_at": row.verified_at.isoformat(),
        }
        for row in recent_rows
    ]

    return DashboardStatsOut(
        total_circulars=total_circulars,
        published_circulars=published,
        pending_approval=pending,
        draft_circulars=drafts,
        revoked_circulars=revoked,
        total_users=total_users,
        total_faculty=total_faculty,
        total_students=total_students,
        trusted_keys=trusted_keys,
        verification_counts=counts,
        recent_verifications=recent_verifications,
    )


@router.get(
    "/audit-logs",
    response_model=list[AuditLogOut],
    summary="Read security audit logs (Admin only)",
)
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    action: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[AuditLog]:
    """Return recent security-relevant events across CampusSeal."""
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if action:
        stmt = stmt.where(AuditLog.action.like(f"%{action.strip()}%"))
    return list(db.scalars(stmt).all())
