"""Validation protocol: stratified export + Cohen's kappa + the kappa>=0.6 gate."""

import csv

from analysis import validation


def test_cohens_kappa_perfect_and_chance():
    # perfect agreement with variation -> kappa 1.0
    pairs = [(1, 1), (0, 0), (1, 1), (0, 0)]
    assert validation.cohens_kappa(pairs) == 1.0
    # all-same class, perfect -> defined as 1.0
    assert validation.cohens_kappa([(1, 1), (1, 1)]) == 1.0
    # total disagreement -> negative kappa
    dis = validation.cohens_kappa([(1, 0), (0, 1), (1, 0), (0, 1)])
    assert dis is not None and dis < 0
    assert validation.cohens_kappa([]) is None


def test_export_is_stratified_and_omits_model_labels(demo_db, tmp_path):
    out = tmp_path / "validation_set.csv"
    res = validation.export_validation_set(
        demo_db, out, rubric_version="0.2.0", model_id="demo-fixture", n=120)
    assert res["exported"] > 0
    assert res["strata"] >= 2
    text = out.read_text(encoding="utf-8")
    header = [l for l in text.splitlines() if not l.startswith("#")][0]
    # human_* columns exist; model label columns do NOT (no p_ columns)
    assert "human_misrepresentation" in header
    assert "human_stance" in header
    assert "p_misrepresentation" not in header


def test_compute_agreement_gate(demo_db, tmp_path):
    # Build a completed sheet by copying the model's own labels as the "human"
    # labels for a handful of items -> perfect agreement -> publishable.
    rows = demo_db.execute(
        "SELECT item_id, p_misrepresentation, p_fear_obligation, p_concern_troll, "
        "p_identity_dismissal, p_statistical_distortion, stance "
        "FROM annotations LIMIT 60").fetchall()
    out = tmp_path / "completed.csv"
    keys = validation.PATTERN_KEYS
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "source", "item_type", "parent_text", "text"]
                   + [f"human_{k}" for k in keys] + ["human_stance", "human_target"])
        for r in rows:
            w.writerow([r["item_id"], "", "", "", ""]
                       + [r[f"p_{k}"] for k in keys] + [r["stance"], ""])
    res = validation.compute_agreement(demo_db, out, rubric_version="0.2.0",
                                       model_id="demo-fixture")
    assert res["status"] == "computed"
    assert res["gate"] == 0.6
    for k in keys:
        p = res["patterns"][k]
        # perfect agreement -> kappa 1.0 and publishable (unless a pattern had
        # zero positives in the sample, where kappa is conventionally 1.0 too)
        assert p["kappa"] == 1.0
        assert p["publishable"] is True
