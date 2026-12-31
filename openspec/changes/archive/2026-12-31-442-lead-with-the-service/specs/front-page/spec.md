## MODIFIED Requirements

### Requirement: The page says what work the owner takes on
`site/index.html` SHALL have a section "Services" with one card for each service. Each card SHALL describe work that `resume.yaml` of dan-petty/resume supports. The section SHALL name no client and no price. The menu SHALL link to the section.

#### Scenario: The section has the four services
- **WHEN** a test reads the section with the id `services` of `site/index.html`
- **THEN** its cards are "DevSecOps and compliance", "Kubernetes that costs less to run", "CI/CD and developer platforms" and "Cloud moves without downtime"
- **AND** the menu has a link to `#services`

## ADDED Requirements

### Requirement: The wording leads with the service
The text of `site/index.html` and of each service page SHALL name the service or the result. It SHALL NOT use the first person, such as "I", "my" or "we".

#### Scenario: No page uses the first person
- **WHEN** a test reads the text of `site/index.html`, `site/devsecops.html`, `site/kubernetes.html` and `site/gitlab.html`
- **THEN** it finds none of the words "I", "my", "me", "we" and "our"
