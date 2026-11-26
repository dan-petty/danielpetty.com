# Proposal: #96

## Why
The admin page of Pixelfed shows "Software Update Check Failed" (#96). The check reads a version list from a public host, and the Pixelfed pods have no public egress. Thus the check fails each time, and the warning tells the admin nothing that the admin can act on.

## What Changes
- `k8s/pixelfed/settings/.env` sets `INSTANCE_SOFTWARE_UPDATE_DISABLE_FAILED_WARNING=true`. With no version list, Pixelfed then reports the version as the latest and shows no warning.
- `README.md`, "Operational Considerations", says who updates Pixelfed and why the admin page shows no update state.
- The change fits one pull request.

## Capabilities
- New capability `pixelfed-settings`: what the settings of the hosted Pixelfed give to the admin and to a visitor. This change adds its first requirement.

## Impact
The admin sees no warning. The admin page always shows the version as the latest, also when a newer version exists: Renovate is the source of updates. The NetworkPolicy of the pods does not change. The change deletes no internal code.

## Feasibility
The premise is confirmed against Pixelfed 0.15.2 in the image `ghcr.io/jippi/docker-pixelfed:v0.15.2-docker0-apache-8.4-bookworm` and against the manifests:

- `App\Services\Internal\SoftwareUpdateService::fetchLatest` reads `https://versions.pixelfed.org/versions.json`.
- The NetworkPolicy `pixelfed-egress` allows egress only to PostgreSQL and Valkey.
- A run of the image with no network gives `"running_latest":null` with the old settings and `"running_latest":true` with the new setting:
  `php artisan tinker --execute='echo json_encode(App\Services\Internal\SoftwareUpdateService::get());'`.

## Existing Tool Considered
Two open tools cover the need. Pixelfed has the setting `INSTANCE_SOFTWARE_UPDATE_DISABLE_FAILED_WARNING` for a host that cannot reach the version list. Renovate updates the image pin of `k8s/pixelfed/kustomization.yaml` and `docker-compose.yml`. The change builds nothing.
