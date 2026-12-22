// Tests of lib.js. Run: make test-gallery-page
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  accountIds,
  darkTheme,
  galleryItems,
  inFullscreen,
  justifiedRows,
  leaveFullscreen,
  mediaPaths,
  nextMaxId,
  photoRatios,
  restoreTheme,
  rowSize,
  scrollShift,
  sitePath,
  tagCounts,
} from "./lib.js";

const SITE = "https://photos.example.org";
const MEDIA = `${SITE}/storage/m/_v2/42/ab-cd/EfGh/name0123.jpg`;

function status(overrides = {}) {
  return {
    id: "100",
    url: `${SITE}/p/dan/100`,
    visibility: "public",
    content_text: "Canyon rim #panorama",
    created_at: "2026-11-26T13:53:28.000Z",
    tags: [{ name: "panorama" }],
    media_attachments: [
      { type: "image", url: `${MEDIA}?v=1795701195`, preview_url: MEDIA.replace(".jpg", "_thumb.jpg"), description: "A canyon" },
    ],
    ...overrides,
  };
}

test("sitePath keeps the path of a URL of this host and drops the query", () => {
  assert.equal(sitePath(`${MEDIA}?v=1`, SITE), "/storage/m/_v2/42/ab-cd/EfGh/name0123.jpg");
  assert.equal(sitePath("/storage/m/a.jpg", SITE), "/storage/m/a.jpg");
});

test("sitePath accepts another scheme and port of the same host", () => {
  assert.equal(sitePath(MEDIA, "http://photos.example.org:18080"), "/storage/m/_v2/42/ab-cd/EfGh/name0123.jpg");
});

test("sitePath refuses another host and a value that is not a URL", () => {
  assert.equal(sitePath("https://other.example.com/storage/m/a.jpg", SITE), null);
  assert.equal(sitePath("javascript:alert(1)", SITE), null);
  assert.equal(sitePath(null, SITE), null);
});

test("sitePath refuses a scheme that is not http or https, also on this host", () => {
  assert.equal(sitePath("ftp://photos.example.org/storage/m/a.jpg", SITE), null);
});

test("sitePath refuses a path that a browser reads as another host", () => {
  assert.equal(sitePath(`${SITE}//other.example.com/a.jpg`, SITE), null);
  assert.equal(sitePath("/\\other.example.com/a.jpg", SITE), null);
});

test("mediaPaths gives the descriptor and the preview that the tiler writes", () => {
  assert.deepEqual(mediaPaths("/storage/m/_v2/42/ab-cd/EfGh/name0123.jpg"), {
    dzi: "/storage/tiles/_v2/42/ab-cd/EfGh/name0123.dzi",
    preview: "/storage/tiles/_v2/42/ab-cd/EfGh/name0123_preview.jpg",
  });
});

test("mediaPaths gives nothing for a file that is not below /storage/m/", () => {
  assert.equal(mediaPaths("/storage/avatars/a.jpg"), null);
  assert.equal(mediaPaths("/storage/m/noextension"), null);
});

test("galleryItems makes one photo item with its paths, caption and tags", () => {
  const [item, ...rest] = galleryItems([status()], SITE);
  assert.equal(rest.length, 0);
  assert.deepEqual(item, {
    id: "100-0",
    kind: "photo",
    original: "/storage/m/_v2/42/ab-cd/EfGh/name0123.jpg",
    dzi: "/storage/tiles/_v2/42/ab-cd/EfGh/name0123.dzi",
    preview: "/storage/tiles/_v2/42/ab-cd/EfGh/name0123_preview.jpg",
    fallback: "/storage/m/_v2/42/ab-cd/EfGh/name0123_thumb.jpg",
    caption: "Canyon rim #panorama",
    alt: "A canyon",
    tags: ["panorama"],
    post: "/p/dan/100",
    created: "2026-11-26T13:53:28.000Z",
  });
});

