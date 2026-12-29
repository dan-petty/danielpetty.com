# pixelfed-settings Specification

## Purpose

The settings of the hosted Pixelfed that this repository holds, and what each one gives to the admin and to a visitor of the host.

## Requirements

### Requirement: No warning of a failed update check
The admin page SHALL show no warning of a failed software update check. The Pixelfed pods have no public egress, so the check cannot read the version list, and Renovate updates the image.

#### Scenario: The update check cannot read the version list
- **WHEN** `App\Services\Internal\SoftwareUpdateService::get()` runs in a Pixelfed container that cannot reach `versions.pixelfed.org`
- **THEN** its result has `running_latest` with the value `true`
- **AND** the proof is a live check, with no test that reads the settings file: `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo json_encode(App\Services\Internal\SoftwareUpdateService::get());'`

### Requirement: OAuth client ids start at 100000
The `pixelfed-setup` Job SHALL set `oauth_clients_id_seq` to the larger of 100000 and the largest OAuth client id plus one before it creates the personal-access-key OAuth client, SHALL then forget the cache key `pf:passport:personal-access-client-id:users`, and SHALL create no reserved client. The live host MUST issue each new personal access key from a client with an id of at least 100000 and MUST keep OAuth client 2 active.

#### Scenario: The live host issues a new key from the client at 100000
- **WHEN** an agent runs the live-host steps of `README.md`, which make one test key of the account with the id 1 and revoke it in the same command
- **THEN** `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo json_encode(DB::table("oauth_clients")->get(["id","revoked","personal_access_client"]));'` lists client 2 with `"revoked":false` and a personal-access-key client with an id of at least 100000, the last command of the live-host steps prints a value of at least 100000, and a person runs `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer <key>" https://pixelfed.example.com/api/v1/accounts/verify_credentials` with a key of the account from before the steps and sees `200`, because a key is a secret value that no agent sees

### Requirement: The four Pixelfed containers run with a read-only root filesystem
The `pixelfed-web`, `pixelfed-horizon`, `pixelfed-scheduler` and `pixelfed-setup` containers SHALL set `securityContext.readOnlyRootFilesystem` to `true`, and each path that one of them writes SHALL be a mounted volume. The `init-config` init container of the web Deployment SHALL set `readOnlyRootFilesystem` to `true` as well.

#### Scenario: The scan finds no KSV-0014 in the Pixelfed objects
- **WHEN** `trivy config --severity HIGH` scans `k8s/pixelfed/deployment.yaml` and `k8s/pixelfed/job.yaml` on a checkout, and the render of `k8s/pixelfed/kustomization.yaml` is applied to the live cluster
- **THEN** the scan reports no `KSV-0014` finding, `kubectl -n danielpetty-com-pixelfed get deploy pixelfed-web pixelfed-horizon pixelfed-scheduler -o jsonpath='{.items[*].spec.template.spec.containers[*].securityContext.readOnlyRootFilesystem}'` prints `true` for every container, and `kubectl -n danielpetty-com-pixelfed get job pixelfed-setup -o jsonpath='{.spec.template.spec.containers[*].securityContext.readOnlyRootFilesystem}'` prints `true`

#### Scenario: Each pod comes back Ready after a delete
- **WHEN** an agent applies the render of `k8s/pixelfed/deployment.yaml` and deletes each Pixelfed pod with `kubectl -n danielpetty-com-pixelfed delete pod -l app.kubernetes.io/part-of=pixelfed`
- **THEN** `kubectl -n danielpetty-com-pixelfed get pods -l app.kubernetes.io/part-of=pixelfed` lists each replacement pod as `Running` with every container ready

### Requirement: The web container keeps its configuration in mounted volumes
The `pixelfed-web` container SHALL mount `emptyDir` volumes at `/etc/apache2`, `/etc/php`, `/run`, `/tmp`, `/shared/proxy/conf.d` and `/var/log/apache2`, and the storage folder `app/public` at `/var/www/public/storage` with `subPath`. The `init-config` init container SHALL fill `/etc/apache2`, `/etc/php` and `/run` before the web container starts. The web container MUST answer `GET /api/service/health-check` with HTTP 200 after a restart.

