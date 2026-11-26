# Design

## Decisions
- The rule is in the README beside the command. The command prints no rule, and a person reads the README at this step.
- The README names the admin page `/i/admin/users/edit/<user id>` as the way to correct a name. That page uses the code of Pixelfed for the user and its profile.
- The README warns against a delete of the account and points to #94: the account with the id 2 cannot use personal access keys.

## Rejected alternatives
- A wrapper script that checks the answers before it calls `user:create`: rejected. A person does this step one time for each installation, and the rule is upstream code (`app/Rules/ValidUsername.php`) that an update of the image can change. A copy of the rule in a script of this repository can then be wrong with no failing check.
- An account that the Job `pixelfed-setup` makes with a generated password: rejected for this item. It changes who holds the first password, and #93 asks for the document only.
