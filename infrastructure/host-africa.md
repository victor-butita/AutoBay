# Host Africa production runbook (Phase 7)

AutoBay targets Host Africa hosting with HTTPS, hardened API settings, and backups.

## Recommended options

1. **HCode managed Python hosting** (preferred for speed)
   - Native FastAPI support
   - Managed MariaDB/PostgreSQL
   - Custom domain + SSL
   - Daily managed backups when available

2. **Linux VPS (Kenya)**
   - Ubuntu LTS
   - Nginx reverse proxy + Let’s Encrypt
   - systemd service for Uvicorn
   - Serve Vue `frontend/dist` as static files

## Production environment checklist

Copy `.env.example` → `backend/.env` and set:

| Variable | Production value |
| --- | --- |
| `APP_ENV` | `production` |
| `APP_DEBUG` | `false` |
| `SECRET_KEY` | long random unique secret (32+ chars) |
| `DATABASE_URL` | MariaDB/MySQL URL (not SQLite) |
| `CORS_ORIGINS` | `https://your.domain` |
| `TRUSTED_HOSTS` | `your.domain,www.your.domain` |
| `ENABLE_API_DOCS` | `false` |
| `SEED_DEMO_DATA` | `false` |
| `MPESA_*` | live Daraja credentials + HTTPS callback |
| `APP_URL` / `API_URL` | public HTTPS URLs |

Startup **refuses to boot** in production if:

- `APP_DEBUG=true`
- weak/default `SECRET_KEY`
- SQLite without `ALLOW_SQLITE_IN_PROD=true`

Demo accounts (`ChangeMe123!`) are **never** seeded when `APP_ENV=production`.

## VPS deploy steps

```bash
sudo mkdir -p /var/www/autobay /var/backups/autobay
sudo chown -R $USER:www-data /var/www/autobay
git clone git@github.com:victor-butita/AutoBay.git /var/www/autobay
cd /var/www/autobay/backend

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pymysql
cp ../.env.example .env
# edit .env for production values

alembic upgrade head
python -m app.seed   # roles/permissions only in production
python ../scripts/create_owner.py \
  --email owner@yourgarage.co.ke \
  --password 'ChooseAStrongPassword!' \
  --full-name 'Garage Owner'

uvicorn app.main:app --host 127.0.0.1 --port 8000   # smoke test, then Ctrl+C

cd ../frontend
npm ci
npm run build
sudo mkdir -p /var/www/autobay/frontend
# dist already under frontend/dist

sudo cp ../infrastructure/autobay.service /etc/systemd/system/autobay.service
sudo cp ../infrastructure/nginx.conf /etc/nginx/sites-available/autobay
# edit server_name + root paths if needed
sudo ln -sf /etc/nginx/sites-available/autobay /etc/nginx/sites-enabled/autobay
sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable --now autobay
sudo systemctl reload nginx

sudo certbot --nginx -d your.domain -d www.your.domain
```

Health checks:

- `https://your.domain/health` → liveness
- `https://your.domain/ready` → database readiness
- Login against `/api/v1/auth/login`

## Backups

- **MariaDB (preferred):** `mysqldump` nightly to `/var/backups/autobay` and copy off-box
- **SQLite emergency only:** `infrastructure/backup-sqlite.sh` via cron

Example cron:

```cron
15 2 * * * root /var/www/autobay/infrastructure/backup-sqlite.sh
```

Restore-test at least once before go-live.

## Security verification

1. Hit `/docs` in production — should be disabled
2. Confirm response headers include `X-Content-Type-Options`, `X-Frame-Options`
3. Confirm failed logins eventually return `429` after burst attempts
4. Confirm M-Pesa callback URL is HTTPS and reachable from Safaricom
5. Confirm no `ChangeMe123!` demo users exist in production DB

## Docker (optional)

```bash
cd infrastructure
docker compose up --build -d
```

Still put Nginx/TLS in front for public HTTPS.

## Rollback

1. `sudo systemctl stop autobay`
2. Check out previous git tag/commit
3. Restore DB backup if schema/data changed
4. `alembic upgrade head` (or downgrade if needed)
5. Rebuild frontend if UI changed
6. `sudo systemctl start autobay`
