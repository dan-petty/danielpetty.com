# compose-stack Specification

## Purpose

The local Docker Compose development stack: the PostgreSQL data mount, its version, the CI startup check of the database, cache and event stream services, and the upgrade of an old local database volume.

## Requirements

### Requirement: PostgreSQL data mount
The `pixelfed-db` service SHALL mount the volume `postgres_data` at `/var/lib/postgresql`.

#### Scenario: Render the Compose configuration
- **WHEN** an agent runs `cp .env.example .env && cp pixelfed.env.example pixelfed.env && docker compose config`
- **THEN** the command exits 0, and its output shows `postgres_data` mounted at `/var/lib/postgresql` in service `pixelfed-db`

### Requirement: PostgreSQL version text
The `pixelfed-db` service comment, `README.md` and `ARCHITECTURE.md` SHALL name PostgreSQL 19 for this database.

#### Scenario: Find the database version text
- **WHEN** an agent runs `grep -q 'PostgreSQL 19' docker-compose.yml && grep -q 'PostgreSQL 19' README.md && grep -q 'PostgreSQL 19' ARCHITECTURE.md && ! grep -q 'PostgreSQL 17' docker-compose.yml README.md ARCHITECTURE.md`
- **THEN** the command exits 0

### Requirement: CI Compose service startup
The `validate-docker-compose` job SHALL start `pixelfed-db`, `pixelfed-redis` and `event-stream` with `docker compose up --wait`.

#### Scenario: The workflow passes static validation
- **WHEN** an agent runs `actionlint .github/workflows/ci.yml`
- **THEN** the command exits 0, and the `validate-docker-compose` job runs `docker compose up --wait pixelfed-db pixelfed-redis event-stream` after the image build and pull steps

#### Scenario: Start Compose services in CI
- **WHEN** the `validate-docker-compose` job runs `docker compose up --wait pixelfed-db pixelfed-redis event-stream` in a pull request
- **THEN** the command exits 0, and Docker Compose reports each named service as healthy or running

### Requirement: Local volume upgrade steps
`README.md` SHALL give steps to dump an existing `postgres_data` volume with the old PostgreSQL image and load the data into PostgreSQL 19. The steps SHALL remove the old volume after a check of the dump and before the first start of PostgreSQL 19, because the image does not start with the old data.

#### Scenario: Find the local volume upgrade steps
- **WHEN** an agent runs `grep -n -E 'pg_dump|psql|pg_restore' README.md`
- **THEN** the output includes a dump command for the old `postgres_data` volume and a load command for the new PostgreSQL 19 database

#### Scenario: The order of the upgrade steps
- **WHEN** a person reads the upgrade steps of `README.md` from the first to the last
- **THEN** the order is: dump, check of the dump, `docker volume rm` of the old volume, start of `pixelfed-db` alone, load, start of the full stack
