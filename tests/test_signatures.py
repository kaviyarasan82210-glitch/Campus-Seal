"""Real RSA-3072 RSA-PSS signing and key trust tests (Cases 5 & 9)."""

from datetime import date

from app.core.crypto import generate_rsa_keypair, verify_bytes_rsa_pss
from tests.conftest import login_as, make_test_pdf


def test_approved_circular_can_be_signed_and_other_faculty_blocked(env_ctx) -> None:
    client = env_ctx["client"]
    admin_headers = login_as(client, "admin@test.edu", "AdminPass!123")
    faculty_headers = login_as(client, "faculty@test.edu", "FacultyPass!123")
    other_headers = login_as(client, "other@test.edu", "OtherPass!123")

    pdf_bytes = make_test_pdf("Approved Circular For Signing")
    created = client.post(
        "/api/circulars",
        headers=faculty_headers,
        data={
            "title": "Signed Exam Circular",
            "department_id": str(env_ctx["dept_id"]),
            "category": "Examinations",
            "issue_date": date.today().isoformat(),
            "submit_for_approval": "true",
        },
        files={"file": ("signed.pdf", pdf_bytes, "application/pdf")},
    )
    cid = created.json()["id"]
    assert client.post(f"/api/circulars/{cid}/approve", headers=admin_headers).status_code == 200

    # Another faculty member cannot sign someone else's circular.
    blocked = client.post(f"/api/circulars/{cid}/sign", headers=other_headers)
    assert blocked.status_code == 403

    # Authorised owning faculty CAN sign with RSA-PSS + SHA-256.
    signed = client.post(f"/api/circulars/{cid}/sign", headers=faculty_headers)
    assert signed.status_code == 200, signed.text
    assert signed.json()["is_signed"] is True
    assert signed.json()["signature_algorithm"] == "RSA-PSS-3072-SHA256"

    # Untrusted / unknown public key must NOT verify the signature.
    rogue_key = generate_rsa_keypair(env_ctx["settings"].keys_dir, is_development_key=True)
    with env_ctx["session_factory"]() as db:
        from app.models import Circular

        circular = db.get(Circular, cid)
        sig_b64 = circular.signatures[0].signature_b64
        trusted_pub = circular.signatures[0].signing_key.public_key_pem

    assert verify_bytes_rsa_pss(pdf_bytes, sig_b64, trusted_pub) is True
    assert verify_bytes_rsa_pss(pdf_bytes, sig_b64, rogue_key["public_key_pem"]) is False


def test_untrusted_signing_key_is_rejected_during_verification(env_ctx) -> None:
    client = env_ctx["client"]
    admin_headers = login_as(client, "admin@test.edu", "AdminPass!123")
    faculty_headers = login_as(client, "faculty@test.edu", "FacultyPass!123")

    pdf_bytes = make_test_pdf("Key Trust Test PDF")
    created = client.post(
        "/api/circulars",
        headers=faculty_headers,
        data={
            "title": "Trust Registry Notice",
            "department_id": str(env_ctx["dept_id"]),
            "category": "Administration",
            "issue_date": date.today().isoformat(),
            "submit_for_approval": "true",
        },
        files={"file": ("trust.pdf", pdf_bytes, "application/pdf")},
    )
    cid = created.json()["id"]
    code = created.json()["circular_code"]
    client.post(f"/api/circulars/{cid}/approve", headers=admin_headers)
    client.post(f"/api/circulars/{cid}/sign", headers=faculty_headers)
    client.post(f"/api/circulars/{cid}/publish", headers=faculty_headers)

    # Admin marks signing key untrusted.
    keys = client.get("/api/keys", headers=admin_headers).json()
    assert len(keys) >= 1
    assert (
        client.patch(
            f"/api/keys/{keys[0]['id']}",
            headers=admin_headers,
            json={"is_trusted": False},
        ).status_code
        == 200
    )

    # Confirm the removed dedicated /api/verify/pdf endpoint returns 404.
    assert (
        client.post(
            "/api/verify/pdf",
            data={"circular_code": code},
            files={"file": ("trust.pdf", pdf_bytes, "application/pdf")},
        ).status_code
        == 404
    )

    # Through the unified document verification engine, an untrusted key must NOT verify as VERIFIED OFFICIAL.
    from app.db.migrations import seed_anna_university
    import time

    with env_ctx["session_factory"]() as db:
        uni_id = seed_anna_university(db).id

    up = client.post(
        "/api/documents/verify",
        data={"university_id": str(uni_id)},
        files={"file": ("trust.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 202
    job_code = up.json()["job_code"]
    deadline = time.time() + 10
    while time.time() < deadline:
        j = client.get(f"/api/documents/jobs/{job_code}").json()
        if j["status"] in ("completed", "failed"):
            break
        time.sleep(0.15)
    res = client.get(f"/api/documents/results/{j['verification_code']}").json()
    assert res["status"] != "VERIFIED OFFICIAL"
