#!/usr/bin/env python3
"""
测评引擎 — 编译、运行、计时、收集结果
支持动态添加新的语言和测试项

用法:
  python3 engine.py run          # 运行完整测评
  python3 engine.py run --lang C # 只运行指定语言
  python3 engine.py compile      # 仅编译
  python3 engine.py results      # 查看历史结果
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
BENCH_DIR = BASE_DIR / "benchmarks"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# ═══════════════════════════════════════════════
# 语言配置 — 可扩展
# ═══════════════════════════════════════════════

LANGUAGES = {
    "C": {
        "dir": BENCH_DIR / "c",
        "source": "bench.c",
        "binary": "bench_c",
        "compile": ["gcc", "-O2", "-o", "bench_c", "bench.c", "-lm"],
        "run": ["./bench_c"],
        "compiled": False,
    },
    "C++": {
        "dir": BENCH_DIR / "cpp",
        "source": "bench.cpp",
        "binary": "bench_cpp",
        "compile": ["g++", "-O2", "-o", "bench_cpp", "bench.cpp"],
        "run": ["./bench_cpp"],
        "compiled": False,
    },
    "Rust": {
        "dir": BENCH_DIR / "rust",
        "source": "bench.rs",
        "binary": "bench_rust",
        "compile": ["rustc", "-O", "-o", "bench_rust", "bench.rs"],
        "run": ["./bench_rust"],
        "compiled": False,
    },
    "Go": {
        "dir": BENCH_DIR / "go",
        "source": "bench.go",
        "binary": "bench_go",
        "compile": ["go", "build", "-o", "bench_go", "bench.go"],
        "run": ["./bench_go"],
        "compiled": False,
    },
    "Python": {
        "dir": BENCH_DIR / "python",
        "source": "bench.py",
        "binary": None,
        "compile": None,
        "run": ["python3", "bench.py"],
        "compiled": True,
    },
}


def check_compiler(name):
    """检查编译器是否可用"""
    try:
        subprocess.run([name, "--version"], capture_output=True, timeout=10)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def compile_lang(lang_name):
    """编译指定语言"""
    cfg = LANGUAGES[lang_name]
    if cfg["compile"] is None:
        print(f"  ✅ {lang_name}: 无需编译（解释型语言）")
        return True

    # 检查编译器
    compiler = cfg["compile"][0]
    if not check_compiler(compiler):
        print(f"  ❌ {lang_name}: 编译器 {compiler} 不可用")
        return False

    workdir = str(cfg["dir"])
    try:
        result = subprocess.run(
            cfg["compile"], cwd=workdir,
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0:
            binary_path = cfg["dir"] / cfg["binary"]
            if binary_path.exists():
                print(f"  ✅ {lang_name}: 编译成功")
                cfg["compiled"] = True
                return True
            else:
                print(f"  ❌ {lang_name}: 二进制文件未生成")
                return False
        else:
            print(f"  ❌ {lang_name}: 编译失败")
            print(f"     {result.stderr[:200]}")
            return False
    except subprocess.TimeoutExpired:
        print(f"  ❌ {lang_name}: 编译超时")
        return False
    except Exception as e:
        print(f"  ❌ {lang_name}: {e}")
        return False


def run_lang(lang_name):
    """运行指定语言的基准测试"""
    cfg = LANGUAGES[lang_name]
    if not cfg["compiled"]:
        if not compile_lang(lang_name):
            return None

    workdir = str(cfg["dir"])
    try:
        result = subprocess.run(
            cfg["run"], cwd=workdir,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            data = json.loads(result.stdout.strip())
            print(f"  ✅ {lang_name}: 完成 ({len(data['results'])} 项测试)")
            return data
        else:
            print(f"  ❌ {lang_name}: 运行失败")
            print(f"     {result.stderr[:200]}")
            return None
    except json.JSONDecodeError:
        print(f"  ❌ {lang_name}: JSON 解析失败")
        print(f"     stdout: {result.stdout[:200]}")
        return None
    except subprocess.TimeoutExpired:
        print(f"  ❌ {lang_name}: 运行超时（120秒）")
        return None
    except Exception as e:
        print(f"  ❌ {lang_name}: {e}")
        return None


def run_benchmark(langs=None):
    """运行完整测评"""
    if langs is None:
        langs = list(LANGUAGES.keys())

    print("=" * 60)
    print(f"🚀 编程语言性能测评 — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)

    # 阶段1: 编译
    print("\n📦 阶段 1: 编译")
    print("-" * 40)
    for lang in langs:
        compile_lang(lang)

    # 阶段2: 运行
    print("\n🏃 阶段 2: 运行基准测试")
    print("-" * 40)
    all_results = {}
    for lang in langs:
        print(f"\n  运行 {lang}...")
        data = run_lang(lang)
        if data:
            all_results[lang] = data

    # 阶段3: 保存结果
    print("\n💾 阶段 3: 保存结果")
    print("-" * 40)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = RESULTS_DIR / f"bench_{timestamp}.json"

    output = {
        "timestamp": datetime.now().isoformat(),
        "languages": list(all_results.keys()),
        "data": all_results,
    }

    with open(result_file, "w") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"  结果已保存: {result_file}")

    # 同时保存最新结果
    latest_file = RESULTS_DIR / "latest.json"
    with open(latest_file, "w") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"  最新结果: {latest_file}")

    # 打印摘要
    print_summary(all_results)
    return output


def print_summary(all_results):
    """打印摘要表格"""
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
            row = {}
            for lang, lang_data in all_results.items():
                for r in lang_data["results"]:
                    if r["category"] == cat and r["test"] == test and r["size"] == size:
                        row[lang] = r["time_ms"]

            if row:
                fastest = min(row.values())
                parts = []
                for lang in sorted(row.keys()):
                    t = row[lang]
                    marker = " 🏆" if t == fastest else ""
                    parts.append(f"    {lang:8s}: {t:10.3f} ms{marker}")
                print(f"    size={size}:")
                print("\n".join(parts))


def list_results():
    """列出历史结果"""
    files = sorted(RESULTS_DIR.glob("bench_*.json"))
    if not files:
        print("暂无历史结果")
        return
    print("历史测评结果:")
    for f in files:
        with open(f) as fh:
            data = json.load(fh)
        print(f"  {f.name} — {', '.join(data.get('languages', []))} — {data.get('timestamp', '')}")


def main():
    if len(sys.argv) < 2:
        print("用法: python3 engine.py [run|compile|results] [--lang <语言>]")
        sys.exit(1)

    cmd = sys.argv[1]
    langs = None

    # 解析 --lang 参数
    if "--lang" in sys.argv:
        idx = sys.argv.index("--lang")
        if idx + 1 < len(sys.argv):
            lang_name = sys.argv[idx + 1]
            # 模糊匹配
            for key in LANGUAGES:
                if key.lower() == lang_name.lower():
                    langs = [key]
                    break
            if not langs:
                print(f"未知语言: {lang_name}")
                print(f"可用: {', '.join(LANGUAGES.keys())}")
                sys.exit(1)

    if cmd == "run":
        run_benchmark(langs)
    elif cmd == "compile":
        if langs is None:
            langs = list(LANGUAGES.keys())
        print("编译所有语言:")
        for lang in langs:
            compile_lang(lang)
    elif cmd == "results":
        list_results()
    else:
        print(f"未知命令: {cmd}")
        print("用法: python3 engine.py [run|compile|results] [--lang <语言>]")
        sys.exit(1)


if __name__ == "__main__":
    main()
