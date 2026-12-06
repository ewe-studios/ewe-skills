> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Layout

Layout turns product priority into reading order, grouping, rhythm, and usable
space. Diagnose the structural problem before moving boxes.

## Use it when

- The task is to fix structure inside an established visual world: reading
  order, grouping, rhythm, density, or adaptation.

## Do not use it when

- The request replaces the visual world. Identity replacement belongs to
  [new-work.md](new-work.md).
- The surface is native. Follow [ios.md](ios.md) or [android.md](android.md)
  for navigation, insets, adaptation, and touch targets.

## What layout means by mode

- **Persuade and Experience:** composition may be asymmetric, fluid, or
  intentionally disruptive when the selected world earns it.
- **Operate and Read:** predictable structure, stable density, and navigable
  linearity are affordances.

## Procedure

### 1. Run two isolated assessments

When a sub-agent is available and permitted, run the two assessments
independently. Otherwise run them yourself in this order. Keep mechanical
evidence out of the first assessment.

**Layout assessment.** Inspect representative states and viewports. Answer
every question with rendered or source evidence:

- **Reading order:** apply the squint test. With detail blurred, can you still
  identify the primary element, the secondary element, and the major groups in
  order?
- **Grouping:** are related items close and distinct groups separated, or are
  containers compensating for weak proximity?
- **Rhythm:** do tight and generous intervals create a deliberate cadence, or is
  one spacing value repeated until everything has equal weight?
- **Structure:** does the topology match the content and the task? Are repeated
  cards, columns, or sections genuinely equivalent, or merely a framework
  default?
- **Density:** does the amount of information per region fit use frequency,
  decision complexity, and the visitor mode?
- **Adaptation:** at narrow, intermediate, wide, zoomed, and localized states,
  what reorders, collapses, wraps, scrolls, or remains fixed? Do the Document
  Object Model (DOM) order and focus order still agree with the visual order?
- **Extremes:** do long content, empty states, overlays, sticky elements, safe
  areas, and small touch targets expose structural failures?

**Mechanical scan.** Run:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The layout scan is the check set in the Evidence section. Judge the layout
findings from that set.

Also inspect arbitrary spacing, overflow, stacking, and container behavior the
detector cannot resolve. Synthesize both passes before editing. A clean scan
cannot prove hierarchy or rhythm.

### 2. Set the spatial thesis

Before editing, name:

- the primary reading or task path;
- what belongs together and what must separate;
- which element leads and which supports;
- the intended density and spacing rhythm;
- how the structure changes across containers, viewports, input modes, and
  content extremes.

Choose the simplest structural model that expresses those relationships. Use
layout primitives according to the relationships they control, and name
reusable spacing and container roles semantically.

### 3. Apply

- Group by meaning. Use proximity before adding containers or decoration.
- Create rhythm through deliberate contrast between tight and generous
  intervals.
- Use a documented spacing scale rather than one-off values. A 4-unit base
  usually provides the useful middle steps that an 8-only scale misses.
- Let hierarchy follow product priority, not framework defaults.
- Keep distinct content visually distinct without turning every group into an
  isolated component.
- Make responsive behavior structural: reorder, collapse, reflow, or reveal
  based on what remains important.
- Prefer container-aware components when the same component appears in
  different contexts.
- Use `gap` for sibling rhythm when it expresses the relationship more directly
  than child margins.
- Keep touch targets usable even when their visible marks are small.
- Use depth only when it clarifies state or hierarchy.
- Make optical corrections only after inspecting the rendered result.

Variation is not a goal by itself. Repetition should support recognition. Break
it only when content or priority changes.

### 4. Verify

- The squint test still reveals the primary, secondary, and major groups in
  order.
- The reading and task path stays clear at every supported size.
- Related content groups naturally. Unrelated content does not blur together.
- Tight and generous spacing create intentional rhythm instead of monotonous
  repetition.
- Density matches use frequency and content complexity.
- Long text, empty states, localization, zoom, and dynamic content do not break
  the structure.
