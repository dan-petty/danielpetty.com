// The gallery page. It reads the public posts of the accounts of this Pixelfed and shows each photo in
// a viewer with deep zoom (OpenSeadragon) and each video in the player of the browser.

import { accountIds, galleryItems, inFullscreen, leaveFullscreen, nextMaxId, sitePath, tagCounts } from "./lib.js";

// The tiler writes this list of the accounts that have files (../tiler/tile.php).
const ACCOUNTS = "/storage/tiles/accounts.json";
// The largest page that Pixelfed gives, and the number of pages that the page reads for one account.
const PAGE_SIZE = 24;
const MAX_PAGES = 40;
// A photo with this aspect ratio or more opens at the full height of the window. The visitor pans along it.
const PANORAMA_RATIO = 2.5;
const ZOOM_STEP = 1.6;

// With a user name in data-account, the page shows only the posts of that account.
const onlyAccount = document.body.dataset.account ?? "";
const byId = (id) => document.getElementById(id);
const grid = byId("grid");
const statusLine = byId("status");
const viewer = byId("viewer");
const stage = byId("stage");

const statuses = [];
let items = [];
let shown = [];
let filter = null;
let tagNames = "";
let current = -1;
let zoomer = null;
let opener = null;

async function getJson(path, options = {}) {
  // No cookie goes with the request, so the owner gets the same list as a visitor.
  const response = await fetch(path, { headers: { Accept: "application/json" }, credentials: "omit", ...options });
  if (!response.ok) {
    throw new Error(`${path} gave HTTP ${response.status}`);
  }
  return response.json();
}

function makeTile(item) {
  const tile = document.createElement("a");
  tile.className = `tile ${item.kind}`;
  tile.href = `#${item.id}`;
  const image = document.createElement("img");
  image.loading = "lazy";
  image.decoding = "async";
  image.alt = item.alt;
  // Before the tiler has run for a new photo, its preview does not exist. Then the thumbnail of Pixelfed shows.
  image.addEventListener("error", () => {
    if (image.dataset.fallback !== "used") {
      image.dataset.fallback = "used";
      image.src = item.fallback;
    }
  });
  image.src = item.preview;
  tile.append(image);
  return tile;
}

const matches = (item) => filter === null || item.tags.includes(filter);

function updateSteps() {
  byId("previous").hidden = current <= 0;
  byId("next").hidden = current === -1 || current >= shown.length - 1;
}

/** Show the items again from the start. Only a change of the filter needs this. */
function renderGrid() {
  shown = items.filter(matches);
  grid.replaceChildren(...shown.map(makeTile));
}

/** Add the items of a new page of posts. The tiles that are there stay, with their focus. */
function addItems(added) {
  const visible = added.filter(matches);
  shown.push(...visible);
  grid.append(...visible.map(makeTile));
  updateSteps();
}

function renderTags() {
  const tags = tagCounts(items).map(([tag]) => tag);
  if (tags.join(" ") === tagNames) {
    return;
  }
  tagNames = tags.join(" ");
  const buttons = [["All", null], ...tags.map((tag) => [`#${tag}`, tag])].map(([label, tag]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tag";
    button.textContent = label;
    button.setAttribute("aria-pressed", String(filter === tag));
    button.addEventListener("click", () => {
      filter = tag;
      for (const other of byId("tags").children) {
        other.setAttribute("aria-pressed", String(other === button));
      }
      renderGrid();
    });
    return button;
  });
  byId("tags").replaceChildren(...buttons);
}

function closeStage() {
  if (zoomer !== null) {
    zoomer.destroy();
    zoomer = null;
  }
  // A video that leaves the page continues to load its file. An empty source stops the load.
  for (const video of stage.querySelectorAll("video")) {
    video.pause();
    video.removeAttribute("src");
    video.load();
  }
  stage.replaceChildren();
}

function showPhoto(item) {
  zoomer = OpenSeadragon({
    element: stage,
    tileSources: item.dzi ?? { type: "image", url: item.original },
    showNavigationControl: false,
    visibilityRatio: 1,
    constrainDuringPan: true,
    maxZoomPixelRatio: 2,
    animationTime: 0.5,
    gestureSettingsMouse: { clickToZoom: false, dblClickToZoom: true },
  });
  const thisZoomer = zoomer;
  let triedFile = false;
  // With no tiles (a new photo), the viewer shows the full file.
  thisZoomer.addHandler("open-failed", () => {
    if (!triedFile) {
      triedFile = true;
      thisZoomer.open({ type: "image", url: item.original });
    }
  });
  thisZoomer.addHandler("open", () => {
    const size = thisZoomer.world.getItemAt(0).getContentSize();
    if (size.x / size.y >= PANORAMA_RATIO) {
      thisZoomer.viewport.fitVertically(true);
    }
  });
}

function showVideo(item) {
  const video = document.createElement("video");
  video.controls = true;
  video.autoplay = true;
  video.loop = true;
  video.playsInline = true;
  video.poster = item.preview;
  video.src = item.original;
  stage.append(video);
}

/** A GIF shows in an image element, so it can move. */
function showAnimation(item) {
  const image = document.createElement("img");
  image.alt = item.alt;
  image.src = item.original;
  stage.append(image);
}

function setLink(link, path) {
  link.hidden = path === null;
  if (path !== null) {
    link.href = path;
  }
}

