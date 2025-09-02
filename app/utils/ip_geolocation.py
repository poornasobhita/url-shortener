"""
IP geolocation lookup.

This module provides a helper function to resolve an IP address into a
geographical location using a public API.  If the lookup fails or no
geolocation provider is configured, it returns `None`.

In a real production environment you should cache responses and respect
provider rate limits.  Many providers require API keys and have strict
usage policies; this example uses the free `ip-api.com` service, which
allows a limited number of requests per minute.
"""

from __future__ import annotations

from typing import Optional, Dict
import httpx


async def lookup_ip(ip_address: str) -> Optional[Dict[str, str]]:
    """Lookup geolocation data for an IP address.

    Args:
        ip_address: The IPv4 or IPv6 address to look up.

    Returns:
        A dictionary containing country, region and city if successful,
        otherwise `None`.
    """
    if not ip_address or ip_address.startswith("127.") or ip_address == "::1":
        # Skip localhost addresses
        return None
    url = f"http://ip-api.com/json/{ip_address}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, params={"fields": "country,regionName,city"})
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "success":
                    return {
                        "country": data.get("country"),
                        "region": data.get("regionName"),
                        "city": data.get("city"),
                    }
    except Exception:
        # ignore network errors; we don't want to block redirects
        return None
    return None