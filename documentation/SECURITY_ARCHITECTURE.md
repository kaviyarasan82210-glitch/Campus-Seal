# CampusSeal Security Architecture Plan

This document outlines the security baseline configured during project setup and the planned controls for upcoming features.

## 1. Secrets & Key Management
- Runtime configuration is loaded from environment variables / `.env` via `pydantic-settings` (`backend/app/core/config.py`).
- `.env.example` holds placeholder values only — never real secrets.
- Digital signing keys live outside `frontend/` in the server-only `keys/` directory (excluded via `.gitignore`).
- Private keys must never be printed in logs, API responses, screenshots, or Git commits.

## 2. Password Hashing
- Passwords will be hashed with **Argon2id** via `pwdlib[argon2]` (`backend/app/core/security.py`).
- Plain-text passwords are never stored in SQLite or logged.

## 3. Planned Role-Based Access Control (RBAC)
Roles are defined in `backend/app/core/rbac.py`:
- **Admin:** Manage faculty accounts, rotate signing keys, audit logs, publish/revoke circulars.
- **Faculty:** Upload and sign academic circulars (pending/authorized scope), view issued circulars.
- **Student:** Publicly or authenticated-verify circular authenticity (PDF upload or QR code) and view published circulars.

Backend endpoints must always enforce role checks server-side — hiding a button in React is never enough for security.

## 4. Safe PDF Upload & Storage
Implemented in `backend/app/services/storage.py`:
- Extension allowlist: `.pdf` only.
- Declared MIME type allowlist: `application/pdf`.
- File signature check: must start with `%PDF-` magic bytes.
- Size limit enforced from `MAX_UPLOAD_SIZE_MB` (default: 10 MB).
- Stored using random UUID filenames inside the configured `uploads/` directory with path-traversal protection.

## 5. Planned Digital Signing & Tampering Detection
- Hash each canonical circular PDF with SHA-256.
- Sign the digest server-side using an asymmetric key pair (`cryptography`: Ed25519 or RSA-PSS).
- Embed verification QR code / circular ID into the issued PDF (using `qrcode` + `PyMuPDF`).
- On verification, recompute the file hash and validate the signature against the university's public key and stored record.
