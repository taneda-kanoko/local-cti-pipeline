"""Pipeline orchestration entry point.

Ties the stages together: load config and feeds, collect and de-duplicate
articles, summarize them locally, optionally enrich with CVE/KEV data, and
persist the results to SQLite.

Run with:  python -m pipeline.run
"""

from __future__ import annotations

import sys

import yaml

from pipeline.collect import dedup_articles, fetch_articles
from pipeline.enrich import check_kev, extract_cves
from pipeline.storage import ArticleDB
from pipeline.summarize import summarize_with_ollama

CONFIG_PATH = "config.yaml"
FEEDS_PATH = "feeds.yaml"


def _load_yaml(path):
    """Load and return a parsed YAML document from ``path``."""
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _enrich_article(article):
    """Attach a ``cves`` list to an article, shaped for storage.

    Scans the article's title, RSS summary, and LLM summary for CVE ids and
    turns each into a ``{"cve_id", "in_kev"}`` dict expected by ArticleDB.
    """
    text = " ".join(
        filter(
            None,
            (
                article.get("title"),
                article.get("summary"),
                article.get("llm_summary"),
            ),
        )
    )
    article["cves"] = [
        {"cve_id": cve, "in_kev": int(check_kev(cve))}
        for cve in extract_cves(text)
    ]
    return article


def main():
    """Run one full collect -> summarize -> enrich -> store cycle.

    Loads configuration and feed definitions, then drives each pipeline stage
    in order and writes the finished articles to the database.

    Returns:
        A process exit code (0 on success).
    """
    config = _load_yaml(CONFIG_PATH)
    feeds_config = _load_yaml(FEEDS_PATH).get("feeds", [])

    collection = config.get("collection", {})
    articles = fetch_articles(
        feeds_config,
        hours_back=collection.get("hours_back", 24),
        max_per_feed=collection.get("max_per_feed", 20),
    )
    articles = dedup_articles(
        articles, threshold=collection.get("dedup_threshold", 0.75)
    )
    print(f"collected {len(articles)} article(s)", file=sys.stderr)

    db = ArticleDB(config.get("storage", {}).get("db_path", "data/articles.db"))
    try:
        db.init_schema()
        for article in articles:
            summarize_with_ollama(article, config)
            _enrich_article(article)
            db.insert_article(article)
    finally:
        db.close()

    print("done", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
