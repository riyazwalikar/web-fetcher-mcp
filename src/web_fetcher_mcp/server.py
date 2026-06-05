"""MCP server entry point for web-fetcher-mcp.

Exposes the fetch_url tool over stdio transport.
"""

import sys
import json

# Use macOS keychain / Windows cert store / Linux ca-certificates for SSL trust.
# Must be called before any httpx imports that create SSL connections.
import truststore
truststore.inject_into_ssl()

from mcp.server.fastmcp import FastMCP

from .config import get_config
from .fetcher import fetch

# Validate config at startup - exits if USER_AGENT is missing
config = get_config()

mcp = FastMCP(
    name="web-fetcher",
    instructions="Fetches the web content of a provided URL using the configured User-Agent.",
)


@mcp.tool(
    description="Fetches the web content of a provided URL using the configured User-Agent.",
)
def fetch_url(
    url: str,
    download_path: str | None = None,
) -> str:
    """Fetch a URL and return its content.

    Args:
        url: The HTTP or HTTPS URL to fetch.
        download_path: Required for PDF content. File path to save the PDF.

    Returns:
        JSON string with the fetch result.
    """
    result = fetch(url, download_path=download_path)
    # Log errors to stderr
    if "error" in result:
        print(json.dumps({"fetch_error": result}), file=sys.stderr)
    return json.dumps(result, indent=2)


def main():
    """Entry point: run the MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
