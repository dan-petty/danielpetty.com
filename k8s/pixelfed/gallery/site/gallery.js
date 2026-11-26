// The gallery page. It reads the public posts of one Pixelfed account and shows each photo in a viewer
// with deep zoom (OpenSeadragon) and each video in the player of the browser.

import { galleryItems, nextMaxId, tagCounts } from "./lib.js";

// The largest page that Pixelfed gives.
const PAGE_SIZE = 24;
const MAX_PAGES = 40;
// A photo with this aspect ratio or more opens at the full height of the window. The visitor pans along it.
const PANORAMA_RATIO = 2.5;
const ZOOM_STEP = 1.6;

const account = document.body.dataset.account;
const byId = (id) => document.getElementById(id);
const grid = byId("grid");
const statusLine = byId("status");
const viewer = byId("viewer");
const stage = byId("stage");

let items = [];
let shown = [];
let filter = null;
let current = -1;
let zoomer = null;
let opener = null;

async function getJson(path) {
  // No cookie goes with the request, so the owner gets the same list as a visitor.
  const response = await fetch(path, { headers: { Accept: "application/json" }, credentials: "omit" });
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

function renderGrid() {
  shown = filter === null ? items : items.filter((item) => item.tags.includes(filter));
  grid.replaceChildren(...shown.map(makeTile));
}

function renderTags() {
  const buttons = [["All", null], ...tagCounts(items).map(([tag]) => [`#${tag}`, tag])].map(([label, tag]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tag";
    button.textContent = label;
    button.setAttribute("aria-pressed", String(filter === tag));
    button.addEventListener("click", () => {
      filter = tag;
      renderTags();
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
  // With no tiles (a new photo, or a GIF), the viewer shows the full file.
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
  }
  closeStage();
  current = index;
  byId("caption").textContent = item.caption;
  setLink(byId("post"), item.post);
  setLink(byId("original"), item.original);
  for (const id of ["zoom-in", "zoom-out", "fit"]) {
    byId(id).hidden = item.kind !== "photo";
  }
  byId("previous").hidden = index === 0;
  byId("next").hidden = index === shown.length - 1;
  if (item.kind === "video") {
    showVideo(item);
  } else {
    showPhoto(item);
  }
  if (!keepHash) {
    history.replaceState(null, "", `#${item.id}`);
  }
  byId("close").focus();
}

function close() {
  if (viewer.hidden) {
    return;
  }
  if (document.fullscreenElement !== null) {
    document.exitFullscreen();
  }
  closeStage();
  viewer.hidden = true;
  current = -1;
  document.documentElement.style.overflow = "";
  history.replaceState(null, "", location.pathname + location.search);
  if (opener instanceof HTMLElement) {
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
  if (document.fullscreenElement === null) {
    viewer.requestFullscreen();
  } else {
    document.exitFullscreen();
  }
}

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
  byId("fullscreen").textContent = document.fullscreenElement === null ? "Fullscreen" : "Exit fullscreen";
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
    if (event.key === "Escape" && document.fullscreenElement !== null) {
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

async function load() {
  const profile = await getJson(`/api/v1/accounts/lookup?acct=${encodeURIComponent(account)}`);
  byId("profile").href = `/${encodeURIComponent(profile.username)}`;
  const statuses = [];
  let maxId = null;
  for (let page = 0; page < MAX_PAGES; page += 1) {
    const query = new URLSearchParams({ only_media: "true", limit: String(PAGE_SIZE) });
    if (maxId !== null) {
      query.set("max_id", maxId);
    }
    const batch = await getJson(`/api/pixelfed/v1/accounts/${encodeURIComponent(profile.id)}/statuses?${query}`);
    if (!Array.isArray(batch) || batch.length === 0) {
      break;
    }
    statuses.push(...batch);
    items = galleryItems(statuses, location.origin);
    renderTags();
    renderGrid();
    statusLine.hidden = items.length > 0;
    maxId = nextMaxId(batch);
  }
  if (items.length === 0) {
    statusLine.textContent = "There are no photos at this time.";
  }
  openFromHash();
}

load().catch((error) => {
  console.error(error);
  if (items.length === 0) {
    statusLine.hidden = false;
    statusLine.textContent = "The photos did not load. Open the profile on Pixelfed.";
  }
});
