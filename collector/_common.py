"""Shared collector helpers: env loading, language detection, salt handling.

These helpers are only exercised during LIVE collection. The --demo path does
not import third-party collector deps, so heavy imports here are done lazily.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

_REPO_ROOT = Path(__file__).resolve().parents[1]


def load_env(env_path: Optional[str] = None) -> dict:
    """Minimal .env loader (no python-dotenv dependency).

    Reads KEY=VALUE lines from .env at the repo root (or a given path) into a
    dict, without mutating os.environ unless the key is absent there. Returns a
    merged view (os.environ wins if already set).
    """
    path = Path(env_path) if env_path else _REPO_ROOT / ".env"
    values: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            values[key.strip()] = val.strip()
    # os.environ takes precedence over file values.
    merged = {**values, **{k: v for k, v in os.environ.items() if k in values or True}}
    return merged


def require_salt(env: dict) -> str:
    """Fetch the author-hash salt or raise a clear error."""
    salt = env.get("AUTHOR_HASH_SALT")
    if not salt:
        raise SystemExit(
            "AUTHOR_HASH_SALT is not set. Add it to .env before collecting real "
            "data (see .env.example). The --demo path does not need it."
        )
    return salt


def detect_language(text: str) -> str:
    """Return an ISO language code for `text`. English-only is processed in v1.

    Uses `langdetect` if installed; otherwise returns 'unknown' so the caller
    counts the item under coverage rather than silently treating it as English.
    """
    try:
        from langdetect import detect  # type: ignore

        try:
            return detect(text)
        except Exception:
            return "unknown"
    except ImportError:
        return "unknown"


def is_english(text: str) -> bool:
    return detect_language(text) == "en"
