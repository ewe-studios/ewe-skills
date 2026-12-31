# Turn an example into a testable rule

Use this skill after you agree on a [story](../README.md). Bring one successful example and one failure case.

> Show how lending a drill changes who holds it. Check that the owner stays the same.

A law states what every valid case must satisfy.
A scenario shows one observable example of that law.
Gherkin is a way to write a scenario with starting conditions, a trigger and expected results.

```gherkin
Feature: Lend a tool
  Rule: Lending preserves ownership
    Scenario: Jo borrows Lee's drill
      Given Lee owns the drill and holds it
      When Lee lends the drill to Jo
      Then Jo holds the drill
      And Lee still owns the drill
```

## Prepare the records

1. Record the agreed examples and behaviours in `STORY.md`.
2. Identify people, objects and actions in those examples.
3. Define what the feature owns and who can change each fact.
4. Check what changes, what stays true, and what happens if someone repeats or reorders the actions.
5. List the rules, required actions and forbidden results.
6. Write each new feature in `features/<number>-<feature>.md`. Keep the model details there.
7. Have the owner read and explicitly confirm the complete feature before technical research or discussion.
8. After technical discussion, use the [model template](../../templates/data_model.md) for all applicable models in `plans/data-models/<number>-<feature>.md`.
9. When a database applies, use the [database template](../../templates/db.md) for `plans/db/<number>-<feature>.md`.
10. Obtain explicit owner approval of each applicable file before writing the [feature plan](../../templates/feature-plan.md).

For a failure case, ask what happens when someone requests a drill that another borrower holds.
Check the response and the resulting possession. Record only the outcome that the owner confirms.

## Verify the result

Keep only domain details in the feature. Record database choices and queries in the database plan.
Put acceptance metadata and test mappings under `## Executable specification` in `plans/technicals/<number>-<feature>/core.md`.
After design discussion and explicit plan approval, write the executable specification.
Give each scenario a test with the same name. Check every claim, including each failure.
Keep product details in the [test infrastructure](../../guides/acceptance-test-infrastructure.md).
Use [aliases](capabilities/alias.md) to give each test its own values.

Ask a fresh reviewer to compare the examples, laws, scenarios and tests.
Resolve differences with the owner before applying the [specification lock](../../templates/checks/spec-lock/check.md).
The lock detects later changes to agreed files.

Run the acceptance tests first. Then cover the implementation with unit tests and check external boundaries with integration tests.
The [skill instructions](SKILL.md) specify the test layout, coverage rules and host checks.
Report a mistaken expectation to the owner. Never weaken a locked test to pass a failing implementation.
