## ADDED Requirements

### Requirement: The media backup leaves out lost+found
`PodConfig` `pixelfed-backup` SHALL give the container `k8up` the variable `RESTIC_EXCLUDE` with the value `/data/*/lost+found`, so restic leaves out the `lost+found` at the root of each claim and no other path.

#### Scenario: A media backup finishes with no error
- **WHEN** an agent reads the `backup finished` line of the first backup of namespace `danielpetty-com-pixelfed` after the sync
- **THEN** the line holds `"errors": 0`