test("galleryItems makes a video item with the thumbnail of Pixelfed as its preview", () => {
  const video = status({
    id: "200",
    tags: [{ name: "timelapse" }],
    media_attachments: [
      { type: "video", url: MEDIA.replace(".jpg", ".mp4"), preview_url: MEDIA.replace(".jpg", "_thumb.jpeg"), description: null },
    ],
  });
  const [item] = galleryItems([video], SITE);
  assert.equal(item.kind, "video");
  assert.equal(item.original, "/storage/m/_v2/42/ab-cd/EfGh/name0123.mp4");
  assert.equal(item.dzi, null);
  assert.equal(item.preview, "/storage/m/_v2/42/ab-cd/EfGh/name0123_thumb.jpeg");
  assert.equal(item.alt, "Canyon rim #panorama");
});

test("galleryItems makes one item for each file of an album", () => {
  const album = status({
    media_attachments: [
      { type: "image", url: MEDIA, preview_url: MEDIA },
      { type: "image", url: MEDIA.replace("name0123", "name4567"), preview_url: MEDIA },
    ],
  });
  assert.deepEqual(galleryItems([album], SITE).map((item) => item.id), ["100-0", "100-1"]);
});

test("galleryItems drops a post that is not public, a file of another host and a post that it has already", () => {
  const items = galleryItems(
    [
      status(),
      status(),
      status({ id: "101", visibility: "private" }),
      status({ id: "102", media_attachments: [{ type: "image", url: "https://other.example.com/a.jpg" }] }),
      status({ id: "103", media_attachments: [{ type: "audio", url: MEDIA }] }),
    ],
    SITE,
  );
  assert.deepEqual(items.map((item) => item.id), ["100-0"]);
});

test("galleryItems keeps only the posts of one account when it gets a user name", () => {
  const statuses = [
    status({ id: "300", account: { username: "Dan" } }),
    status({ id: "301", account: { username: "guest" } }),
    status({ id: "302" }),
  ];
  assert.deepEqual(galleryItems(statuses, SITE, "dan").map((item) => item.id), ["300-0"]);
  assert.deepEqual(galleryItems(statuses, SITE, "").map((item) => item.id), ["300-0", "301-0", "302-0"]);
});

test("galleryItems marks a GIF, which the page shows as a plain image", () => {
  const gif = status({ media_attachments: [{ type: "image", url: MEDIA.replace(".jpg", ".gif"), preview_url: MEDIA }] });
  const [item] = galleryItems([gif], SITE);
  assert.equal(item.kind, "animation");
  assert.equal(item.dzi, null);
});

test("accountIds keeps the ids of the list that the tiler writes and drops each other value", () => {
  assert.deepEqual(accountIds({ accounts: ["1031573252532871169", "7", "../8", 9, "", "1 2"] }), ["1031573252532871169", "7"]);
  assert.deepEqual(accountIds({}), []);
  assert.deepEqual(accountIds(null), []);
});

test("inFullscreen is false in a browser with no fullscreen API, and leaveFullscreen does nothing there", () => {
  const phone = {};
  assert.equal(inFullscreen(phone), false);
  assert.doesNotThrow(() => leaveFullscreen(phone));
});

test("leaveFullscreen leaves the fullscreen only when an element is in fullscreen", () => {
  let calls = 0;
  const idle = { fullscreenElement: null, exitFullscreen: () => { calls += 1; } };
  leaveFullscreen(idle);
  assert.equal(calls, 0);
  const full = { fullscreenElement: {}, exitFullscreen: () => { calls += 1; } };
  assert.equal(inFullscreen(full), true);
  leaveFullscreen(full);
  assert.equal(calls, 1);
});

/** A root element that holds only its attributes. */
function fakeRoot(attributes = {}) {
  const held = new Map(Object.entries(attributes));
  return {
    getAttribute: (name) => (held.has(name) ? held.get(name) : null),
    setAttribute: (name, value) => { held.set(name, String(value)); },
    removeAttribute: (name) => { held.delete(name); },
    hasAttribute: (name) => held.has(name),
  };
}

test("darkTheme gives the root the dark form, and restoreTheme removes it from a root that had no form", () => {
  const root = fakeRoot();
  const before = darkTheme(root);
  assert.equal(root.getAttribute("data-theme"), "dark");
  restoreTheme(root, before);
  assert.equal(root.hasAttribute("data-theme"), false);
});

