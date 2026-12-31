# Test Django workflows

Use [Python Django Testing](SKILL.md) when a result depends on Django models, permissions or saved data.
A fixture prepares the data a test needs. A factory creates model instances with predictable defaults.

## What to provide

Describe who performs the action, the initial records and the expected database changes.
Include the permissions and dates that affect the result.

## Example request

> Test an expired invitation. Verify that the service refuses it and leaves the membership table unchanged. Also test a valid invitation.

## What to expect

1. The agent writes separate pytest functions for the two outcomes.
2. It prepares fixed dates and records with local fixtures or Factory Boy.
3. It separates the setup, action and checks into Given, When and Then sections.
4. It checks the response and saved records in a test database.

The skill requires 100 percent coverage for new code. Ask for the measured result and any uncovered cases.
A simulated response alone cannot verify the saved membership.

See [fixture patterns](examples/fixture-patterns.md), [Factory Boy](examples/factory-boy-guide.md) and [test structure](examples/given-when-then.md).
