# Tasks

## 1. Publish the size of each photo from the tiler

Kind: other. Reads: `k8s/pixelfed/gallery/tiler/tile.php`, `k8s/pixelfed/gallery/tiler/tile_test.php`, `Makefile`. Changes: `k8s/pixelfed/gallery/tiler/tile.php`, `k8s/pixelfed/gallery/tiler/tile_test.php`.

- [ ] 1.1 Write the failing checks in `k8s/pixelfed/gallery/tiler/tile_test.php` first: `sizes.json` holds 3000 x 2000 for the photo of 3000 x 2000 and 2000 x 3000 for the photo that EXIF orientation 6 turns, the entry of a photo survives a run that tiles nothing, the entry of a deleted photo goes, and the WebP with damaged pixel data and the file that is not a JPEG get no entry. In `k8s/pixelfed/gallery/tiler/tile.php`, read `sizes.json` from the tiles folder into an array keyed by relative path at the start of the run, record the width and the height of each photo that this run tiles, unset the entry of a photo that fails, read the missing entry of a skipped photo from its descriptor, drop the entry of each photo that the source folder no longer holds, publish the file beside `accounts.json` with `publish()`, and name the file in the header comment, and run this check by hand: Step 1: on a workstation with Docker and the Pixelfed image, run `make test-gallery-tiler` and confirm that each new check of `sizes.json` passes. Step 2: run the tiler on a copy of a tiles folder that holds an account list and no `sizes.json`, and confirm that `sizes.json` appears with the width and the height of each photo and the same size as the descriptor of that photo. Step 3: delete one photo from the source copy, run the tiler again, and confirm that its entry is gone while the other entries stay. Step 4: quote the output of `make test-gallery-tiler` and the two contents of `sizes.json` in a comment of the pull request.

## 2. Give each tile its ratio from the size list

Kind: manifest. Reads: `k8s/pixelfed/gallery/site/lib.js`, `k8s/pixelfed/gallery/site/gallery.js`, `k8s/pixelfed/gallery/site/lib.test.js`, `k8s/pixelfed/gallery/tiler/tile.php`. Changes: `k8s/pixelfed/gallery/site/lib.js`, `k8s/pixelfed/gallery/site/gallery.js`, `k8s/pixelfed/gallery/site/lib.test.js`.

- [ ] 2.1 The case of `photoRatios` and `justifiedRows` with the entry of the photo of 2000 x 3000 fails first in `k8s/pixelfed/gallery/site/lib.test.js`: the map holds the ratio 2000/3000 for that item and `justifiedRows` gives its tile a box of the same ratio before any preview loads, while an empty size list, a list with no entry, a video item with no descriptor and an entry of width 0 give no ratio and the box of `FIRST_RATIO` 1.5
  - Verification: `$ uv run devops ci test k8s/pixelfed/gallery/site/lib.test.js` fails on the base
- [ ] 2.2 Write the failing cases in `k8s/pixelfed/gallery/site/lib.test.js` first, with the cases of the test line. Add `photoRatios(items, sizes)` to `k8s/pixelfed/gallery/site/lib.js`: it returns a `Map` from item id to width divided by height for each item whose descriptor key holds two finite positive numbers in the size list, and no entry for a video or for a photo that the list does not hold. In `k8s/pixelfed/gallery/site/gallery.js`, fetch `/storage/tiles/sizes.json` in `load()` beside `accounts.json` with `cache: "no-cache"` and `credentials: "omit"`, keep the object in a module-level value, and in `addItems` set each pair of `photoRatios(visible, sizes)` into the `ratios` map before `grid.append(...visible.map(makeTile))`, so the first layout of a tile has its final box and the load handler of `makeTile` finds the same ratio and asks for no second layout
  - Verification: `$ uv run devops ci test k8s/pixelfed/gallery/site/lib.test.js` passes

## 3. Record the size list in the documents

Kind: other. Reads: `README.md`, `ARCHITECTURE.md`. Changes: `README.md`, `ARCHITECTURE.md`.

- [ ] 3.1 In `README.md`, state in the sentence on the CronJob `pixelfed-tiler` of the section Gallery that the tiler also writes `sizes.json` with the width and the height of each photo, and that the page gives a tile with no entry the ratio 3:2 until its preview loads. In `ARCHITECTURE.md`, add the size list to the sentence that names `accounts.json` in the section Gallery on the Cluster, and state that the page reads it before the previews load
  - Verification: `$ uv run devops ci docs` passes
- [ ] 3.2 Edit `README.md` and `ARCHITECTURE.md` to state the size list beside `accounts.json`, the key of an entry, and the 3:2 ratio of a tile with no entry
  - Verification: `$ uv run devops ci docs` passes
