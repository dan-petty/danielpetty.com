// Tests of site/assets/live.js, the script of the front page. Run: make test-front-page
// Each test runs the file as the browser does, with a small stand-in for the elements of the page.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const SCRIPT = readFileSync(new URL("../../../site/assets/live.js", import.meta.url), "utf8");
const FEED = "https://api.danielpetty.com/feed.json";

/** An element that holds text and children. It has no innerHTML, so a write to it changes no text. */
function element(tag) {
  return {
    tag,
    hidden: false,
    textContent: "",
    children: [],
    append(...nodes) {
      this.children.push(...nodes);
    },
  };
}

function item(repository, number, overrides = {}) {
  return {
    id: `github-${number}`,
    title: `Merged pull request #${number} in ${repository}`,
    url: `https://github.com/${repository}/pull/${number}`,
    date_published: "2026-12-24T00:00:00Z",
    tags: ["github", "code", repository, "pr-merged"],
    ...overrides,
  };
}

/** Run the script with this fetch, wait for its end, and return what the page shows. */
async function show(fetch) {
  const elements = Object.fromEntries(
    ["recent-static", "recent-list", "recent-rows", "recent-live", "recent-date", "recent-unavailable"].map((id) => [id, element(id)]),
  );
  for (const id of ["recent-list", "recent-live", "recent-unavailable"]) {
    elements[id].hidden = true;
  }
  const requests = [];
  const warnings = [];
  const document = { createElement: element, getElementById: (id) => elements[id] };
  const console = { warn: (...values) => warnings.push(values) };
  const page = {
    document,
    console,
    URL,
    AbortSignal: { timeout: (limit) => ({ limit }) },
    fetch: async (...request) => {
      requests.push(request);
      return fetch();
    },
  };
  vm.runInNewContext(SCRIPT, page);
  await new Promise((resolve) => setImmediate(resolve));
  const rows = elements["recent-rows"].children.map(({ children: [repository, latest, date] }) => [
    repository.children.map((part) => part.textContent ?? part).join(""),
    latest.children[0],
    date.children[0],
  ]);
  return { elements, rows, requests, warnings };
}

const feed = (...items) => () => ({ ok: true, status: 200, json: async () => ({ items }) });

function assertStaticText({ elements, rows, requests, warnings }) {
  assert.deepEqual(rows, []);
  assert.equal(elements["recent-static"].hidden, false);
  assert.equal(elements["recent-list"].hidden, true);
  assert.equal(elements["recent-live"].hidden, true);
  assert.equal(elements["recent-unavailable"].hidden, false);
  assert.equal(requests.length, 1, "the script sends no second request");
  assert.equal(warnings.length, 1);
}

test("the script sends one request with no cookie and a time limit of 6 s", async () => {
  const { requests } = await show(feed(item("dan-petty/infra", 1)));

  assert.equal(requests.length, 1);
  assert.equal(requests[0][0], FEED);
  assert.equal(requests[0][1].credentials, "omit");
  assert.deepEqual(requests[0][1].signal, { limit: 6000 });
});

test("good data replaces the static text", async () => {
  const { elements, rows, warnings } = await show(feed(item("dan-petty/infra", 7)));
  const [repository, link, date] = rows[0];

  assert.equal(repository, "dan-petty/infra");
  assert.equal(link.tag, "a");
  assert.equal(link.textContent, "Merged pull request #7");
  assert.equal(link.href, "https://github.com/dan-petty/infra/pull/7");
  assert.equal(date, "Dec 24, 2026");
  assert.equal(elements["recent-static"].hidden, true);
  assert.equal(elements["recent-list"].hidden, false);
  assert.equal(elements["recent-live"].hidden, false);
  assert.equal(elements["recent-date"].textContent, "Dec 24, 2026");
  assert.equal(elements["recent-unavailable"].hidden, true);
  assert.deepEqual(warnings, []);
});

test("the name of the repository goes only from the end of a title", async () => {
  const texts = {
    "fix: a bug in dan-petty/infra parser": "fix: a bug in dan-petty/infra parser",
    "fix: a bug in dan-petty/infra-tools": "fix: a bug in dan-petty/infra-tools",
    "Released v1.2.3 for dan-petty/infra": "Released v1.2.3",
  };
  for (const [title, text] of Object.entries(texts)) {
    const { rows } = await show(feed(item("dan-petty/infra", 7, { title })));
    assert.equal(rows[0][1].textContent, text);
  }
});

