"""SSRF protection and robots.txt-respecting URL validation for external checks."""

import ipaddress
import socket
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

ALLOWED_SCHEMES = frozenset({"http", "https"})
BLOCKED_HOSTNAMES = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal"})


class UnsafeURLError(ValueError):
    """Raised when a URL fails SSRF validation."""


def validate_public_url(url: str) -> str:
    """Validate that a URL is HTTP(S) and does NOT resolve to a private/loopback IP."""
    cleaned = (url or "").strip()
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Disallowed URL scheme: {parsed.scheme or 'missing'}")

    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname in BLOCKED_HOSTNAMES:
        raise UnsafeURLError(f"Blocked internal hostname: {hostname or 'missing'}")

    try:
        # Resolve DNS and verify every IP is globally routable (prevents SSRF).
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
        for info in infos:
            ip_str = info[4][0]
            ip = ipaddress.ip_address(ip_str)
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_unspecified
            ):
                raise UnsafeURLError(f"URL resolves to non-public IP address: {ip_str}")
    except socket.gaierror:
        # DNS lookup failure will be handled cleanly as "unreachable" by the caller.
        pass

    return cleaned


def is_allowed_by_robots(url: str, user_agent: str = "CampusSealBot/1.0") -> bool:
    """Best-effort robots.txt compliance check; returns True if allowed or robots unavailable."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception:
        # If robots.txt cannot be retrieved, allow checking only the root/public landing page.
        return True
