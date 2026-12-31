## ADDED Requirements

### Requirement: The front page and each service page link a report of a mistake
The front page and each service page SHALL have one link "Report a mistake" that opens a new issue of dan-petty/danielpetty.com with the address of that page in its text. The 404 page SHALL have no such link, because its address is the text that a visitor entered.

#### Scenario: The address in the report link of a page
- **WHEN** a test reads `site/index.html` and each service page
- **THEN** each page has one report link, and its text gives the address that `og:url` of the page names
