# Proposal: #98

## Why
The owner asked for a minimalist theme of the portfolio with the colors of the desert southwest, and for a page that works well in a wide window (#98). The gallery page had a dark gray theme and rows with a fixed height of 260 px. A window of 3440 px showed about nine small previews in a row. Each tile grew to fill its row and cut its preview, and a panorama of 7.4:1 lost its sides in a window less wide than 1924 px.

## What Changes
- `gallery.css` has a palette of the desert southwest (bone, sand, desert varnish, red rock, turquoise). The page has a light and a dark form and follows the color setting of the visitor. The viewer keeps a black ground for the photo.
- `lib.js` gets `rowSize`, `justifiedRows` and `scrollShift`, and `gallery.js` gives each tile its place and its size. The rows fill the width, the tiles of a row have one height, and each preview shows in full with its aspect ratio. The height that a row aims at grows with the width of the window, from 180 px to 380 px.
- The page always keeps the space of the scroll bar, so the rows do not change when the page becomes longer. When the rows change, for example after a change of the window width, the first tile in view stays at its place.
- `README.md` describes the look and the rows.

## Capabilities
- New: `gallery-page`, the look and the rows of the page `/gallery/`.

## Impact
- A visitor sees each preview in full. A window of 3440 px shows 4 to 5 previews in a row of 270 px to 380 px.
- The page loads no new file from another host. OpenSeadragon stays the only script from cdnjs.
- The tiler, the manifests and the settings of Pixelfed do not change. The pages of Pixelfed itself (landing, profile, Portfolio) keep their look.

## Feasibility
- Browser run: Chromium of the Playwright image 1.65.1 opened the site files of this change at 390 px, 1280 px, 1920 px and 3440 px, in the light and the dark form. Drawn images had the aspect ratios of the portfolio (2:3, 3:2, 16:9, 3.8:1 and 7.4:1). Result: no preview was cut, no tile was on another tile, each row but the last filled the width, and the page did not scroll sideways.
- The page cannot read the size of a photo from Pixelfed 0.15.2 on this host. `App\Transformer\Api\MediaTransformer` fills `meta` only when the media row has a width and a height, and the public API of the host returns `"meta": null`. Thus the page reads the aspect ratio when a preview loads.
- Contrast on the ground (WCAG 2, light form and dark form): text 13.6:1 and 15.2:1, dim text 5.4:1 and 7.7:1, accent 5.1:1 and 7.1:1, focus mark 4.6:1 and 8.6:1.
- The change fits one pull request.

## Existing Tool Considered
- `flickr-justified-gallery` 2.3.1 (MIT, maintained, on cdnjs) makes rows that fill the width. A browser run with it at 1280 px gave a row of 785 px for one photo before a wide panorama: a preview of 480 px that filled the window. Its rule gives the same row before a panorama of 7.4:1 at this width. Its limit for this case (`edgeCaseMaxRowHeight`) makes the row lower, but the library sets only the width of an item, so the item does not keep its aspect ratio. The library also starts a timer of 100 ms for each image that did not load, and the page would need a second layout for a failed download of the library.
- CSS flex rows with `aspect-ratio` need no script for the rows. A browser run at 3440 px left a row before a panorama with 1178 px of free space at its end.
- Built in place of these: `justifiedRows`, a function of 38 lines with no dependency and 12 tests. Cost: about 80 000 tokens and one hour to build. The upkeep is one function that the tests of `lib.test.js` cover.
- Internal code that the change deletes: the flex rules of `.grid` and `.tile` in `gallery.css` (the fixed row height, the cut with `object-fit: cover` and the empty last element).
