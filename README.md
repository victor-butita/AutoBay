# AutoBay

Smart Garage & Automotive Service Management Platform.

AutoBay digitises automotive service operations for garage staff and vehicle owners — from customer/vehicle registry through reception, quotations, repairs, and (upcoming) parts, invoicing and M-Pesa payments.

## Status

**Phase 1–5 runnable locally**

Completed:

- FastAPI backend with JWT auth, refresh tokens and RBAC
- SQLite persistence via SQLAlchemy + Alembic (MariaDB later)
- Customer CRM and vehicle registry
- Vehicle reception → job cards → status machine → workshop board
- Versioned quotations with staff send + customer digital approve/reject
- Customer portal (jobs, quotations, appointments, invoices)
- Console email notifier when quotations are sent
- Parts catalogue, stock ledger, suppliers, PO → GRN receiving
- Reserve and issue parts against job cards
- Invoices from approved quotations, cash/bank POS, M-Pesa STK (mock locally; Daraja when configured)
- Verified payment required before invoice closes (STK initiate ≠ paid)
- Bright gold / near-gold Vue admin + portal UI
- Seeded owner, advisor, customer accounts and sample stock
- Host Africa deployment notes

Still pending: analytics (Phase 6), production hardening (Phase 7).

## Stack

| Layer | Choice |
| --- | --- |
| Backend | Python 3, FastAPI, SQLAlchemy, Alembic, Pydantic, JWT + RBAC |
| Frontend | Vue 3, TypeScript, Vite, Pinia, Vue Router, Tailwind CSS |
| Database | **SQLite now** → MariaDB later |
| Hosting | **Host Africa** (HCode or Linux VPS) |

## Quick start

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # or use backend/.env for local defaults
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: [http://127.0.0.1:5173](http://127.0.0.1:5173)

Vite proxies `/api` to the backend.

### Default logins

| Email | Password | Role |
| --- | --- | --- |
| `owner@autobay.co.ke` | `ChangeMe123!` | Garage Owner (admin) |
| `advisor@autobay.co.ke` | `ChangeMe123!` | Service Advisor (admin) |
| `jane@example.com` | `ChangeMe123!` | Customer portal |

Change these before any production deploy on Host Africa.

### Quotation → portal approval flow

1. Staff opens a job card → **New quotation** → add labour/parts lines → **Save draft**
2. **Send for approval** (moves job to `AWAITING_CUSTOMER_APPROVAL`, logs email to console)
3. Customer signs in as Jane → opens the job → approves the quotation
4. Job moves to `APPROVED`

## Repository layout

```text
AutoBay/
├── backend/           # FastAPI API
├── frontend/          # Vue 3 admin + customer portal
├── docs/              # BRD and design documents
├── infrastructure/    # Host Africa notes
├── scripts/           # Generators and utilities
└── tests/             # Reserved for cross-cutting tests
```

## Documentation

- Business Requirements & System Design: `docs/AutoBay_Business_Requirements_and_System_Design.docx`
- Host Africa notes: `infrastructure/host-africa.md`

## Security

Never commit `.env`, credentials, private keys or customer data. Use `.env.example` as the configuration template.

## License

Proprietary — all rights reserved unless otherwise stated.
