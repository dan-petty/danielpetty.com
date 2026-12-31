# Design

## Decisions

- **The template holds the three marks, and the script shows one.** The shapes and the words stay in the HTML, so the script makes no SVG. A live region that is in the page from the start tells a screen reader each change.
- **The last reading is the last answer that the page got.** It is the list, an open connection or an event. A computer that slept finds the lost connection late. The time of the event `error` is then too new.
- **"Not live" has the shape and the color of a warning.** The activities on the page stay correct, and only new ones are missing.
- **The shape of "Live" blinks three times.** The design base permits no animation that repeats for ever. With `prefers-reduced-motion`, it does not move.
- **A failed first load hides only the loading notice.** An activity that the stream gave before stays on the page.
- **The page opens a new stream after an answer with an error status.** The browser then closes the `EventSource` for ever, and a deployment with one replica gives such an answer. After a lost connection, the browser connects again by itself.
- **The report link of the gallery, the timeline and a note gives the name and the path of the page, and no host.** The real host is private, and an issue of this repository is public. The path is sufficient, because each of these pages has one installation. The link is static text, so no script and no request can change it. Its `rel="noreferrer"` keeps the host out of the request to GitHub.
- **The 404 page has no report link.** Its address is the text that a visitor entered.

## Rejected alternatives

- A new `EventSource` after each error: rejected, because the browser connects again by itself after a lost connection.
- The font files of the export in the gallery and in the event stream: rejected here, because these pages load the faces from Google Fonts, and the policy names these two origins. A key of a ConfigMap has no folder, so the gallery needs a new volume for the font files. Thus `devops design export --check` names the font files as absent for the two copies.
- The full address in the report link of the server pages: rejected, because a report then puts the private host into a public issue. In Firefox, the address of a script also holds the user name and the password that a visitor typed.
