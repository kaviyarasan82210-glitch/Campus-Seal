"""Seed synthetic demo departments, users, RSA-3072 keys, and sample circular PDFs.

Run from CampusSeal/:
    .\\backend\\.venv\\Scripts\\python.exe backend\\scripts\\seed_demo.py
"""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys

import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
SAMPLE_DIR = PROJECT_ROOT / "sample_data"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.crypto import generate_rsa_keypair, sha256_hex, sign_bytes_rsa_pss  # noqa: E402
from app.core.rbac import UserRole  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import (  # noqa: E402
    Circular,
    CircularStatus,
    Department,
    DigitalSignature,
    RevokedCircular,
    SigningKey,
    User,
)
from app.services.audit import log_audit_event  # noqa: E402
from app.services.storage import save_pdf_safely  # noqa: E402


def _make_pdf_bytes(
    *,
    circular_code: str,
    title: str,
    department: str,
    body_lines: list[str],
    issuer: str,
) -> bytes:
    """Create a clean, realistic university circular PDF using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)  # A4

    # Navy university header banner
    page.draw_rect(pymupdf.Rect(0, 0, 595, 96), color=None, fill=(0.059, 0.161, 0.290))
    page.insert_text(
        (42, 42),
        "CAMPUSSEAL DEMONSTRATION UNIVERSITY",
        fontsize=17,
        fontname="helv",
        color=(1, 1, 1),
    )
    page.insert_text(
        (42, 66),
        f"OFFICIAL ACADEMIC CIRCULAR  |  REF: {circular_code}",
        fontsize=10.5,
        fontname="helv",
        color=(0.82, 0.88, 0.96),
    )

    page.insert_text(
        (42, 134),
        title,
        fontsize=15,
        fontname="helv",
        color=(0.059, 0.161, 0.290),
    )
    page.insert_text(
        (42, 158),
        f"Department: {department}    |    Circular ID: {circular_code}",
        fontsize=10,
        fontname="helv",
        color=(0.3, 0.35, 0.42),
    )
    page.draw_line((42, 170), (553, 170), color=(0.75, 0.81, 0.89), width=1)

    y = 204
    for line in body_lines:
        page.insert_text((42, y), line, fontsize=11, fontname="helv", color=(0.12, 0.15, 0.2))
        y += 22

    page.draw_line((42, 748), (553, 748), color=(0.8, 0.84, 0.9), width=0.8)
    page.insert_text(
        (42, 770),
        f"Issued by: {issuer}  |  Demonstration / Synthetic Sample Data",
        fontsize=9,
        fontname="helv",
        color=(0.35, 0.4, 0.48),
    )
    page.insert_text(
        (42, 788),
        f"Verify authenticity at CampusSeal portal using ID: {circular_code}",
        fontsize=9,
        fontname="helv",
        color=(0.059, 0.161, 0.290),
    )

    doc.set_metadata(
        {
            "title": title,
            "author": issuer,
            "subject": f"CampusSeal:{circular_code}",
            "keywords": f"CampusSeal,{circular_code},{department}",
        }
    )
    data = doc.tobytes(garbage=4, deflate=True)
    doc.close()
    return data


def seed() -> None:
    settings = get_settings()
    settings.ensure_runtime_directories()
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        # 1. Departments
        dept_defs = [
            ("Computer Science & Engineering", "CSE"),
            ("Examination Cell", "EXAM"),
            ("Academic Affairs", "ACAD"),
            ("Finance & Fee Section", "FIN"),
        ]
        depts: dict[str, Department] = {}
        for name, code in dept_defs:
            dept = db.scalar(select(Department).where(Department.code == code))
            if not dept:
                dept = Department(name=name, code=code)
                db.add(dept)
                db.flush()
            depts[code] = dept

        # 2. Synthetic demonstration accounts
        def ensure_user(
            full_name: str,
            email: str,
            password: str,
            role: UserRole,
            dept: Department | None,
            can_publish: bool,
        ) -> User:
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                user = User(
                    full_name=full_name,
                    email=email,
                    hashed_password=hash_password(password),
                    role=role,
                    department_id=dept.id if dept else None,
                    can_publish=can_publish,
                    is_active=True,
                )
                db.add(user)
                db.flush()
            return user

        admin = ensure_user(
            "Dr. Meera Nair (Demo Admin)",
            "admin@campusseal.edu",
            "AdminSeal!2026",
            UserRole.ADMIN,
            depts["ACAD"],
            True,
        )
        faculty = ensure_user(
            "Prof. Arjun Rao (Demo Faculty)",
            "faculty@campusseal.edu",
            "FacultySeal!2026",
            UserRole.FACULTY,
            depts["EXAM"],
            True,
        )
        lecturer = ensure_user(
            "Dr. Kavya Menon (Demo Faculty)",
            "lecturer@campusseal.edu",
            "LecturerSeal!2026",
            UserRole.FACULTY,
            depts["CSE"],
            False,
        )
        ensure_user(
            "Ananya Sharma (Demo Student)",
            "student@campusseal.edu",
            "StudentSeal!2026",
            UserRole.STUDENT,
            depts["CSE"],
            False,
        )

        # 3. Ensure RSA-3072 dev signing key for faculty publisher
        faculty_key = db.scalar(
            select(SigningKey).where(
                SigningKey.owner_user_id == faculty.id,
                SigningKey.is_active.is_(True),
            )
        )
        if not faculty_key:
            generated = generate_rsa_keypair(settings.keys_dir, is_development_key=True)
            faculty_key = SigningKey(
                key_id=generated["key_id"],
                owner_user_id=faculty.id,
                algorithm=generated["algorithm"],
                public_key_pem=generated["public_key_pem"],
                private_key_filename=generated["private_key_filename"],
                key_fingerprint=generated["key_fingerprint"],
                is_development_key=True,
                is_trusted=True,
                is_active=True,
            )
            db.add(faculty_key)
            db.flush()
            log_audit_event(
                db,
                actor=admin,
                action="key.generate",
                target_type="signing_key",
                target_id=faculty_key.key_id,
                details="Seeded development RSA-3072 signing key for demo faculty.",
            )

        today = date.today()
        now = datetime.now(timezone.utc)

        # 4. Sample Circular 1 — Authentic Published & Signed Exam Schedule
        c1_code = "CS-2026-0001"
        c1 = db.scalar(select(Circular).where(Circular.circular_code == c1_code))
        if not c1:
            c1_pdf = _make_pdf_bytes(
                circular_code=c1_code,
                title="End-Semester Examination Schedule — Spring 2027",
                department="Examination Cell",
                body_lines=[
                    "All undergraduate and postgraduate students are hereby informed that",
                    "the End-Semester Theory Examinations will begin on 12 January 2027.",
                    "",
                    "  • Morning Session : 09:30 AM – 12:30 PM",
                    "  • Afternoon Session: 02:00 PM – 05:00 PM",
                    "  • Hall Ticket Release: 04 January 2027 via student portal",
                    "",
                    "Students must carry their valid university ID card and printed hall ticket.",
                    "Always verify this circular using the CampusSeal portal before forwarding.",
                ],
                issuer=faculty.full_name,
            )
            saved_c1 = save_pdf_safely(
                c1_pdf,
                settings.upload_dir,
                filename=f"{c1_code}_exam_schedule.pdf",
                content_type="application/pdf",
                max_size_bytes=settings.max_upload_size_bytes,
            )
            sig_b64, digest = sign_bytes_rsa_pss(
                c1_pdf, settings.keys_dir, faculty_key.private_key_filename
            )
            c1 = Circular(
                circular_code=c1_code,
                title="End-Semester Examination Schedule — Spring 2027",
                description="Official timetable notice for all Spring 2027 theory exams.",
                category="Examinations",
                department_id=depts["EXAM"].id,
                created_by_id=faculty.id,
                approved_by_id=admin.id,
                published_by_id=faculty.id,
                stored_filename=saved_c1.name,
                original_filename=f"{c1_code}_exam_schedule.pdf",
                file_size_bytes=len(c1_pdf),
                sha256_hash=digest,
                version=1,
                status=CircularStatus.PUBLISHED,
                issue_date=today,
                expiry_date=today + timedelta(days=90),
                approved_at=now - timedelta(hours=2),
                published_at=now - timedelta(hours=1),
            )
            db.add(c1)
            db.flush()
            db.add(
                DigitalSignature(
                    circular_id=c1.id,
                    signing_key_id=faculty_key.id,
                    signed_by_id=faculty.id,
                    algorithm=faculty_key.algorithm,
                    signature_b64=sig_b64,
                    document_sha256=digest,
                )
            )
            log_audit_event(
                db,
                actor=faculty,
                action="circular.publish",
                target_type="circular",
                target_id=c1.circular_code,
                details="Seeded signed & published sample circular.",
            )

            # Save authentic PDF and TAMPERED PDF in sample_data/
            (SAMPLE_DIR / f"{c1_code}_authentic_exam_schedule.pdf").write_bytes(c1_pdf)
            tampered_pdf = _make_pdf_bytes(
                circular_code=c1_code,
                title="End-Semester Examination Schedule — Spring 2027",
                department="Examination Cell",
                body_lines=[
                    "All undergraduate and postgraduate students are hereby informed that",
                    "the End-Semester Theory Examinations will begin on 28 January 2027.",
                    "",
                    "  • Morning Session : 09:30 AM – 12:30 PM",
                    "  • Afternoon Session: 02:00 PM – 05:00 PM",
                    "  • Hall Ticket Release: 20 January 2027 via student portal",
                    "",
                    "TAMPERED DEMO COPY — Exam dates were modified after signing!",
                    "Upload this PDF to CampusSeal to see RSA-PSS tampering detection.",
                ],
                issuer=faculty.full_name,
            )
            (SAMPLE_DIR / f"{c1_code}_tampered_exam_schedule.pdf").write_bytes(tampered_pdf)

        # 5. Sample Circular 2 — Signed & REVOKED Fee Notice
        c2_code = "CS-2026-0002"
        c2 = db.scalar(select(Circular).where(Circular.circular_code == c2_code))
        if not c2:
            c2_pdf = _make_pdf_bytes(
                circular_code=c2_code,
                title="Laboratory Fee Deadline Extension (Superseded)",
                department="Finance & Fee Section",
                body_lines=[
                    "The previous laboratory fee submission deadline is temporarily extended",
                    "to 30 December 2026. Please disregard older forwarded screenshots.",
                    "",
                    "NOTE: This synthetic circular is marked REVOKED in CampusSeal to",
                    "demonstrate revocation detection even when the RSA signature is valid.",
                ],
                issuer=faculty.full_name,
            )
            saved_c2 = save_pdf_safely(
                c2_pdf,
                settings.upload_dir,
                filename=f"{c2_code}_revoked_fee_notice.pdf",
                content_type="application/pdf",
                max_size_bytes=settings.max_upload_size_bytes,
            )
            sig_b64, digest = sign_bytes_rsa_pss(
                c2_pdf, settings.keys_dir, faculty_key.private_key_filename
            )
            c2 = Circular(
                circular_code=c2_code,
                title="Laboratory Fee Deadline Extension (Superseded)",
                description="Superseded notice demonstrating revocation warnings.",
                category="Fees",
                department_id=depts["FIN"].id,
                created_by_id=faculty.id,
                approved_by_id=admin.id,
                published_by_id=faculty.id,
                stored_filename=saved_c2.name,
                original_filename=f"{c2_code}_revoked_fee_notice.pdf",
                file_size_bytes=len(c2_pdf),
                sha256_hash=digest,
                version=1,
                status=CircularStatus.REVOKED,
                issue_date=today - timedelta(days=5),
                expiry_date=today + timedelta(days=20),
                approved_at=now - timedelta(days=5),
                published_at=now - timedelta(days=5),
            )
            db.add(c2)
            db.flush()
            db.add(
                DigitalSignature(
                    circular_id=c2.id,
                    signing_key_id=faculty_key.id,
                    signed_by_id=faculty.id,
                    algorithm=faculty_key.algorithm,
                    signature_b64=sig_b64,
                    document_sha256=digest,
                )
            )
            db.add(
                RevokedCircular(
                    circular_id=c2.id,
                    revoked_by_id=admin.id,
                    reason="Incorrect deadline listed; replaced by updated department circular.",
                )
            )
            log_audit_event(
                db,
                actor=admin,
                action="circular.revoke",
                target_type="circular",
                target_id=c2.circular_code,
                details="Seeded revoked demo circular.",
            )
            (SAMPLE_DIR / f"{c2_code}_revoked_fee_notice.pdf").write_bytes(c2_pdf)

        # 6. Sample Circular 3 — Pending Approval (ready for live workflow demo!)
        c3_code = "CS-2026-0003"
        c3 = db.scalar(select(Circular).where(Circular.circular_code == c3_code))
        if not c3:
            c3_pdf = _make_pdf_bytes(
                circular_code=c3_code,
                title="Cybersecurity Workshop — Registration Open",
                department="Computer Science & Engineering",
                body_lines=[
                    "The Department of CSE invites students to a hands-on workshop on",
                    "Applied Cryptography & Digital Document Security on 18 January 2027.",
                    "",
                    "Venue: Main Auditorium  |  Timing: 10:00 AM – 04:00 PM",
                    "NOTE: Pending admin approval — cannot be published until approved.",
                ],
                issuer=lecturer.full_name,
            )
            saved_c3 = save_pdf_safely(
                c3_pdf,
                settings.upload_dir,
                filename=f"{c3_code}_workshop_notice.pdf",
                content_type="application/pdf",
                max_size_bytes=settings.max_upload_size_bytes,
            )
            c3 = Circular(
                circular_code=c3_code,
                title="Cybersecurity Workshop — Registration Open",
                description="Workshop circular waiting for administrator approval.",
                category="Events",
                department_id=depts["CSE"].id,
                created_by_id=lecturer.id,
                stored_filename=saved_c3.name,
                original_filename=f"{c3_code}_workshop_notice.pdf",
                file_size_bytes=len(c3_pdf),
                sha256_hash=sha256_hex(c3_pdf),
                version=1,
                status=CircularStatus.PENDING_APPROVAL,
                issue_date=today,
                expiry_date=today + timedelta(days=30),
            )
            db.add(c3)
            log_audit_event(
                db,
                actor=lecturer,
                action="circular.submit",
                target_type="circular",
                target_id=c3.circular_code,
                details="Seeded pending approval sample circular.",
            )
            (SAMPLE_DIR / f"{c3_code}_pending_workshop_notice.pdf").write_bytes(c3_pdf)

        # 7. Invalid non-PDF file for negative testing
        (SAMPLE_DIR / "invalid_not_a_pdf.txt").write_text(
            "This is NOT a PDF file. Upload it to test INVALID DOCUMENT rejection.\n",
            encoding="utf-8",
        )

        db.commit()
    print("Seed complete! Sample PDFs saved to:", SAMPLE_DIR)


if __name__ == "__main__":
    seed()
