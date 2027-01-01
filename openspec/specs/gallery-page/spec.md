# gallery-page Specification

## Purpose

The look and the layout of the page `/gallery/`: its colors, the rows of its previews, and what a visitor sees in a narrow window and in a wide window.

## Requirements

### Requirement: Rows that fill the width
The page SHALL put the previews in rows that fill the width of the grid. The tiles of a row SHALL have one height, and each tile SHALL keep the aspect ratio that the tiler's size list gives it before the preview loads; a photo with no entry SHALL keep the ratio 1.5. The last row SHALL fill the width when one more photo of 3:2 would end the row before itself. If not, the last row SHALL have the height that the rows aim at, and it SHALL start at the left.

#### Scenario: Rows of photos
- **WHEN** `justifiedRows` gets the aspect ratios of nine photos, a width of 1000 px, an aim of 200 px and a space of 10 px
- **THEN** each row but the last ends at 1000 px, and its boxes have one height

#### Scenario: A last row that is not full
- **WHEN** `justifiedRows` gets one photo of 3:2, a width of 1000 px and an aim of 200 px
- **THEN** the box is 300 px wide and 200 px high

#### Scenario: The last photo on a phone
- **WHEN** `justifiedRows` gets two photos of 3:2, a width of 358 px, an aim of 180 px and a space of 4 px
- **THEN** each photo is a row of 358 px by 238.67 px

### Requirement: A panorama shows in full
The grid SHALL show a panorama in full. A row SHALL end at the height that is nearest to the aim, with the height of the row with one more tile and the height without it compared as factors of the aim.

#### Scenario: A panorama alone in a row
- **WHEN** `justifiedRows` gets one aspect ratio of 7.4, a width of 1000 px and an aim of 200 px
- **THEN** the box is 1000 px wide and 135.14 px high

#### Scenario: One photo before a panorama
- **WHEN** `justifiedRows` gets the aspect ratios 1.5 and 7.4, a width of 1178 px, an aim of 232 px and a space of 6 px
- **THEN** the two boxes are in one row of 131.69 px

#### Scenario: Two photos before a panorama
- **WHEN** `justifiedRows` gets the aspect ratios 1.5, 1.5 and 7.4, a width of 1178 px, an aim of 232 px and a space of 6 px
- **THEN** the two photos are a row of 390.67 px
- **AND** the panorama is the next row, with a width of 1178 px

### Requirement: The row height grows with the window
The height that a row aims at SHALL grow with the width of the window, from 180 px to 380 px.

#### Scenario: A phone, a desktop window and a very wide window
- **WHEN** `rowSize` gets the widths 390 px, 1920 px and 3440 px
- **THEN** the heights are 180 px, 284 px and 380 px

### Requirement: The first tile in view stays at its place
When the rows change, the page SHALL scroll so that the first tile in view stays at its place. At the top of the page, the page SHALL NOT scroll.

#### Scenario: The rows above the window change
- **WHEN** `scrollShift` gets boxes whose second row starts at 210 px before and at 260 px after, and the top of the grid is 300 px above the window
- **THEN** the result is 50

#### Scenario: The top of the page
- **WHEN** `scrollShift` gets the same boxes, and the top of the grid is at or below the top of the window
- **THEN** the result is 0

### Requirement: A change of the page shows at the next load
Each reply for a file below `/gallery/` SHALL reach the browser with the header `Cache-Control: private, no-cache`. A browser then asks the origin at each load, Cloudflare keeps no copy, and the files of one load are of one version.

#### Scenario: A file of the page through Cloudflare
- **WHEN** a client reads `/gallery/gallery.css` on the host two times
- **THEN** each reply has `cache-control: private, no-cache`, and `cf-cache-status` is `BYPASS`
- **AND** the proof is a live check, with no test that reads the manifest: `curl -sI https://<host>/gallery/gallery.css`

### Requirement: The gallery style sheet reads the variables of the design base
The style sheet `gallery.css` SHALL take each color, font, length and time from a variable of the design base. It SHALL declare no variable, and it SHALL give no rule to a `phosphor-` class.

#### Scenario: No literal value in the gallery style sheet
- **WHEN** a test parses `k8s/pixelfed/gallery/site/gallery.css`
- **THEN** each color, font, length and time is a variable that the token files of the design base declare
- **AND** the style sheet declares no variable, and no selector names a `phosphor-` class

