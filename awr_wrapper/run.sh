#!/usr/bin/env bash
# Main entry point (run inside WSL).
#   ./run.sh          check BOM, reference sim, then build + simulate in AWR
#   ./run.sh ref      only BOM check + reference sim (no AWR needed)
#   ./run.sh build    build in AWR without simulating
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
MODE="${1:-all}"
python3 scripts/check_bom.py
python3 scripts/ref_sim.py
[ "$MODE" = ref ] && exit 0
PY="${WIN_PYTHON:-py.exe}"
command -v "$PY" >/dev/null || { echo "Windows Python not found. Install it on Windows, or set WIN_PYTHON=/mnt/c/.../python.exe"; exit 1; }
ARGS=(); [ "$MODE" = build ] && ARGS+=(--no-sim)
"$PY" "$(wslpath -w scripts/build_awr.py)" "${ARGS[@]}"
