# Proposal: wording that leads with the service

## Why
The front page and the three service pages said "I" in most lines. A visitor who looks for a consultant expects the service and the result first. This change follows the services section (#442).

## What Changes
- `site/index.html`, `site/devsecops.html`, `site/kubernetes.html` and `site/gitlab.html`: each line names the service or the result, with no "I" and no "my".
- The headings are "Services", "Common challenges", "Approach", "Experience" and "Public projects".
- A test reads each page and finds no first person.

## Capabilities

### Modified Capabilities
- `front-page`: the name of the services section, and a rule for the wording of the pages.

## Impact
The text of four pages, one test file and the spec. The titles, descriptions and addresses stay the same.

## Feasibility
Each claim is the same as before, so `resume.yaml` still supports it.

## Existing Tool Considered
A prose linter was not necessary for one rule. The page tests already read each page. The change deletes no internal code.
