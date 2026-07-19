"""Article collection stage.

Fetches recent entries from configured RSS/Atom feeds and removes duplicates
before the articles move on to summarization.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

import feedparser


def _entry_datetime(entry):
    """Return a timezone-aware datetime for a feed entry, or None.

    Prefers the published timestamp and falls back to the updated timestamp.
    feedparser exposes these as ``*_parsed`` struct_time values in UTC.
    """
    parsed = getattr(entry, "published_parsed", None) or getattr(
        entry, "updated_parsed", None
    )
    if not parsed:
        return None
    return datetime.fromtimestamp(time.mktime(parsed), tz=timezone.utc)


def fetch_articles(feeds_config, hours_back, max_per_feed):
    """Fetch recent articles from the configured feeds.

    Args:
        feeds_config: Parsed feed definitions (list of feed dicts, each with
            at least ``name`` and ``url``), typically loaded from feeds.yaml.
        hours_back: Only return entries published within this many hours.
        max_per_feed: Cap on the number of entries returned per feed.

    Returns:
        A list of article dicts. Each dict carries a title, URL, source name,
        published timestamp (ISO 8601 string or None), and summary text.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)
    articles = []

    for feed in feeds_config:
        if not feed.get("enabled", True):
            continue

        parsed = feedparser.parse(feed["url"])
        source = feed.get("name", feed["url"])

        count = 0
        for entry in parsed.entries:
            if count >= max_per_feed:
                break

            published = _entry_datetime(entry)
            if published is not None and published < cutoff:
                continue

            articles.append(
                {
                    "title": getattr(entry, "title", "").strip(),
                    "url": getattr(entry, "link", "").strip(),
                    "source": source,
                    "published": published.isoformat() if published else None,
                    "summary": getattr(entry, "summary", "").strip()[:500],
                }
            )
            count += 1

    return articles


def _similar(a, b):
    """Return a 0.0-1.0 similarity ratio between two title strings."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def dedup_articles(articles, threshold=0.75):
    """Remove near-duplicate articles from a collected batch.

    Two articles are treated as duplicates when their URLs match exactly, or
    when their titles have a similarity ratio at or above ``threshold``. The
    first occurrence is kept and later duplicates are dropped.

    Args:
        articles: List of article dicts as returned by ``fetch_articles``.
        threshold: Similarity ratio (0.0-1.0) at or above which two articles
            are treated as duplicates.

    Returns:
        A de-duplicated list of article dicts, preserving input order.
    """
    kept = []
    seen_urls = set()

    for article in articles:
        url = article.get("url") or ""
        if url and url in seen_urls:
            continue

        title = article.get("title") or ""
        is_dup = any(
            title and _similar(title, k.get("title") or "") >= threshold
            for k in kept
        )
        if is_dup:
            continue

        kept.append(article)
        if url:
            seen_urls.add(url)

    return kept
