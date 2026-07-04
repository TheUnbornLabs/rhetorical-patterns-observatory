"""Layer-1 deterministic linguistic features (stdlib only, fully testable).

Role (see methodology): Layer 1 produces (a) descriptive corpus statistics for
the site and (b) a triage score used to prioritize which items go to the costly
Layer-2 LLM annotation and to stratify the validation sample. **Layer 1 does
NOT classify the five rhetorical patterns.** It only measures surface features.

All features are computed from text alone with transparent, inspectable rules.
Approximations (e.g. the imperative heuristic) are documented as such.
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Optional

_REPO_ROOT = Path(__file__).resolve().parents[1]
_NRC_PATH = _REPO_ROOT / "data" / "lexicons" / "NRC-Emotion-Lexicon-Wordlevel-v0.92.txt"

# --- Pronoun inventories ---------------------------------------------------
FIRST_PERSON = {
    "i", "me", "my", "mine", "myself", "we", "us", "our", "ours", "ourselves",
}
SECOND_PERSON = {
    "you", "your", "yours", "yourself", "yourselves", "u", "ur", "youre",
}
THIRD_PERSON = {
    "he", "him", "his", "himself", "she", "her", "hers", "herself", "it", "its",
    "itself", "they", "them", "their", "theirs", "themselves",
}
ALL_PRONOUNS = FIRST_PERSON | SECOND_PERSON | THIRD_PERSON

# --- Hedging markers -------------------------------------------------------
HEDGE_WORDS = {
    "maybe", "perhaps", "possibly", "probably", "might", "may", "could",
    "seems", "seem", "seemed", "apparently", "arguably", "somewhat", "likely",
    "presumably", "roughly", "generally", "presume", "suppose", "guess",
    "reckon", "kinda", "sorta", "allegedly", "supposedly", "relatively",
}
# Multiword hedges matched on normalized text.
HEDGE_PHRASES = (
    "sort of", "kind of", "i think", "i guess", "i suppose", "in my opinion",
    "i feel like", "tend to", "more or less", "from what i can tell",
)

# --- Imperative-lead heuristic --------------------------------------------
# Non-question sentences beginning with one of these base-form verbs are counted
# as imperatives. Deliberately conservative; documented as an approximation.
IMPERATIVE_LEADS = {
    "get", "stop", "go", "think", "look", "listen", "consider", "remember",
    "imagine", "try", "grow", "wake", "read", "check", "ask", "tell", "leave",
    "let", "give", "take", "do", "don't", "dont", "never", "always", "just",
    "please", "shut", "face", "admit",
}

_WORD_RE = re.compile(r"[a-z']+", re.IGNORECASE)
_SENT_SPLIT_RE = re.compile(r"[.!?]+")


# ---------------------------------------------------------------------------
# NRC / demo affect lexicon
# ---------------------------------------------------------------------------
# License-clean fallback ONLY. This is a small, hand-authored affect list for
# this repo — NOT the NRC Emotion Lexicon. See data/lexicons/README.md. Values:
# ('emotion', is_negative_affect).
DEMO_AFFECT_LEXICON: dict[str, bool] = {
    # negative affect
    "alone": True, "lonely": True, "miserable": True, "regret": True,
    "empty": True, "hollow": True, "broken": True, "bitter": True,
    "selfish": True, "depressed": True, "depression": True, "desperate": True,
    "afraid": True, "fear": True, "die": True, "death": True, "extinct": True,
    "extinction": True, "collapse": True, "crisis": True, "pain": True,
    "painful": True, "hate": True, "worthless": True, "naive": True,
    "immature": True, "brainwashed": True, "doom": True, "frail": True,
    "spiral": True, "warn": True, "threat": True, "suffer": True, "crack": True,
    # positive / non-negative affect
    "happy": False, "love": False, "joy": False, "grateful": False,
    "calm": False, "hope": False, "proud": False, "relief": False,
    "satisfaction": False, "satisfied": False, "peace": False, "kind": False,
}

_LEXICON_CACHE: Optional[tuple[dict, str]] = None


def load_affect_lexicon() -> tuple[dict, str]:
    """Return (lexicon, source_label). Uses NRC file if present, else demo list.

    NRC file format is 'word<TAB>emotion<TAB>0|1' with one row per (word,
    emotion). We collapse to word -> is_negative_affect using the negative,
    fear, sadness, anger, and disgust categories.
    """
    global _LEXICON_CACHE
    if _LEXICON_CACHE is not None:
        return _LEXICON_CACHE
    if _NRC_PATH.exists():
        neg_cats = {"negative", "fear", "sadness", "anger", "disgust"}
        lex: dict[str, bool] = {}
        for line in _NRC_PATH.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            word, emotion, flag = parts[0].lower(), parts[1].lower(), parts[2].strip()
            if flag != "1":
                continue
            is_neg = emotion in neg_cats
            # Any emotional association counts toward emotion_density; negative
            # categories additionally count toward negemo_density.
            lex[word] = lex.get(word, False) or is_neg
        _LEXICON_CACHE = (lex, "nrc")
    else:
        _LEXICON_CACHE = (DEMO_AFFECT_LEXICON, "demo-fallback")
    return _LEXICON_CACHE


# ---------------------------------------------------------------------------
# Tokenization helpers
# ---------------------------------------------------------------------------
def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _WORD_RE.findall(text)]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT_SPLIT_RE.split(text) if s.strip()]


def _safe_ratio(num: float, den: float) -> float:
    return (num / den) if den else 0.0


# ---------------------------------------------------------------------------
# Feature computation
# ---------------------------------------------------------------------------
def compute_features(text: str) -> dict:
    """Compute the Layer-1 feature vector for a single item's text."""
    lex, lex_source = load_affect_lexicon()
    tokens = tokenize(text)
    n_tokens = len(tokens)
    norm = " ".join(tokens)

    pron = [t for t in tokens if t in ALL_PRONOUNS]
    n_pron = len(pron)
    first = sum(1 for t in pron if t in FIRST_PERSON)
    second = sum(1 for t in pron if t in SECOND_PERSON)
    third = sum(1 for t in pron if t in THIRD_PERSON)

    hedge = sum(1 for t in tokens if t in HEDGE_WORDS)
    hedge += sum(norm.count(p) for p in HEDGE_PHRASES)

    emo_hits = sum(1 for t in tokens if t in lex)
    neg_hits = sum(1 for t in tokens if lex.get(t) is True)

    sents = sentences(text)
    n_sents = len(sents)
    # The sentence splitter strips terminal punctuation, so count '?' directly
    # from the raw text as the authoritative question signal.
    questions = text.count("?")
    imperatives = sum(1 for s in sents if _is_imperative(s))

    features = {
        "token_count": n_tokens,
        "hedging_density": round(_safe_ratio(hedge, n_tokens), 6),
        "first_person_ratio": round(_safe_ratio(first, n_pron), 6),
        "second_person_ratio": round(_safe_ratio(second, n_pron), 6),
        "third_person_ratio": round(_safe_ratio(third, n_pron), 6),
        "second_person_density": round(_safe_ratio(second, n_tokens), 6),
        "emotion_density": round(_safe_ratio(emo_hits, n_tokens), 6),
        "negemo_density": round(_safe_ratio(neg_hits, n_tokens), 6),
        "question_ratio": round(_safe_ratio(questions, max(n_sents, 1)), 6),
        "imperative_ratio": round(_safe_ratio(imperatives, max(n_sents, 1)), 6),
        "lexicon": lex_source,
    }
    features["triage_score"] = round(_triage_score(features), 6)
    return features


