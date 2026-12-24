"""Safe PDF validation and UUID-based file storage utilities."""

from pathlib import Path
from uuid import uuid4

import pymupdf

PDF_MAGIC_BYTES = b"%PDF-"
ALLOWED_PDF_EXTENSIONS = frozenset({".pdf"})
ALLOWED_PDF_MIME_TYPES = frozenset({"application/pdf", "application/x-pdf"})


class FileValidationError(ValueError):
    """Raised when an uploaded file fails PDF safety checks."""


def validate_pdf_bytes_integrity(content: bytes, max_size_bytes: int) -> int:
    """Validate raw bytes are a non-empty, parseable PDF within size limits.

    Returns the page count on success.
    """
    if len(content) == 0:
        raise FileValidationError("Uploaded PDF file is empty.")

    if len(content) > max_size_bytes:
        limit_mb = max_size_bytes / (1024 * 1024)
        raise FileValidationError(
            f"PDF file exceeds the maximum allowed size of {limit_mb:.1f} MB."
        )

    if not content.startswith(PDF_MAGIC_BYTES):
        raise FileValidationError("File content is not a valid PDF document.")

    try:
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            page_count = len(doc)
            if page_count < 1:
                raise FileValidationError("Uploaded PDF contains no pages.")
            return page_count
    except FileValidationError:
        raise
    except Exception as exc:
        raise FileValidationError("File could not be parsed as a valid PDF.") from exc


def validate_pdf_upload(
    filename: str | None,
    content_type: str | None,
    content: bytes,
    max_size_bytes: int,
) -> int:
    """Validate uploaded circular file extension, MIME type, size, and PDF structure."""
    if not filename:
        raise FileValidationError("A filename is required.")

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_PDF_EXTENSIONS:
        raise FileValidationError("Only PDF (.pdf) files are allowed.")

    normalized_mime = (content_type or "").split(";", 1)[0].strip().lower()
    if normalized_mime and normalized_mime not in ALLOWED_PDF_MIME_TYPES:
        raise FileValidationError("Invalid content type. Expected application/pdf.")

    return validate_pdf_bytes_integrity(content, max_size_bytes)


def save_pdf_safely(
    content: bytes,
    upload_dir: Path,
    *,
    filename: str | None,
    content_type: str | None,
    max_size_bytes: int,
) -> Path:
    """Validate and save a PDF under a random UUID filename inside `upload_dir`."""
    validate_pdf_upload(filename, content_type, content, max_size_bytes)

    resolved_root = upload_dir.resolve()
    resolved_root.mkdir(parents=True, exist_ok=True)

    safe_name = f"{uuid4().hex}.pdf"
    target_path = (resolved_root / safe_name).resolve()

    if target_path.parent != resolved_root:
        raise FileValidationError("Unsafe destination file path detected.")

    target_path.write_bytes(content)
    return target_path


def read_pdf_safely(upload_dir: Path, stored_filename: str) -> bytes:
    """Read a stored PDF from `upload_dir` with path-traversal protection."""
    resolved_root = upload_dir.resolve()
    target_path = (resolved_root / stored_filename).resolve()
    if target_path.parent != resolved_root or not target_path.is_file():
        raise FileNotFoundError("Stored circular PDF could not be found.")
    return target_path.read_bytes()