### Requirement: The gallery page loads the design base and uses its components
The gallery page SHALL load the six CSS files of the design base from its own folder, in their order, before `gallery.css`, and the font files from the folder `fonts/` beside them. It SHALL load no style sheet and no font from another origin. It SHALL mark the menu bar, the screen panel and the button with classes of the design base, and `gallery.js` SHALL give each category the class of a menu item.

#### Scenario: The links and the classes of the gallery page
- **WHEN** a test reads `k8s/pixelfed/gallery/site/index.html` and `k8s/pixelfed/gallery/site/gallery.js`
- **THEN** the page links `fonts.css`, `tokens-base.css`, `tokens-light.css`, `tokens-dark.css`, `tokens-dark-explicit.css` and `phosphor.css` in this order before `gallery.css`, and each file is in the folder
- **AND** each address in `fonts.css` is a font file of the folder
- **AND** the page has the classes `phosphor-menu`, `phosphor-screen` and `phosphor-button`, the script has the class `phosphor-menu__item`, and `phosphor.css` defines each `phosphor-` class that they use

#### Scenario: No request to another origin for a font
- **WHEN** a browser opens `/gallery/`, and no fixture answers a request to an origin of Google Fonts
- **THEN** the page loads with no error and with no such request

#### Scenario: The font files in the cluster
- **WHEN** an agent runs `kustomize build k8s/pixelfed`
- **THEN** the ConfigMap `pixelfed-gallery-fonts` holds each font file in `binaryData`, and the web container mounts it at `/var/www/public/gallery/fonts`
- **AND** the proof is the command, with no test that reads the manifest

### Requirement: The look of the design base in two forms
The page SHALL have the look of the design base in a light form and a dark form, and it SHALL follow the color setting of the visitor. Text SHALL have a contrast of 4.5:1 or more on its ground. The viewer SHALL show a photo on the screen color of the dark form of the design base, also when the page has the light form. When the viewer closes, the page SHALL have again the form that it had before.

#### Scenario: The two forms in a browser
- **WHEN** a browser with the light color setting, and then with the dark color setting, opens `/gallery/`
- **THEN** the ground of the page is the background color of the design base: `#ffffff` with the light setting and `#151514` with the dark setting
- **AND** each text color has a contrast of 4.5:1 or more on its ground
- **AND** the proof is a check in a browser, with no test that reads a value of the style sheet

#### Scenario: The viewer on a page in the light form
- **WHEN** a browser with the light color setting opens a photo in the viewer
- **THEN** the ground of the viewer is the screen color of the dark form of the design base
- **AND** the caption and each control of the viewer have a contrast of 4.5:1 or more on their ground
- **AND** when the visitor closes the viewer, the root element has the value of `data-theme` that it had before, or no value if it had none
- **AND** the proof of the last point is a test of `darkTheme` and `restoreTheme` in `lib.test.js`

### Requirement: No sideways scroll on the gallery page
The gallery page SHALL have no horizontal scroll at a window width of 400 px and of 1280 px, in the light form and in the dark form.

#### Scenario: The width of the gallery page in a browser
- **WHEN** a browser opens `/gallery/` at a width of 400 px and of 1280 px, with the light color setting and with the dark color setting
- **THEN** the scroll width of the document is not more than the width of the window
- **AND** the proof is a check in a browser

### Requirement: The viewer keeps keyboard focus
The photo gallery viewer SHALL be a native modal `dialog` that keeps keyboard focus inside the viewer while it is open.

#### Scenario: Tab and Shift+Tab in the open viewer
- **WHEN** a test reads `k8s/pixelfed/gallery/site/index.html` and `k8s/pixelfed/gallery/site/gallery.js`
- **THEN** the element with id `viewer` is a `dialog`, and `gallery.js` opens it with `showModal()` and closes it with `close()`
- **AND** a modal dialog makes the page below inert, so Tab and Shift+Tab move only between the controls of the viewer

### Requirement: The gallery page links a report of a mistake
The footer of the gallery page SHALL have one link "Report a mistake" that opens a new issue of dan-petty/danielpetty.com with the name and the path of the page in its text. The link SHALL NOT hold the host, because the host is private and the issue is public.

#### Scenario: The text of the report link of the gallery
- **WHEN** a browser opens `/gallery/`
- **THEN** the page has one report link, and its text is `Page: gallery, /gallery/`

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
