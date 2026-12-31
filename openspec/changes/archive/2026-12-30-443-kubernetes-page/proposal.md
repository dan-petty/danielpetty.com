# Proposal: a page for Kubernetes cost and scaling

## Why
The card "Kubernetes that costs less to run" of the front page has no room to explain how the work is done (#443). The page `devsecops.html` shows the form for a service page.

## What Changes
- `site/kubernetes.html`: the problem, the approach, four examples, two public projects and the contact.
- `site/index.html`: the card "Kubernetes that costs less to run" links the page.
- `site/sitemap.xml` holds the address of the page.
- The tests of the service pages read the new page, and the README names it.

## Capabilities

### Modified Capabilities
- `front-page`: the scenarios of a service page cover each service page.

## Impact
The folder `site/`, one test file, the README and the spec. The page for GitLab stays in #443.

## Feasibility
- `resume.yaml` supports each example: workloads tuned from load tests and the project template for Google Kubernetes Engine (Cognizant), the Terraform modules and GitLab on EKS (Sony).
- The README of dan-petty/infra names the cluster modules and the homelab. `docs/CLI_REFERENCE.md` of dan-petty/devops-cli names `k8s lint`, `k8s check-deprecated` and `k8s doctor`.

## Existing Tool Considered
A site generator was not necessary for one more page. The design base gives the components. The change deletes no internal code.
