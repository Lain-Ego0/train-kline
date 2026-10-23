#!/usr/bin/env bash
# 启动训练行情看板（只读读取 tfevents）
set -euo pipefail
cd "$(dirname "$0")"
exec python3 server.py "$@"
