"""YouTube collector — BUILT BUT DISABLED BY DEFAULT.

ToS posture: official YouTube Data API v3 only, authenticated. No scraping.
This module is intentionally inert unless BOTH conditions hold:
  * env YOUTUBE_ENABLED == "true", and
  * YOUTUBE_API_KEY is set.
Otherwise `collect()` raises, so a stray pipeline flag cannot start pulling
YouTube data without an explicit, documented opt-in (see README "Enabling
YouTube"). Comments would be treated exactly like Reddit comments: English
only, author identifiers hashed for dedup, raw text purged at 180 days, never
redistributed.
"""

from __future__ import annotations

import time
from typing import Optional

from analysis import storage
from collector._common import detect_language, load_env, require_salt

# Demographic/childfree/antinatalism search seeds; refine before enabling.
DEFAULT_QUERIES = ["antinatalism", "childfree", "declining birth rate"]


def _enabled(env: dict) -> bool:
    return str(env.get("YOUTUBE_ENABLED", "false")).lower() == "true" and bool(
        env.get("YOUTUBE_API_KEY")
    )


def collect(
    conn,
    *,
    env: Optional[dict] = None,
    queries: Optional[list[str]] = None,
    max_videos: int = 25,
    max_comments_per_video: int = 100,
) -> dict:
    """Collect YouTube comments via Data API v3. Disabled unless opted in."""
    env = env or load_env()
    if not _enabled(env):
        raise SystemExit(
            "YouTube collector is disabled. Set YOUTUBE_ENABLED=true and "
            "YOUTUBE_API_KEY in .env to enable it (see README 'Enabling YouTube')."
        )
    try:
        from googleapiclient.discovery import build  # type: ignore
    except ImportError as exc:  # pragma: no cover - live only
        raise SystemExit(
            "google-api-python-client is required: pip install google-api-python-client"
        ) from exc

    salt = require_salt(env)
    yt = build("youtube", "v3", developerKey=env["YOUTUBE_API_KEY"])
    queries = queries or DEFAULT_QUERIES
    stored = {"n": 0, "skipped_lang": 0}

    for query in queries:
        search = yt.search().list(q=query, part="id", type="video",
                                  maxResults=min(max_videos, 50)).execute()
        for item in search.get("items", []):
            video_id = item["id"].get("videoId")
            if not video_id:
                continue
            try:
                threads = yt.commentThreads().list(
                    part="snippet", videoId=video_id,
                    maxResults=min(max_comments_per_video, 100), textFormat="plainText",
                ).execute()
            except Exception:
                continue
            for thread in threads.get("items", []):
                snip = thread["snippet"]["topLevelComment"]["snippet"]
                text = (snip.get("textDisplay") or "").strip()
                if not text:
                    continue
                lang = detect_language(text)
                if lang != "en":
                    stored["skipped_lang"] += 1
                    continue
                author = snip.get("authorChannelId", {}).get("value")
                storage.upsert_item(
                    conn,
                    text=text,
                    source="youtube",
                    source_detail=f"video:{video_id}",
                    item_type="comment",
                    created_utc=int(time.time()),
                    parent_id=None,
                    author_hash=storage.hash_author(author, salt),
                    lang=lang,
                    window_label=f"yt:{query}",
                )
                stored["n"] += 1

    conn.commit()
    return stored
