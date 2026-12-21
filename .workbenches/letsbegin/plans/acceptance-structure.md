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

## Rust scenario composition for [issue 46](https://github.com/ewe-studios/ewe-skills/issues/46)

The owner approves this revision on 21 December 2026.
This exception to steps 7 and 8 permits a local DSL binding before the first named step.
The binding borrows the existing shared DSL or protocol driver.
It creates no driver or fixture. It performs no application operation.
Permit a local type and its step definitions. Reject unrelated assignments and direct operations.
Resolve shared steps through the borrowed object. Keep mailbox state local to the email scenario.

The diagram shows how two scenarios use the same step definitions.

```mermaid
flowchart LR
    A[Ownership scenario] --> S[Shared ownership steps]
    B[Email scenario] --> M[Mailbox steps]
    M --> S
    S --> D[Driver for this test]
```

Each generated test gets a fresh driver or fixture.
Show plain drivers, synchronous fixtures, asynchronous fixtures, runtime attributes and asynchronous scenarios.
Check the receiver and runtime rules against the ewe_specs macro.
Compile and run the guide examples with Cargo. Check the same sources with scenario parity.
Verify rejection of invalid bindings, raw operations, invalid signatures and missing awaits.
No visual interface changes apply.

The owner selects Valtron as the default Rust test runtime.
Use `#[valtron::test]` for asynchronous examples. Use Tokio only when the user explicitly requests it.
Verify the generated tests on Valtron. Keep the upstream runtime rules for existing specifications.

## Runtime selection for Rust stories

The owner approves this change on 21 December 2026.

Ask the owner which asynchronous runtime the project should use during technical discussion.
Offer Valtron, Tokio, smol, another runtime, or no asynchronous runtime.
Recommend Valtron. Use Tokio only after an explicit selection.
Record the selection in `WORKBENCH.md` and the applicable `STORY.md`.
Reuse a confirmed choice on resume. Resolve conflicting choices with the owner.
Keep runtime-independent work available while the choice remains open.
Check the selected runtime against the installed test framework before generating tests.
The published ewe_specs 0.4.2 macro has no direct smol test attribute.
Discuss a compatible test runner if necessary. Never substitute another runtime silently.
Verify new, resumed, conflicting, synchronous and unsupported choices.
This change affects text prompts and records. It requires no graphical assets.

## Add smol support

The owner approves the smol integration on 21 December 2026.
The smol runner uses the `#[smol_potat::test]` attribute.
Recognize it in the ewe_specs macro and the Lets Begin checker.
Move the attribute to the generated test. Keep one runtime marker per asynchronous scenario.
Keep smol dependencies in the test dependency list. Preserve the other runtime markers.
Run actual smol cases with plain drivers, synchronous fixtures and asynchronous fixtures.
Verify setup, preparation, scenario execution and shutdown.
Reject missing markers, duplicate markers and markers on synchronous scenarios.
Document the supported dependency and the required framework revision.
Keep Valtron in the main example. Use smol only when the owner selects it.
The change needs no visual assets or public package release.
