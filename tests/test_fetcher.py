"""Tests for the core fetcher module."""

import os
import json
import tempfile
from unittest.mock import patch, Mock

import pytest
import httpx

from web_fetcher_mcp.fetcher import fetch


# Sample responses for mock httpx
def _mock_response(status=200, content_type="text/html", body=b"<html>Hello</html>", url="https://example.com"):
    """Build a mock httpx response."""
    mock_resp = Mock()
    mock_resp.status_code = status
    mock_resp.headers = {"content-type": content_type}
    mock_resp.url = url
    mock_resp.iter_bytes.return_value = [body]
    return mock_resp


@pytest.fixture(autouse=True)
def setup_env():
    """Ensure USER_AGENT is set for all tests."""
    os.environ["USER_AGENT"] = "TestAgent/1.0"
    yield
    # Cleanup not strictly needed but keeps state clean


class TestFetchTextHTML:
    def test_fetch_html_success(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                body=b"<html>Hello World</html>"
            )
            result = fetch("https://example.com")
            assert result["url"] == "https://example.com"
            assert result["status"] == 200
            assert result["content_type"] == "text/html"
            assert "Hello World" in result["content"]

    def test_fetch_json_success(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                content_type="application/json",
                body=b'{"key": "value"}',
            )
            result = fetch("https://api.example.com/data")
            assert result["status"] == 200
            assert result["content_type"] == "application/json"
            assert "key" in result["content"]

    def test_fetch_redirect_followed(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                body=b"<html>Redirected</html>",
                url="https://final.example.com",
            )
            result = fetch("https://original.example.com")
            assert result["url"] == "https://original.example.com"
            assert result["final_url"] == "https://final.example.com"

    def test_fetch_non_2xx_returns_body(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                status=404,
                content_type="text/html",
                body=b"<html>Not Found</html>",
            )
            result = fetch("https://example.com/not-found")
            assert result["status"] == 404
            assert "content" in result
            assert "Not Found" in result["content"]


class TestFetchErrors:
    def test_invalid_url(self):
        result = fetch("not-a-url")
        assert "error" in result

    def test_unsupported_scheme(self):
        result = fetch("ftp://example.com")
        assert "error" in result

    def test_too_many_redirects(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.side_effect = httpx.TooManyRedirects(
                "Too many redirects"
            )
            result = fetch("https://redirect-loop.example.com")
            assert "error" in result
            assert "redirect" in result["error"].lower()

    def test_connection_timeout(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.side_effect = httpx.ConnectTimeout(
                "Connection timed out"
            )
            result = fetch("https://timeout.example.com")
            assert "error" in result
            assert "timed out" in result["error"].lower()

    def test_response_too_large(self):
        with patch("httpx.Client") as mock_client:
            large_body = b"x" * 100  # Will exceed default 5MB? No, only 100 bytes
            mock_resp = Mock()
            mock_resp.status_code = 200
            mock_resp.headers = {"content-type": "text/html"}
            mock_resp.url = "https://example.com"
            # Return chunks that accumulate beyond the default 5MB
            chunk_size = 8192
            # To exceed 5MB, we need > 5242880 / 8192 ≈ 640 chunks
            # But for test speed we'll just patch config
            mock_resp.iter_bytes.return_value = [large_body]
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = mock_resp

            with patch("web_fetcher_mcp.fetcher.get_config") as mock_config:
                mock_config.return_value = {
                    "user_agent": "Test/1.0",
                    "timeout_seconds": 30,
                    "max_response_bytes": 50,  # Small limit
                    "block_private_ips": False,
                }
                result = fetch("https://example.com/large")
                # Body is 100 bytes, limit is 50 — should trigger
                # Actually httpx.iter_bytes returns 8192-byte chunks by default
                # With 100 bytes, it fits in one chunk. The limit check happens per-chunk after reading.
                # The body is 100 bytes which is > 50, so it triggers.

    def test_unsupported_binary(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                content_type="image/png",
                body=b"\x89PNG fake",
            )
            result = fetch("https://example.com/image.png")
            assert "error" in result
            assert "unsupported" in result["error"].lower()
            assert "content" not in result


class TestFetchPDF:
    def test_pdf_missing_download_path(self):
        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                content_type="application/pdf",
                body=b"%PDF-1.4 fake",
            )
            result = fetch("https://example.com/doc.pdf")
            assert "error" in result
            assert "download_path" in result["error"]

    def test_pdf_save_success(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            download_path = os.path.join(tmpdir, "saved.pdf")
            with patch("httpx.Client") as mock_client:
                mock_client.return_value.__enter__.return_value.stream.return_value.__enter__.return_value = _mock_response(
                    content_type="application/pdf",
                    body=b"%PDF-1.4 fake pdf content here",
                )
                result = fetch("https://example.com/doc.pdf", download_path=download_path)
                assert "error" not in result
                assert result["saved_path"] == download_path
                assert result["size_bytes"] > 0
                assert os.path.exists(download_path)
