"""End-to-end tests for Campus Seal v2 Document Authenticity Platform."""

from io import BytesIO
import time

from docx import Document as DocxDocument
from openpyxl import Workbook
from pptx import Presentation
import pymupdf
from tests.conftest import login_as


def _seed_anna(env_ctx) -> int:
    from app.db.migrations import seed_anna_university

    with env_ctx["session_factory"]() as db:
        uni = seed_anna_university(db)
        return uni.id


def _wait_for_job(client, job_code: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = client.get(f"/api/documents/jobs/{job_code}")
        assert resp.status_code == 200, resp.text
        data = resp.json()
        if data["status"] in ("completed", "failed"):
            return data
        time.sleep(0.15)
    raise AssertionError(f"Job {job_code} did not finish in time")


def _make_docx(text: str) -> bytes:
    doc = DocxDocument()
    doc.add_paragraph(text)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_xlsx(rows: list[list[str]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _make_pptx(text: str) -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = text
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_zero_api_key_system_status_and_register(env_ctx) -> None:
    _seed_anna(env_ctx)
    client = env_ctx["client"]

    sys_status = client.get("/api/system/status")
    assert sys_status.status_code == 200
    assert sys_status.json()["api_keys_required"] is False
    assert sys_status.json()["official_sources_count"] == 5

    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Public Student",
            "email": "public@example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["user"]["role"] == "student"

    # Public user cannot access admin endpoints
    token_hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert client.get("/api/reviews", headers=token_hdr).status_code == 403
    assert client.get("/api/analytics", headers=token_hdr).status_code == 403


def test_multi_format_extraction_and_anna_univ_checks(env_ctx) -> None:
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    student_hdr = login_as(client, "student@test.edu", "StudentPass!123")

    # 1. Valid Anna University DOCX -> Partially Verified (no crypto sig, matching details)
    docx_bytes = _make_docx(
        "Anna University, Chennai\nController of Examinations\n"
        "Regulation 2021\nSubject Code: CS3351\nRegister Number: 210421104001\nCGPA: 8.75\n"
        "https://coe.annauniv.edu/"
    )
    up1 = client.post(
        "/api/documents/verify",
        headers=student_hdr,
        data={"university_id": str(uni_id)},
        files={"file": ("au_notice.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up1.status_code == 202, up1.text
    job1 = _wait_for_job(client, up1.json()["job_code"])
    assert job1["status"] == "completed", job1
    res1 = client.get(f"/api/documents/results/{job1['verification_code']}").json()
    assert res1["status"] == "UNVERIFIED"
    assert "CS3351" in res1["extracted_information"]["subject_codes"]

    # 2. PDF report downloads cleanly as valid PDF
    rep = client.get(f"/api/documents/results/{job1['verification_code']}/report")
    assert rep.status_code == 200
    assert rep.headers["content-type"] == "application/pdf"
    assert rep.content.startswith(b"%PDF-")

    # 3. Contradictory regulation/GPA -> Suspicious
    bad_txt = (
        "Anna University, Chennai\nRegulation 2017\n"
        "Subject Code: CS3351\nCGPA: 12.50\n"
    ).encode("utf-8")
    up2 = client.post(
        "/api/documents/verify",
        headers=student_hdr,
        data={"university_id": str(uni_id)},
        files={"file": ("bad_grade.txt", bad_txt, "text/plain")},
    )
    job2 = _wait_for_job(client, up2.json()["job_code"])
    res2 = client.get(f"/api/documents/results/{job2['verification_code']}").json()
    assert res2["status"] == "NOT VERIFIED"
    assert len(res2["mismatched_items"]) >= 2

    # 4. Wrong university name -> Suspicious
    wrong_uni = _make_xlsx([["Stanford University", "Transcript"], ["Marks", "95/100"]])
    up3 = client.post(
        "/api/documents/verify",
        headers=student_hdr,
        data={"university_id": str(uni_id)},
        files={"file": ("wrong.xlsx", wrong_uni, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    job3 = _wait_for_job(client, up3.json()["job_code"])
    res3 = client.get(f"/api/documents/results/{job3['verification_code']}").json()
    assert res3["status"] == "NOT VERIFIED"

    # 5. PPTX extraction works
    pptx_bytes = _make_pptx("Anna University Examination Seminar Notice")
    up4 = client.post(
        "/api/documents/verify",
        headers=student_hdr,
        data={"university_id": str(uni_id)},
        files={"file": ("seminar.pptx", pptx_bytes, "application/vnd.openxmlformats-officedocument.presentationml.presentation")},
    )
    job4 = _wait_for_job(client, up4.json()["job_code"])
    assert job4["status"] == "completed"


def test_encrypted_corrupted_unsupported_and_eicar_handling(env_ctx) -> None:
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]

    # Unsupported extension rejected
    bad_ext = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("script.exe", b"MZtest", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # EICAR test signature blocked
    eicar = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    blocked = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("eicar.txt", eicar, "text/plain")},
    )
    assert blocked.status_code == 400

    # Encrypted PDF -> Unable to Verify (not crashed)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), "Secret Anna University notice")
    enc_bytes = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner123",
        user_pw="user123",
    )
    doc.close()
    up_enc = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("locked.pdf", enc_bytes, "application/pdf")},
    )
    assert up_enc.status_code == 202
    job_enc = _wait_for_job(client, up_enc.json()["job_code"])
    assert job_enc["status"] == "completed"
    res_enc = client.get(f"/api/documents/results/{job_enc['verification_code']}").json()
    assert res_enc["status"] == "UNVERIFIED"

    # Corrupted PDF fails gracefully with explanation
    up_corrupt = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("corrupt.pdf", b"NOT_A_REAL_PDF", "application/pdf")},
    )
    job_corrupt = _wait_for_job(client, up_corrupt.json()["job_code"])
    assert job_corrupt["status"] == "failed"
    assert "not a valid PDF" in job_corrupt["error_message"]


def test_user_dispute_and_admin_manual_review_override(env_ctx) -> None:
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    admin_hdr = login_as(client, "admin@test.edu", "AdminPass!123")

    up = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("notice.txt", b"Anna University Regulation 2021 notice", "text/plain")},
    )
    job = _wait_for_job(client, up.json()["job_code"])
    vcode = job["verification_code"]

    dispute = client.post(
        f"/api/documents/results/{vcode}/report-issue",
        json={"comment": "Confirmed directly with COE office."},
    )
    assert dispute.status_code == 200
    review_id = dispute.json()["review_id"]

    reviews = client.get("/api/reviews", headers=admin_hdr)
    assert reviews.status_code == 200
    assert any(r["id"] == review_id for r in reviews.json())

    resolved = client.patch(
        f"/api/reviews/{review_id}",
        headers=admin_hdr,
        json={
            "status": "resolved",
            "admin_notes": "Manually verified by admin.",
            "override_verdict": "VERIFIED OFFICIAL",
        },
    )
    assert resolved.status_code == 200

    updated = client.get(f"/api/documents/results/{vcode}").json()
    assert updated["status"] == "VERIFIED OFFICIAL"
    assert updated["is_admin_overridden"] is True

    # Analytics endpoint reflects the verification
    analytics = client.get("/api/analytics", headers=admin_hdr)
    assert analytics.status_code == 200
    assert analytics.json()["total_verifications"] >= 1
