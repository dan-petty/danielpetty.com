## ADDED Requirements

### Requirement: OAuth client ids start at 100000
The `pixelfed-setup` Job SHALL set `oauth_clients_id_seq` to the larger of 100000 and the largest OAuth client id plus one before it creates the personal-access-key OAuth client, and SHALL create no reserved client-credentials OAuth client. The live host MUST revoke OAuth client 2 and MUST issue each new personal access key from an OAuth client with an id of at least 100000.

#### Scenario: The live host issues a new key from the client at 100000
- **WHEN** a person runs the live-host steps of `README.md` and mints a personal access key of the account with the id 1 in Settings > Applications
- **THEN** `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo json_encode(DB::table("oauth_clients")->get(["id","revoked","personal_access_client"]));'` lists client 2 as revoked and a personal-access-key client with an id of at least 100000, `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo DB::table("oauth_access_tokens")->where("user_id", 1)->orderByDesc("created_at")->value("client_id");'` prints a value of at least 100000, and `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer <key>" https://pixelfed.example.com/api/v1/accounts/verify_credentials` prints `200`
