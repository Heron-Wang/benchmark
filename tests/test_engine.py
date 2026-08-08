"""Tests for engine.py — language config, compile checks, and helpers."""

import sys
from pathlib import Path
from unittest.mock import patch

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from engine import (  # noqa: E402
    LANGUAGES,
    RESULTS_DIR,
    _parse_lang_arg,
    _save_results,
    check_compiler,
)


class TestLanguages:
    """Test language configuration."""

    def test_languages_defined(self):
        """LANGUAGES dict should have entries."""
        assert len(LANGUAGES) > 0

    def test_expected_languages_present(self):
        """Core languages should be configured."""
        for lang in ("C", "C++", "Rust", "Go", "Python"):
            assert lang in LANGUAGES, f"Missing language: {lang}"

    def test_each_lang_has_required_keys(self):
        """Each language config should have dir, source, run keys."""
        for name, cfg in LANGUAGES.items():
            assert "dir" in cfg, f"{name} missing 'dir'"
            assert "source" in cfg, f"{name} missing 'source'"
            assert "run" in cfg, f"{name} missing 'run'"
            assert "compiled" in cfg, f"{name} missing 'compiled'"

    def test_python_is_interpreted(self):
        """Python should have no compile step."""
        assert LANGUAGES["Python"]["compile"] is None
        assert LANGUAGES["Python"]["compiled"] is True


class TestCheckCompiler:
    """Test compiler availability check."""

    def test_existing_command(self):
        """Should return True for a command that exists."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = type(
                "R", (), {"returncode": 0}
            )()
            assert check_compiler("gcc") is True

    def test_nonexistent_command(self):
        """Should return False for a command that doesn't exist."""
        with patch("subprocess.run", side_effect=FileNotFoundError):
            assert check_compiler("nonexistent_compiler_xyz") is False


class TestSaveResults:
    """Test result saving."""

    def test_save_writes_files(self, tmp_path):
        """_save_results should write timestamped and latest.json files."""
        all_results = {
            "C": {
                "language": "C",
                "results": [
                    {"category": "array_op", "test": "add", "size": 1000,
                     "time_ms": 0.001, "mem_kb": 128, "runs": 1}
                ],
                "meta": {"runs": 1, "base_mem_kb": 1000},
            }
        }

        with patch.object(
            __import__("engine"), "RESULTS_DIR", tmp_path
        ):
            output = _save_results(all_results)
            assert "timestamp" in output
            assert "languages" in output
            assert output["languages"] == ["C"]

            # Check latest.json exists
            latest = tmp_path / "latest.json"
            assert latest.exists()

            import json
            with open(latest) as f:
                data = json.load(f)
            assert data["languages"] == ["C"]

            # Check timestamped file exists
            bench_files = list(tmp_path.glob("bench_*.json"))
            assert len(bench_files) == 1


class TestParseLangArg:
    """Test --lang argument parsing."""

    def test_no_lang_arg(self):
        """Should return None when --lang not provided."""
        with patch.object(sys, "argv", ["engine.py", "run"]):
            assert _parse_lang_arg() is None

    def test_case_insensitive_match(self):
        """Should match language names case-insensitively."""
        with patch.object(sys, "argv", ["engine.py", "run", "--lang", "rust"]):
            result = _parse_lang_arg()
            assert result == ["Rust"]

    def test_exact_match(self):
        """Should match exact language name."""
        with patch.object(sys, "argv", ["engine.py", "run", "--lang", "C++"]):
            result = _parse_lang_arg()
            assert result == ["C++"]


class TestResultsDir:
    """Test results directory exists."""

    def test_results_dir_exists(self):
        """RESULTS_DIR should exist (created at import time)."""
        assert RESULTS_DIR.exists()
        assert RESULTS_DIR.is_dir()
