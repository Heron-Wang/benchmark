"""
Benchmark result reporting — summary printing and history listing.

Split from engine.py to keep each file focused and under size limits.
"""

import json

from engine import RESULTS_DIR


def print_summary(all_results):
    """打印摘要表格 — 各测试项的语言对比。"""
    print("\n" + "=" * 60)
    print("📊 测评摘要")
    print("=" * 60)

    # 收集所有测试项
    test_names = set()
    sizes = set()
    for lang_data in all_results.values():
        for r in lang_data["results"]:
            test_names.add((r["category"], r["test"]))
            sizes.add(r["size"])

    test_names = sorted(test_names)
    sizes = sorted(sizes)

    for cat, test in test_names:
        print(f"\n  [{cat}] {test}")
        for size in sizes:
            row = _collect_results(all_results, cat, test, size)
            if row:
                _print_size_row(row, size)


def _collect_results(all_results, cat, test, size):
    """Collect per-language results for a specific test/size combination."""
    row = {}
    for lang, lang_data in all_results.items():
        for r in lang_data["results"]:
            if (
                r["category"] == cat
                and r["test"] == test
                and r["size"] == size
            ):
                row[lang] = r["time_ms"]
    return row


def _print_size_row(row, size):
    """Print a single size row of the summary table."""
    fastest = min(row.values())
    print(f"    size={size}:")
    for lang in sorted(row.keys()):
        t = row[lang]
        marker = " 🏆" if t == fastest else ""
        print(f"    {lang:8s}: {t:10.3f} ms{marker}")


def list_results():
    """列出历史测评结果文件。"""
    files = sorted(RESULTS_DIR.glob("bench_*.json"))
    if not files:
        print("暂无历史结果")
        return
    print("历史测评结果:")
    for f in files:
        with open(f) as fh:
            data = json.load(fh)
        langs = ", ".join(data.get("languages", []))
        ts = data.get("timestamp", "")
        print(f"  {f.name} — {langs} — {ts}")
