#!/usr/bin/env bash
# ==============================================================================
# Pixelfed Personal Access Key Check
# ==============================================================================
# Runs the `passport:keys` and `passport:clients` blocks of a pixelfed-setup Job
# manifest on the local docker compose stack, makes the accounts with the ids 1
# and 2, mints a personal access key for each account, and fails unless each key
# comes from an OAuth client with an id of at least 100000 and the credentials
# check answers HTTP 200 for it.
#
# The script runs the Job's own commands, so a Job that makes its personal client
# below 100000 fails here. Start from a new database: `docker compose down
# --volumes`, `make up`, and wait until `make status` shows pixelfed-app healthy.
#
# Usage: scripts/pixelfed-personal-key-check.sh [job manifest]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
JOB_MANIFEST="${1:-k8s/pixelfed/job.yaml}"

# The Job moves oauth_clients_id_seq to this value, so each client id is at least
# this value and no client id equals an account id.
MIN_CLIENT_ID=100000
API_URL="http://localhost:8080/api/v1/accounts/verify_credentials"
CHECK_PASSWORD="pixelfed-personal-key-check"

cd "${ROOT_DIR}"

if [ ! -f "${JOB_MANIFEST}" ]; then
    echo "The Job manifest ${JOB_MANIFEST} does not exist." >&2
    exit 1
fi

artisan() {
    docker compose exec -T -u www-data pixelfed-app php artisan "$@"
}

tinker() {
    artisan tinker --execute="$1"
}

# Runs the `passport:keys` and `passport:clients` blocks of the manifest. The awk
# prints from the passport:keys guard through the second `fi`, which is the end of
# the passport:clients block.
job_blocks="$(awk '/once\/passport:keys ]; then/{f=1} f{print} f && /^ *fi$/ && ++n==2{exit}' "${JOB_MANIFEST}")"

if [ -z "${job_blocks}" ]; then
    echo "The manifest ${JOB_MANIFEST} holds no passport:keys and passport:clients block." >&2
    exit 1
fi

echo "==> Running the passport:keys and passport:clients blocks of ${JOB_MANIFEST}..."
docker compose exec -T pixelfed-app bash -c "${job_blocks}"

# The check needs the accounts with the ids 1 and 2, which a new database gets
# from two creations. user:create asks each question, so give every answer.
if [ "$(tinker "echo App\\Models\\User::find(2) ? 'yes' : 'no';")" != "yes" ]; then
    echo "==> Creating the accounts with the ids 1 and 2..."
    for id in 1 2; do
        artisan user:create --no-interaction \
            --name="Key Check ${id}" \
            --username="keycheck${id}" \
            --email="keycheck${id}@example.com" \
            --password="${CHECK_PASSWORD}" \
            --confirm \
            --admin
    done
fi

failed=0

for id in 1 2; do
    # tinker --execute prints no return value, so each read starts with echo.
    key="$(tinker "echo App\\Models\\User::find(${id})->createToken('account-${id}')->accessToken;" | tr -d '[:space:]')"
    client="$(tinker "echo DB::table('oauth_access_tokens')->where('user_id', ${id})->orderByDesc('created_at')->value('client_id');" | tr -d '[:space:]')"
    status="$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer ${key}" "${API_URL}")"

    echo "account ${id}: client ${client}, HTTP ${status}"

    if [ -z "${key}" ] || [ -z "${client}" ]; then
        failed=1
    elif [ "${client}" -lt "${MIN_CLIENT_ID}" ] || [ "${status}" != "200" ]; then
        failed=1
    fi
done

if [ "${failed}" -ne 0 ]; then
    echo "==> A key came from a client below ${MIN_CLIENT_ID} or its credentials check did not answer HTTP 200." >&2
    exit 1
fi

echo "==> Each key came from a client at or above ${MIN_CLIENT_ID} and answered HTTP 200."