test("restoreTheme puts back the form that the root had before the viewer", () => {
  for (const form of ["light", "dark", ""]) {
    const root = fakeRoot({ "data-theme": form });
    const before = darkTheme(root);
    assert.equal(root.getAttribute("data-theme"), "dark");
    restoreTheme(root, before);
    assert.equal(root.getAttribute("data-theme"), form);
  }
});

test("tagCounts counts each tag one time for each item and puts the most used first", () => {
  const items = [{ tags: ["wildlife", "bird"] }, { tags: ["panorama"] }, { tags: ["wildlife"] }];
  assert.deepEqual(tagCounts(items), [["wildlife", 2], ["bird", 1], ["panorama", 1]]);
});

test("nextMaxId gives the lowest id of a page as text", () => {
  assert.equal(nextMaxId([{ id: "1031573826559471622" }, { id: "1031573635150594050" }, { id: "1031573698489733124" }]), "1031573635150594050");
  assert.equal(nextMaxId([]), null);
});

test("nextMaxId compares ids that a Number cannot tell apart", () => {
  // The two ids differ by 1, which is below the precision of a Number at this size.
  assert.equal(Number("1031573826559471623"), Number("1031573826559471622"));
  assert.equal(nextMaxId([{ id: "1031573826559471623" }, { id: "1031573826559471622" }]), "1031573826559471622");
  assert.equal(nextMaxId([{ id: "1031573826559471622" }, { id: "1031573826559471623" }]), "1031573826559471622");
});

test("rowSize gives a row that grows with the width of the window", () => {
  assert.deepEqual(rowSize(1280), { height: 232, gap: 6 });
  assert.deepEqual(rowSize(1920), { height: 284, gap: 10 });
  assert.deepEqual(rowSize(2560), { height: 335, gap: 12 });
});

test("rowSize has limits for a phone and for a very wide window", () => {
  assert.deepEqual(rowSize(390), { height: 180, gap: 4 });
  assert.deepEqual(rowSize(3440), { height: 380, gap: 12 });
  assert.deepEqual(rowSize(7680), { height: 380, gap: 12 });
});

test("rowSize gives the row of a phone for a width that is not a width", () => {
  assert.deepEqual(rowSize(0), { height: 180, gap: 4 });
  assert.deepEqual(rowSize(Number.NaN), { height: 180, gap: 4 });
  assert.deepEqual(rowSize(undefined), { height: 180, gap: 4 });
});

const PHOTO = 1.5;
const PORTRAIT = 2 / 3;
const PANORAMA = 7.4;
const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 0.02, `${actual} is not near ${expected}`);

/** The boxes of each row, from the top of the grid down. */
function rowsOf(boxes) {
  const rows = new Map();
  for (const box of boxes) {
    rows.set(box.y, [...(rows.get(box.y) ?? []), box]);
  }
  return [...rows.values()];
}

test("justifiedRows fills the width with tiles of one height that keep their aspect ratio", () => {
  const ratios = [PHOTO, PORTRAIT, PHOTO, PHOTO, PORTRAIT, PHOTO, PHOTO, PHOTO, PHOTO];
  const { boxes } = justifiedRows(ratios, 1000, { height: 200, gap: 10 });
  assert.equal(boxes.length, ratios.length);
  const rows = rowsOf(boxes);
  assert.ok(rows.length >= 2);
  for (const row of rows.slice(0, -1)) {
    near(row.at(-1).x + row.at(-1).width, 1000);
    assert.equal(new Set(row.map((box) => box.height)).size, 1);
    row.slice(1).forEach((box, i) => near(box.x, row[i].x + row[i].width + 10));
  }
  boxes.forEach((box, i) => near(box.width / box.height, ratios[i]));
});

test("justifiedRows keeps the order of the tiles", () => {
  // Each tile has its own aspect ratio, so a tile at the place of another tile fails the test.
  const ratios = [1.5, 0.6, 1.2, 1.8, 1, 2.2, 0.7, 1.3, 1.6, 0.9, 2, 1.1];
  const { boxes } = justifiedRows(ratios, 1000, { height: 200, gap: 10 });
  boxes.forEach((box, i) => near(box.width / box.height, ratios[i]));
  boxes.slice(1).forEach((box, i) => assert.ok(box.y > boxes[i].y || (box.y === boxes[i].y && box.x > boxes[i].x)));
});

