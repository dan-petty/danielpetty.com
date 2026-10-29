# Design

## Decisions

- **Pin the image tag to v0.14.4-nginx-8.4-bookworm.**: It is the current upstream release. It includes security fixes from v0.12.8 and v0.12.10. The old tag never resolved, so no running instance is affected.
- **Create a separate Pixelfed env file mounted at /var/www/.env.**: It matches the upstream jippi/docker-pixelfed layout. It prevents GITHUB_TOKEN and other stack variables from leaking into Pixelfed containers. It gives Laravel a writable .env for key generation.
- **Use gosu www-data for worker and scheduler commands.**: It matches the upstream compose.yaml. It drops privileges from root to the www-data user. It replaces the hand-rolled schedule:run loop with the native schedule:work command.
- **Delete scripts/pixelfed-init.sh and the setup-pixelfed Makefile target.**: The image entrypoint already runs key:generate, storage:link, and migrate on first boot. The script's key:generate --show output is corrupted by entrypoint log lines. The storage:link and cache steps run in throwaway containers and are discarded.
- **Keep DB_PASSWORD in the stack .env and pass it via the environment block.**: pixelfed-db reads it from the stack .env. Passing it via environment: to Pixelfed containers avoids duplicating the value in the Pixelfed env file.

## Rejected alternatives

- **Keep using the stack .env via env_file for Pixelfed services.**: docker-compose.yml lines 105 and 127 show env_file: .env on worker and scheduler. This leaks GITHUB_TOKEN to Pixelfed containers. The worker and scheduler inherit the apex APP_DOMAIN instead of the Pixelfed subdomain.
- **Reduce the init script to user:create only.**: The image entrypoint already handles key generation and migrations. Keeping any part of the script adds a manual step with no benefit. The key:generate --show output is corrupted by entrypoint logs regardless.
- **Use v0.12.10-nginx-8.4-bookworm instead of v0.14.4.**: v0.12.10 is an older release. It does not include the fixes and features from v0.13.x and v0.14.x. The issue body states upstream is at v0.14.4.
- **Move DB_PASSWORD into the Pixelfed env file.**: pixelfed-db reads POSTGRES_PASSWORD from the stack .env (docker-compose.yml:151). Moving it to the Pixelfed env file would require pixelfed-db to also read from that file, adding complexity with no benefit.
