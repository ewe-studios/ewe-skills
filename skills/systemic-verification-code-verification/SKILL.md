---
name: systemic-verification-code-verification
description: "Verify a change with the workbench checks before a commit."
approved: Yes
created: 2026-02-27
license: "MIT"
metadata:
  author: "Main Agent"
  version: "2.0"
  last_updated: "2026-12-04"
  tags: [verification, testing, quality, validation, standards]
tools: [Bash]
files: []
---

# Code Verification

A check is a runnable observation. A fresh agent runs it. The coordinator records the evidence.

## Check order

1. Incomplete implementation.
2. Format.
3. Lint. Zero warnings.
4. Types, when the language has them.
5. Tests.
6. Build.
7. The stack check.
8. Documents.
9. Scenario parity.
10. Git.
11. Security, when the change touches dependencies, input, or secrets.

## Incomplete implementation

Fail the check when you find:

- `TODO` or `FIXME` in the changed code.
- `unimplemented!()`, `todo!()`, or `unreachable!()` in Rust.
- `panic!("not implemented")`.
- A fixture or driver `prepare` method that always returns an error.
- An `#[ignore]` attribute added to hide a failing acceptance case.
- `pass` as the body of a function in Python.
- `NotImplementedError` in Python.
- A stub that returns a default value or `Ok(())` with no work.
- A test that asserts nothing.

A complete change has no stub. If a dependency is missing, make it a task.
Do not leave a stub for a later feature.

## Test quality

A test proves the code under test.

Valid:

- A unit test with a real temporary file, a real local server, or an in-memory store.
- An integration test with a real local service.
- A mock only for an external service that you cannot run locally.

Invalid:

- A mock of your own code.
- An integration test that mocks every call.
- A test that checks only that the call returns.
- A test with no assertion.

For example, a DNS test that mocks your own resolver proves the mock, not the resolver.
Use a real local server or a real temporary file.

## Workbench checks

The workbench owns the commands. Use the check that `WORKBENCH.md` or `STORY.md` names:

- `checks/10-stack-rust/`
- `checks/10-stack-typescript/`
- `checks/10-stack-python/`
- `checks/02-docs/`
- `checks/03-scenario-parity/`
- `checks/04-git/`

