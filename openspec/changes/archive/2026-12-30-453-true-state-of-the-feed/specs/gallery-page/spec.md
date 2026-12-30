## ADDED Requirements

### Requirement: The gallery page links a report of a mistake
The footer of the gallery page SHALL have one link "Report a mistake" that opens a new issue of dan-petty/danielpetty.com with the name and the path of the page in its text. The link SHALL NOT hold the host, because the host is private and the issue is public.

#### Scenario: The text of the report link of the gallery
- **WHEN** a browser opens `/gallery/`
- **THEN** the page has one report link, and its text is `Page: gallery, /gallery/`
