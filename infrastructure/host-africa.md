# Host Africa deployment notes

AutoBay targets Host Africa hosting.

## Recommended options

1. **HCode managed Python hosting** (preferred for speed)
   - Native FastAPI support
   - Managed PostgreSQL/MariaDB-compatible planning later; current app uses SQLite locally
   - Custom domain + SSL
   - Background workers for future email/reminder jobs

2. **Linux VPS (Kenya)**
   - Ubuntu LTS
   - Nginx reverse proxy + Let’s Encrypt
   - systemd service for `uvicorn app.main:app`
   - Serve Vue `frontend/dist` as static files

## Phase 1 database policy

- Development and first internal deploys: **SQLite**
- Later migration: **MariaDB** via SQLAlchemy `DATABASE_URL` change and Alembic migrations
- Do not encode SQLite-only behaviour into business services

## Suggested VPS process sketch

```bash
git clone git@github.com:victor-butita/AutoBay.git
cd AutoBay/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # set SECRET_KEY and production values
alembic upgrade head
python -m app.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000

cd ../frontend
npm ci
npm run build
# point Nginx root to frontend/dist and proxy /api to uvicorn
```
