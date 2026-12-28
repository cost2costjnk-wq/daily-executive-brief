#!/usr/bin/env bash
set -euo pipefail

# Installs a local cron job running daily at 8:00 AM Nepal Time (Asia/Kathmandu).
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="$(command -v python3)"
LOG_FILE="${REPO_DIR}/state/cron.log"

mkdir -p "${REPO_DIR}/state"
CRON_LINE="0 8 * * * TZ=Asia/Kathmandu cd ${REPO_DIR} && ${PYTHON_BIN} -m src.generate_report --mode daily >> ${LOG_FILE} 2>&1"

if ! crontab -l 2>/dev/null | grep -Fq "src.generate_report"; then
  (crontab -l 2>/dev/null || true; echo "CRON_TZ=Asia/Kathmandu"; echo "${CRON_LINE}") | crontab -
  echo "Installed daily 8:00 AM NPT cron job:"
  echo "  ${CRON_LINE}"
else
  echo "Daily Executive Brief cron job already exists."
fi
