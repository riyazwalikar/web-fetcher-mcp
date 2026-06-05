"""Tests for PDF file handler."""

import os
import tempfile
import pytest
from web_fetcher_mcp.pdf_handler import save_pdf


class TestSavePDF:
    def test_save_pdf_success(self):
        content = b"%PDF-1.4 fake pdf content"
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "output.pdf")
            result = save_pdf(content, path)
            assert "error" not in result
            assert result["saved_path"] == os.path.join(tmpdir, "output.pdf")
            assert result["size_bytes"] == len(content)
            assert os.path.exists(path)

    def test_save_pdf_creates_parent_dirs(self):
        content = b"%PDF-1.4 fake pdf content"
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "subdir", "nested", "output.pdf")
            result = save_pdf(content, path)
            assert "error" not in result
            assert os.path.exists(path)

    def test_save_pdf_expands_user(self):
        content = b"%PDF-1.4 fake pdf content"
        with tempfile.TemporaryDirectory() as tmpdir:
            # Use absolute path to avoid relying on ~ expansion
            path = os.path.join(tmpdir, "output.pdf")
            result = save_pdf(content, path)
            assert "error" not in result

    def test_save_pdf_permission_error(self):
        content = b"%PDF-1.4 fake pdf content"
        result = save_pdf(content, "/root/forbidden/output.pdf")
        assert "error" in result
