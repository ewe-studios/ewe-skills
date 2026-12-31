---
name: letseweui
description: Build and verify shared Ewe UI applications on desktop, iOS, Android, and the browser. Use for starter wiring, full initial views, live mounts, or acceptance tests that drive real hosts.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Build Ewe user interface (UI) applications

Read the applicable starter and the approved story before changing startup or test boundaries.
Paths start at the platform repository root. The Story 01 examples currently live on the `feature/gpui-renderer` branch.
Use `backends/foundation_ui_native/docs/index.md` for startup, actions, and streams.
Its guides are `docs/getting-started/index.md` and `docs/usage/index.md` within that crate.
[Native user interface manual](https://github.com/ewe-studios/ewe_platform/blob/30ece70f75e5321ca8f8875533dd4dcfafa25f43/backends/foundation_ui_native/docs/index.md)

## Mandatory law: use framework writers for wire frames

Application and fixture code must use the public Ewe UI rendering, message, and response writers.
A fixture can declare its own view with `html!` or use a normal action.
Never construct wire frames by hand in an application or fixture.
Add missing operations to the framework and use its public API.

## Use public application hosts

| Host    | Entry point and source                                                                                                                                                                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Desktop | Import from `foundation_ui_native::desktop`. Use the Valtron entry attribute on the desktop launcher. Use `run_index` for the embedded index and `run_remote_view` for a read-only service. See `backends/foundation_ui_native/tests/acceptance/hello/app/desktop/app.rs`.                       |
| iOS     | Import `EweUI` and the generated application bindings. Return the core adapter and the first action frame from the `LocalScreen` loader. Use `ServerScreen` for remote startup. See `backends/foundation_ui_project/templates/ios-app/` and `examples/ui_todo/ios/todo_on_device/App/App.swift`. |
| Android | Import `LocalEweScreen` and `RemoteEweScreen` from `ewe.ui.compose`. Create the embedded core through generated bindings and pass the first-action function to the host. See `backends/foundation_ui_project/templates/android-app/`.                                                            |
| Browser | Import the public bootstrap and call `createApp` on the existing application mount. Boot the server-rendered document. See `backends/foundation_ui_native/tests/acceptance/hello/app/web/hello.js` and `backends/foundation_ui_project/templates/web-app/`.                                      |

Keep application startup in the ordinary entry point. Give tests that entry point with test-owned inputs.
Register the embedded action once on the real Rust core. Let the public host create its node store and apply the first frame.
On iOS, `EweScreen` draws the populated store. The starter owns the bridge and applies the first frame.
A bundled test frame bypasses the embedded action. Launch the ordinary application and observe its output externally.
The Android and iOS application bindings can expose the same Rust core and first-action function.

Enable the `desktop` feature of `foundation_ui_native` for macOS, Windows, or Linux.
GPUI is the Rust desktop window framework. Keep the Valtron runtime alive throughout its event loop.
Keep surfaces in GPUI entities and stream tasks with their mounted surface.
Apply asynchronous results through the entity context. A closed or unmounted surface stops receiving updates.
Use [Rust GPUI](../rust-gpui/SKILL.md) for pure GPUI frame phases, offscreen unmounting, layout, scrolling, and desktop performance rules.
Use [Rust Ewe UI](../rust-ewe-ui/SKILL.md) for `#![no_std]` headless components, `CompiledNativeTheme`, `NativePickerBackend`, and host contracts.
See `backends/foundation_ui_native/{Cargo.toml,src/desktop/host.rs}`.

Use the normal `ewe_ui new` and `ewe_ui build --target` commands for generated applications.
Let the application `build.rs` bundle the launch assets and package resources for the selected target.
See `bin/ewe_ui/README.md` and `backends/foundation_ui_project/templates/ui-application/build.rs`.

## Use one index action

Use the shared index entry point in the matching source checkout.

1. Implement `RenderPlatform` on `IndexView`. Use `#[index_view]` to supply omitted state and input types.
   Return the complete initial view through `index_content` in `web()`.
2. Use the default index action on every host. The defaults are `Scope::All` and `Origin::Host`.
   The existing `mobile` and `desktop` defaults delegate to `web` with the same context and interaction.
3. Use `NativeCore::open_index::<IndexView>()` on device.
   Register `foundation_ui_http::MediaHtmlRoute::new(render)` as the service index GET handler.
   Pass a request-aware renderer that returns `Html`. Use the shared index action when serving the same view.
   Use `.with_document(hello_document)` to add an application shell for HTML. Omit it to use the application view directly.
   The route selects HTML by default and Ewe frames for an explicit frame request. [Index route manual](https://github.com/ewe-studios/ewe_platform/blob/30ece70f75e5321ca8f8875533dd4dcfafa25f43/backends/foundation_ui_native/docs/usage/index.md#serve-a-negotiated-index)
4. Put `MountStream` in the named region that receives later updates. The stream has its own transport protocol.
5. Declare application element names with `id` and use named targets for later updates.
   Use the receiving view for default placement. The framework allocates node handles and stream positions.

Use the runtime and mobile libraries from the same source checkout.
The generated mobile starter still pins published packages that predate the read-only index hosts.
Verify the checkout's target before delivery. Check the release status in the linked manual.
For a read-only browser page, bootstrap the delivered document. It needs neither application WebAssembly nor manual view registration.

See `backends/foundation_ui_runtime/src/view/platform.rs`,
`backends/foundation_ui_native/tests/acceptance/hello/app/{application,server}.rs`, and
`backends/foundation_ui_http/src/{media_html,response,live_stream}.rs`.

## Keep execution origin out of rendering

A stream mount declares continuous updates to a named region.
Choose a server-only producer with `#[action(server)]`, a host-only producer, or both.
The host and its transport deliver updates to the declared mount.
The renderer never branches on execution origin.
On one platform, the same application state and presentation render identically from either producer.
Platform presentation can override the shared default.

For example, choose a server-only action when an update needs a service capability.
Keep the same named stream mount when a host producer can supply the same application state.

## Verify the behavior on real hosts

- Match each Gherkin step with one domain-specific language (DSL) call in the Rust scenario.
  The scenario calls the DSL. The DSL uses the protocol driver. Keep direct driver calls out of the scenario.
- Keep expected labels, order, and relationships in the DSL. Keep host startup, waiting, observations, and capture in drivers.

- Keep four boundaries stable:

| Part            | Owns                                                                       |
| --------------- | -------------------------------------------------------------------------- |
| Scenario        | User outcomes and calls to the DSL only.                                   |
| DSL             | Aliases, defaults, domain action order, expected values, and assertions.   |
| Protocol driver | Small typed host operations and typed observation evidence.                |
| Fixture         | Driver creation, fixture lifecycle, and optional asynchronous preparation. |

- Match each Gherkin step with one DSL call. Keep direct fixture and driver calls out of the scenario.
- Name driver operations by capability, not by the scenario's `Given`, `When`, or `Then` wording.
  Return named text, bounds, or other evidence for the DSL to check.
- A narrow confirmation operation may receive the DSL's expected value and return a typed result.
- Create the fixture once in the harness. Add `prepare(&mut self).await` only when setup needs asynchronous work on that fixture.
- Keep frames, numeric targets, asset paths, selectors, and response gates out of scenarios and DSLs.
- For an invoice, the DSL resolves the customer-name alias and currency default, sets the invoice sequence and expected total, and checks the result. The driver submits concrete inputs or confirms the expected invoice.
- For Hello, the fixture selects the host. The DSL expects both greetings and their order. The driver opens the view and returns named text and bounds from the selected window.
- Check change independence in two ways:
  1. Change a browser selector in the browser driver only. Keep the scenario and DSL unchanged, then run the same case.
  2. Change an expected greeting or a DSL default only. Keep the driver interface unchanged and update only the related outcome check.

- Give one shared scenario a row for each host with the same outcome. Run each named case with `--nocapture` and record its result and host.
- Read the named elements and their bounds in one selected window. Check its identity before and after an update.
  In Hello, check both greetings, with the local greeting above the server greeting and unchanged by the push.
- Use the desktop observation helper, iOS XCTest support, Android Screen, and browser locators. Capture screenshots separately when testing paint or layout.
- A label can remain exposed through accessibility while another view covers its pixels. Inspect the framebuffer when the claim is that text is fully visible.
- Observe the live subscription before publishing. A push uses the existing stream and requires no click or reload.
  Hello expects one initial request and one stream request, with the method and route for that host.

### Dual-layer behavior and visual acceptance architecture

Maintain two complementary acceptance layers across Desktop, Web, Android, and iOS:

1. **`foundation_ui` crate tests (`backends/foundation_ui/tests/acceptance/`)**: Maintain both behavior acceptance tests and visual acceptance tests across Desktop, Web, Android, and iOS.
   These tests prove that every reusable component works correctly and looks correct in isolation.
2. **`component_explorer` tests (`backends/foundation_ui/examples/component_explorer/tests/acceptance/` and `tests/visuals/`)**: Maintain both behavior acceptance tests and visual acceptance tests across all platforms.
   These tests validate every story, component-story scenario, explorer shell behavior (search, navigation, Back button, notifications, and Uniform Resource Locator (URL) routing), and composed gallery layout end-to-end.
3. **Shared enforcement across both layers**: Both layers enforce RED-before-fix, zero self-comparison, zero `#[ignore]`, live element-bounds cropping, and `OnDevice` and `ServerRendered` parity.
   Both layers also enforce Web Content Accessibility Guidelines (WCAG) AA contrast, surface separation, and fresh independent review.

### Visual acceptance testing (`tests/visuals/`)

Place visual acceptance tests in `tests/visuals/`, beside `tests/acceptance/`, separate from behavioral acceptance tests.
Run the visual suite with `cargo test --test visuals`.
Reuse the exact same platform drivers from `tests/infra/` across Desktop, Web, iOS, and Android.

```text
tests/
├── acceptance/                        # Behavioral acceptance tests
├── infra/                             # Shared platform drivers (Desktop, Web, iOS, Android)
└── visuals/                           # Visual acceptance tests (`cargo test --test visuals`)
    └── <story-or-component>/
        ├── android/
        │   ├── references/            # Committed PNG stills and animation frame sequences
        │   └── .scans/                # Gitignored captures, frames, and diff images
        ├── ios/
        │   ├── references/
        │   └── .scans/
        ├── web/
        │   ├── references/
        │   └── .scans/
        └── desktop-gpui/
            ├── references/
            └── .scans/
```

- **Per-platform co-located references (`references/`)**: Commit reference Portable Network Graphics (PNG) stills and animation frame sequences under each platform folder (`tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/references/`).
  For example, place alert references in `tests/visuals/alert/web/references/`, `tests/visuals/alert/ios/references/`, `tests/visuals/alert/android/references/`, and `tests/visuals/alert/desktop-gpui/references/`.
  Reviewers then see the exact visual contract beside each test.
  Connect these references directly to workbench stories and features that carry design assets.
- **Dual mobile reference sets**: Each mobile module carries two visual tests and two reference sets.
  - `android/mod.rs`: one test against `gpui-kit` references (`references/gpuikit-*`) and one test against Google Material 3 references (`references/material-*`).
  - `ios/mod.rs`: one test against `gpui-kit` references (`references/gpuikit-*`) and one test against Apple Human Interface Guidelines (HIG) references (`references/ios-*`).
- **Mandatory `OnDevice` and `ServerRendered` frame parity**: Drive real interactions on Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`).
  Each test launches the application, opens the component view, and scrolls to every section.
  Each test triggers interactive states such as opening popups, menus, dialogs, and sheets, typing filter queries, and selecting options.
  Verify both `OnDevice` and `ServerRendered` (`Remote`) modes in every test so neither mode drifts.
  Cover every platform theme: `Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`.
  Place widget interactions in shared renderers (`EweScreen.kt`, `Screen.swift`, `foundation-ui-frames.js`, `DesktopView`) with standard `EventId` dispatch.
  Never add mode-specific hacks to make one mode pass.
- **Crop by live element bounds, never blind screen coordinates**: Never hardcode guessed screen rectangles such as `VisualCrop::new(32, 240, ...)` for live captures.
  Read live element bounds (`bounds(id)` on mobile, or element selector capture on Web and Desktop).
  Crop the exact component and sub-element regions from those live bounds.
- **Cover every composed sub-element and state**: Do not rely on one full-page screenshot or closed-card captures.
  Open and capture every composed element that the component renders.
  Capture trigger, popup surface, search input, clear button, option rows, selected checkmarks, and group headers.
  Also capture disabled rows, icons, badges or chips, rich rows, footers, and empty states when present.
  This prevents local regressions from hiding inside full-page pixel counts.
- **Test every variant and every card, never one representative sample**: Exercise all expected interactions on every single variant and gallery card in `foundation_ui` and `component_explorer`.
  Test hover, tooltip, click or tap, drag, keyboard navigation, selection, dismissal, and replay or reset on each card.
  Cover every variant, such as every chart type in `Chart`, every picker variant in `DatePicker` and `ColorPicker`, and every popup variant in `Combobox`.
  Testing one sample card and assuming sibling variants work is forbidden.
- **Zero self-comparison visual tests**: Never read a reference PNG from disk and pass those same bytes into `assert_still_matches`.
  Offline reference-versus-itself checks are forbidden.
  Capture a real live screenshot from the running application and compare it against the reference.
- **Zero `#[ignore]` on live visual or acceptance tests**: Never add `#[ignore]` to Android, iOS, or Desktop live visual or acceptance tests.
  Gate each platform's live tests behind its explicit Cargo feature (`android-visuals`, `ios-visuals`, `desktop-visuals`, `android-acceptance`, `ios-acceptance`, `desktop-acceptance`).
  Running a platform suite then executes every live test with zero ignored tests.
- **Never mark compiled-only (`--no-run`) tests as `PASS`**: Compiling a test binary proves syntax only, not runtime behavior or visual correctness.
  For Ewe UI, visual testing, and general testing, a task or component passes only when tests execute live.
  Every target platform must run its tests live before you mark any component or task `PASS`.
- **Require live four-platform execution for `ewe-ui` components**: An `ewe-ui` component passes only when Desktop, Web, Android, and iOS tests run live.
  Both behavior and visual tests must execute live on each host.
  Run mobile tests with `foundation-ci mobile-test` using per-device locking on Android emulators and iOS simulators.
  Per-device locking runs mobile suites sequentially so concurrent runs never clobber shared devices.
- **Compare only against true golden references**: Every visual test compares live output only against the true golden reference.
  Android `Material` compares against audited Material Design 3 Figma references.
  iOS compares against audited Apple HIG Figma references.
  `GPUIKit` and Web compare against audited Desktop GPUI references.
  Never compare live output against a self-captured screenshot of its own previous output.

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

### Golden-first, red-before-fix, fresh-reviewer workflow

Follow this exact five-step order for every UI component across Desktop, Web, Android, and iPhone Operating System (iOS):

1. **Audit golden references first**: Verify every sliced reference PNG file for Android Material Design 3, iOS HIG, and Desktop Graphical Processing Unit Interface (GPUI) with an independent reviewer before any fix starts.
   Copy verified golden references into `tests/visuals/<component>/<platform>/references/`.
2. **Implement and wire tests first**: Plug every platform driver (`desktop`, `web`, `android`, `ios`) into the component's shared executable acceptance specification (`spec.rs`, `dsl.rs`, `protocol.rs`) at the `foundation_ui` crate level.
   Never duplicate component behavior specifications. Wire `tests/visuals/<component>/` into `tests/visuals/mod.rs`.
3. **Validate RED failure first on every platform**: Run the executable acceptance and visual tests against unfixed code on every target platform.
   Record exact failing assertions and SSIM or `DiffPct` mismatches before writing any fix.
4. **Fix to GREEN**: Implement fixes across Desktop, Web, Android, and iOS until shared executable acceptance and live element-bounded visual tests pass in both `OnDevice` and `ServerRendered` modes across all platform themes.
5. **Fresh independent reviewer gate**: Spawn a new reviewer agent with fresh context to inspect changes and re-run acceptance and visual tests.
   Require the reviewer to visually inspect rendered screenshots against golden references and return a strict PASS verdict before committing.

#### Golden reference provenance and baseline refresh

- **Never bootstrap golden visual references from the platform under test**: Never run `EWE_VISUAL_UPDATE_REFERENCES=1` to capture unverified Web, Android, or iOS output as its own golden reference.
  Self-captured baselines lock broken rendering into tests and let broken UI pass visual checks.
- **Enforce golden reference provenance**: Web and `GPUIKit` references must come from audited Desktop GPUI goldens or explicit owner-approved references.
  Android Material Design 3 references must come from the audited Material Design 3 Figma or mobile-references golden set.
  Use audited Desktop GPUI goldens for Android Material Design 3 only when no Material equivalent exists.
  iOS Apple HIG references must come from the audited Apple HIG Figma or mobile-references golden set.
  Use audited Desktop GPUI goldens for iOS Apple HIG only when no Apple HIG equivalent exists.
- **Ask the owner when reference provenance is unknown**: If you do not know the golden reference source for a component or variant, stop immediately.
  Ask the owner where to get or approve the true golden reference.
  Never self-capture a golden reference to make a test pass.
- **Inspect 100% of refreshed baselines**: An intentional, owner-approved theme or token change can refresh existing regression baselines.
  Inspect every single updated PNG file against the true golden reference before committing.
  Never inspect only a two-image sample when multiple baseline images change.

- **Stills and motions**: Compare static states as PNG stills with Structural Similarity Index Measure (SSIM) and pixel-diff via `foundation_ui_native::inspect::visual`.
  Compare motions, transitions, and animations as frame-by-frame PNG sequences or deterministic keyframes at controlled clock steps.
  Apply per-frame SSIM thresholds so motion regressions fail in code.
- **Gitignored `.scans/` output**: Write captured stills, animation frames, and diff images to each platform's `.scans/` directory (`tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/.scans/`).
  Add `.scans/` to `.gitignore` and never commit `.scans/`.
  Keep `.scans/` automatically when a visual test fails.
  Delete `.scans/` on passing runs by default. Retain them on pass only with `--keep-stills` or `EWE_VISUAL_KEEP_SCANS=1`.

### Visual comparison threshold

Enforce this visual verification gate on every visual comparison against a reference image:

- Require less than 1.0 percent differing pixels percentage (`DiffPct < 1.0%`).
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Enforce these thresholds by default on stills and on every animation frame.
- Fail any capture automatically when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every visual comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or UI acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

### Platform design contrast and surface separation standard

Enforce this permanent standard across the entire `component_explorer` and every component showcase and scenario on Desktop, Web, Android, and iOS.
See [the contrast and surface separation guide](../../references/skills/letseweui/references/contrast-and-surface-separation.md) for the full verification checklist.

- **Enforce tonal separation in every theme**: Every theme (`Material` Light/Dark, `AppleIos` Light/Dark, `GpuiKit` Light/Dark, Web Light/Dark) must separate four layers clearly.
  Keep distinct tonal steps between the page canvas background, showcase or scenario card boxes, nested component or message surfaces, and borders.
  Follow Material Design 3, Apple HIG, and `GPUIKit` (Light and Dark) surface hierarchy rules across all four platforms.
- **Meet WCAG AA contrast on every surface**: Normal text on any surface must reach a contrast ratio of at least `4.5:1` (`>= 4.5:1`).
  Large text, icons, and non-text UI boundaries must reach a contrast ratio of at least `3.0:1` (`>= 3.0:1`).
- **Fail and fix any `GPUIKit` or platform deviation**: Any `GPUIKit` (Light or Dark), `Material`, `AppleIos`, or Web token or surface can deviate.
  If a token or surface breaks `>= 4.5:1` text contrast, `>= 3.0:1` boundary contrast, or canvas-to-card-to-control separation, fail the test and fix it.
- **Run automated and visual contrast gates**: Automated contrast acceptance checks in `foundation_ui` and `component_explorer` must verify all ratios across all themes.
  Confirm RED failure before the fix and GREEN pass after the fix.
  Visual acceptance checks must reject washed-out surfaces or indistinguishable background-versus-box layers.

See `backends/foundation_ui_native/tests/acceptance/hello/hello_tests.rs` and the feature record in `.workbenches/ewe_desktop_ui/stories/01-render-hello/`.

## Keep the scenario stub at the transport boundary

- Prepare responses per scenario. Serve actual requests through the normal router and response writer. Render a fixture view or run a normal action. Use the framework writers to encode each response.
- Use the Foundation router and typed requests, responses, and channels. Reserve `/app/` for prepared routes in the Hello stub. Keep expected greetings and application logic outside the stub.
- Keep the shared router guard only for route lookup or registration. Release it before a handler runs or a stream waits.
- Verify normal missing-route and wrong-method behavior. Exercise new route registration while the application stream stays open.

See `backends/foundation_ui_native/tests/acceptance/hello/infra/stubs/server_stub.rs`.

### Current follow-up design

Check the story plan before relying on exchange history or an explicit stub shutdown method.
The design pairs requests with sent responses, keeps updates on their original stream entry, and records write state.
It closes streams and waits for server shutdown before discarding scenario state.
The proof covers overlapping exchanges and an empty next scenario. Treat these as acceptance criteria until the source and tests prove them.

For a historical example, see “Scenario exchange history and shutdown” in the earlier Hello plan.
Its repository path is `.workbenches/ewe_desktop_ui/stories/01-render-hello/server-demo-plan.md`.
Keep current feature technical plans in the story's `plans/` directory. Follow the [plan placement and link rules](../../references/skills/letsbegin/Coordinator.md#place-and-link-feature-plans).
