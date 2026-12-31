# Implement one change at a time

Use Implementation Practices to turn an approved task into small changes that you can verify independently.
Share the task, affected files, expected outcome, failure behavior and required checks.

> Fix duplicate task submissions. First show how the existing submit handler works. Keep the public interface unchanged.

## Work through the change

1. Read the affected code and find a similar implementation and its tests.
2. Identify missing boundaries. Ask the coordinator about any change to public behavior or stored records.
3. Resolve broken or incomplete tests first. Address build and quality errors before adding behavior.
4. Apply the [test cycle](../test-driven-development/README.md) to one observable result.
5. Run the workbench checks. Review the changed files for missing cases and unnecessary edits.

Return the task name, files, behavior, test results, check results and open questions.
The coordinator verifies and commits the change.
If a repeatable check is missing, use the [workbench check template](../../letsbegin/templates/check.md).

[Skill instructions](SKILL.md) · [Code verification](../../systemic-verification/code-verification/README.md)
