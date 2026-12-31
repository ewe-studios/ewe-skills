# Ewe user interface (UI) hosts and visual verification

This guide covers host boundaries across desktop, WebAssembly (WASM), iOS, and Android, plus the mandatory visual parity verification gate.

## Host boundaries

Keep startup inside each host's public entry point and keep execution origin out of rendering logic:

| Host | Public entry point and rules |
| --- | --- |
| Desktop (GPUI) | Enable `foundation_ui_native`'s `desktop` feature. Import from `foundation_ui_native::desktop`. Keep the Valtron runtime alive across GPUI's event loop. Mount surfaces in GPUI entities and apply asynchronous updates through `WeakEntity<T>`. |
| Browser and WASM | Serve negotiated HyperText Markup Language (HTML) or Ewe frames through `foundation_ui_http::MediaHtmlRoute`. Boot documents with `createApp`. Keep read-only pages free of application WASM. |
| iOS | Import `EweUI` and generated Rust core bindings. Use `LocalScreen` for embedded startup and `ServerScreen` for remote startup. Match library versions to the same source checkout. |
| Android | Import `LocalEweScreen` and `RemoteEweScreen` from `ewe.ui.compose`. Pass the generated embedded core and first-action function to the host. Match library versions to the same source checkout. |

Follow these cross-host invariants:

1. Return the complete initial view from the shared index action (`RenderPlatform` on `IndexView`).
2. Place `MountStream` in each named region that receives continuous updates.
3. Never branch renderer code on host producer versus server producer.
4. Keep offscreen screen state alive in memory while keeping inactive GPUI element trees and animations unmounted.
   See [Rust GPUI](../../gpui/SKILL.md) for desktop frame performance rules.

## Visual parity gate

Every visual comparison against a reference image must satisfy these default thresholds:

- **Differing pixels percentage (`DiffPct`):** Must be strictly under 1.00 percent (`DiffPct < 1.00%`).
- **Structural Similarity Index Measure (SSIM):** Must be at or above 0.990 (`SSIM >= 0.990`).

Follow this verification workflow on every visual change:

1. Drive real interactions on Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`): launch the application, navigate to the component, scroll to each section, and trigger interactive states.
2. Verify both `OnDevice` and `ServerRendered` modes across all platform themes (`Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`).
3. Never hardcode guessed screen rectangles (`VisualCrop::new(...)`); read live element bounds (`bounds(id)` on mobile, element selector capture on Web and Desktop) to crop the exact component and sub-element regions.
4. Never stop at closed-card captures or golden-versus-itself checks; open and capture every composed element (trigger, popup surface, search input, clear button, option rows, selected checkmarks, group headers, disabled rows, icons, badges or chips, rich rows, footers, and empty states).
5. Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
6. Fail the check automatically whenever `DiffPct >= 1.00%` or `SSIM < 0.990`.
7. Inspect framebuffer pixels directly when verifying visibility; an accessibility label alone does not prove text is uncovered.
8. Never mark a story or UI acceptance check `Pass` while any state violates `DiffPct < 1.00%` or `SSIM >= 0.990`.
