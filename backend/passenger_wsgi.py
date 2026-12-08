"""Phusion Passenger entrypoint for HostAfrica (FastAPI)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Prefer the project venv when Passenger starts with a different interpreter.
venv_site = ROOT / ".venv" / "lib"
if venv_site.exists():
    for site in sorted(venv_site.glob("python*/site-packages")):
        site_str = str(site)
        if site_str not in sys.path:
            sys.path.insert(0, site_str)

try:
    from a2wsgi import ASGIMiddleware
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "a2wsgi is missing. Activate backend/.venv and run: "
        "python -m pip install a2wsgi==1.10.10"
    ) from exc

from app.main import app as asgi_app

application = ASGIMiddleware(asgi_app)
