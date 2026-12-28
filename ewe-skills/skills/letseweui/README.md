# Build and verify a shared Ewe user interface

Use letseweui when the same application must start or update on several platforms.
Provide the approved story, source checkout, starter application and target hosts.
A host runs the application on a desktop, phone or browser.

> Use letseweui to show a local greeting above a server greeting. Confirm that the server updates only its own line.

## Build the shared view

1. Check the starter against the [native interface manual](https://github.com/ewe-studios/ewe_platform/blob/30ece70f75e5321ca8f8875533dd4dcfafa25f43/backends/foundation_ui_native/docs/index.md).
2. Return the complete initial view from the shared index action. Use each host's public startup path.
3. Name the region for later updates with `id`. Use `MountStream` for continuous updates to that region.
4. Launch the ordinary application on each requested host. Confirm the subscription before sending an update.
5. Check both greetings and their order in the same window. Capture the screen to prove visibility.

## Visual comparison gate

Place visual acceptance suites in `tests/visuals/` beside `tests/acceptance/` and run them with `cargo test --test visuals`.
Reuse `tests/infra/` platform drivers. Place per-platform suites under `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/`.
Commit each platform's references in `<platform>/references/` and write captures to gitignored `<platform>/.scans/`.
Keep `.scans/` automatically on failure, or opt in on pass with `--keep-stills` or `EWE_VISUAL_KEEP_SCANS=1`.

Enforce these rules on every visual comparison against a reference image:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Fail any capture automatically by default when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Do not rely on one full-page screenshot for a multi-variant component. Write a focused, cropped visual test and reference (`capture_element` or `VisualCrop`) for every section, variant, and interactive state so local regressions cannot hide inside full-page pixel counts.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify static Portable Network Graphics (PNG) stills, interactive states, overlays, and frame-by-frame motion sequences via `foundation_ui_native::inspect::visual`.
- Run every `foundation_ui` interactive and visual acceptance check against both local on-device (`OnDevice`) frames and server-rendered (`Remote`) frames so neither mode drifts.
- Keep widget interactions in shared renderers (`EweScreen.kt`, `Screen.swift`, `foundation-ui-frames.js`, `DesktopView`) with standard `EventId` dispatch, never mode-specific hacks.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

Follow this mandatory five-step workflow for every UI component across Desktop, Web, Android, and iPhone Operating System (iOS):

1. Audit every sliced golden reference PNG for Android Material Design 3, iOS Apple Human Interface Guidelines (HIG), and Desktop Graphical Processing Unit Interface (GPUI) with an independent reviewer, then copy them into `tests/visuals/<component>/<platform>/references/`.
2. Wire every platform driver (`desktop`, `web`, `android`, `ios`) into the shared `foundation_ui` acceptance specification (`spec.rs`, `dsl.rs`, `protocol.rs`) without duplicating specs, and wire `tests/visuals/<component>/` into `tests/visuals/mod.rs`.
3. Validate RED failure first on every platform against unfixed code and record failing assertions, SSIM, and `DiffPct` mismatches.
4. Fix to GREEN across all platforms until shared acceptance and per-section visual tests pass in both `OnDevice` and `ServerRendered` modes.
5. Run a fresh independent reviewer agent to inspect changes, re-run tests, compare screenshots against golden references, and issue a strict PASS verdict before committing.

Expect one shared scenario and a result for each host. Use [specification by example](../letsbegin/story/spec-by-example/README.md) for the scenario.
Use framework writers for messages and responses. Never construct frames by hand.
Check that the mobile libraries match the checkout. An accessibility label alone cannot prove that text remains visible.

[Skill instructions and starter paths](SKILL.md)
