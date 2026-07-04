"""The rubric is the heart of the project; guard its internal consistency and
its lock-step with the fixtures.
"""

import json
import re
from pathlib import Path

from analysis import fixtures

_REPO = Path(__file__).resolve().parents[1]
PATTERN_KEYS = ["misrepresentation", "fear_obligation", "concern_troll",
                "identity_dismissal", "statistical_distortion"]


def test_rubric_json_md_version_match(rubric):
    md = (_REPO / "rubric" / "RUBRIC.md").read_text(encoding="utf-8")
    m = re.search(r"Rhetorical Patterns Rubric — v([0-9.]+)", md)
    assert m and m.group(1) == rubric["version"]


def test_each_pattern_has_criteria_citations_examples(rubric):
    assert set(rubric["patterns"].keys()) == set(PATTERN_KEYS)
    for k, p in rubric["patterns"].items():
        assert len(p["inclusion"]) >= 3, k
        assert len(p["exclusion"]) >= 3, k
        assert len(p["citations"]) >= 2, k
        assert len(p["examples"]) == 3, k


def test_examples_labels_are_valid_pattern_subsets(rubric):
    pk = set(PATTERN_KEYS)
    sv = set(rubric["stance"]["values"])
    tv = set(rubric["stance"]["target"]["values"])
    for k, p in rubric["patterns"].items():
        for ex in p["examples"]:
            assert set(ex["labels"]) <= pk
            assert ex["stance"] in sv
            assert ex["target"] in tv


def test_scoring_rules_and_exclusions_present(rubric):
    for rule in ("multi_label_independent", "offtopic_short_circuit", "confidence_uncalibrated"):
        assert rule in rubric["scoring_rules"]
    for ex in ("reported_speech", "symmetry", "person_not_text", "parentless_units"):
        assert ex in rubric["mandatory_exclusions"]
    assert "target" in rubric["output_schema"]["properties"]


def test_output_schema_requires_all_patterns(rubric):
    req = rubric["output_schema"]["properties"]["patterns"]["required"]
    assert set(req) == set(PATTERN_KEYS)


def test_fixtures_consistent_with_rubric(rubric):
    pk = set(PATTERN_KEYS)
    sv = set(rubric["stance"]["values"])
    tv = set(rubric["stance"]["target"]["values"])
    items = fixtures.load_golden()
    ids = {it["id"] for it in items}
    for it in items:
        g = it["gold"]
        assert set(g["patterns"]) == pk, it["id"]
        assert g["stance"] in sv and g["target"] in tv, it["id"]
        if it.get("parent"):
            assert it["parent"] in ids, it["id"]
        else:  # E4: relational patterns must be false on parentless items
            assert g["patterns"]["misrepresentation"] == 0
            assert g["patterns"]["concern_troll"] == 0
        if g["stance"] == "offtopic":  # S2 short-circuit
            assert all(v == 0 for v in g["patterns"].values())
            assert g["target"] == "na"


def test_fixtures_have_symmetric_coverage(rubric):
    """Both stance directions must exhibit patterns (audit all sides)."""
    items = fixtures.load_golden()
    supportive_positive = any(
        it["gold"]["stance"] == "supportive" and sum(it["gold"]["patterns"].values()) > 0
        for it in items)
    critical_positive = any(
        it["gold"]["stance"] == "critical" and sum(it["gold"]["patterns"].values()) > 0
        for it in items)
    assert supportive_positive and critical_positive


def test_reported_speech_negative_exists():
    items = fixtures.load_golden()
    rs = [it for it in items if it["gold"].get("reported_speech")]
    assert rs
    for it in rs:  # reported speech => not an instance of any pattern
        assert sum(it["gold"]["patterns"].values()) == 0
