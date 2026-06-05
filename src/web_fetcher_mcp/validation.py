"""URL validation and private IP detection."""

import ipaddress
import socket
from urllib.parse import urlparse

ALLOWED_SCHEMES = {"http", "https"}

PRIVATE_IPV4_RANGES = [
    ipaddress.IPv4Network("127.0.0.0/8"),
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
    ipaddress.IPv4Network("169.254.0.0/16"),
]

PRIVATE_IPV6_RANGES = [
    ipaddress.IPv6Network("::1/128"),
    ipaddress.IPv6Network("fc00::/7"),
    ipaddress.IPv6Network("fe80::/10"),
]


def validate_url(url: str):
    """Validate that a URL has an allowed scheme and is well-formed.

    Args:
        url: The URL string to validate.

    Returns:
        A dict with 'valid': True and 'parsed' on success,
        or 'valid': False and 'error' on failure.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return {"valid": False, "error": "Invalid URL format."}

    if not parsed.scheme:
        return {"valid": False, "error": "Invalid URL. No scheme provided."}

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        return {
            "valid": False,
            "error": "Invalid URL. Only http and https URLs are allowed.",
        }

    if not parsed.netloc:
        return {"valid": False, "error": "Invalid URL. No hostname provided."}

    return {"valid": True, "parsed": parsed}


def is_private_ip(hostname: str) -> bool:
    """Check if a hostname resolves to a private/internal IP address.

    Args:
        hostname: The hostname to check.

    Returns:
        True if the hostname resolves to a private IP, False otherwise.
    """
    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False

    for family, _, _, _, sockaddr in addr_info:
        ip_str = sockaddr[0]
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            continue

        if isinstance(ip, ipaddress.IPv4Address):
            for net in PRIVATE_IPV4_RANGES:
                if ip in net:
                    return True
        elif isinstance(ip, ipaddress.IPv6Address):
            for net in PRIVATE_IPV6_RANGES:
                if ip in net:
                    return True

    return False
