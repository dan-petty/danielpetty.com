# front-page Specification

## Purpose

The static front page of Daniel Petty that GitHub Pages publishes from `site/`. It covers what a visitor learns from the first section, which files the pages load, and what a link preview shows.

## Requirements

### Requirement: The first section says who, what, availability and contact
The first section of `site/index.html` SHALL hold the name, the work, the text "Available for hire" and an email link.

#### Scenario: The first section holds the four facts
- **WHEN** a test reads the section with the id `top` of `site/index.html`
- **THEN** its heading is "Daniel Petty", and its text names a cloud and DevOps engineer
- **AND** it holds "Available for hire" and a link to `mailto:contact@danielpetty.com`

### Requirement: The pages load only files of the site
Each page of `site/` SHALL load only files of `site/`, and each address of such a file SHALL be relative. Each page SHALL have a Content-Security-Policy with `default-src 'none'` that permits scripts, styles, fonts and images of its own origin only. A page SHALL have no script and no style in the HTML.

#### Scenario: Each asset is a file with a relative address
- **WHEN** a test reads each address that `site/index.html` and `site/404.html` load
- **THEN** no address has a scheme or a host, or starts with `/`
- **AND** each address names a file of `site/`

#### Scenario: The policy comes before the first file
- **WHEN** a test reads the elements of each page in their order
- **THEN** the `meta` element with the policy comes before the first `link` element
- **AND** the page has no `script`, `style`, `base`, `iframe` or `form` element and no `style` attribute

### Requirement: The front page takes its look from the design base
Each page SHALL load `fonts.css`, the token files and `phosphor.css` of `site/assets/design/`, and then `site/assets/site.css`. `site.css` SHALL take each color, font, length and time from a variable of the design base, and it SHALL give no rule to a `phosphor-` class.

#### Scenario: The style sheets and the classes come from the design base
- **WHEN** a test reads the pages and parses `site/assets/site.css`
- **THEN** each page links the seven style sheets in their order
- **AND** `phosphor.css` defines each `phosphor-` class of the pages
- **AND** `site.css` has no literal color, font, length or time, no variable of its own and no `phosphor-` selector

### Requirement: A link preview shows the page
`site/index.html` SHALL have a description, Open Graph tags and Twitter tags with absolute addresses below `https://danielpetty.com/`. The preview image SHALL be a PNG file of 1200x630 pixels.

#### Scenario: The preview tags name the final address and the true size
- **WHEN** a test reads the preview tags and the header of `site/og-image.png`
- **THEN** `og:url` is `https://danielpetty.com/`, and `og:image` and `twitter:image` are `https://danielpetty.com/og-image.png`
- **AND** the image has the width and the height that the tags give
- **AND** the three descriptions are equal and have 160 characters at most
