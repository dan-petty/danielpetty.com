# Design

## Decisions

- **One HTML file with no script.** The page is complete when a server of the homelab does not answer.
- **Relative links to the files of the site.** They work on the project address and on the domain.
- **The full Content-Security-Policy in a `meta` element.** GitHub Pages sets no response header for a repository. The policy has `default-src 'none'`, so a new origin needs a visible change of the policy.
- **The fonts of the design base.** `fonts.css` loads the font files from the same origin.
- **The page does not name the present client.** It links the resume, which has the details.
- **The checks are tests of the event stream suite.** The suite already has the CSS parser and the rules for the design base, and each pull request runs it.
- **A hand edit of `pages.yml`.** The template owns the file and has no question for the folder. dan-petty/github-workflows#319 asks for the question, and a comment in the file names it.

## Rejected alternatives

- Load the faces from Google Fonts, as the gallery does: rejected, because the page then sends each visitor to another origin.
- Compare the design base of the page with the copies of the gallery and the event stream: rejected, because those copies are of an older export with no `fonts.css`. `devops design export --check` compares the copy with its source.
- Root-relative links in `404.html`: rejected, because they fail on the project address. An address with two or more levels shows plain text, which the README states.
- Wait for the question of the template: rejected, because the page does not depend on it.
