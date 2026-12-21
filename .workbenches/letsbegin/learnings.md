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
