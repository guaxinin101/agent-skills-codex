#!/usr/bin/env bash
set -euo pipefail
(
  umask 077
  ref=${ADDY_REF:-main}
  case "$ref" in main|v1.2.1) ;; *) echo "Use main ou v1.2.1" >&2; exit 2;; esac
  dir=$(mktemp -d)
  trap 'rm -rf "$dir"' EXIT
  curl -fsSL "https://raw.githubusercontent.com/guaxinin101/agent-skills-codex/$ref/plugins/addy/tools/setup.py" -o "$dir/setup.py"
  python3 "$dir/setup.py" "$@"
)
