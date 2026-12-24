# CampusSeal Synthetic Demonstration Accounts

> **Important:** These accounts are **synthetic development/demo data** created by `backend/scripts/seed_demo.py`. Do **not** use them in production, and never embed real passwords in frontend source code.

| Role | Name | Email | Password | Can Sign & Publish? |
| :--- | :--- | :--- | :--- | :---: |
| **Admin** | Dr. Meera Nair | `admin@campusseal.edu` | `AdminSeal!2026` | Yes |
| **Faculty (Publisher)** | Prof. Arjun Rao | `faculty@campusseal.edu` | `FacultySeal!2026` | Yes |
| **Faculty (Draft-only)** | Dr. Kavya Menon | `lecturer@campusseal.edu` | `LecturerSeal!2026` | No |
| **Student** | Ananya Sharma | `student@campusseal.edu` | `StudentSeal!2026` | No |

## Sample PDF Files in `sample_data/`

1. **`CS-2026-0001_authentic_exam_schedule.pdf`** → Verifies as **`AUTHENTIC`** / **`Verified`** (green)
2. **`CS-2026-0001_tampered_exam_schedule.pdf`** → Altered exam dates, same circular ID → Verifies as **`TAMPERED`** / **`Verification Failed`** (red)
3. **`CS-2026-0002_revoked_fee_notice.pdf`** → Valid RSA signature, marked revoked → Verifies as **`REVOKED`** / **`Suspicious`** (amber/red)
4. **`CS-2026-0003_pending_workshop_notice.pdf`** → Pending approval workflow sample
5. **`invalid_not_a_pdf.txt`** → Non-PDF test file → Verifies as **`INVALID DOCUMENT`** (red)
