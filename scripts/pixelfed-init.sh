#!/usr/bin/env bash
# ==============================================================================
# Pixelfed Initialization & First-Time Setup Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${ROOT_DIR}"

echo "==> [1/5] Checking environment configuration..."
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "PLEASE EDIT .env AND SET SECURE PASSWORDS/DOMAINS BEFORE PROCEEDING."
fi

echo "==> [2/5] Starting database and cache services..."
docker compose up -d pixelfed-db pixelfed-redis

echo "Waiting for PostgreSQL database to be healthy..."
until docker compose exec -T pixelfed-db pg_isready > /dev/null 2>&1; do
    echo "  Waiting for database readiness..."
    sleep 2
done

echo "==> [3/5] Generating Pixelfed App Key if not present..."
CURRENT_KEY=$(grep "^PIXELFED_APP_KEY=" .env | cut -d'=' -f2- || true)
if [ -z "${CURRENT_KEY}" ] || [ "${CURRENT_KEY}" = "base64:GENERATE_KEY_BEFORE_STARTING" ]; then
    NEW_KEY=$(docker compose run --rm pixelfed-app php artisan key:generate --show)
    sed -i "s|^PIXELFED_APP_KEY=.*|PIXELFED_APP_KEY=${NEW_KEY}|" .env
    echo "Generated and saved new APP_KEY."
fi

echo "==> [4/5] Running database migrations..."
docker compose run --rm pixelfed-app php artisan migrate --force

echo "==> [5/5] Linking storage and optimizing cache..."
docker compose run --rm pixelfed-app php artisan storage:link || true
docker compose run --rm pixelfed-app php artisan config:cache || true
docker compose run --rm pixelfed-app php artisan route:cache || true

echo ""
echo "========================================================================"
echo " Pixelfed initialization completed successfully!"
echo " Next steps:"
echo " 1. Create your administrator account:"
echo "    docker compose exec pixelfed-app php artisan user:create"
echo " 2. Start the full stack:"
echo "    docker compose up -d"
echo "========================================================================"
