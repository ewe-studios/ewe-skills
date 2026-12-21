# Check each executable specification before implementation

## Outcome

The owner wants every workbench, story and feature to reject acceptance tests that bypass named steps.
A domain-specific language (DSL) gives each step a name from the story.
A protocol driver owns setup, input and observations. The DSL owns the expected outcomes and assertions.

## Proposed check

1. Install one reusable check when Lets Begin creates or resumes a workbench.
2. Connect each feature to its executable scenarios, step definitions and driver implementations.
3. Check the feature before locking it. Repeat the check for the story and the whole workbench.
4. Stop on a missing file, missing scenario, empty step, undeclared driver or unsupported syntax.
5. Parse executable code. Ignore comments and strings. Check each scenario body, including asynchronous calls.
6. Require Given, When and Then in order. Allow repeated steps within a phase.
7. Permit only named steps in scenarios. Keep driver construction in fixture code.
8. Reject direct control calls, raw assertions, assignments and unrelated statements before, between or after steps.
9. Report the file, line, scenario and remedy. Return a failure status for every violation.
10. Run the check before a commit and in continuous integration. Preserve existing checks.
11. Update conflicting examples. Test a valid suite and one failing example for each rule.

## Example

A test reads a file name, calls the driver to capture a picture, then checks focus.
The check must reject the capture at its source line.
Move the capture into the named observation step. Run the same check again.

## Scope

Cover Rust, Python and TypeScript. Report an unsupported stack as an error.
No visual design changes apply to this command-line check.
