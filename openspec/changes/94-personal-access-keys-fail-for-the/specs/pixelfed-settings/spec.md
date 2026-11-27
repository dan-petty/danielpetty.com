## ADDED Requirements

### Requirement: OAuth client ids start at 100000
The `pixelfed-setup` Job SHALL restart the `oauth_clients_id_seq` sequence at 100000 before it creates the personal-access-key OAuth client, and SHALL create no reserved client-credentials OAuth client. The live host MUST revoke OAuth client 2, MUST delete the `oauth_personal_access_clients` row that points to client 2, and MUST issue each new personal access key from an OAuth client with an id of at least 100000.

#### Scenario: The rendered Job holds the sequence restart and one client
- **WHEN** `uv run devops ci --check --only k8s` renders `k8s/pixelfed/job.yaml`
- **THEN** the check exits 0, and the rendered command block of the Job holds the `ALTER SEQUENCE oauth_clients_id_seq RESTART WITH 100000` line before the `passport:client --personal` line and no `passport:client --client` line

#### Scenario: The live host issues a new key from the client at 100000
- **WHEN** a person runs the live-host steps of `README.md` and mints a personal access key of the account with the id 1 in Settings > Applications
- **THEN** `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo json_encode(DB::table("oauth_clients")->get(["id","revoked","personal_access_client"]));'` lists client 2 as revoked and the personal-access-key client with an id of at least 100000, `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo json_encode(DB::table("oauth_personal_access_clients")->get());'` lists one row whose `client_id` is at least 100000, `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo DB::table("oauth_access_tokens")->where("user_id", 1)->orderByDesc("id")->value("client_id");'` prints a value of at least 100000, and `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer <key>" https://pixelfed.example.com/api/v1/accounts/verify_credentials` prints `200`
