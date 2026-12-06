# AutoBay

Smart Garage & Automotive Service Management Platform.

AutoBay digitises the full automotive service lifecycle — customer onboarding, vehicle reception, diagnostics, quotations, repairs, parts procurement, invoicing, payments (including M-Pesa) and vehicle collection — for garage staff and vehicle owners.

## Current status

**Phase 0 — Discovery and documentation (complete, pending approval)**

The first deliverable is the Business Requirements and System Design document:

[`docs/AutoBay_Business_Requirements_and_System_Design.docx`](docs/AutoBay_Business_Requirements_and_System_Design.docx)

Application module implementation will begin only after this document is reviewed and approved.

## Planned stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3, FastAPI, SQLAlchemy, Pydantic, Alembic, JWT + RBAC |
| Frontend | Vue.js 3, TypeScript, Vite, Pinia, Vue Router, Tailwind CSS |
| Database | SQLite (local/dev) → PostgreSQL (production) |
| Payments | Safaricom Daraja (M-Pesa STK Push) |
| Notifications | Email first, provider abstraction for SMS/WhatsApp later |
| Hosting | Host Africa (HCode managed Python or Linux VPS) |

## Repository structure

```text
AutoBay/
├── backend/           # FastAPI application (Phase 1+)
├── frontend/          # Vue 3 application (Phase 1+)
├── docs/              # Business and technical documentation
├── infrastructure/    # Deployment and hosting artefacts
├── scripts/           # Utility and generator scripts
├── tests/             # Cross-cutting / integration tests
├── .env.example       # Environment variable template
├── .gitignore
└── README.md
```

## Documentation

- Business Requirements & System Design: `docs/AutoBay_Business_Requirements_and_System_Design.docx`
- Regenerate the BRD (maintainers): `python3 scripts/generate_brd.py`

## Getting started (after Phase 0 approval)

Phase 1 will establish authentication, RBAC, customer/vehicle management and the base UI. Setup instructions for running the API and frontend will be added with that work.

## Security

Never commit `.env`, credentials, private keys or customer data. Use `.env.example` as the template for required configuration keys.

## License

Proprietary — all rights reserved unless otherwise stated.