test("justifiedRows ends a row at the height that is nearest to the aim", () => {
  // Three photos give a row of 217.78 px, and four give 161.67 px. The aim is 200 px.
  const { boxes } = justifiedRows(Array(8).fill(PHOTO), 1000, { height: 200, gap: 10 });
  assert.equal(rowsOf(boxes)[0].length, 3);
  // The sizes have two decimal places.
  assert.deepEqual(boxes[1], { x: 336.67, y: 0, width: 326.67, height: 217.78 });
});

test("justifiedRows gives a last row that is not full the height of the aim, from the left", () => {
  const one = justifiedRows([PHOTO], 1000, { height: 200, gap: 10 });
  assert.deepEqual(one.boxes, [{ x: 0, y: 0, width: 300, height: 200 }]);
  assert.equal(one.height, 200);
  const two = justifiedRows([PHOTO, PORTRAIT], 1000, { height: 200, gap: 10 });
  assert.deepEqual(two.boxes, [
    { x: 0, y: 0, width: 300, height: 200 },
    { x: 310, y: 0, width: 133.33, height: 200 },
  ]);
});

test("justifiedRows fills the width with the last row when one more photo would end the row before itself", () => {
  // On a phone, one photo is a row. The last photo is a row of the same size, not a smaller tile.
  const { boxes } = justifiedRows([PHOTO, PHOTO], 358, { height: 180, gap: 4 });
  assert.deepEqual(boxes, [
    { x: 0, y: 0, width: 358, height: 238.67 },
    { x: 0, y: 242.67, width: 358, height: 238.67 },
  ]);
});

test("justifiedRows gives no negative size for a grid with no width", () => {
  for (const width of [0, 3]) {
    const { boxes, height } = justifiedRows([PHOTO, PANORAMA, PORTRAIT], width, { height: 200, gap: 10 });
    assert.equal(boxes.length, 3);
    boxes.forEach((box) => assert.ok(box.width >= 0 && box.height >= 0 && box.x >= 0 && box.y >= 0));
    assert.ok(height >= 0);
  }
});

test("justifiedRows shows a panorama in full: alone, its row is lower than the aim", () => {
  const { boxes, height } = justifiedRows([PANORAMA], 1000, { height: 200, gap: 10 });
  near(boxes[0].width, 1000);
  near(boxes[0].height, 135.14);
  near(height, 135.14);
});

test("justifiedRows puts one photo and a panorama in one row, so the photo does not fill the window", () => {
  // Alone, the photo is 785 px high in this width. With the panorama, the row is 132 px high.
  const { boxes } = justifiedRows([PHOTO, PANORAMA, PHOTO], 1178, { height: 232, gap: 6 });
  assert.equal(boxes[0].y, boxes[1].y);
  near(boxes[0].height, 131.69);
  near(boxes[1].x + boxes[1].width, 1178);
});

test("justifiedRows ends a row before a panorama when the row is then near the aim", () => {
  // Two photos alone are 391 px high. With the panorama, the row is 112 px high.
  const { boxes } = justifiedRows([PHOTO, PHOTO, PANORAMA], 1178, { height: 232, gap: 6 });
  near(boxes[0].height, 390.67);
  near(boxes[1].x + boxes[1].width, 1178);
  assert.ok(boxes[2].y > boxes[0].y);
  near(boxes[2].width, 1178);
});

test("justifiedRows gives the height of the grid: the rows and the space between them", () => {
  const { boxes, height } = justifiedRows([PHOTO, PHOTO, PANORAMA], 1178, { height: 232, gap: 6 });
  near(boxes[2].y, boxes[0].height + 6);
  near(height, boxes[2].y + boxes[2].height);
});

test("justifiedRows uses the ratio of a 3:2 photo for a ratio that is not a ratio", () => {
  const { boxes } = justifiedRows([0, Number.NaN, undefined, -2], 5000, { height: 200, gap: 10 });
  boxes.forEach((box) => near(box.width / box.height, PHOTO));
});

