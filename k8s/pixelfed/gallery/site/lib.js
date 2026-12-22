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
  // A browser reads a path that starts with // as the name of another host.
  if (!web || parsed.hostname !== site.hostname || parsed.pathname.startsWith("//")) {
    return null;
  }
  return parsed.pathname;
}

/** The account ids of the list that the tiler writes (accounts.json). An id has only digits. */
export function accountIds(list) {
  const ids = Array.isArray(list?.accounts) ? list.accounts : [];
  return ids.filter((id) => typeof id === "string" && /^[0-9]+$/.test(id));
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
 * A post that occurs two times gives its items one time. With a user name, only the posts of that
 * account give items.
 */
export function galleryItems(statuses, base, username = "") {
  const items = [];
  const seen = new Set();
  const only = username.toLowerCase();
  for (const status of statuses) {
    if (status.visibility !== "public" || seen.has(status.id)) {
      continue;
    }
    if (only !== "" && status.account?.username?.toLowerCase() !== only) {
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
      // The tiler makes no tiles of a GIF, and the page shows it as a plain image, so it can move.
      const animation = media.type === "image" && original.toLowerCase().endsWith(".gif");
      const kind = media.type === "video" ? "video" : animation ? "animation" : "photo";
      const tiles = kind === "photo" ? mediaPaths(original) : null;
      items.push({
        id: `${status.id}-${index}`,
        kind,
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

/**
 * The aspect ratio of each photo that the size list of the tiler holds (../tiler/tile.php): a Map from
 * the id of the item to its width divided by its height. The list is keyed by the path of the
 * descriptor with no folder and no extension. A video, a photo that the list does not hold and a size
 * that is not two positive whole numbers get no entry, so the tile keeps FIRST_RATIO until its
 * preview loads.
 */
export function photoRatios(items, sizes) {
  const ratios = new Map();
  if (sizes === null || typeof sizes !== "object" || Array.isArray(sizes)) {
    return ratios;
  }
  for (const item of items) {
    const match = /^\/storage\/tiles\/(.+)\.dzi$/.exec(item.dzi ?? "");
    const size = match === null ? undefined : sizes[match[1]];
    const width = size?.width;
    const height = size?.height;
    if (Number.isInteger(width) && Number.isInteger(height) && width > 0 && height > 0) {
      ratios.set(item.id, width / height);
    }
  }
  return ratios;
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

// The rows of the grid grow with the width of the window. A preview file is 480 px high, so most rows of the
// widest window show a preview at the size of its file or smaller. A row before a panorama can be higher.
const ROW = { least: 180, most: 380, base: 130, share: 0.08 };
const GAP = { least: 4, most: 12, share: 0.005 };

const within = (least, value, most) => Math.min(most, Math.max(least, Math.round(value)));

/**
 * The height that a row of the grid aims at and the space between two tiles, in pixels, for the width of
 * the window. A width that is not a number gives the row of a phone.
 */
export function rowSize(width) {
  const wide = Number.isFinite(width) && width > 0 ? width : 0;
  return {
    height: within(ROW.least, ROW.base + ROW.share * wide, ROW.most),
    gap: within(GAP.least, GAP.share * wide, GAP.most),
  };
}

// A tile has this aspect ratio before its preview loads: the ratio of a 3:2 photo.
export const FIRST_RATIO = 1.5;

const hundredths = (value) => Math.round(value * 100) / 100;

/**
 * The place and the size of each tile of the grid, in pixels. The tiles of a row have one height, keep their
 * aspect ratio and fill the width. A row ends at the height that is nearest to the aim: with one more tile the
 * row is lower than the aim, without it the row is higher, and the function compares the two heights as
 * factors of the aim. Thus a row does not become very high before a panorama, and a panorama does not make a
 * row very low. A panorama alone in a row shows in full. The last row fills the width when one more photo of
 * 3:2 would end the row before itself. If not, it has the height of the aim and starts at the left.
 */
export function justifiedRows(ratios, width, { height, gap }) {
  const boxes = [];
  let top = 0;
  const heightOf = (row) => (width - gap * (row.length - 1)) / row.reduce((sum, ratio) => sum + ratio, 0);
  const place = (row, rowHeight) => {
    let left = 0;
    for (const ratio of row) {
      boxes.push({ x: hundredths(left), y: hundredths(top), width: hundredths(ratio * rowHeight), height: hundredths(rowHeight) });
      left += ratio * rowHeight + gap;
    }
    top += rowHeight + gap;
  };
  let row = [];
  for (const value of ratios) {
    const ratio = Number.isFinite(value) && value > 0 ? value : FIRST_RATIO;
    const longer = [...row, ratio];
    const lower = heightOf(longer);
    if (lower >= height) {
      row = longer;
    } else if (row.length === 0 || heightOf(row) * lower >= height * height) {
      place(longer, lower);
      row = [];
    } else {
      place(row, heightOf(row));
      // The tile starts the next row. A panorama that is lower than the aim has that row for itself.
      row = heightOf([ratio]) >= height ? [ratio] : [];
      if (row.length === 0) {
        place([ratio], heightOf([ratio]));
      }
    }
  }
  if (row.length > 0) {
    const full = heightOf(row);
    const lower = heightOf([...row, FIRST_RATIO]);
    place(row, lower < height && full * lower < height * height ? full : height);
  }
  return { boxes, height: boxes.length === 0 ? 0 : hundredths(top - gap) };
}

/**
 * The distance in pixels that the page must scroll after the rows changed, so the first tile in view stays at
 * its place. `before` and `after` are the boxes of the same tiles. `top` is the top of the grid in the
 * window: it is below 0 when the visitor scrolled into the grid. A browser does this itself for content in
 * the flow of the page, but not for tiles that a script places.
 */
export function scrollShift(before, after, top) {
  if (!(top < 0)) {
    return 0;
  }
  const first = before.findIndex((box) => top + box.y + box.height > 0);
  return first === -1 || after[first] === undefined ? 0 : after[first].y - before[first].y;
}

/** True when an element is in fullscreen. A browser with no fullscreen API (an iPhone) gives false. */
export function inFullscreen(doc) {
  return Boolean(doc.fullscreenElement);
}

/** Leave the fullscreen, if an element is in fullscreen. */
export function leaveFullscreen(doc) {
  if (inFullscreen(doc) && typeof doc.exitFullscreen === "function") {
    doc.exitFullscreen();
  }
}

/**
 * Give the root element the dark form of the design base, and return the value that it had before.
 * The dark variables of the base match only the root element, so the viewer cannot ask for them
 * on its own element.
 */
export function darkTheme(root) {
  const before = root.getAttribute("data-theme");
  root.setAttribute("data-theme", "dark");
  return before;
}

/** Put back the value that darkTheme returned. A root that had no value gets none again. */
export function restoreTheme(root, before) {
  if (before === null) {
    root.removeAttribute("data-theme");
  } else {
    root.setAttribute("data-theme", before);
  }
}
