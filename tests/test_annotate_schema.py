"""Annotation storage contract + rubric-rule enforcement.

The schema MUST reject any annotation missing model_id or rubric_version — this
is the reproducibility guarantee.
"""

import sqlite3

import pytest

from analysis import annotate


def _base_cols():
    return ("p_misrepresentation, p_fear_obligation, p_concern_troll, "
            "p_identity_dismissal, p_statistical_distortion, stance, annotated_at")


def test_schema_rejects_missing_model_id(empty_db):
    conn = empty_db
    conn.execute("INSERT INTO items(id, source, source_detail, item_type, text, "
                 "created_utc, collected_at) VALUES('i','reddit','x','comment','t',1,1)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            f"INSERT INTO annotations(item_id, rubric_version, {_base_cols()}) "
            "VALUES('i','0.2.0',0,0,0,0,0,'mixed',1)")  # model_id omitted


def test_schema_rejects_missing_rubric_version(empty_db):
    conn = empty_db
    conn.execute("INSERT INTO items(id, source, source_detail, item_type, text, "
                 "created_utc, collected_at) VALUES('i','reddit','x','comment','t',1,1)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            f"INSERT INTO annotations(item_id, model_id, {_base_cols()}) "
            "VALUES('i','demo-fixture',0,0,0,0,0,'mixed',1)")  # rubric_version omitted


def test_offline_annotate_records_model_and_rubric(demo_db):
    row = demo_db.execute(
        "SELECT DISTINCT model_id, rubric_version FROM annotations").fetchall()
    assert len(row) == 1
    assert row[0]["model_id"] == "demo-fixture"
    assert row[0]["rubric_version"] == "0.2.0"


def test_offline_skips_non_english(demo_db):
    # golden fixtures include a German and a Spanish item that must NOT be annotated
    de = demo_db.execute(
        "SELECT COUNT(*) c FROM annotations WHERE item_id='fx_x_0001'").fetchone()["c"]
    es = demo_db.execute(
        "SELECT COUNT(*) c FROM annotations WHERE item_id='fx_x_0002'").fetchone()["c"]
    assert de == 0 and es == 0


def test_offtopic_short_circuit(demo_db):
    # any offtopic annotation has all patterns 0 and target 'na'
    rows = demo_db.execute(
        "SELECT * FROM annotations WHERE stance='offtopic'").fetchall()
    assert rows
    for r in rows:
        assert r["stance_target"] == "na"
        assert all(r[f"p_{k}"] == 0 for k in annotate.PATTERN_KEYS)


def test_e4_parentless_relational_false(demo_db):
    bad = demo_db.execute(
        "SELECT COUNT(*) c FROM annotations a JOIN items i ON i.id=a.item_id "
        "WHERE i.parent_id IS NULL AND (a.p_misrepresentation=1 OR a.p_concern_troll=1)"
    ).fetchone()["c"]
    assert bad == 0


def test_multi_label_preserved(demo_db):
    # at least one item carries concern_troll AND identity_dismissal together
    n = demo_db.execute(
        "SELECT COUNT(*) c FROM annotations WHERE p_concern_troll=1 AND p_identity_dismissal=1"
    ).fetchone()["c"]
    assert n >= 1


def test_cost_estimate_scales():
    small = annotate.estimate_cost(100, "claude-sonnet-5")["est_usd"]
    big = annotate.estimate_cost(10000, "claude-sonnet-5")["est_usd"]
    assert big > small > 0
