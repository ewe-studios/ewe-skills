# Progress

The owner requests a hard failure when a test bypasses named scenario steps.
The [approved check](plans/acceptance-structure.md) covers every workbench, story and feature.
Issue [41](https://github.com/ewe-studios/ewe-skills/issues/41) tracks the missing check.
The owner approves the full plan on 21 December 2026.
[Task 02](tasks/02-scenario-parity/task.md) records the assignments and checks.
The checker verifies Rust, Python and TypeScript scenarios at all three levels.
The installer adds a staged commit check and a GitHub Actions workflow.
An independent review on macOS confirms 61 passing tests.
The review also confirms the fix for [symbolic link handling](https://github.com/ewe-studios/ewe-skills/issues/44).
The tests use isolated repositories. No active project changes its hooks.

## Rust scenarios on 21 December 2026

[Task 03](tasks/03-rust-scenarios/task.md) covers [issue 46](https://github.com/ewe-studios/ewe-skills/issues/46).
The owner permits a scenario to borrow the shared steps or the current protocol driver.
Lets Begin asks for the Rust runtime once and saves the answer in the workbench and story.
The [Rust guide](../../ewe-skills/skills/letsbegin/story/spec-by-example/examples/rust.md) uses Valtron for asynchronous tests.
Cargo runs six generated cases on macOS. All six pass. Formatting and Clippy pass.
The source checker accepts all three guide features. All 70 regression tests pass.
The syntax tests cover seven existing runtime markers. The example runs only Valtron for asynchronous cases.
