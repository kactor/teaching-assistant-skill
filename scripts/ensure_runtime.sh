#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
RUNTIME_DIR="${SHIT_RUNTIME_DIR:-${SKILL_DIR}/.runtime}"
REQUIREMENTS_PATH="${SKILL_DIR}/requirements.txt"
CHECK_SCRIPT="${SCRIPT_DIR}/check_runtime.py"
PYTHON_PATH="${RUNTIME_DIR}/bin/python"
MARKER_PATH="${RUNTIME_DIR}/.runtime.sha256"

if [[ "$(uname -s)" != "Linux" ]]; then
    echo "This skill runtime supports Linux only." >&2
    exit 1
fi

runtime_hash="$(
    for path in "${REQUIREMENTS_PATH}" "${CHECK_SCRIPT}" "${SCRIPT_DIR}/ensure_runtime.sh"; do
        sha256sum "${path}" | awk '{print $1}'
    done \
        | sha256sum \
        | awk '{print $1}'
)"

runtime_is_ready() {
    [[ -x "${PYTHON_PATH}" ]] || return 1
    [[ -f "${MARKER_PATH}" ]] || return 1
    [[ "$(<"${MARKER_PATH}")" == "${runtime_hash}" ]] || return 1
    "${PYTHON_PATH}" "${CHECK_SCRIPT}" --quick --quiet >/dev/null 2>&1
}

if runtime_is_ready; then
    printf '%s\n' "${PYTHON_PATH}"
    exit 0
fi

LOCK_DIR="${RUNTIME_DIR}.bootstrap.lock"
lock_attempts=0
until mkdir "${LOCK_DIR}" 2>/dev/null; do
    if runtime_is_ready; then
        printf '%s\n' "${PYTHON_PATH}"
        exit 0
    fi
    lock_attempts=$((lock_attempts + 1))
    if (( lock_attempts >= 300 )); then
        echo "Timed out waiting for runtime bootstrap lock: ${LOCK_DIR}" >&2
        exit 1
    fi
    sleep 0.2
done
trap 'rmdir "${LOCK_DIR}" 2>/dev/null || true' EXIT

if runtime_is_ready; then
    printf '%s\n' "${PYTHON_PATH}"
    exit 0
fi

echo "Creating the skill-owned Linux runtime at ${RUNTIME_DIR}" >&2
rm -rf "${RUNTIME_DIR}"
mkdir -p "$(dirname "${RUNTIME_DIR}")"

uv_path=""
for candidate in "$(command -v uv 2>/dev/null || true)" "${HOME}/.local/bin/uv"; do
    if [[ -n "${candidate}" && -x "${candidate}" ]]; then
        uv_path="${candidate}"
        break
    fi
done

if [[ -n "${uv_path}" ]]; then
    "${uv_path}" venv "${RUNTIME_DIR}" --python 3.12 --seed >&2
    "${uv_path}" pip install --python "${PYTHON_PATH}" -r "${REQUIREMENTS_PATH}" >&2
else
    base_python=""
    for candidate in python3.12 python3.11 python3; do
        if command -v "${candidate}" >/dev/null 2>&1 && "${candidate}" -c 'import sys; raise SystemExit(sys.version_info < (3, 11))'; then
            base_python="$(command -v "${candidate}")"
            break
        fi
    done
    if [[ -z "${base_python}" ]]; then
        echo "Install uv or Python 3.11+ to bootstrap the skill runtime." >&2
        exit 1
    fi
    "${base_python}" -m venv "${RUNTIME_DIR}" >&2
    "${PYTHON_PATH}" -m pip install --upgrade pip >&2
    "${PYTHON_PATH}" -m pip install -r "${REQUIREMENTS_PATH}" >&2
fi

"${PYTHON_PATH}" "${CHECK_SCRIPT}" --quiet
printf '%s\n' "${runtime_hash}" > "${MARKER_PATH}"
printf '%s\n' "${PYTHON_PATH}"
