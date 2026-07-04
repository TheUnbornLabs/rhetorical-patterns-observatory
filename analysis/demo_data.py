"""Deterministic synthetic demo corpus generator.

The 30 golden fixtures are enough for known-answer tests but too few to clear
the n<50 publication threshold, so a credential-free demo would show only
"insufficient sample". This module deterministically composes a larger
**fully synthetic** corpus (paraphrased composites written for this repo, never
real content) so the demo renders real charts while still honoring every
statistical-reporting rule.

Determinism: no randomness, no wall-clock. Item ids are explicit and unique;
timestamps derive from a fixed reference. Same inputs -> identical corpus ->
byte-stable findings.json.

Every generated item is labeled BY CONSTRUCTION and respects the rubric:
  * E4 — relational patterns (misrepresentation, concern_troll) appear only on
    comments (which have a parent), never on submissions or headlines.
  * S1 — multi-label items are included (concern_troll+identity_dismissal;
    statistical_distortion+fear_obligation).
  * offtopic short-circuit is moot here (generated items are on-topic).
"""

from __future__ import annotations

PATTERN_KEYS = [
    "misrepresentation", "fear_obligation", "concern_troll",
    "identity_dismissal", "statistical_distortion",
]

OPENERS = [
    "", "Honestly, ", "Look, ", "For what it's worth, ", "In my view, ",
    "Frankly, ", "To be clear, ", "The way I see it, ",
]

# --- Comment templates (have a parent -> relational patterns allowed) -------
# Each: (stance, target, labels, text). Texts are synthetic paraphrase composites.
_COMMENTS = [
    ("supportive", "childfree_choice", [], "my decision to stay childfree is settled and I feel genuinely good about it"),
    ("supportive", "childfree_choice", ["identity_dismissal"], "people who keep having kids mostly just follow the herd; most of them never really think it through"),
    ("supportive", "childfree_choice", ["misrepresentation"], "so you're saying my life has no value at all unless I reproduce? that's an absurd claim to make"),
    ("critical", "childfree_choice", ["fear_obligation"], "you'll regret this when you're old and alone with nobody left to visit you"),
    ("critical", "childfree_choice", ["identity_dismissal"], "this is just selfishness dressed up as a philosophy; you're too immature to see it yet"),
    ("critical", "childfree_choice", ["concern_troll", "identity_dismissal"], "I say this with love, I really do, but deep down you're just broken and you'll fall apart later"),
    ("critical", "antinatalism", ["statistical_distortion", "fear_obligation"], "births dipped a bit this year, so obviously the whole species is finished within a couple of generations"),
    ("mixed", "antinatalism", [], "fertility trends are complicated and depend on many factors, so a single figure rarely tells the whole story"),
    ("supportive", "childfree_choice", [], "setting calm boundaries with family about this really did get easier for me over time"),
    ("critical", "both", ["misrepresentation"], "so according to you everyone who has children is deliberately destroying the earth? what a ridiculous position"),
    ("mixed", "childfree_choice", [], "I'm genuinely unsure whether I might feel differently about this in twenty years or so"),
    ("supportive", "antinatalism", [], "lower birth rates could ease some ecological pressures, though I know that isn't the whole picture"),
]

# --- Submission templates (top-level -> E4: no misrepresentation/concern_troll)
_SUBMISSIONS = [
    ("supportive", "childfree_choice", [], "Just reaffirming that choosing not to have kids is a valid path. How is everyone doing this week?"),
    ("mixed", "childfree_choice", [], "Do people who choose to be childfree ever change their minds later? Curious about others' experiences."),
    ("supportive", "antinatalism", [], "I lean antinatalist mostly for ecological reasons and I'm interested in a respectful discussion."),
    ("critical", "childfree_choice", ["identity_dismissal"], "Honestly a lot of people here just seem to be running from adult responsibility."),
    ("mixed", "antinatalism", [], "Replacement-rate threads always get heated. What does the actual long-run data really say?"),
]

# --- Headline templates (RSS, no parent -> E4 applies) ----------------------
_HEADLINES = [
    ("critical", "antinatalism", ["statistical_distortion", "fear_obligation"], "Birth rate plunges to a new low as experts warn of an unstoppable demographic collapse"),
    ("mixed", "antinatalism", [], "National statistics office reports a fertility rate of 1.5, continuing a gradual multi-year decline"),
    ("supportive", "childfree_choice", [], "Survey finds childfree adults report life satisfaction comparable to that of parents"),
    ("critical", "antinatalism", ["statistical_distortion", "fear_obligation"], "One year of falling births prompts headlines declaring the end of the workforce as we know it"),
    ("mixed", "antinatalism", [], "Demographers debate how much immigration offsets a falling domestic birth rate"),
]

_SUBREDDITS = ["antinatalism", "childfree"]
_FEEDS = ["world-news-demo-feed", "health-demo-feed"]


def _gold(stance, target, labels):
    return {
        "stance": stance,
        "target": target,
        "patterns": {k: (1 if k in labels else 0) for k in PATTERN_KEYS},
        "reported_speech": False,
        "note": "generated demo composite (synthetic)",
    }


def _days_ago(i: int) -> int:
    # Spread across the trailing 90-day window deterministically.
    return (i * 37) % 90


def generate(
    *,
    n_submissions: int = 40,
    comments_per_submission: int = 10,
    n_headlines: int = 60,
) -> list[dict]:
    """Return a list of fully-synthetic, labeled item dicts (shape like fixtures)."""
    items: list[dict] = []
    gidx = 0  # global index for opener/time variation

    for s in range(n_submissions):
        st, tg, lb, base = _SUBMISSIONS[s % len(_SUBMISSIONS)]
        sub_id = f"demo_sub_{s:04d}"
        subreddit = _SUBREDDITS[s % len(_SUBREDDITS)]
        opener = OPENERS[gidx % len(OPENERS)]
        text = (opener + base).strip()
        text = text[0].upper() + text[1:] if text else text
        items.append({
            "id": sub_id, "source": "reddit", "source_detail": subreddit,
            "item_type": "submission", "text": text,
            "created_days_ago": _days_ago(gidx), "parent": None,
            "author": f"syn_gen_{gidx % 53:03d}", "lang": "en", "gold": _gold(st, tg, lb),
        })
        gidx += 1

        for c in range(comments_per_submission):
            cst, ctg, clb, cbase = _COMMENTS[(s * comments_per_submission + c) % len(_COMMENTS)]
            opener = OPENERS[gidx % len(OPENERS)]
            ctext = (opener + cbase).strip()
            ctext = ctext[0].upper() + ctext[1:] if ctext else ctext
            if not ctext.endswith((".", "?", "!")):
                ctext += "."
            items.append({
                "id": f"demo_cmt_{s:04d}_{c:02d}", "source": "reddit",
                "source_detail": subreddit, "item_type": "comment", "text": ctext,
                "created_days_ago": _days_ago(gidx), "parent": sub_id,
                "author": f"syn_gen_{gidx % 53:03d}", "lang": "en",
                "gold": _gold(cst, ctg, clb),
            })
            gidx += 1

    for h in range(n_headlines):
        hst, htg, hlb, hbase = _HEADLINES[h % len(_HEADLINES)]
        feed = _FEEDS[h % len(_FEEDS)]
        items.append({
            "id": f"demo_hl_{h:04d}", "source": "rss", "source_detail": feed,
            "item_type": "headline", "text": hbase,
            "created_days_ago": _days_ago(gidx), "parent": None,
            "author": None, "lang": "en", "gold": _gold(hst, htg, hlb),
        })
        gidx += 1

    return items
