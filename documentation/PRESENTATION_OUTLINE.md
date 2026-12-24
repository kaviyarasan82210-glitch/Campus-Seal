# CampusSeal — 7-Slide Project Presentation Outline

## Slide 1 — Title & Vision
- **Title:** CampusSeal — Academic Circular Authenticity and Digital Tampering Detection System
- **Domain:** Cybersecurity & Full-Stack Web Engineering
- **Tagline:** *Stop fake notices, altered exam schedules, and forged fee circulars with real RSA-3072 cryptography.*

## Slide 2 — The Real-World Problem
- PDF circulars are routinely forwarded across WhatsApp, email, and student groups.
- Anyone can edit a date, fee amount, or hall-ticket instruction in seconds.
- Students cannot tell an authentic official circular from a forged or revoked notice by looking at a screenshot or filename.

## Slide 3 — Solution & Architecture
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, Chart.js, `html5-qrcode`.
- **Backend:** FastAPI, SQLAlchemy, SQLite (8 normalized tables), Argon2id password hashing, HttpOnly JWT cookies.
- **Cryptography:** Server-side **RSA 3072-bit** key pairs, **RSA-PSS** digital signatures, **SHA-256** digest verification, detached signature registry.
- **Verification Flow:** PDF upload **or** QR code link → mathematical public-key verification → instant color-coded verdict.

## Slide 4 — Cryptography Deep Dive (Plain English)
- Diagram: `PDF Bytes → SHA-256 Digest → RSA-PSS Sign (Private Key on Server)` → stored signature + trusted public key ID.
- Verification: `Uploaded PDF → RSA-PSS Verify (Trusted Public Key)` → **1-bit change causes immediate `TAMPERED` failure.**
- Why private keys stay out of QR codes and the frontend (QR encodes only the verification URL).

## Slide 5 — Role-Based Workflows & Security
- **Admin:** User/faculty management, departments, publishing permissions, circular approvals & revocations, trusted key registry, audit logs, Chart.js analytics.
- **Faculty:** Upload PDF circular → submit for approval → sign with personal RSA-3072 key → publish & generate QR.
- **Student:** Browse/search/filter official notices, download PDF, scan QR or upload PDF to verify.
- **Controls:** Argon2id hashing, server-side RBAC, PDF magic-byte + PyMuPDF parsing checks, UUID file storage, immutable published versions, security audit logs.

## Slide 6 — Live Demonstration & Verification Results
- Show 4 live outcomes using `sample_data/`:
  - `CS-2026-0001_authentic_exam_schedule.pdf` → **`AUTHENTIC`** (Green)
  - `CS-2026-0001_tampered_exam_schedule.pdf` → **`TAMPERED`** (Red)
  - `CS-2026-0002_revoked_fee_notice.pdf` → **`REVOKED`** (Amber)
  - `invalid_not_a_pdf.txt` → **`INVALID DOCUMENT`** (Red)
- Show QR scan with `CS-2026-0001_qr.png` and Admin Chart.js verification breakdown.

## Slide 7 — Testing, Limitations & Future Roadmap
- **Automated Testing:** 12/12 backend `pytest` security & crypto tests passed + frontend TypeScript build & Vitest smoke test passed.
- **Honest Prototype Scope:** Development RSA keys stored in `keys/` (production upgrade: HSM / cloud KMS, email verification, automated PDF-embedded PKCS#7 signatures, PostgreSQL deployment).
- **Conclusion:** CampusSeal delivers a real, auditable, beginner-friendly trust layer for university communications.
