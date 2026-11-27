# Proposal

## Why

Pixelfed 0.15.2 refuses a personal access key when the id of its account equals the id of its OAuth client. The `pixelfed-setup` Job made client 1 reserved and client 2 for personal access keys, so a key of the account with the id 2 gets HTTP 401 from `GET /api/v1/accounts/verify_credentials` (#94). The change moves the OAuth client ids to 100000 and higher, removes the reserved client, proves a key of the account with the id 2 with the Job's own commands in a local run, and gives the steps that move the live host.

## What Changes

- Move `oauth_clients_id_seq` to the larger of 100000 and the largest client id plus one, with `setval`, in the `passport:clients` block of `k8s/pixelfed/job.yaml` after `php artisan migrate --force` and before the personal client, and delete the reserved client-credentials client.
- Add `scripts/pixelfed-personal-key-check.sh`, which runs the `passport:keys` and `passport:clients` blocks of a Job manifest on the local stack, makes the accounts with the ids 1 and 2, mints a key for the account with the id 2, and exits non-zero unless the key comes from a client with an id of at least 100000 and the credentials check prints 200. With the Job of the base commit, the key comes from client 2 and gets 401.
- Rewrite the account note and the OAuth and API Access bullet of `README.md` so the note no longer warns about the account with the id 2 and the bullet states that the client ids start at 100000 and that one client issues the personal access keys.
- Add the live-host steps to the Operational Considerations of `README.md`: list the active keys of client 2, move the client sequence, make the new personal-access-key client, revoke client 2, and make new keys. The steps state that each key of client 2 gets HTTP 401 after the revocation, and that the owner makes a new key in Settings > Applications and puts it in each tool that used an old key.
- Add the OAuth client id requirement to the capability `pixelfed-settings`, with the live check as the proof of its scenario; the local replay of group 2 proves the Job's part.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pixelfed-settings`: OAuth client ids start at 100000

## Impact

- Code: `k8s/pixelfed/job.yaml`, `scripts/pixelfed-personal-key-check.sh`
- Documents: `README.md`

## Feasibility

- The premise is confirmed by the Job comment at `k8s/pixelfed/job.yaml:113:# Pixelfed refuses a key when the id of its account equals the id of its OAuth client. The` and by the README rule at `README.md:290:when the id of its account equals the id of its client, and the first account has the id 1.`; `read_issue` #86 records the local proof for account 1 with client 1 (HTTP 401) and with client 2 (HTTP 200).
- The source of Passport 13.10.0 in the pinned image (`ghcr.io/jippi/docker-pixelfed:v0.15.2-docker0-apache-8.4-bookworm`, the digest at `k8s/pixelfed/kustomization.yaml:30`, which the live pods run) gives the rule: `vendor/laravel/passport/src/Guards/TokenGuard.php:146` returns no user when the user id equals the client id and the client has the grant `client_credentials`, and `vendor/laravel/passport/src/Client.php:169` gives that grant to each first-party client with a secret, so each client of `passport:client` collides with the account of the same id.
- A local run of that image (plan review, 2026-11-27, PostgreSQL, the Job's blocks of the base commit, accounts 1 and 2) gave HTTP 200 for a key of account 1 from client 2 and HTTP 401 for a key of account 2 from client 2. The same run with the `setval` statement of group 1 in the block gave one client with the id 100000 and HTTP 200 for the keys of the accounts 1 and 2.
- Passport 13.10 does not use the table `oauth_personal_access_clients`: `ClientRepository::create` at `vendor/laravel/passport/src/ClientRepository.php:108` writes only `oauth_clients`, and Pixelfed's `app/Passport/CachedPersonalAccessClientRepository.php:60` picks the newest active personal client from `oauth_clients`. In the local run the table held 0 rows after `passport:client --personal`, so the plan reads and deletes nothing in it.
- Pixelfed keeps the id of the personal client in the cache key `pf:passport:personal-access-client-id:users` with no expiry (`app/Passport/CachedPersonalAccessClientRepository.php:14` to `:35` and `:128`) and uses it while that client is active. In the local run, a new key of account 2 still came from client 2 (HTTP 401) after client 100000 existed. After the revocation of client 2, the next key came from client 100000 (HTTP 200).
- `TokenGuard.php:132` finds the client of a key with `findActive`, so a revoked client fails each key that it issued. In the local run, the key of account 1 from client 2 went from HTTP 200 to HTTP 401 after the revocation of client 2. The live-host steps therefore tell the owner that the old keys stop and how to make new ones.
- Pixelfed's migration `database/migrations/2016_06_01_000004_create_oauth_clients_table.php` in the image makes `oauth_clients.id` with `bigIncrements`, and in the local run `pg_get_serial_sequence('oauth_clients','id')` returned `public.oauth_clients_id_seq`. The live database is CloudNativePG PostgreSQL 18.6 at `k8s/pixelfed/cluster.yaml:12:imageName: ghcr.io/cloudnative-pg/postgresql:18.6`, and the local stack runs PostgreSQL at `docker-compose.yml:119`.
- In the local run, a second `ALTER SEQUENCE oauth_clients_id_seq RESTART WITH 100000` after client 100000 existed made the next `passport:client --personal` fail with SQLSTATE 23505, and the Job's block failed the same way when it ran again with no marker. `setval('oauth_clients_id_seq', GREATEST(100000, (SELECT COALESCE(MAX(id), 0) + 1 FROM oauth_clients)), false)` gave the id 100000 on a new database and passed again when the marker was absent (next id 100001).
- The probe lines "The path `k8s/pixelfed/job.yaml` is a file of the staging commit.", "The path `README.md` is a file of the staging commit.", "The path `docker-compose.yml` is a file of the staging commit.", "The path `k8s/pixelfed/cluster.yaml` is a file of the staging commit." and "The path `AGENTS.md` is a file of the staging commit." confirm the files that the plan changes.
- `read_file k8s/pixelfed/job.yaml` shows the block: the migration at `k8s/pixelfed/job.yaml:103:gosu www-data php artisan migrate --force`, the key step at `k8s/pixelfed/job.yaml:109:if [ ! -f /var/www/storage/docker/once/passport:keys ]; then` and `k8s/pixelfed/job.yaml:110:gosu www-data php artisan passport:keys`, the marker at `k8s/pixelfed/job.yaml:116:if [ ! -f /var/www/storage/docker/once/passport:clients ]; then`, the reserved client at `k8s/pixelfed/job.yaml:117:gosu www-data php artisan passport:client --client --silent --no-interaction`, the personal client at `k8s/pixelfed/job.yaml:119:gosu www-data php artisan passport:client --personal --silent --no-interaction`, the sync hook at `k8s/pixelfed/job.yaml:9:argocd.argoproj.io/hook: Sync` and the image at `k8s/pixelfed/job.yaml:71:image: ghcr.io/jippi/docker-pixelfed`.
- `read_file README.md` shows the false note at `README.md:206:To correct a user name or a name` and `README.md:207:the new account gets the next user id, and the account with the id 2 cannot use personal access keys (#94).`, and the two-client rule at `README.md:289:- **OAuth and API Access**`, `README.md:290:when the id of its account equals the id of its client, and the first account has the id 1.` and `README.md:291:Client 2 issues the personal access keys (Settings > Applications). Keep the two clients.`
- `search_code 100000` answers one hit, the unrelated `10000000` of `k8s/pixelfed/gallery/tiler/tile.php:179`, so no README or Job line holds the new start; `search_code reserved` and `search_code two clients` answer the README line 291 and `k8s/pixelfed/job.yaml:118`, so the old wording is in two files and both are in the plan.
- `references personal access keys` answers "References to 'personal access keys': files 4, lines 5." and names `README.md`, `k8s/pixelfed/job.yaml` and two files under `openspec/changes/archive/`; the README and the Job are in the changes of groups 1, 3 and 4, and the archive files need no change. `references passport:client` answers "References to 'passport:client': files 1, lines 4." with four lines of `k8s/pixelfed/job.yaml`, so the Job is the only file that names the command.
- `read_file docker-compose.yml` shows the local service at `docker-compose.yml:70:pixelfed-app:`, the database at `docker-compose.yml:118:pixelfed-db:` and the image at `docker-compose.yml:13:image: ghcr.io/jippi/docker-pixelfed:v0.15.2`. The first start of the image runs `passport:keys` only when `OAUTH_ENABLED` is true (`/docker/entrypoint.d/11-first-time-setup.sh:42` in the image), and `pixelfed.env.example` sets no `OAUTH_ENABLED`, so the script runs the Job's `passport:keys` block.
- `read_file .github/workflows/ci.yml` shows that the check `Validate K8s` renders `k8s` and `k8s/pixelfed` at `.github/workflows/ci.yml:21:k8s/pixelfed`, and `read_file k8s/pixelfed/kustomization.yaml` lists the Job at `k8s/pixelfed/kustomization.yaml:15:job.yaml`. `devops ci --check --only k8s` is a check of devops-cli: in a clone of this repository it fails with `ModuleNotFoundError: No module named 'tests'`, so no group uses it.
- `read_file openspec/specs/pixelfed-settings/spec.md` lists one requirement, "No warning of a failed update check", and shows the live-check pattern at `openspec/specs/pixelfed-settings/spec.md:15:the proof is a live check`; the added name "OAuth client ids start at 100000" is new to the capability.
- No group is `behavior`: the change adds no code under `services/`, and `Makefile:37:uv run --directory services/event-stream --extra dev pytest` is the only Python test target.
- `read_issue` #86 and #90 show #86 closed by the merged pull request #90, so no open item owns the same change; `find_issues pixelfed oauth client` lists #94 and #87, and #87 asks for the upload path above 100 MB, so the plan depends on no open item.
- The plan calls no function whose arguments need a checkout, a client or a network except the local and live runs: `createToken` and `DB::table` need a client of the PostgreSQL database through `php artisan tinker`; `passport:client --personal` needs the `pixelfed-app` container and the database; `curl` needs a network to the local or live host; `kubectl` needs a client of the cluster and a network; `git grep` needs a checkout of the repository.
- The group 1 process runs `grep` and `kustomize build k8s/pixelfed`: `grep` is in the image, `kustomize` is `NOT_IN_RUNNER`, so a person runs the render, and a missing statement or a remaining reserved client is class `test`. The plan reader accepts only `uv run devops` or `! git grep` as a `verify` command, and `devops ci --check --only k8s` does not run in this repository, so the group gives a manual check.
- The group 2 process runs `bash scripts/pixelfed-personal-key-check.sh`, which calls `docker compose`, `php artisan tinker`, `passport:keys`, `passport:client`, `user:create` and `curl`; `docker` is `NOT_IN_RUNNER` and the step pod has no container engine, so a person runs it on a workstation, `curl` is in the image and needs a network, and a status other than 200 or a client id below 100000 is class `test`.
- The group 3 process runs `git grep`: `git` is in the image, `git grep` needs a checkout of the repository, and a missing `100000` line or a remaining old line is class `test`.
- The group 4 process runs `grep` on `README.md`: `grep` is in the image, and a missing step is class `test`. The live check after the merge is a `Pending a person:` line: `kubectl` and `curl` need a client of the cluster or a network, and a person runs them.
- The plan relies on the value 100000 that the change creates, so `constant_claims` is empty.

## Existing Tool Considered

PostgreSQL's `setval` function, run through `php artisan tinker` in the Pixelfed image, and Laravel Passport's `passport:keys` and `passport:client --personal` cover the need; the local check uses the existing `docker compose`, `php artisan` and `curl`. The change builds no new tool and deletes the reserved client of the Job.

## Dependencies

None.
