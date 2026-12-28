"""Document authenticity upload, background verification jobs, history, and PDF reports."""

from datetime import datetime, timezone
import logging
from pathlib import Path
from threading import Lock
from uuid import uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth import get_current_user, get_optional_user
from app.core.config import Settings, get_settings
from app.core.crypto import sha256_hex
from app.core.rbac import UserRole
from app.db.session import get_db
from app.models.user import User
from app.models.verification import (
    AdminReview,
    Document,
    University,
    VerificationEvidence,
    VerificationJob,
    VerificationReport,
    VerificationResult,
)
from app.services.audit import log_audit_event
from app.services.authenticity_engine import run_authenticity_verification
from app.services.extractors import (
    SUPPORTED_EXTENSIONS,
    UnsupportedDocumentError,
    extract_document_content,
)
from app.services.malware_scan import scan_uploaded_bytes
from app.services.report_generator import generate_verification_report_pdf

logger = logging.getLogger("campusseal.documents")
router = APIRouter(prefix="/documents", tags=["document verification"])

# Sequential lock keeps RAM & CPU predictable on Intel Core i3-N305 / 8 GB RAM.
_processing_lock = Lock()


def _docs_dir(settings: Settings) -> Path:
    path = settings.upload_dir / "verification_docs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _reports_dir(settings: Settings) -> Path:
    path = settings.upload_dir / "reports"
    path.mkdir(parents=True, exist_ok=True)
    return path


class ReportIssueRequest(BaseModel):
    comment: str = Field(min_length=5, max_length=1000)


def _serialize_result(result: VerificationResult, *, include_details: bool = True) -> dict:
    doc = result.document
    ext = doc.extracted if doc else None
    meta = doc.metadata_row if doc else None
    sig = result.signature_result
    data: dict = {
        "id": result.id,
        "verification_code": result.verification_code,
        "filename": doc.original_filename if doc else "Unknown",
        "file_extension": doc.file_extension if doc else "",
        "file_size_bytes": doc.file_size_bytes if doc else 0,
        "sha256_hash": doc.sha256_hash if doc else "",
        "duplicate_of_id": doc.duplicate_of_id if doc else None,
        "malware_scan_status": doc.malware_scan_status if doc else "unknown",
        "claimed_university": result.claimed_university,
        "identified_university": result.identified_university,
        "document_type": result.document_type,
        "status": result.status,
        "verification_status": result.status,
        "processing_status": "failed"
        if (result.metadata_analysis or {}).get("error_code")
        else "completed",
        "confidence_score": result.confidence_score,
        "is_admin_overridden": result.is_admin_overridden,
        "verified_at": result.verified_at.isoformat(),
        "has_report": result.report is not None,
    }
    if include_details:
        data.update(
            {
                "matched_items": result.matched_items,
                "mismatched_items": result.mismatched_items,
                "suspicious_findings": result.suspicious_findings,
                "official_source_refs": result.official_source_refs,
                "metadata_analysis": result.metadata_analysis,
                "qr_analysis": result.qr_analysis,
                "signature_summary": result.signature_summary,
                "explanation": result.explanation,
                "evidence": [
                    {
                        "id": ev.id,
                        "category": ev.check_category,
                        "name": ev.check_name,
                        "outcome": ev.outcome,
                        "weight": ev.weight,
                        "score_delta": ev.score_delta,
                        "details": ev.details,
                        "source_url": ev.source_url,
                    }
                    for ev in result.evidence_items
                ],
                "extracted_information": {
                    "extraction_method": ext.extraction_method if ext else None,
                    "ocr_used": ext.ocr_used if ext else False,
                    "ocr_available": ext.ocr_available if ext else False,
                    "ocr_notes": ext.ocr_notes if ext else "",
                    "text_char_count": ext.text_char_count if ext else 0,
                    "raw_text_preview": ext.raw_text_preview if ext else "",
                    "university_name": ext.university_name if ext else None,
                    "logo_detected": ext.university_logo_detected if ext else False,
                    "seal_detected": ext.university_seal_detected if ext else False,
                    "visual_analysis": ext.visual_analysis if ext else {},
                    "document_title": ext.document_title if ext else None,
                    "department": ext.department if ext else None,
                    "degree": ext.degree if ext else None,
                    "subject_codes": ext.subject_codes if ext else [],
                    "regulation": ext.regulation if ext else None,
                    "semester": ext.semester if ext else None,
                    "examination_date": ext.examination_date if ext else None,
                    "academic_year": ext.academic_year if ext else None,
                    "reference_number": ext.reference_number if ext else None,
                    "signatory_info": ext.signatory_info if ext else None,
                    "qr_codes": ext.qr_codes if ext else [],
                    "urls": ext.urls if ext else [],
                },
                "metadata": {
                    "author": meta.author if meta else None,
                    "creator_software": meta.creator_software if meta else None,
                    "producer": meta.producer if meta else None,
                    "creation_date_raw": meta.creation_date_raw if meta else None,
                    "modification_date_raw": meta.modification_date_raw if meta else None,
                    "page_count": meta.page_count if meta else None,
                    "embedded_image_count": meta.embedded_image_count if meta else 0,
                    "has_active_content": meta.has_active_content if meta else False,
                    "active_content_notes": meta.active_content_notes if meta else "",
                },
                "signature_result": {
                    "has_embedded_signature": sig.has_embedded_signature if sig else False,
                    "has_campusseal_signature": sig.has_campusseal_signature if sig else False,
                    "signature_valid": sig.signature_valid if sig else None,
                    "modified_after_signing": sig.modified_after_signing if sig else None,
                    "signer_name": sig.signer_name if sig else None,
                    "signing_key_id": sig.signing_key_id if sig else None,
                    "algorithm": sig.algorithm if sig else None,
                    "notes": sig.notes if sig else "",
                },
                "reviews": [
                    {
                        "id": rev.id,
                        "status": rev.status,
                        "review_type": rev.review_type,
                        "user_comment": rev.user_comment,
                        "admin_notes": rev.admin_notes,
                        "override_verdict": rev.override_verdict,
                        "created_at": rev.created_at.isoformat(),
                    }
                    for rev in result.reviews
                ],
            }
        )
    return data


