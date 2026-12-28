---
name: "Systemic Verification"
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
3. Run the checks in the workbench. See the [check contract](../letsbegin/Coordinator.md#7-the-check-contract).

## Visual acceptance testing (`tests/visuals/`)

For `ewe_platform` user interface (UI) verification, keep visual acceptance tests in `tests/visuals/` beside `tests/acceptance/`.
Run them separately with `cargo test --test visuals` and reuse the `tests/infra/` platform drivers (Desktop, Web, iOS, Android).

- **Committed per-platform references**: Store Portable Network Graphics (PNG) stills and animation frame sequences in `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/references/`.
  Commit `references/` in Git and link them to workbench stories and features with design assets.
- **Dual mobile reference sets**: Each mobile module carries two visual tests and two reference sets.
  `android/mod.rs` tests against `gpui-kit` (`references/gpuikit-*`) and Google Material 3 (`references/material-*`).
  `ios/mod.rs` tests against `gpui-kit` (`references/gpuikit-*`) and Apple Human Interface Guidelines (HIG) (`references/ios-*`).
- **Gitignored `.scans/`**: Write captured stills, animation frames, and diff images to `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/.scans/`.
  Never commit `.scans/`. Keep `.scans/` automatically on failure, and keep on pass only with `--keep-stills` or `EWE_VISUAL_KEEP_SCANS=1`.
- **Stills and motions**: Assert static PNG stills with Structural Similarity Index Measure (SSIM) and pixel-diff via `foundation_ui_native::inspect::visual`.
  Assert motions, transitions, and animations as frame-by-frame PNG sequences or deterministic keyframes at controlled clock steps with per-frame SSIM thresholds (`SSIM >= 0.99`, differing pixels percentage `DiffPct < 1.0%`).
