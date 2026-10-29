## Purpose
Defines the container configuration, environment delivery, and lifecycle commands for the Pixelfed social media service in this stack.

## ADDED Requirements

### Requirement: valid-image-tag
The Pixelfed services SHALL use an image tag that resolves on ghcr.io.

#### Scenario: pull succeeds for all three services
- **WHEN** docker compose pull pixelfed-app pixelfed-worker pixelfed-scheduler is run
- **THEN** all three images download without a manifest-not-found error and exit code is 0

### Requirement: app-key-delivery
A Pixelfed-specific environment file SHALL be mounted writable at /var/www/.env in the app, worker, and scheduler containers.

#### Scenario: key persists across restart
- **WHEN** docker compose down && docker compose up is run on fresh volumes and pixelfed-app reports healthy
- **THEN** docker compose exec pixelfed-app php artisan about shows a non-empty APP_KEY value

### Requirement: consistent-domain
The APP_DOMAIN and APP_URL values SHALL be identical across pixelfed-app, pixelfed-worker, and pixelfed-scheduler.

#### Scenario: config shows same domain in all three
- **WHEN** docker compose config is run
- **THEN** APP_DOMAIN and APP_URL are the same string in the pixelfed-app, pixelfed-worker, and pixelfed-scheduler sections

### Requirement: no-token-leak
The GITHUB_TOKEN variable SHALL NOT be present in any Pixelfed container environment.

#### Scenario: config has no token in Pixelfed services
- **WHEN** docker compose config is run
- **THEN** GITHUB_TOKEN is absent from the pixelfed-app, pixelfed-worker, and pixelfed-scheduler sections

### Requirement: worker-command
The pixelfed-worker service SHALL run gosu www-data php artisan horizon.

#### Scenario: worker uses gosu to drop privileges
- **WHEN** docker compose config is run
- **THEN** the pixelfed-worker command array starts with gosu www-data and ends with php artisan horizon

### Requirement: scheduler-command
The pixelfed-scheduler service SHALL run gosu www-data php artisan schedule:work.

#### Scenario: scheduler uses native schedule:work
- **WHEN** docker compose config is run
- **THEN** the pixelfed-scheduler command array starts with gosu www-data and ends with php artisan schedule:work
