"""Local CTI pipeline package.

Modules:
    collect    -- fetch and de-duplicate articles from RSS/Atom feeds.
    summarize  -- summarize articles with a local Ollama model.
    enrich     -- extract CVE identifiers and optionally check KEV status.
    storage    -- SQLite persistence for articles and CVEs.
    run        -- orchestration entry point tying the stages together.
"""
