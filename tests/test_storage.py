"""Storage: hashing, idempotent ingest, and the 180-day retention purge."""

import time

import pytest

from analysis import storage


def test_hash_author_stable_and_salted():
    h1 = storage.hash_author("alice", "salt")
    h2 = storage.hash_author("alice", "salt")
    h3 = storage.hash_author("alice", "other-salt")
    assert h1 == h2                      # deterministic
    assert h1 != h3                      # salt matters
    assert h1 != "alice"                 # never the raw identifier
    assert len(h1) == 64                 # sha256 hex


def test_hash_author_none_and_missing_salt():
    assert storage.hash_author(None, "salt") is None
    assert storage.hash_author("", "salt") is None
    with pytest.raises(ValueError):
        storage.hash_author("alice", "")   # refuse to weakly-hash real authors


def test_content_id_dedup(empty_db):
    conn = empty_db
    a = storage.upsert_item(conn, text="Hello World", source="reddit",
                            source_detail="x", item_type="comment", created_utc=1)
    b = storage.upsert_item(conn, text="hello   world", source="reddit",
                            source_detail="x", item_type="comment", created_utc=2)
    assert a == b  # normalized content hash -> idempotent
    assert conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"] == 1


def test_purge_expired_deletes_only_old(empty_db):
    conn = empty_db
    now = 1_000_000_000
    old = now - 200 * 86400
    fresh = now - 10 * 86400
    storage.upsert_item(conn, item_id="old", text="old one", source="rss",
                        source_detail="f", item_type="headline", created_utc=old)
    storage.upsert_item(conn, item_id="new", text="new one", source="rss",
                        source_detail="f", item_type="headline", created_utc=fresh)
    res = storage.purge_expired(conn, now=now)
    assert res["items_deleted"] == 1
    ids = {r["id"] for r in conn.execute("SELECT id FROM items")}
    assert ids == {"new"}


def test_purge_cascades_to_features_and_annotations(empty_db):
    conn = empty_db
    now = 1_000_000_000
    old = now - 200 * 86400
    storage.upsert_item(conn, item_id="old", text="old text here", source="rss",
                        source_detail="f", item_type="headline", created_utc=old)
    conn.execute("INSERT INTO features(item_id, token_count, hedging_density, "
                 "first_person_ratio, second_person_ratio, third_person_ratio, "
                 "second_person_density, emotion_density, negemo_density, "
                 "question_ratio, imperative_ratio, triage_score, computed_at) "
                 "VALUES('old',3,0,0,0,0,0,0,0,0,0,0,?)", (int(time.time()),))
    conn.commit()
    storage.purge_expired(conn, now=now)
    assert conn.execute("SELECT COUNT(*) c FROM features WHERE item_id='old'").fetchone()["c"] == 0
