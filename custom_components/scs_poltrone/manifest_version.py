"""Read integration version from manifest.json (single source of truth)."""

from __future__ import annotations

import json
from pathlib import Path

_MANIFEST = Path(__file__).parent / "manifest.json"
INTEGRATION_VERSION: str = json.loads(_MANIFEST.read_text(encoding="utf-8"))["version"]