- Keyboard, touch, and assistive-technology order agree with the visual order.
- The final mechanical scan has no unexplained findings.

Answer each item with rendered or source evidence, then rerun the scan. Do not
substitute a bare "yes" for verification.

When the structure holds, hand off to [polish.md](polish.md) for the final
pass.

## Evidence to collect

Run the mechanical scan above and keep the raw result. The layout scan is this
check set. A reader who has no runner can implement each check from the
numbered algorithm and the embedded code below. The full per-check spec,
examples, and fallback scripts live in `../checks/`.

### The layout checks

1. `nested-cards` (warning). Fail a card whose ancestor is also a card, when
   the two do not share edges or corners. Cards inside cards are depth for
   depth's sake. The authoritative predicate is `is_card_like_dom`. A box is
   card-like when it casts a shadow or is rounded, and it paints an edge on
   at least three sides or a fill that differs from the surface under it.
   - A shadow counts when a layer has alpha 0.05 or more and a non-zero
     offset, blur, or spread.
   - A box is rounded when any corner radius is above 0.
   - A painted edge is a border at least 0.5 px wide in a drawing style
     (not `none` and not `hidden`) with color alpha 0.05 or more, or an
     outer shadow layer with alpha 0.05 or more that reaches at least 1 px
     past the box on that side. Where the surface under the box is readable,
     a border counts only when its composited color moves one channel 8 or
     more from that surface.
   - A fill differs when a background image is present, or when the
     composited fill color moves one channel more than 3 from the surface
     under it. When the surface cannot be read, any fill that is not
     transparent differs.
   - A single edge is a divider, not a card.
   The inner card must also show a border or a shadow: the same shadow test,
   or a border on any side that is at least 0.5 px wide, draws, and has
   color alpha 0.05 or more. A rounded box that paints only a fill is not an
   inner card, but it can still be the card-like ancestor.
   The ancestor and inner spans count as shared when the inner run is within
   1.5 px of the ancestor's padding box (its rectangle inset by each border
   width) on at least three sides; that is a header band or footer strip, not
   a nested card. A tile that runs along two adjacent edges is also shared,
   unless a clipping box between the two cuts the corner. Skip `absolute` and
   `fixed` boxes, popovers, labels, fields, media frames, control strips,
   dialog cards, and page frames. Pass when no card has a card-like ancestor.
   The full per-check spec is in
   [../checks/check-nested-cards.md](../checks/check-nested-cards.md).
2. `text-overflow` (warning). Fail content that renders wider than its
   container and does harm: a clipping ancestor cuts it off, it runs into
   another box, or it reaches the viewport edge. The spill floor is 16 px, or
   0.25 em when the text meets a boundary.
3. `clipped-overflow-container` (advisory). Fail an `overflow: hidden` or
   `clip` container that wraps an absolutely-positioned child, which cuts off
   tooltips, menus, and popovers.
4. `line-length` (warning). The same rule as in [typeset.md](typeset.md): fail
   a reading block when 2 or more rendered lines exceed `lineMax + 5` (85 with
   the default 80).
5. `heading-rhythm` (warning). Fail a heading whose space above is clearly
   smaller than its space below, or even with it while the block above ends
   in running prose. Only `h2`, `h3`, and `h4` qualify, and only when the
   gap below the heading is from 6 px to `MAX_BELOW_PX` (160 px) inclusive.
   A gap below 6 px or above 160 px skips the heading.
   `CARD_EXEMPT_HEIGHT` (200 px) enters as a structural exemption. Walk from
   the heading's parent up to, but not including, `body`. If any card-like
   ancestor has a rendered height under 200 px, the heading is exempt.
   Crowded means `above < below * 0.75` and `below - above >= 12`.
   Even under prose means not crowded, `above <= below + 0.5`, and the block
   above ends in running prose. Running prose is at least 80 characters on at
   least 2 rendered lines, set no larger than 1.25 times the body text size,
   spanning at least half the heading's width, and not a heading.
   The page reports only when at least 2 headings qualify, and it reports one
   finding per qualifying heading.
