# Tasks

## 1. Fix the PostgreSQL data mount and version text

Kind: manifests. Changes: `docker-compose.yml`.

- [ ] 1.1 In `docker-compose.yml`, change the `pixelfed-db` volume mount from `postgres_data:/var/lib/postgresql/data` to `postgres_data:/var/lib/postgresql` and update the service comment to name PostgreSQL 19.
  - Verification: `$ cp .env.example .env && cp pixelfed.env.example pixelfed.env && docker compose config | grep -B4 -A2 'target: /var/lib/postgresql'` shows `postgres_data` at `/var/lib/postgresql` under `pixelfed-db`, and `$ grep -n 'PostgreSQL 19' docker-compose.yml` prints the comment

## 2. Document the local volume upgrade

Kind: documents. Changes: `README.md`, `ARCHITECTURE.md`.

- [ ] 2.1 In `README.md`, replace the PostgreSQL 17 references in the overview and architecture diagram with PostgreSQL 19.
  - Verification: `$ grep -q 'PostgreSQL 19' README.md && ! grep -q 'PostgreSQL 17' README.md` exits 0
- [ ] 2.2 In `ARCHITECTURE.md`, name PostgreSQL 19 and `postgres:19-alpine` for the Compose stack in the sentence about the local Compose development stack and in the sentence about the data stores. The second sentence says that the majors match the hosted cluster: correct it, because the cluster runs PostgreSQL 18.
  - Verification: `$ grep -c 'postgres:19-alpine' ARCHITECTURE.md` prints 2 and `$ ! grep -qE 'PostgreSQL 17|postgres:17' ARCHITECTURE.md` exits 0
- [ ] 2.3 In `README.md` under "Local Development Stack", add steps that dump an old `postgres_data` volume with the old PostgreSQL image (`pg_dump`) and load the dump into PostgreSQL 19 (`psql`), using the database credentials from `.env` and the volume name from `docker volume ls`, with no secret in the text. Give the steps in this order: dump, check that the dump ends with `PostgreSQL database dump complete`, remove the old volume with `docker volume rm`, start `pixelfed-db` alone with `docker compose up --wait pixelfed-db`, load the dump, start the full stack. Say that PostgreSQL 19 stops with status 1 when the volume holds the old data.
  - Verification: `$ grep -q 'PostgreSQL 19' README.md && ! grep -q 'PostgreSQL 17' README.md && grep -n -E 'pg_dump|psql' README.md` exits 0 and prints both the dump and load commands

## 3. Start the Compose services in CI

Kind: workflows. Changes: `.github/workflows/ci.yml`.

- [ ] 3.1 In the `validate-docker-compose` job of `.github/workflows/ci.yml`, add a step after the image build and pull steps that runs `docker compose up --wait pixelfed-db pixelfed-redis event-stream`.
  - Verification: `$ actionlint .github/workflows/ci.yml` exits 0 and `$ grep -n 'docker compose up --wait pixelfed-db pixelfed-redis event-stream' .github/workflows/ci.yml` prints the new step

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.
- Pending an agent: after the merge, run `devops gh run list --workflow ci.yml --branch main --limit 1 --json databaseId,conclusion,headSha` and `devops gh run view <databaseId> --log` and post one comment on #447 with the result that the run for the merge commit has conclusion `success` and that job `validate-docker-compose` passes with the `docker compose up --wait pixelfed-db pixelfed-redis event-stream` step. A failed check stops with the output on #447 after at most 1 retry.
