## MODIFIED Requirements

### Requirement: The gallery page loads the design base and uses its components
The gallery page SHALL load the six CSS files of the design base from its own folder, in their order, before `gallery.css`, and the font files from the folder `fonts/` beside them. It SHALL load no style sheet and no font from another origin. It SHALL mark the menu bar, the screen panel and the button with classes of the design base, and `gallery.js` SHALL give each category the class of a menu item.

#### Scenario: The links and the classes of the gallery page
- **WHEN** a test reads `k8s/pixelfed/gallery/site/index.html` and `k8s/pixelfed/gallery/site/gallery.js`
- **THEN** the page links `fonts.css`, `tokens-base.css`, `tokens-light.css`, `tokens-dark.css`, `tokens-dark-explicit.css` and `phosphor.css` in this order before `gallery.css`, and each file is in the folder
- **AND** each address in `fonts.css` is a font file of the folder
- **AND** the page has the classes `phosphor-menu`, `phosphor-screen` and `phosphor-button`, the script has the class `phosphor-menu__item`, and `phosphor.css` defines each `phosphor-` class that they use

#### Scenario: No request to another origin for a font
- **WHEN** a browser opens `/gallery/`, and no fixture answers a request to an origin of Google Fonts
- **THEN** the page loads with no error and with no such request

#### Scenario: The font files in the cluster
- **WHEN** an agent runs `kustomize build k8s/pixelfed`
- **THEN** the ConfigMap `pixelfed-gallery-fonts` holds each font file in `binaryData`, and the web container mounts it at `/var/www/public/gallery/fonts`
- **AND** the proof is the command, with no test that reads the manifest
