"""
Simple spam and malware domain filtering.

This module maintains a small in‑memory set of blocked domains to prevent
shortening of URLs that point to known malicious or abusive destinations.
In a production system you would likely integrate with a real threat
intelligence feed or API (e.g. Google Safe Browsing) and update the list
periodically.
"""

import re
from urllib.parse import urlparse
from typing import Set


# A minimal list of example blocked domains.  Extend or replace this with
# a comprehensive list from a trusted source.  Domains should be lower‑case.
BLOCKED_DOMAINS: Set[str] = {
    "malware.test",
    "phishing.test",
    "spam.test",
    "example.bad"
}


def extract_domain(url: str) -> str:
    """Extract the registrable domain from a URL.

    This helper uses `urlparse` to split the URL and then removes any
    subdomains, leaving only the second‑level domain and top‑level domain.
    It does not rely on external libraries and therefore may misclassify
    country TLDs (e.g. `co.uk`).  For a full solution use `tldextract`.
    """
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    # remove port if present
    host = host.split(':')[0]
    parts = host.split('.')
    if len(parts) >= 2:
        # return last two parts as the domain
        return '.'.join(parts[-2:])
    return host


def is_blocked(url: str) -> bool:
    """Return True if the URL's domain is in the blocked list.

    Args:
        url: The URL to check.

    Returns:
        True if the domain or any of its parent domains are in `BLOCKED_DOMAINS`.
    """
    domain = extract_domain(url)
    # Check for exact match or subdomain match
    return domain in BLOCKED_DOMAINS