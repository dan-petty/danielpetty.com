## ADDED Requirements

### Requirement: The tenant ships no Role or RoleBinding
The render of `k8s/` SHALL hold no `Role` and no `RoleBinding`, because the AppProject of the tenant refuses them. The admin side SHALL grant the API access of the restore tests.

#### Scenario: The render holds a Role
- **WHEN** an agent runs `make k8s-policy` on a render that holds a `Role`
- **THEN** the policy fails and names the Role
