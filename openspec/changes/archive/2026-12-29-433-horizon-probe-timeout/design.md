# Design: #433

## Context

`k8s/pixelfed/deployment.yaml:395-406` invokes `gosu www-data php artisan horizon:status` every 15 s with a 5 s timeout.

## Decisions

- Raise `timeoutSeconds` to `15` so PHP/Laravel bootstrap under load finishes cleanly, and raise `periodSeconds` to `30` so probes do not overlap and match `docker-compose.yml:99` (`interval: 30s`).

## Rejected alternatives

- **Keep `periodSeconds: 15` with `timeoutSeconds: 15`**: rejected because a slow probe running near 15 s would immediately overlap the next probe cycle and add unnecessary PHP process overhead.
