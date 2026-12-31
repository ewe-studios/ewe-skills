# Share Python code across services

Use [Python Monorepo Structure](SKILL.md) when several services live in one repository.
A workspace groups packages so that development tools can manage their dependencies together.

## What to provide

List the services, their package files and the code or data they need to share.
Explain which service owns each business decision.

## Example request

> Billing and reporting both format account numbers. Share the formatter and keep customer lookup inside the customer service.

## What to expect

1. The agent maps imports and checks workspace membership.
2. It moves reusable formatting into the shared library and updates both consumers.
3. It keeps customer lookup behind the customer service's remote procedure call.
4. It checks each affected package and reports dependency changes.

This skill assumes a workspace root that groups packages and a shared library called `ca-lib`.
Its service examples prohibit direct imports from another service's implementation.
Confirm the equivalent package names before applying those examples elsewhere.

See [workspace configuration](examples/workspace-configuration.md) and [service dependencies](examples/cross-service-dependencies.md).