def _is_imperative(sentence: str) -> bool:
    """Heuristic: a non-question sentence whose first word is an imperative lead.

    Documented approximation — English imperatives lack an overt subject, so we
    proxy with a curated lead-verb list. Used only for descriptive stats and
    triage, never for pattern classification.
    """
    words = tokenize(sentence)
    if not words:
        return False
    if sentence.strip().endswith("?"):
        return False
    return words[0] in IMPERATIVE_LEADS


def _triage_score(f: dict) -> float:
    """Composite 0..1 priority for Layer-2, higher = more likely to reward
    annotation. Weighted blend of second-person addressing, negative-affect
    loading, rhetorical questioning, imperatives, and emotion. This is a
    TRIAGE/stratification signal only — it does not assert any pattern is
    present. Weights are transparent and tunable.
    """
    score = (
        0.30 * min(f["second_person_density"] * 6, 1.0)
        + 0.25 * min(f["negemo_density"] * 6, 1.0)
        + 0.15 * min(f["question_ratio"], 1.0)
        + 0.15 * min(f["imperative_ratio"], 1.0)
        + 0.15 * min(f["emotion_density"] * 5, 1.0)
    )
    return max(0.0, min(score, 1.0))


# ---------------------------------------------------------------------------
# Batch: compute + persist features for all items lacking them
# ---------------------------------------------------------------------------
def run(conn) -> int:
    """Compute and store features for every item without a features row.

    Returns the number of items processed. Idempotent.
    """
    rows = conn.execute(
        """
        SELECT i.id, i.text FROM items i
        LEFT JOIN features f ON f.item_id = i.id
        WHERE f.item_id IS NULL
        """
    ).fetchall()
    now = int(time.time())
    processed = 0
    for row in rows:
        f = compute_features(row["text"])
        conn.execute(
            """
            INSERT INTO features (item_id, token_count, hedging_density,
                first_person_ratio, second_person_ratio, third_person_ratio,
                second_person_density, emotion_density, negemo_density,
                question_ratio, imperative_ratio, triage_score, computed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(item_id) DO NOTHING
            """,
            (
                row["id"], f["token_count"], f["hedging_density"],
                f["first_person_ratio"], f["second_person_ratio"],
                f["third_person_ratio"], f["second_person_density"],
                f["emotion_density"], f["negemo_density"], f["question_ratio"],
                f["imperative_ratio"], f["triage_score"], now,
            ),
        )
        processed += 1
    conn.commit()
    return processed
