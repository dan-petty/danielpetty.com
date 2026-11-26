# Tasks

## 1. Rows of the grid (behavior)

- [x] 1.1 Write the failing tests of `rowSize`, `justifiedRows` and `scrollShift` in `k8s/pixelfed/gallery/site/lib.test.js`
  - Verification: `$ make test-gallery-page`
- [x] 1.2 Add `rowSize`, `justifiedRows` and `scrollShift` to `lib.js`, and let `gallery.js` give each tile its place, its size and the aspect ratio of its preview, and keep the first tile in view at its place
  - Verification: `$ make test-gallery-page`

## 2. Style sheet

- [x] 2.1 Give `gallery.css` the palette, the light and the dark form, the header with plain categories, the tiles that the script places, and the viewer in the colors of the night. Delete the flex rules of the rows.
  - Verification: `$ grep -c "prefers-color-scheme: dark" k8s/pixelfed/gallery/site/gallery.css`
- [x] 2.2 Set `color-scheme` of `index.html` to `light dark`
  - Verification: `$ grep -n 'content="light dark"' k8s/pixelfed/gallery/site/index.html`

## 3. Documents

- [x] 3.1 Describe the look and the rows in `README.md`, section "Gallery"
  - Verification: `$ grep -n "desert southwest" README.md`

## Workflow follow-up

- The page knows the size of each photo before its preview loads, so the rows do not change when a preview loads: #99.
- Pending a person: open `/gallery/` on the host after the rollout, in a wide window, with the light and with the dark setting of the browser.
- Pending a person: look at the page in Safari, in Firefox and on a phone. The browser run of this change used Chromium only.
