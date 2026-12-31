# Configure Django environments

Use [Python Django Configuration](SKILL.md) to separate development, test and production settings.
It also covers features and caches that vary by tenant. A tenant is a customer with separate application data.

## What to provide

List the environments, required setting names and expected defaults.
Describe which settings each tenant can override. Replace secrets with safe sample values.

## Example request

> Enable caching in production. Keep tests independent. Check that two tenants can use the same report name without sharing cached data.

## What to expect

1. The agent checks the configuration classes and how the project selects an environment.
2. It separates shared defaults from environment settings and identifies required values.
3. It checks cache keys for tenant separation.
4. It reports the settings changes and results for each environment it can test.

The examples use `django-configurations`. An existing settings module may need a migration before those classes can load.
A local configuration check cannot confirm which values a deployed service receives.

See [environment management](examples/environment-management.md) and [cache patterns](examples/caching-patterns.md).
