"""Loading synthetic fixtures into the database (offline / demo path).

The golden fixtures and the generated demo corpus are the ONLY data available
to the credential-free `--demo` pipeline. Each carries a `gold` label block, so
the offline annotator can populate the annotations table without any API call.

A FIXED reference timestamp is used so the demo produces a byte-stable
findings.json (the snapshot test depends on this). `Date.now()`-style
non-determinism is deliberately avoided.
"""

from __future__ import annotations

import json
from pathlib import Path

from analysis import storage

_REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = _REPO_ROOT / "data" / "fixtures" / "golden_items.json"

# Fixed reference "now" for deterministic demo output: 2025-06-01T00:00:00Z.
REFERENCE_TS = 1748736000

# Synthetic demo salt (fixtures only; the real salt lives in .env for live data).
DEMO_SALT = "synthetic-demo-salt-not-secret"


def load_golden() -> list[dict]:
    """Return the hand-authored golden fixture items (list of dicts with gold)."""
    data = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    return data["items"]


def _created_utc(days_ago: int, reference_ts: int) -> int:
    return int(reference_ts) - int(days_ago) * 86400


def insert_items(conn, items: list[dict], *, reference_ts: int = REFERENCE_TS) -> list[dict]:
    """Insert fixture items into the `items` table.

    Returns a list of {item_id, gold, lang} for downstream offline annotation.
    Uses the fixture's declared `lang` (no detector needed offline) and hashes
    the synthetic author with the demo salt. If a fixture provides an explicit
    `id`, it is used verbatim (lets the demo corpus carry unique ids without
    relying on content-hash uniqueness); otherwise a content hash is computed.
    """
    out: list[dict] = []
    for it in items:
        author = it.get("author")
        author_hash = storage.hash_author(author, DEMO_SALT) if author else None
        item_id = storage.upsert_item(
            conn,
            item_id=it.get("id"),
            text=it["text"],
            source=it["source"],
            source_detail=it["source_detail"],
            item_type=it["item_type"],
            created_utc=_created_utc(it.get("created_days_ago", 0), reference_ts),
            parent_id=it.get("parent"),
            author_hash=author_hash,
            lang=it.get("lang", "en"),
            window_label="demo-fixture",
        )
        out.append({"item_id": item_id, "gold": it.get("gold"), "lang": it.get("lang", "en")})
    conn.commit()
    return out
