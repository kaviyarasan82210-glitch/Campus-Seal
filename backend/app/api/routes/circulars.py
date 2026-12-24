"""Circular lifecycle endpoints: create, list, approve, sign, publish, revoke, download."""

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_roles
from app.core.config import Settings, get_settings
from app.core.crypto import generate_rsa_keypair, sha256_hex, sign_bytes_rsa_pss
from app.core.rbac import UserRole
from app.db.session import get_db
from app.models.circular import Circular, CircularStatus, DigitalSignature, RevokedCircular
from app.models.department import Department
from app.models.signing_key import SigningKey
from app.models.user import User
from app.schemas import CircularOut, RevokeRequest, SignRequest
from app.services.audit import log_audit_event
from app.services.storage import FileValidationError, read_pdf_safely, save_pdf_safely

router = APIRouter(prefix="/circulars", tags=["circulars"])


def _generate_circular_code(db: Session) -> str:
    """Create a readable unique ID such as `CS-2026-0001`."""
    year = datetime.now(timezone.utc).year
    count = db.scalar(select(func.count(Circular.id))) or 0
    seq = count + 1
    while True:
        code = f"CS-{year}-{seq:04d}"
        if not db.scalar(select(Circular.id).where(Circular.circular_code == code)):
            return code
        seq += 1


def serialize_circular(circular: Circular, settings: Settings) -> CircularOut:
    """Convert ORM Circular into a frontend-safe response object."""
    latest_sig = circular.signatures[0] if circular.signatures else None
    return CircularOut(
        id=circular.id,
        circular_code=circular.circular_code,
        title=circular.title,
        description=circular.description,
        category=circular.category,
        department_id=circular.department_id,
        department_name=circular.department.name if circular.department else "Unknown",
        created_by_id=circular.created_by_id,
        creator_name=circular.creator.full_name if circular.creator else "Unknown",
        approved_by_name=circular.approver.full_name if circular.approver else None,
        published_by_name=circular.publisher.full_name if circular.publisher else None,
        original_filename=circular.original_filename,
        file_size_bytes=circular.file_size_bytes,
        sha256_hash=circular.sha256_hash,
        version=circular.version,
        parent_circular_id=circular.parent_circular_id,
        status=circular.status,
        issue_date=circular.issue_date,
        expiry_date=circular.expiry_date,
        is_signed=latest_sig is not None,
        signing_key_id=latest_sig.signing_key.key_id if latest_sig and latest_sig.signing_key else None,
        signed_by_name=latest_sig.signer.full_name if latest_sig and latest_sig.signer else None,
        signature_algorithm=latest_sig.algorithm if latest_sig else None,
        signed_at=latest_sig.signed_at if latest_sig else None,
        revocation_reason=circular.revocation.reason if circular.revocation else None,
        revoked_at=circular.revocation.revoked_at if circular.revocation else None,
        verification_url=f"{settings.frontend_base_url.rstrip('/')}/upload",
        created_at=circular.created_at,
        approved_at=circular.approved_at,
        published_at=circular.published_at,
    )


def _get_circular_or_404(db: Session, circular_id: int) -> Circular:
    circular = db.scalar(select(Circular).where(Circular.id == circular_id))
    if not circular:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Circular not found.")
    return circular


