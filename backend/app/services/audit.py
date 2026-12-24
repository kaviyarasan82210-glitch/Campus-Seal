"""Security audit logging helper."""

from sqlalchemy.orm import Session

from app.models.logs import AuditLog
from app.models.user import User


def log_audit_event(
    db: Session,
    *,
    actor: User | None,
    action: str,
    target_type: str,
    target_id: str | int,
    details: str = "",
    actor_email_override: str | None = None,
) -> AuditLog:
    """Record a security-relevant event in `audit_logs`.

    Never pass passwords, private keys, or raw JWT tokens in `details`.
    """
    entry = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_email=actor.email if actor else (actor_email_override or "anonymous"),
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        details=details[:1000],
    )
    db.add(entry)
    return entry
