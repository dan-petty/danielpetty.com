# Proposal: #93

## Why
The README step "Admin Account Creation" gives the command `php artisan user:create` and no rule for its answers (#93). The command accepts each user name that is free. On 2026-11-26 a handle with the host as the user name gave an account whose profile page, Portfolio page, feed and post links returned 404.

## What Changes
- `README.md`, "Admin Account Creation": a table with the value for each question of the command, the rule of a user name, and the way to correct a wrong name.
- `README.md`, the local step "Create the Pixelfed Admin Account": a pointer to that table.
- The change is documentation only. It alters no behavior that a consumer observes, so it has no spec delta and `.openspec.yaml` sets `skip_specs: true`.
- The change fits one pull request.

## Capabilities
None. The change adds no capability and modifies none.

## Impact
A person who creates the account gets the rule beside the command. No code, manifest or workflow changes. The change deletes no internal code.

## Feasibility
The premise is confirmed against Pixelfed 0.15.2 in the image `ghcr.io/jippi/docker-pixelfed:v0.15.2-docker0-apache-8.4-bookworm`, and against the hosted instance:

- `app/Console/Commands/User/UserCreate.php` checks only that the user name is free.
- `app/Rules/ValidUsername.php` and `RegisterController` hold the rule of the registration page: 2 to 30 characters, letters and digits, at most one dash, period or underscore, and a letter or digit as the first and the last character.
- The account with a handle as its user name returned 404 for `/<username>`, `/i/portfolio/<username>` and `/users/<username>.atom`. After the rename to a valid name, the profile page and the feed returned 200.
- `AdminUserController::userEditSubmit` sets the user name of the user and of its profile. Thus the admin page corrects a name.

## Existing Tool Considered
Pixelfed covers the need in two places: its registration page has the rule, and its admin page corrects a name. The command `user:create` has no option that applies the rule, so the document carries it. The change builds nothing.