function open(index, { keepHash = false } = {}) {
  const item = shown[index];
  if (item === undefined) {
    return;
  }
  if (viewer.hidden) {
    opener = document.activeElement;
    viewer.hidden = false;
    document.documentElement.style.overflow = "hidden";
    byId("close").focus();
  }
  closeStage();
  current = index;
  byId("caption").textContent = item.caption;
  setLink(byId("post"), item.post);
  setLink(byId("original"), item.original);
  for (const id of ["zoom-in", "zoom-out", "fit"]) {
    byId(id).hidden = item.kind !== "photo";
  }
  updateSteps();
  if (item.kind === "video") {
    showVideo(item);
  } else if (item.kind === "animation") {
    showAnimation(item);
  } else {
    showPhoto(item);
  }
  if (!keepHash) {
    history.replaceState(null, "", `#${item.id}`);
  }
}

function close() {
  if (viewer.hidden) {
    return;
  }
  leaveFullscreen(document);
  closeStage();
  viewer.hidden = true;
  current = -1;
  document.documentElement.style.overflow = "";
  history.replaceState(null, "", location.pathname + location.search);
  if (opener instanceof HTMLElement && opener.isConnected) {
    opener.focus();
  }
}

function step(offset) {
  if (current !== -1) {
    open(current + offset);
  }
}

function zoom(factor) {
  if (zoomer !== null) {
    zoomer.viewport.zoomBy(factor);
    zoomer.viewport.applyConstraints();
  }
}

function toggleFullscreen() {
  if (inFullscreen(document)) {
    leaveFullscreen(document);
  } else if (typeof viewer.requestFullscreen === "function") {
    viewer.requestFullscreen();
  }
}

/** Open the item of the link, when the viewer is closed and the item is in the list. */
function openFromHash() {
  const index = shown.findIndex((item) => `#${item.id}` === location.hash);
  if (index !== -1 && index !== current) {
    open(index, { keepHash: true });
  }
}

grid.addEventListener("click", (event) => {
  const tile = event.target.closest(".tile");
  if (tile !== null) {
    event.preventDefault();
    open([...grid.children].indexOf(tile));
  }
});
byId("close").addEventListener("click", close);
byId("previous").addEventListener("click", () => step(-1));
byId("next").addEventListener("click", () => step(1));
byId("zoom-in").addEventListener("click", () => zoom(ZOOM_STEP));
byId("zoom-out").addEventListener("click", () => zoom(1 / ZOOM_STEP));
byId("fit").addEventListener("click", () => zoomer?.viewport.goHome());
byId("fullscreen").addEventListener("click", toggleFullscreen);
// An iPhone has no fullscreen for an element. There, the player of the browser has its own control.
byId("fullscreen").hidden = !document.fullscreenEnabled;
document.addEventListener("fullscreenchange", () => {
  byId("fullscreen").textContent = inFullscreen(document) ? "Exit fullscreen" : "Fullscreen";
});
window.addEventListener("hashchange", openFromHash);

// The keys work in the full viewer. The capture phase gets a key before OpenSeadragon, which pans with the arrows.
document.addEventListener(
  "keydown",
  (event) => {
    if (viewer.hidden || event.altKey || event.ctrlKey || event.metaKey) {
      return;
    }
    const actions = {
      Escape: close,
      ArrowLeft: () => step(-1),
      ArrowRight: () => step(1),
      "+": () => zoom(ZOOM_STEP),
      "=": () => zoom(ZOOM_STEP),
      "-": () => zoom(1 / ZOOM_STEP),
      0: () => zoomer?.viewport.goHome(),
      f: toggleFullscreen,
    };
    // Escape in fullscreen leaves the fullscreen first. The browser does that itself.
    if (event.key === "Escape" && inFullscreen(document)) {
      return;
    }
    const action = actions[event.key];
    if (action !== undefined) {
      event.preventDefault();
      event.stopPropagation();
      action();
    }
  },
  true,
);

/** Read the posts of one account, page after page, and show each page when it comes. */
async function loadAccount(id) {
  let maxId = null;
  for (let page = 0; page < MAX_PAGES; page += 1) {
    const query = new URLSearchParams({ only_media: "true", limit: String(PAGE_SIZE) });
    if (maxId !== null) {
      query.set("max_id", maxId);
    }
    const batch = await getJson(`/api/pixelfed/v1/accounts/${id}/statuses?${query}`);
    if (!Array.isArray(batch) || batch.length === 0) {
      return;
    }
    statuses.push(...batch);
    const known = items.length;
    items = galleryItems(statuses, location.origin, onlyAccount);
    addItems(items.slice(known));
    renderTags();
    statusLine.hidden = items.length > 0;
    if (byId("profile").hidden) {
      setLink(byId("profile"), sitePath(batch[0].account?.url, location.origin));
    }
    openFromHash();
    maxId = nextMaxId(batch);
  }
}

async function load() {
  // The list changes when a new account uploads its first file, so the browser must ask for it each time.
  const response = await fetch(ACCOUNTS, { cache: "no-cache", credentials: "omit" });
  const ids = response.ok ? accountIds(await response.json()) : [];
  let failed = false;
  for (const id of ids) {
    try {
      await loadAccount(id);
    } catch (error) {
      console.error(error);
      failed = true;
    }
  }
  if (failed) {
    statusLine.hidden = false;
    statusLine.textContent = items.length > 0 ? "Some photos did not load." : "The photos did not load.";
  } else if (items.length === 0) {
    statusLine.textContent = "There are no photos at this time.";
  }
}

load().catch((error) => {
  console.error(error);
  statusLine.hidden = false;
  statusLine.textContent = "The photos did not load.";
});
