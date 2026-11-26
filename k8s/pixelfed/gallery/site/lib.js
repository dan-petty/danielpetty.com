// The logic of the gallery page that needs no browser. lib.test.js tests it with Node.

/**
 * The path of a URL of this site. Pixelfed gives absolute URLs. The page uses only the path, so each
 * request goes to the host of the page. The result is null for another host or for no URL.
 */
export function sitePath(url, base) {
  if (typeof url !== "string" || url === "") {
    return null;
  }
  let parsed;
  let site;
  try {
    site = new URL(base);
    parsed = new URL(url, site);
  } catch {
    return null;
  }
  const web = parsed.protocol === "https:" || parsed.protocol === "http:";
  return web && parsed.hostname === site.hostname ? parsed.pathname : null;
}

/**
 * The files that the tiler (../tiler/tile.php) writes for the photo at this path:
 * /storage/m/<path>/<name>.<ext> gets /storage/tiles/<path>/<name>.dzi and <name>_preview.jpg.
 */
export function mediaPaths(path) {
  const match = /^\/storage\/m\/(.+)\.[A-Za-z0-9]+$/.exec(path ?? "");
  if (match === null) {
    return null;
  }
  return { dzi: `/storage/tiles/${match[1]}.dzi`, preview: `/storage/tiles/${match[1]}_preview.jpg` };
}

/**
 * One gallery item for each photo and video of the public posts, in the order of the posts.
 * A post that occurs two times gives its items one time.
 */
export function galleryItems(statuses, base) {
  const items = [];
  const seen = new Set();
  for (const status of statuses) {
    if (status.visibility !== "public" || seen.has(status.id)) {
      continue;
    }
    seen.add(status.id);
    const caption = status.content_text ?? "";
    (status.media_attachments ?? []).forEach((media, index) => {
      const original = sitePath(media.url, base);
      if (original === null || (media.type !== "image" && media.type !== "video")) {
        return;
      }
      const thumbnail = sitePath(media.preview_url, base);
      const tiles = media.type === "image" ? mediaPaths(original) : null;
      items.push({
        id: `${status.id}-${index}`,
        kind: media.type === "video" ? "video" : "photo",
        original,
        dzi: tiles?.dzi ?? null,
        // A photo shows the preview of the tiler. A video shows the thumbnail of Pixelfed.
        preview: tiles?.preview ?? thumbnail ?? original,
        fallback: thumbnail ?? original,
        caption,
        alt: media.description || caption,
        tags: (status.tags ?? []).map((tag) => tag.name),
        post: sitePath(status.url, base),
        created: status.created_at ?? null,
      });
    });
  }
  return items;
}

/** Each tag with the number of items that have it. The most used tag comes first, then the name decides. */
export function tagCounts(items) {
  const counts = new Map();
  for (const item of items) {
    for (const tag of new Set(item.tags)) {
      counts.set(tag, (counts.get(tag) ?? 0) + 1);
    }
  }
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

/** The max_id for the next page: the lowest id of this page. An id is too large for a Number. */
export function nextMaxId(statuses) {
  let lowest = null;
  for (const status of statuses) {
    if (lowest === null || BigInt(status.id) < BigInt(lowest)) {
      lowest = String(status.id);
    }
  }
  return lowest;
}
