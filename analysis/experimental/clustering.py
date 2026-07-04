"""Experimental trigram / near-duplicate clustering — UNPUBLISHED (v1).

Purpose: explore whether repeated phrasings ("copypasta") cluster in the
corpus. This is INTENTIONALLY kept out of the published site: common phrases
and boilerplate make the false-positive rate too high to responsibly frame as
"coordination". Coordination/clustering claims are cut from v1 publication.

Guardrails:
  * `run()` returns results in-memory only and NEVER writes to site/data.
  * A module-level PUBLISHABLE = False flag documents the intent; the site
    build asserts nothing from this package reaches findings.json.
"""

from __future__ import annotations

import re
from collections import defaultdict

PUBLISHABLE = False  # Do not surface any of this to the site in v1.

_WORD_RE = re.compile(r"[a-z']+")


def word_trigrams(text: str) -> set[str]:
    toks = _WORD_RE.findall(text.lower())
    return {" ".join(toks[i:i + 3]) for i in range(len(toks) - 2)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / len(a | b)


def run(conn, *, threshold: float = 0.5, min_len: int = 8) -> dict:
    """Cluster items by trigram Jaccard similarity. In-memory only.

    Returns a dict with candidate near-duplicate clusters and a loud caveat.
    Never persists or publishes anything.
    """
    rows = conn.execute("SELECT id, text FROM items").fetchall()
    grams = {}
    for r in rows:
        tg = word_trigrams(r["text"])
        if len(tg) >= min_len:
            grams[r["id"]] = tg

    ids = list(grams.keys())
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        parent[find(x)] = find(y)

    # O(n^2) pairwise — fine for exploratory local runs; not a production join.
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if jaccard(grams[ids[i]], grams[ids[j]]) >= threshold:
                union(ids[i], ids[j])

    clusters = defaultdict(list)
    for i in ids:
        clusters[find(i)].append(i)
    candidate = [members for members in clusters.values() if len(members) > 1]

    return {
        "publishable": PUBLISHABLE,
        "threshold": threshold,
        "n_candidate_clusters": len(candidate),
        "clusters": candidate,
        "caveat": "EXPERIMENTAL and UNPUBLISHED. Common phrasing inflates the "
                  "false-positive rate; this is NOT evidence of coordination and "
                  "must not be surfaced to the site in v1.",
    }
