"""Minimal Flask dashboard for the local CTI pipeline.

Serves a small article-list UI and a JSON API backed by the SQLite database
produced by the pipeline. This module is intentionally minimal: it exposes
only a health check and a read-only article listing.

Run with:  python -m dashboard.app
Override the listen port with the CTI_DASHBOARD_PORT environment variable.
"""

from __future__ import annotations

import os

import yaml
from flask import Flask, jsonify, request, send_from_directory

from pipeline.storage import ArticleDB

# Directory of this module (used to locate index.html) and the repo root.
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)

app = Flask(__name__)


def _db_path():
    """Resolve the SQLite database path from config.yaml, with a default."""
    config_path = os.path.join(_ROOT, "config.yaml")
    default = os.path.join(_ROOT, "data", "articles.db")
    if not os.path.exists(config_path):
        return default
    with open(config_path, "r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}
    rel = config.get("storage", {}).get("db_path", "data/articles.db")
    return rel if os.path.isabs(rel) else os.path.join(_ROOT, rel)


@app.route("/api/health")
def health():
    """Liveness probe.

    Returns:
        JSON ``{"status": "ok"}`` with HTTP 200 when the service is up.
    """
    return jsonify({"status": "ok"})


@app.route("/api/articles")
def articles():
    """Return recent stored articles as JSON.

    Reads articles from the SQLite database (read-only) and returns them as a
    JSON list, most recent first. Accepts an optional ``limit`` query param.

    Returns:
        A Flask JSON response containing a list of article objects.
    """
    try:
        limit = int(request.args.get("limit", 50))
    except (TypeError, ValueError):
        limit = 50

    db = ArticleDB(_db_path())
    try:
        return jsonify(db.list_articles(limit=limit))
    finally:
        db.close()


@app.route("/")
def index():
    """Serve the static single-page article list UI."""
    return send_from_directory(_HERE, "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("CTI_DASHBOARD_PORT", 5000))
    app.run(host="127.0.0.1", port=port)
