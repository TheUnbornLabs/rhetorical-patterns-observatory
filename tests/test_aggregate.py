"""Aggregation end-to-end: fixtures -> findings.json, plus the reporting rules
(Wilson CIs, n<50 suppression, descriptive trend) and reproducibility.
"""

import json

from analysis import aggregate, fixtures


def test_wilson_interval_known_values():
    lo, hi = aggregate.wilson_interval(50, 100)
    assert lo < 0.5 < hi
    assert abs(((lo + hi) / 2) - 0.5) < 0.01  # symmetric around 0.5 at k/n=0.5
    assert aggregate.wilson_interval(0, 0) == (0.0, 0.0)
    lo2, hi2 = aggregate.wilson_interval(0, 100)
    assert lo2 == 0.0 and hi2 > 0.0


def _run(conn, out_dir):
    return aggregate.run(conn, out_dir=out_dir, rubric_version="0.2.0",
                         now=fixtures.REFERENCE_TS)


def test_findings_structure_and_files(demo_db, tmp_path):
    f = _run(demo_db, tmp_path)
    assert (tmp_path / "findings.json").exists()
    assert (tmp_path / "findings.csv").exists()
    for key in ("meta", "pattern_frequency_overall", "pattern_by_stance",
                "cooccurrence", "trend", "stance_distribution",
                "target_distribution", "coverage", "validation"):
        assert key in f
    assert f["meta"]["honesty_line"] == "Measures rhetorical patterns, not honesty or intent."
    assert f["meta"]["min_cell"] == 50
    assert f["validation"]["status"] == "not_run"


def test_min_cell_suppression(demo_db, tmp_path):
    f = _run(demo_db, tmp_path)
    for cell in f["pattern_by_stance"]:
        if cell["n"] < 50:
            assert cell["suppressed"] is True
            assert cell["proportion"] is None
        else:
            assert cell["suppressed"] is False
            assert cell["proportion"] is not None
    # offtopic has ~1 annotated item -> must be suppressed
    offtopic = [c for c in f["pattern_by_stance"] if c["stance"] == "offtopic"]
    assert offtopic and all(c["suppressed"] for c in offtopic)


def test_published_proportions_have_wilson_ci(demo_db, tmp_path):
    f = _run(demo_db, tmp_path)
    for cell in f["pattern_frequency_overall"]:
        if not cell["suppressed"]:
            assert cell["ci_low"] <= cell["proportion"] <= cell["ci_high"]


def test_trend_is_descriptive_only(demo_db, tmp_path):
    f = _run(demo_db, tmp_path)
    assert "no" in f["trend"]["note"].lower()
    assert "test" in f["trend"]["note"].lower()  # requires a stated test
    assert len(f["trend"]["buckets"]) >= 1


def test_cooccurrence_has_causation_caveat(demo_db, tmp_path):
    f = _run(demo_db, tmp_path)
    assert "causation" in f["cooccurrence"]["note"].lower()


def test_reproducible_findings(demo_db, tmp_path):
    a = _run(demo_db, tmp_path / "a")
    b = _run(demo_db, tmp_path / "b")
    # Fixed reference time + deterministic corpus -> byte-identical findings.
    ja = json.loads((tmp_path / "a" / "findings.json").read_text(encoding="utf-8"))
    jb = json.loads((tmp_path / "b" / "findings.json").read_text(encoding="utf-8"))
    assert ja == jb
