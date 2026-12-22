# Design

## Decisions

- **One copy of the base for each page set, at its own origin.** The gallery is a ConfigMap on the host of Pixelfed, and the event stream is an image on a different host with the policy `default-src 'self'`. Each page set thus serves its own copy. A test compares the two copies byte for byte.
- **The five files of the gallery are beside `index.html`.** A key of a ConfigMap holds no `/`. A folder needs one `items` entry for each file in `web-patch.yaml`, or a second ConfigMap and a second mount.
- **The page style sheets hold no literal.** The test refuses a length, a time and a color that is no variable of the base, a font value with no variable, a variable that the base does not declare, a variable of the style sheet itself, and an `@media` width that is no breakpoint of the base. This is the rule that `phosphor.css` follows.
- **One test module checks both page sets.** `services/event-stream/tests/test_design_base.py` reads the files of the gallery also. The test of the gallery page runs in Node with no package, and a second CSS check there is a second parser to keep.
- **A script gives the base class to a part that it builds.** `gallery.js` builds the category buttons, and `app.js` builds the cards and the notice of an empty stream. Each change is the text of a class name.
- **The viewer of the gallery has the screen color of the base.** The base has no color that is dark in both forms, and a page style sheet declares no color. The photo is on paper in the light form and on glass in the dark form.
- **The bar of the viewer is a menu bar of the base.** Its tools are menu items. The two zoom buttons show their keys `+` and `-` in the brackets of a hot key.
- **The event stream loads no web font.** #349 asks that the timeline page loads no font style sheet from another origin. The font variables name system faces after the Source faces. The policy then needs no other origin. The gallery has no such rule and loads Source Sans 3 and Source Code Pro from Google Fonts, as `docs/DESIGN.md` of dan-petty/devops-cli says for a web target.
- **The lamp of the stream does not pulse.** The base permits no animation that repeats without end.
- **The cards of the stream are a grid.** The base card is one item of a grid. The newest activity is first.

## Rejected alternatives

- **Load the base from another host.** The policy of the event stream blocks a style sheet from another origin, and the gallery gets a new dependency on a host.
- **Copy the values of the base into each page style sheet.** Two copies drift, and the pages then do not read the variables of the base.
- **A switch for the form in the page.** It puts a script and a stored choice into each page. The base follows `prefers-color-scheme`, and `openspec/specs/gallery-page/spec.md` records that the page follows the color setting of the visitor.
- **A browser test in CI.** The repository has no browser test tool, and its workflows install no browser. A Playwright job is a new tool to install and keep. The check of this change ran in the Chromium of the Playwright image with fixture data.
- **A black viewer in both forms.** It needs a literal color or a variable of the style sheet, which #349 refuses.
