## MODIFIED Requirements

### Requirement: A change of the page shows at the next load
Each reply for a file below `/gallery/` SHALL reach the browser with the header `Cache-Control: private, no-cache`. A browser then asks the origin at each load, Cloudflare keeps no copy, and the files of one load are of one version.

#### Scenario: A file of the page through Cloudflare
- **WHEN** a client reads `/gallery/gallery.css` on the host two times
- **THEN** each reply has `cache-control: private, no-cache`, and `cf-cache-status` is `BYPASS`
- **AND** the proof is a live check, with no test that reads the manifest: `curl -sI https://<host>/gallery/gallery.css`