6. `skipped-heading` (warning). Fail a heading level that jumps, such as `h1`
   then `h3` with no `h2`.
7. `monotonous-spacing` (warning). Collect padding, margin, gap, and Tailwind
   spacing samples; convert rem by 16 and Tailwind by 4, and round to the
   nearest 4 px. Pass under 10 samples. Fail when the dominant rounded value
   is above 60 percent of the samples, the distinct positive values are at
   most 3, and the dominant value is not 0.
8. `cramped-padding` (warning). Fail text too close to its container edge. The
   measured shape uses a vertical floor `max(4, fontSize * 0.3)` and a
   horizontal floor `max(8, fontSize * 0.5)`; a side is cramped when both the
   declared padding and the measured inset sit under the floor. The flush
   shape charges a wrapper whose children's text lands flush against a visible
   boundary with padding under 2 px.
9. `body-text-viewport-edge` (warning). Fail body text closer than the gutter
   floor to a viewport edge: 16 px, or 12 px on a viewport 480 px or narrower.
   Stand down inside a `nav`, a site header, a filled or positioned element,
   or an animating one.
10. `first-viewport-column-overflow` (warning). Fail an opening row where one
    column's content runs past 1.4 times the viewport height (140 percent)
    while its sibling fits one viewport.
11. `edge-flush-cards` (warning). Fail cards inside a scroller or tab panel
    that sit flush against the container edge at rest while the other side
    keeps a gutter. A card counts when its rectangle is at least 80 by 40 px,
    its nearest scrolling owner is this scroller, it is not a table part, and
    it paints a face or an edge: a background color with alpha above 0.5, or
    at least two borders with width above 0.
    The scroller must have `overflow-x: auto` or `scroll`, overflow by more
    than 8 px (`scrollWidth > clientWidth + 8`), measure at least 120 by
    60 px, and sit no more than two viewport heights below the page top.
    At rest means `scrollLeft <= 4`; a scroller scrolled past 4 px passes.
    The content edge is `rect.left + clientLeft` on the left, and
    `contentLeft + clientWidth` on the right. The left gutter is
    `card.left - contentLeft`; the right gap is `contentRight - card.right`.
    A card is flush right when `leftGutter >= 6`, `rightGap < 8`, and
    `rightGap > -24`. It is not flush when `rightGap >= 0` and its right inset
    from the viewport edge is 12 to 48 px, because it then sits in the page's
    own gutter. The page inset is 0 when a scroller or panel edge within 2 px
    draws a fill, border, image, or shadow there. A card is flush left with
    the mirrored test. The row needs
    at least two cards side by side: `firstRight <= lastLeft + 1`. Report one
    finding per scroller, naming the worst card, which has the smallest gap.
    The full per-check spec is in
    [../checks/check-edge-flush-cards.md](../checks/check-edge-flush-cards.md).
12. `content-hidden-at-rest` (error). Fail when at least 30 percent of the
    page text, at least 150 characters out of at least 200, stays at opacity 0
    or hidden after every reveal handler ran.
13. `text-occlusion` (warning). Fail text painted under an opaque element or a
    second text run, so part of it cannot be read.

### Embedded source

The code that turns a scope into a check set, then the decisive function per
check. The path and line range name the source.

```rust
// crates/foundation/src/registry.rs:812-844
pub fn rule_scopes() -> Vec<&'static str> {
    let mut out: Vec<&'static str> = Vec::new();
    for rule in all_antipatterns() {
        for scope in rule.scopes.unwrap_or(&[]) {
            if !out.contains(scope) {
                out.push(scope);
            }
        }
    }
    out
}

pub fn filter_by_scopes<F, G>(findings: Vec<F>, scopes: &[&str], antipattern_of: G) -> Vec<F>
where
    G: Fn(&F) -> &str,
{
    if scopes.is_empty() {
        return findings;
    }
    findings
        .into_iter()
        .filter(|f| {
            get_antipattern(antipattern_of(f))
                .and_then(|rule| rule.scopes)
                .unwrap_or(&[])
                .iter()
                .any(|scope| scopes.contains(scope))
        })
        .collect()
}
```

