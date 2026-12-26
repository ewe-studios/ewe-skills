# State and lifecycle in GPUI

This guide covers GPUI contexts, `RenderOnce` versus `Entity<T>`, re-entrancy rules, weak handles, actions, focus, Valtron concurrency, and GPUI testing.

## GPUI contexts and argument order

GPUI passes context references (named `cx`) to access application state, entities, and system services:

| Type | Role |
| --- | --- |
| `App` | Root application context. Owns all entities and globals. |
| `Context<T>` | Entity-scoped context for `Entity<T>`. Dereferences to `App`. Adds `notify()`, `emit()`, `observe()`, `subscribe()`, and `listener()`. |
| `Window` | Window-scoped state (not a context). Manages focus, actions, bounds, hitboxes, element state, and animation frames. |
| `AsyncApp` | Static-lifetime asynchronous context from `cx.spawn(...)`. Entity calls return `Result` because the app can close. |
| `AsyncWindowContext` | Static-lifetime asynchronous context with window access from `cx.spawn_in(window, ...)`. |
| `TestAppContext` | Test context for `#[gpui::test]` that panics on missing app or window state and drives simulated input. |

Follow GPUI's standard parameter order: pass `window: &mut Window` before `cx: &mut Context<Self>` (or `&mut App`), and pass callbacks after `cx`.
Never store `&mut Window`, `&mut App`, or `&mut Context<T>` beyond the function call.
Retain typed handles (`Entity<T>`, `WeakEntity<T>`, `FocusHandle`, `ScrollHandle`, or domain identifiers) instead.

## Choose `RenderOnce`, `Entity<T>`, or `Element`

- **Use `RenderOnce` with `#[derive(IntoElement)]`** when the caller supplies all inputs and the component needs no retained state between frames.
  `RenderOnce::render(self, window: &mut Window, cx: &mut App)` consumes `self` and avoids entity allocation overhead.
- **Use `Entity<T>` with `Render`** when a component owns retained state, focus, subscriptions, or asynchronous tasks.
  Also use `Entity<T>` to isolate a narrow dirty-tracking boundary (`dirty_views`).
  Create child entities once in constructors or state transitions, never inside `render()`.
- **Use `Element`** only for low-level primitives that need direct control over `request_layout`, `prepaint`, `paint`, hitboxes, or canvas drawing.

## Preserve offscreen entity state without mounting views

When the user switches away from a screen or tab:

1. Keep the screen's `Entity<T>` or model state alive in memory so returning preserves state without reloading.
2. Remove the screen's rendered element tree from the active window tree.
3. Stop or unmount all UI animations belonging to that screen.
4. Run background work in background executor tasks, never inside `render()` or `AnimationElement`.

## Avoid re-entrancy panics

GPUI exclusively locks an entity for the entire duration of its `update()` or `render()` pass.
Reading or updating the same entity while its lock is active panics immediately.

- Never call `entity_a.read(cx)` or `entity_a.update(cx, ...)` from inside `entity_a`'s own `update()` or `render()`.
- Remember that `cx.defer_in(window, |this, window, cx| ...)` re-acquires the entity lock before running the closure.
  Mutate the entity through the provided `&mut this` parameter instead of calling `handle.update(cx, ...)`.
- Do not call `other_entity.read(cx)` inside a child render callback if `other_entity` may already be locked in an outer render pass.
  Copy a lightweight snapshot before rendering and read that snapshot inside the callback.
- Inside `entity.update(cx, |state, inner_cx| ...)`, always use `inner_cx`, never the outer `cx`.

## Weak references, subscriptions, and notifications

- **Break retain cycles with `WeakEntity<T>`.**
  Use `cx.entity().downgrade()` in callbacks, asynchronous tasks, and child-to-parent references so closed views drop cleanly.
- **Keep subscriptions alive explicitly.**
  `cx.observe(...)` and `cx.subscribe(...)` return a `Subscription` that unregisters when dropped.
  Store subscriptions in a `_subscriptions: Vec<Subscription>` field on the owning entity, or call `.detach()` only when the lifetime matches the entity.
- **Notify cleanly.**
  Call `cx.notify()` once after mutating fields that affect rendering.
  Never mutate state or call `cx.notify()` unconditionally inside `render()`; that creates a continuous redraw loop.
  Emit semantic events with `impl EventEmitter<MyEvent> for MyEntity {}` and `cx.emit(event)`.

## Actions, key contexts, and focus

GPUI routes keyboard input through focus paths and key contexts:

- Define unit actions with `actions!(namespace, [MoveUp, MoveDown])` or structured actions with `#[derive(Action)]`.
- Attach `.key_context("name")` and `.on_action(cx.listener(Self::handle_action))` to the focused container.
- Retain a `FocusHandle` in the owning entity with `cx.focus_handle().tab_stop(true)` and bind it via `.track_focus(&self.focus_handle)`.
- Do not request focus unconditionally inside `render()`.
- Trap focus inside modal overlays and restore the previous valid focus target on dismissal.
- Register keybindings with `cx.bind_keys(...)` before calling `cx.set_menus(...)`, because menu construction snapshots the active keymap.

## Concurrency and Valtron integration

All GPUI entity access and UI rendering run on one foreground thread.

- Use `cx.spawn(async move |this, cx| ...)` for foreground asynchronous work (`this: WeakEntity<T>`, `cx: &mut AsyncApp`).
- Use `cx.background_spawn(async move { ... })` or a Valtron background task for CPU-intensive work, blocking I/O, and network streams.
- Every `Task<R>` cancels when dropped.
  Await the task, store it in a struct field to tie cancellation to the entity lifetime, or call `.detach()` / `.detach_and_log_err(cx)`.
- Attach a monotonic revision number to asynchronous requests and discard stale results if state changed while the task ran.
- In `foundation_ui_native::desktop`, keep the Valtron runtime alive throughout GPUI's event loop.
  Apply stream frames through `WeakEntity<T>` on the GPUI foreground context so closed surfaces stop receiving updates cleanly.

## Testing GPUI code

Test at the lowest layer that proves the behavior:

1. Pure Rust unit tests for state machines, theme bytecode evaluation, and geometry.
2. `#[gpui::test]` with `TestAppContext` for entities, subscriptions, events, and asynchronous tasks.
3. `VisualTestContext` for layout, focus, keyboard actions, and pointer interaction.

In GPUI tests, use `cx.background_executor().timer(duration).await` instead of `smol::Timer::after(...)`.
GPUI's test scheduler tracks its own executor timers during `run_until_parked()`, while external timers can stall test pumping.