@router.post(
    "",
    response_model=CircularOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new academic circular (Faculty/Admin)",
)
async def create_circular(
    title: str = Form(..., min_length=3, max_length=200),
    department_id: int = Form(...),
    category: str = Form(..., min_length=2, max_length=80),
    description: str = Form(default=""),
    issue_date: date = Form(...),
    expiry_date: date | None = Form(default=None),
    submit_for_approval: bool = Form(default=False),
    parent_circular_id: int | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Upload a validated PDF circular and save it as draft or pending approval."""
    dept = db.scalar(select(Department).where(Department.id == department_id))
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    if expiry_date and expiry_date < issue_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expiry date cannot be earlier than issue date.",
        )

    version = 1
    if parent_circular_id is not None:
        parent = _get_circular_or_404(db, parent_circular_id)
        version = parent.version + 1

    content = await file.read()
    try:
        saved_path = save_pdf_safely(
            content,
            settings.upload_dir,
            filename=file.filename,
            content_type=file.content_type,
            max_size_bytes=settings.max_upload_size_bytes,
        )
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    circular = Circular(
        circular_code=_generate_circular_code(db),
        title=title.strip(),
        description=description.strip(),
        category=category.strip(),
        department_id=dept.id,
        created_by_id=current_user.id,
        stored_filename=saved_path.name,
        original_filename=file.filename or saved_path.name,
        file_size_bytes=len(content),
        sha256_hash=sha256_hex(content),
        version=version,
        parent_circular_id=parent_circular_id,
        status=CircularStatus.PENDING_APPROVAL if submit_for_approval else CircularStatus.DRAFT,
        issue_date=issue_date,
        expiry_date=expiry_date,
    )
    db.add(circular)
    db.flush()
    log_audit_event(
        db,
        actor=current_user,
        action="circular.create",
        target_type="circular",
        target_id=circular.circular_code,
        details=f"Created '{circular.title}' (v{circular.version}, status={circular.status.value}).",
    )
    db.commit()
    db.refresh(circular)
    return serialize_circular(circular, settings)


@router.get("", response_model=list[CircularOut], summary="List circulars with search & filters")
def list_circulars(
    search: str | None = Query(default=None),
    department_id: int | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: CircularStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> list[CircularOut]:
    """Students see only published and revoked circulars; staff see workflow states."""
    stmt = select(Circular).order_by(Circular.created_at.desc())

    if current_user.role == UserRole.STUDENT:
        stmt = stmt.where(
            Circular.status.in_([CircularStatus.PUBLISHED, CircularStatus.REVOKED])
        )
    elif current_user.role == UserRole.FACULTY:
        stmt = stmt.where(
            (Circular.created_by_id == current_user.id)
            | Circular.status.in_([CircularStatus.PUBLISHED, CircularStatus.REVOKED])
        )

    if department_id is not None:
        stmt = stmt.where(Circular.department_id == department_id)
    if category:
        stmt = stmt.where(func.lower(Circular.category) == category.strip().lower())
    if status_filter is not None:
        stmt = stmt.where(Circular.status == status_filter)
    if search:
        term = f"%{search.strip().lower()}%"
        stmt = stmt.where(
            func.lower(Circular.title).like(term)
            | func.lower(Circular.circular_code).like(term)
            | func.lower(Circular.description).like(term)
        )

    rows = db.scalars(stmt).all()
    return [serialize_circular(c, settings) for c in rows]


@router.get("/{circular_id}", response_model=CircularOut, summary="Get circular details")
def get_circular(
    circular_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Return details for a single circular enforcing role visibility."""
    circular = _get_circular_or_404(db, circular_id)
    if current_user.role == UserRole.STUDENT and circular.status not in (
        CircularStatus.PUBLISHED,
        CircularStatus.REVOKED,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Students can only view published or revoked circulars.",
        )
    return serialize_circular(circular, settings)


@router.get("/{circular_id}/download", summary="Download circular PDF")
def download_circular_pdf(
    circular_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Serve the exact stored PDF bytes (so verification checks remain intact)."""
    circular = _get_circular_or_404(db, circular_id)
    if current_user.role == UserRole.STUDENT and circular.status not in (
        CircularStatus.PUBLISHED,
        CircularStatus.REVOKED,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unpublished circulars cannot be downloaded by students.",
        )
    try:
        pdf_bytes = read_pdf_safely(settings.upload_dir, circular.stored_filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    safe_download_name = f"{circular.circular_code}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_download_name}"'},
    )


@router.post("/{circular_id}/submit", response_model=CircularOut, summary="Submit draft for approval")
def submit_circular(
    circular_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Move a draft circular into pending_approval state."""
    circular = _get_circular_or_404(db, circular_id)
    if current_user.role == UserRole.FACULTY and circular.created_by_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only submit your own draft circulars.",
        )
    if circular.status != CircularStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft circulars can be submitted for approval.",
        )
    circular.status = CircularStatus.PENDING_APPROVAL
    log_audit_event(
        db,
        actor=current_user,
        action="circular.submit",
        target_type="circular",
        target_id=circular.circular_code,
        details="Submitted for administrator approval.",
    )
    db.commit()
    db.refresh(circular)
    return serialize_circular(circular, settings)


