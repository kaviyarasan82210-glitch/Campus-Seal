# CampusSeal

**Verify Before You Trust.**  
*Academic Document Authenticity and Digital Tampering Detection System*

Primary University (Phase 1): **Anna University, Tamil Nadu, India** (extensible architecture for additional universities).  
**Zero Mandatory API Keys:** Operates 100% locally with open-source, CPU-optimized tools.

> **One Unified Verification Workflow:** Both **QR Circular Verification** and the dedicated **PDF Digital Signature Verification** page (`/verify/pdf`) have been permanently removed. All PDF, scanned PDF, Word, Excel, PowerPoint, text, and image uploads go through the single **`/upload`** (*Verify Document*) workflow.

---

## Core Features

- **Multi-Format Document Extraction:** `.pdf` (including encrypted/corrupted detection), `.doc`, `.docx`, `.txt`, `.rtf`, `.odt`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.csv`, `.ods`, `.jpg`, `.jpeg`, `.png`, `.tiff`, `.bmp`.
- **Local Tesseract OCR (`5.4.0`):** Preprocesses images/scanned PDFs with grayscale conversion, noise reduction, contrast normalization, and best-effort OSD rotation correction.
- **Internal Cryptographic Integrity:** SHA-256 fingerprinting and RSA-3072 RSA-PSS signature checks run internally inside the unified verification engine (private keys stay strictly on the server in `keys/`).
- **Anna University Official Source Engine:** Compares documents against 5 verified public `annauniv.edu` portals and 14 seeded reference records (regulations `R2021`–`R2025`, subject codes like `CS3351`/`CS3491`, and 12-digit register number validation).
- **Three Strict Verdicts:**
  - **`VERIFIED OFFICIAL`** (`100% – Verified`) — awarded **only** with authoritative cryptographic proof and zero contradictions.
  - **`NOT VERIFIED`** — awarded when signatures fail, circulars are revoked, or strong contradictions exist.
  - **`UNVERIFIED`** — awarded when evidence is insufficient, OCR text is unreadable, or sources are unavailable.
- **Downloadable Branded PDF Reports:** ReportLab-generated assessment PDFs including OCR status, SHA-256 fingerprint, evidence breakdown, and final verdict.

---

## Windows PowerShell Quick Start

### Terminal 1 — Backend (FastAPI)

```powershell
cd c:\Users\acer\ANTIGRAVITY\CampusSeal\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health Check: http://127.0.0.1:8000/api/health
- System Capabilities: http://127.0.0.1:8000/api/system/status
- Swagger API Docs: http://127.0.0.1:8000/docs

### Terminal 2 — Frontend (React + TypeScript + Vite)

```powershell
cd c:\Users\acer\ANTIGRAVITY\CampusSeal\frontend
npm run dev
```

- Web Portal: http://127.0.0.1:5173/
- Verify a Document: http://127.0.0.1:5173/upload

### Run Automated Tests

```powershell
# Backend (16 pytest tests)
cd c:\Users\acer\ANTIGRAVITY\CampusSeal
.\backend\.venv\Scripts\pytest.exe tests -v

# Frontend (TypeScript build + Vitest)
cd c:\Users\acer\ANTIGRAVITY\CampusSeal\frontend
npm run build
npm test
```

---

## Documentation

- [`documentation/PROJECT_RECOVERY_REPORT.md`](documentation/PROJECT_RECOVERY_REPORT.md) — Recovery audit
- [`documentation/FINAL_COMPLETION_REPORT.md`](documentation/FINAL_COMPLETION_REPORT.md) — Architecture, API, tests & user/admin guides
- [`documentation/DEPLOYMENT.md`](documentation/DEPLOYMENT.md) — Production deployment, backup/recovery & GitHub push commands
- [`documentation/SECURITY_ARCHITECTURE.md`](documentation/SECURITY_ARCHITECTURE.md) — Security baseline
- [`sample_data/DEMO_ACCOUNTS.md`](sample_data/DEMO_ACCOUNTS.md) — Synthetic demo accounts & sample PDFs
