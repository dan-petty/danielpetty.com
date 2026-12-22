# event-stream-page Specification

## Purpose

The look of the pages that the event stream serves to a visitor: the timeline page `/` and the page of a note `/notes/<id>`. It covers where their styles come from, their colors in a light and a dark form, and what a visitor sees in a narrow window and in a wide window.

## Requirements

### Requirement: The event stream style sheet reads the variables of the design base
The style sheet `style.css` SHALL take each color, font, length and time from a variable of the design base. It SHALL declare no variable, and it SHALL give no rule to a `phosphor-` class.

#### Scenario: No literal value in the event stream style sheet
- **WHEN** a test parses `services/event-stream/src/static/style.css`
- **THEN** each color, font, length and time is a variable that the token files of the design base declare
- **AND** the style sheet declares no variable, and no selector names a `phosphor-` class

### Requirement: The event stream pages load the design base and use its components
The timeline page and the note page SHALL load the five files of the design base from `/static/design/`, in their order, before `style.css`. They SHALL load no style sheet from another origin, and the Content-Security-Policy SHALL name no other origin. The pages SHALL mark the menu bar, the section rule, the screen panel and the buttons with classes of the design base, and `app.js` SHALL give each activity the class of a card.

#### Scenario: The links and the classes of the event stream pages
- **WHEN** a test reads `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html` and `services/event-stream/src/static/app.js`
- **THEN** each page links `tokens-base.css`, `tokens-light.css`, `tokens-dark.css`, `tokens-dark-explicit.css` and `phosphor.css` of `/static/design/` in this order before `/static/style.css`, and no style sheet from another origin
- **AND** the timeline page has the classes `phosphor-menu`, `phosphor-rule`, `phosphor-screen` and `phosphor-button-88x31`, the note page has `phosphor-screen` and `phosphor-button`, the script has `phosphor-card`, and `phosphor.css` defines each `phosphor-` class that they use

#### Scenario: The policy names no other origin
- **WHEN** a test reads the Content-Security-Policy of the app
- **THEN** each source of each directive is `'self'` or `'none'`

#### Scenario: Both page sets hold one version of the design base
- **WHEN** a test compares each of the five files of `services/event-stream/src/static/design/` with the file of the same name in `k8s/pixelfed/gallery/site/`
- **THEN** the two files are equal

### Requirement: Text contrast on the event stream pages
Each text color of the timeline page and of the note page SHALL have a contrast of 4.5:1 or more on its ground, in the light form and in the dark form. The pages SHALL follow the color setting of the visitor.

#### Scenario: The contrast of each text pair in a browser
- **WHEN** a browser with the light color setting, and then with the dark color setting, opens the timeline page and the page of a note
- **THEN** each text color has a contrast of 4.5:1 or more on its ground, also on a band of a screen panel
- **AND** the proof is a check in a browser, with no test that reads a value of the style sheet

### Requirement: No sideways scroll on the event stream pages
The timeline page and the note page SHALL have no horizontal scroll at a window width of 400 px and of 1280 px, in the light form and in the dark form.

#### Scenario: The width of the event stream pages in a browser
- **WHEN** a browser opens the timeline page and the page of a note at a width of 400 px and of 1280 px, with the light color setting and with the dark color setting
- **THEN** the scroll width of the document is not more than the width of the window
- **AND** the proof is a check in a browser
