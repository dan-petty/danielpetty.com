## ADDED Requirements

### Requirement: The gallery page links the site icon
The gallery page SHALL link an SVG site icon from the gallery origin with a `link` element whose `rel` is `icon` and `type` is `image/svg+xml`. The icon SHALL be a copy of `site/favicon.svg`.

#### Scenario: The gallery page loads its icon without a fallback
- **WHEN** a browser opens `/gallery/` with no fixture answer for `/favicon.ico`
- **THEN** the page has one `link[rel="icon"]` whose address is on the gallery origin
- **AND** the icon request returns status 200
- **AND** the page records no console error and no unanswered-request fault

#### Scenario: The gallery icon copy is the front-page icon
- **WHEN** a test compares `k8s/pixelfed/gallery/site/favicon.svg` with `site/favicon.svg`
- **THEN** the files are equal

### Requirement: The gallery ConfigMap includes the icon
The ConfigMap `pixelfed-gallery-site` SHALL hold the gallery `favicon.svg` file.

#### Scenario: The rendered gallery ConfigMap holds favicon.svg
- **WHEN** an agent runs `kustomize build k8s/pixelfed`
- **THEN** the rendered manifests hold a ConfigMap for the gallery site with a `favicon.svg` data key
- **AND** the proof is the command, with no test that reads the manifest