def _record_failure_result(
    db: Session,
    *,
    doc: Document,
    job: VerificationJob,
    university: University,
    stage: str,
    error_code: str,
    reason: str,
    retryable: bool,
) -> VerificationResult:
    """Persist a structured NOT VERIFIED result when a technical verification error occurs."""
    failed_at = datetime.now(timezone.utc)
    vcode = f"CS-VER-{failed_at.year}-{uuid4().hex[:6].upper()}"
    result_row = VerificationResult(
        verification_code=vcode,
        document_id=doc.id,
        job_id=job.id,
        requested_by_id=job.requested_by_id,
        claimed_university=university.name,
        identified_university=None,
        document_type="Unprocessed Document",
        status="NOT VERIFIED",
        confidence_score=0.0,
        matched_items=[],
        mismatched_items=[],
        suspicious_findings=[],
        official_source_refs=[],
        metadata_analysis={
            "failure_reason": reason,
            "failed_stage": stage,
            "error_code": error_code,
            "retryable": retryable,
            "failed_at": failed_at.isoformat(),
        },
        qr_analysis={"count": 0, "payloads": [], "official_matches": [], "suspicious_urls": []},
        signature_summary={"has_embedded_signature": False, "has_campusseal_signature": False},
        explanation=(
            f"Verification could not be completed successfully at stage '{stage}' "
            f"(code: {error_code}). {reason}"
            + (" You may retry this verification." if retryable else " Please upload a valid, uncorrupted file.")
        ),
    )
    db.add(result_row)
    db.flush()
    db.add(
        VerificationEvidence(
            result_id=result_row.id,
            check_category="metadata",
            check_name=f"Failure: {stage}",
            outcome="fail",
            weight=1.0,
            score_delta=0.0,
            details=f"[{error_code}] {reason} (retryable={retryable})",
        )
    )
    return result_row


