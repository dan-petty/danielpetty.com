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
- **WHEN** a person runs the live-host steps of `README.md` and mints a personal access key of the account with the id 1 in Settings > Applications
- **THEN** `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo json_encode(DB::table("oauth_clients")->get(["id","revoked","personal_access_client"]));'` lists client 2 with `"revoked":false` and a personal-access-key client with an id of at least 100000, `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo DB::table("oauth_access_tokens")->where("user_id", 1)->orderByDesc("created_at")->value("client_id");'` prints a value of at least 100000, and `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer <key>" https://pixelfed.example.com/api/v1/accounts/verify_credentials` prints `200` for the new key and for a key of the account from before the steps