```rust
// crates/core/src/browser/quality.rs:1985-2003 (gutter floor)
pub const BODY_TEXT_PHONE_VIEWPORT_MAX_PX: f64 = 480.0;

pub const BODY_TEXT_GUTTER_PHONE_PX: f64 = 12.0;

pub const BODY_TEXT_GUTTER_PX: f64 = 16.0;

pub fn body_text_gutter_floor(viewport_width: f64) -> f64 {
    if viewport_width <= BODY_TEXT_PHONE_VIEWPORT_MAX_PX {
        BODY_TEXT_GUTTER_PHONE_PX
    } else {
        BODY_TEXT_GUTTER_PX
    }
}
```

```rust
// crates/core/src/checks/measures.rs:1049-1057 (hidden-at-rest threshold)
pub fn content_hidden_reports(total_chars: f64, hidden_chars: f64) -> bool {
    total_chars >= 200.0 && hidden_chars >= 150.0 && hidden_chars / total_chars > 0.3
}
```

```rust
// crates/core/src/browser/page_checks.rs:2314-2318 (heading-rhythm constants)
    const MIN_VIOLATIONS: usize = 2;
    const CARD_EXEMPT_HEIGHT: f64 = 200.0;
    const MAX_BELOW_PX: f64 = 160.0;
    const MIN_DEFICIT_PX: f64 = 12.0;
```

```rust
// crates/core/src/browser/page_checks.rs:2542-2557 (card exemption)
    let inside_small_card = |h: ElId| -> bool {
        let mut cur = dom.parent(h);
        while let Some(c) = cur {
            if Some(c) == body {
                break;
            }
            if is_card_like_dom(dom, c) {
                let cr = dom.rect(c);
                if cr.height < CARD_EXEMPT_HEIGHT {
                    return true;
                }
            }
            cur = dom.parent(c);
        }
        false
    };
```

```rust
// crates/core/src/browser/page_checks.rs:462-482 (card-likeness)
pub fn is_card_like_dom(dom: &dyn Dom, el: ElId) -> bool {
    let tag = tag_lower(dom, el);
    if SAFE_TAGS.contains(&tag.as_str())
        || matches!(
            tag.as_str(),
            "input" | "select" | "textarea" | "img" | "video" | "canvas" | "picture"
        )
    {
        return false;
    }
    let layers = crate::checks::measures::parse_shadow_layers(&dom.style(el, "boxShadow"));
    let casts_shadow = layers.iter().any(|l| {
        l.alpha >= crate::checks::measures::FAINT_PAINT_ALPHA
            && (l.x != 0.0 || l.y != 0.0 || l.blur > 0.0 || l.spread != 0.0)
    });
    let rounded = has_corner_radius(&dom.style(el, "borderRadius"));
    if !casts_shadow && !rounded {
        return false;
    }
    card_edge_sides(dom, el, &layers) >= 3 || fill_differs_from_surface(dom, el)
}

/// A border on any side, or a shadow layer, for the inner card.
fn shows_border_or_shadow(dom: &dyn Dom, el: ElId) -> bool {
    let layers = crate::checks::measures::parse_shadow_layers(&dom.style(el, "boxShadow"));
    let casts_shadow = layers.iter().any(|l| {
        l.alpha >= crate::checks::measures::FAINT_PAINT_ALPHA
            && (l.x != 0.0 || l.y != 0.0 || l.blur > 0.0 || l.spread != 0.0)
    });
    casts_shadow || ["Top", "Right", "Bottom", "Left"]
        .iter()
        .any(|side| border_side_shows(dom, el, side, None))
}
```

