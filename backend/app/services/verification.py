"""Real RSA-PSS + SHA-256 PDF circular verification service."""

import re
from dataclasses import dataclass

import pymupdf
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.crypto import sha256_hex, verify_bytes_rsa_pss
from app.models.circular import Circular, CircularStatus, DigitalSignature
from app.models.logs import VerificationLog
from app.models.user import User
from app.services.storage import FileValidationError, read_pdf_safely, validate_pdf_upload

CIRCULAR_CODE_PATTERN = re.compile(r"\bCS-\d{4}-\d{4,6}\b")


@dataclass
class VerificationOutcome:
    result: str  # AUTHENTIC | TAMPERED | UNTRUSTED SIGNER | REVOKED | INVALID DOCUMENT
    message: str
    circular: Circular | None
    signature: DigitalSignature | None
    signature_valid: bool | None
    uploaded_sha256: str | None
    queried_code: str | None


def _extract_circular_code_from_pdf(content: bytes) -> str | None:
    """Look for a CampusSeal circular code inside PDF metadata or text."""
    try:
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            meta = doc.metadata or {}
            for field in ("subject", "keywords", "title"):
                raw = meta.get(field) or ""
                match = CIRCULAR_CODE_PATTERN.search(raw)
                if match:
                    return match.group(0)
            for page in doc:
                match = CIRCULAR_CODE_PATTERN.search(page.get_text("text"))
                if match:
                    return match.group(0)
    except Exception:
        return None
    return None


def _record_log(
    db: Session,
    outcome: VerificationOutcome,
    *,
    method: str,
    checked_by: User | None,
) -> None:
    log = VerificationLog(
        circular_id=outcome.circular.id if outcome.circular else None,
        circular_code_queried=outcome.queried_code
        or (outcome.circular.circular_code if outcome.circular else None),
        checked_by_id=checked_by.id if checked_by else None,
        method=method,
        result=outcome.result,
        uploaded_sha256=outcome.uploaded_sha256,
        details=outcome.message[:500],
    )
    db.add(log)
    db.commit()


def _verify_circular_signature_bytes(
    pdf_bytes: bytes,
    circular: Circular,
    *,
    override_public_key_pem: str | None = None,
) -> VerificationOutcome:
    """Perform genuine RSA-PSS public-key verification against `pdf_bytes`."""
    digest = sha256_hex(pdf_bytes)
    latest_sig = circular.signatures[0] if circular.signatures else None

    if latest_sig is None:
        return VerificationOutcome(
            result="UNTRUSTED SIGNER",
            message="This circular has not been digitally signed by an authorised publisher.",
            circular=circular,
            signature=None,
            signature_valid=False,
            uploaded_sha256=digest,
            queried_code=circular.circular_code,
        )

    signing_key = latest_sig.signing_key
    if override_public_key_pem:
        # Caller supplied an external public key to verify against.
        is_valid = verify_bytes_rsa_pss(
            pdf_bytes,
            latest_sig.signature_b64,
            override_public_key_pem,
        )
        if not is_valid:
            return VerificationOutcome(
                result="UNTRUSTED SIGNER",
                message="Signature does not verify under the supplied public key.",
                circular=circular,
                signature=latest_sig,
                signature_valid=False,
                uploaded_sha256=digest,
                queried_code=circular.circular_code,
            )
    else:
        if signing_key is None or not signing_key.is_trusted or not signing_key.is_active:
            return VerificationOutcome(
                result="UNTRUSTED SIGNER",
                message="The signing key used for this circular is untrusted or deactivated.",
                circular=circular,
                signature=latest_sig,
                signature_valid=False,
                uploaded_sha256=digest,
                queried_code=circular.circular_code,
            )
        is_valid = verify_bytes_rsa_pss(
            pdf_bytes,
            latest_sig.signature_b64,
            signing_key.public_key_pem,
        )

    if not is_valid:
        return VerificationOutcome(
            result="TAMPERED",
            message=(
                "RSA-PSS signature verification FAILED. The PDF bytes do not match "
                "the originally signed document — this file may have been altered."
            ),
            circular=circular,
            signature=latest_sig,
            signature_valid=False,
            uploaded_sha256=digest,
            queried_code=circular.circular_code,
        )

    if circular.status == CircularStatus.REVOKED or circular.revocation is not None:
        reason = circular.revocation.reason if circular.revocation else "Revoked by administrator."
        return VerificationOutcome(
            result="REVOKED",
            message=(
                f"Signature is cryptographically valid, but this circular was REVOKED. "
                f"Reason: {reason}"
            ),
            circular=circular,
            signature=latest_sig,
            signature_valid=True,
            uploaded_sha256=digest,
            queried_code=circular.circular_code,
        )

    if circular.status != CircularStatus.PUBLISHED:
        return VerificationOutcome(
            result="UNTRUSTED SIGNER",
            message="This circular has not been formally published yet.",
            circular=circular,
            signature=latest_sig,
            signature_valid=True,
            uploaded_sha256=digest,
            queried_code=circular.circular_code,
        )

    return VerificationOutcome(
        result="AUTHENTIC",
        message=(
            "RSA-PSS (3072-bit) with SHA-256 signature verified against the trusted "
            "university public key. This circular is authentic, unchanged, and active."
        ),
        circular=circular,
        signature=latest_sig,
        signature_valid=True,
        uploaded_sha256=digest,
        queried_code=circular.circular_code,
    )