#### Scenario: The templating script writes into the mounted configuration volumes
- **WHEN** an agent deletes the `pixelfed-web` pod of `k8s/pixelfed/deployment.yaml` and runs `kubectl -n danielpetty-com-pixelfed logs deploy/pixelfed-web -c pixelfed-web --tail=100`
- **THEN** the log holds `Configuration complete; ready for start up` and no read-only file system error or `is not writable` line, and `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- test -s /etc/apache2/apache2.conf` exits `0`

### Requirement: The workers and the setup Job write only to mounted volumes
The `pixelfed-horizon` and `pixelfed-scheduler` containers SHALL mount an `emptyDir` at `/tmp` and SHALL keep `/var/www/storage` and `/var/www/bootstrap/cache` as volumes, and the `pixelfed-setup` container SHALL mount an `emptyDir` at `/var/www/public` and at `/tmp`. The workers MUST process the queue after a restart, and the setup Job MUST reach one success.

#### Scenario: The workers and the Job run after a restart
- **WHEN** an agent deletes the worker pods of `k8s/pixelfed/deployment.yaml` and the Job of `k8s/pixelfed/job.yaml` and runs `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-horizon -- gosu www-data php artisan horizon:status`
- **THEN** the command prints `Horizon is running.`, and `kubectl -n danielpetty-com-pixelfed get job pixelfed-setup -o jsonpath={.status.succeeded}` prints `1`

### Requirement: The trivy ignore file holds no KSV-0014 entry
The file `.trivyignore.yaml` MUST NOT hold a `KSV-0014` entry, and the config scan MUST report no `KSV-0014` finding for the four Pixelfed containers.

#### Scenario: The ignore file holds no KSV-0014 entry
- **WHEN** `git grep -n KSV-0014 .trivyignore.yaml` runs on a checkout after the change, and the `Validate K8s / Validate` job runs `trivy config` on the render with that file
- **THEN** the search prints no line and exits `1`, and the scan of the render reports no `KSV-0014` finding

### Requirement: An upload on the live host gets its thumbnail from Horizon
After the merge, a person MUST upload a photo on the live host, because the upload needs the login of the account and no agent sees a session or a key. The photo MUST get its thumbnail from the Horizon worker of the `pixelfed-horizon` Deployment, and an agent reads the log of the worker.

#### Scenario: The upload gets a thumbnail
- **WHEN** a person uploads a photo on the live host of `k8s/pixelfed/deployment.yaml` and an agent runs `kubectl -n danielpetty-com-pixelfed logs deploy/pixelfed-horizon --tail=100`
- **THEN** the photo page shows the thumbnail, and the log holds the finished media job with no error

### Requirement: An agent runs and reviews each live-host check
After the merge, an agent SHALL run each live-host check of this spec, with at most 1 retry for each check. A second agent in a separate session SHALL compare the output with the THEN lines of the scenario and post one comment. When the retry fails, the first agent MUST stop and comment the evidence.

#### Scenario: A live-host check fails twice
- **WHEN** a live-host check of this spec fails and its 1 retry fails
- **THEN** the first agent makes no second retry, and the item holds one comment with the output of both runs

### Requirement: The revoke of the test key is proved
After the live-host steps, the count of keys with the name `client-check` that are not revoked MUST be 0, and an agent SHALL run a command that prints only that count.

#### Scenario: The revoke of the test key is proved
- **WHEN** an agent runs the count command of `README.md`, which prints only the count of keys with the name `client-check` that are not revoked
- **THEN** the command prints `0`

#### Scenario: The count is not 0
- **WHEN** the count command prints a number above 0
- **THEN** the agent runs the revoke command of `README.md` one more time and the count command again, and when the second count is not 0 it stops, files the item and makes no third revoke

### Requirement: Horizon Liveness Probe Timeout
Deployment `pixelfed-horizon` in `k8s/pixelfed/deployment.yaml` SHALL configure `livenessProbe.timeoutSeconds: 15` and `livenessProbe.periodSeconds: 30` for `gosu www-data php artisan horizon:status`.

#### Scenario: Rendered Pixelfed manifest passes policy checks
- **WHEN** `make k8s-policy` runs on the repository
- **THEN** `kustomize build k8s` renders `timeoutSeconds: 15` and `periodSeconds: 30` on `pixelfed-horizon` and all policy checks exit 0
