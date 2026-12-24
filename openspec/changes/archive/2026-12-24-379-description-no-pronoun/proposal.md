# Proposal: #379

## Why
The description of the front page uses a pronoun for the owner that no source gives (#379). Search results and link previews show this text.

## What Changes
- `site/index.html`: the same text with no pronoun in `description`, `og:description` and `twitter:description`.

## Capabilities
- None. The requirement "A link preview shows the page" stays as it is.

## Impact
Only the text of three tags changes. The change fits one pull request.

## Feasibility
The new text has 139 characters, and the limit of the spec is 160.

## Existing Tool Considered
None is necessary for a change of text.
