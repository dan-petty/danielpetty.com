# Design

## Decisions

- **The template owns each file that it renders, except five.** A change of a template file goes through an answer or through the template, so the next `copier update` has nothing to merge.
- **The answers hold the scopes and their descriptions.** `scope_descriptions` holds each description that differs from the template default, so each scope label keeps its text.

## Rejected alternatives

- **Resolve the conflicts in the Renovate copier pull request.** The hand edits stay, so the next copier update conflicts again (dan-petty/infra#225).
- **Keep the colors of the scope labels.** The template gives each label family one color (gray `DCDCD6`, as in devops-cli) and has no answer for a color.
