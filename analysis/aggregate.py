"""Aggregation -> findings.json + findings.csv (the only bridge to the site).

Every published number obeys the statistical-reporting rules:
  * Wilson score confidence intervals on all proportions.
  * No proportion is published from a cell with n < MIN_CELL (default 50);
    such cells are marked suppressed with a null proportion.
  * Trends across the window are DESCRIPTIVE only — buckets of counts, with an
    explicit "no rising/falling claim without a stated test" note.
  * Co-occurrence carries a correlation-not-causation note.
  * A stance/target breakdown is published so the antinatalism-vs-childfree
    conflation is visible, not hidden.

All figures are drawn from a documented SAMPLE, never a census (see coverage).
Numbers are also written to the `aggregates` audit table.
"""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path
from typing import Optional

PATTERN_KEYS = [
    "misrepresentation", "fear_obligation", "concern_troll",
    "identity_dismissal", "statistical_distortion",
]
PATTERN_LABELS = {
    "misrepresentation": "Misrepresentation before rebuttal",
    "fear_obligation": "Fear-and-obligation appeals",
    "concern_troll": "Disingenuous-sympathy framing",
    "identity_dismissal": "Identity dismissal",
    "statistical_distortion": "Statistical distortion",
}
STANCES = ["supportive", "critical", "mixed", "offtopic"]
MIN_CELL = 50
HONESTY_LINE = "Measures rhetorical patterns, not honesty or intent."


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion. Returns (low, high)."""
    if n == 0:
        return (0.0, 0.0)
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    margin = (z * math.sqrt((phat * (1 - phat) + z * z / (4 * n)) / n)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def _proportion_cell(k: int, n: int, min_cell: int) -> dict:
    suppressed = n < min_cell
    if suppressed:
        return {"n": n, "k": k, "proportion": None, "ci_low": None,
                "ci_high": None, "suppressed": True}
    low, high = wilson_interval(k, n)
    return {"n": n, "k": k, "proportion": round(k / n, 4),
            "ci_low": round(low, 4), "ci_high": round(high, 4), "suppressed": False}


def _resolve_model_id(conn, model_id: Optional[str], rubric_version: str) -> str:
    if model_id:
        return model_id
    rows = conn.execute(
        "SELECT DISTINCT model_id FROM annotations WHERE rubric_version = ?",
        (rubric_version,),
    ).fetchall()
    ids = [r["model_id"] for r in rows]
    if len(ids) == 1:
        return ids[0]
    raise ValueError(
        f"Multiple/zero model_ids for rubric {rubric_version}: {ids}. "
        "Pass model_id explicitly so aggregates are unambiguous."
    )


def run(conn, *, out_dir, rubric_version: str, model_id: Optional[str] = None,
        now: Optional[int] = None, min_cell: int = MIN_CELL,
        validation: Optional[dict] = None) -> dict:
    """Compute findings and write findings.json + findings.csv to out_dir."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now = int(time.time()) if now is None else int(now)
    model_id = _resolve_model_id(conn, model_id, rubric_version)

    where = "a.rubric_version = ? AND a.model_id = ?"
    args = (rubric_version, model_id)

    # --- base counts -------------------------------------------------------
    n_annotated = conn.execute(
        f"SELECT COUNT(*) c FROM annotations a WHERE {where}", args
    ).fetchone()["c"]
    n_items_total = conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"]
    dr = conn.execute(
        f"""SELECT MIN(i.created_utc) lo, MAX(i.created_utc) hi
            FROM annotations a JOIN items i ON i.id = a.item_id WHERE {where}""",
        args,
    ).fetchone()
    date_lo, date_hi = dr["lo"], dr["hi"]

    # --- overall pattern frequency ----------------------------------------
    overall = []
    for k in PATTERN_KEYS:
        row = conn.execute(
            f"SELECT COUNT(*) n, SUM(a.p_{k}) k FROM annotations a WHERE {where}", args
        ).fetchone()
        cell = _proportion_cell(int(row["k"] or 0), int(row["n"] or 0), min_cell)
        overall.append({"pattern": k, "label": PATTERN_LABELS[k], **cell})

    # --- pattern frequency by stance --------------------------------------
    by_stance = []
    for stance in STANCES:
        for k in PATTERN_KEYS:
            row = conn.execute(
                f"""SELECT COUNT(*) n, SUM(a.p_{k}) k FROM annotations a
                    WHERE {where} AND a.stance = ?""",
                (*args, stance),
            ).fetchone()
            cell = _proportion_cell(int(row["k"] or 0), int(row["n"] or 0), min_cell)
            by_stance.append({"stance": stance, "pattern": k,
                              "label": PATTERN_LABELS[k], **cell})

    # --- co-occurrence (counts, symmetric) --------------------------------
    matrix = []
    for a_k in PATTERN_KEYS:
        row = []
        for b_k in PATTERN_KEYS:
            c = conn.execute(
                f"""SELECT COUNT(*) c FROM annotations a
                    WHERE {where} AND a.p_{a_k} = 1 AND a.p_{b_k} = 1""",
                args,
            ).fetchone()["c"]
            row.append(int(c))
        matrix.append(row)
    cooccurrence = {
        "patterns": PATTERN_KEYS,
        "labels": [PATTERN_LABELS[k] for k in PATTERN_KEYS],
        "matrix": matrix,
        "note": "Counts of items where two patterns co-occur. Co-occurrence is "
                "association, not causation; one pattern does not cause another.",
    }

    # --- descriptive trend (weekly buckets) -------------------------------
    trend = {"buckets": [], "note": "Descriptive weekly counts only. No "
             "rising/falling trend is claimed; directional claims require a "
             "stated statistical test, which v1 does not run."}
    if date_lo is not None and date_hi is not None:
        week = 7 * 86400
        start = date_lo
        b = 0
        while start <= date_hi and b < 20:
            end = start + week
            base = conn.execute(
                f"""SELECT COUNT(*) n FROM annotations a JOIN items i ON i.id=a.item_id
                    WHERE {where} AND i.created_utc >= ? AND i.created_utc < ?""",
                (*args, start, end),
            ).fetchone()["n"]
            bucket = {"week_start": start, "n": int(base)}
            for k in PATTERN_KEYS:
                c = conn.execute(
                    f"""SELECT SUM(a.p_{k}) c FROM annotations a JOIN items i ON i.id=a.item_id
                        WHERE {where} AND i.created_utc >= ? AND i.created_utc < ?""",
                    (*args, start, end),
                ).fetchone()["c"]
                bucket[k] = int(c or 0)
            trend["buckets"].append(bucket)
            start = end
            b += 1

    # --- stance / target distributions ------------------------------------
    stance_dist = [
        {"stance": r["stance"], "n": r["c"]}
        for r in conn.execute(
            f"SELECT a.stance, COUNT(*) c FROM annotations a WHERE {where} GROUP BY a.stance",
            args)
    ]
    target_dist = [
        {"target": r["stance_target"], "n": r["c"]}
        for r in conn.execute(
            f"SELECT a.stance_target, COUNT(*) c FROM annotations a WHERE {where} GROUP BY a.stance_target",
            args)
    ]

    # --- coverage (sampling honesty) --------------------------------------
    coverage_rows = [dict(r) for r in conn.execute(
        "SELECT source, source_detail, window_label, requested, retrieved, "
        "skipped_lang, skipped_dup, note FROM coverage_log ORDER BY id")]
    sources = [dict(r) for r in conn.execute(
        "SELECT source, COUNT(*) n FROM items GROUP BY source")]

    findings = {
        "meta": {
            "rubric_version": rubric_version,
            "model_id": model_id,
            "generated_at": now,
            "date_range": {"start": date_lo, "end": date_hi},
            "n_items_total": n_items_total,
            "n_annotated": n_annotated,
            "min_cell": min_cell,
            "sources": sources,
            "honesty_line": HONESTY_LINE,
            "sample_note": "All figures are drawn from a documented sample, not "
                           "a census. Reddit listing endpoints cap coverage; see "
                           "the methodology page and coverage log.",
            "is_demo": model_id == "demo-fixture",
        },
        "validation": validation or {
            "status": "not_run",
            "note": "Per-pattern human-model agreement (Cohen's kappa) is "
                    "required before publishing any pattern; kappa < 0.6 blocks "
                    "publication. Run the validation protocol to populate this.",
        },
        "pattern_frequency_overall": overall,
        "pattern_by_stance": by_stance,
        "cooccurrence": cooccurrence,
        "trend": trend,
        "stance_distribution": stance_dist,
        "target_distribution": target_dist,
        "coverage": {"windows": coverage_rows, "sources": sources},
    }

    # --- write outputs -----------------------------------------------------
    (out_dir / "findings.json").write_text(
        json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(out_dir / "findings.csv", overall, by_stance, model_id, rubric_version)
    _write_aggregates_table(conn, overall, by_stance, rubric_version, model_id, now)
    return findings


def _write_csv(path, overall, by_stance, model_id, rubric_version) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["# Rhetorical Patterns Observatory — aggregate findings"])
        w.writerow(["# " + HONESTY_LINE])
        w.writerow(["# rubric_version", rubric_version, "model_id", model_id])
        w.writerow([])
        w.writerow(["section", "stance", "pattern", "n", "k", "proportion",
                    "ci_low", "ci_high", "suppressed"])
        for r in overall:
            w.writerow(["overall", "", r["pattern"], r["n"], r["k"], r["proportion"],
                        r["ci_low"], r["ci_high"], r["suppressed"]])
        for r in by_stance:
            w.writerow(["by_stance", r["stance"], r["pattern"], r["n"], r["k"],
                        r["proportion"], r["ci_low"], r["ci_high"], r["suppressed"]])


def _write_aggregates_table(conn, overall, by_stance, rubric_version, model_id, now) -> None:
    for r in overall:
        conn.execute(
            "INSERT INTO aggregates(metric, dimension, n, k, value, ci_low, ci_high, "
            "rubric_version, model_id, generated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("pattern_freq_overall", r["pattern"], r["n"], r["k"], r["proportion"],
             r["ci_low"], r["ci_high"], rubric_version, model_id, now))
    for r in by_stance:
        conn.execute(
            "INSERT INTO aggregates(metric, dimension, n, k, value, ci_low, ci_high, "
            "rubric_version, model_id, generated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("pattern_freq_by_stance", f"{r['stance']}/{r['pattern']}", r["n"], r["k"],
             r["proportion"], r["ci_low"], r["ci_high"], rubric_version, model_id, now))
    conn.commit()
