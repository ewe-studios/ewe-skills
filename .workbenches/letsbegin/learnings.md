# Findings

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

## Rust fixtures and runtime markers

The ewe_specs 0.4.2 macro accepts only a borrowed receiver as the scenario argument.
The generated test constructs a fresh driver or fixture for each case.
Calling `run()` on an existing specification reuses its state.
A mailbox step can borrow the shared ownership steps for one scenario.
The binding must leave driver operations inside the named steps.
The checker verifies source structure. Cargo verifies the generated Rust tests.
The runtime marker moves from the scenario to its generated test.
The macro cannot infer the owner's runtime choice from project dependencies.

## Driver responsibilities

A declaration that matches a method name does not establish that the method performs a domain action.
The original Rust checker accepts a step that reads the current slide without changing it.
It also accepts an assertion that compares the expected slide with itself.
The review must follow the action, the observation and the source of each expected value.

The checker uses known host method names and source structure.
Use the same read rule in every language. An explicit reading step must use the result.
A special case for the mailbox example misses other valid reads.
A synchronous Rust assertion reports the step call when each assertion wrapper has `#[track_caller]`.
An untracked wrapper stops that propagation.

## Alias sources and test evidence

The 0.4.2 counter restarts in each process. Independent test programs can produce the same name.
A cache keeps one identity per role. The generator controls identity allocation across calls.
A seeded generator repeats the sequence when the source and allocation order match.
The checker initially rejects a cached email lookup inside an ownership action.
Resolve the cache field through the shared steps. A lookup supplies data and cannot prove a driver action.
A shared generator advances one sequence across separate caches. A shared cache returns the same identity to every caller.
A static generator shares one sequence. A constant does not give callers shared mutable state.

## Public framework verification

A source revision can compile before a public release includes the same changes.
Verify the locked framework and macro archives against the registry index.
Run the [migration examples](../../ewe-skills/skills/letsbegin/story/spec-by-example/capabilities/alias.md#migrate-from-042-to-050) in both feature configurations.

## Rust syntax and assertion evidence

Balanced delimiters can hide invalid Rust. Tree-sitter reports syntax errors and missing syntax nodes.
A Rust assertion macro stores its inputs in a token tree. Parse the inputs as expressions before checking the observation.
Parentheses can hide identical operands. A block can hide control flow inside an assertion.
Compare operands after removing parentheses. Reject control flow that the checker cannot verify.
Preserve the original path and line when the check reads an external Rust module.
