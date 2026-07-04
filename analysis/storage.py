"""SQLite storage layer for the Rhetorical Patterns Observatory.

Central rules enforced here:
  * Author identifiers are hashed (salted SHA-256) at ingestion for dedup only;
    we never store the raw identifier. Hashed IDs are pseudonymized personal
    data and are covered by the 180-day retention purge.
  * We store only text, timestamp, source, parent linkage, hashed author, and
    language — nothing that identifies an account (no username, id, flair,
    avatar, or profile link).
  * `item_id` is a content hash so re-ingesting the same text is idempotent.

This module has ZERO third-party dependencies (stdlib only) so the --demo
path runs from a fresh clone with no pip install beyond pytest.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from pathlib import Path
from typing import Iterable, Optional

# Repo-root-relative default DB location (git-ignored).
_REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = _REPO_ROOT / "data" / "observatory.db"
MIGRATIONS_DIR = _REPO_ROOT / "migrations"

# 180-day retention window for raw items + hashes (aggregates are kept).
RETENTION_DAYS = 180


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------
def hash_author(author: Optional[str], salt: Optional[str]) -> Optional[str]:
    """Salted SHA-256 of an author identifier, for deduplication only.

    Returns None for missing authors (e.g. deleted). Raises if a real author is
    supplied without a salt — refusing to store weakly-hashed identifiers is a
    deliberate safety choice.
    """
    if author is None or author == "":
        return None
    if not salt:
        raise ValueError(
            "AUTHOR_HASH_SALT is required to hash author identifiers. "
            "Set it in .env before collecting real data."
        )
    return hashlib.sha256((salt + "::" + author).encode("utf-8")).hexdigest()


def content_id(text: str, source: str) -> str:
    """Deterministic content-hash id: sha256 of normalized text + source."""
    normalized = " ".join(text.split()).lower()
    return hashlib.sha256(f"{source}::{normalized}".encode("utf-8")).hexdigest()[:32]


# ---------------------------------------------------------------------------
# Connection + migrations
# ---------------------------------------------------------------------------
def connect(db_path: os.PathLike | str | None = None) -> sqlite3.Connection:
    """Open a connection with foreign keys enabled and Row access."""
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def apply_migrations(conn: sqlite3.Connection) -> list[str]:
    """Apply any *.sql files in migrations/ not yet recorded. Returns applied versions."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at INTEGER NOT NULL
        );
        """
    )
    applied: set[str] = {
        row["version"] for row in conn.execute("SELECT version FROM schema_migrations")
    }
    newly: list[str] = []
    for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        version = sql_file.stem
        if version in applied:
            continue
        conn.executescript(sql_file.read_text(encoding="utf-8"))
        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (?, ?)",
            (version, int(time.time())),
        )
        newly.append(version)
    conn.commit()
    return newly


def init_db(db_path: os.PathLike | str | None = None) -> sqlite3.Connection:
    """Connect and ensure schema is present."""
    conn = connect(db_path)
    apply_migrations(conn)
    return conn


# ---------------------------------------------------------------------------
# Item ingestion
# ---------------------------------------------------------------------------
def upsert_item(
    conn: sqlite3.Connection,
    *,
    text: str,
    source: str,
    source_detail: str,
    item_type: str,
    created_utc: int,
    parent_id: Optional[str] = None,
    author_hash: Optional[str] = None,
    lang: Optional[str] = None,
    window_label: Optional[str] = None,
    item_id: Optional[str] = None,
) -> str:
    """Insert an item idempotently (by content hash). Returns the item id.

    Returns the existing id without modification if the content is already
    present (dedup), so re-runs never redistribute or duplicate content.
    """
    iid = item_id or content_id(text, source)
    conn.execute(
        """
        INSERT INTO items (id, source, source_detail, item_type, text,
                           created_utc, parent_id, author_hash, lang,
                           window_label, collected_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO NOTHING
        """,
        (
            iid, source, source_detail, item_type, text, int(created_utc),
            parent_id, author_hash, lang, window_label, int(time.time()),
        ),
    )
    return iid


def log_coverage(conn: sqlite3.Connection, **kw) -> None:
    """Record what a collection window actually retrieved (sampling honesty)."""
    conn.execute(
        """
        INSERT INTO coverage_log (source, source_detail, window_label,
            window_start, window_end, requested, retrieved, skipped_lang,
            skipped_dup, note, logged_at)
        VALUES (:source, :source_detail, :window_label, :window_start,
                :window_end, :requested, :retrieved, :skipped_lang,
                :skipped_dup, :note, :logged_at)
        """,
        {
            "source": kw["source"],
            "source_detail": kw["source_detail"],
            "window_label": kw["window_label"],
            "window_start": kw.get("window_start"),
            "window_end": kw.get("window_end"),
            "requested": kw.get("requested"),
            "retrieved": kw.get("retrieved"),
            "skipped_lang": kw.get("skipped_lang", 0),
            "skipped_dup": kw.get("skipped_dup", 0),
            "note": kw.get("note"),
            "logged_at": int(time.time()),
        },
    )


# ---------------------------------------------------------------------------
# Retention purge (180-day policy)
# ---------------------------------------------------------------------------
def purge_expired(
    conn: sqlite3.Connection,
    *,
    now: Optional[int] = None,
    retention_days: int = RETENTION_DAYS,
) -> dict:
    """Delete raw items (and their features/annotations via cascade) older than
    the retention window. Aggregates and coverage_log are kept.

    Returns counts of what was deleted. `now` is injectable for testing.
    """
    now = int(time.time()) if now is None else int(now)
    cutoff = now - retention_days * 86400
    to_delete = conn.execute(
        "SELECT COUNT(*) AS c FROM items WHERE created_utc < ?", (cutoff,)
    ).fetchone()["c"]
    conn.execute("DELETE FROM items WHERE created_utc < ?", (cutoff,))
    conn.commit()
    return {"cutoff": cutoff, "items_deleted": to_delete}
