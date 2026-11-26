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
