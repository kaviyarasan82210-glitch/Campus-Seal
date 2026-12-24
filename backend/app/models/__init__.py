"""SQLAlchemy ORM models registered on Base."""

from app.models.circular import Circular, CircularStatus, DigitalSignature, RevokedCircular
from app.models.department import Department
from app.models.logs import AuditLog, VerificationLog
from app.models.signing_key import SigningKey
from app.models.user import User
from app.models.verification import (
    AdminReview,
    Document,
    DocumentMetadata,
    ExtractedInformation,
    OfficialSource,
    SignatureResult,
    University,
    UniversityReference,
    VerificationEvidence,
    VerificationJob,
    VerificationReport,
    VerificationResult,
)

__all__ = [
    "AdminReview",
    "AuditLog",
    "Circular",
    "CircularStatus",
    "Department",
    "DigitalSignature",
    "Document",
    "DocumentMetadata",
    "ExtractedInformation",
    "OfficialSource",
    "RevokedCircular",
    "SignatureResult",
    "SigningKey",
    "University",
    "UniversityReference",
    "User",
    "VerificationEvidence",
    "VerificationJob",
    "VerificationLog",
    "VerificationReport",
    "VerificationResult",
]
