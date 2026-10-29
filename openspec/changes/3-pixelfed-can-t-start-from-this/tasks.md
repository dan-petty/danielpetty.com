# Tasks

## 1. Pin valid image tag and create Pixelfed env file

Reads: None.. Changes: None..

- [ ] 1.1 Run docker compose config and verify: (1) all three Pixelfed services use image v0.14.4-nginx-8.4-bookworm, (2) no Pixelfed service has env_file referencing .env, (3) a volume mount at /var/www/.env exists in all three, (4) APP_DOMAIN and APP_URL are identical in all three, (5) GITHUB_TOKEN is absent from all three., and verify that `docker compose config | grep -c 'v0.14.4-nginx-8.4-bookworm' | grep -q '3' && docker compose config | grep -A20 'pixelfed-app' | grep -v 'GITHUB_TOKEN' | grep -q 'APP_DOMAIN'` fails on the base
- [ ] 1.2 In docker-compose.yml: change all three image tags from v0.12.7-nginx to v0.14.4-nginx-8.4-bookworm. Remove the env_file block from pixelfed-app, pixelfed-worker, and pixelfed-scheduler. Add a YAML anchor (e.g. &pixelfed_env) with the Pixelfed environment variables: APP_NAME, APP_URL, APP_DOMAIN, ADMIN_DOMAIN, SESSION_DOMAIN, DB_CONNECTION, DB_HOST, DB_PORT, DB_DATABASE, DB_USERNAME, DB_PASSWORD, REDIS_HOST, REDIS_PORT, ACTIVITY_PUB, FEDERATION_ENABLED. Apply the anchor to all three services. Add a volume mount ./pixelfed.env:/var/www/.env (writable) to all three services. Create pixelfed.env.example with APP_KEY=base64:GENERATED_BY_ENTRYPOINT, APP_DOMAIN, APP_URL, DB_HOST, DB_PORT, DB_DATABASE, DB_USERNAME, REDIS_HOST, REDIS_PORT., and verify that `docker compose config | grep -c 'v0.14.4-nginx-8.4-bookworm' | grep -q '3' && docker compose config | grep -A20 'pixelfed-app' | grep -v 'GITHUB_TOKEN' | grep -q 'APP_DOMAIN'` passes
- [ ] 1.3 Remove the PIXELFED_APP_KEY line from .env.example. Add a note that pixelfed.env.example must be copied to pixelfed.env before first start., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## 2. Fix worker and scheduler commands

Reads: None.. Changes: None..

- [ ] 2.1 Run docker compose config and verify: pixelfed-worker command is ["gosu", "www-data", "php", "artisan", "horizon"] and pixelfed-scheduler command is ["gosu", "www-data", "php", "artisan", "schedule:work"]., and verify that `docker compose config | grep -A1 'pixelfed-worker' | grep -q 'gosu' && docker compose config | grep -A1 'pixelfed-scheduler' | grep -q 'schedule:work'` fails on the base
- [ ] 2.2 In docker-compose.yml: change pixelfed-worker command from ["php", "artisan", "horizon"] to ["gosu", "www-data", "php", "artisan", "horizon"]. Change pixelfed-scheduler command from the while-true loop to ["gosu", "www-data", "php", "artisan", "schedule:work"]., and verify that `docker compose config | grep -A1 'pixelfed-worker' | grep -q 'gosu' && docker compose config | grep -A1 'pixelfed-scheduler' | grep -q 'schedule:work'` passes
- [ ] 2.3 None., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## 3. Remove broken init script and update docs

Reads: None.. Changes: None..

- [ ] 3.1 Verify that scripts/pixelfed-init.sh does not exist, the Makefile has no setup-pixelfed target, and README.md does not reference setup-pixelfed or PIXELFED_APP_KEY., and verify that `test ! -f scripts/pixelfed-init.sh && ! grep -q 'setup-pixelfed' Makefile && ! grep -q 'PIXELFED_APP_KEY' .env.example` fails on the base
- [ ] 3.2 Delete scripts/pixelfed-init.sh. Remove the setup-pixelfed target from the Makefile. Update README.md: remove the setup-pixelfed step. Add a note that the image entrypoint generates the key and runs migrations on first boot. Document that the only manual step is docker compose exec pixelfed-app php artisan user:create to create an admin account., and verify that `test ! -f scripts/pixelfed-init.sh && ! grep -q 'setup-pixelfed' Makefile && ! grep -q 'PIXELFED_APP_KEY' .env.example` passes
- [ ] 3.3 Update README.md to reflect the new startup flow: copy pixelfed.env.example to pixelfed.env, run make up, create admin user., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## Workflow follow-up

- Pending a person: review the diff in tuicr (tuicr -r <base>..HEAD).
