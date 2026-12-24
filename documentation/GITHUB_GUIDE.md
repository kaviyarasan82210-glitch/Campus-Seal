# GitHub Publishing Instructions for CampusSeal

## 1. Install Git (if not installed)

```powershell
winget install --id Git.Git --exact --source winget --accept-source-agreements --accept-package-agreements
```

Restart PowerShell and verify:

```powershell
git --version
```

## 2. Pre-Push Security Checklist (CRITICAL)

Before pushing to GitHub, confirm **none** of these sensitive runtime files are staged:

- `.env` (contains `SECRET_KEY`)
- `keys/*.pem` (contains RSA private signing keys)
- `uploads/*.pdf` (runtime uploaded files)
- `database/*.db` (local database)

All four are already listed inside `.gitignore`.

## 3. Initialize & Commit Locally

```powershell
cd c:\Users\acer\ANTIGRAVITY\CampusSeal
git init
git status        # Double-check .env, keys/, uploads/, and *.db do NOT appear!
git add .
git commit -m "Initial commit: CampusSeal RSA-PSS circular verification system"
```

## 4. Push to a New GitHub Repository

1. Create a new empty repository on https://github.com named **`CampusSeal`** (do NOT check "Add README" or ".gitignore").
2. Run in PowerShell (replace `<USERNAME>` with your GitHub username):

```powershell
git branch -M main
git remote add origin https://github.com/<USERNAME>/CampusSeal.git
git push -u origin main
```

3. If you ever accidentally commit a secret or `.pem` key, **rotate it immediately** (generate a brand-new `SECRET_KEY` and RSA key pair) — deleting the file in a new commit does not erase it from Git history.
