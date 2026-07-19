"""Persistence stage.

Stores articles and extracted CVEs in a local SQLite database. Only two
tables are managed here: ``articles`` and ``cves``.
"""

from __future__ import annotations

import sqlite3


class ArticleDB:
    """Thin SQLite wrapper for storing articles and CVEs."""

    def __init__(self, db_path):
        """Open (or create) the SQLite database at ``db_path``.

        Args:
            db_path: Filesystem path to the SQLite database file.
        """
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        # Enforce declared foreign keys (SQLite leaves this off by default),
        # so ON DELETE CASCADE on the cves table takes effect.
        self.conn.execute("PRAGMA foreign_keys = ON")

    def init_schema(self):
        """Create the ``articles`` and ``cves`` tables if they do not exist."""
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id          INTEGER PRIMARY KEY,
                title       TEXT,
                url         TEXT UNIQUE,
                source      TEXT,
                published   TEXT,
                summary     TEXT,
                llm_summary TEXT
            );

            CREATE TABLE IF NOT EXISTS cves (
                id         INTEGER PRIMARY KEY,
                article_id INTEGER NOT NULL,
                cve_id     TEXT NOT NULL,
                in_kev     INTEGER DEFAULT 0,
                UNIQUE(article_id, cve_id),
                FOREIGN KEY(article_id) REFERENCES articles(id) ON DELETE CASCADE
            );
            """
        )
        self.conn.commit()

    def insert_article(self, article):
        """Insert a single article row (and any associated CVE rows).

        Articles are de-duplicated on ``url`` via ``INSERT OR IGNORE``; a
        repeated URL returns the existing row id without creating a duplicate.
        Any CVEs under the article's ``cves`` key are inserted into the ``cves``
        table and linked to the article.

        Args:
            article: An article dict, ideally already summarized and enriched.
                Recognized keys: title, url, source, published, summary,
                llm_summary, and an optional ``cves`` list of dicts with
                ``cve_id`` and optional ``in_kev``.

        Returns:
            The row id of the inserted (or pre-existing) article.
        """
        cursor = self.conn.execute(
            """
            INSERT OR IGNORE INTO articles
                (title, url, source, published, summary, llm_summary)
            VALUES (:title, :url, :source, :published, :summary, :llm_summary)
            """,
            {
                "title": article.get("title"),
                "url": article.get("url"),
                "source": article.get("source"),
                "published": article.get("published"),
                "summary": article.get("summary"),
                "llm_summary": article.get("llm_summary"),
            },
        )

        if cursor.lastrowid and cursor.rowcount:
            article_id = cursor.lastrowid
        else:
            row = self.conn.execute(
                "SELECT id FROM articles WHERE url = ?", (article.get("url"),)
            ).fetchone()
            article_id = row["id"] if row else None

        if article_id is not None:
            for cve in article.get("cves", []):
                self.conn.execute(
                    """
                    INSERT OR IGNORE INTO cves (article_id, cve_id, in_kev)
                    VALUES (?, ?, ?)
                    """,
                    (article_id, cve.get("cve_id"), int(cve.get("in_kev", 0))),
                )

        self.conn.commit()
        return article_id

    def list_articles(self, limit=50):
        """Return the most recent articles as a list of dicts.

        Articles are ordered newest first (by published timestamp, then by
        insertion id as a tie-breaker) and capped at ``limit`` rows. Each
        article dict includes its associated CVE identifiers under ``cves``.

        Args:
            limit: Maximum number of articles to return.

        Returns:
            A list of article dicts, newest first.
        """
        rows = self.conn.execute(
            """
            SELECT id, title, url, source, published, summary, llm_summary
            FROM articles
            ORDER BY published DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        articles = []
        for row in rows:
            article = dict(row)
            cve_rows = self.conn.execute(
                "SELECT cve_id, in_kev FROM cves WHERE article_id = ?",
                (row["id"],),
            ).fetchall()
            article["cves"] = [dict(c) for c in cve_rows]
            articles.append(article)
        return articles

    def close(self):
        """Close the underlying database connection."""
        self.conn.close()
