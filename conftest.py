"""Konfigurasi pytest tingkat repo: pastikan root repo ada di sys.path
agar modul `scripts.*` dan `tests.*` dapat diimpor."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
