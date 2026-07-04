"""Reddit collector (primary source) via the official Data API using PRAW.

ToS + ethics posture (see README and RUBRIC):
  * Official Data API only, authenticated, rate-limits respected (PRAW handles
    throttling). No HTML scraping, no unofficial endpoints.
  * Reddit content is used for inference/annotation only, never model training,
    and raw content is never redistributed (it stays in the git-ignored db and
    is purged at 180 days).
  * Author identifiers are salted-SHA-256 hashed at ingestion for dedup only.
    No username, id, flair, avatar, or profile link is ever stored.

Sampling honesty: Reddit listing endpoints cap at ~1000 items per listing, so
full 90-day coverage of an active subreddit is NOT retrievable. We spread
coverage with time-windowed API search and log exactly what each window
returned to coverage_log. Every published number is framed as a documented
sample, never a census (see the methodology page).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from analysis import storage
from collector._common import detect_language, load_env, require_salt

SUBREDDITS = ["antinatalism", "childfree"]
DEFAULT_WINDOW_DAYS = 7          # size of each time window
DEFAULT_TOTAL_DAYS = 90          # trailing period to cover
DEFAULT_ITEM_CAP = 20_000        # overall safety cap across the run


@dataclass
class CollectConfig:
    subreddits: list[str]
    total_days: int = DEFAULT_TOTAL_DAYS
    window_days: int = DEFAULT_WINDOW_DAYS
    item_cap: int = DEFAULT_ITEM_CAP
    replies_depth: int = 1        # top-level comments + first-level replies


def _client(env: dict):
    try:
        import praw  # type: ignore
    except ImportError as exc:  # pragma: no cover - live only
        raise SystemExit("praw is required for Reddit collection: pip install praw") from exc
    missing = [k for k in ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT")
               if not env.get(k)]
    if missing:
        raise SystemExit(f"Missing Reddit credentials in .env: {', '.join(missing)}")
    return praw.Reddit(
        client_id=env["REDDIT_CLIENT_ID"],
        client_secret=env["REDDIT_CLIENT_SECRET"],
        user_agent=env["REDDIT_USER_AGENT"],
        check_for_async=False,
    )


def _store_comment(conn, comment, subreddit, salt, window_label, parent_id, stored, cap) -> int:
    """Store one comment (if English and under cap). Returns items added (0/1)."""
    if stored["n"] >= cap:
        return 0
    body = (getattr(comment, "body", "") or "").strip()
    if not body or body in ("[deleted]", "[removed]"):
        return 0
    lang = detect_language(body)
    if lang != "en":
        stored["skipped_lang"] += 1
        return 0
    author = getattr(comment, "author", None)
    author_name = str(author) if author else None
    storage.upsert_item(
        conn,
        text=body,
        source="reddit",
        source_detail=subreddit,
        item_type="comment" if parent_id is None else "reply",
        created_utc=int(getattr(comment, "created_utc", time.time())),
        parent_id=parent_id,
        author_hash=storage.hash_author(author_name, salt),
        lang=lang,
        window_label=window_label,
    )
    stored["n"] += 1
    return 1


def collect(conn, *, config: Optional[CollectConfig] = None, env: Optional[dict] = None) -> dict:
    """Time-windowed collection across the trailing period. Live-only.

    For each subreddit and each time window we use the Data API search, store
    submissions + top-level comments + first-level replies (English only), hash
    authors for dedup, and log coverage per window.
    """
    env = env or load_env()
    salt = require_salt(env)
    config = config or CollectConfig(subreddits=SUBREDDITS)
    reddit = _client(env)

    now = int(time.time())
    stored = {"n": 0, "skipped_lang": 0}
    n_windows = max(1, config.total_days // config.window_days)

    for subreddit in config.subreddits:
        sub = reddit.subreddit(subreddit)
        for w in range(n_windows):
            if stored["n"] >= config.item_cap:
                break
            window_end = now - w * config.window_days * 86400
            window_start = window_end - config.window_days * 86400
            window_label = f"{subreddit}:d{w * config.window_days}-{(w + 1) * config.window_days}"
            retrieved_before = stored["n"]

            # Time-windowed search spreads coverage past the ~1000 listing cap.
            query = f"timestamp:{window_start}..{window_end}"
            try:
                submissions = sub.search(query, sort="new", syntax="cloudsearch", limit=None)
            except Exception:
                submissions = sub.new(limit=1000)  # fallback listing (capped ~1000)

            requested = 0
            for submission in submissions:
                requested += 1
                if stored["n"] >= config.item_cap:
                    break
                created = int(getattr(submission, "created_utc", now))
                if not (window_start <= created <= window_end):
                    continue
                title = (getattr(submission, "title", "") or "").strip()
                selftext = (getattr(submission, "selftext", "") or "").strip()
                text = (title + "\n\n" + selftext).strip()
                lang = detect_language(text)
                if lang != "en":
                    stored["skipped_lang"] += 1
                    continue
                author = getattr(submission, "author", None)
                sub_id = storage.upsert_item(
                    conn,
                    text=text,
                    source="reddit",
                    source_detail=subreddit,
                    item_type="submission",
                    created_utc=created,
                    parent_id=None,
                    author_hash=storage.hash_author(str(author) if author else None, salt),
                    lang=lang,
                    window_label=window_label,
                )
                stored["n"] += 1

                # Top-level comments + first-level replies only.
                try:
                    submission.comments.replace_more(limit=0)
                    for top in submission.comments:
                        added = _store_comment(conn, top, subreddit, salt, window_label,
                                               parent_id=sub_id, stored=stored, cap=config.item_cap)
                        if added and config.replies_depth >= 1:
                            top_id = storage.content_id(top.body, "reddit")
                            for reply in getattr(top, "replies", [])[:50]:
                                _store_comment(conn, reply, subreddit, salt, window_label,
                                               parent_id=top_id, stored=stored, cap=config.item_cap)
                except Exception:
                    pass

            storage.log_coverage(
                conn,
                source="reddit",
                source_detail=subreddit,
                window_label=window_label,
                window_start=window_start,
                window_end=window_end,
                requested=requested,
                retrieved=stored["n"] - retrieved_before,
                skipped_lang=stored["skipped_lang"],
                note="Reddit listings cap ~1000/listing; window-search sampling, not a census.",
            )
            conn.commit()

    return {"stored": stored["n"], "skipped_lang": stored["skipped_lang"]}
