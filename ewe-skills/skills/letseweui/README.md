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

Maintain two acceptance layers across Desktop, Web, Android, and iOS:

- **`foundation_ui` crate tests (`backends/foundation_ui/tests/acceptance/`)**: Maintain behavior acceptance tests and visual acceptance tests across all platforms to prove every reusable component works correctly and looks correct in isolation.
- **`component_explorer` tests (`backends/foundation_ui/examples/component_explorer/tests/acceptance/` and `tests/visuals/`)**: Maintain behavior acceptance tests and visual acceptance tests across all platforms to validate every story, component-story scenario, explorer shell behavior (search, navigation, Back button, notifications, and Uniform Resource Locator (URL) routing), and composed gallery layout end-to-end.
- **Shared enforcement across both layers**: Both layers enforce RED-before-fix, zero self-comparison, zero `#[ignore]`, live element-bounds cropping, and `OnDevice` and `ServerRendered` parity.
  Both layers also enforce Web Content Accessibility Guidelines (WCAG) AA contrast, surface separation, and fresh independent review.

Place visual acceptance suites in `tests/visuals/` beside `tests/acceptance/` and run them with `cargo test --test visuals`.
Reuse `tests/infra/` platform drivers. Place per-platform suites under `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/`.
Commit each platform's references in `<platform>/references/` and write captures to gitignored `<platform>/.scans/`.
Keep `.scans/` automatically on failure, or opt in on pass with `--keep-stills` or `EWE_VISUAL_KEEP_SCANS=1`.

Enforce these rules on every visual comparison against a reference image:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Fail any capture automatically by default when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Drive real interactions on Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`). Launch the application, navigate to the component, scroll to each section, and trigger interactive states (open popups, menus, dialogs, and sheets, type filter queries, and select options).
- Verify both `OnDevice` and `ServerRendered` (`Remote`) modes across all platform themes (`Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`).
- Never hardcode guessed screen rectangles such as `VisualCrop::new(32, 240, ...)` for live captures. Read live element bounds (`bounds(id)` on mobile, or element selector capture on Web and Desktop) to crop the exact component and sub-element regions.
- Never stop at closed-card screenshots. Open and capture every composed element that the component renders (trigger, popup surface, search input, clear button, option rows, selected checkmarks, group headers, disabled rows, icons, badges or chips, rich rows, footers, and empty states).
- Test every variant and every card, never one representative sample. Exercise hover, tooltip, click or tap, drag, keyboard navigation, selection, dismissal, and replay or reset on every single variant and gallery card (`Chart` types, `DatePicker` and `ColorPicker` variants, `Combobox` popup variants). Testing one sample card and assuming sibling variants work is forbidden.
- Never read a reference PNG from disk and pass those same bytes into `assert_still_matches`. Offline reference-versus-itself checks are forbidden. Capture a real live screenshot from the running application and compare it against the reference.
- Never add `#[ignore]` to Android, iOS, or Desktop live visual or acceptance tests. Gate each platform's live tests behind its explicit Cargo feature (`android-visuals`, `ios-visuals`, `desktop-visuals`, `android-acceptance`, `ios-acceptance`, `desktop-acceptance`) so running a platform suite executes every live test with zero ignored tests.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify static Portable Network Graphics (PNG) stills, interactive states, overlays, and frame-by-frame motion sequences via `foundation_ui_native::inspect::visual`.
- Keep widget interactions in shared renderers (`EweScreen.kt`, `Screen.swift`, `foundation-ui-frames.js`, `DesktopView`) with standard `EventId` dispatch, never mode-specific hacks.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Enforce the permanent Platform Design Contrast and Surface Separation Standard across all `component_explorer` showcases and all four platforms.
  Every theme (`Material` Light/Dark, `AppleIos` Light/Dark, `GpuiKit` Light/Dark, Web Light/Dark) must separate canvas, card, nested control/message, and border tones.
  Normal text must reach `>= 4.5:1` WCAG AA contrast.
  Large text, icons, and non-text UI boundaries must reach `>= 3.0:1` contrast.
  Any `GPUIKit` (Light or Dark), Material Design 3, Apple HIG, or Web violation must fail automated contrast checks (RED before fix, GREEN after fix).
  Visual acceptance checks must reject washed-out or indistinguishable background-versus-box surfaces.
  See [the contrast and surface separation guide](references/contrast-and-surface-separation.md).
