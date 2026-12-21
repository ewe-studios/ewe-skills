---
id: task-03
status: completed
depends-on: [task-02]
checks: [scenario-parity]
---

# Verify shared and local Rust steps

Follow the [approved Rust plan](../../plans/acceptance-structure.md#rust-scenario-composition-for-issue-46).
The checker worker verifies the syntax. The guide worker supplies executable examples.
The test worker verifies positive and negative cases. An independent reviewer checks the final result.
Record the Cargo and checker results in the [progress record](../../progress.md).

## Runtime selection

Apply the [approved selection process](../../plans/acceptance-structure.md#runtime-selection-for-rust-stories).
The example uses Valtron. Check that both records retain the selection on resume.
