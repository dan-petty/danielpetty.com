#!/usr/bin/env bash
# ==============================================================================
# Automated Database & State Backup Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKUP_DIR="${ROOT_DIR}/backups"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"

mkdir -p "${BACKUP_DIR}"

echo "==> Starting backup at ${TIMESTAMP}..."

# 1. Pixelfed PostgreSQL Database Backup
if docker compose ps pixelfed-db | grep -q "Up"; then
    echo "Dumping Pixelfed PostgreSQL database..."
    docker compose exec -T pixelfed-db pg_dump -U pixelfed pixelfed | gzip > "${BACKUP_DIR}/pixelfed_${TIMESTAMP}.sql.gz"
    echo "  Saved to: ${BACKUP_DIR}/pixelfed_${TIMESTAMP}.sql.gz"
else
    echo "Pixelfed database container is not running, skipping database dump."
fi

# 2. Event Stream SQLite Backup
if [ -f "${ROOT_DIR}/data/events.db" ]; then
    echo "Backing up Event Stream SQLite database..."
    sqlite3 "${ROOT_DIR}/data/events.db" ".backup '${BACKUP_DIR}/events_${TIMESTAMP}.db'"
    echo "  Saved to: ${BACKUP_DIR}/events_${TIMESTAMP}.db"
fi

# 3. Retention: Purge backups older than 14 days
find "${BACKUP_DIR}" -type f -mtime +14 -name "*.gz" -delete || true
find "${BACKUP_DIR}" -type f -mtime +14 -name "*.db" -delete || true

echo "==> Backup process completed."
