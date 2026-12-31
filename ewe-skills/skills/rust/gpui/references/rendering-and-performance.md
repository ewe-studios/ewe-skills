# Rendering and performance in GPUI

This guide covers GPUI's frame pipeline, offscreen animation traps, retained boundaries, text shaping, culling, and the profiling loop.

## GPUI frame phases

GPUI draws each window frame in three sequential phases:

1. `request_layout`: Views run `render()` to produce an element tree, and elements create Taffy layout nodes.
2. `prepaint`: Taffy resolves element bounds, and elements register hitboxes, dispatch nodes, clip masks, and event listeners.
3. `paint`: Elements emit quads, text runs, paths, and sprites into the graphics processing unit (GPU) scene.

State flows in one direction through these phases: `request_layout` produces `RequestLayoutState`, and `prepaint` produces `PrepaintState` for `paint`.
Never mutate unrelated application state or call `cx.notify()` during `render()`, `prepaint()`, or `paint()`.

## Keep offscreen state alive, unmount element trees

Separate retained screen state from the mounted GPUI element tree:

- **Keep offscreen state alive in memory.**
  Hold an offscreen screen's `Entity<T>` or model state in the router or parent view.
  When the user returns to that screen, their selection, draft input, and data stay intact.
- **Unmount offscreen element trees and animations.**
  Do not include inactive tabs, hidden routes, collapsed panels, or offscreen showcase cards in the returned element tree.
  An offscreen screen must run zero `render`, `layout`, `paint`, and animation ticks until it becomes active again.
- **Run real background work in background tasks.**
  Put network input/output (I/O), periodic timers, and heavy computation in asynchronous or Valtron background tasks.
  Never drive background polling from GPUI's `render()` method or an `AnimationElement` loop.

In `ewe_platform`, mounting 84 showcase cards or hidden tabs simultaneously forces full layout, text shaping, and scene construction every frame.
Keeping only the active route mounted keeps idle central processing unit (CPU) usage near 0.2 percent and keeps random access memory (RAM) low.

## The `AnimationElement::request_layout` trap

In upstream GPUI (`crates/gpui/src/elements/animation.rs`), `.with_animation(...).repeat()` calls `window.request_animation_frame()` inside `Element::request_layout`.
Phase 1 (`request_layout`) executes before Taffy computes bounds and before clip masks exist in `prepaint`.
Because no clip mask exists in phase 1, every mounted repeating animation schedules another frame even when it sits completely offscreen.
On macOS, this drives continuous 60 to 120 frames per second (FPS) `CVDisplayLink` wakeups and high idle CPU usage.

Use one of three fixes:

1. **Unmount inactive routes and tabs.**
   Only mount elements that belong to the currently visible screen or tab.
2. **Virtualize long lists.**
   Use `gpui::list` or `gpui::uniform_list` so GPUI only renders and prepaints items in the visible viewport range.
3. **Gate custom repeating animations on viewport intersection.**
   In a custom `Element`, check `bounds.intersects(&window.content_mask().bounds)` during `prepaint` or `paint` before calling `window.request_animation_frame()`.

Always check `cx.reduce_motion()` before starting non-essential or repeating animations.

## Narrow dirty-tracking boundaries

GPUI tracks dirty views (`dirty_views`) per `Entity<T>` that implements `Render`.
When a view calls `cx.notify()`, GPUI schedules a redraw for that view and its ancestors along the window draw path.
Putting all unrelated application state into one root entity forces the entire window to re-render on every small change.

- Split independent high-frequency regions into dedicated child `Entity<T>` views.
- Use `AnyView::cached(style)` or `Entity::cached(style)` for expensive static subtrees whose outputs rarely change.
- Notify only the narrowest owning entity after a coherent state mutation.
- Avoid writing globals (`cx.global_mut`, `cx.update_global`) or notifying entities during `prepaint` or `paint` unless a value changed.
  Unconditional writes during drawing invalidate every reading view on every frame and defeat retained-subtree caching.
- Avoid reading fine-grained scroll offsets (such as `logical_scroll_top`) inside `render()` when a coarse check (such as `is_scrolled_to_end()`) suffices.

## Text shaping, culling, and layout invalidation

Text shaping and layout invalidation dominate frame cost on large documents and lists:

- **Keep shaping linear (`O(N)`).**
  Never re-query whole-line extents per font run inside a span loop across mixed Latin, Chinese/Japanese/Korean (CJK), and emoji clusters.
- **Share identical shaped text.**
  Deduplicate identical text and style runs within a frame so repeated labels shape once instead of once per row.
- **Skip unchanged input relayout.**
  When a single-line or fixed-height text input keeps the same dimensions and baseline after a keystroke, skip marking ancestor layout dirty.
- **Invalidate culling caches locally.**
  Tie scroll-column culling caches to the owning parent container so an unrelated sibling or header update never rescans thousands of list rows.
- **Keep Taffy nodes clean when measurements match.**
  Key cached text measurements by text content, font runs, style, width, and `window.rem_size()`.

## Per-frame allocation discipline

- Use `SharedString` (`&'static str` or `Arc<str>`) for text labels instead of cloning `String` per frame.
- Pre-allocate element state in `request_layout` or `prepaint`, not inside `paint`.
- Never clone large collections or strings solely to satisfy event closures; capture stable handles or indices.
- Measure before adding a cache, and include `window.rem_size()` in every layout-derived cache key.
- Invalidate cached text or row measurements only when text, style, width, or `window.rem_size()` changes.

## Telemetry and profiling loop

Every crate must use `tracing::{info!, debug!, warn!, error!, instrument}` for structured logs, traces, and metrics.
Add `#[tracing::instrument]` on key public functions, frame boundaries, and background tasks.
Do not use `println!`, `eprintln!`, or `dbg!` in library code.

Run all performance measurements on release builds (`--release`):

1. **CPU sampling on macOS:** Run `sample <pid> 5 -file /tmp/sample.txt` to inspect idle and active call stacks.
2. **Flamegraphs:** Run `samply record target/release/<binary>` to locate layout, shaping, and paint hotspots.
3. **Memory footprint:** Run `vmmap -summary <pid>` to inspect dirty memory, allocations, and GPU backing stores.
4. **Metal frame rate and idle sleep:** Launch with `MTL_HUD_ENABLED=1` on macOS.
   Confirm the Metal heads-up display (HUD) stops advancing frames when the interface is idle.
5. **Microbenchmarks:** Use Criterion (`cargo bench`) for pure hot paths such as `CompiledNativeTheme` lookup and expression evaluation.
6. **Before-and-after proof:** Record baseline and optimized medians on the same workload, hardware, and build flags.
