## ADDED Requirements

### Requirement: The gallery style sheet reads the variables of the design base
The style sheet `gallery.css` SHALL take each color, font, length and time from a variable of the design base. It SHALL declare no variable, and it SHALL give no rule to a `phosphor-` class.

#### Scenario: No literal value in the gallery style sheet
- **WHEN** a test parses `k8s/pixelfed/gallery/site/gallery.css`
- **THEN** each color, font, length and time is a variable that the token files of the design base declare
- **AND** the style sheet declares no variable, and no selector names a `phosphor-` class

### Requirement: The gallery page loads the design base and uses its components
The gallery page SHALL load the five files of the design base from its own folder, in their order, before `gallery.css`. It SHALL mark the menu bar, the screen panel and the button with classes of the design base, and `gallery.js` SHALL give each category the class of a menu item.

#### Scenario: The links and the classes of the gallery page
- **WHEN** a test reads `k8s/pixelfed/gallery/site/index.html` and `k8s/pixelfed/gallery/site/gallery.js`
- **THEN** the page links `tokens-base.css`, `tokens-light.css`, `tokens-dark.css`, `tokens-dark-explicit.css` and `phosphor.css` in this order before `gallery.css`, and each file is in the folder
- **AND** the page has the classes `phosphor-menu`, `phosphor-screen` and `phosphor-button`, the script has the class `phosphor-menu__item`, and `phosphor.css` defines each `phosphor-` class that they use

### Requirement: The look of the design base in two forms
The page SHALL have the look of the design base in a light form and a dark form, and it SHALL follow the color setting of the visitor. Text SHALL have a contrast of 4.5:1 or more on its ground. The viewer SHALL show a photo on the screen color of the dark form of the design base, also when the page has the light form. When the viewer closes, the page SHALL have again the form that it had before.

#### Scenario: The two forms in a browser
- **WHEN** a browser with the light color setting, and then with the dark color setting, opens `/gallery/`
- **THEN** the ground of the page is the background color of the design base: `#ffffff` with the light setting and `#151514` with the dark setting
- **AND** each text color has a contrast of 4.5:1 or more on its ground
- **AND** the proof is a check in a browser, with no test that reads a value of the style sheet

#### Scenario: The viewer on a page in the light form
- **WHEN** a browser with the light color setting opens a photo in the viewer
- **THEN** the ground of the viewer is the screen color of the dark form of the design base
- **AND** the caption and each control of the viewer have a contrast of 4.5:1 or more on their ground
- **AND** when the visitor closes the viewer, the root element has the value of `data-theme` that it had before, or no value if it had none
- **AND** the proof of the last point is a test of `darkTheme` and `restoreTheme` in `lib.test.js`

### Requirement: No sideways scroll on the gallery page
The gallery page SHALL have no horizontal scroll at a window width of 400 px and of 1280 px, in the light form and in the dark form.

#### Scenario: The width of the gallery page in a browser
- **WHEN** a browser opens `/gallery/` at a width of 400 px and of 1280 px, with the light color setting and with the dark color setting
- **THEN** the scroll width of the document is not more than the width of the window
- **AND** the proof is a check in a browser

## REMOVED Requirements

### Requirement: The colors of the desert southwest in two forms
**Reason**: The page takes its colors from the design base (#349). The requirement "The look of the design base in two forms" replaces it.
**Migration**: None. The page keeps a light form and a dark form and follows the color setting of the visitor. The viewer has the screen color of the dark form of the design base in place of black.
