#!/usr/bin/env bash
set -euo pipefail

export HOME="${HOME:-/home/user}"
export APP_DIR="${APP_DIR:-/home/user/app}"
export DATA_DIR="${DATA_DIR:-/data}"
export DATABASE_FILE="${DATABASE_FILE:-/data/mail.db}"
export EXPORT_HTML_DIR="${EXPORT_HTML_DIR:-/data/html}"
export RUNTIME_MARKER="${RUNTIME_MARKER:-${HOME}/.runtime-prepared}"

log() {
  printf '[%s] [%s] %s\n' "$(date '+%F %T')" "${LOG_NAME:-runtime}" "$*"
}

fail() {
  log "ERROR: $*"
  exit 1
}

wait_file() {
  local path="$1"
  local name="$2"
  local timeout="${3:-120}"
  local elapsed=0

  while [ "${elapsed}" -lt "${timeout}" ]; do
    [ -f "${path}" ] && return 0
    sleep 1
    elapsed="$((elapsed + 1))"
  done

  fail "${name} did not create ${path}"
}

wait_runtime_prepared() {
  wait_file "${RUNTIME_MARKER}" "runtime preparation" "${RUNTIME_PREPARE_TIMEOUT:-2100}"
}
