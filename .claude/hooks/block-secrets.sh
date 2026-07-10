#!/usr/bin/env bash
# Pre-commit-style guard: refuse staging of secret files.
set -euo pipefail
BLOCKED="\.env$|google-credentials\.json$|settings\.local\.json$"
staged=$(git diff --cached --name-only 2>/dev/null || true)
if echo "$staged" | grep -Eq "$BLOCKED"; then
  echo "BLOCKED: attempt to commit a secret file (.env / google-credentials.json / settings.local.json)" >&2
  exit 1
fi
exit 0
