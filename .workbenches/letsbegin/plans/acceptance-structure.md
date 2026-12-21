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
Use ewe_specs 0.5.0 for the smol test attribute.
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
Document the supported dependency and the required framework version.
Keep Valtron in the main example. Use smol only when the owner selects it.
The change needs no visual assets or public package release.

## Prevent alias collisions across test processes

The owner approves the three types and implementation on 21 December 2026.

Two fresh processes can both create `owner-0`. Shared external services can then mix test data.
Keep identity generation in ewe_specs. Require a caller-supplied generator by default.
Alias stores one stable identity. AliasGenerator creates each fresh identity.
The owner selects the optional get_random_rng feature. Disable it by default.
Enable it explicitly for getrandom and AliasGenerator::new.
Require CachedAlias::with_generator(generator) in both configurations.
Expose no direct cache constructor without a generator. Do not implement Default for the cache.
Keep getrandom optional in the ewe_specs package only.
The owner requires CachedAlias as the sole public source of Alias values.
Keep Alias public. Make Alias::new private in every configuration. Keep allocation private inside the generator.
Expose cache.identity(role) for the stable Alias. Preserve cache.alias(role) for the name string.
Check that direct construction and direct generator allocation fail to compile in both configurations.
Verify that no public constructor can bypass the cache or its generator.
Each fresh identity uses 128 random bits from its selected source.
Exercise the default and opt-in test suites separately. Document the change for existing callers.
Use rand_core::TryRng directly for caller-supplied generators in both configurations.
With default features off, accept foundation_compact::rng::SysRng without a framework dependency on the platform.
Test both configurations. Verify the external consumer and check its dependency tree for getrandom.
Keep the counter inside each generator. Use no global counter. Prevent counter wrap.
Clones of one generator share its sequence. Independent generators do not share mutable state.
Use a constant constructor to declare a static generator directly with AliasGenerator::with_rng(SysRng).
Clone the static generator into a new cache for each scenario.
Only the caller decides when to share a cache. Show no static cache in the example.
Test concurrent first use, cloning and independent caches with a shared static generator.
Allow callers to supply a seeded random number generator for replay.
Keep replay state and its counter independent of other tests.
The same seed and call order reproduce the same values.
A repeated seed can repeat identities across independent runs.
CachedAlias::with_generator accepts the generator. A cache miss requests one identity.
Repeated lookups and clones use the same identity. Separate scenarios use separate caches.
Use a compact email-safe suffix. Preserve the role prefix and the existing derived values.
Report a random source failure explicitly. Never use the counter alone after a failure.
Random generation makes a collision across processes extremely unlikely. It cannot guarantee uniqueness.
Keep each alias stable across calls to its name, email and secret methods.
Keep one `CachedAlias` per scenario. Clones share the same roles and values.
Use the cache in the shared Rust example. Keep the two owners' secrets separate.
Let mailbox steps reuse the first owner's identity through the shared steps.
Keep process identifiers and random generation out of scenarios and drivers.

Verify repeated calls, clones, independent caches, concurrent threads and fresh child processes.
Check derived credentials, the role prefix and email length for the example roles.
Run formatting, strict lint checks, the framework tests and all six Valtron example cases.
Document the framework version that supplies cross-process protection.
This change needs no visual assets.

## Use the published Rust test framework

The owner requires semantic versions for Cargo dependencies.
Use `ewe_specs = "0.5.0"` from crates.io in the guide and executable example.
Remove the temporary Git dependency. Regenerate the lock file with Cargo.
Verify both public archive checksums and run the example with the lock file.
Check the supplied source and the optional operating system source.

## Parse Rust with Tree-sitter

The owner approves the [Rust parser change](../tasks/07-rust-parser/task.md) on 21 December 2026.
Replace the custom Rust syntax reader with the Tree-sitter Rust grammar.
Reject malformed syntax before checking scenario steps. Preserve source paths and line numbers.
Use the syntax tree for module discovery, declarations, attributes, calls and expressions.
Keep the existing rules for scenarios, steps, protocol drivers and observations.
Keep the Python and TypeScript parsers unchanged.
Document local dependencies and install them in the generated workflow.
Verify the existing examples and regression cases. Add syntax and installation checks.
No graphical output changes.
