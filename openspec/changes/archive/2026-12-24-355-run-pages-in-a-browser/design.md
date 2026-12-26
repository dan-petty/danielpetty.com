# Design

## Decisions

- **Start the Google Chrome of the runner image.** The job then downloads no browser and installs no system package. With `--browser-channel`, a browser that is missing is an error. Without the option, a missing Chromium skips the tests, so a developer of the service needs no browser.
- **Answer each request in the route handler of Playwright.** The app of the event stream runs in the process of the test and gives its real templates, its static files and its policy header. The handler gives the files of the gallery and the fixture data. A request with no answer is a fault that names the address.
- **Stop the wait for a page after 10 seconds.** A page with a broken script never shows its data. The test then fails with each error of the page. With the default wait of 30 seconds, 24 broken cases need 12 minutes, and the limit of the job is 10 minutes.
- **Use the faces of the front page.** `site/assets/design/fonts` holds the same faces that the pages load from Google Fonts, so the text has the width that a visitor sees.
- **Read a color through a canvas.** The canvas paints each layer over the layer below, so one method reads each color form, each alpha and the opacity. An opacity fades the text and also its ground. Each color of a gradient is a ground, because the spec of the event stream names the bands of a screen panel. The feed holes of a panel are no ground: they are at its edge, where no text is.
- **Sort the tests in `conftest.py`.** One sort puts each test that uses Playwright last, also in a run with no option.

## Rejected alternatives

- **`playwright install --with-deps chromium` in the job**, as the design in the issue proposes. It installs system packages and downloads a browser on each run, and the runner image holds Chrome already.
- **A local `http.server`**, as the design in the issue proposes. It needs a thread and a port, and a copy of the template context of the app. The route handler answers the same requests with less code, and it sees a request to another origin.
- **axe-core**, with `axe-playwright-python`. On the timeline with no data, its rule `color-contrast` gives the result `incomplete` with the reason `bgGradient` for the 4 texts of the screen panel. The spec of the event stream asks for the contrast on the bands of that panel.
- **`pytest-playwright-asyncio`.** It needs one event loop for the session, and the tests of the service use one loop for each test.
- **A path filter for the test.** A list of page files can miss a new file, and the job runs on each pull request already.
