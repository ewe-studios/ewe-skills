# Ewe user interface (UI) architecture and theming

This guide covers `#![no_std]` headless components, build-time compiled themes, `NativePickerBackend`, and named rendering targets in `foundation_ui`, `foundation_theme`, and `foundation_ui_native`.

## Headless `#![no_std]` components in `foundation_ui`

Keep core UI components portable across desktop, WebAssembly (WASM), iOS, and Android:

- Compile `foundation_ui` components with `#![no_std]` and `extern crate alloc`.
- Keep state machines, keyboard intent, selection logic, and accessibility attributes inside `foundation_ui`.
- Keep platform windowing, graphics processing unit (GPU) drawing, and operating system (OS) dialogs out of `foundation_ui`.
- Never hard-code raw hex colors, pixel nudges, or platform-specific spacing inside headless components.

## Theme boundary and `CompiledNativeTheme`

Style resolution runs on the hot path of every native frame.
Never parse JavaScript Object Notation (JSON) theme files or Cascading Style Sheets (CSS) strings at runtime during rendering.
Never allocate `Vec`s or sort style properties per frame.

Compile theme definitions at build time in `foundation_theme` and `foundation_ui_native` into `CompiledNativeTheme`:

- **Static `phf::Map` lookup tables:** Resolve class names and semantic selectors in constant time (~4.8 nanoseconds per lookup) with zero heap allocation.
- **Pre-sorted `KnownProp` static slices:** Emit property lists in deterministic precedence order at build time so runtime resolution skips sorting.
- **`CalcOp` bytecode:** Pre-compile dynamic expressions (`calc(...)`, relative scales, spacing arithmetic) into compact bytecode operations.
- **`ThemeEvalContext`:** Evaluate `CalcOp` bytecode against live viewport width, height, font size (`rem_size`), and color scheme without string parsing.

When a theme token is missing, add the semantic role to `foundation_theme` and regenerate the compiled tables.
Do not bypass the theme boundary with literal colors in application views.

## Native platform dialogs via `NativePickerBackend`

Platform file pickers, folder pickers, color pickers, and date pickers differ across macOS, Windows, Linux, iOS, Android, and browsers.

- Define picker requests and typed results behind the `NativePickerBackend` trait.
- Inject the real host backend at the application entry point through the context bundle.
- Swap in a deterministic mock `NativePickerBackend` in unit and integration tests.
- Never invoke platform dialog application programming interfaces (APIs) directly from view code or `foundation_ui`.

## Named rendering targets and framework writers

- Declare every dynamic element or region with a stable `id` attribute.
- Use named targets for all updates, dialogs, filters, lists, and notifications.
- Never assign numeric node handles or numeric anchors in application, fixture, or example code.
  Only framework internals allocate numeric handles for rendering and event dispatch.
- If an operation lacks named targeting, add framework support instead of working around it with numeric handles.
- Use public Ewe UI rendering, message, and response writers for every wire frame; never construct frames by hand.
