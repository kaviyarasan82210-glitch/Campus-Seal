"""Verification, tampering detection, revocation, and removed-endpoint tests."""

from datetime import date
import time

from tests.conftest import login_as, make_test_pdf


def _seed_anna(env_ctx) -> int:
    from app.db.migrations import seed_anna_university

    with env_ctx["session_factory"]() as db:
        return seed_anna_university(db).id


def _wait_for_job(client, job_code: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = client.get(f"/api/documents/jobs/{job_code}")
        data = resp.json()
        if data["status"] in ("completed", "failed"):
            return data
        time.sleep(0.15)
    raise AssertionError(f"Job {job_code} timed out")


def _publish_signed_circular(env_ctx, pdf_bytes: bytes, title: str = "Official Notice") -> dict:
    client = env_ctx["client"]
    admin_headers = login_as(client, "admin@test.edu", "AdminPass!123")
    faculty_headers = login_as(client, "faculty@test.edu", "FacultyPass!123")

    created = client.post(
        "/api/circulars",
        headers=faculty_headers,
        data={
            "title": title,
            "department_id": str(env_ctx["dept_id"]),
            "category": "Examinations",
            "issue_date": date.today().isoformat(),
            "submit_for_approval": "true",
        },
        files={"file": ("official.pdf", pdf_bytes, "application/pdf")},
    )
    assert created.status_code == 201
    cid = created.json()["id"]
    assert client.post(f"/api/circulars/{cid}/approve", headers=admin_headers).status_code == 200
    assert client.post(f"/api/circulars/{cid}/sign", headers=faculty_headers).status_code == 200
    pub = client.post(f"/api/circulars/{cid}/publish", headers=faculty_headers)
    assert pub.status_code == 200
    return pub.json()


def test_authentic_and_tampered_pdf_via_main_engine(env_ctx) -> None:
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    original_pdf = make_test_pdf("Anna University Exam starts on 12 Jan 2027")
    circular = _publish_signed_circular(env_ctx, original_pdf)

    # Original signed PDF -> VERIFIED OFFICIAL (100.0)
    up_ok = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("official.pdf", original_pdf, "application/pdf")},
    )
    assert up_ok.status_code == 202
    j_ok = _wait_for_job(client, up_ok.json()["job_code"])
    res_ok = client.get(f"/api/documents/results/{j_ok['verification_code']}").json()
    assert res_ok["status"] == "VERIFIED"
    assert res_ok["confidence_score"] == 100.0

    # Official unsigned Anna University curriculum PDF -> VERIFIED via official-source matching
    au_curr_pdf = make_test_pdf(
        "Anna University, Chennai\nCentre for Academic Courses\n"
        "B.E. Computer Science and Engineering Curriculum and Syllabus\n"
        "Regulations 2021 (R2021) CS3351 Digital Principles CS3491 AI and ML\n"
        "https://cac.annauniv.edu/"
    )
    up_curr = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("B.E.CSE_curriculum.pdf", au_curr_pdf, "application/pdf")},
    )
    j_curr = _wait_for_job(client, up_curr.json()["job_code"])
    res_curr = client.get(f"/api/documents/results/{j_curr['verification_code']}").json()
    assert res_curr["status"] == "VERIFIED"

    # Unrelated document -> UNVERIFIED (not falsely flagged as fake or verified)
    unrel_pdf = make_test_pdf("Weekly grocery shopping list: milk, bread, eggs, coffee.")
    up_unrel = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("notes.pdf", unrel_pdf, "application/pdf")},
    )
    j_unrel = _wait_for_job(client, up_unrel.json()["job_code"])
    res_unrel = client.get(f"/api/documents/results/{j_unrel['verification_code']}").json()
    assert res_unrel["status"] == "UNVERIFIED"

    # Tampered PDF referencing same circular code -> NOT VERIFIED
    tampered_pdf = make_test_pdf(f"Anna University {circular['circular_code']} TAMPERED DATE 29 Jan")
    up_bad = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("tampered.pdf", tampered_pdf, "application/pdf")},
    )
    j_bad = _wait_for_job(client, up_bad.json()["job_code"])
    res_bad = client.get(f"/api/documents/results/{j_bad['verification_code']}").json()
    assert res_bad["status"] == "NOT VERIFIED"


def test_removed_qr_and_pdf_signature_endpoints_return_404(env_ctx) -> None:
    client = env_ctx["client"]
    student_headers = login_as(client, "student@test.edu", "StudentPass!123")
    assert client.get("/api/circulars/1/qr", headers=student_headers).status_code == 404
    assert client.get("/api/verify/CS-2026-0001").status_code == 404
    assert (
        client.post(
            "/api/verify/pdf",
            files={"file": ("x.pdf", b"%PDF-1.4", "application/pdf")},
        ).status_code
        == 404
    )


def test_revoked_circular_is_not_verified_via_main_engine(env_ctx) -> None:
    uni_id = _seed_anna(env_ctx)
    client = env_ctx["client"]
    admin_headers = login_as(client, "admin@test.edu", "AdminPass!123")

    pdf_bytes = make_test_pdf("Anna University Fee deadline extended")
    circular = _publish_signed_circular(env_ctx, pdf_bytes, title="Fee Notice")
    cid = circular["id"]

    rev = client.post(
        f"/api/circulars/{cid}/revoke",
        headers=admin_headers,
        json={"reason": "Superseded by revised circular."},
    )
    assert rev.status_code == 200

    up = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("fee.pdf", pdf_bytes, "application/pdf")},
    )
    j = _wait_for_job(client, up.json()["job_code"])
    res = client.get(f"/api/documents/results/{j['verification_code']}").json()
    assert res["status"] == "NOT VERIFIED"
