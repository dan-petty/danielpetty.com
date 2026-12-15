# Proposal: Publish Vue/Hummingbird GitHub Pages site

## Why
Publish `dan-petty/danielpetty.com` documentation to GitHub Pages using the shared Vue 3, Hummingbird, and OpenUI design standard (#289).

## What Changes
- Add `.github/workflows/pages.yml` (`skip_specs: true`: CI workflow only; alters no product specification).

This change fits one pull request.

## Feasibility
Confirmed offline with `devops docs site build --renderer vue --strict`, `actionlint`, and `zizmor --offline`.

## Existing Tool Considered
Uses `dan-petty/github-workflows` `pages.yml` (v0.21.0) and `devops docs site build --renderer vue`. No internal code is deleted.
