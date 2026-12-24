"""Platform management routes: universities, official sources, references, reviews, analytics, system health."""

from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import require_roles
from app.core.rbac import UserRole
from app.core.ssrf import UnsafeURLError, validate_public_url
from app.db.session import get_db
from app.models.user import User
from app.models.verification import (
    AdminReview,
    Document,
    OfficialSource,
    University,
    UniversityReference,
    VerificationResult,
)
from app.services.audit import log_audit_event
from app.services.ocr_service import find_libreoffice_binary, find_tesseract_binary
from app.services.source_checker import check_official_source

router = APIRouter(tags=["authenticity platform"])


# ---------- Schemas ----------
class SourceCreate(BaseModel):
    university_id: int
    url: str = Field(min_length=8, max_length=500)
    page_title: str = Field(default="", max_length=300)
    source_category: str = Field(default="official_portal", max_length=80)
    extracted_summary: str = Field(default="", max_length=1000)
    extracted_keywords: list[str] = Field(default_factory=list)


class ReferenceCreate(BaseModel):
    university_id: int
    ref_type: str = Field(min_length=2, max_length=40)
    code: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=2, max_length=250)
    regulation: str | None = None
    semester: str | None = None
    source_url: str | None = None
    notes: str = ""


class ReviewDecision(BaseModel):
    status: str = Field(pattern="^(resolved|dismissed)$")
    admin_notes: str = Field(min_length=3, max_length=1000)
    override_verdict: str | None = Field(default=None)


# ---------- Universities ----------
@router.get("/universities", summary="List supported universities")
def list_universities(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(University).where(University.is_active.is_(True)).order_by(University.name)).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "short_code": u.short_code,
            "state": u.state,
            "country": u.country,
            "official_domain": u.official_domain,
            "official_website": u.official_website,
            "known_regulations": u.known_regulations,
        }
        for u in rows
    ]


# ---------- Official Sources ----------
@router.get("/sources", summary="List official university sources")
def list_sources(university_id: int | None = None, db: Session = Depends(get_db)) -> list[dict]:
    stmt = select(OfficialSource).order_by(OfficialSource.source_category, OfficialSource.url)
    if university_id:
        stmt = stmt.where(OfficialSource.university_id == university_id)
    rows = db.scalars(stmt).all()
    return [
        {
            "id": s.id,
            "university_id": s.university_id,
            "url": s.url,
            "domain": s.domain,
            "page_title": s.page_title,
            "source_category": s.source_category,
            "availability_status": s.availability_status,
            "http_status": s.http_status,
            "extracted_summary": s.extracted_summary,
            "extracted_keywords": s.extracted_keywords,
            "last_checked_at": s.last_checked_at.isoformat() if s.last_checked_at else None,
            "is_active": s.is_active,
        }
        for s in rows
    ]


