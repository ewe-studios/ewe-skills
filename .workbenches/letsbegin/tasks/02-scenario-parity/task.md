---
id: task-02
status: completed
depends-on: []
blocks: []
checks: [scenario-parity, spec-lock]
---

# Verify the steps in each executable scenario

## Outcome

[Issue 41](https://github.com/ewe-studios/ewe-skills/issues/41) covers the shared `letsbegin` check.
The check rejects a matching test name when the test bypasses the agreed steps.
The owner approves the full plan on 21 December 2026.
This task implements the [merged plan](../../plans/acceptance-structure.md).
The worker `local_deployer` owns the checker. The worker `scenario_tests` owns the tests.
The worker `hooks_check` owns TypeScript, examples and the guide.
The worker `scenario_tests` also owns installation and integration checks.

## Why this is not a story

This task repairs an existing verification tool. It preserves the approved scenarios.

## Dependencies

The existing name check and specification lock remain in force. No other task blocks this check.

## Steps

1. Add positive and negative Rust, Python and TypeScript examples under `ewe-skills/skills/letsbegin/tests/`.
2. Reproduce a false pass when the scenario calls its driver directly.
3. Update `templates/checks/scenario-parity/check.py` under `ewe-skills/skills/letsbegin/`.
4. Resolve each scenario, its named steps, their definitions and the driver without executing submitted code.
5. Check the declared order, action and expected result against the executable steps.
6. Reject direct driver calls, raw operations, missing definitions, missing assertions and unresolved evidence.
7. Report the file, scenario and failed step. Return a failure for empty input.
8. Update the check guide and coordinator instructions for feature, story and workbench checks.
9. Install the check on workbench creation and resume. Preserve existing checks.
10. Run the check before commits and in continuous integration.
11. Check repeated phases and asynchronous calls. Report the source line and remedy.

The diagram shows the evidence that each boundary requires.

```mermaid
flowchart LR
    A[Feature, story or workbench] --> B[Match scenario and test]
    B --> C[Verify ordered step calls]
    C --> D[Resolve definitions and driver]
    D --> E[Verify result assertion]
    E --> F[Keep the existing specification lock]
```

The command has no graphical interface. No screenshots apply.

## Checks

Run `python3 -B -m unittest discover -s ewe-skills/skills/letsbegin/tests -p 'test_*.py'` from the checkout root.
The suite must pass for all three languages at all three boundaries.

| Case | Expected result |
| --- | --- |
| Valid local or shared steps with a driver and an assertion | Exit 0 |
| A matching name with a direct driver call or raw operation | Exit 1 |
| Missing or reordered steps, empty body, comments alone or missing evidence | Exit 1 |
| Unmatched, extra or ambiguous test names | Exit 1 |
| An agreed specification changes | The existing lock check rejects the change |

## Done when

A fresh worker verifies each case. The coordinator records the results in the workbench.
No approved specification or unrelated session changes.

## Risks and rollback

A name match can hide a direct operation. Test misleading names, strings and comments.
A narrow parser can reject valid examples. Check the existing Rust, Python and TypeScript examples.
Revert only the repair commit if it changes the meaning of the existing checks.

## Verification on 21 December 2026

The independent reviewer `check_review` runs all 61 tests on macOS in 30.889 seconds.
All tests pass. The whitespace check passes.
The reviewer uses TypeScript 6.0.3 through the temporary module search path.
Use the [check guide](../../../../ewe-skills/skills/letsbegin/templates/checks/scenario-parity/check.md) to install the compiler.
The test set includes 27 scenario tests, nine source tests, ten TypeScript tests and 15 installation tests.
The installation tests use isolated Git repositories.
The hosted workflow still needs a run in a project that installs the check.
