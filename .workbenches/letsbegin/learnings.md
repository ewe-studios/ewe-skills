# Findings

## Index

- [Direct calls in executable scenarios](#direct-calls-in-executable-scenarios)
- [Feature and plan files](#feature-and-plan-files)
- [Story design and verification](#story-design-and-verification)

The specification rule says a scenario calls only named steps.
The parity check compares names in Markdown. It does not inspect direct calls in executable files.
The placement check looks for test code in production files. The lock protects file contents.
None of these checks proves that a scenario follows the named steps.

## Direct calls in executable scenarios

The original check accepts a direct driver call when the test name matches the scenario.
The same error occurs in Rust and Python at the feature, story and workbench levels.
The check must inspect the calls and resolve their definitions.
A fixture supplies the prepared object before the scenario starts.

The TypeScript 6 compiler supplies the JavaScript parsing interface.
The check reads the source without running the test program.
The commit hook checks a copy of the staged files. Unstaged edits cannot hide an invalid test.
The installer checks each destination before it writes files.
It rejects symbolic links that can redirect writes outside the checkout.

## Rust syntax and assertion evidence

Balanced delimiters can hide invalid Rust. Tree-sitter reports syntax errors and missing syntax nodes.
A Rust assertion macro stores its inputs in a token tree. Parse the inputs as expressions before checking the observation.
Parentheses can hide identical operands. A block can hide control flow inside an assertion.
Compare operands after removing parentheses. Reject control flow that the checker cannot verify.
Preserve the original path and line when the check reads an external Rust module.

## Feature and plan files

New features keep domain scenarios in `features/01-feature.md`.
The checker reads executable evidence from the `## Executable specification` section of `plans/technicals/01-feature/core.md`.
Each feature owns a directory under `plans/technicals/01-feature/` with `core.md` and optional `mobile.md`, `desktop.md` and `web.md` files.
The checker ignores sibling platform files and flat `plans/technicals/01-feature.md` files when it locates `core.md`.
The lock protects the feature, technical plan, applicable model and database plans and acceptance tests.
The files `plans/data-models/01-feature.md` and `plans/db/01-feature.md` apply independently.
Only legacy features keep combined evidence.

## Story design and verification

A `design/` directory is opt-in. Create none unless the owner explicitly requests design work.
Shared core files and page designs live at the workbench root `design/` directory, not inside each story.
A page can serve several features and stories. Use one page key across their technical plans.
Match the key in workbench `design/screens/pages/` and story `design/screens/evidence/`, with `desktop/` and `mobile/` subdirectories.
Keep focused pointers and optional story-specific tokens in the story `design/` directory.
The technical plan identifies the expected evidence path before approval.
Only after verification does the check record link the actual results to the page and plan.
This keeps locked plans unchanged and distinguishes planned designs from observed results.
