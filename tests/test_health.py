"""Initial backend smoke & security helper tests."""

from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

# Ensure `backend/` is importable when pytest runs from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password, verify_password  # noqa: E402
from app.main import app  # noqa: E402
from app.services.storage import (  # noqa: E402
    FileValidationError,
    save_pdf_safely,
    validate_pdf_upload,
)


def test_health_endpoint_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "CampusSeal"
    assert payload["database"] == "connected"
    assert "timestamp" in payload
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"


def test_password_hashing_round_trip() -> None:
    hashed = hash_password("StrongTestPass!2026")
    assert hashed != "StrongTestPass!2026"
    assert verify_password("StrongTestPass!2026", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_pdf_validation_accepts_valid_pdf_and_rejects_bad_files(tmp_path: Path) -> None:
    from tests.conftest import make_test_pdf

    valid_pdf = make_test_pdf("Valid test PDF")
    saved = save_pdf_safely(
        valid_pdf,
        tmp_path,
        filename="circular.pdf",
        content_type="application/pdf",
        max_size_bytes=1024 * 1024,
    )
    assert saved.exists()
    assert saved.suffix == ".pdf"
    assert saved.parent == tmp_path.resolve()

    with pytest.raises(FileValidationError):
        validate_pdf_upload("notes.txt", "text/plain", b"hello", 1024)

    with pytest.raises(FileValidationError):
        validate_pdf_upload("fake.pdf", "application/pdf", b"NOT_A_PDF", 1024)

    with pytest.raises(FileValidationError):
        validate_pdf_upload("corrupt.pdf", "application/pdf", b"%PDF-1.7\nnot real", 1024)

    with pytest.raises(FileValidationError):
        validate_pdf_upload("big.pdf", "application/pdf", valid_pdf, 5)
