"""Summarization stage.

Generates concise summaries of collected articles using a locally hosted
Ollama model. All inference happens locally; no external API is called.
"""

from __future__ import annotations

import requests

# Prompt template used to ask the local model for a short summary.
_SUMMARY_PROMPT = (
    "Summarize the following security article in 3-4 concise sentences. "
    "Focus on what happened, who is affected, and any recommended action. "
    "Respond in plain text only.\n\n"
    "Title: {title}\n\n"
    "Content:\n{content}\n"
)


def call_ollama(prompt, config, timeout=120):
    """Send a single prompt to the local Ollama server and return the reply.

    Uses Ollama's ``/api/generate`` endpoint in non-streaming mode.

    Args:
        prompt: The fully rendered prompt string.
        config: Parsed configuration providing ``ollama.base_url`` and
            ``ollama.model``.
        timeout: Request timeout in seconds.

    Returns:
        The model's text response as a string (stripped).

    Raises:
        requests.RequestException: If the HTTP request fails.
    """
    ollama_config = config["ollama"]
    base_url = ollama_config["base_url"].rstrip("/")
    payload = {
        "model": ollama_config["model"],
        "prompt": prompt,
        "stream": False,
    }

    response = requests.post(
        f"{base_url}/api/generate", json=payload, timeout=timeout
    )
    response.raise_for_status()
    return response.json().get("response", "").strip()


def summarize_with_ollama(article, config):
    """Produce a short summary for a single article.

    Renders the summary prompt from the article's title and text, calls the
    local model, and attaches the result under a ``summary`` key. On failure
    the original article is returned unchanged so the pipeline can continue.

    Args:
        article: An article dict (title, URL, summary/body text, etc.).
        config: Parsed configuration (see ``call_ollama``).

    Returns:
        The article dict augmented with an ``llm_summary`` field.
    """
    timeout = config.get("summarization", {}).get("timeout", 120)
    content = article.get("summary") or article.get("title") or ""
    prompt = _SUMMARY_PROMPT.format(
        title=article.get("title", ""), content=content
    )

    try:
        article["llm_summary"] = call_ollama(prompt, config, timeout=timeout)
    except requests.RequestException:
        article["llm_summary"] = None

    return article
