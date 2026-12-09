#!/bin/bash
set -euo pipefail

CRON_ENV_FILE="/tmp/astra_cron.env"
if [ -r "$CRON_ENV_FILE" ]; then
    set -a
    # shellcheck disable=SC1090
    . "$CRON_ENV_FILE"
    set +a
fi

cd /app

LOG_FILE="/app/logs/cron.log"
if ! ( mkdir -p /app/logs && touch "$LOG_FILE" ) 2>/dev/null; then
    LOG_FILE="/tmp/astra_cron.log"
fi

if [ -f "$LOG_FILE" ] && [ "$(wc -c < "$LOG_FILE" 2>/dev/null || echo 0)" -gt 10485760 ]; then
    mv -f "$LOG_FILE" "${LOG_FILE}.1" 2>/dev/null || true
fi

timestamp="$(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "[$timestamp] START: $*" >> "$LOG_FILE"

set +e
"$@" >> "$LOG_FILE" 2>&1
exit_code=$?
set -e

end_timestamp="$(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "[$end_timestamp] END (exit=$exit_code): $*" >> "$LOG_FILE"
exit "$exit_code"
