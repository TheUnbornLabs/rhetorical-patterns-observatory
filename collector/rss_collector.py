"""News RSS collector (secondary source).

ToS posture: reads only PUBLIC RSS feeds via the feed's own advertised
endpoint. Stores headline + summary only. No article-body scraping, no HTML
scraping of any site. Non-English items are counted and skipped.

Feeds are birth-rate / demographic coverage from mainstream outlets. Adjust the
DEFAULT_FEEDS list to the outlets you are entitled to consume.
"""

from __future__ import annotations

import time
from typing import Iterable, Optional

from analysis import storage
from collector._common import detect_language, load_env

# Public demographic/birth-rate coverage feeds. These are illustrative; verify
# each outlet's terms permit RSS consumption for research before enabling.
DEFAULT_FEEDS: list[dict] = [
    {"name": "reuters-world", "url": "https://www.reutersagency.com/feed/?best-topics=world"},
    {"name": "guardian-world", "url": "https://www.theguardian.com/world/rss"},
    {"name": "dw-top", "url": "https://rss.dw.com/rdf/rss-en-top"},
    {"name": "bbc-health", "url": "http://feeds.bbci.co.uk/news/health/rss.xml"},
]

# Only keep items whose headline/summary mention demographic themes, to keep the
# feed on-topic without scraping. Deliberately broad; refine as needed.
TOPIC_TERMS = (
    "birth rate", "birthrate", "fertility", "childfree", "child-free",
    "childless", "antinatal", "natalist", "demographic", "population decline",
    "replacement rate", "aging population", "ageing population",
)


def _is_on_topic(text: str) -> bool:
    low = text.lower()
    return any(term in low for term in TOPIC_TERMS)


def collect(
    conn,
    *,
    feeds: Optional[Iterable[dict]] = None,
    env: Optional[dict] = None,
    max_items_per_feed: int = 200,
) -> dict:
    """Fetch configured RSS feeds and store on-topic English headline+summary.

    Requires `feedparser`. Returns a summary dict. Language and dedup skips are
    logged to coverage_log per feed for sampling honesty.
    """
    try:
        import feedparser  # type: ignore
    except ImportError as exc:  # pragma: no cover - exercised only live
        raise SystemExit(
            "feedparser is required for RSS collection: pip install feedparser"
        ) from exc

    env = env or load_env()
    feeds = list(feeds or DEFAULT_FEEDS)
    now = int(time.time())
    totals = {"retrieved": 0, "skipped_lang": 0, "skipped_offtopic": 0}

    for feed in feeds:
        parsed = feedparser.parse(feed["url"])
        retrieved = skipped_lang = skipped_offtopic = 0
        for entry in parsed.entries[:max_items_per_feed]:
            title = (getattr(entry, "title", "") or "").strip()
            summary = (getattr(entry, "summary", "") or "").strip()
            text = (title + ". " + summary).strip(". ").strip()
            if not text:
                continue
            if not _is_on_topic(text):
                skipped_offtopic += 1
                continue
            lang = detect_language(text)
            if lang != "en":
                skipped_lang += 1
                continue
            # RSS entries have no personal author we retain; author_hash stays None.
            published = getattr(entry, "published_parsed", None)
            created = int(time.mktime(published)) if published else now
            storage.upsert_item(
                conn,
                text=text,
                source="rss",
                source_detail=feed["name"],
                item_type="headline",
                created_utc=created,
                parent_id=None,
                author_hash=None,
                lang=lang,
                window_label="rss-latest",
            )
            retrieved += 1

        storage.log_coverage(
            conn,
            source="rss",
            source_detail=feed["name"],
            window_label="rss-latest",
            requested=len(parsed.entries),
            retrieved=retrieved,
            skipped_lang=skipped_lang,
            note=f"skipped_offtopic={skipped_offtopic}",
        )
        totals["retrieved"] += retrieved
        totals["skipped_lang"] += skipped_lang
        totals["skipped_offtopic"] += skipped_offtopic

    conn.commit()
    return totals
