# front-page Specification

## Purpose

The static front page of Daniel Petty that GitHub Pages publishes from `site/`. It covers what a visitor learns from the first section, which files the pages load, and what a link preview shows.

## Requirements

### Requirement: The first section says who, what, availability and contact
The first section of `site/index.html` SHALL hold the name, the work, the text "Available for hire" and an email link.

#### Scenario: The first section holds the four facts
- **WHEN** a test reads the section with the id `top` of `site/index.html`
- **THEN** its heading is "Daniel Petty", and its text names a DevSecOps engineer and cloud consultant
- **AND** it holds "Available for hire" and a link to `mailto:contact@danielpetty.com`

### Requirement: The pages load only files of the site
Each page of `site/` SHALL load only files of `site/`, and each address of such a file SHALL be relative. Each page SHALL have a Content-Security-Policy with `default-src 'none'` that permits scripts, styles, fonts and images of its own origin only. The policy of `site/index.html` SHALL also permit a connection to `https://api.danielpetty.com`, and no other connection. A page SHALL have no script code and no style in the HTML.

#### Scenario: Each asset is a file with a relative address
- **WHEN** a test reads each address that `site/index.html` and `site/404.html` load
- **THEN** no address has a scheme or a host, or starts with `/`
- **AND** each address names a file of `site/`

#### Scenario: The policy comes before the first file
- **WHEN** a test reads the elements of each page in their order
- **THEN** the `meta` element with the policy comes before the first `link` element
- **AND** the page has no `style`, `base`, `iframe` or `form` element and no `style` attribute
- **AND** the front page has one `script` element, with `defer` and the address `assets/live.js`, and the 404 page has none

### Requirement: The front page takes its look from the design base
Each page SHALL load `fonts.css`, the token files and `phosphor.css` of `site/assets/design/`, and then `site/assets/site.css`. `site.css` SHALL take each color, font, length and time from a variable of the design base, and it SHALL give no rule to a `phosphor-` class.

#### Scenario: The style sheets and the classes come from the design base
- **WHEN** a test reads the pages and parses `site/assets/site.css`
- **THEN** each page links the seven style sheets in their order
- **AND** `phosphor.css` defines each `phosphor-` class of the pages
- **AND** `site.css` has no literal color, font, length or time, no variable of its own and no `phosphor-` selector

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

### Requirement: The front page reads the public feed one time
For each page load, the front page SHALL send one GET request to `https://api.danielpetty.com/feed.json`, with no cookie, a time limit of 6 s and no retry.

#### Scenario: The request
- **WHEN** a test runs `site/assets/live.js`
- **THEN** the script sends one request to the address of the feed, with the credentials `omit` and a time limit of 6000 ms

### Requirement: The front page shows recent work from the public feed
The front page SHALL show a table with the repository, a link to the latest merged pull request or release, and the date. The table SHALL have one row for each repository, 6 rows at most, newest first. The type of an event SHALL come from the tags of the item. A status message below the table SHALL give the date of the last event. The page SHALL show no time of day.

#### Scenario: Good data
- **WHEN** the feed gives merged pull requests and releases of 7 repositories, and one repository has two items
- **THEN** the table has 6 rows, and the row of that repository shows its newest item
- **AND** the static sentence is hidden, and the line below the table gives the date of the last event

#### Scenario: Other types of events
- **WHEN** an item has the tag `push` and the title of a merged pull request
- **THEN** the table has no row for the item

### Requirement: A bad feed cannot break the front page
The front page SHALL write each text of the feed as text and never as markup, with 80 characters at most for a link. An item with a missing or malformed field, or with an address that is not on `https://github.com/`, SHALL give no row. The page SHALL NOT scroll sideways.

#### Scenario: A malformed item
- **WHEN** the feed gives an item with another host, another port, no TLS, no tags, no title or a value that is not a date
- **THEN** the item gives no row, and the next valid item gives one

#### Scenario: Markup in a title
- **WHEN** a title holds an `img` element and 500 more characters
- **THEN** the link shows the markup as text, and the text has 80 characters

### Requirement: The front page is complete when the feed does not answer
The HTML SHALL hold a sentence with a link to the GitHub profile, and one sentence that names GitHub Pages, the Kubernetes cluster in a homelab and the source code. When the feed gives no valid row, the first sentence SHALL stay, and an Info mark SHALL say "The live list is not available now." The page SHALL show no loading text.

#### Scenario: Each failure
- **WHEN** the request gets HTTP 503, no answer in 6 s, invalid JSON, an empty list or no host
- **THEN** the static sentence stays, the table stays hidden and the Info mark shows
- **AND** the page sends no second request

#### Scenario: No script
- **WHEN** a test reads `site/index.html` with no script
- **THEN** the static sentence has no `hidden` attribute, and the table, the line below it and the Info mark have one

### Requirement: The page says what work the owner takes on
`site/index.html` SHALL have a section "Services" with one card for each service. Each card SHALL describe work that `resume.yaml` of dan-petty/resume supports. The section SHALL name no client and no price. The menu SHALL link to the section.

#### Scenario: The section has the four services
- **WHEN** a test reads the section with the id `services` of `site/index.html`
- **THEN** its cards are "DevSecOps and compliance", "Kubernetes that costs less to run", "CI/CD and developer platforms" and "Cloud moves without downtime"
- **AND** the menu has a link to `#services`

### Requirement: The wording leads with the service
The text of `site/index.html` and of each service page SHALL name the service or the result. It SHALL NOT use the first person, such as "I", "my" or "we".

#### Scenario: No page uses the first person
- **WHEN** a test reads the text of `site/index.html`, `site/devsecops.html`, `site/kubernetes.html` and `site/gitlab.html`
- **THEN** it finds none of the words "I", "my", "me", "we" and "our"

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

### Requirement: The front page and each service page link a report of a mistake
The front page and each service page SHALL have one link "Report a mistake" that opens a new issue of dan-petty/danielpetty.com with the address of that page in its text. The 404 page SHALL have no such link, because its address is the text that a visitor entered.

#### Scenario: The address in the report link of a page
- **WHEN** a test reads `site/index.html` and each service page
- **THEN** each page has one report link, and its text gives the address that `og:url` of the page names