If a repeatable check is missing, add it to the workbench.
Use the [check contract](../../references/skills/letsbegin/Coordinator.md#7-the-check-contract) and [check template](../../references/skills/letsbegin/templates/check.md).
Do not repeat those steps here. Do not embed a one-off script in a skill.

## Per-host acceptance

An executable specification has one Cargo target and one module for each approved host.
The scenario parity check runs every mapped host and rejects filtered tests.
Run each host on the machine that owns it: this Mac for macOS, iOS and Android; Dark Tower for Linux and Windows.
Record each host's real observation, with its command, exit code and evidence.
A host-specific run on one machine is not gate evidence for the other hosts.
Do not mark a host as passed without its real observation.
In ewe_platform, use the Hello suite at `backends/foundation_ui_native/tests/acceptance/hello/` as the reference pattern.
See the [executable specification guide](../letsbegin-story-spec-by-example/SKILL.md#one-target-and-one-host-module-for-each-host) for the host layout.

## Visual acceptance (`tests/visuals/`)

Maintain two complementary acceptance layers across Desktop, Web, Android, and iPhone Operating System (iOS):

- **`foundation_ui` crate tests (`backends/foundation_ui/tests/acceptance/`)**: Maintain both behavior acceptance tests and visual acceptance tests across all platforms to prove every reusable component works correctly and looks correct in isolation.
- **`component_explorer` tests (`backends/foundation_ui/examples/component_explorer/tests/acceptance/` and `tests/visuals/`)**: Maintain both behavior acceptance tests and visual acceptance tests across all platforms to validate every story, component-story scenario, explorer shell behavior (search, navigation, Back button, notifications, and Uniform Resource Locator (URL) routing), and composed gallery layout end-to-end.
- **Shared enforcement across both layers**: Both layers enforce RED-before-fix, zero self-comparison, zero `#[ignore]`, live element-bounds cropping, `OnDevice` and `ServerRendered` parity, and fresh independent review.

Place user interface (UI) visual acceptance suites in `tests/visuals/` beside `tests/acceptance/`, separate from behavioral acceptance tests.
Run visual acceptance with `cargo test --test visuals` using the shared `tests/infra/` platform drivers (Desktop, Web, iOS, Android).

- Commit per-platform reference Portable Network Graphics (PNG) stills and animation frame sequences in `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/references/`.
- Write captured stills, animation frames, and diff images to gitignored `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/.scans/`. Never commit `.scans/`.
- Keep `.scans/` automatically on failure. Keep `.scans/` on pass only via `--keep-stills` or `EWE_VISUAL_KEEP_SCANS=1`.
- Compare static PNG stills with Structural Similarity Index Measure (SSIM) and pixel-diff via `foundation_ui_native::inspect::visual` (`SSIM >= 0.99`, differing pixels percentage `DiffPct < 1.0%`).
- Compare motions, transitions, and animations as frame-by-frame PNG sequences or deterministic keyframes at controlled clock steps with per-frame SSIM thresholds.
- Drive real interactions on Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`). Launch the application, open the component, scroll to each section, and trigger interactive states (open popups, menus, dialogs, and sheets, type filter queries, and select options).
- Verify both `OnDevice` and `ServerRendered` (`Remote`) modes across all platform themes (`Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`).
- Keep widget interactions in shared renderers (`EweScreen.kt`, `Screen.swift`, `foundation-ui-frames.js`, `DesktopView`) with standard `EventId` dispatch, never mode-specific hacks.
- Never hardcode guessed screen rectangles such as `VisualCrop::new(32, 240, ...)`. Read live element bounds (`bounds(id)` on mobile, or element selector capture on Web and Desktop) to crop the exact component and sub-element regions.
- Never stop at one full-page shot or closed-card screenshots. Open and capture every composed sub-element and state (trigger, popup surface, search input, clear button, option rows, selected checkmarks, group headers, disabled rows, icons, badges or chips, rich rows, footers, and empty states).
- Test every variant and every card, never one representative sample. Exercise hover, tooltip, click or tap, drag, keyboard navigation, selection, dismissal, and replay or reset on every single variant and gallery card in `foundation_ui` and `component_explorer` (such as every `Chart` type, every `DatePicker` and `ColorPicker` variant, and every `Combobox` popup variant). Testing one sample card and assuming sibling variants work is forbidden.
- Never read a reference PNG from disk and pass those same bytes into `assert_still_matches`. Offline reference-versus-itself checks are forbidden. Capture a real live screenshot from the running application and compare it against the reference.
- Never add `#[ignore]` to Android, iOS, or Desktop live visual or acceptance tests. Gate each platform's live tests behind its explicit Cargo feature (`android-visuals`, `ios-visuals`, `desktop-visuals`, `android-acceptance`, `ios-acceptance`, `desktop-acceptance`) so running a platform suite executes every live test with zero ignored tests.
- Never mark compiled-only (`--no-run`) tests as `PASS`. An `ewe-ui` component passes only when Desktop, Web, Android, and iOS behavior and visual tests run live on each host.
- Run mobile tests with `foundation-ci mobile-test` using per-device locking on Android emulators and iOS simulators.
  Per-device locking runs mobile suites sequentially so concurrent runs never clobber shared devices.
- Compare live visual output only against true golden references.
  Compare Android `Material` against Material Design 3 Figma references, and iOS against Apple HIG Figma references.
  Compare `GPUIKit` and Web against Desktop GPUI references.
  Never compare against a self-captured screenshot of its previous self.

### Golden-first, red-before-fix, fresh-reviewer workflow

Enforce this five-step order for every UI component across Desktop, Web, Android, and iPhone Operating System (iOS):

1. **Audit golden references first**: Visually verify every sliced reference PNG for Android Material Design 3, iOS Apple Human Interface Guidelines (HIG), and Desktop Graphical Processing Unit Interface (GPUI) with an independent reviewer before any fix starts. Copy verified references to `tests/visuals/<component>/<platform>/references/`.
2. **Implement and wire tests first**: Plug `desktop`, `web`, `android`, and `ios` drivers into the shared `foundation_ui` acceptance specification (`spec.rs`, `dsl.rs`, `protocol.rs`). Never duplicate component behavior specs. Wire `tests/visuals/<component>/` into `tests/visuals/mod.rs`.
3. **Validate RED failure first on every platform**: Run acceptance and visual tests against unfixed code on every target platform. Record exact failing assertions, SSIM, and `DiffPct` mismatches before writing any fix.
4. **Fix to GREEN**: Fix Desktop, Web, Android, and iOS until shared acceptance and per-section visual tests pass in both `OnDevice` and `ServerRendered` modes.
5. **Fresh independent reviewer gate**: Spawn a new reviewer agent with fresh context to inspect changes, re-run tests, visually compare screenshots against golden references, and return a strict PASS verdict before committing.

## Checks are the owner's contract

Checks and gates belong to the owner. Do not edit a check, check document, allowlist, filter, or continuous integration test selection to make your own work pass.
If a check fails, fix the implementation.
If you believe the check is wrong or incomplete, stop: show the failure, the evidence, and the proposed diff, and wait for the owner's approval.
No host filter, subset run, stub driver, or skipped test counts as evidence.

## Owner rules

- Locally, check only what the change can break. Run the full set in the pull request's continuous integration (CI).
- Test against the real service when a local form exists. Use a stub only when no local form exists, and say so in the test.
- Mock only an external service. Do not mock the code under test.
- A test uses real components.
- Never mark compiled-only (`--no-run`) tests as `PASS`. Compiling a test binary proves syntax only, not runtime behavior or visual correctness.
- A task or component passes only when its tests execute live on every target platform.

## Evidence

Follow the [check template](../../references/skills/letsbegin/templates/check.md).
Return the command, exit code, full output and observation that proves the claim.

A check without a runnable command is not a check.

If a check fails, the owning worker fixes the cause. A new fresh agent reruns the check.
Do not waive the check and do not reuse the earlier agent.
