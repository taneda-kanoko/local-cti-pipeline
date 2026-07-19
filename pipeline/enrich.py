"""Enrichment stage (optional).

Extracts CVE identifiers from article text and optionally checks whether a
given CVE appears on the CISA Known Exploited Vulnerabilities (KEV) catalog.
"""

from __future__ import annotations

import re
import sys

import requests

# Matches identifiers like CVE-2024-12345 (year, then 4+ digit sequence).
_CVE_PATTERN = re.compile(r"CVE-\d{4}-\d{4,}", re.IGNORECASE)

# Public CISA KEV catalog (JSON feed).
_KEV_URL = (
    "https://www.cisa.gov/sites/default/files/feeds/"
    "known_exploited_vulnerabilities.json"
)

# Lazily populated set of KEV CVE identifiers, shared across calls.
_kev_cache = None


def extract_cves(text):
    """Extract CVE identifiers from a block of text.

    Args:
        text: Article title/body text to scan.

    Returns:
        A list of unique, upper-cased CVE identifier strings
        (e.g. ``CVE-2024-12345``), in order of first appearance.
    """
    if not text:
        return []

    seen = set()
    result = []
    for match in _CVE_PATTERN.findall(text):
        cve = match.upper()
        if cve not in seen:
            seen.add(cve)
            result.append(cve)
    return result


def _load_kev(timeout=30):
    """Fetch and cache the set of KEV CVE identifiers.

    Returns:
        A set of upper-cased CVE identifier strings. Returns an empty set if
        the catalog cannot be fetched.
    """
    global _kev_cache
    if _kev_cache is not None:
        return _kev_cache

    try:
        response = requests.get(_KEV_URL, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        _kev_cache = {
            item["cveID"].upper()
            for item in data.get("vulnerabilities", [])
            if item.get("cveID")
        }
    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"warning: could not load KEV catalog: {exc}", file=sys.stderr)
        _kev_cache = set()

    return _kev_cache


def check_kev(cve_id):
    """Check whether a CVE is listed in the KEV catalog.

    Args:
        cve_id: A CVE identifier string.

    Returns:
        True if the CVE is present in the KEV catalog, otherwise False.
    """
    if not cve_id:
        return False
    return cve_id.upper() in _load_kev()