test("justifiedRows gives no box for no tile", () => {
  assert.deepEqual(justifiedRows([], 1000, { height: 200, gap: 10 }), { boxes: [], height: 0 });
});

// Three rows of 200 px with a space of 10 px. The second row starts at 210 px and the third at 420 px.
const BEFORE = [0, 0, 210, 210, 420].map((y) => ({ x: 0, y, width: 100, height: 200 }));

test("scrollShift keeps the first tile in view at its place when the rows above it change", () => {
  // The top of the grid is 300 px above the window. The first tile in view is the first tile of the second row.
  const after = [0, 0, 260, 260, 470].map((y) => ({ x: 0, y, width: 100, height: 200 }));
  assert.equal(scrollShift(BEFORE, after, -300), 50);
  assert.equal(scrollShift(after, BEFORE, -300), -50);
});

test("scrollShift gives no scroll at the top of the page", () => {
  const after = BEFORE.map((box) => ({ ...box, y: box.y + 70 }));
  assert.equal(scrollShift(BEFORE, after, 0), 0);
  assert.equal(scrollShift(BEFORE, after, 120), 0);
});

test("scrollShift gives no scroll when no tile is in view or the tile is not in the new rows", () => {
  const after = BEFORE.map((box) => ({ ...box, y: box.y + 70 }));
  assert.equal(scrollShift(BEFORE, after, -5000), 0);
  assert.equal(scrollShift(BEFORE, after.slice(0, 2), -300), 0);
  assert.equal(scrollShift([], after, -300), 0);
});

test("photoRatios gives the ratio of each photo that the size list holds", () => {
  const portrait = galleryItems([status()], SITE);
  const sizes = { "_v2/42/ab-cd/EfGh/name0123": { width: 2000, height: 3000 } };
  const ratios = photoRatios(portrait, sizes);
  assert.equal(ratios.get("100-0"), 2000 / 3000);
  // The box of the tile has this ratio before any preview loads.
  const { boxes } = justifiedRows([ratios.get("100-0")], 1000, { height: 200, gap: 10 });
  assert.equal(Math.round((boxes[0].width / boxes[0].height) * 1000), Math.round((2000 / 3000) * 1000));
});

test("photoRatios gives no ratio for an empty list, a missing entry, a video or a size that is no size", () => {
  const photo = galleryItems([status()], SITE);
  const video = galleryItems([status({ id: "101", media_attachments: [{ type: "video", url: `${SITE}/storage/m/v.mp4`, preview_url: `${SITE}/storage/m/v.jpg` }] })], SITE);
  const key = "_v2/42/ab-cd/EfGh/name0123";
  assert.equal(photoRatios(photo, {}).size, 0);
  assert.equal(photoRatios(photo, { other: { width: 10, height: 10 } }).size, 0);
  assert.equal(photoRatios(video, { [video[0].original]: { width: 10, height: 10 } }).size, 0);
  assert.equal(photoRatios(photo, { [key]: { width: 0, height: 10 } }).size, 0);
  assert.equal(photoRatios(photo, { [key]: { width: 10, height: -1 } }).size, 0);
  assert.equal(photoRatios(photo, { [key]: { width: "10", height: 10 } }).size, 0);
  assert.equal(photoRatios(photo, null).size, 0);
  assert.equal(photoRatios(photo, [1, 2]).size, 0);
});

const siteFile = (name) => readFileSync(new URL(name, import.meta.url), "utf8");

/** The start tag of the element with the given id in the page. */
function elementTag(html, id) {
  const pattern = new RegExp(`<[a-z][a-z0-9-]*\\b[^>]*\\bid="${id}"[^>]*>`, "i");
  return html.match(pattern)?.[0] ?? "";
}

test("the gallery viewer is a modal dialog, so Tab stays inside it while it is open", () => {
  const html = siteFile("./index.html");
  const script = siteFile("./gallery.js");
  const viewer = elementTag(html, "viewer");
  assert.match(viewer, /^<dialog\b/i);
  assert.match(html, /<\/dialog>/);
  assert.match(script, /viewer\.showModal\(\)/);
  assert.match(script, /viewer\.close\(\)/);
  assert.equal(script.includes("viewer.hidden"), false);
});
