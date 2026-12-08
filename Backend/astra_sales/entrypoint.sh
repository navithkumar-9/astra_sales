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
mkdir -p /app/logs /app/media /app/celerybeat_data 2>/dev/null || true
if [ "$(id -u)" = "0" ]; then
    chmod 0777 /app/logs 2>/dev/null || true
    find /app/logs -maxdepth 1 -name '*.log*' -exec chmod 0666 {} + 2>/dev/null || true
    chown -R astra:astra /app/media /app/celerybeat_data 2>/dev/null || true
    run_as_astra() { gosu astra "$@"; }
    exec_as_astra() { exec gosu astra "$@"; }
else
    run_as_astra() { "$@"; }
    exec_as_astra() { exec "$@"; }
fi

# If invoked for celery worker, beat, or exporter, do NOT run migrations or collect static
case "$1" in
    celery*|celery-prometheus-exporter*)
        SKIP_MIGRATIONS="1"
        ;;
esac

if [ "$1" = "celery" ]; then
    rm -f /tmp/celerybeat.pid
    # Ensure Celery Beat never crashes on a root-owned legacy schedule volume
    is_beat="0"
    for arg in "$@"; do
        if [ "$arg" = "beat" ]; then
            is_beat="1"
            break
        fi
    done
    if [ "$is_beat" = "1" ]; then
        adjusted_args=()
        skip_next="0"
        for ((i=1; i<=$#; i++)); do
            if [ "$skip_next" = "1" ]; then
                skip_next="0"
                continue
            fi
            arg="${!i}"
            sched_path=""
            sep_form="0"
            case "$arg" in
                --schedule=*)
                    sched_path="${arg#--schedule=}"
                    ;;
                --schedule|-s)
                    next_idx=$((i + 1))
                    if [ "$next_idx" -le "$#" ]; then
                        sched_path="${!next_idx}"
                        sep_form="1"
                        skip_next="1"
                    fi
                    ;;
            esac
            if [ -n "$sched_path" ]; then
                sched_dir="$(dirname "$sched_path")"
                writable="1"
                if ! mkdir -p "$sched_dir" 2>/dev/null || [ ! -w "$sched_dir" ]; then
                    writable="0"
                else
                    for existing in "${sched_path}"*; do
                        if [ -e "$existing" ] && [ ! -w "$existing" ]; then
                            writable="0"
                            break
                        fi
                    done
                fi
                if [ "$writable" = "0" ]; then
                    echo "WARNING: Celery Beat schedule path '$sched_path' is not writable; falling back to /tmp/celerybeat-schedule."
                    sched_path="/tmp/celerybeat-schedule"
                fi
                if [ "$sep_form" = "1" ]; then
                    adjusted_args+=("$arg" "$sched_path")
                else
                    adjusted_args+=("--schedule=$sched_path")
                fi
            else
                adjusted_args+=("$arg")
            fi
        done
        set -- "${adjusted_args[@]}"
    fi
fi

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

# Start server or execute passed command
if [ "$#" -gt 0 ]; then
    echo "Executing command: $@"
    exec_as_astra "$@"
else
    echo "Starting Django development server on 0.0.0.0:8000..."
    exec_as_astra python manage.py runserver 0.0.0.0:8000
fi
