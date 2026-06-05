"""Core fetch logic: HTTP GET with redirect following, timeout, and size limits."""

import sys
import json

# Use native OS trust store (macOS keychain / Windows cert store / Linux ca-certs).
# Must run before httpx import to patch ssl module.
import truststore
truststore.inject_into_ssl()

import httpx

from .config import get_config
from .validation import validate_url, is_private_ip
from .pdf_handler import save_pdf

# Content types returned as text
TEXT_LIKE_TYPES = {
    "text/html",
    "text/plain",
    "text/css",
    "text/javascript",
    "text/xml",
    "text/csv",
    "text/markdown",
    "application/json",
    "application/xml",
    "application/xhtml+xml",
    "application/javascript",
    "application/rss+xml",
    "application/atom+xml",
    "application/yaml",
    "application/x-yaml",
}


def _is_text_like(content_type: str) -> bool:
    """Check if a content type is text-like and should be returned as text."""
    if not content_type:
        return False
    # Strip charset and other parameters
    base_type = content_type.split(";")[0].strip().lower()
    if base_type in TEXT_LIKE_TYPES:
        return True
    if base_type.startswith("text/"):
        return True
    return False


def _is_pdf(content_type: str) -> bool:
    """Check if a content type is PDF."""
    if not content_type:
        return False
    base_type = content_type.split(";")[0].strip().lower()
    return base_type == "application/pdf"


def fetch(url: str, download_path: str | None = None) -> dict:
    """Fetch a URL and return its content or save it to disk.

    Args:
        url: The HTTP or HTTPS URL to fetch.
        download_path: Required for PDF content. Path to save the file.

    Returns:
        A dict with fetch result (url, final_url, status, content_type, content/error).
    """
    config = get_config()

    # 1. Validate URL
    result = validate_url(url)
    if not result["valid"]:
        return {"url": url, "error": result["error"]}

    parsed = result["parsed"]

    # 2. Block private IPs if configured
    if config["block_private_ips"]:
        hostname = parsed.hostname
        if hostname and is_private_ip(hostname):
            return {
                "url": url,
                "error": "URL resolves to a private/internal IP address. Blocked.",
            }

    # 3. Fetch
    try:
        with httpx.Client(
            headers={"User-Agent": config["user_agent"]},
            timeout=config["timeout_seconds"],
            max_redirects=10,
            follow_redirects=True,
        ) as client:
            with client.stream("GET", url) as response:
                content_type = response.headers.get("content-type", "")

                # Read response body up to size limit
                content_bytes = b""
                for chunk in response.iter_bytes(chunk_size=8192):
                    content_bytes += chunk
                    if len(content_bytes) > config["max_response_bytes"]:
                        return {
                            "url": url,
                            "final_url": str(response.url),
                            "status": response.status_code,
                            "content_type": content_type,
                            "error": f"Response too large. Maximum size is {config['max_response_bytes']} bytes.",
                        }

                status = response.status_code
                final_url = str(response.url)

                # 4. Handle PDF
                if _is_pdf(content_type):
                    if not download_path:
                        return {
                            "url": url,
                            "final_url": final_url,
                            "status": status,
                            "content_type": content_type,
                            "error": "PDF content requires 'download_path' parameter to save the file.",
                        }
                    save_result = save_pdf(content_bytes, download_path)
                    if "error" in save_result:
                        return {
                            "url": url,
                            "final_url": final_url,
                            "status": status,
                            "content_type": content_type,
                            "error": save_result["error"],
                        }
                    return {
                        "url": url,
                        "final_url": final_url,
                        "status": status,
                        "content_type": content_type,
                        "saved_path": save_result["saved_path"],
                        "size_bytes": save_result["size_bytes"],
                    }

                # 5. Handle text-like
                if _is_text_like(content_type):
                    try:
                        text = content_bytes.decode("utf-8")
                    except UnicodeDecodeError:
                        text = content_bytes.decode("latin-1", errors="replace")
                    return {
                        "url": url,
                        "final_url": final_url,
                        "status": status,
                        "content_type": content_type,
                        "content": text,
                    }

                # 6. Unsupported binary
                return {
                    "url": url,
                    "final_url": final_url,
                    "status": status,
                    "content_type": content_type,
                    "error": "Unsupported binary content type. Body not returned.",
                }

    except httpx.TooManyRedirects:
        return {
            "url": url,
            "error": "Too many redirects.",
        }
    except httpx.ConnectTimeout:
        return {
            "url": url,
            "error": "Connection timed out.",
        }
    except httpx.ReadTimeout:
        return {
            "url": url,
            "error": "Request timed out while reading response.",
        }
    except httpx.ConnectError as e:
        return {
            "url": url,
            "error": f"Connection failed: {e}",
        }
    except httpx.RemoteProtocolError as e:
        return {
            "url": url,
            "error": f"TLS / protocol error: {e}",
        }
    except httpx.RequestError as e:
        return {
            "url": url,
            "error": f"Request error: {e}",
        }
    except Exception as e:
        return {
            "url": url,
            "error": f"Unexpected error: {e}",
        }