def _process_job_in_background(
    job_id: int,
    settings: Settings,
    session_factory: sessionmaker,
) -> None:
    """Sequential background worker optimized for low-RAM CPU-only laptops."""
    with _processing_lock:
        with session_factory() as db:
            job = db.get(VerificationJob, job_id)
            if not job:
                return
            doc = db.get(Document, job.document_id)
            if not doc:
                job.status = "failed"
                job.error_message = "Document record missing."
                db.commit()
                return
            university = db.get(University, doc.university_id) if doc.university_id else None
            if not university:
                university = db.scalar(select(University).where(University.short_code == "AU"))

            stage = "file_read"
            try:
                job.status = "processing"
                job.started_at = datetime.now(timezone.utc)
                job.progress_percent = 18
                job.current_step = "Reading uploaded document & checking integrity"
                db.commit()

                docs_root = _docs_dir(settings).resolve()
                file_path = (docs_root / doc.stored_filename).resolve()
                if file_path.parent != docs_root or not file_path.is_file():
                    raise UnsupportedDocumentError("Stored document file could not be located.")
                file_bytes = file_path.read_bytes()

                stage = "extraction"
                job.progress_percent = 40
                job.current_step = "Extracting text, metadata & running OCR if needed"
                db.commit()

                extraction = extract_document_content(file_bytes, doc.file_extension)
                if doc.malware_scan_status == "suspicious":
                    extraction.metadata["has_active_content"] = True
                    extraction.metadata["active_content_notes"] = doc.malware_scan_notes

                stage = "verification_engine"
                job.progress_percent = 72
                job.current_step = "Comparing evidence against official Anna University sources & signatures"
                db.commit()

                result = run_authenticity_verification(
                    db,
                    document=doc,
                    file_bytes=file_bytes,
                    extraction=extraction,
                    university=university,
                    requested_by_id=job.requested_by_id,
                    job_id=job.id,
                    settings=settings,
                )

                job.progress_percent = 100
                job.current_step = "Verification completed"
                job.status = "completed"
                job.verification_code = result.verification_code
                job.completed_at = datetime.now(timezone.utc)
                db.commit()
            except (UnsupportedDocumentError, RuntimeError) as exc:
                # Distinguish OCR/parsing/runtime errors explicitly while recording NOT VERIFIED.
                is_ocr = "ocr" in str(exc).lower()
                is_parse = isinstance(exc, UnsupportedDocumentError)
                error_code = (
                    "OCR_PROCESSING_ERROR"
                    if is_ocr
                    else "PDF_PARSE_ERROR"
                    if is_parse
                    else "BACKEND_PROCESSING_ERROR"
                )
                reason = (
                    str(exc)
                    if is_parse
                    else "An internal processing error occurred during verification."
                )
                logger.warning("Job %s failed at %s [%s]: %s", job.job_code, stage, error_code, exc)
                failure_row = _record_failure_result(
                    db,
                    doc=doc,
                    job=job,
                    university=university,
                    stage=stage,
                    error_code=error_code,
                    reason=reason,
                    retryable=not is_parse,
                )
                job.status = "failed"
                job.current_step = "Extraction failed" if is_parse else "Verification failed"
                job.error_message = reason
                job.verification_code = failure_row.verification_code
                job.completed_at = datetime.now(timezone.utc)
                db.commit()
            except TimeoutError:
                reason = "The verification operation timed out before completing."
                logger.exception("Job %s timed out at %s", job.job_code, stage)
                failure_row = _record_failure_result(
                    db,
                    doc=doc,
                    job=job,
                    university=university,
                    stage=stage,
                    error_code="VERIFY_TIMEOUT",
                    reason=reason,
                    retryable=True,
                )
                job.status = "failed"
                job.current_step = "Verification timed out"
                job.error_message = reason
                job.verification_code = failure_row.verification_code
                job.completed_at = datetime.now(timezone.utc)
                db.commit()
            except Exception:
                # Never leak internal stack traces to normal users; log securely on server.
                reason = "An internal processing error occurred during verification."
                logger.exception("Job %s failed unexpectedly at %s", job.job_code, stage)
                failure_row = _record_failure_result(
                    db,
                    doc=doc,
                    job=job,
                    university=university,
                    stage=stage,
                    error_code="VERIFY_INTERNAL_ERROR",
                    reason=reason,
                    retryable=True,
                )
                job.status = "failed"
                job.current_step = "Verification error"
                job.error_message = reason
                job.verification_code = failure_row.verification_code
                job.completed_at = datetime.now(timezone.utc)
                db.commit()


@router.get("/supported-formats", summary="List supported document formats")
def list_supported_formats() -> dict:
    return {"extensions": sorted(SUPPORTED_EXTENSIONS), "max_size_mb": get_settings().max_upload_size_mb}


