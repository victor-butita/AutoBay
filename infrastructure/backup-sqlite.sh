#!/usr/bin/env bash
# Nightly SQLite backup helper (emergency/single-node only).
# Prefer MariaDB dumps in production.
set -euo pipefail

ROOT="${AUTOBAY_ROOT:-/var/www/autobay}"
DB_FILE="${AUTOBAY_DB:-$ROOT/backend/autobay.db}"
DEST_DIR="${AUTOBAY_BACKUP_DIR:-/var/backups/autobay}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$DEST_DIR"
if [[ ! -f "$DB_FILE" ]]; then
  echo "Database file not found: $DB_FILE" >&2
  exit 1
fi

DEST="$DEST_DIR/autobay-$STAMP.db"
sqlite3 "$DB_FILE" ".backup '$DEST'"
gzip -f "$DEST"
find "$DEST_DIR" -name 'autobay-*.db.gz' -mtime +14 -delete
echo "Backup written: ${DEST}.gz"
