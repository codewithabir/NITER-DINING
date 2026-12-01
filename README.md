# NITER DINING

Smart University Dining & Financial Management System.

## Stack
- Frontend: React + Vite + Tailwind CSS
- Backend: Django + Django REST Framework + SimpleJWT
- Database: MySQL (SQLite fallback for local dev)

## Backend setup
```bash
cd backend
python -m pip install -r requirements.txt
cp .env.example .env   # edit DB credentials; use DB_ENGINE=sqlite3 for local dev
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Default demo accounts:
- superadmin / admin12345
- manager / manager12345
- accountant / accountant12345
- mealmanager / mealmanager12345
- S2023001 / student12345 (and other seeded students)

## Frontend setup
```bash
cd frontend
npm install
npm run dev
```
Frontend runs on http://localhost:5173 and proxies /api to the backend.

## Production notes
- Set DB_ENGINE=mysql and configure DB_* env vars.
- Use HTTPS (camera access for the scanner requires a secure context).
- Set DJANGO_DEBUG=0, ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS.
- Serve frontend build (`npm run build`) via a static host or Django.
EOF