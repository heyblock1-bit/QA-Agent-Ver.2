#!/usr/bin/env bash
# Format a Python file if black is available; no-op otherwise.
set -euo pipefail
file="${1:-}"
[ -z "$file" ] && exit 0
case "$file" in
  *.py) command -v black >/dev/null 2>&1 && black -q "$file" || true ;;
esac
exit 0
