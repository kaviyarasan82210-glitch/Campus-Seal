"""Circular lifecycle and permission tests (Cases 3, 4, 12, 13)."""

from datetime import date

from tests.conftest import login_as, make_test_pdf


def _create_circular(client, headers, dept_id: int, submit: bool = False):
    pdf_bytes = make_test_pdf("Exam circular content")
    return client.post(
        "/api/circulars",
        headers=headers,
        data={
            "title": "Midterm Exam Notice",
            "department_id": str(dept_id),
            "category": "Examinations",
            "description": "Important timetable",
            "issue_date": date.today().isoformat(),
            "submit_for_approval": str(submit).lower(),
        },
        files={"file": ("midterm.pdf", pdf_bytes, "application/pdf")},
    )


def test_faculty_can_create_circular_and_unapproved_cannot_publish(env_ctx) -> None:
    client = env_ctx["client"]
    faculty_headers = login_as(client, "faculty@test.edu", "FacultyPass!123")

    created = _create_circular(client, faculty_headers, env_ctx["dept_id"], submit=True)
    assert created.status_code == 201, created.text
    cid = created.json()["id"]
    assert created.json()["status"] == "pending_approval"

    # Unapproved circular must NOT be signable or publishable.
    assert client.post(f"/api/circulars/{cid}/sign", headers=faculty_headers).status_code == 400
    assert client.post(f"/api/circulars/{cid}/publish", headers=faculty_headers).status_code == 400


def test_student_cannot_revoke_and_audit_logs_record_actions(env_ctx) -> None:
    client = env_ctx["client"]
    admin_headers = login_as(client, "admin@test.edu", "AdminPass!123")
    faculty_headers = login_as(client, "faculty@test.edu", "FacultyPass!123")
    student_headers = login_as(client, "student@test.edu", "StudentPass!123")

    created = _create_circular(client, faculty_headers, env_ctx["dept_id"], submit=True)
    cid = created.json()["id"]

    assert client.post(f"/api/circulars/{cid}/approve", headers=admin_headers).status_code == 200
    assert client.post(f"/api/circulars/{cid}/sign", headers=faculty_headers).status_code == 200
    assert client.post(f"/api/circulars/{cid}/publish", headers=faculty_headers).status_code == 200

    # Student cannot revoke a circular.
    revoke_attempt = client.post(
        f"/api/circulars/{cid}/revoke",
        headers=student_headers,
        json={"reason": "Unauthorized attempt"},
    )
    assert revoke_attempt.status_code == 403

    # Audit logs must contain key lifecycle actions.
    logs_resp = client.get("/api/audit-logs", headers=admin_headers)
    assert logs_resp.status_code == 200
    actions = {entry["action"] for entry in logs_resp.json()}
    assert "circular.create" in actions
    assert "circular.approve" in actions
    assert "circular.sign" in actions
    assert "circular.publish" in actions
