# Spec Delta

## MODIFIED Requirements

### Requirement: Each static address of the event stream pages has a version
Each `/static` address of the timeline page and of the note page SHALL have a query `v=<version>` whose value the service computes from the content of `services/event-stream/src/static`, with no hand-set number. All the addresses of one render SHALL carry the version of the static files in that deploy.

#### Scenario: The version in the static addresses
- **WHEN** a test renders the timeline page and the note page and reads each style sheet address and each script address
- **THEN** each address that starts with `/static/` has a query `v` equal to the computed static version
- **AND** all the addresses have the same version

#### Scenario: Static link version follows static content
- **WHEN** a test computes the static version of the files under `services/event-stream/src/static`, changes one file in a temporary copy of that directory, and computes the version again
- **THEN** the two versions differ
- **AND** each `/static` link of the rendered timeline page and note page has `v` equal to the computed version

#### Scenario: A changed static file changes the link address
- **WHEN** the content of a file under `services/event-stream/src/static` changes between deploys
- **THEN** the address of each `/static` link in the rendered templates changes, with no person step

## ADDED Requirements

### Requirement: Static responses have a cache policy
The event stream service SHALL send `Cache-Control: public, max-age=31536000, immutable` on every successful or not-modified response (status `200`, `206`, or `304`) for a file under `/static/`, and SHALL NOT send that header on error responses (`4xx`/`5xx`) or non-`/static/` paths.

#### Scenario: A static file response carries the cache policy
- **WHEN** a test sends GET requests for `/static/style.css` and `/static/app.js` through the ASGI app
- **THEN** each response has status 200 and the header `Cache-Control: public, max-age=31536000, immutable`

#### Scenario: Error and non-static responses do not receive the immutable cache header
- **WHEN** a test sends GET requests for `/static/missing.css`, `/`, and `/staticfoo` through the ASGI app
- **THEN** none of those responses carries `Cache-Control: public, max-age=31536000, immutable`

### Requirement: The documentation states the static cache policy
`README.md` and `services/event-stream/README.md` SHALL state that `/static` responses carry `Cache-Control: public, max-age=31536000, immutable`, and neither SHALL state that `/static` sets no `Cache-Control`.

#### Scenario: The documentation states the cache policy
- **WHEN** a test reads `README.md` and `services/event-stream/README.md`
- **THEN** both state `Cache-Control: public, max-age=31536000, immutable` for `/static`
- **AND** neither says that `/static` sets no `Cache-Control`

### Requirement: An unversioned static link fails the test suite
The event stream test suite SHALL fail when a template links a `/static` file without a `v` query that matches the computed static version, and the failure SHALL name the template and the link.

#### Scenario: A template links a static file without a version
- **WHEN** a template contains a link to `/static/style.css` with no `v` query and the template link test runs
- **THEN** the test fails and names the template and the link
