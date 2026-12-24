"""Authentication and RBAC security tests (Cases 1 & 2)."""

from tests.conftest import login_as


def test_admin_login_succeeds_and_me_returns_profile(env_ctx) -> None:
    client = env_ctx["client"]
    headers = login_as(client, "admin@test.edu", "AdminPass!123")

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "admin@test.edu"
    assert me.json()["role"] == "admin"

    wrong = client.post(
        "/api/auth/login",
        json={"email": "admin@test.edu", "password": "WrongPassword"},
    )
    assert wrong.status_code == 401


def test_student_cannot_access_admin_endpoints(env_ctx) -> None:
    client = env_ctx["client"]
    student_headers = login_as(client, "student@test.edu", "StudentPass!123")

    assert client.get("/api/users", headers=student_headers).status_code == 403
    assert client.get("/api/dashboard/stats", headers=student_headers).status_code == 403
    assert client.get("/api/audit-logs", headers=student_headers).status_code == 403
    assert client.get("/api/keys", headers=student_headers).status_code == 403
    assert (
        client.post(
            "/api/users",
            headers=student_headers,
            json={
                "full_name": "Evil User",
                "email": "evil@test.edu",
                "password": "StrongPassword!1",
                "role": "admin",
            },
        ).status_code
        == 403
    )
