"""Relational database models for the Campus Seal Document Authenticity Platform.

Covers all 12 new domain tables (alongside existing `users` and `audit_logs`):
- universities
- official_sources
- university_references (verified subject codes / regulations / departments)
- documents
- document_metadata
- extracted_information
- verification_jobs
- verification_results
- verification_evidence
- signature_results
- verification_reports
- admin_reviews
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class University(Base):
    """Supported universities (starts with Anna University, extensible to others)."""

    __tablename__ = "universities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    short_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(80), default="India", nullable=False)
    official_domain: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    official_website: Mapped[str] = mapped_column(String(300), nullable=False)
    known_aliases: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    known_regulations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    sources = relationship("OfficialSource", back_populates="university", cascade="all, delete-orphan")
    references = relationship("UniversityReference", back_populates="university", cascade="all, delete-orphan")


class OfficialSource(Base):
    """Verified public official website/portal entry for a university."""

    __tablename__ = "official_sources"
    __table_args__ = (UniqueConstraint("university_id", "url", name="uq_univ_source_url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    university_id: Mapped[int] = mapped_column(
        ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    domain: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    page_title: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    source_category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    availability_status: Mapped[str] = mapped_column(
        String(40), default="unchecked", nullable=False
    )  # reachable | unreachable | blocked_robots | error | unchecked
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extracted_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extracted_keywords: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    university = relationship("University", back_populates="sources")


class UniversityReference(Base):
    """Admin-curated verified reference records (subject codes, regulations, departments)."""

    __tablename__ = "university_references"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    university_id: Mapped[int] = mapped_column(
        ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ref_type: Mapped[str] = mapped_column(
        String(40), index=True, nullable=False
    )  # subject_code | regulation | department | degree | reference_prefix
    code: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    regulation: Mapped[str | None] = mapped_column(String(40), nullable=True)
    semester: Mapped[str | None] = mapped_column(String(20), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    university = relationship("University", back_populates="references")


class Document(Base):
    """Uploaded document submitted for authenticity verification."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    university_id: Mapped[int | None] = mapped_column(
        ForeignKey("universities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(160), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    duplicate_of_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    malware_scan_status: Mapped[str] = mapped_column(
        String(40), default="clean", nullable=False
    )  # clean | suspicious | flagged | skipped
    malware_scan_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_temp_cleaned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    metadata_row = relationship("DocumentMetadata", back_populates="document", uselist=False, cascade="all, delete-orphan")
    extracted = relationship("ExtractedInformation", back_populates="document", uselist=False, cascade="all, delete-orphan")
    university = relationship("University", lazy="joined")


