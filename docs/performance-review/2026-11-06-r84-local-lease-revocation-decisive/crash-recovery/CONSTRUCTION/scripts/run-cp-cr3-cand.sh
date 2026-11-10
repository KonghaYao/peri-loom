#!/usr/bin/env bash
# 便捷入口：候选臂（等价于 R84_CR3_ROLE=candidate bash run-cp-cr3.sh）
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R84_CR3_ROLE=candidate R84_CP_PORT="${R84_CP_PORT:-24210}" exec bash "$HERE/run-cp-cr3.sh"
