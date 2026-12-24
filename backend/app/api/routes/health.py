"""Health-check API endpoint."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health", summary="Check API and database health")
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Verify the API service and SQLite database connection are responsive."""
    try:
        db.execute(text("SELECT 1"))
        database_status = "connected"
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connectivity check failed.",
        ) from exc

    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "database": database_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
