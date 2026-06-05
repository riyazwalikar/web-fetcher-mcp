"""Tests for URL validation and private IP detection."""

import pytest
from web_fetcher_mcp.validation import validate_url, is_private_ip


class TestValidateURL:
    def test_valid_http_url(self):
        result = validate_url("http://example.com")
        assert result["valid"] is True

    def test_valid_https_url(self):
        result = validate_url("https://example.com/path?q=1")
        assert result["valid"] is True

    def test_invalid_url_format(self):
        result = validate_url("not-a-url")
        assert result["valid"] is False

    def test_unsupported_scheme_file(self):
        result = validate_url("file:///etc/passwd")
        assert result["valid"] is False
        assert "http and https" in result["error"].lower()

    def test_unsupported_scheme_ftp(self):
        result = validate_url("ftp://example.com/file")
        assert result["valid"] is False

    def test_unsupported_scheme_javascript(self):
        result = validate_url("javascript:alert(1)")
        assert result["valid"] is False

    def test_no_scheme(self):
        result = validate_url("example.com/page")
        assert result["valid"] is False

    def test_no_hostname(self):
        result = validate_url("https://")
        assert result["valid"] is False

    def test_url_with_port(self):
        result = validate_url("http://localhost:8080/path")
        assert result["valid"] is True


class TestPrivateIP:
    def test_loopback_is_private(self):
        assert is_private_ip("127.0.0.1") is True

    def test_localhost_resolves_private(self):
        assert is_private_ip("localhost") is True

    def test_private_10_range(self):
        assert is_private_ip("10.0.0.1") is True

    def test_private_192_168(self):
        assert is_private_ip("192.168.1.1") is True

    def test_private_172_16(self):
        assert is_private_ip("172.16.0.1") is True

    def test_link_local(self):
        assert is_private_ip("169.254.1.1") is True

    def test_public_ip_is_not_private(self):
        # This should not be private
        assert is_private_ip("8.8.8.8") is False

    def test_nonexistent_domain(self):
        assert is_private_ip("this-domain-does-not-exist-12345.invalid") is False
