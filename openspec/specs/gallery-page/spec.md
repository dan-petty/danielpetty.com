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

### Requirement: The colors of the desert southwest in two forms
The page SHALL use the palette of `gallery.css` in a light form and a dark form, and it SHALL follow the color setting of the visitor. Text SHALL have a contrast of 4.5:1 or more on its ground. The viewer SHALL show a photo on a black ground in each form.

#### Scenario: The two forms in a browser
- **WHEN** a browser with the light color setting, and then with the dark color setting, opens `/gallery/`
- **THEN** the ground of the page is bone (`#f4ede2`) with the light setting and night (`#16110e`) with the dark setting
- **AND** the proof is a check in a browser, with no test that reads a value of the style sheet

### Requirement: A change of the page shows at the next load
Each reply for a file below `/gallery/` SHALL reach the browser with the header `Cache-Control: private, no-cache`. A browser then asks the origin at each load, Cloudflare keeps no copy, and the files of one load are of one version.

#### Scenario: A file of the page through Cloudflare
- **WHEN** a client reads `/gallery/gallery.css` on the host two times
- **THEN** each reply has `cache-control: private, no-cache`, and `cf-cache-status` is `BYPASS`
- **AND** the proof is a live check, with no test that reads the manifest: `curl -sI https://<host>/gallery/gallery.css`