class DocumentMetadata(Base):
    """Technical metadata extracted from an uploaded document."""

    __tablename__ = "document_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    creator_software: Mapped[str | None] = mapped_column(String(255), nullable=True)
    producer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title_meta: Mapped[str | None] = mapped_column(String(300), nullable=True)
    subject_meta: Mapped[str | None] = mapped_column(String(300), nullable=True)
    creation_date_raw: Mapped[str | None] = mapped_column(String(120), nullable=True)
    modification_date_raw: Mapped[str | None] = mapped_column(String(120), nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    embedded_image_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    has_active_content: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    active_content_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    document = relationship("Document", back_populates="metadata_row")


class ExtractedInformation(Base):
    """Structured academic entities, OCR text, QR payloads, URLs, and visual cues."""

    __tablename__ = "extracted_information"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    extraction_method: Mapped[str] = mapped_column(String(80), nullable=False)
    ocr_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ocr_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ocr_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    raw_text_preview: Mapped[str] = mapped_column(Text, default="", nullable=False)
    text_char_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    university_name: Mapped[str | None] = mapped_column(String(250), nullable=True)
    university_logo_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    university_seal_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    visual_analysis: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    document_title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    document_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    department: Mapped[str | None] = mapped_column(String(200), nullable=True)
    degree: Mapped[str | None] = mapped_column(String(120), nullable=True)
    course: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subject_codes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    regulation: Mapped[str | None] = mapped_column(String(60), nullable=True)
    semester: Mapped[str | None] = mapped_column(String(40), nullable=True)
    examination_date: Mapped[str | None] = mapped_column(String(120), nullable=True)
    academic_year: Mapped[str | None] = mapped_column(String(60), nullable=True)
    reference_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    publication_date: Mapped[str | None] = mapped_column(String(120), nullable=True)
    signatory_info: Mapped[str | None] = mapped_column(String(250), nullable=True)
    qr_codes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    urls: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    document = relationship("Document", back_populates="extracted")


class VerificationJob(Base):
    """Tracks background sequential verification progress for the UI."""

    __tablename__ = "verification_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(32), default="queued", index=True, nullable=False
    )  # queued | processing | completed | failed
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_step: Mapped[str] = mapped_column(String(120), default="Queued for processing", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    document = relationship("Document", lazy="joined")


class VerificationResult(Base):
    """Evidence-based verification outcome with 4 formal classifications."""

    __tablename__ = "verification_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    verification_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[int | None] = mapped_column(
        ForeignKey("verification_jobs.id", ondelete="SET NULL"), nullable=True
    )
    requested_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    claimed_university: Mapped[str] = mapped_column(String(200), nullable=False)
    identified_university: Mapped[str | None] = mapped_column(String(200), nullable=True)
    document_type: Mapped[str] = mapped_column(String(100), default="Academic Document", nullable=False)

    # Four required classifications: VERIFIED | NEEDS REVIEW | POTENTIALLY FAKE | UNVERIFIED
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)

    matched_items: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    mismatched_items: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    suspicious_findings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    official_source_refs: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    metadata_analysis: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    qr_analysis: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    signature_summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_admin_overridden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)

    document = relationship("Document", lazy="joined")
    evidence_items = relationship("VerificationEvidence", back_populates="result", cascade="all, delete-orphan")
    signature_result = relationship("SignatureResult", back_populates="result", uselist=False, cascade="all, delete-orphan")
    report = relationship("VerificationReport", back_populates="result", uselist=False, cascade="all, delete-orphan")
    reviews = relationship("AdminReview", back_populates="result", cascade="all, delete-orphan")


class VerificationEvidence(Base):
    """Individual weighted evidence record contributing to a verification decision."""

    __tablename__ = "verification_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    result_id: Mapped[int] = mapped_column(
        ForeignKey("verification_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    check_category: Mapped[str] = mapped_column(
        String(50), index=True, nullable=False
    )  # textual | visual | metadata | qr | signature | consistency | official_source | duplicate
    check_name: Mapped[str] = mapped_column(String(160), nullable=False)
    outcome: Mapped[str] = mapped_column(String(30), nullable=False)  # pass | warn | fail | neutral
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    score_delta: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    result = relationship("VerificationResult", back_populates="evidence_items")


class SignatureResult(Base):
    """Detailed cryptographic & PDF signature inspection output."""

    __tablename__ = "signature_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    result_id: Mapped[int] = mapped_column(
        ForeignKey("verification_results.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    has_embedded_signature: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_campusseal_signature: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    signature_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    modified_after_signing: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    signer_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    signing_key_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    algorithm: Mapped[str | None] = mapped_column(String(80), nullable=True)
    certificate_info: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    result = relationship("VerificationResult", back_populates="signature_result")


class VerificationReport(Base):
    """Generated downloadable PDF verification report record."""

    __tablename__ = "verification_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    result_id: Mapped[int] = mapped_column(
        ForeignKey("verification_results.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    report_filename: Mapped[str] = mapped_column(String(160), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    result = relationship("VerificationResult", back_populates="report")


class AdminReview(Base):
    """User-reported disputes and administrator manual verification reviews."""

    __tablename__ = "admin_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    result_id: Mapped[int] = mapped_column(
        ForeignKey("verification_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submitted_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewer_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    review_type: Mapped[str] = mapped_column(
        String(30), default="user_report", nullable=False
    )  # user_report | manual_review
    status: Mapped[str] = mapped_column(
        String(30), default="open", index=True, nullable=False
    )  # open | resolved | dismissed
    user_comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    admin_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    override_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    result = relationship("VerificationResult", back_populates="reviews")
