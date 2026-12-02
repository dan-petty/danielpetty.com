# Proposal

## Why

The page `/gallery/` knows the aspect ratio of a photo only when its preview loads, so each tile has the ratio 3:2 before that, and a portrait photo or a panorama moves the rows below it. The visitor loses their place at the first load and after a jump down a long page. #99

## What Changes

- `k8s/pixelfed/gallery/tiler/tile.php` writes `sizes.json` in the tiles folder beside `accounts.json`, with the width and the height of each tiled photo under the relative path of that photo with no extension.
- The tiler keeps the entry of a photo that it skips, reads a missing entry from the descriptor of that photo, and drops the entry of a photo that is gone or that failed.
- `k8s/pixelfed/gallery/tiler/tile_test.php` checks the size of a landscape photo and of a photo that EXIF turns, the entry that stays across a run with no new photo, and the entries that a deleted photo and a damaged photo leave.
- `k8s/pixelfed/gallery/site/lib.js` adds `photoRatios`, which gives the ratio of each item from the size list and no ratio for a photo that the list does not hold.
- `k8s/pixelfed/gallery/site/gallery.js` reads `/storage/tiles/sizes.json` once in `load()`, seeds the `ratios` map from `photoRatios` in `addItems` before it makes the tiles, and leaves the load handler of a preview unchanged.
- `k8s/pixelfed/gallery/site/lib.test.js` checks `photoRatios` and `justifiedRows` for an entry of 2000 x 3000, an empty list, a list with no entry, a video with no descriptor and an entry of width 0.
- `README.md` and `ARCHITECTURE.md` state that the tiler writes the size list and that a tile with no entry keeps the ratio 3:2 until its preview loads.
- The `gallery-page` delta modifies `Rows that fill the width`: the page takes the ratio of each tile from the tiler's size list before the preview loads, and a photo with no entry keeps the ratio 1.5.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gallery-page`: Rows that fill the width

## Impact

- Code: `k8s/pixelfed/gallery/tiler/tile.php`, `k8s/pixelfed/gallery/tiler/tile_test.php`, `k8s/pixelfed/gallery/site/lib.js`, `k8s/pixelfed/gallery/site/gallery.js`, `k8s/pixelfed/gallery/site/lib.test.js`
- Documents: `README.md`, `ARCHITECTURE.md`

## Feasibility