def verify_uploaded_pdf(
    db: Session,
    *,
    filename: str | None,
    content_type: str | None,
    content: bytes,
    circular_code: str | None,
    settings: Settings,
    checked_by: User | None = None,
) -> VerificationOutcome:
    """Validate and cryptographically verify an uploaded PDF circular."""
    cleaned_code = circular_code.strip().upper() if circular_code else None
    try:
        validate_pdf_upload(
            filename,
            content_type,
            content,
            settings.max_upload_size_bytes,
        )
    except FileValidationError as exc:
        outcome = VerificationOutcome(
            result="INVALID DOCUMENT",
            message=str(exc),
            circular=None,
            signature=None,
            signature_valid=False,
            uploaded_sha256=None,
            queried_code=cleaned_code,
        )
        _record_log(db, outcome, method="pdf", checked_by=checked_by)
        return outcome

    digest = sha256_hex(content)
    circular: Circular | None = None

    if cleaned_code:
        circular = db.scalar(
            select(Circular).where(Circular.circular_code == cleaned_code)
        )
        if not circular:
            outcome = VerificationOutcome(
                result="UNTRUSTED SIGNER",
                message=f"No registered CampusSeal circular found with ID '{cleaned_code}'.",
                circular=None,
                signature=None,
                signature_valid=False,
                uploaded_sha256=digest,
                queried_code=cleaned_code,
            )
            _record_log(db, outcome, method="pdf", checked_by=checked_by)
            return outcome
    else:
        # Try extracting an embedded circular code so even tampered PDFs match their record.
        extracted = _extract_circular_code_from_pdf(content)
        if extracted:
            circular = db.scalar(
                select(Circular).where(Circular.circular_code == extracted)
            )
            cleaned_code = extracted
        # Fall back to finding a circular whose stored digest matches this file, then verify RSA-PSS.
        if circular is None:
            circular = db.scalar(
                select(Circular)
                .where(Circular.sha256_hash == digest)
                .order_by(Circular.id.desc())
            )

    if circular is None:
        outcome = VerificationOutcome(
            result="UNTRUSTED SIGNER",
            message=(
                "No matching signed circular or trusted publisher signature was found "
                "for this PDF. It may be unofficial, forged, or altered beyond recognition."
            ),
            circular=None,
            signature=None,
            signature_valid=False,
            uploaded_sha256=digest,
            queried_code=cleaned_code,
        )
        _record_log(db, outcome, method="pdf", checked_by=checked_by)
        return outcome

    outcome = _verify_circular_signature_bytes(content, circular)
    _record_log(db, outcome, method="pdf", checked_by=checked_by)
    return outcome
