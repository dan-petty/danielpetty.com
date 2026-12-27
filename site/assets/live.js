"use strict";

// Fill the section "Recent open source work" of index.html from the public feed. The section holds
// static text in the HTML, and the script hides it only when the feed gives one row or more.
// The event stream of this repository writes the feed: services/event-stream/src/main.py.

const FEED = "https://api.danielpetty.com/feed.json";
const TIME_LIMIT_MS = 6000;
const MAX_ROWS = 6;
const MAX_TEXT = 80;
const TYPES = ["pr-merged", "release"];
const DATE = new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeZone: "UTC" });

// The lengths are the limits of GitHub for an owner and for a repository.
const REPOSITORY = /^[\w.-]{1,39}\/[\w.-]{1,100}$/;

const isText = (value) => typeof value === "string";

/** The row of a feed item. The result is null for an item that the page does not show. */
function feedRow(item) {
  const { title, url, date_published: published, tags } = item ?? {};
  if (![title, url, published].every(isText) || !Array.isArray(tags) || !tags.every(isText)) {
    return null;
  }
  const repository = tags.find((tag) => REPOSITORY.test(tag));
  const link = URL.canParse(url) ? new URL(url) : null;
  const date = new Date(`${published.slice(0, 10)}T00:00:00Z`);
  // A release, or a merge with no known title, ends with the name of the repository, which has a
  // column of its own.
  const ending = [` in ${repository}`, ` for ${repository}`].find((end) => title.endsWith(end)) ?? "";
  const text = title.slice(0, title.length - ending.length).trim();
  const known = tags.some((tag) => TYPES.includes(tag)) && repository !== undefined;
  const github = link?.protocol === "https:" && link.host === "github.com";
  if (!known || !github || Number.isNaN(date.getTime()) || text === "") {
    return null;
  }
  return { repository, text, href: link.href, date: DATE.format(date) };
}

/** The newest row of each repository. The feed gives its newest item first. */
function recentRows(feed) {
  const rows = new Map();
  for (const row of feed.items.map(feedRow)) {
    if (row !== null && !rows.has(row.repository)) {
      rows.set(row.repository, row);
    }
  }
  return [...rows.values()].slice(0, MAX_ROWS);
}

/** Read the feed one time. An answer with no row to show is an error. */
async function readFeed() {
  const response = await fetch(FEED, { credentials: "omit", signal: AbortSignal.timeout(TIME_LIMIT_MS) });
  if (!response.ok) {
    throw new Error(`The feed answered HTTP ${response.status}.`);
  }
  const rows = recentRows(await response.json());
  if (rows.length === 0) {
    throw new Error("The feed has no item to show.");
  }
  return rows;
}

function tableRow({ repository, text, href, date }) {
  const link = document.createElement("a");
  link.href = href;
  link.textContent = text.length > MAX_TEXT ? `${text.slice(0, MAX_TEXT - 1)}…` : text;
  // On a phone, the name of a repository breaks after its owner.
  const [owner, name] = repository.split("/");
  const cells = [[`${owner}/`, document.createElement("wbr"), name], [link], [date]].map((content) => {
    const cell = document.createElement("td");
    cell.append(...content);
    return cell;
  });
  const row = document.createElement("tr");
  row.append(...cells);
  return row;
}

function showRows(rows) {
  document.getElementById("recent-rows").append(...rows.map(tableRow));
  document.getElementById("recent-date").textContent = rows[0].date;
  document.getElementById("recent-static").hidden = true;
  document.getElementById("recent-list").hidden = false;
  document.getElementById("recent-live").hidden = false;
}

function showUnavailable(error) {
  console.warn("The live list is not available.", error);
  document.getElementById("recent-unavailable").hidden = false;
}

readFeed().then(showRows).catch(showUnavailable);
