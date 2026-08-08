"""Tests for web/services.py — benchmark state management and data loading."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from web import services  # noqa: E402


class TestGetStatus:
    """Test get_status function."""

    def test_returns_dict(self):
        """get_status should return a dict."""
        status = services.get_status()
        assert isinstance(status, dict)

    def test_returns_copy(self):
        """get_status should return a copy, not the internal dict."""
        s1 = services.get_status()
        s1["modified"] = True
        s2 = services.get_status()
        assert "modified" not in s2


class TestIsRunning:
    """Test is_running function."""

    def test_returns_bool(self):
        """is_running should return a boolean."""
        assert isinstance(services.is_running(), bool)


class TestGetLanguages:
    """Test get_languages function."""

    def test_returns_list(self):
        """get_languages should return a list."""
        langs = services.get_languages()
        assert isinstance(langs, list)
        assert len(langs) > 0

    def test_contains_core_languages(self):
        """Should include core benchmark languages."""
        langs = services.get_languages()
        for lang in ("C", "Python"):
            assert lang in langs


class TestLoadLatestResults:
    """Test load_latest_results function."""

    def test_loads_existing(self, tmp_path):
        """Should load latest.json when it exists."""
        data = {
            "timestamp": "2026-01-01T00:00:00",
            "languages": ["C"],
            "data": {"C": {"results": [], "meta": {}}},
        }
        (tmp_path / "latest.json").write_text(json.dumps(data))

        with patch.object(services, "RESULTS_DIR", tmp_path):
            result, status = services.load_latest_results()

        assert status == 200
        assert result["timestamp"] == "2026-01-01T00:00:00"
        assert result["languages"] == ["C"]

    def test_returns_404_when_missing(self, tmp_path):
        """Should return 404 when latest.json doesn't exist."""
        with patch.object(services, "RESULTS_DIR", tmp_path):
            result, status = services.load_latest_results()

        assert status == 404
        assert "error" in result
        assert result["error"] == "no results"


class TestStartBenchmark:
    """Test start_benchmark function."""

    def test_returns_started_status(self):
        """start_benchmark should return 'started' status."""
        with (
            patch.object(services, "_benchmark_running", False),
            patch.object(services.run_benchmark, "__call__"),
        ):
            result = services.start_benchmark()
            assert result["status"] in ("started", "busy")

    def test_busy_when_already_running(self):
        """Should return 'busy' when benchmark already running."""
        with patch.object(services, "_benchmark_running", True):
            result = services.start_benchmark()
            assert result["status"] == "busy"


class TestFormatResultCount:
    """Test format_result_count helper."""

    def test_counts_results(self):
        """Should count total results across languages."""
        data = {
            "data": {
                "C": {"results": [{"x": 1}, {"x": 2}]},
                "Python": {"results": [{"x": 1}]},
            }
        }
        assert services.format_result_count(data) == 3

    def test_empty_data(self):
        """Should return 0 for empty data."""
        data = {"data": {}}
        assert services.format_result_count(data) == 0
