# Proposal: a page for DevSecOps and compliance

## Why
The front page has one card for each service, so there is no room to explain how a piece of work is done (#443). A search for a service has no page of this site that matches it.

## What Changes
- `site/devsecops.html`: the problem, the approach, four examples, two public projects and the contact.
- `site/index.html`: the card "DevSecOps and compliance" links the page.
- `site/sitemap.xml` holds the address of the page.
- `site/assets/site.css`: a list style for the page.
- The tests of the front page read the new page, and the README names it.

## Capabilities

### Modified Capabilities
- `front-page`: what a service page holds, and its search data.

## Impact
The folder `site/`, one test file, the README and the spec. This change adds the first service page. The pages for Kubernetes and for GitLab stay in #443.

## Feasibility
- `resume.yaml` supports each example: PCI standards and AWS WAF (CDS Global), PCI-compliant infrastructure with CloudFormation (Hawaiian Airlines), attribute-based access control and pipeline checks (Sony).
- The README and `SECURITY.md` of dan-petty/devops-cli name the scanners and the sandbox. The README of dan-petty/github-workflows names the workflows.
- `phosphor.css` has the steps, the cards and the link cards, so the page needs one new rule only.

## Existing Tool Considered
A site generator was not necessary for one more page. The design base gives the components. The change deletes no internal code.
