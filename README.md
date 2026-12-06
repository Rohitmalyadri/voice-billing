# Voice Billing

Mobile-first, voice-assisted billing for Telugu-speaking small shops. Audio stays in the browser; the server only receives the recognised text.

## Local setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Run `pytest -q`, `ruff check .`, and `ruff format --check .` before release.

## Deployment

Set `DATABASE_URL` to the Neon Postgres connection string provisioned through Vercel, plus strong `SECRET_KEY` and `APP_PIN` values. The app is configured as a Python Vercel Function in `vercel.json`.
