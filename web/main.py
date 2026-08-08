#!/usr/bin/env python3
"""
Benchmark Web 服务入口 — 编程语言性能测评平台

监听 0.0.0.0:8083，通过 Cloudflare Tunnel 暴露到 bench.heronwang.cn

功能:
  - 展示测评结果（图表对比）
  - 支持重新运行测评
  - 支持查看历史结果
  - 可扩展新的语言和测试项
"""

import os
import sys
from http.server import HTTPServer

# Ensure project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from web.routes import Handler

PORT = int(os.environ.get("PORT", 8083))


def main():
    """Start the benchmark web server."""
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"⚡ Benchmark 服务已启动: http://localhost:{PORT}")
    print("   外网: https://bench.heronwang.cn")
    print("-" * 50)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
        server.server_close()


if __name__ == "__main__":
    main()
