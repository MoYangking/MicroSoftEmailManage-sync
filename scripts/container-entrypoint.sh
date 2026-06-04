#!/usr/bin/env bash
set -euo pipefail

rm -f /home/user/.runtime-prepared
rm -rf /home/user/.runtime-prepare.lock

exec "$@"
