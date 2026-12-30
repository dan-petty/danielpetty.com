## MODIFIED Requirements

### Requirement: The first section says who, what, availability and contact
The first section of `site/index.html` SHALL hold the name, the work, the text "Available for hire" and an email link.

#### Scenario: The first section holds the four facts
- **WHEN** a test reads the section with the id `top` of `site/index.html`
- **THEN** its heading is "Daniel Petty", and its text names a DevSecOps engineer and cloud consultant
- **AND** it holds "Available for hire" and a link to `mailto:contact@danielpetty.com`

### Requirement: A link preview shows the page
`site/index.html` SHALL have a description, Open Graph tags and Twitter tags with absolute addresses below `https://danielpetty.com/`. The page title, `og:title` and `twitter:title` SHALL be equal. The preview image SHALL be a PNG file of 1200x630 pixels.

#### Scenario: The preview tags name the final address and the true size
- **WHEN** a test reads the preview tags and the header of `site/og-image.png`
- **THEN** `og:url` is `https://danielpetty.com/`, and `og:image` and `twitter:image` are `https://danielpetty.com/og-image.png`
- **AND** the image has the width and the height that the tags give
- **AND** the three descriptions are equal and have 160 characters at most

#### Scenario: The three titles agree
- **WHEN** a test reads the title and the preview tags of `site/index.html`
- **THEN** the three titles are "Daniel Petty: DevSecOps engineer and cloud consultant"

## ADDED Requirements

### Requirement: The page says what work the owner takes on
`site/index.html` SHALL have a section "How I can help" with one card for each service. Each card SHALL describe work that `resume.yaml` of dan-petty/resume supports. The section SHALL name no client and no price. The menu SHALL link to the section.

#### Scenario: The section has the four services
- **WHEN** a test reads the section with the id `services` of `site/index.html`
- **THEN** its cards are "DevSecOps and compliance", "Kubernetes that costs less to run", "CI/CD and developer platforms" and "Cloud moves without downtime"
- **AND** the menu has a link to `#services`
