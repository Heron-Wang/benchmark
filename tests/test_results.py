"""Tests for results.py — summary printing and result listing."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from results import _collect_results, list_results, print_summary  # noqa: E402

SAMPLE_DATA = {
    "C": {
        "language": "C",
        "results": [
            {"category": "array_op", "test": "add", "size": 1000,
             "time_ms": 0.001, "mem_kb": 128, "runs": 5},
            {"category": "array_op", "test": "add", "size": 10000,
             "time_ms": 0.01, "mem_kb": 256, "runs": 5},
        ],
        "meta": {"runs": 5, "base_mem_kb": 23004},
    },
    "Python": {
        "language": "Python",
        "results": [
            {"category": "array_op", "test": "add", "size": 1000,
             "time_ms": 0.5, "mem_kb": 512, "runs": 5},
            {"category": "array_op", "test": "add", "size": 10000,
             "time_ms": 5.0, "mem_kb": 1024, "runs": 5},
        ],
        "meta": {"runs": 5, "base_mem_kb": 15000},
    },
}


class TestPrintSummary:
    """Test summary printing."""

    def test_print_summary_runs_without_error(self, capsys):
        """print_summary should execute without errors."""
        print_summary(SAMPLE_DATA)
        captured = capsys.readouterr()
        assert "📊 测评摘要" in captured.out
        assert "array_op" in captured.out
        assert "add" in captured.out

    def test_print_summary_empty_data(self, capsys):
        """print_summary should handle empty results gracefully."""
        print_summary({})
        captured = capsys.readouterr()
        assert "📊 测评摘要" in captured.out


class TestCollectResults:
    """Test _collect_results helper."""

    def test_collect_finds_matching(self):
        """Should find results matching category/test/size."""
        row = _collect_results(SAMPLE_DATA, "array_op", "add", 1000)
        assert "C" in row
        assert "Python" in row
        assert row["C"] == 0.001
        assert row["Python"] == 0.5

    def test_collect_no_match(self):
        """Should return empty dict when no matches."""
        row = _collect_results(SAMPLE_DATA, "nonexistent", "test", 999)
        assert row == {}

    def test_collect_partial_match(self):
        """Should only include languages that have the specific test."""
        row = _collect_results(SAMPLE_DATA, "array_op", "add", 1000)
        assert len(row) == 2  # both C and Python have size=1000


class TestListResults:
    """Test list_results function."""

    def test_list_with_files(self, tmp_path, capsys):
        """Should list files when results exist."""
        # Create test result files
        for i in range(2):
            f = tmp_path / f"bench_2026010{i}_120000.json"
            data = {
                "timestamp": f"2026-01-0{i}T12:00:00",
                "languages": ["C", "Python"],
                "data": {},
            }
            f.write_text(json.dumps(data))

        with patch("results.RESULTS_DIR", tmp_path):
            list_results()

        captured = capsys.readouterr()
        assert "历史测评结果" in captured.out
        assert "bench_2026010" in captured.out

    def test_list_no_files(self, tmp_path, capsys):
        """Should print message when no results exist."""
        with patch("results.RESULTS_DIR", tmp_path):
            list_results()

        captured = capsys.readouterr()
        assert "暂无历史结果" in captured.out
