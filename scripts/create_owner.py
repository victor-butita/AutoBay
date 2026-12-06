#!/usr/bin/env python3
"""Create the first garage owner account (for production bootstrap)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.role import Role  # noqa: E402
from app.models.user import User  # noqa: E402
from app.seed import seed_reference_data  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Create AutoBay garage owner")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--full-name", default="Garage Owner")
    parser.add_argument("--phone", default=None)
    args = parser.parse_args()

    if len(args.password) < 10:
        print("Password must be at least 10 characters", file=sys.stderr)
        return 1

    seed_reference_data()
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.email == args.email.lower()))
        if existing:
            print(f"User already exists: {args.email}")
            return 0
        role = db.scalar(select(Role).where(Role.code == "garage_owner"))
        if not role:
            print("garage_owner role missing — run seed first", file=sys.stderr)
            return 1
        user = User(
            email=args.email.lower(),
            phone=args.phone,
            full_name=args.full_name,
            hashed_password=hash_password(args.password),
            is_active=True,
            is_staff=True,
            roles=[role],
        )
        db.add(user)
        db.commit()
        print(f"Created owner {args.email}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
