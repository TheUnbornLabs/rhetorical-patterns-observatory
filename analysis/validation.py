"""Validation protocol: stratified export + human-model agreement (Cohen's kappa).

Gate: publish NOTHING for any pattern whose human-model kappa < 0.6. Instead,
iterate the rubric wording and re-validate. Kappa values and validation-derived
error rates are reported on the methodology page and carried as caveats next to
headline frequencies.

Workflow:
  1. export_validation_set() -> a git-ignored CSV, stratified by source, stance,
     and Layer-1 triage score so each pattern has plausible positive candidates
     (a random draw would contain too few positives to validate against).
  2. A human hand-labels the CSV with the rubric beside them (fills the
     human_* columns).
  3. compute_agreement() joins the completed CSV against the stored model
     annotations and returns per-pattern kappa + the publish/block gate.

The export deliberately OMITS the model's labels so the human is not anchored.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Optional

PATTERN_KEYS = [
    "misrepresentation", "fear_obligation", "concern_troll",
    "identity_dismissal", "statistical_distortion",
]
KAPPA_GATE = 0.6


# ---------------------------------------------------------------------------
# Stratified export
# ---------------------------------------------------------------------------
def export_validation_set(conn, out_path, *, rubric_version: str, model_id: str,
                          n: int = 200) -> dict:
    """Write a stratified ~n-item labeling CSV. English items only.

    Strata = source x stance x triage tercile. We round-robin across strata so
    positives for every pattern are plausibly represented.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = conn.execute(
        """
        SELECT i.id, i.source, i.item_type, i.text,
               (SELECT text FROM items p WHERE p.id = i.parent_id) AS parent_text,
               a.stance, f.triage_score
        FROM annotations a
        JOIN items i ON i.id = a.item_id
        LEFT JOIN features f ON f.item_id = i.id
        WHERE a.rubric_version = ? AND a.model_id = ? AND i.lang = 'en'
        """,
        (rubric_version, model_id),
    ).fetchall()

    # Build strata keyed by (source, stance, triage tercile).
    def tercile(score):
        s = score or 0.0
        return 0 if s < 0.33 else (1 if s < 0.66 else 2)

    strata: dict[tuple, list] = {}
    for r in rows:
        key = (r["source"], r["stance"], tercile(r["triage_score"]))
        strata.setdefault(key, []).append(r)

    # Round-robin draw to fill n, preserving stratum diversity. Deterministic:
    # within a stratum, higher triage first (surfaces positive candidates).
    for key in strata:
        strata[key].sort(key=lambda r: -(r["triage_score"] or 0.0))
    ordered_keys = sorted(strata.keys(), key=lambda k: (str(k[0]), str(k[1]), k[2]))
    selected = []
    idx = {k: 0 for k in ordered_keys}
    while len(selected) < min(n, len(rows)):
        progressed = False
        for key in ordered_keys:
            if idx[key] < len(strata[key]):
                selected.append(strata[key][idx[key]])
                idx[key] += 1
                progressed = True
                if len(selected) >= min(n, len(rows)):
                    break
        if not progressed:
            break

    human_cols = [f"human_{k}" for k in PATTERN_KEYS] + ["human_stance", "human_target"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["# Validation labeling sheet. Fill human_* columns (0/1 for "
                    "patterns) using the rubric. Model labels are intentionally "
                    "omitted to avoid anchoring."])
        w.writerow(["item_id", "source", "item_type", "parent_text", "text"] + human_cols)
        for r in selected:
            w.writerow([r["id"], r["source"], r["item_type"],
                        (r["parent_text"] or ""), r["text"]] + [""] * len(human_cols))

    return {"exported": len(selected), "path": str(out_path),
            "strata": len(ordered_keys), "available": len(rows)}


# ---------------------------------------------------------------------------
# Cohen's kappa
# ---------------------------------------------------------------------------
def cohens_kappa(pairs: list[tuple[int, int]]) -> Optional[float]:
    """Binary Cohen's kappa from (human, model) 0/1 pairs. None if undefined."""
    n = len(pairs)
    if n == 0:
        return None
    a = sum(1 for h, m in pairs if h == 1 and m == 1)
    d = sum(1 for h, m in pairs if h == 0 and m == 0)
    b = sum(1 for h, m in pairs if h == 0 and m == 1)
    c = sum(1 for h, m in pairs if h == 1 and m == 0)
    po = (a + d) / n
    p_yes = ((a + c) / n) * ((a + b) / n)
    p_no = ((b + d) / n) * ((c + d) / n)
    pe = p_yes + p_no
    if pe >= 1.0:
        # Perfect agreement with no variance (all same class) -> kappa is
        # conventionally undefined; report 1.0 if po==1 else 0.0.
        return 1.0 if po == 1.0 else 0.0
    return round((po - pe) / (1 - pe), 4)


def compute_agreement(conn, completed_csv, *, rubric_version: str, model_id: str) -> dict:
    """Join a completed labeling CSV against stored model annotations; return
    per-pattern kappa, observed agreement, n, and the publish/block gate.
    """
    completed_csv = Path(completed_csv)
    human_rows = _read_completed(completed_csv)
    ids = list(human_rows.keys())
    if not ids:
        return {"status": "empty", "patterns": {}, "gate": KAPPA_GATE}

    qmarks = ",".join("?" for _ in ids)
    model = {r["item_id"]: r for r in conn.execute(
        f"""SELECT item_id, p_misrepresentation, p_fear_obligation, p_concern_troll,
               p_identity_dismissal, p_statistical_distortion, stance
            FROM annotations
            WHERE rubric_version = ? AND model_id = ? AND item_id IN ({qmarks})""",
        (rubric_version, model_id, *ids),
    ).fetchall()}

    results = {}
    for k in PATTERN_KEYS:
        pairs = []
        for iid, hr in human_rows.items():
            if iid not in model or hr.get(f"human_{k}") is None:
                continue
            pairs.append((hr[f"human_{k}"], int(model[iid][f"p_{k}"])))
        kappa = cohens_kappa(pairs)
        n = len(pairs)
        agree = (sum(1 for h, m in pairs if h == m) / n) if n else None
        results[k] = {
            "kappa": kappa, "n": n,
            "observed_agreement": round(agree, 4) if agree is not None else None,
            "publishable": (kappa is not None and kappa >= KAPPA_GATE),
        }

    n_labeled = len(ids)
    return {
        "status": "computed",
        "gate": KAPPA_GATE,
        "n_labeled": n_labeled,
        "patterns": results,
        "note": f"Cohen's kappa on {n_labeled} human-labeled items. Patterns "
                f"below kappa={KAPPA_GATE} are blocked from publication.",
    }


def _read_completed(path: Path) -> dict:
    """Parse a completed labeling CSV keyed by item_id. Skips comment lines."""
    out: dict[str, dict] = {}
    if not path.exists():
        return out
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = None
        for row in reader:
            if not row or row[0].startswith("#"):
                continue
            if header is None:
                header = row
                continue
            rec = dict(zip(header, row))
            iid = rec.get("item_id")
            if not iid:
                continue
            parsed = {}
            for k in PATTERN_KEYS:
                v = (rec.get(f"human_{k}") or "").strip()
                parsed[f"human_{k}"] = int(v) if v in ("0", "1") else None
            parsed["human_stance"] = (rec.get("human_stance") or "").strip() or None
            out[iid] = parsed
    return out
