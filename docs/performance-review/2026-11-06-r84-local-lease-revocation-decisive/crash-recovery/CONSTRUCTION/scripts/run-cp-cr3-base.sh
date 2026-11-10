#!/usr/bin/env bash
# 便捷入口：base 对照臂（等价于 R84_CR3_ROLE=base bash run-cp-cr3.sh）
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R84_CR3_ROLE=base R84_CP_PORT="${R84_CP_PORT:-24211}" exec bash "$HERE/run-cp-cr3.sh"
