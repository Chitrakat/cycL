from __future__ import annotations

import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"

sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402
from app.db.database import ensure_db_initialized  # noqa: E402

ensure_db_initialized()


__all__ = ["app"]
