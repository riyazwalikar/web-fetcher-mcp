"""Configuration loaded from environment variables."""

import os
import sys
import json


def get_config():
    """Load and validate configuration from environment variables.

    Returns:
        dict with keys: user_agent, timeout_seconds, max_response_bytes, block_private_ips

    Exits with a JSON error on stderr if USER_AGENT is missing.
    """
    user_agent = os.environ.get("USER_AGENT", "").strip()
    if not user_agent:
        error = {"error": "USER_AGENT environment variable is required"}
        print(json.dumps(error), file=sys.stderr)
        sys.exit(1)

    timeout_seconds = int(os.environ.get("FETCH_TIMEOUT_SECONDS", "30"))
    max_response_bytes = int(os.environ.get("MAX_RESPONSE_BYTES", "5242880"))
    block_private_ips = os.environ.get("BLOCK_PRIVATE_IPS", "false").strip().lower() == "true"

    return {
        "user_agent": user_agent,
        "timeout_seconds": timeout_seconds,
        "max_response_bytes": max_response_bytes,
        "block_private_ips": block_private_ips,
    }