test("each repository has one row, its newest, and the table has 6 rows at most", async () => {
  const names = ["a", "b", "a", "c", "d", "e", "f", "g"];
  const { rows } = await show(feed(...names.map((name, index) => item(`dan-petty/${name}`, 100 - index))));

  assert.deepEqual(rows.map(([repository]) => repository), ["a", "b", "c", "d", "e", "f"].map((name) => `dan-petty/${name}`));
  assert.equal(rows[0][1].textContent, "Merged pull request #100");
});

test("the type of an event comes from the tags and not from the title", async () => {
  const release = item("dan-petty/infra", 1, {
    title: "Released v0.45.0 for dan-petty/infra",
    url: "https://github.com/dan-petty/infra/releases/tag/v0.45.0",
    tags: ["github", "code", "dan-petty/infra", "release"],
  });
  const push = item("dan-petty/devops-cli", 2, { tags: ["github", "code", "dan-petty/devops-cli", "push"] });
  const { rows } = await show(feed(push, release));

  assert.equal(rows.length, 1);
  assert.equal(rows[0][1].textContent, "Released v0.45.0");
});

const MALFORMED = {
  "no item": null,
  "no title": item("dan-petty/x", 1, { title: undefined }),
  "a title with no text": item("dan-petty/x", 1, { title: " in dan-petty/x" }),
  "no tags": item("dan-petty/x", 1, { tags: undefined }),
  "a tag that is not text": item("dan-petty/x", 1, { tags: [["dan-petty/x"], "pr-merged"] }),
  "a repository name that is too long": item(`dan-petty/${"x".repeat(101)}`, 1),
  "no repository tag": item("dan-petty/x", 1, { tags: ["github", "code", "pr-merged"] }),
  "a date that is not a date": item("dan-petty/x", 1, { date_published: "yesterday" }),
  "a date that is a number": item("dan-petty/x", 1, { date_published: 20261224 }),
  "no address": item("dan-petty/x", 1, { url: undefined }),
  "a relative address": item("dan-petty/x", 1, { url: "/dan-petty/x/pull/1" }),
  "another host": item("dan-petty/x", 1, { url: "https://github.com.example.com/dan-petty/x/pull/1" }),
  "another host after a user name": item("dan-petty/x", 1, { url: "https://github.com@example.com/dan-petty/x" }),
  "another port": item("dan-petty/x", 1, { url: "https://github.com:8443/dan-petty/x/pull/1" }),
  "no TLS": item("dan-petty/x", 1, { url: "http://github.com/dan-petty/x/pull/1" }),
  "a script address": item("dan-petty/x", 1, { url: "javascript:alert(1)//github.com/" }),
};

for (const [name, malformed] of Object.entries(MALFORMED)) {
  test(`an item with ${name} gives no row, and the next item gives one`, async () => {
    const { rows } = await show(feed(malformed, item("dan-petty/infra", 2)));

    assert.deepEqual(rows.map(([repository]) => repository), ["dan-petty/infra"]);
  });
}

test("markup of the feed stays text, and a long text is cut", async () => {
  const { rows } = await show(feed(item("dan-petty/infra", 1, { title: `<img src=x onerror=alert(1)>${"x".repeat(500)}` })));
  const { textContent, children } = rows[0][1];

  assert.ok(textContent.startsWith("<img src=x onerror=alert(1)>"));
  assert.equal(textContent.length, 80);
  assert.ok(textContent.endsWith("…"));
  assert.deepEqual(children, []);
});

const FAILURES = {
  "HTTP 503": () => ({ ok: false, status: 503, json: async () => ({ items: [item("dan-petty/infra", 1)] }) }),
  "no answer in the time limit": () => Promise.reject(new DOMException("The operation timed out.", "TimeoutError")),
  "an unknown host": () => Promise.reject(new TypeError("Failed to fetch")),
  "invalid JSON": () => ({ ok: true, status: 200, json: async () => JSON.parse("<html>") }),
  "an empty list": feed(),
  "a list with no valid item": feed(MALFORMED["another host"]),
  "no list": () => ({ ok: true, status: 200, json: async () => ({ items: "none" }) }),
  "JSON that is not an object": () => ({ ok: true, status: 200, json: async () => null }),
};

for (const [name, answer] of Object.entries(FAILURES)) {
  test(`${name}: the static text stays and the mark shows`, async () => {
    assertStaticText(await show(answer));
  });
}
