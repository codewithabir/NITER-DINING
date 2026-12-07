# NITER DINING — Smart University Dining & Financial Management System

A full-stack, role-based university dining and financial management platform built for the **National Institute of Textile Engineering and Research (NITER)**.

## Architecture & Tech Stack
- **Backend:** Python 3.11+, Django 5.1, Django REST Framework, SimpleJWT (rotation + blacklisting), `qrcode`, `cryptography` (Fernet + SHA-256)
- **Database:** MySQL 8.x (`InnoDB`, `utf8mb4`, `STRICT_TRANS_TABLES`, `DECIMAL` monetary types, unique/check constraints, row locking)
- **Frontend:** React 18, Vite 6, Tailwind CSS, React Router, Axios (silent JWT refresh), Recharts, `html5-qrcode`, `lucide-react`, PWA (`vite-plugin-pwa`)

---

## 1. Local Setup (MySQL + Django + React)

### Step 1: Create MySQL Database
```sql
CREATE DATABASE niter_dining CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Step 2: Configure Backend Environment
```powershell
Copy-Item backend\.env.example backend\.env
# Edit backend\.env with your MySQL credentials (DB_NAME, DB_USER, DB_PASSWORD)
```

### Step 3: Run Migrations & Bootstrap System Data
```powershell
backend\.venv\Scripts\python.exe backend\manage.py migrate
backend\.venv\Scripts\python.exe backend\manage.py bootstrap_niter_dining
```
*(Optional — development sample data only)*:
```powershell
backend\.venv\Scripts\python.exe backend\manage.py seed_demo_data
```

### Step 4: Start Backend & Frontend Servers
```powershell
# Terminal 1 — Django API (http://127.0.0.1:8000)
backend\.venv\Scripts\python.exe backend\manage.py runserver

# Terminal 2 — React + Vite Frontend (http://localhost:5173)
npm --prefix frontend run dev
```

---

## 2. Running the Automated Security & Financial Test Suite
```powershell
$env:DB_ENGINE="sqlite"
backend\.venv\Scripts\python.exe backend\manage.py test apps.core
```
*(Or omit `$env:DB_ENGINE="sqlite"` to run directly against your local MySQL server.)*

The **concurrent QR scan test** (`apps.core.tests_concurrency`) fires 8 simultaneous scans of one token from separate threads and asserts exactly one meal is confirmed. It relies on InnoDB row locking, so it is **skipped on SQLite** and only runs against MySQL:
```powershell
backend\.venv\Scripts\python.exe backend\manage.py test apps.core
```

### Regenerating PWA icons
```powershell
backend\.venv\Scripts\python.exe scripts\generate_pwa_icons.py
```

---

## 3. Production Deployment & Android PWA Scanner Notes
1. **Settings Module:** Set `DJANGO_SETTINGS_MODULE=config.settings.production` and `DEBUG=False` in `.env`.
2. **HTTPS Required:** Android mobile browsers require HTTPS (`https://`) to grant camera access to `html5-qrcode`. Terminate TLS at Nginx / Caddy / Cloudflare and forward `X-Forwarded-Proto: https`.
3. **QR Encryption Key:** Generate a dedicated Fernet key for `QR_ENCRYPTION_KEY`:
   ```powershell
   backend\.venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
4. **Build Frontend:** Run `npm --prefix frontend run build` and serve `frontend/dist/` via Nginx/Caddy with SPA fallback (`try_files $uri /index.html;`) and reverse-proxy `/api/` and `/media/` to Gunicorn/Uvicorn.
5. **Installing the Scanner on Android:** Open `https://your-domain/scanner` in Chrome on Android and tap **Add to Home Screen** to install the NITER DINING PWA.
6. **MySQL Backups:** Schedule `scripts/backup_mysql.ps1` via Windows Task Scheduler (or `mysqldump` cron on Linux).
