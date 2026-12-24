# Verify a change before delivery

Use Code Verification when a worker reports a complete change.
Give a fresh reviewer the changed files, agreed scenarios, required hosts and the workbench check definitions.

> Check the new invoice total against the agreed examples. Report the exact result on each required host.

## Gather evidence in order

1. Look for unfinished code, ignored cases and tests without assertions.
2. Check formatting, warnings and types. Run the tests, build and language checks.
3. Review the documentation and match each agreed scenario to its executable checks.
4. Review the Git changes. Check security when dependencies, inputs or secrets change.
5. Record the command, exit code, full output and observation that proves each claim.

Use a real local service when available. Keep each host's evidence separate.
A skipped case or a smaller test selection cannot prove the full scenario set.
If the check itself looks wrong, present the failure and proposed change to the owner before editing it.

The coordinator receives a result for each required check.
See the [check contract](../../letsbegin/templates/check.md) and [skill instructions](SKILL.md).
