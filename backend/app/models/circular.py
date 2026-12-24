"""Circular, digital signature, and revocation models."""

from datetime import date, datetime, timezone
from enum import StrEnum

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class CircularStatus(StrEnum):
    """Lifecycle states of an academic circular."""

    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    PUBLISHED = "published"
    REVOKED = "revoked"


class Circular(Base):
    """Official or draft academic circular PDF record."""

    __tablename__ = "circulars"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    circular_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)

    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    approved_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    published_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    stored_filename: Mapped[str] = mapped_column(String(120), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    parent_circular_id: Mapped[int | None] = mapped_column(
        ForeignKey("circulars.id", ondelete="SET NULL"),
        nullable=True,
    )

    status: Mapped[CircularStatus] = mapped_column(
        Enum(CircularStatus, name="circular_status"),
        default=CircularStatus.DRAFT,
        index=True,
        nullable=False,
    )

    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    department = relationship("Department", lazy="joined")
    creator = relationship("User", foreign_keys=[created_by_id], lazy="joined")
    approver = relationship("User", foreign_keys=[approved_by_id], lazy="joined")
    publisher = relationship("User", foreign_keys=[published_by_id], lazy="joined")
    signatures = relationship(
        "DigitalSignature",
        back_populates="circular",
        order_by="desc(DigitalSignature.signed_at)",
        lazy="selectin",
    )
    revocation = relationship(
        "RevokedCircular",
        back_populates="circular",
        uselist=False,
        lazy="joined",
    )


class DigitalSignature(Base):
    """Detached RSA-PSS digital signature associated with a circular and key."""

    __tablename__ = "digital_signatures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    circular_id: Mapped[int] = mapped_column(
        ForeignKey("circulars.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    signing_key_id: Mapped[int] = mapped_column(
        ForeignKey("signing_keys.id", ondelete="RESTRICT"),
        nullable=False,
    )
    signed_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    algorithm: Mapped[str] = mapped_column(String(40), nullable=False)
    signature_b64: Mapped[str] = mapped_column(Text, nullable=False)
    document_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    signed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    circular = relationship("Circular", back_populates="signatures")
    signing_key = relationship("SigningKey", lazy="joined")
    signer = relationship("User", lazy="joined")


class RevokedCircular(Base):
    """Tracks formally revoked circulars and the reason for revocation."""

    __tablename__ = "revoked_circulars"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    circular_id: Mapped[int] = mapped_column(
        ForeignKey("circulars.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    revoked_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    circular = relationship("Circular", back_populates="revocation")
    revoked_by = relationship("User", lazy="joined")
