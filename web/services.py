"""
Benchmark result formatting and business logic.

Layer: services.py — business logic, no HTTP details.
Called by routes.py, calls engine/results for data.
"""

import json
import os
import sys
import threading

# Ensure project root is on sys.path so engine is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import LANGUAGES, RESULTS_DIR, run_benchmark

# Benchmark run state — module-level, shared across request threads
_lock = threading.Lock()
_benchmark_running = False
_benchmark_status = {
    "running": False,
    "progress": "",
    "done": False,
    "error": None,
}


def get_status():
    """Return current benchmark run status snapshot."""
    return dict(_benchmark_status)


def is_running():
    """Check if a benchmark is currently running."""
    return _benchmark_running


def load_latest_results():
    """Load the latest benchmark results from disk.

    Returns (data_dict, status_code):
      - (parsed_json, 200) if latest.json exists
      - ({"error": "no results", "data": {}}, 404) otherwise
    """
    latest = RESULTS_DIR / "latest.json"
    if latest.exists():
        with open(latest) as f:
            data = json.load(f)
        return data, 200
    return {"error": "no results", "data": {}}, 404


def get_languages():
    """Return list of supported language names."""
    return list(LANGUAGES.keys())


def start_benchmark():
    """Start a benchmark run in a background thread.

    Returns dict with 'status' key:
      - {"status": "busy"} if already running
      - {"status": "started", "message": ...} if started successfully
    """
    global _benchmark_running, _benchmark_status

    with _lock:
        if _benchmark_running:
            return {"status": "busy", "error": "已有测评正在运行"}

        _benchmark_running = True
        _benchmark_status = {
            "running": True,
            "progress": "compiling",
            "done": False,
            "error": None,
        }

    thread = threading.Thread(target=_run_in_background, daemon=True)
    thread.start()

    return {"status": "started", "message": "测评已开始，预计 1-2 分钟"}


def _run_in_background():
    """Internal: run benchmark and update status. Runs in background thread."""
    global _benchmark_running, _benchmark_status

    try:
        # Set PATH to include cargo for Rust compilation
        os.environ["PATH"] = os.environ.get("PATH", "") + ":/home/heron/.cargo/bin"
        result = run_benchmark()
        total = sum(len(d["results"]) for d in result["data"].values())
        with _lock:
            _benchmark_status = {
                "running": False,
                "progress": "done",
                "done": True,
                "error": None,
                "results": total,
                "data": result,
                "timestamp": result["timestamp"],
            }
    except Exception as e:
        with _lock:
            _benchmark_status = {
                "running": False,
                "progress": "error",
                "done": False,
                "error": str(e),
            }
    finally:
        with _lock:
            _benchmark_running = False


def format_result_count(result_data):
    """Count total test results across all languages in a benchmark result."""
    return sum(len(d["results"]) for d in result_data["data"].values())
