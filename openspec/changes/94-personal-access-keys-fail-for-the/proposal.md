# Proposal

## Why

Pixelfed 0.15.2 refuses a personal access key when the id of its account equals the id of its OAuth client. The `pixelfed-setup` Job made client 1 reserved and client 2 for personal access keys, so an account with the id 2 gets HTTP 401 from `GET /api/v1/accounts/verify_credentials` (#94). The change moves the OAuth client ids past the account ids, removes the reserved client, and proves a key of the account with the id 2 in a local run.

## What Changes

- Restart `oauth_clients_id_seq` at 100000 in the `passport:clients` block of `k8s/pixelfed/job.yaml` after `php artisan migrate --force` and before the personal client, and delete the reserved client-credentials client.
- Add `scripts/pixelfed-personal-key-check.sh`, which makes the OAuth keys when they are absent, restarts the local client sequence at 100000, creates one personal-access-key client, deletes the personal-access-client rows below 100000, mints a key for the account with the id 2, checks that the key comes from the client at 100000, and exits non-zero unless the credentials check prints 200.
- Rewrite the account note and the OAuth and API Access bullet of `README.md` so the note no longer warns about the account with the id 2 and the bullet states that the client ids start at 100000 and that one client issues the personal access keys.
- Add the live-host client migration steps to the Operational Considerations of `README.md`, with the revocation of client 2, the deletion of its `oauth_personal_access_clients` row, and the check of the client that issued a new key.
- Add the OAuth client id requirement to the capability `pixelfed-settings`, with the k8s validator, the local replay and the live check as its proofs.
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
- The probe lines "The path `k8s/pixelfed/job.yaml` is a file of the staging commit.", "The path `README.md` is a file of the staging commit.", "The path `docker-compose.yml` is a file of the staging commit.", "The path `k8s/pixelfed/cluster.yaml` is a file of the staging commit." and "The path `AGENTS.md` is a file of the staging commit." confirm the files that the plan changes.
- The probe line "`oauth_clients_id_seq` has no definition at the staging commit." shows that the sequence is a Passport object; the plan creates the value 100000 and claims no staged constant.
- `read_file k8s/pixelfed/job.yaml` shows the block: the migration at `k8s/pixelfed/job.yaml:103:gosu www-data php artisan migrate --force`, the key step at `k8s/pixelfed/job.yaml:109:if [ ! -f /var/www/storage/docker/once/passport:keys ]; then` and `k8s/pixelfed/job.yaml:110:gosu www-data php artisan passport:keys`, the marker at `k8s/pixelfed/job.yaml:116:if [ ! -f /var/www/storage/docker/once/passport:clients ]; then`, the reserved client at `k8s/pixelfed/job.yaml:117:gosu www-data php artisan passport:client --client --silent --no-interaction`, the personal client at `k8s/pixelfed/job.yaml:119:gosu www-data php artisan passport:client --personal --silent --no-interaction`, the sync hook at `k8s/pixelfed/job.yaml:9:argocd.argoproj.io/hook: Sync` and the image at `k8s/pixelfed/job.yaml:71:image: ghcr.io/jippi/docker-pixelfed`.
- `read_file README.md` shows the false note at `README.md:206:To correct a user name or a name` and `README.md:207:the new account gets the next user id, and the account with the id 2 cannot use personal access keys (#94).`, and the two-client rule at `README.md:289:- **OAuth and API Access**`, `README.md:290:when the id of its account equals the id of its client, and the first account has the id 1.` and `README.md:291:Client 2 issues the personal access keys (Settings > Applications). Keep the two clients.`
- `search_code 100000` answers one hit, the unrelated `10000000` of `k8s/pixelfed/gallery/tiler/tile.php:179`, so no README or Job line holds the new start; `search_code reserved` and `search_code two clients` answer the README line 291 and `k8s/pixelfed/job.yaml:118`, so the old wording is in two files and both are in the plan.
- `references personal access keys` answers "References to 'personal access keys': files 4, lines 5." and names `README.md`, `k8s/pixelfed/job.yaml` and two files under `openspec/changes/archive/`; the README and the Job are in the changes of groups 1, 3 and 4, and the archive files need no change. `references passport:client` answers "References to 'passport:client': files 1, lines 4." with four lines of `k8s/pixelfed/job.yaml`, so the Job is the only file that names the command.
- `read_file docker-compose.yml` shows the local service at `docker-compose.yml:70:pixelfed-app:`, the database at `docker-compose.yml:118:pixelfed-db:` and the image at `docker-compose.yml:13:image: ghcr.io/jippi/docker-pixelfed:v0.15.2`; the local stack runs no one-time setup, so the script makes the keys.
- `read_file k8s/pixelfed/cluster.yaml` shows PostgreSQL 18 at `k8s/pixelfed/cluster.yaml:12:imageName: ghcr.io/cloudnative-pg/postgresql:18.6`, whose `ALTER SEQUENCE` statement covers the need.
- `read_file .github/workflows/ci.yml` shows the k8s validator builds `k8s` and `k8s/pixelfed` at `.github/workflows/ci.yml:21:k8s/pixelfed`, and `read_file k8s/pixelfed/kustomization.yaml` lists the Job at `k8s/pixelfed/kustomization.yaml:15:job.yaml`.
- `read_file openspec/specs/pixelfed-settings/spec.md` lists one requirement, "No warning of a failed update check", and shows the live-check pattern at `openspec/specs/pixelfed-settings/spec.md:15:the proof is a live check`; the added name "OAuth client ids start at 100000" is new to the capability.
- `list_files` of the top shows no `src` or `tests` directory, so every group is `other` and no group is `behavior`; `Makefile:37:uv run --directory services/event-stream --extra dev pytest` is the only Python test target.
- The review finding is fixed at the spec delta and at its two delivering groups: the added requirement now states that the live host MUST delete the `oauth_personal_access_clients` row that points to client 2 and MUST issue each new key from a client with an id of at least 100000, and the live scenario reads that row and the `client_id` of the newest token of the account, because the account with the id 1 returns 200 from a key of client 2 as well, as `README.md:290:when the id of its account equals the id of its client, and the first account has the id 1.` implies for the unequal ids 1 and 2.
- `search_code oauth_personal_access_clients`, `search_code oauth_access_tokens`, `search_code personal_access` and `search_code oauth_clients` answer "No match." at the staged commit, so the tree defines none of these names: they are Laravel Passport's tables and columns, and the local replay of group 2 reads all three before the merge, so a wrong name fails there and not on the live host.
- `read_issue` #86 and #90 show #86 closed by the merged pull request #90, so no open item owns the same change; `find_issues pixelfed oauth client` lists #94 and #87, and #87 asks for the upload path above 100 MB, so the plan depends on no open item.
- The plan calls no function whose arguments need a checkout, a client or a network except the local and live runs: `createToken` and `DB::table` need a client of the PostgreSQL database through `php artisan tinker`; `passport:client --personal` needs the `pixelfed-app` container and the database; `curl` needs a network to the local or live host; `kubectl` needs a client of the cluster and a network; `git grep` needs a checkout of the repository.
- The group 1 verify `uv run devops ci --check --only k8s` runs in the step pod: `uv` and `devops` are in the image, the pod has a read-only root and no cluster token, a failed render is class `ci_infra` and a manifest that the linters refuse is class `lint`; `kustomize` is `NOT_IN_RUNNER`, so the check uses the `devops` command.
- The group 2 process runs `bash scripts/pixelfed-personal-key-check.sh`, which calls `docker compose`, `php artisan tinker`, `passport:keys`, `passport:client` and `curl`; `docker` is `NOT_IN_RUNNER` and the step pod has no container engine, so a person runs it on a workstation, `curl` is in the image and needs a network, and a status other than 200 or a client id below 100000 is class `test`.
- The group 3 process runs `git grep` and `uv run devops ci docs`: `git` and `uv` are in the image, `git grep` needs a checkout of the repository, a missing `100000` line or a remaining `#94` line is class `test`, and a document that the linter refuses is class `lint`.
- The group 4 process runs `kubectl ... exec` with `php artisan tinker` and `curl` on the live host after the merge: `kubectl` and `curl` are in the image, both need a client of the cluster or a network, a person runs them, and a wrong client row, a wrong token client id or a status other than 200 is class `test`.
- The account 2 key is `not checked` in this run: the issue says that no run covered it, `docker` is `NOT_IN_RUNNER`, and the group 2 script and process are the first local run of the account with the id 2.
- The plan relies on the value 100000 that the change creates, so `constant_claims` is empty.

## Existing Tool Considered

PostgreSQL's `ALTER SEQUENCE` statement, run through `php artisan tinker` in the Pixelfed image, and Laravel Passport's `passport:keys` and `passport:client --personal` cover the need; the local check uses the existing `docker compose`, `php artisan` and `curl`. The change builds no new tool.

## Dependencies

None.
