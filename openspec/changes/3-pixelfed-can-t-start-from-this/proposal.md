# Proposal

## Why

The Pixelfed services in this stack cannot start. The image tag returns 404 on ghcr.io. The APP_KEY is stored as PIXELFED_APP_KEY with no mapping to APP_KEY. The worker and scheduler inherit the wrong APP_DOMAIN and receive GITHUB_TOKEN via env_file. The init script captures corrupted output from the entrypoint. See #3.

## What Changes

- Pin all three Pixelfed image tags to v0.14.4-nginx-8.4-bookworm.
- Create a pixelfed.env.example file with APP_KEY, APP_DOMAIN, APP_URL, DB and Redis settings.
- Mount the Pixelfed env file at /var/www/.env in app, worker, and scheduler via a YAML anchor.
- Remove env_file (.env) from all three Pixelfed services.
- Pass DB_PASSWORD via the environment block so pixelfed-db and Pixelfed read one value.
- Set pixelfed-worker command to gosu www-data php artisan horizon.
- Set pixelfed-scheduler command to gosu www-data php artisan schedule:work.
- Delete scripts/pixelfed-init.sh and the setup-pixelfed Makefile target.
- Remove PIXELFED_APP_KEY from .env.example.
- Update README to document the new startup flow.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `pixelfed-deployment`: valid-image-tag, app-key-delivery, consistent-domain, no-token-leak, worker-command, scheduler-command

### Modified Capabilities

None.

## Impact

None.

## Feasibility

- The issue states the tag v0.12.7-nginx returns 404 on ghcr.io. The published tags carry a PHP/Debian suffix such as -8.4-bookworm. This is confirmed by the issue body citing a manifest request on 2026-10-09.
- The APP_KEY gap is confirmed in docker-compose.yml: no APP_KEY appears in any Pixelfed environment block. .env.example:33 stores it as PIXELFED_APP_KEY with no mapping.
- The env_file leak is confirmed at docker-compose.yml lines 105 and 127: pixelfed-worker and pixelfed-scheduler load the stack .env, which contains GITHUB_TOKEN.
- The init script corruption is confirmed by the issue body: the image entrypoint logs to stdout before the command runs, so key:generate --show output includes log lines.
- First check: run docker compose pull pixelfed-app pixelfed-worker pixelfed-scheduler and confirm exit code 0.
- Second check: run docker compose config and verify APP_DOMAIN, APP_URL, DB_PASSWORD are identical across all three Pixelfed services and GITHUB_TOKEN is absent.
- Third check: run docker compose up -d pixelfed-app, wait for healthy, then run docker compose exec pixelfed-app php artisan about and confirm APP_KEY is non-empty.

## Existing Tool Considered

jippi/docker-pixelfed (ghcr.io/jippi/docker-pixelfed) is the open, maintained Pixelfed Docker image. The change uses it as-is with its documented entrypoint and compose layout. It deletes scripts/pixelfed-init.sh (approximately 40 lines of shell) which the image entrypoint already replaces.
