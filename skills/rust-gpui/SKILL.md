---
name: rust-gpui
description: Build and optimize pure GPUI desktop interfaces in Rust. Covers GPUI frame phases, entity dirty-tracking, offscreen unmounting, AnimationElement traps, text shaping, layout, scrolling, and profiling.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Rust GPUI interface and performance

Use this skill when you build or optimize a pure `gpui` desktop user interface (UI) in Rust.
GPUI is a hybrid immediate-mode and retained-mode, graphics processing unit (GPU)-accelerated UI framework for Rust.
Pair this skill with [Rust Ewe UI](../rust-ewe-ui/SKILL.md) for `foundation_ui` integration and [Let's improve](../letsimprove/SKILL.md) for performance budgets.

## Core architecture rules

1. Choose the narrowest GPUI register for each unit:
   - Use `RenderOnce` with `#[derive(IntoElement)]` for stateless, value-like elements.
   - Use `Entity<T>` with `Render` for retained state, focus, subscriptions, asynchronous work, and narrow dirty-tracking boundaries (`dirty_views`).
   - Use the low-level `Element` trait only when custom layout, measurement, hitboxes, or direct painting require it.
2. Keep offscreen screen state alive in memory (`Entity<T>` or model state) so returning preserves user state.
3. Unmount the rendered element tree and animations of every offscreen screen or inactive tab.
   An offscreen screen must run zero `render`, `layout`, `paint`, and animation ticks until the user returns to it.
4. Move real background work (network input/output (I/O), timers, and heavy computation) into background executor tasks.
   Never run background work inside GPUI's `render` method or an `AnimationElement` loop.
5. Never mutate state or call `cx.notify()` unconditionally inside `render()`.
   Batch related state updates outside `render()` and call `cx.notify()` once per coherent change.

## High-impact performance rules

- **Avoid the `AnimationElement::request_layout` trap.**
  GPUI's `.with_animation(...).repeat()` calls `window.request_animation_frame()` during phase 1 (`request_layout`), before clip masks exist.
  Offscreen repeating animations still drive 60 to 120 frames per second (FPS) `CVDisplayLink` redraws and burn central processing unit (CPU) cycles.
  Mount only active routes, virtualize long lists with `gpui::list` or `gpui::uniform_list`, or gate repeating frame requests on `bounds.intersects(&window.content_mask().bounds)` in `prepaint` or `paint`.
- **Keep inactive views out of the element tree.**
  Never mount hidden tabs, collapsed sections, or large card galleries simultaneously.
  Unmount inactive subtrees so idle CPU usage stays near 0.2 percent and random access memory (RAM) stays low.
- **Keep text shaping and culling linear.**
  Share identical shaped text runs, avoid quadratic font-run extent scans across mixed scripts and emoji clusters, and invalidate culling caches locally per parent.
- **Honor reduced motion.**
  Check `cx.reduce_motion()` before starting non-essential transitions or repeating animations.

## Layout and scrolling rules

- **Check cross-axis flex defaults.**
  Row helpers that center children (`items_center()`) clip tall column headers unless the row sets `items_stretch()` or the column sets `h_full()`.
- **Release flex minimum sizes.**
  Apply `min_h_0()` and `min_w_0()` to flexible children that wrap scrollable or overflowing content.
- **Keep one scroll owner per viewport.**
  Avoid accidental nested scroll containers.
  Keep scrolled children content-sized inside raw `overflow_*_scroll()` panes because `size_full()` or `h_full()` collapses the scroll range to zero.
- **Use stable domain identity.**
  Assign stable domain `ElementId` values to rows, tabs, and stateful controls.
  Preserve scroll positions across view swaps with stable `ScrollKey` or `ScrollHandle` values.

## Telemetry and profiling loop

Use `tracing::{info!, debug!, warn!, error!, instrument}` for structured logs, traces, and metrics.
Measure release builds before and after every optimization:

1. Profile CPU hotspots on macOS with `sample` or `samply`.
2. Inspect memory footprint and allocations with `vmmap`.
3. Verify GPU frame rate and idle sleep with `MTL_HUD_ENABLED=1`.
4. Pin hot-path latencies with Criterion microbenchmarks.
5. Verify visual parity and behavior against the baseline before delivery.

## Reference guides

Load the specific reference guide that matches your task:

- [Rendering and performance](../../references/skills/rust/gpui/references/rendering-and-performance.md): GPUI frame phases, `AnimationElement` offscreen trap, offscreen unmounting, text shaping, culling, and profiling commands.
- [Layout and scrolling](../../references/skills/rust/gpui/references/layout-and-scrolling.md): Flexbox cross-axis defaults, `min_h_0()` / `min_w_0()`, scroll ownership, virtualization, `ElementId`, `ScrollKey`, and reduced motion.
- [State and lifecycle](../../references/skills/rust/gpui/references/state-and-lifecycle.md): Contexts, `RenderOnce` vs `Entity<T>`, re-entrancy rules, `WeakEntity`, actions, focus, concurrency, and GPUI tests.
