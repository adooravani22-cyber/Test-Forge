"""Security utilities: URL validation, SSRF IP checks, host allow-listing, and header redaction.

Note on DNS rebinding:
    `validate_destination_ip()` resolves hostnames via `socket.getaddrinfo()` before
    `httpx.AsyncClient` opens the TCP connection. While this blocks direct private/link-local/
    metadata IPs, a sophisticated DNS rebinding attack could return a public IP during
    validation and a private IP at connect time. For an intermediate local/portfolio tool this
    is an acceptable residual risk; production multi-tenant deployments should pin the resolved
    IP at the socket/transport layer.
"""

import ipaddress
import socket
from urllib.parse import urlparse

from app.core.config import settings

SENSITIVE_HEADER_NAMES = {
    "authorization",
    "proxy-authorization",
    "x-api-key",
    "api-key",
    "x-auth-token",
    "cookie",
    "set-cookie",
}

SUPPORTED_URL_SCHEMES = {"http", "https"}
LOCALHOST_NAMES = {"localhost", "127.0.0.1", "::1"}


class URLValidationError(ValueError):
    """Raised when a target URL fails scheme, format, IP, or allow-list checks."""


def validate_url(url: str) -> str:
    """Validate that a URL is well-formed and uses http or https."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in SUPPORTED_URL_SCHEMES:
        raise URLValidationError(
            f"Unsupported URL scheme '{parsed.scheme or 'none'}'. Only http and https are allowed."
        )
    if not parsed.netloc or not parsed.hostname:
        raise URLValidationError("Invalid URL: missing hostname.")
    return url.strip()


def _is_disallowed_ip(ip_str: str) -> bool:
    """Return True if an IP is link-local, private, reserved, or multicast (excluding loopback)."""
    ip_obj = ipaddress.ip_address(ip_str)
    if ip_obj.is_loopback:
        return False
    return (
        ip_obj.is_link_local
        or ip_obj.is_private
        or ip_obj.is_reserved
        or ip_obj.is_multicast
        or ip_obj.is_unspecified
    )


def validate_destination_ip(hostname: str, allowed_hosts: set[str]) -> None:
    """Resolve hostname and block private, link-local, and cloud metadata IPs unless allow-listed."""
    lowered = hostname.lower()
    if lowered in allowed_hosts or lowered in LOCALHOST_NAMES:
        return

    # Direct IP literal check
    try:
        if _is_disallowed_ip(lowered):
            raise URLValidationError(
                f"Destination IP '{hostname}' is blocked by SSRF policy."
            )
        return
    except ValueError:
        pass

    # Hostname DNS resolution check
    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        # Let HTTPX surface connection/DNS errors naturally if hostname cannot resolve
        return

    for info in addr_info:
        resolved_ip = info[4][0]
        if _is_disallowed_ip(resolved_ip):
            raise URLValidationError(
                f"Host '{hostname}' resolves to blocked IP '{resolved_ip}'."
            )


def validate_api_test_url(
    url: str, allowed_hosts: set[str] | None = None
) -> str:
    """Validate URL format and SSRF destination policy for single API tests."""
    cleaned = validate_url(url)
    parsed = urlparse(cleaned)
    hostname = parsed.hostname or ""
    permitted = {h.lower() for h in (allowed_hosts or settings.allowed_load_test_hosts)}
    validate_destination_ip(hostname, permitted)
    return cleaned


def validate_load_test_url(
    url: str, allowed_hosts: set[str] | None = None
) -> str:
    """Validate URL format and ensure hostname is in the load-test allow-list."""
    cleaned = validate_url(url)
    parsed = urlparse(cleaned)
    hostname = (parsed.hostname or "").lower()
    permitted = {h.lower() for h in (allowed_hosts or settings.allowed_load_test_hosts)}
    if hostname not in permitted:
        raise URLValidationError(
            f"Host '{hostname}' is not permitted for load testing. "
            f"Allowed hosts: {', '.join(sorted(permitted))}."
        )
    return cleaned


def redact_headers(headers: dict[str, str] | None) -> dict[str, str]:
    """Return a copy of headers with sensitive authentication values redacted."""
    if not headers:
        return {}
    redacted: dict[str, str] = {}
    for key, value in headers.items():
        if key.strip().lower() in SENSITIVE_HEADER_NAMES:
            redacted[key] = "[REDACTED]"
        else:
            redacted[key] = value
    return redacted