```rust
// crates/core/src/browser/page_checks.rs:814-864 (edge and corner sharing)
fn shares_card_edges(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let b = dom.rect(outer);
    if a.width <= 0.0 || b.width <= 0.0 {
        return false;
    }
    let border = |side: &str| {
        let v = parse_float(&dom.style(outer, &format!("border{side}Width")));
        if v.is_finite() { v } else { 0.0 }
    };
    let near = |x: f64, y: f64| (x - y).abs() <= 1.5;
    [
        near(a.top, b.top + border("Top")),
        near(a.right, b.right - border("Right")),
        near(a.bottom, b.bottom - border("Bottom")),
        near(a.left, b.left + border("Left")),
    ]
    .iter()
    .filter(|s| **s)
    .count() >= 3
}

fn shares_card_corner(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let b = dom.rect(outer);
    if a.width <= 0.0 || b.width <= 0.0 {
        return false;
    }
    let border = |side: &str| {
        let v = parse_float(&dom.style(outer, &format!("border{side}Width")));
        if v.is_finite() { v } else { 0.0 }
    };
    let near = |x: f64, y: f64| (x - y).abs() <= 1.5;
    let top = near(a.top, b.top + border("Top"));
    let right = near(a.right, b.right - border("Right"));
    let bottom = near(a.bottom, b.bottom - border("Bottom"));
    let left = near(a.left, b.left + border("Left"));
    (top || bottom) && (left || right)
}
```

```rust
// crates/core/src/browser/page_checks.rs:567,610-658 (edge and fill thresholds)
const CARD_EDGE_MIN_CHANNEL_DELTA: f64 = 8.0;

pub(crate) fn fill_differs_from_surface(dom: &dyn Dom, el: ElId) -> bool {
    let image = dom.style(el, "backgroundImage");
    if !image.is_empty() && image != "none" {
        return true;
    }
    let raw = dom.style(el, "backgroundColor");
    if crate::checks::measures::css_color_is_transparent(Some(&raw)) {
        return false;
    }
    let Some(surface) = super::element_checks::painted_surface_under(dom, el) else {
        return true;
    };
    let fill = super::element_checks::own_fill_over(dom, el, &surface);
    math_max(
        math_max((fill.r - surface.r).abs(), (fill.g - surface.g).abs()),
        (fill.b - surface.b).abs(),
    ) > 3.0
}
```

```rust
// crates/core/src/browser/page_checks.rs edge-flush gates (constants and shape)
let flush_right = left_gutter >= 6.0 && right_gap < 8.0 && right_gap > -24.0
    && !(right_gap >= 0.0 && in_page_gutter(right_inset));
// Flush left mirrors it on right_gap, left_gutter, and left_inset.
// At rest: scroll_left <= 4.0. Row: first_right <= last_left + 1.0.
// Page gutter: an inset from 12.0 to 48.0 px.
```

```rust
// crates/core/src/browser/element_checks.rs:5277, 5731 (text-overflow floors)
const TEXT_OVERFLOW_MIN_PX: f64 = 16.0;

const SPILL_MEETS_EM: f64 = 0.25;
```

Limits. `nested-cards` and `heading-rhythm` need rendered rectangles. A parsed
file cannot prove either. `edge-flush-cards` is browser-only: a file has no
clip edge, no gap, and no rest position. The static card read uses class names
and declared styles as a proxy for `is_card_like_dom`, so it is weaker than
the computed-style read.

Judge each finding in context.

## Live-mode parameters

Every variant declares a coarse `density` parameter and authors spacing against
`var(--p-density, 1)`.

```json
{"id":"density","kind":"range","min":0.6,"max":1.4,"step":0.05,"default":1,"label":"Density"}
```

Add one structural parameter only when the topology genuinely branches. Follow
the parameter contract in [live.md](live.md).

## Report

Return, in order:

1. the layout assessment, one answer per question with rendered or source
   evidence;
2. the mechanical scan result, with each finding judged in context;
3. the spatial thesis you set;
4. the changes you made;
5. the verification answers, including the squint test;
6. the rerun scan result.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/layout.md`.
