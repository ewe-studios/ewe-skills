---
name: systemic-verification
description: "Choose the verification skill. Read Code Verification for the check order, or Headless Canvas Capture for a WebGL or Canvas page."
approved: Yes
created: 2026-12-04
license: "MIT"
metadata:
  author: "Main Agent"
  version: "1.0"
  last_updated: "2026-12-04"
  tags: [verification, checks, canvas]
tools: []
files:
  - code-verification/SKILL.md: "The check order, the incomplete-implementation patterns, and the test-quality rules"
  - headless-canvas-capture/SKILL.md: "Capture and verify a WebGL or Canvas 2D page"
---

# Systemic Verification

## Sub-skills

| Skill | Path | Use when |
| --- | --- | --- |
| Code Verification | `code-verification/SKILL.md` | You verify a unit before a commit. It owns the check order and the evidence rule. |
| Headless Canvas Capture | `headless-canvas-capture/SKILL.md` | The change renders a WebGL or Canvas 2D page. |

## How to apply

1. Read Code Verification for the check order.
2. Read Headless Canvas Capture only when the change renders a canvas.
3. Run the checks in the workbench. See the [check contract](../../references/skills/letsbegin/Coordinator.md#7-the-check-contract).

## Visual acceptance testing (`tests/visuals/`)

Maintain two complementary acceptance layers across Desktop, Web, Android, and iPhone Operating System (iOS):

- **`foundation_ui` crate tests (`backends/foundation_ui/tests/acceptance/`)**: Maintain both behavior acceptance tests and visual acceptance tests across all platforms to prove every reusable component works correctly and looks correct in isolation.
- **`component_explorer` tests (`backends/foundation_ui/examples/component_explorer/tests/acceptance/` and `tests/visuals/`)**: Maintain both behavior acceptance tests and visual acceptance tests across all platforms to validate every story, component-story scenario, explorer shell behavior (search, navigation, Back button, notifications, and Uniform Resource Locator (URL) routing), and composed gallery layout end-to-end.
- **Shared enforcement across both layers**: Both layers enforce RED-before-fix, zero self-comparison, zero `#[ignore]`, live element-bounds cropping, `OnDevice` and `ServerRendered` parity, and fresh independent review.

For `ewe_platform` user interface (UI) verification, keep visual acceptance tests in `tests/visuals/` beside `tests/acceptance/`.
Run them separately with `cargo test --test visuals` and reuse the `tests/infra/` platform drivers (Desktop, Web, iOS, Android).

- **Committed per-platform references**: Store Portable Network Graphics (PNG) stills and animation frame sequences in `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/references/`.
  Commit `references/` in Git and link them to workbench stories and features with design assets.
- **Dual mobile reference sets**: Each mobile module carries two visual tests and two reference sets.
  `android/mod.rs` tests against `gpui-kit` (`references/gpuikit-*`) and Google Material 3 (`references/material-*`).
  `ios/mod.rs` tests against `gpui-kit` (`references/gpuikit-*`) and Apple Human Interface Guidelines (HIG) (`references/ios-*`).
- **Gitignored `.scans/`**: Write captured stills, animation frames, and diff images to `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/.scans/`.
  Never commit `.scans/`. Keep `.scans/` automatically on failure, and keep on pass only with `--keep-stills` or `EWE_VISUAL_KEEP_SCANS=1`.
- **Drive real interactions and modes**: Drive real application launches, navigation, scrolling, and interactive states across Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`).
  Verify both `OnDevice` and `ServerRendered` modes across all platform themes (`Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`).
- **Crop by live element bounds**: Never hardcode guessed screen rectangles such as `VisualCrop::new(32, 240, ...)`.
  Read live element bounds (`bounds(id)` on mobile, or element selector capture on Web and Desktop) to crop the exact component and sub-element regions.
- **Cover every composed sub-element and state**: Never stop at closed-card screenshots.
  Open and capture every composed element (trigger, popup surface, search input, clear button, option rows, selected checkmarks, group headers, disabled rows, icons, badges or chips, rich rows, footers, and empty states).
- **Test every variant and every card, never one representative sample**: Exercise all expected interactions on every single variant and gallery card in `foundation_ui` and `component_explorer`.
  Test hover, tooltip, click or tap, drag, keyboard navigation, selection, dismissal, and replay or reset on each card.
  Cover every variant, such as every `Chart` type, every `DatePicker` and `ColorPicker` variant, and every `Combobox` popup variant.
  Testing one sample card and assuming sibling variants work is forbidden.
- **Zero self-comparison visual tests**: Never read a reference PNG from disk and pass those same bytes into `assert_still_matches`.
  Offline reference-versus-itself checks are forbidden.
  Capture a real live screenshot from the running application and compare it against the reference.
- **Zero `#[ignore]` on live visual or acceptance tests**: Never add `#[ignore]` to Android, iOS, or Desktop live visual or acceptance tests.
  Gate each platform's live tests behind its explicit Cargo feature (`android-visuals`, `ios-visuals`, `desktop-visuals`, `android-acceptance`, `ios-acceptance`, `desktop-acceptance`).
  Running a platform suite then executes every live test with zero ignored tests.
- **Never mark compiled-only (`--no-run`) tests as `PASS`**: Compiling a test binary proves syntax only, not runtime behavior or visual correctness.
  For `ewe-ui`, visual testing, and general testing, a task or component passes only when tests execute live.
- **Require live four-platform execution for `ewe-ui` components**: An `ewe-ui` component passes only when Desktop, Web, Android, and iOS tests run live.
  Both behavior and visual tests must execute live on each host.
  Run mobile suites with `foundation-ci mobile-test` using per-device locking so Android emulators and iOS simulators run sequentially.
- **Compare only against true golden references**: Every visual test compares live output only against its true golden reference.
  Compare Android `Material` against audited Material Design 3 Figma references and iOS against audited Apple HIG Figma references.
  Compare `GPUIKit` and Web against audited Desktop Graphical Processing Unit Interface (GPUI) references.
  Never compare live output against a self-captured screenshot of its previous self.
- **Stills and motions**: Assert static PNG stills with Structural Similarity Index Measure (SSIM) and pixel-diff via `foundation_ui_native::inspect::visual`.
  Assert motions, transitions, and animations as frame-by-frame PNG sequences or deterministic keyframes at controlled clock steps with per-frame SSIM thresholds (`SSIM >= 0.99`, differing pixels percentage `DiffPct < 1.0%`).
