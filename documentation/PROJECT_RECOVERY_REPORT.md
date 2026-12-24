# Campus Seal — Project Recovery & Audit Report (Phase 1)

**Audit Date:** 2026-12-23  
**Workspace:** `c:\Users\acer\ANTIGRAVITY\CampusSeal\`  
**Primary University:** Anna University, Tamil Nadu, India  
**API Key Requirement:** Zero mandatory API keys (100% local / open-source processing)

---

## 1. Environment & Running Services

| Component | Status | Details |
| :--- | :--- | :--- |
| Operating System | Ready | Windows 11 (`10.0.26300`), x64 |
| Python | Ready | `3.12.10` inside `backend\.venv` |
| Node.js / npm | Ready | Node.js `v26.15.1`, npm `11.21.3` |
| LibreOffice (headless) | Ready | `C:\Program Files\LibreOffice\program\soffice.exe` |
| Tesseract OCR | Missing (optional) | Not installed yet — required for OCR on scanned PDFs & camera photos (`winget install --id UB-Mannheim.TesseractOCR --exact --source winget`) |
| Git | Missing (optional) | Only needed for Git/GitHub publishing |
| Local `.env` | Ready | Present (gitignored; contains generated `SECRET_KEY`, zero external API keys) |
| Background servers | Stopped | Previous `uvicorn` and `vite` tasks were stopped on server restart |

---

## 2. Database & Sample Data Audit

- **Database file:** `database/campusseal.db` (exists and intact — **preserved**, NOT deleted)
- **Current tables (8 v1 tables):**
  - `audit_logs` (15 rows), `circulars` (3 rows), `departments` (4 rows), `digital_signatures` (2 rows), `revoked_circulars` (1 row), `signing_keys` (1 row), `users` (4 rows), `verification_logs` (8 rows)
- **Missing tables (not yet migrated):**
  - `universities`, `official_sources`, `university_references`, `documents`, `document_metadata`, `extracted_information`, `verification_jobs`, `verification_results`, `verification_evidence`, `signature_results`, `verification_reports`, `admin_reviews`, `schema_migrations`
- **Sample data (`sample_data/`):** 5 circular PDFs/text files, 1 QR PNG, and `DEMO_ACCOUNTS.md` — intact.
- **Signing keys (`keys/`):** 1 dev RSA-3072 private key (gitignored) — intact.

---

## 3. Codebase & Dependency Audit

### Frontend (`frontend/`)
- **Dependencies:** All installed cleanly (`react 19.3.1`, `vite 6.4.6`, `tailwindcss 4.3.5`, `chart.js 4.6.3`, `react-chartjs-2 6.0.2`, `html5-qrcode 2.3.9`, `axios 1.23.0`, `lucide-react 0.475.0`, `react-router-dom 7.18.8`, `vitest 3.2.7`).
- **TypeScript check (`npx tsc --noEmit`):** 0 errors.
- **Existing v2 pages created but NOT wired in `App.tsx`:**
  - `RegisterPage.tsx`, `UploadDocumentPage.tsx`, `ProcessingPage.tsx`, `VerificationResultPage.tsx`, `VerificationHistoryPage.tsx`, `UserDashboard.tsx`, `AdminSourcesPage.tsx`, `AdminReviewsPage.tsx`, `AdminUsersPage.tsx`, `AdminAnalyticsPage.tsx`, `SettingsPage.tsx`
- **Defect found:** `Layout.tsx` and `LandingPage.tsx` already link to `/upload`, `/register`, `/dashboard`, `/history`, `/admin/sources`, `/admin/reviews`, `/admin/users`, `/admin/analytics`, and `/settings`, **but `App.tsx` still only has the v1 routes**, causing those links to redirect back to `/`.

### Backend (`backend/`)
- **Core v1 packages installed:** `fastapi`, `uvicorn`, `SQLAlchemy`, `cryptography`, `pwdlib[argon2]`, `PyJWT`, `pymupdf`, `qrcode`, `pillow`, `pytest`, `httpx`.
- **Missing v2 packages (previous `task-341` failed with hash mismatch during download of `opencv-python-headless`):**
  - `pypdf`, `reportlab`, `python-docx`, `python-pptx`, `openpyxl`, `odfpy`, `striprtf`, `opencv-python-headless`, `pytesseract`, `requests`, `beautifulsoup4`.
- **Backend files already created for v2:**
  - `models/verification.py`, `db/migrations.py`, `core/ssrf.py`, `core/rate_limit.py`, `services/malware_scan.py`, `services/ocr_service.py`, `services/extractors.py`, `services/source_checker.py`, `services/authenticity_engine.py`, `services/report_generator.py`, `api/routes/documents.py`, `api/routes/platform.py`, `api/routes/auth.py` (with `/register`), `main.py` (updated to v2).

---

## 4. Phase Status Snapshot

| Phase | Status | Notes |
| :--- | :--- | :--- |
| Phase 1 – Recovery & Audit | **Complete** | This report documents exact disk/env/DB state |
| Phase 2 – Env & Dependency Validation | **In Progress** | Install the 11 missing Python packages cleanly |
| Phase 3 – Backend & Database Completion | **Partially Complete** | Code exists; needs migration run + enhancements |
| Phase 4 – Document Intelligence & Engine | **Partially Complete** | Needs encrypted PDF check, Anna Univ register number validation, cross-doc checks, and 6 transparent statuses |
| Phase 5 – Frontend & UX | **Partially Complete** | Pages exist; `App.tsx`, `LoginPage.tsx`, and status labels must be wired/aligned |
| Phase 6 – Security, Testing & QA | **Pending** | v1 tests pass (12); v2 end-to-end tests need to be written and executed |
| Phase 7 – Final Integration & Delivery | **Pending** | Docs, guides, live server verification, and final completion report |

---

## 5. Exact Next Safe Action

1. **Phase 2:** Install the 10 lightweight Python packages first (fast), then install `opencv-python-headless` (with fallback to Pillow/PyMuPDF-only if the wheel download stalls) so the backend starts reliably.
2. **Phase 3–4:** Run idempotent SQLite migrations (preserving all v1 tables & rows), align the verification engine with the 6 statuses (`Verified`, `Partially Verified`, `Suspicious`, `Verification Failed`, `Pending Manual Review`, `Unable to Verify`), add encrypted PDF detection, Anna University register number & grade/mark consistency checks, and cross-document consistency checking.
3. **Phase 5:** Wire every page cleanly in `App.tsx`, add `/register` link in `LoginPage.tsx`, align UI badges/charts with the 6 statuses, and check mobile responsiveness.
4. **Phase 6–7:** Write comprehensive automated tests covering all new v2 flows (multi-format upload, corrupted/encrypted/unsupported files, Anna Univ checks, disputes/manual review, PDF reports, RBAC, security), run full tests, restart both live servers, verify end-to-end, and update all documentation.
