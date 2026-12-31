# Build cross-platform Rust Ewe user interfaces

Use `rust-ewe-ui` when you build or update components, themes, or hosts in `foundation_ui`, `foundation_ui_native`, or `foundation_theme`.
Provide the target crate, component or screen, target hosts, and any visual reference.

> Use `rust-ewe-ui` to add a headless date picker component in `foundation_ui` and wire `NativePickerBackend` on desktop.

## Build and verify the component

1. Implement headless state, accessibility semantics, and events in `foundation_ui` with `#![no_std]` compatibility.
2. Define semantic tokens in `foundation_theme` and compile them into `CompiledNativeTheme` at build time.
3. Route platform dialogs through `NativePickerBackend` instead of calling operating system (OS) application programming interfaces (APIs) directly.
4. Target updates with named `id` attributes and public framework writers, never numeric handles or hand-built frames.
5. Verify desktop, browser, iOS, and Android host contracts through public entry points.
6. Prove visual parity with `DiffPct < 1.00%`, `SSIM >= 0.990`, and a three-panel heatmap.

See [Rust GPUI](../gpui/SKILL.md) for desktop GPUI performance and [Build Ewe user interface applications](../../letseweui/SKILL.md) for end-to-end host tests.

See the [skill instructions](SKILL.md), [architecture and theming](references/architecture-and-theming.md), and [hosts and verification](references/hosts-and-verification.md).
