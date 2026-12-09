#!/bin/bash
set -e

echo "=========================================="
echo "  Astra Sales - Backend Entrypoint"
echo "=========================================="

# Wait for MySQL to be ready
echo "Waiting for MySQL at ${MYSQL_HOST:-mysql}:${MYSQL_PORT:-3306}..."

# Remove manual python loop since docker-compose service_healthy handles this.
# This prevents the entrypoint from misidentifying MySQL as "ready" too early.

# Drop privileges safely after ensuring volume and bind-mounted log dirs are writable by astra
mkdir -p /app/logs /app/media 2>/dev/null || true
if [ "$(id -u)" = "0" ]; then
    chmod 0777 /app/logs 2>/dev/null || true
    find /app/logs -maxdepth 1 -name '*.log*' -exec chmod 0666 {} + 2>/dev/null || true
    chown -R astra:astra /app/media 2>/dev/null || true
    run_as_astra() { gosu astra "$@"; }
    exec_as_astra() { exec gosu astra "$@"; }
else
    run_as_astra() { "$@"; }
    exec_as_astra() { exec "$@"; }
fi

should_start_internal_cron() {
    case "${ENABLE_INTERNAL_CRON:-true}" in
        false|FALSE|0|no|NO) return 1 ;;
    esac
    if [ "$#" -eq 0 ] || [ "$1" = "gunicorn" ]; then
        return 0
    fi
    if [ "$1" = "python" ] && [ "${2:-}" = "manage.py" ] && [ "${3:-}" = "runserver" ]; then
        return 0
    fi
    return 1
}

configure_and_start_cron() {
    if [ "$(id -u)" != "0" ] || ! command -v cron >/dev/null 2>&1; then
        return 0
    fi
    chmod +x /app/cron/run_cron_job.sh 2>/dev/null || true
    if python3 -m astra_sales.cron_config \
        --write-env /tmp/astra_cron.env \
        --write-crontab /etc/cron.d/astra-auto-mail \
        --sync-timezone; then
        chown astra:astra /tmp/astra_cron.env && chmod 0600 /tmp/astra_cron.env
        chown root:root /etc/cron.d/astra-auto-mail && chmod 0644 /etc/cron.d/astra-auto-mail
        rm -f /var/run/crond.pid
        cron
        echo "Internal cron scheduler started (TZ=${CELERY_TIMEZONE:-Asia/Kolkata})."
    else
        echo "WARNING: Failed to configure internal cron scheduler."
    fi
}

# If invoked for celery worker or exporter, do NOT run migrations or collect static
case "$1" in
    celery*|celery-prometheus-exporter*)
        SKIP_MIGRATIONS="1"
        ;;
esac

if [ "$SKIP_MIGRATIONS" != "1" ] && [ "$SKIP_MIGRATIONS" != "true" ]; then
    # Run Django migrations
    echo "Running database migrations..."
    run_as_astra python manage.py migrate --noinput
    echo "Migrations complete!"

    # Collect static files
    echo "Collecting static files..."
    run_as_astra python manage.py collectstatic --noinput 2>/dev/null || true
    echo "Static files collected!"
else
    echo "SKIP_MIGRATIONS is set. Bypassing database migrations and static file collection."
fi

if should_start_internal_cron "$@"; then
    configure_and_start_cron
fi

# Start server or execute passed command
if [ "$#" -gt 0 ]; then
    echo "Executing command: $@"
    exec_as_astra "$@"
else
    echo "Starting Django development server on 0.0.0.0:8000..."
    exec_as_astra python manage.py runserver 0.0.0.0:8000
fi
