---
id: task-07
status: completed
depends-on: [task-06]
---

# Read Rust scenarios with Tree-sitter

The owner approves this implementation on 21 December 2026.
Use the Tree-sitter Rust grammar and its Python bindings.
Use syntax nodes to collect names, declarations, attributes, bodies, calls and source locations.
Remove the handwritten Rust lexer and syntax parser. Do not keep a fallback.
Keep the existing Python and TypeScript parsers.
Keep all scenario, driver, fixture, runtime, assertion and alias checks.
Reject invalid and incomplete syntax. Report the correct file and line.
Never run submitted code. Load Rust dependencies only for Rust checks.
Document installation. Update generated workflows and installation checks.
Keep dependency installation separate from the check.
Verify valid and invalid Rust syntax, missing dependencies, and all existing regression cases.
Verify the executable examples and generated project checks.
No visual assets apply.
