"""PDF file handler - saves PDF content to disk."""

import os
from pathlib import Path


def save_pdf(content: bytes, download_path: str) -> dict:
    """Save PDF content to the specified download path.

    Args:
        content: Raw PDF bytes.
        download_path: File path where the PDF should be saved.

    Returns:
        dict with 'saved_path' and 'size_bytes' on success,
        or 'error' on failure.
    """
    try:
        path = Path(download_path).expanduser().absolute()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return {
            "saved_path": str(path),
            "size_bytes": len(content),
        }
    except PermissionError:
        return {"error": f"Permission denied writing to '{download_path}'."}
    except OSError as e:
        return {"error": f"Failed to save PDF: {e}"}
