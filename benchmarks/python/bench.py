#!/usr/bin/env python3
"""bench.py — Python v3: 实际 RSS 内存测量 + 多次运行求均值"""
import json
import random
import time
import os
import resource

RUNS = 5

def now_ms():
    return time.perf_counter() * 1000.0

def get_rss_kb():
    """读取 /proc/self/statm 获取实际 RSS (KB)"""
    try:
        with open('/proc/self/statm') as f:
            parts = f.read().split()
            resident = int(parts[1])
            return resident * 4  # 4KB per page on Linux
    except:
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

def gen_array(n):
    rng = random.Random(42)
    return [rng.uniform(1.0, 1001.0) for _ in range(n)]

def bench_array_op_once(n, op):
    rss0 = get_rss_kb()
    a = gen_array(n)
    b = gen_array(n)
    c = [0.0] * n
    rss1 = get_rss_kb()

    t0 = now_ms()
    if op == '+':
        for i in range(n): c[i] = a[i] + b[i]
    elif op == '-':
        for i in range(n): c[i] = a[i] - b[i]
    elif op == '*':
        for i in range(n): c[i] = a[i] * b[i]
    elif op == '/':
        for i in range(n): c[i] = a[i] / b[i]
    elapsed = now_ms() - t0
    _sum = sum(c)

    mem = max(rss1 - rss0, 0)
    return elapsed, mem

def bubble_sort(a):
    n = len(a)
    for i in range(n-1):
        for j in range(n-i-1):
            if a[j] > a[j+1]: a[j], a[j+1] = a[j+1], a[j]

def quick_sort_inplace(a, lo=0, hi=None):
    if hi is None: hi = len(a) - 1
    if lo >= hi: return
    pivot = a[hi]; i = lo - 1
    for j in range(lo, hi):
        if a[j] < pivot: i += 1; a[i], a[j] = a[j], a[i]
    a[i+1], a[hi] = a[hi], a[i+1]
    quick_sort_inplace(a, lo, i)
    quick_sort_inplace(a, i+2, hi)

def merge_sort(a):
    n = len(a)
    if n <= 1: return a
    mid = n // 2
    left = merge_sort(a[:mid])
    right = merge_sort(a[mid:])
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]: merged.append(left[i]); i += 1
        else: merged.append(right[j]); j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged

def bench_sort_once(n, algo):
    rss0 = get_rss_kb()
    a = gen_array(n)
    rss1 = get_rss_kb()

    t0 = now_ms()
    if algo == "bubble":
        bubble_sort(a)
    elif algo == "quick":
        quick_sort_inplace(a[:])
    elif algo == "merge":
        a[:] = merge_sort(a[:])
    elif algo == "std":
        a.sort()
    elapsed = now_ms() - t0

    mem = max(rss1 - rss0, 0)
    return elapsed, mem

def main():
    sizes = [1000, 10000, 100000]
    op_map = {"add": "+", "sub": "-", "mul": "*", "div": "/"}
    sorts = ["bubble", "quick", "merge", "std"]
    base_mem = get_rss_kb()

    results = []
    for s in sizes:
        for name, op_char in op_map.items():
            total_t = 0.0; max_mem = 0
            for _ in range(RUNS):
                t, m = bench_array_op_once(s, op_char)
                total_t += t
                if m > max_mem: max_mem = m
            results.append({
                "category": "array_op", "test": name, "size": s,
                "time_ms": round(total_t / RUNS, 4), "mem_kb": max_mem, "runs": RUNS
            })
        for algo in sorts:
            if algo == "bubble" and s > 10000:
                continue
            total_t = 0.0; max_mem = 0
            for _ in range(RUNS):
                t, m = bench_sort_once(s, algo)
                total_t += t
                if m > max_mem: max_mem = m
            results.append({
                "category": "sort", "test": algo, "size": s,
                "time_ms": round(total_t / RUNS, 4), "mem_kb": max_mem, "runs": RUNS
            })

    output = {
        "language": "Python",
        "results": results,
        "meta": {"runs": RUNS, "base_mem_kb": base_mem}
    }
    print(json.dumps(output, ensure_ascii=False))

if __name__ == "__main__":
    main()
