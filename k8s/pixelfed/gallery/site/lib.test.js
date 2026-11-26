// Tests of lib.js. Run: node --test k8s/pixelfed/gallery/site/
import assert from "node:assert/strict";
import { test } from "node:test";

import { galleryItems, mediaPaths, nextMaxId, sitePath, tagCounts } from "./lib.js";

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

test("tagCounts counts each tag one time for each item and puts the most used first", () => {
  const items = [{ tags: ["wildlife", "bird"] }, { tags: ["panorama"] }, { tags: ["wildlife"] }];
  assert.deepEqual(tagCounts(items), [["wildlife", 2], ["bird", 1], ["panorama", 1]]);
});

test("nextMaxId gives the lowest id of a page as text, also for an id above 2^53", () => {
  assert.equal(nextMaxId([{ id: "1031573826559471622" }, { id: "1031573635150594050" }, { id: "1031573698489733124" }]), "1031573635150594050");
  assert.equal(nextMaxId([]), null);
});