@router.post(
    "/{circular_id}/approve",
    response_model=CircularOut,
    summary="Approve a pending circular (Admin only)",
)
def approve_circular(
    circular_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Approve a draft or pending circular so it becomes eligible for signing."""
    circular = _get_circular_or_404(db, circular_id)
    if circular.status not in (CircularStatus.DRAFT, CircularStatus.PENDING_APPROVAL):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve circular in '{circular.status.value}' status.",
        )
    circular.status = CircularStatus.APPROVED
    circular.approved_by_id = admin.id
    circular.approved_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        actor=admin,
        action="circular.approve",
        target_type="circular",
        target_id=circular.circular_code,
        details="Approved circular for digital signing and publication.",
    )
    db.commit()
    db.refresh(circular)
    return serialize_circular(circular, settings)


def _get_or_create_signer_key(
    db: Session,
    signer: User,
    requested_key_id: str | None,
    settings: Settings,
) -> SigningKey:
    """Return an active, trusted signing key owned strictly by `signer`."""
    if requested_key_id:
        key = db.scalar(
            select(SigningKey).where(SigningKey.key_id == requested_key_id.strip())
        )
        if not key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requested signing key not found.",
            )
        if key.owner_user_id != signer.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot sign circulars using another publisher's private key.",
            )
        if not key.is_active or not key.is_trusted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected signing key is inactive or untrusted.",
            )
        return key

    key = db.scalar(
        select(SigningKey)
        .where(
            SigningKey.owner_user_id == signer.id,
            SigningKey.is_active.is_(True),
            SigningKey.is_trusted.is_(True),
        )
        .order_by(SigningKey.id.desc())
    )
    if key:
        return key

    # Auto-generate a dedicated development RSA-3072 key for this authorised publisher.
    generated = generate_rsa_keypair(settings.keys_dir, is_development_key=True)
    key = SigningKey(
        key_id=generated["key_id"],
        owner_user_id=signer.id,
        algorithm=generated["algorithm"],
        public_key_pem=generated["public_key_pem"],
        private_key_filename=generated["private_key_filename"],
        key_fingerprint=generated["key_fingerprint"],
        is_development_key=True,
        is_trusted=True,
        is_active=True,
    )
    db.add(key)
    db.flush()
    log_audit_event(
        db,
        actor=signer,
        action="key.auto_generate_dev",
        target_type="signing_key",
        target_id=key.key_id,
        details="Generated development RSA-3072 key pair for authorised signer.",
    )
    return key


@router.post(
    "/{circular_id}/sign",
    response_model=CircularOut,
    summary="Digitally sign an approved circular with RSA-PSS + SHA-256",
)
def sign_circular(
    circular_id: int,
    payload: SignRequest = SignRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Sign the exact PDF bytes of an approved circular using the publisher's RSA private key."""
    circular = _get_circular_or_404(db, circular_id)

    if current_user.role == UserRole.FACULTY:
        if not current_user.can_publish:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account does not have publishing/signing permission.",
            )
        if circular.created_by_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Faculty cannot sign circulars on behalf of another publisher.",
            )

    if circular.status != CircularStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only approved circulars can be digitally signed.",
        )

    signing_key = _get_or_create_signer_key(
        db,
        current_user,
        payload.signing_key_id,
        settings,
    )
    pdf_bytes = read_pdf_safely(settings.upload_dir, circular.stored_filename)
    signature_b64, doc_sha256 = sign_bytes_rsa_pss(
        pdf_bytes,
        settings.keys_dir,
        signing_key.private_key_filename,
    )

    sig = DigitalSignature(
        circular_id=circular.id,
        signing_key_id=signing_key.id,
        signed_by_id=current_user.id,
        algorithm=signing_key.algorithm,
        signature_b64=signature_b64,
        document_sha256=doc_sha256,
    )
    db.add(sig)
    log_audit_event(
        db,
        actor=current_user,
        action="circular.sign",
        target_type="circular",
        target_id=circular.circular_code,
        details=f"Signed PDF using {signing_key.algorithm} (key_id={signing_key.key_id}).",
    )
    db.commit()
    db.refresh(circular)
    return serialize_circular(circular, settings)


@router.post(
    "/{circular_id}/publish",
    response_model=CircularOut,
    summary="Publish an approved & signed circular",
)
def publish_circular(
    circular_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FACULTY, UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Publish a circular only if it is approved and carries a digital signature."""
    circular = _get_circular_or_404(db, circular_id)

    if current_user.role == UserRole.FACULTY:
        if not current_user.can_publish:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account does not have permission to publish circulars.",
            )
        if circular.created_by_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Faculty cannot publish circulars owned by another publisher.",
            )

    if circular.status != CircularStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unapproved circulars cannot be published.",
        )

    if not circular.signatures:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Circular must be digitally signed before publishing.",
        )

    circular.status = CircularStatus.PUBLISHED
    circular.published_by_id = current_user.id
    circular.published_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        actor=current_user,
        action="circular.publish",
        target_type="circular",
        target_id=circular.circular_code,
        details=f"Published digitally signed circular '{circular.title}'.",
    )
    db.commit()
    db.refresh(circular)
    return serialize_circular(circular, settings)


@router.post(
    "/{circular_id}/revoke",
    response_model=CircularOut,
    summary="Revoke a published circular (Admin only)",
)
def revoke_circular(
    circular_id: int,
    payload: RevokeRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    settings: Settings = Depends(get_settings),
) -> CircularOut:
    """Mark a published circular as revoked and record the revocation reason."""
    circular = _get_circular_or_404(db, circular_id)
    if circular.status != CircularStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only published circulars can be revoked.",
        )
    revocation = RevokedCircular(
        circular_id=circular.id,
        revoked_by_id=admin.id,
        reason=payload.reason.strip(),
    )
    circular.status = CircularStatus.REVOKED
    db.add(revocation)
    log_audit_event(
        db,
        actor=admin,
        action="circular.revoke",
        target_type="circular",
        target_id=circular.circular_code,
        details=f"Revoked circular. Reason: {revocation.reason}",
    )
    db.commit()
    db.refresh(circular)
    return serialize_circular(circular, settings)
