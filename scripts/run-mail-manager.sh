#!/usr/bin/env bash
set -euo pipefail

LOG_NAME=mail-manager
. /home/user/scripts/common-env.sh

wait_runtime_prepared

mkdir -p "${DATA_DIR}" "${EXPORT_HTML_DIR}" "$(dirname "${DATABASE_FILE}")" "${HOME}/logs"
if [ ! -e "${DATABASE_FILE}" ]; then
  install -m 0664 -o 1000 -g 1000 /dev/null "${DATABASE_FILE}"
fi

export DATABASE_URL="${DATABASE_URL:-sqlite:///${DATABASE_FILE}}"
export EXPORT_HTML_DIR
export APP_PORT="${APP_PORT:-19090}"

cd "${APP_DIR}"
log "starting MicroSoftEmailManage on 127.0.0.1:${APP_PORT}"
exec /home/user/.venv/bin/python icutool_mail.py