@router.post("/verify", status_code=status.HTTP_202_ACCEPTED, summary="Upload a document for authenticity verification")
async def upload_and_verify(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    university_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Accept a supported academic document, scan statically, save safely, and queue verification."""
    filename = file.filename or "upload"
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext or 'none'}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_size_mb} MB limit.",
        )

    # Local malware & active-content static scan (never executes scripts/macros!)
    malware_status, malware_notes, _has_active, _active_notes = scan_uploaded_bytes(content, ext)
    if malware_status == "flagged":
        log_audit_event(
            db,
            actor=current_user,
            action="document.quarantined",
            target_type="document",
            target_id=filename,
            details=malware_notes,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=malware_notes)

    university = (
        db.get(University, university_id)
        if university_id
        else db.scalar(select(University).where(University.short_code == "AU"))
    )
    if not university:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected university not found.")

    digest = sha256_hex(content)
    prior_doc = db.scalar(
        select(Document).where(Document.sha256_hash == digest).order_by(Document.id.asc())
    )

    docs_root = _docs_dir(settings).resolve()
    stored_name = f"{uuid4().hex}{ext}"
    target = (docs_root / stored_name).resolve()
    if target.parent != docs_root:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsafe file path.")
    target.write_bytes(content)

    doc = Document(
        uploaded_by_id=current_user.id if current_user else None,
        university_id=university.id,
        original_filename=filename[:250],
        stored_filename=stored_name,
        file_extension=ext,
        mime_type=(file.content_type or "application/octet-stream")[:115],
        file_size_bytes=len(content),
        sha256_hash=digest,
        duplicate_of_id=prior_doc.id if prior_doc else None,
        malware_scan_status=malware_status,
        malware_scan_notes=malware_notes,
    )
    db.add(doc)
    db.flush()

    job = VerificationJob(
        job_code=f"JOB-{uuid4().hex[:8].upper()}",
        document_id=doc.id,
        requested_by_id=current_user.id if current_user else None,
        status="queued",
        progress_percent=5,
        current_step="Queued for sequential verification",
    )
    db.add(job)
    log_audit_event(
        db,
        actor=current_user,
        action="document.verify_queued",
        target_type="document",
        target_id=job.job_code,
        details=f"Queued '{filename}' ({ext}, {len(content)} bytes) for {university.name}.",
    )
    db.commit()
    db.refresh(job)

    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind(), future=True)
    background_tasks.add_task(_process_job_in_background, job.id, settings, session_factory)

    return {
        "job_code": job.job_code,
        "status": job.status,
        "progress_percent": job.progress_percent,
        "filename": doc.original_filename,
        "university": university.name,
    }


@router.get("/jobs/{job_code}", summary="Poll document verification job progress")
def get_job_status(job_code: str, db: Session = Depends(get_db)) -> dict:
    job = db.scalar(select(VerificationJob).where(VerificationJob.job_code == job_code.strip().upper()))
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification job not found.")
    return {
        "job_code": job.job_code,
        "status": job.status,
        "progress_percent": job.progress_percent,
        "current_step": job.current_step,
        "error_message": job.error_message,
        "verification_code": job.verification_code,
        "filename": job.document.original_filename if job.document else "",
        "created_at": job.created_at.isoformat(),
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


@router.get("/results", summary="List verification history")
def list_results(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    """Admins see all verification results; regular users see their own."""
    stmt = select(VerificationResult).order_by(VerificationResult.verified_at.desc())
    if current_user.role != UserRole.ADMIN:
        stmt = stmt.where(VerificationResult.requested_by_id == current_user.id)
    if status_filter:
        stmt = stmt.where(VerificationResult.status == status_filter)
    rows = db.scalars(stmt).all()
    if search:
        term = search.strip().lower()
        rows = [
            r
            for r in rows
            if term in r.verification_code.lower()
            or (r.document and term in r.document.original_filename.lower())
            or term in r.claimed_university.lower()
        ]
    return [_serialize_result(r, include_details=False) for r in rows[:200]]


@router.get("/results/{verification_code}", summary="Get detailed verification result")
def get_result_detail(
    verification_code: str,
    db: Session = Depends(get_db),
) -> dict:
    row = db.scalar(
        select(VerificationResult).where(
            VerificationResult.verification_code == verification_code.strip().upper()
        )
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification result not found.")
    return _serialize_result(row, include_details=True)


@router.get("/results/{verification_code}/report", summary="Download PDF verification report")
def download_result_report(
    verification_code: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    row = db.scalar(
        select(VerificationResult).where(
            VerificationResult.verification_code == verification_code.strip().upper()
        )
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification result not found.")

    pdf_path = generate_verification_report_pdf(row, _reports_dir(settings))
    if not row.report:
        db.add(VerificationReport(result_id=row.id, report_filename=pdf_path.name))
        db.commit()

    return Response(
        content=pdf_path.read_bytes(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{pdf_path.name}"'},
    )


@router.post("/results/{verification_code}/report-issue", summary="Report an incorrect verification result")
def report_incorrect_result(
    verification_code: str,
    payload: ReportIssueRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict:
    row = db.scalar(
        select(VerificationResult).where(
            VerificationResult.verification_code == verification_code.strip().upper()
        )
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification result not found.")

    review = AdminReview(
        result_id=row.id,
        submitted_by_id=current_user.id if current_user else None,
        review_type="user_report",
        status="open",
        user_comment=payload.comment.strip(),
    )
    db.add(review)
    log_audit_event(
        db,
        actor=current_user,
        action="review.user_report",
        target_type="verification_result",
        target_id=row.verification_code,
        details=f"User reported verification dispute: {payload.comment.strip()[:120]}",
    )
    db.commit()
    return {"message": "Report submitted for administrator manual review.", "review_id": review.id}
