# Agentix Labs – Full-Stack Company Website

Full-stack company website for **Agentix Labs** (*Powering with AI.*), featuring five public pages, client user authentication (`/register`, `/login`, `/dashboard`), a protected employee/admin portal (`/admin/login`, `/admin/dashboard`), Python Flask + Gunicorn backend, and Supabase / SQLite integration.

## Official Logo

The official **Agentix Labs** logo is stored at `images/agentix-labs-logo.png` and used consistently across all public pages, login/registration screens, employee/admin portals, header, footer, and browser favicon.

## Project Deployment Files

- `wsgi.py` — Production WSGI entrypoint exposing `app` for Gunicorn (`wsgi:app`).
- `Procfile` — Render / PaaS start command: `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`.
- `render.yaml` — Render Web Service blueprint (build command, start command, `/api/health` check, and environment variable definitions).
- `requirements.txt` — Root Python dependency file referencing `backend/requirements.txt` (includes `Flask`, `SQLAlchemy`, `pg8000`, `httpx`, `gunicorn`).
- `runtime.txt` — Pinned Python runtime (`python-3.12.8`) for Render builds.

## Supabase Setup

1. Open **Supabase Dashboard → SQL Editor** and run `backend/supabase_schema.sql` to create/update `profiles`, `contact_enquiries`, `portfolio_projects`, `testimonials`, and `site_branding` with Row Level Security (RLS).
2. In **Supabase Dashboard → Authentication → URL Configuration**:
   - Set **Site URL** to your Render URL (e.g., `https://agentix-labs-website.onrender.com`).
   - Add `https://agentix-labs-website.onrender.com/auth/callback` (and `http://127.0.0.1:5000/auth/callback` for local testing) under **Redirect URLs**.
3. Copy credentials from **Supabase Dashboard → Project Settings → API** and **Database → Connection string (URI)**:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY` *(server-side only — never expose in frontend HTML/JS or commit to Git)*
   - `DATABASE_URL` *(Supabase PostgreSQL URI for admin, portfolio, testimonials, and branding tables)*

## Run Locally on Windows PowerShell

```powershell
cd "c:\Users\Kumma\Downloads\Company Website\backend"
.\.venv\Scripts\Activate.ps1
pip install -r ..\requirements.txt
python app.py
```

Open `http://127.0.0.1:5000/` in your browser:
- Public Pages: `/`, `/about`, `/services`, `/portfolio`, `/contact`
- Client Auth: `/register`, `/login`, `/dashboard`
- Employee / Admin Portal: `/admin/login`, `/admin/dashboard`
- Health & Database Status: `/api/health`

## GitHub & Render Deployment

1. Initialize Git locally, verify `backend\.env` is ignored (`git status`), commit, and push to a GitHub repository.
2. In **Render Dashboard → New → Web Service** (or **New → Blueprint** using `render.yaml`), connect your GitHub repository.
3. Configure environment variables securely in Render:
   - `FLASK_ENV=production`
   - `SECRET_KEY` *(auto-generated or strong random string)*
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `DATABASE_URL`
   - `ADMIN_USERNAME` and a strong `ADMIN_PASSWORD`
4. After Render finishes building, verify `https://<your-app>.onrender.com/api/health`, public pages, `/register`, `/login`, `/contact`, and `/admin/login`.
