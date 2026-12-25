## MODIFIED Requirements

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

## ADDED Requirements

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
