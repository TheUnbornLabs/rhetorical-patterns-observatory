"""Layer-2 annotation against the rubric.

Two paths share one storage contract (every annotation row records `model_id`
and `rubric_version`; the cache key is (item_id, rubric_version, model_id)):

  * offline_annotate() — used by `--demo`. Writes annotations from the fixture
    `gold` labels with model_id="demo-fixture". No API, no key. This is how the
    credential-free pipeline produces a findings.json.

  * llm_annotate() — the real Layer-2. Batched Anthropic API calls with a fixed
    system prompt embedding the rubric verbatim, temperature 0, and a
    JSON-schema-constrained tool output. Reruns are free (cache hit) and
    reproducible. Prints a cost estimate before any run over 1,000 items.

Language filter: only English (`lang == "en"`) items are annotated; others were
counted at collection and are skipped here too.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable, Optional

_REPO_ROOT = Path(__file__).resolve().parents[1]
RUBRIC_PATH = _REPO_ROOT / "rubric" / "rubric.json"

PATTERN_KEYS = [
    "misrepresentation", "fear_obligation", "concern_troll",
    "identity_dismissal", "statistical_distortion",
]

DEMO_MODEL_ID = "demo-fixture"

# Rough per-item token estimate for cost warnings (system prompt is cached by
# Anthropic across a run; here we estimate marginal per-item input+output).
_EST_INPUT_TOKENS_PER_ITEM = 350
_EST_OUTPUT_TOKENS_PER_ITEM = 180
# Indicative USD/1M tokens; update from the live pricing table when it changes.
_PRICE = {
    "claude-sonnet-5":  {"in": 3.00, "out": 15.00},
    "claude-opus-4-8":  {"in": 5.00, "out": 25.00},
    "claude-haiku-4-5-20251001": {"in": 1.00, "out": 5.00},
}


def load_rubric() -> dict:
    return json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Storage helper (shared by both paths)
# ---------------------------------------------------------------------------
def _insert_annotation(conn, *, item_id, rubric_version, model_id, stance,
                       stance_conf, target, patterns, stance_just="") -> None:
    """Insert/replace one annotation row. `patterns` maps key -> dict with
    keys present(bool/int), confidence, justification.
    """
    def col(k, sub):
        p = patterns.get(k, {})
        return p.get(sub)

    conn.execute(
        """
        INSERT OR REPLACE INTO annotations (
            item_id, rubric_version, model_id,
            p_misrepresentation, p_misrepresentation_just, p_misrepresentation_conf,
            p_fear_obligation, p_fear_obligation_just, p_fear_obligation_conf,
            p_concern_troll, p_concern_troll_just, p_concern_troll_conf,
            p_identity_dismissal, p_identity_dismissal_just, p_identity_dismissal_conf,
            p_statistical_distortion, p_statistical_distortion_just, p_statistical_distortion_conf,
            stance, stance_just, stance_conf, stance_target, annotated_at)
        VALUES (?,?,?, ?,?,?, ?,?,?, ?,?,?, ?,?,?, ?,?,?, ?,?,?,?, ?)
        """,
        (
            item_id, rubric_version, model_id,
            int(bool(col("misrepresentation", "present"))), col("misrepresentation", "justification"), col("misrepresentation", "confidence"),
            int(bool(col("fear_obligation", "present"))), col("fear_obligation", "justification"), col("fear_obligation", "confidence"),
            int(bool(col("concern_troll", "present"))), col("concern_troll", "justification"), col("concern_troll", "confidence"),
            int(bool(col("identity_dismissal", "present"))), col("identity_dismissal", "justification"), col("identity_dismissal", "confidence"),
            int(bool(col("statistical_distortion", "present"))), col("statistical_distortion", "justification"), col("statistical_distortion", "confidence"),
            stance, stance_just, stance_conf, target, int(time.time()),
        ),
    )


# ---------------------------------------------------------------------------
# Offline path (demo): gold labels -> annotations
# ---------------------------------------------------------------------------
def offline_annotate(conn, labeled_items: list[dict], *, rubric_version: str) -> int:
    """Write annotations from fixture gold labels. English items only.

    `labeled_items` is a list of {item_id, gold, lang} (as returned by
    fixtures.insert_items). Returns the number of annotations written.
    """
    written = 0
    for rec in labeled_items:
        if rec.get("lang") != "en" or not rec.get("gold"):
            continue  # non-English is counted at collection, skipped here
        gold = rec["gold"]
        stance = gold["stance"]
        target = gold.get("target", "na")
        # Enforce rubric rules S2/E4 defensively even for gold input.
        pats = dict(gold["patterns"])
        if stance == "offtopic":
            pats = {k: 0 for k in PATTERN_KEYS}
            target = "na"
        patterns = {
            k: {"present": pats.get(k, 0), "confidence": None,
                "justification": (gold.get("note") if pats.get(k) else "")}
            for k in PATTERN_KEYS
        }
        _insert_annotation(
            conn, item_id=rec["item_id"], rubric_version=rubric_version,
            model_id=DEMO_MODEL_ID, stance=stance, stance_conf=None,
            target=target, patterns=patterns, stance_just=gold.get("note", ""),
        )
        written += 1
    conn.commit()
    return written


# ---------------------------------------------------------------------------
# LLM path (real Layer-2)
# ---------------------------------------------------------------------------
def build_system_prompt(rubric: dict) -> str:
    """Fixed system prompt embedding the rubric verbatim."""
    return (
        "You are a careful research annotator for the Rhetorical Patterns "
        "Observatory. You classify the RHETORICAL STRUCTURE of a short unit of "
        "online discourse about antinatalism and childfree life. You are NOT a "
        "lie detector: you never judge sincerity, intent, or honesty, and "
        "pattern presence is never a claim of bad faith.\n\n"
        "Apply the rubric below EXACTLY. Obey its scoring rules: patterns are "
        "independent and multi-label (S1); if stance is 'offtopic' all patterns "
        "are false and target is 'na' (S2); confidences are uncalibrated triage "
        "signals (S3); for a unit with no parent, 'misrepresentation' and "
        "'concern_troll' are false unless the unit is self-contained (E4); "
        "reported speech is never an instance (E1); apply the rubric identically "
        "regardless of stance (E2); label the text, not the person (E3).\n\n"
        "Return ONLY the tool call conforming to the schema. Each justification "
        "is one line describing the STRUCTURE observed.\n\n"
        "=== RUBRIC v" + rubric["version"] + " (verbatim) ===\n"
        + json.dumps(rubric, ensure_ascii=False, indent=2)
    )


def _tool_schema(rubric: dict) -> dict:
    """Anthropic tool (function) schema derived from the rubric output_schema."""
    return {
        "name": "record_annotation",
        "description": "Record the rhetorical-pattern annotation for one unit.",
        "input_schema": rubric["output_schema"],
    }


def estimate_cost(n_items: int, model: str) -> dict:
    price = _PRICE.get(model, _PRICE["claude-sonnet-5"])
    in_tok = n_items * _EST_INPUT_TOKENS_PER_ITEM
    out_tok = n_items * _EST_OUTPUT_TOKENS_PER_ITEM
    usd = in_tok / 1_000_000 * price["in"] + out_tok / 1_000_000 * price["out"]
    return {"n_items": n_items, "model": model, "est_input_tokens": in_tok,
            "est_output_tokens": out_tok, "est_usd": round(usd, 2)}


def _pending_items(conn, rubric_version: str, model_id: str, sample: Optional[int]):
    """English items with no annotation yet for (rubric_version, model_id)."""
    rows = conn.execute(
        """
        SELECT i.id, i.text, i.parent_id, i.item_type,
               (SELECT text FROM items p WHERE p.id = i.parent_id) AS parent_text
        FROM items i
        LEFT JOIN annotations a
          ON a.item_id = i.id AND a.rubric_version = ? AND a.model_id = ?
        WHERE i.lang = 'en' AND a.item_id IS NULL
        ORDER BY i.id
        """,
        (rubric_version, model_id),
    ).fetchall()
    return rows[:sample] if sample else rows


def _default_caller(model: str) -> Callable[[str, str, dict], dict]:
    """Return a function(system, user, tool_schema) -> parsed dict via Anthropic."""
    from anthropic import Anthropic  # type: ignore

    client = Anthropic()

    def call(system: str, user: str, tool: dict) -> dict:
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            temperature=0,
            system=system,
            tools=[tool],
            tool_choice={"type": "tool", "name": tool["name"]},
            messages=[{"role": "user", "content": user}],
        )
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use":
                return block.input
        raise RuntimeError("Model did not return the expected tool call.")

    return call


def llm_annotate(conn, *, model: str, sample: Optional[int] = None,
                 caller: Optional[Callable] = None, confirm_over_1000: bool = True) -> dict:
    """Annotate pending English items via the LLM. Cached + reproducible.

    `caller` is injectable for tests; when None, the real Anthropic client is
    used. Prints a cost estimate and requires confirmation for runs > 1000.
    """
    rubric = load_rubric()
    rubric_version = rubric["version"]
    system = build_system_prompt(rubric)
    tool = _tool_schema(rubric)
    pending = _pending_items(conn, rubric_version, model, sample)
    n = len(pending)

    est = estimate_cost(n, model)
    print(f"[annotate] {n} items pending for rubric {rubric_version} / {model}. "
          f"Estimated cost ~${est['est_usd']} "
          f"(~{est['est_input_tokens']:,} in / {est['est_output_tokens']:,} out tokens).")
    if n > 1000 and confirm_over_1000:
        reply = input(f"About to annotate {n} items (>1000). Proceed? [y/N] ").strip().lower()
        if reply != "y":
            print("[annotate] aborted by user.")
            return {"annotated": 0, "skipped": n, "estimate": est}

    call = caller or _default_caller(model)
    annotated = 0
    for row in pending:
        parent = row["parent_text"]
        has_parent = bool(row["parent_id"])
        user = _build_user_message(row["text"], parent, has_parent, row["item_type"])
        result = call(system, user, tool)
        result = _normalize_result(result, has_parent)
        _insert_annotation(
            conn, item_id=row["id"], rubric_version=rubric_version, model_id=model,
            stance=result["stance"], stance_conf=result.get("stance_confidence"),
            target=result.get("target", "na"), patterns=result["patterns"],
        )
        annotated += 1
        if annotated % 50 == 0:
            conn.commit()
    conn.commit()
    return {"annotated": annotated, "estimate": est}


def _build_user_message(text: str, parent: Optional[str], has_parent: bool,
                        item_type: str) -> str:
    parts = [f"UNIT TYPE: {item_type}"]
    if has_parent and parent:
        parts.append("PARENT (the item being replied to):\n" + parent)
    else:
        parts.append("PARENT: none (top-level; apply E4 to relational patterns).")
    parts.append("UNIT TO ANNOTATE (the author's own voice):\n" + text)
    return "\n\n".join(parts)


def _normalize_result(result: dict, has_parent: bool) -> dict:
    """Defensively enforce S2/E4 on the model output before storing."""
    stance = result.get("stance", "mixed")
    patterns = result.get("patterns", {})
    norm = {}
    for k in PATTERN_KEYS:
        p = patterns.get(k, {}) or {}
        norm[k] = {"present": bool(p.get("present", False)),
                   "confidence": p.get("confidence"),
                   "justification": (p.get("justification") or "")[:240]}
    if stance == "offtopic":
        for k in PATTERN_KEYS:
            norm[k] = {"present": False, "confidence": norm[k]["confidence"], "justification": ""}
        result["target"] = "na"
    if not has_parent:
        for k in ("misrepresentation", "concern_troll"):
            # E4: default false unless the model flagged a self-contained case;
            # we conservatively trust the model only if it left a justification
            # explicitly citing a verbatim quote. Otherwise force false.
            just = norm[k]["justification"].lower()
            if not ("verbatim" in just or "quotes" in just or "self-contained" in just):
                norm[k] = {"present": False, "confidence": norm[k]["confidence"], "justification": ""}
    result["patterns"] = norm
    result.setdefault("target", "na")
    return result
