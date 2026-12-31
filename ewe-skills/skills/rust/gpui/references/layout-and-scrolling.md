# Layout and scrolling in GPUI

This guide covers GPUI flexbox layout rules, scroll ownership, list virtualization, stable element identity, and reduced motion.

## Flexbox layout and cross-axis defaults

GPUI uses Taffy for flexbox layout with Tailwind-style `Styled` methods (`flex()`, `flex_row()`, `flex_col()`, `gap_2()`, `p_4()`, `size_full()`).

Watch the cross-axis alignment difference between row and column helpers:

- A column (`div().flex().flex_col()`) uses flexbox's default `items_stretch()`, so children fill the column width.
- A row helper that sets `items_center()` (common `h_flex` pattern) centers children vertically on the cross axis.
  If you place a full-height column inside a centered row, that column takes its content height instead of the row height.
  When the column grows taller than the row, GPUI centers it and clips its header off the top edge.
- For a row of full-height panes (such as a sidebar and main content), always set `items_stretch()` on the row or `h_full()` on each pane.

```rust
div()
    .flex()
    .flex_row()
    .items_stretch()
    .size_full()
    .child(sidebar)
    .child(content)
```

## Release flex minimum sizes with `min_h_0()` and `min_w_0()`

In flexbox, an ordinary flexible child (`flex_1()`) keeps an automatic minimum size equal to its content size.
Without releasing that minimum, a child containing long text or a scrollable list expands past its parent instead of shrinking and scrolling.

- Apply `min_h_0()` to every flexible column child that contains vertical scrolling or truncated content.
- Apply `min_w_0()` to every flexible row child that contains horizontal scrolling or truncated text.
- Apply `min_h_0()` and `min_w_0()` on every intermediate wrapper `div()` between the flex container and the scroll pane.

## Single scroll owner and `overflow_*_scroll()`

Every scrollable region must have one clear scroll owner.

- Attach `overflow_y_scroll()`, `overflow_x_scroll()`, or `overflow_scroll()` to the element that owns the viewport.
- Place content padding inside the scroll owner, not on an outer wrapper that pushes the scrollbar away from the panel edge.
- Avoid accidental nested scroll containers on the same axis.

Watch the raw `overflow_*_scroll()` sizing rule:

- A raw `overflow_*_scroll()` element computes its scroll range from the layout bounds of its direct children only.
- A direct child with `size_full()`, `h_full()`, or `w_full()` on the scrolled axis resolves to the pane size.
  Its scroll range collapses to zero, so GPUI clips the content without scrolling.
- Keep the direct child inside `overflow_*_scroll()` content-sized (for example `div().flex().flex_col()` without `h_full()` or `size_full()`).

## Virtualize long lists

Never render hundreds or thousands of rows with `.children(...)` inside a scrolling `div()`.
Every mounted child runs `request_layout`, text shaping, `prepaint`, and `paint` even when offscreen.

- Use `gpui::uniform_list` when all rows share the same fixed height.
- Use `gpui::list` with `ListState` when rows have variable heights.
- Keep source data, filtering, selection, and scroll state separate from row rendering.
- Return only the visible range from the list render closure, and avoid cloning full datasets per frame.
- Invalidate cached variable row measurements when viewport width, font metrics, or `window.rem_size()` changes.

## Stable domain `ElementId` and `ScrollKey`

An `ElementId` gives an element stable identity across frames.
GPUI requires `.id(...)` on any `div()` that handles mouse events, tracks hover or active state, or stores element-keyed state (`window.use_keyed_state`).

GPUI builds a `GlobalElementId` by chaining parent `ElementId` values down the tree.
IDs must be unique within the same stateful parent scope.

- Derive `ElementId` from stable domain identifiers (for example `("row", item.id)` or `SharedString`).
- Never derive `ElementId` from a mutable list index when items can insert, delete, or reorder.
- Never generate a random or per-frame counter `ElementId` inside `render()`.
- Preserve scroll offsets across view or route swaps with stable `ScrollKey` and `ScrollHandle` values owned outside the transient element tree.

## Stacking order without `z_index`

GPUI's `Styled` trait does not provide a general `z_index` method.
Control visual stacking with four mechanisms:

1. Parent-child composition.
2. `relative()` on the anchor container and `absolute()` on the overlay child.
3. Sibling render order, where later siblings paint above earlier siblings.
4. `deferred(...)` when an overlay must paint above surrounding clipping or sibling subtrees.

## Respect reduced motion

Check `cx.reduce_motion()` before animating scroll transitions, layout shifts, or decorative effects.
When reduced motion is active, jump directly to the target state or use a minimal non-disorienting opacity change.