- The three findings are fixed: the delta keeps only the three scenarios of the base requirement, which the base spec holds and the check exempts, so no scenario waits for a behavior task that this repository cannot hold; group 2 is a `manifest` group whose `test` names the failing cases; and each feasibility line below names the tool call of this run that showed it.
- `read_spec gallery-page Rows that fill the width` of this run returned the text `The page SHALL put the previews in rows that fill the width of the grid.` with the scenarios `Rows of photos`, `A last row that is not full` and `The last photo on a phone`; the modified entry copies those three and states the size list rule in its text.
- `list_files src` of this run answered "The commit holds no directory src.", so no group changes a `.py` file under `src/` and no group has the kind `behavior`: the two cases of the size list live in `k8s/pixelfed/gallery/site/lib.test.js` and group 2 runs them.
- `read_file k8s/pixelfed/gallery/site/lib.js` lines 1-100 of this run holds `k8s/pixelfed/gallery/site/lib.js:1:// The logic of the gallery page that needs no browser. lib.test.js tests it with Node.`, `k8s/pixelfed/gallery/site/lib.js:37:export function mediaPaths(path) {` and `k8s/pixelfed/gallery/site/lib.js:35: * /storage/m/<path>/<name>.<ext> gets /storage/tiles/<path>/<name>.dzi and <name>_preview.jpg.`, so a photo item carries the descriptor path `/storage/tiles/<key>.dzi` and the page derives the key of its entry from it.
- `read_file k8s/pixelfed/gallery/site/lib.js` lines 128-200 of this run holds `k8s/pixelfed/gallery/site/lib.js:134:export const FIRST_RATIO = 1.5;`, `k8s/pixelfed/gallery/site/lib.js:146:export function justifiedRows(ratios, width, { height, gap }) {` and `k8s/pixelfed/gallery/site/lib.js:160:const ratio = Number.isFinite(value) && value > 0 ? value : FIRST_RATIO;`: a ratio map gives the box of each tile, a ratio that is not positive falls back to 1.5, and the value 1.5 is no integer, so `constant_claims` holds no entry for it.
- `read_file k8s/pixelfed/gallery/site/gallery.js` lines 1-120 of this run holds `k8s/pixelfed/gallery/site/gallery.js:20:const ACCOUNTS = "/storage/tiles/accounts.json";`, `k8s/pixelfed/gallery/site/gallery.js:37:const ratios = new Map();`, `k8s/pixelfed/gallery/site/gallery.js:66:// The rows give each tile the aspect ratio of its preview. The page knows the ratio when the preview loads.`, `k8s/pixelfed/gallery/site/gallery.js:94:const tileRatios = shown.map((item) => ratios.get(item.id) ?? FIRST_RATIO);` and `k8s/pixelfed/gallery/site/gallery.js:69:if (ratio !== ratios.get(item.id)) {`: a tile has the ratio 3:2 until its preview loads, which is the premise of #99.
- The same range holds `k8s/pixelfed/gallery/site/gallery.js:98:[...grid.children].forEach((tile, index) => {` and `k8s/pixelfed/gallery/site/gallery.js:101:tile.style.width`, so `layout()` writes the box of each tile in pixels and a CSS ratio on the tile changes nothing.
- `read_file k8s/pixelfed/gallery/site/gallery.js` lines 120-200 of this run holds `k8s/pixelfed/gallery/site/gallery.js:135:function addItems(added) {` and `k8s/pixelfed/gallery/site/gallery.js:138:grid.append(...visible.map(makeTile));`, so a ratio that the page sets in `addItems` is in the map before the first layout of the new tiles.
- `read_file k8s/pixelfed/gallery/site/gallery.js` lines 370-440 of this run holds `k8s/pixelfed/gallery/site/gallery.js:392:async function load() {`, `k8s/pixelfed/gallery/site/gallery.js:394:const response = await fetch(ACCOUNTS, { cache: "no-cache", credentials: "omit" });` and `k8s/pixelfed/gallery/site/gallery.js:395:const ids = response.ok ? accountIds(await response.json()) : [];`, so `load()` reads the list of that folder with `cache: "no-cache"` and `credentials: "omit"` and keeps the page when the reply is not ok.
- `read_file k8s/pixelfed/gallery/tiler/tile.php` lines 1-30 of this run holds `k8s/pixelfed/gallery/tiler/tile.php:19:// It writes <TILER_TARGET>/accounts.json, the list of the accounts that have files. The page reads`, and lines 104-180 hold `k8s/pixelfed/gallery/tiler/tile.php:108:function load(string $path): Vips\Image`, `k8s/pixelfed/gallery/tiler/tile.php:114:$image = Vips\Image::newFromFile($path)->autorot();` and `k8s/pixelfed/gallery/tiler/tile.php:167:$image->dzsave($work . '/photo', [`, so the size that the tiler reads is the upright size that the descriptor records.
- `read_file k8s/pixelfed/gallery/tiler/tile.php` lines 240-340 of this run holds `k8s/pixelfed/gallery/tiler/tile.php:249:function publish(string $file, string $content, string $work): void`, `k8s/pixelfed/gallery/tiler/tile.php:296:$output = $target . '/' . $relative;`, `k8s/pixelfed/gallery/tiler/tile.php:299:if (is_file($output . '.dzi') && filemtime($output . '.dzi') >= $changed) {`, `k8s/pixelfed/gallery/tiler/tile.php:314:tile(load($path), $path, $work, $output);`, `k8s/pixelfed/gallery/tiler/tile.php:327:$removed = removeOrphans($target, $photos);` and `k8s/pixelfed/gallery/tiler/tile.php:328:publish($target . '/accounts.json', json_encode(['accounts' => accounts($source)])`: a run skips a photo whose descriptor is current, so a list built from one run alone would be empty on the first run after the merge.
- `read_file Makefile` of this run holds `Makefile:39:test-gallery-page:`, `Makefile:40:node --test k8s/pixelfed/gallery/site/lib.test.js` and `Makefile:45:--entrypoint php pixelfed-app /tiler/tile_test.php`, so the page test runs with Node and the tiler test needs the Pixelfed image.
- `read_file k8s/pixelfed/gallery/site/lib.test.js` lines 1-90 of this run holds `k8s/pixelfed/gallery/site/lib.test.js:3:import { test } from "node:test";`, `k8s/pixelfed/gallery/site/lib.test.js:9:justifiedRows,` and `k8s/pixelfed/gallery/site/lib.test.js:63:dzi: "/storage/tiles/_v2/42/ab-cd/EfGh/name0123.dzi",`, so the new cases of `photoRatios` and `justifiedRows` run offline in that module with no browser, no network and no image load.
- `references photoRatios` answered "No line of the commit holds 'photoRatios'." and `references sizes.json` answered "No line of the commit holds 'sizes.json'.", so `photoRatios` is a function that the change adds and the size list is a file that the tiler writes at run time.
- `find_issues gallery tiler sizes` listed only `#99 open`, so no open item overlaps this work.
- `probes` states, word for word: "The path `k8s/pixelfed/gallery/tiler/tile.php` is a file of the staging commit.", "The path `k8s/pixelfed/gallery/tiler/tile_test.php` is a file of the staging commit." and "The path `sizes.json` is no file of the staging commit. No commit in the history deleted or renamed it."
- `read_file README.md` lines 248-285 of this run holds `README.md:265:runs each 5 minutes in the Pixelfed image` and `README.md:268:The tiler also writes`, and `read_file ARCHITECTURE.md` lines 205-232 holds `ARCHITECTURE.md:216:The tiler also writes` and `ARCHITECTURE.md:218:The page reads`: group 3 edits those sentences.
- The commands that the plan introduces: `uv run devops ci test k8s/pixelfed/gallery/site/lib.test.js` for group 2 needs the programs `uv` and `devops` from the `Runner tools:` line and `node`, which the `Runner tools:` line names; failure class `test`; the pod has a checkout of the repository and a read-only root. `uv run devops ci docs` for group 3 needs `uv` and `devops`; failure class `lint`. Group 1 runs no command: `php` is no runner tool and `docker` is `NOT_IN_RUNNER` (The image holds no Docker engine and no `docker` program), so a person runs its `process`.
- The functions that the plan calls and their preconditions: `photoRatios` and `justifiedRows` take a list and a plain object and need no checkout, no client and no network; `fetch` at `k8s/pixelfed/gallery/site/gallery.js:394` needs a client of the host and a network, and the plan adds one call of it for the size list; `getJson` at `k8s/pixelfed/gallery/site/gallery.js:49` needs a client and a network, and the plan adds no call of it; `publish` at `k8s/pixelfed/gallery/tiler/tile.php:249` needs a checkout of the repository and a file system.
- The first checks against the real system: `make test-gallery-tiler` in the Pixelfed image after group 1, `make test-gallery-page` after group 2, and after the merge `curl -sI https://<host>/storage/tiles/sizes.json` with `jq 'to_entries[:3]'`, which need a client of the host and a network.
- The set of photos is the live uploads folder of the host, and no tool of this run counts it, so the plan claims no count and no member: the fixture of `k8s/pixelfed/gallery/tiler/tile_test.php` fixes the set of photos that its checks cover, and a photo of that fixture with no expected size fails the run.
- Not checked: the report of #99 that `App\Transformer\Api\MediaTransformer` returns a null `meta` on this host; this run read no Pixelfed source, and the plan relies on no field of that API.

## Existing Tool Considered

libvips gives the upright width and the height of each photo through `Jcupitt\\Vips` at `k8s/pixelfed/gallery/tiler/tile.php:108:function load(string $path): Vips\\Image`, and no open library gives the page a list of the sizes: the page reads JSON with `fetch` and needs no library. The change writes about 40 lines, about 20 in the tiler and about 20 in the page, which costs about 1,800 tokens and about 1 hour to build, keep and fix, and it deletes no internal code.

## Dependencies

None.
