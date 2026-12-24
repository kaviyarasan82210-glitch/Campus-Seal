# CampusSeal — Production Deployment & GitHub Guide

> **Important Hosting Distinction:** GitHub is a **source-code repository** (not a Python/SQLite backend host). GitHub Pages can only host static frontend files — it cannot run FastAPI, RSA signing, file uploads, or SQLite/PostgreSQL.

## 1. Recommended Production Architecture

- **Frontend (`frontend/dist`):** Static host (Vercel, Netlify, Cloudflare Pages, or Nginx).
- **Backend (`backend/app/main.py`):** Container or Python app host (Render, Railway, Fly.io, Azure App Service, or Ubuntu VM with systemd + Nginx + HTTPS).
- **Database:** Managed PostgreSQL (`DATABASE_URL=postgresql://...`) or persistent volume SQLite (single-instance prototype).
- **File & Key Storage:** Persistent private volume outside the web root — or an HSM / cloud KMS for production RSA private keys.

## 2. Production Environment Variables (`.env`)

Copy `.env.example` to `.env` on the server (never commit `.env`!):

```env
APP_ENV=production
DEBUG=false
SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_urlsafe(48))">
COOKIE_SECURE=true
CORS_ORIGINS=https://your-frontend-domain.edu
FRONTEND_BASE_URL=https://your-frontend-domain.edu
DATABASE_URL=sqlite:///../database/campusseal.db
MAX_UPLOAD_SIZE_MB=10
```

> `app/core/config.py` enforces a startup check that refuses to boot when `APP_ENV=production` with an empty or placeholder `SECRET_KEY`.

## 3. Production Startup Commands

```bash
# Backend (inside backend/ with venv active)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1

# Frontend build (inside frontend/)
npm ci
npm run build
# Serve frontend/dist via Nginx/CDN with /api proxied to the FastAPI backend
```

## 4. Database Migrations, Backup & Recovery

- **Migrations:** Run idempotently on backend startup via `app.db.migrations.run_migrations()`.
- **Backup (SQLite):**
  ```powershell
  Copy-Item database\campusseal.db "database\campusseal.backup.$(Get-Date -Format yyyyMMdd).db"
  ```
- **Rollback:** Stop Uvicorn, restore the previous `.db` backup file, and restart the service.

## 5. GitHub Publishing (Run After Installing Git)

```powershell
# 1. Install Git (if not installed)
winget install --id Git.Git --exact --source winget --accept-source-agreements --accept-package-agreements

# 2. Initialize & verify NO secrets are staged
cd c:\Users\acer\ANTIGRAVITY\CampusSeal
git init
git status   # Confirm .env, keys/*.pem, uploads/*, and database/*.db are NOT listed!

# 3. Commit
git add .
git commit -m "Complete CampusSeal platform (QR verification removed)"

# 4. Push to a new private GitHub repository named CampusSeal
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/CampusSeal.git
git push -u origin main
```
