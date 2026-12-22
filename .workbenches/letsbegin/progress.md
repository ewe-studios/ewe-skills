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

## Smol support

[Task 04](tasks/04-smol-runtime/task.md) adds `#[smol_potat::test]` as the eighth recognized marker.
[`ewe_specs` 0.5.0](https://crates.io/crates/ewe_specs/0.5.0) adds the marker.
[Framework pull request 12](https://github.com/ewe-studios/ewe_specs/pull/12) covers the macro and its tests.
On macOS all 53 framework tests pass. Four generated cases run with smol. Five checks cover invalid attributes.
Formatting and strict Clippy checks pass. The independent Lets Begin review confirms all 71 tests pass.
The example still selects Valtron. The framework also supports smol in version 0.5.0.

## Driver responsibilities and Rust failure locations

[Task 05](tasks/05-driver-boundaries/task.md) applies the [driver boundary plan](plans/driver-boundaries.md).
The guides show the same carousel behavior in Rust, Python and TypeScript.
The reviewer follows each named action to the concrete host operation and traces the observation back to its assertion.
The checker detects known host calls, read-only queries in action steps and direct self-comparisons.
Exact method names can cause false positives. The reviewer still checks the business meaning and the source of expected values.

On macOS, all six generated Rust cases and three feature checks pass.
A deliberate failure in a nested synchronous assertion reports the scenario call at `repro.rs:15:5` on stable Rust 1.98.1.
The test awaits the operation before it calls the tracked synchronous helper.
The test leaves the asynchronous scenario without the tracking attribute.
All 86 regression tests pass on macOS.
The final targeted check also rejects an unrelated read that stores a value during a different action.

## Alias generation on 21 December 2026

[Task 06](tasks/06-alias-generation/task.md) separates allocation from scenario lookup.
The [Rust example](../../ewe-skills/skills/letsbegin/story/spec-by-example/examples/rust.md) gives each owner a separate address and secret.
The mailbox checks the original owner's address through the same cache.
The example uses [`ewe_specs` 0.5.0](https://crates.io/crates/ewe_specs/0.5.0) and `foundation_compact` 0.2.7.
Only the generator is static. Each scenario uses a separate cache.
The default example dependency tree excludes `getrandom`.
All three Rust feature checks pass.
All six Valtron cases pass on macOS with the locked revision and the platform random source.
Formatting and strict Clippy pass. The three default alias snippets pass.
All four snippets pass when the example enables the optional generator.
The 87 checker tests pass with TypeScript 6.0.3.

## Published Rust test framework

Cargo selects `ewe_specs` and `ewe_specs_macros` 0.5.0 from crates.io.
Both archive checksums match the public index and lock file.
The [example manifest](../../ewe-skills/skills/letsbegin/story/spec-by-example/examples/rust/Cargo.toml) uses a semantic version without a source override.
On macOS, six locked Valtron cases, three feature checks, formatting and strict Clippy pass.
Three default snippets and four snippets with `get_random_rng` pass.
All 87 checker regression tests pass with TypeScript 6.0.3.

## Rust parsing on 21 December 2026

[Task 07](tasks/07-rust-parser/task.md) replaces the handwritten Rust parser with Tree-sitter.
Module discovery and scenario checks use the Rust grammar. Python and TypeScript keep their existing parsers.
The installer updates the earlier generated workflow and preserves custom workflows.
Independent review finds two cases that compare a value to itself inside parentheses or a block.
Both cases now fail on the correct line. All three executable Rust features pass.
All 99 checker tests pass on macOS with Tree-sitter 0.27.0, the Rust grammar 0.24.2 and TypeScript 6.0.3.

## Feature and plan records

[Task 03](tasks/03-feature-models/task.md) completes the [approved feature model plan](plans/feature-models.md).
The owner approves the plan and implementation.

The owner explicitly confirms the domain description in `features/01-feature.md` before technical exploration.
The owner approves each applicable model and database plan before the coordinator writes the technical plan.

| Record | Story path | When to include it |
| --- | --- | --- |
| Data models | `plans/data-models/01-feature.md` | The feature uses data models. |
| Database | `plans/db/01-feature.md` | The feature uses a database. |
| Technical plan | `plans/technicals/01-feature/core.md` | Every new feature needs this plan. Add optional `mobile.md`, `desktop.md` and `web.md` files in the same directory when needed. |

The technical plan contains the executable specification and test mappings.
The owner approves the technical plan before implementation.

### Independent verification

- All 64 tests pass.
- The documentation checks cover all 43 documents and 119 links. All pass.
- All five SQLite blocks pass, including repeat cancellation and rollback.
- `git diff --check` reports no whitespace errors.

## Story design guidance

[Task 04](tasks/04-story-design/task.md) completes the [story design guidance](../../ewe-skills/skills/letsbegin/guides/story-design.md).
Stories with design work share core files and page designs.
The technical plan maps each page key to its scenario and check.
After verification, the check record links the evidence under the same page key. Locked plans stay unchanged.

### Independent verification

- The layout check confirms the five shared files and matching page keys.
- All 44 skill documents pass link and code fence checks.
- The whitespace check passes.

## Lets Design exploration for story designs

The [story design guide](../../ewe-skills/skills/letsbegin/guides/story-design.md) now requires [Lets Design](../../ewe-skills/skills/letsdesign/SKILL.md) when design work is requested.
The [coordinator guide](../../ewe-skills/skills/letsbegin/Coordinator.md), [story skill](../../ewe-skills/skills/letsbegin/story/SKILL.md), [entry skill](../../ewe-skills/skills/letsbegin/SKILL.md), and [README](../../ewe-skills/skills/letsbegin/README.md) link to this requirement.
The owner explores ideas, directions, and options before approving workbench `design/core/` and `design/screens/pages/<page-key>/`.

## Workbench-root design layout

Shared `design/core/` and `design/screens/pages/01-pagename/` now live at `.workbenches/<workbench>/design/`.
Design directories are opt-in. Create none in the workbench or story unless the owner explicitly requests design work.
Workbench `design/core/` holds `design.json`, `design.md`, `theme.json`, `tokens.json`, `style.md`, `direction.md`, and `principles.md`.
The story design guide now uses workbench `design/core/design.json` and `design/core/design.md` as authoritative design records.
Ideation validates direction with reference images or simple HyperText Markup Language (HTML) demo pages and prototypes.
Story `design/` holds focused pointers, optional story-specific tokens, and post-verification `design/screens/evidence/01-pagename/`.
Both `pages/` and `evidence/` separate captures into `desktop/` and `mobile/` subdirectories.
The [feature plan template](../../ewe-skills/skills/letsbegin/templates/feature-plan.md) uses `../../../../../design/` for workbench artifacts and `../../../design/` for story evidence.

## Workbench-first startup and design check

The [entry skill](../../ewe-skills/skills/letsbegin/SKILL.md), [coordinator guide](../../ewe-skills/skills/letsbegin/Coordinator.md), [README](../../ewe-skills/skills/letsbegin/README.md), and [story skill](../../ewe-skills/skills/letsbegin/story/SKILL.md) record two owner rules.
After the owner gives the goal, create `.workbenches/<name>/` and `.agentbench/<name>/` in the assigned worktree branch.
Push the branch and open a pull request to merge those initial records into `master` first.
Do not ask story questions before setup completes.
Ask: **"Whats the first story, to focus on based on the goal here, tell me so we can start?"**
Use the chosen story to prime all later questions.
During story ideation, ask explicitly whether the story has a design need.
Create no `design/` directory or files unless the owner says yes.

## Embedded design visuals and side-by-side evidence README

The [story design guide](../../ewe-skills/skills/letsbegin/guides/story-design.md) and related guides add two owner rules.
Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
Embed them with relative image links inside `design/core/{design.md, style.md, direction.md, principles.md}` and page documents under `01-pagename/`.
Write `README.md` inside story `design/screens/evidence/01-pagename/` after verification.
Record each check performed and compare workbench gold-standard references side by side with `desktop/` and `mobile/` captures.
State clearly that workbench `design/` pages, directions, and core files are the gold standard.
[Lets Design](../../ewe-skills/skills/letsdesign/SKILL.md) records the same storage rule.

## Design rules as runnable checks

The [story design guide](../../ewe-skills/skills/letsbegin/guides/story-design.md) and related guides now require runnable checks for agreed design rules, guidelines, and visual standards.
Shared checks live in workbench `checks/<xx-check>/`, and story-scoped checks live in story `checks/<xx-check>/`.
Create design checks only when the owner explicitly requests design work.
Each guide links to the [Lets Design check contract](../../ewe-skills/skills/letsdesign/checks/README.md) and [check index](../../ewe-skills/skills/letsdesign/checks/index.md).
The guides also note that related `ewe_platform` projects build dedicated tooling for stronger control and inspection capabilities.