@router.post("/sources", status_code=status.HTTP_201_CREATED, summary="Add official source (Admin only)")
def create_source(
    payload: SourceCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    try:
        safe_url = validate_public_url(payload.url)
    except UnsafeURLError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    domain = (urlparse(safe_url).hostname or "").lower()
    src = OfficialSource(
        university_id=payload.university_id,
        url=safe_url,
        domain=domain,
        page_title=payload.page_title.strip(),
        source_category=payload.source_category.strip(),
        extracted_summary=payload.extracted_summary.strip(),
        extracted_keywords=payload.extracted_keywords,
        availability_status="unchecked",
    )
    db.add(src)
    log_audit_event(
        db,
        actor=admin,
        action="source.create",
        target_type="official_source",
        target_id=domain,
        details=f"Added official source {safe_url}",
    )
    db.commit()
    db.refresh(src)
    return {"id": src.id, "url": src.url, "domain": src.domain}


@router.post("/sources/{source_id}/check", summary="Live check official source availability (Admin only)")
def trigger_source_check(
    source_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    src = db.get(OfficialSource, source_id)
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    updated = check_official_source(db, src)
    log_audit_event(
        db,
        actor=admin,
        action="source.check",
        target_type="official_source",
        target_id=updated.domain,
        details=f"Checked {updated.url} -> {updated.availability_status} (HTTP {updated.http_status})",
    )
    db.commit()
    return {
        "id": updated.id,
        "url": updated.url,
        "availability_status": updated.availability_status,
        "http_status": updated.http_status,
        "page_title": updated.page_title,
        "last_checked_at": updated.last_checked_at.isoformat() if updated.last_checked_at else None,
    }


@router.delete("/sources/{source_id}", summary="Delete official source (Admin only)")
def delete_source(
    source_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    src = db.get(OfficialSource, source_id)
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    url = src.url
    db.delete(src)
    log_audit_event(db, actor=admin, action="source.delete", target_type="official_source", target_id=source_id, details=f"Removed {url}")
    db.commit()
    return {"deleted": True}


# ---------- University Reference Records ----------
@router.get("/references", summary="List university academic reference records")
def list_references(university_id: int | None = None, db: Session = Depends(get_db)) -> list[dict]:
    stmt = select(UniversityReference).order_by(UniversityReference.ref_type, UniversityReference.code)
    if university_id:
        stmt = stmt.where(UniversityReference.university_id == university_id)
    rows = db.scalars(stmt).all()
    return [
        {
            "id": r.id,
            "university_id": r.university_id,
            "ref_type": r.ref_type,
            "code": r.code,
            "title": r.title,
            "regulation": r.regulation,
            "semester": r.semester,
            "source_url": r.source_url,
            "notes": r.notes,
        }
        for r in rows
    ]


@router.post("/references", status_code=status.HTTP_201_CREATED, summary="Add verified reference record (Admin only)")
def create_reference(
    payload: ReferenceCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    ref = UniversityReference(
        university_id=payload.university_id,
        ref_type=payload.ref_type.strip(),
        code=payload.code.strip().upper(),
        title=payload.title.strip(),
        regulation=payload.regulation,
        semester=payload.semester,
        source_url=payload.source_url,
        notes=payload.notes.strip(),
    )
    db.add(ref)
    log_audit_event(db, actor=admin, action="reference.create", target_type="reference", target_id=ref.code, details=f"Added {ref.ref_type} {ref.code}: {ref.title}")
    db.commit()
    db.refresh(ref)
    return {"id": ref.id, "code": ref.code, "title": ref.title}


@router.delete("/references/{ref_id}", summary="Delete reference record (Admin only)")
def delete_reference(
    ref_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    ref = db.get(UniversityReference, ref_id)
    if not ref:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reference not found.")
    code = ref.code
    db.delete(ref)
    log_audit_event(db, actor=admin, action="reference.delete", target_type="reference", target_id=code, details="Removed reference entry.")
    db.commit()
    return {"deleted": True}


# ---------- Manual Reviews ----------
@router.get("/reviews", summary="List manual review queue & user reports (Admin only)")
def list_reviews(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[dict]:
    rows = db.scalars(select(AdminReview).order_by(AdminReview.created_at.desc())).all()
    return [
        {
            "id": rev.id,
            "result_id": rev.result_id,
            "verification_code": rev.result.verification_code if rev.result else "",
            "current_verdict": rev.result.status if rev.result else "",
            "filename": rev.result.document.original_filename if rev.result and rev.result.document else "",
            "review_type": rev.review_type,
            "status": rev.status,
            "user_comment": rev.user_comment,
            "admin_notes": rev.admin_notes,
            "override_verdict": rev.override_verdict,
            "created_at": rev.created_at.isoformat(),
            "resolved_at": rev.resolved_at.isoformat() if rev.resolved_at else None,
        }
        for rev in rows
    ]


@router.patch("/reviews/{review_id}", summary="Resolve manual review / optionally override verdict (Admin only)")
def resolve_review(
    review_id: int,
    payload: ReviewDecision,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    rev = db.get(AdminReview, review_id)
    if not rev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")

    allowed_verdicts = {
        "VERIFIED OFFICIAL",
        "NOT VERIFIED",
        "UNVERIFIED",
    }
    if payload.override_verdict and payload.override_verdict not in allowed_verdicts:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verdict value.")

    rev.status = payload.status
    rev.admin_notes = payload.admin_notes.strip()
    rev.reviewer_id = admin.id
    rev.resolved_at = datetime.now(timezone.utc)
    if payload.override_verdict and rev.result:
        rev.override_verdict = payload.override_verdict
        rev.result.status = payload.override_verdict
        rev.result.is_admin_overridden = True

    log_audit_event(
        db,
        actor=admin,
        action="review.resolve",
        target_type="admin_review",
        target_id=rev.id,
        details=f"Marked {rev.status} (override={payload.override_verdict}).",
    )
    db.commit()
    return {"id": rev.id, "status": rev.status, "override_verdict": rev.override_verdict}


# ---------- Analytics ----------
@router.get("/analytics", summary="Document verification analytics (Admin only)")
def get_analytics(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    total_verifications = db.scalar(select(func.count(VerificationResult.id))) or 0
    total_documents = db.scalar(select(func.count(Document.id))) or 0
    open_reviews = db.scalar(
        select(func.count(AdminReview.id)).where(AdminReview.status == "open")
    ) or 0

    verdicts = {
        "VERIFIED OFFICIAL": 0,
        "NOT VERIFIED": 0,
        "UNVERIFIED": 0,
    }
    for label, qty in db.execute(
        select(VerificationResult.status, func.count(VerificationResult.id)).group_by(
            VerificationResult.status
        )
    ).all():
        if label in ("VERIFIED OFFICIAL", "Verified"):
            verdicts["VERIFIED OFFICIAL"] += qty
        elif label in ("NOT VERIFIED", "Verification Failed", "Suspicious"):
            verdicts["NOT VERIFIED"] += qty
        else:
            verdicts["UNVERIFIED"] += qty

    formats: dict[str, int] = {}
    for ext, qty in db.execute(
        select(Document.file_extension, func.count(Document.id)).group_by(Document.file_extension)
    ).all():
        formats[ext] = qty

    avg_conf = db.scalar(select(func.avg(VerificationResult.confidence_score))) or 0.0

    return {
        "total_verifications": total_verifications,
        "total_documents": total_documents,
        "open_reviews": open_reviews,
        "average_confidence": round(float(avg_conf), 1),
        "verdict_counts": verdicts,
        "format_counts": formats,
    }


# ---------- System Capabilities & Health (Zero API Key Verification) ----------
@router.get("/system/status", summary="Local runtime capability status (no API keys required)")
def get_system_status(db: Session = Depends(get_db)) -> dict:
    tesseract_path = find_tesseract_binary()
    libreoffice_path = find_libreoffice_binary()
    source_count = db.scalar(select(func.count(OfficialSource.id))) or 0
    ref_count = db.scalar(select(func.count(UniversityReference.id))) or 0
    return {
        "api_keys_required": False,
        "mode": "local_cpu_only",
        "tesseract_ocr_installed": bool(tesseract_path),
        "tesseract_path": tesseract_path,
        "libreoffice_installed": bool(libreoffice_path),
        "libreoffice_path": libreoffice_path,
        "official_sources_count": source_count,
        "reference_records_count": ref_count,
        "recommended_ocr_install": "winget install --id UB-Mannheim.TesseractOCR --exact --source winget",
    }
