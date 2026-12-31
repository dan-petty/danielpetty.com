## MODIFIED Requirements

### Requirement: A service page explains one service
A service page of `site/` SHALL have a section for the problem, the approach, an example and the contact, in this order. It SHALL describe work that `resume.yaml` of dan-petty/resume or a public repository supports. It SHALL have no script and SHALL name no client and no price. The front page SHALL link to it.

#### Scenario: The page has the four sections
- **WHEN** a test reads `site/devsecops.html`, `site/kubernetes.html` and `site/gitlab.html`
- **THEN** the sections `problem`, `approach`, `example` and `contact` of each page are in this order
- **AND** each page has a link to `mailto:contact@danielpetty.com` and no `script` element
- **AND** `site/index.html` has one link to each page

### Requirement: A service page has its own search data
A service page SHALL have its own title, description and canonical link, and the sitemap SHALL hold its address. Its preview tags SHALL have the same title, description and address.

#### Scenario: The search data of the page
- **WHEN** a test reads `site/devsecops.html`, `site/kubernetes.html`, `site/gitlab.html`, `site/index.html` and `site/sitemap.xml`
- **THEN** the title and the description of each service page differ from those of the front page, and the description has 160 characters at most
- **AND** the canonical link, `og:url` and one entry of the sitemap are the address of the page, for example `https://danielpetty.com/kubernetes.html`
