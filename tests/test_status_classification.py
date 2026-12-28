"""Repeatable 3-status classification & recovery test suite (Tests A, B, C, D, E)."""

from datetime import date
import time
from unittest.mock import patch

from tests.conftest import login_as, make_test_pdf


def _seed_anna(env_ctx) -> int:
    from app.db.migrations import seed_anna_university

    with env_ctx["session_factory"]() as db:
        return seed_anna_university(db).id


def _wait_for_job(client, job_code: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        data = client.get(f"/api/documents/jobs/{job_code}").json()
        if data["status"] in ("completed", "failed"):
            return data
        time.sleep(0.15)
    raise AssertionError(f"Job {job_code} timed out")


def _upload(client, uni_id: int, filename: str, content: bytes, headers=None) -> tuple[dict, dict]:
    up = client.post(
        "/api/documents/verify",
        headers=headers or {},
        data={"university_id": str(uni_id)},
        files={"file": (filename, content, "application/pdf")},
    )
    assert up.status_code == 202, up.text
    job = _wait_for_job(client, up.json()["job_code"])
    res = client.get(f"/api/documents/results/{job['verification_code']}").json()
    return job, res


def test_a_verified_official_source_and_signature(env_ctx) -> None:
    """TEST A: Authentic Anna University curriculum PDF -> VERIFIED."""
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    pdf_bytes = make_test_pdf(
        "Anna University, Chennai\nCentre for Academic Courses\n"
        "B.E. Computer Science and Engineering Curriculum\n"
        "Regulation 2021 (R2021) CS3351 Digital Principles CS3491 AI and ML\n"
        "https://cac.annauniv.edu/"
    )
    job, res = _upload(client, uni_id, "au_cse_r2021.pdf", pdf_bytes)
    assert job["status"] == "completed"
    assert res["status"] == "VERIFIED"
    assert res["confidence_score"] >= 80.0


def test_b_unverified_missing_authoritative_evidence(env_ctx) -> None:
    """TEST B: Legitimate PDF with insufficient official evidence -> UNVERIFIED."""
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    pdf_bytes = make_test_pdf("General department seminar invitation for students next Friday.")
    job, res = _upload(client, uni_id, "seminar.pdf", pdf_bytes)
    assert job["status"] == "completed"
    assert res["status"] == "UNVERIFIED"


def test_c_not_verified_simulated_processing_exception_and_timeout(env_ctx) -> None:
    """TEST C: Simulated parsing exception, OCR crash, DB error, & timeout -> NOT VERIFIED."""
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    pdf_bytes = make_test_pdf("Anna University sample notice")

    # 1. OCR crash -> NOT VERIFIED (OCR_PROCESSING_ERROR)
    with patch(
        "app.api.routes.documents.extract_document_content",
        side_effect=RuntimeError("Simulated OCR crash"),
    ):
        job_err, res_err = _upload(client, uni_id, "boom_ocr.pdf", pdf_bytes)

    assert job_err["status"] == "failed"
    assert res_err["status"] == "NOT VERIFIED"
    assert res_err["processing_status"] == "failed"
    assert res_err["verification_status"] == "NOT VERIFIED"
    meta = res_err["metadata_analysis"]
    assert meta["error_code"] == "OCR_PROCESSING_ERROR"
    assert meta["failed_stage"] == "extraction"
    assert meta["retryable"] is True
    assert "Traceback" not in res_err["explanation"]

    # 2. PDF parsing failure -> NOT VERIFIED (PDF_PARSE_ERROR)
    job_parse, res_parse = _upload(client, uni_id, "corrupt.pdf", b"NOT_A_VALID_PDF")
    assert job_parse["status"] == "failed"
    assert res_parse["status"] == "NOT VERIFIED"
    assert res_parse["metadata_analysis"]["error_code"] == "PDF_PARSE_ERROR"
    assert res_parse["metadata_analysis"]["retryable"] is False

    # 3. Database / engine exception -> NOT VERIFIED (VERIFY_INTERNAL_ERROR)
    with patch(
        "app.api.routes.documents.run_authenticity_verification",
        side_effect=Exception("Simulated database write error"),
    ):
        job_db, res_db = _upload(client, uni_id, "db_fail.pdf", pdf_bytes)
    assert job_db["status"] == "failed"
    assert res_db["status"] == "NOT VERIFIED"
    assert res_db["metadata_analysis"]["error_code"] == "VERIFY_INTERNAL_ERROR"
    assert res_db["metadata_analysis"]["failed_stage"] == "verification_engine"
    assert res_db["metadata_analysis"]["retryable"] is True

    # 4. Network/service timeout -> NOT VERIFIED (VERIFY_TIMEOUT)
    with patch(
        "app.api.routes.documents.extract_document_content",
        side_effect=TimeoutError("Simulated timeout"),
    ):
        job_to, res_to = _upload(client, uni_id, "slow.pdf", pdf_bytes)

    assert job_to["status"] == "failed"
    assert res_to["status"] == "NOT VERIFIED"
    assert res_to["metadata_analysis"]["error_code"] == "VERIFY_TIMEOUT"
    assert res_to["metadata_analysis"]["retryable"] is True


def test_d_tampered_document_never_verified(env_ctx) -> None:
    """TEST D: Altered copy of signed trusted PDF -> NOT VERIFIED."""
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    admin_hdr = login_as(client, "admin@test.edu", "AdminPass!123")
    faculty_hdr = login_as(client, "faculty@test.edu", "FacultyPass!123")

    orig = make_test_pdf("Anna University Official Exam Schedule")
    c = client.post(
        "/api/circulars",
        headers=faculty_hdr,
        data={
            "title": "Exam Schedule",
            "department_id": str(env_ctx["dept_id"]),
            "category": "Examinations",
            "issue_date": date.today().isoformat(),
            "submit_for_approval": "true",
        },
        files={"file": ("exam.pdf", orig, "application/pdf")},
    ).json()
    client.post(f"/api/circulars/{c['id']}/approve", headers=admin_hdr)
    client.post(f"/api/circulars/{c['id']}/sign", headers=faculty_hdr)
    client.post(f"/api/circulars/{c['id']}/publish", headers=faculty_hdr)

    tampered = make_test_pdf(f"Anna University {c['circular_code']} TAMPERED DATE")
    _, res = _upload(client, uni_id, "tampered.pdf", tampered)
    assert res["status"] == "NOT VERIFIED"


def test_e_recovery_retry_and_dashboard_count_invariant(env_ctx) -> None:
    """TEST E: Failed attempt followed by clean retry produces correct result & exact totals."""
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    admin_hdr = login_as(client, "admin@test.edu", "AdminPass!123")
    student_hdr = login_as(client, "student@test.edu", "StudentPass!123")

    pdf_bytes = make_test_pdf(
        "Anna University, Chennai\nCentre for Academic Courses\n"
        "Regulation 2021 (R2021) CS3351 CS3491\nhttps://cac.annauniv.edu/"
    )

    with patch(
        "app.api.routes.documents.extract_document_content",
        side_effect=TimeoutError("Temporary error"),
    ):
        _, res_fail = _upload(client, uni_id, "retry.pdf", pdf_bytes, headers=student_hdr)
    assert res_fail["status"] == "NOT VERIFIED"

    # Retry succeeds without overwriting the failed attempt history record
    _, res_ok = _upload(client, uni_id, "retry.pdf", pdf_bytes, headers=student_hdr)
    assert res_ok["status"] == "VERIFIED"
    assert res_ok["verification_code"] != res_fail["verification_code"]

    # Dashboard analytics invariant: Total == VERIFIED + UNVERIFIED + NOT VERIFIED
    analytics = client.get("/api/analytics", headers=admin_hdr).json()
    vc = analytics["verdict_counts"]
    assert analytics["total_verifications"] == vc["VERIFIED"] + vc["UNVERIFIED"] + vc["NOT VERIFIED"]
    assert vc["VERIFIED"] == 1
    assert vc["NOT VERIFIED"] == 1
