# Design

## Decisions

- **Remove the top-level value, and set no rule in this repository.** The preset `renovate/base` of dan-petty/infra owns the choice of the managers that pin a digest. A second rule here would split that choice between two files.

## Rejected alternatives

- **Add `pinDigests: false` for `copier` and `pre-commit`.** It adds a rule to hold back what the preset already leaves out, and it keeps a setting that the preset makes redundant.
- **Keep the pin of the copier `_commit` and test that copier accepts it.** The copier template is a tag of `dan-petty/github-workflows`, and a tag is already an exact version. A digest adds nothing a tag does not give.
