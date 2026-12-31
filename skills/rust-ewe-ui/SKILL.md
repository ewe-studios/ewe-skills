---
name: rust-ewe-ui
description: Build cross-platform Ewe user interfaces with foundation_ui, foundation_ui_native, and foundation_theme. Covers no_std headless components, compiled themes, native pickers, named targets, visual parity, and host rules.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Rust Ewe user interface (UI)

Use this skill when you build cross-platform interfaces with `foundation_ui`, `foundation_ui_native`, and `foundation_theme` in `ewe_platform`.
Pair this skill with [Rust GPUI](../rust-gpui/SKILL.md) for desktop GPUI mechanics and [Build Ewe user interface applications](../letseweui/SKILL.md) for starter wiring and acceptance checks.

## Component and theme boundaries

1. Keep `foundation_ui` headless components `#![no_std]`-compatible with `alloc`.
   Separate state, behavior, accessibility attributes, and interaction contracts from platform rendering.
2. Keep visual tokens inside `foundation_theme`.
   Do not hard-code product colors, radii, or spacing literals inside headless components or application screens.
3. Compile native themes at build time into `CompiledNativeTheme`.
   Use static `phf::Map` lookup tables, pre-sorted `KnownProp` slices, `CalcOp` bytecode, and `ThemeEvalContext`.
   Never parse JavaScript Object Notation (JSON) or Cascading Style Sheets (CSS) strings per frame at runtime.
4. Route native platform pickers (file, directory, color, date) through `NativePickerBackend`.
   Keep platform dialogs behind the backend trait so headless logic stays testable without a host window.

## Named rendering targets and wire frames

- Declare every application update region with an explicit `id` attribute.
- Never assign numeric node handles or numeric anchors in application or example code.
  Only framework internals allocate numeric handles for rendering and event dispatch.
- Use public Ewe UI rendering, message, and response writers for every wire frame.
  Never construct wire frames by hand in application or fixture code.
- Keep execution origin out of rendering.
  A view renders the same presentation from a host producer or a server producer.

## Multi-host delivery rules

- **Desktop (GPUI):** Enable the `desktop` feature on `foundation_ui_native`.
  Keep the Valtron runtime alive across GPUI's event loop and apply stream frames through `WeakEntity<T>`.
- **Browser and WebAssembly (WASM):** Boot server-rendered documents with the public bootstrap and `createApp`.
  Keep read-only pages free of unnecessary application WASM.
- **iOS and Android:** Load the shared Rust core through generated bindings (`LocalScreen`/`ServerScreen` on iOS, `LocalEweScreen`/`RemoteEweScreen` on Android).
  Match mobile libraries to the same source checkout as the Rust core.

## Visual parity gate

Enforce strict visual verification on every component or screen comparison against a reference image:

- Require differing pixels percentage (`DiffPct`) under 1.00 percent (`DiffPct < 1.00%`).
- Require Structural Similarity Index Measure (SSIM) at or above 0.990 (`SSIM >= 0.990`).
- Fail any capture automatically when `DiffPct >= 1.00%` or `SSIM < 0.990`.
- Drive real interactions on Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`), and verify both `OnDevice` and `ServerRendered` modes across all platform themes (`Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`).
- Never hardcode guessed screen rectangles (`VisualCrop::new(...)`); crop captures using live element bounds (`bounds(id)` on mobile, element selector capture on Web and Desktop).
- Open and capture every composed sub-element and state (never only closed cards or golden-versus-itself checks), and render a three-panel `Reference | Actual | Visual Diff` heatmap.

## Reference guides

- [Architecture and theming](../../references/skills/rust/ewe-ui/references/architecture-and-theming.md): `#![no_std]` headless components, `CompiledNativeTheme`, `CalcOp`, `ThemeEvalContext`, `NativePickerBackend`, and named targets.
- [Hosts and verification](../../references/skills/rust/ewe-ui/references/hosts-and-verification.md): Desktop, WASM/browser, iOS, and Android host boundaries and the visual parity gate.