- Never bootstrap golden visual references from the platform under test.
  Never run `EWE_VISUAL_UPDATE_REFERENCES=1` to capture unverified Web, Android, or iOS output as its own golden reference.
  Self-captured baselines lock broken rendering into tests and let broken UI pass visual checks.
- Enforce golden reference provenance across every platform.
  Web and `GPUIKit` references must come from audited Desktop GPUI goldens or explicit owner-approved references.
  Android Material Design 3 references must come from the audited Material Design 3 Figma or mobile-references golden set.
  Use audited Desktop GPUI goldens for Android Material Design 3 only when no Material equivalent exists.
  iOS Apple HIG references must come from the audited Apple HIG Figma or mobile-references golden set.
  Use audited Desktop GPUI goldens for iOS Apple HIG only when no Apple HIG equivalent exists.
- Stop immediately if reference provenance is unknown for any component or variant.
  Ask the owner where to get or approve the true golden reference.
  Never self-capture a golden reference to make a test pass.
- Inspect 100% of refreshed baselines after an intentional, owner-approved theme or token change.
  Visually inspect every single updated PNG file against the true golden reference before committing, never a two-image sample.
- Never mark compiled-only (`--no-run`) tests as `PASS`.
  Compiling a test binary proves syntax only, not runtime behavior or visual correctness.
  For Ewe UI, visual testing, and general testing, a task or component passes only when tests execute live.
- Require live four-platform execution for every `ewe-ui` component before marking it `PASS`.
  Desktop, Web, Android, and iOS behavior and visual tests must all run live on each host.
  Run mobile suites through `foundation-ci mobile-test` with per-device locking so emulator and simulator runs stay sequential.
- Compare live visual output only against true golden references.
  Compare Android `Material` against audited Material Design 3 Figma references.
  Compare iOS against audited Apple HIG Figma references, and compare `GPUIKit` and Web against audited Desktop GPUI references.
  Never compare against a self-captured screenshot of its previous self.

### Web verification checklist

Enforce these five requirements in every Web acceptance test, Web visual test, and UI review:

- **Real input only**: Web acceptance tests must drive real Chrome DevTools Protocol (CDP) pointer and wheel input.
  Use `mouse_down`, `mouse_move`, `mouse_up`, `mouse_drag`, and `mouse_wheel`.
  Never use synthetic JavaScript `dispatchEvent(new PointerEvent/MouseEvent/Event)` calls or direct `HTMLInputElement.prototype.value` mutations.
- **Rendered visibility and zero errors**: Document Object Model (DOM) existence (`getElementById !== null`) never proves rendering.
  Interactive control checks must verify a non-zero bounding box (`width > 0 && height > 0`).
  Checks must verify visible computed styles (`display !== 'none'`, `visibility === 'visible'`, `opacity > 0`) and `elementFromPoint` hit-testing.
  Every browser test must fail automatically on any console error or uncaught script error.
- **Real visual golden comparison**: Every Web visual test must open the real component route (`/components/<slug>`).
  Each Web visual test must compare rendered pixels against its audited Desktop Graphical Processing Unit Interface (GPUI) golden.
  Never use pixel-variance shortcuts such as `assert_non_uniform_crop`.
  Never silently crop height mismatches to `min(height)`.
- **Direct deep-link coverage**: Every component Web test suite must test direct `/components/<slug>` navigation in addition to catalog navigation.
- **Shared-asset regression gate**: Any edit to shared Web styles, scripts, or theme tokens requires a full Web regression run.
  Covered files include `shell.css`, `explorer.css`, `explorer.js`, and `native-theme.json`.
  Execute the full Web acceptance suite across all components before completion.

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
