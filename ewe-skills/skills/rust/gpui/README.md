# Build and optimize pure Rust GPUI interfaces

Use `rust-gpui` when you build or optimize a pure GPUI desktop user interface (UI) in Rust.
Provide the target crate, screen or component, observed behavior, and any performance budget.

> Use `rust-gpui` to diagnose high idle central processing unit (CPU) usage on a desktop screen and keep inactive routes unmounted.

## Build and verify the interface

1. Select `RenderOnce` for stateless elements and `Entity<T>` for retained state and narrow dirty-tracking boundaries.
2. Keep offscreen screen state alive in memory, but unmount its rendered element tree and animations.
3. Move network calls, timers, and heavy work into background executor tasks.
4. Use stable domain `ElementId` values and virtualize long lists with `gpui::list` or `gpui::uniform_list`.
5. Enforce single scroll ownership, `min_h_0()` / `min_w_0()` flex shrinking, and `cx.reduce_motion()`.
6. Instrument key paths with `tracing` and verify release builds with `sample`, `vmmap`, `MTL_HUD_ENABLED=1`, `samply`, and Criterion.

Expect low idle CPU usage, clean frame separation, and comparable before-and-after measurements on release builds.
See [Rust Clean Code](../SKILL.md) for general Rust standards and [Let's improve](../../letsimprove/SKILL.md) for measurement budgets.

See the [skill instructions](SKILL.md), [rendering and performance](references/rendering-and-performance.md), [layout and scrolling](references/layout-and-scrolling.md), and [state and lifecycle](references/state-and-lifecycle.md).
