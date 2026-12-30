# Proposal: #442

## Why
The front page shows a work history and projects, and it does not say what kind of work a client can ask for (#442). It also names a cloud and DevOps engineer, but not DevSecOps.

## What Changes
- `site/index.html`: a section "How I can help" with four cards, and its link in the menu.
- `site/index.html`: the title, the description, the preview tags and the first line name a DevSecOps engineer and cloud consultant.
- The tests of the front page read the new section and the three titles.

## Capabilities

### Modified Capabilities
- `front-page`: what the first section names, what the section of the services holds, and which titles agree.

## Impact
`site/index.html`, its spec and one test file. The style sheet, the policy and the preview image do not change. The change fits one pull request.

## Feasibility
- `resume.yaml` of dan-petty/resume supports each card: PCI standards and AWS WAF, Kubernetes workloads tuned from load test results, GitLab on EKS with access for teams and projects, and the move to Amazon Aurora with zero downtime.
- The new description has 155 characters, and the limit of the spec is 160.
- The design base wraps the items of the menu (`flex-wrap: wrap`), so a fifth item goes to the next line on a narrow screen.

## Existing Tool Considered
The design base has the card and the menu item, and `site.css` has the grid, so the change adds no style. It deletes no internal code.
