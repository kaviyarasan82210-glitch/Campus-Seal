"""Shared pytest fixtures using isolated temporary SQLite DB, uploads, and keys."""

from pathlib import Path
import sys

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.rbac import UserRole  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Department, User  # noqa: E402


def make_test_pdf(text: str = "Official Test Academic Circular CS-TEST") -> bytes:
    """Create a minimal valid PDF in memory for automated tests."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), text, fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def env_ctx(tmp_path: Path):
    """Provide an isolated app client, DB session factory, and seeded synthetic accounts."""
    db_file = tmp_path / "test.db"
    upload_dir = tmp_path / "uploads"
    keys_dir = tmp_path / "keys"
    upload_dir.mkdir()
    keys_dir.mkdir()

    test_settings = Settings(
        app_env="test",
        secret_key="test-only-random-secret-key-for-automated-suite-123456",
        database_url=f"sqlite:///{db_file.as_posix()}",
        upload_dir=upload_dir,
        keys_dir=keys_dir,
        frontend_base_url="http://127.0.0.1:5173",
        cookie_secure=False,
    )

    test_engine = create_engine(
        test_settings.database_url,
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    with TestingSession() as db:
        dept = Department(name="Examination Cell", code="EXAM")
        db.add(dept)
        db.flush()

        admin = User(
            full_name="Test Admin",
            email="admin@test.edu",
            hashed_password=hash_password("AdminPass!123"),
            role=UserRole.ADMIN,
            department_id=dept.id,
            can_publish=True,
            is_active=True,
        )
        faculty = User(
            full_name="Test Faculty",
            email="faculty@test.edu",
            hashed_password=hash_password("FacultyPass!123"),
            role=UserRole.FACULTY,
            department_id=dept.id,
            can_publish=True,
            is_active=True,
        )
        other_faculty = User(
            full_name="Other Faculty",
            email="other@test.edu",
            hashed_password=hash_password("OtherPass!123"),
            role=UserRole.FACULTY,
            department_id=dept.id,
            can_publish=True,
            is_active=True,
        )
        student = User(
            full_name="Test Student",
            email="student@test.edu",
            hashed_password=hash_password("StudentPass!123"),
            role=UserRole.STUDENT,
            department_id=dept.id,
            can_publish=False,
            is_active=True,
        )
        db.add_all([admin, faculty, other_faculty, student])
        db.commit()
        ids = {
            "dept_id": dept.id,
            "admin_id": admin.id,
            "faculty_id": faculty.id,
            "other_faculty_id": other_faculty.id,
            "student_id": student.id,
        }

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings():
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    from app.core.rate_limit import _buckets

    _buckets.clear()

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "session_factory": TestingSession,
                "settings": test_settings,
                **ids,
            }
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def login_as(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
