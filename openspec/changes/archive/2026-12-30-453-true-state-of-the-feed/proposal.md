# Proposal: show the true state of the feed on the public pages

## Why
The timeline always says "Realtime", also when it has no connection (#453). When its first load fails, it says "Loading" for ever. No page tells a visitor how to report a mistake. Two copies of the design base are old, and they do not have the status marks that the timeline needs.

## What Changes
- The timeline shows one of three marks: "Connecting", "Live", or "Not live" with the time of the last reading in UTC.
- A failed first load gives one sentence about the fault and one sentence about the next step.
- The footer of the front page, each service page, the gallery, the timeline and the page of a note has the link "Report a mistake". It opens an issue that names the page.
- The three copies of the design base hold the `phosphor.css` of devops-cli 0.456.5.
- `gallery.css` loses its rules for a category and a tool, because the menu item of the base has them now.

## Capabilities

### Modified Capabilities
- `event-stream-page`: the state of the connection, a failed first load and the report link.
- `gallery-page`: the report link.
- `front-page`: the report link.

## Impact
The templates, the script and the style sheet of the event stream, the gallery page, the three pages of `site/`, the tests and the README. The Content-Security-Policy of each page stays as it is. The change fits one pull request.

## Feasibility
- The HTML standard gives the events `open` and `error` of `EventSource`. A browser connects again by itself after a lost connection, and the event `open` then comes again. After an answer with an error status it stops, and its `readyState` is `CLOSED`. In Chromium with the real app, the mark went from "Live" to "Not live" when the app stopped, and to "Live" when it started again.
- `devops design export --check` of 0.456.5 named `phosphor.css` as the only file of the present copies that is different. It also names `fonts.css` and the folder `fonts/` as absent in the two copies of the server pages.
- A link to `https://github.com/<owner>/<repository>/issues/new?body=<text>` opens a new issue with this text ([GitHub Docs](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue)).

## Existing Tool Considered
`EventSource` of the browser and the status marks of the design base cover the need, so the change adds no library. It deletes the block and the word "Realtime" of the timeline, and three rules of `gallery.css`.
