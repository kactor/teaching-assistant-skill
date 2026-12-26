#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_PATH="$("${SCRIPT_DIR}/ensure_runtime.sh")"
exec "${PYTHON_PATH}" "$@"
