"""
Test suite for MMO Backend Generator module
Tests microservice generation and MMO-specific features
"""
import pytest
import sys
import os
import tempfile

# Add the backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.mmo_backend_generator import (
    _clean_code, _validate_syntax, ServiceFiles, BackendOutput
)


class TestMMOBackendGenerator:
    """Tests for MMO backend generator functionality."""

    def test_clean_code_markdown(self):
        """Test code cleaning removes markdown fences."""
        dirty_code = "```python\nlocal x = 10\n```"
        clean_code = _clean_code(dirty_code)
        assert clean_code == "local x = 10"

    def test_clean_code_json(self):
        """Test code cleaning extracts from JSON."""
        json_wrapped = '{"code": "local x = 10"}'
        clean_code = _clean_code(json_wrapped)
        assert clean_code == "local x = 10"

    def test_validate_syntax_valid(self):
        """Test syntax validation with valid Python code."""
        valid_code = "def hello():\n    return 'world'"
        is_valid, error = _validate_syntax(valid_code, "python")
        assert is_valid == True
        assert error == ""

    def test_validate_syntax_invalid(self):
        """Test syntax validation with invalid Python code."""
        invalid_code = "def hello():\n    return 'world"  # Missing quote
        is_valid, error = _validate_syntax(invalid_code, "python")
        assert is_valid == False
        assert "syntax error" in error.lower()

    def test_service_files_structure(self):
        """Test ServiceFiles dataclass structure."""
        files = ServiceFiles(service_name="game_server")
        files.add("main.py", "print('hello')")
        files.add("models.py", "class User:")
        assert files.service_name == "game_server"
        assert "main.py" in files.files
        assert "models.py" in files.files

    def test_backend_output_structure(self):
        """Test BackendOutput dataclass structure."""
        output = BackendOutput(
            services=[],
            docker_compose="version: '3'",
            env_example="ENV=dev",
            readme="# Test"
        )
        assert output.docker_compose == "version: '3'"
        assert output.env_example == "ENV=dev"
        assert len(output.services) == 0

    def test_code_cleaning_edge_cases(self):
        """Test code cleaning with various edge cases."""
        # Empty content
        assert _clean_code("") == ""
        assert _clean_code("   ") == ""

        # Already clean code
        clean = "def test():"
        assert _clean_code(clean) == clean

        # Multiple code blocks (keeps all when not wrapped)
        multi = "```python\ntest\n```\n```python\nother\n```"
        result = _clean_code(multi)
        assert "test" in result
        assert "other" in result
