#!/usr/bin/env bash
# 源码目录启动入口
set -euo pipefail
cd "$(dirname "$0")"
exec python3 train-kline.py "$@"
