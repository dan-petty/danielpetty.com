## ADDED Requirements

### Requirement: A change of the page shows at the next load
Each reply for a file below `/gallery/` SHALL have the header `Cache-Control: no-cache`. A browser and Cloudflare then ask the origin at each load, and the files of one load are of one version.

#### Scenario: A file of the page through Cloudflare
- **WHEN** a client reads `/gallery/gallery.css` on the host two times
- **THEN** each reply has `cache-control: no-cache`, and `cf-cache-status` is not `HIT`
- **AND** the proof is a live check, with no test that reads the manifest: `curl -sI https://<host>/gallery/gallery.css`
