# Proposal: a page for GitLab and CI/CD

## Why
The card "CI/CD and developer platforms" of the front page has no room to explain how the work is done (#443). The pages `devsecops.html` and `kubernetes.html` show the form for a service page.

## What Changes
- `site/gitlab.html`: the problem, the approach, four examples, two public projects and the contact.
- `site/index.html`: the card "CI/CD and developer platforms" links the page.
- `site/sitemap.xml` holds the address of the page.
- The tests of the service pages read the new page, and the README names it.

## Capabilities

### Modified Capabilities
- `front-page`: the scenarios of a service page cover each service page.

## Impact
The folder `site/`, one test file, the README and the spec. This is the last of the three pages of #443.

## Feasibility
- `resume.yaml` supports each example: the GitLab server, runners and projects, the Terraform modules and the pipeline checks (Sony), and blue/green deployments with Bitbucket Pipelines (MJ Freeway).
- The READMEs of dan-petty/github-workflows and dan-petty/devtools name the shared workflows, the template and the image.

## Existing Tool Considered
A site generator was not necessary for one more page. The design base gives the components. The change deletes no internal code.
