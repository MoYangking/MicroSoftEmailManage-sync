#!/usr/bin/env bash
set -euo pipefail

LOG_NAME=prepare-runtime
. /home/user/scripts/common-env.sh

LOCK_DIR="${HOME}/.runtime-prepare.lock"

if [ -f "${RUNTIME_MARKER}" ]; then
  exit 0
fi

while ! mkdir "${LOCK_DIR}" 2>/dev/null; do
  if [ -f "${RUNTIME_MARKER}" ]; then
    exit 0
  fi
  sleep 1
done
trap 'rmdir "${LOCK_DIR}" 2>/dev/null || true' EXIT

if [ -f "${RUNTIME_MARKER}" ]; then
  exit 0
fi

/home/user/scripts/wait-for-sync.sh

mkdir -p "${DATA_DIR}" "${EXPORT_HTML_DIR}" "${HOME}/logs" "$(dirname "${DATABASE_FILE}")"

if [ ! -e "${DATABASE_FILE}" ]; then
  install -m 0664 -o 1000 -g 1000 /dev/null "${DATABASE_FILE}"
fi

chmod 755 / /home "${HOME}" "${DATA_DIR}" 2>/dev/null || true
chown -R 1000:1000 "${HOME}/logs" "${DATA_DIR}" 2>/dev/null || true

date '+%s' > "${RUNTIME_MARKER}"
chown 1000:1000 "${RUNTIME_MARKER}" 2>/dev/null || true
log "runtime prepared"
