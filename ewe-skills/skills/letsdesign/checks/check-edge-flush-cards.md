---
id: edge-flush-cards
name: Cards flush against the scroller edge
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/page_checks.rs
  adapters: crates/core/src/browser/page_checks.rs
  fixtures: tests/fixtures/antipatterns/edge-flush-cards.html, tests/fixtures/antipatterns/edge-flush-cards-table.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: edge-flush-cards

## 1. The law

A card inside a horizontal scroller or tab panel sits flush against the
container edge at rest while the other side keeps a gutter, so the card edge
and its rounded corners get cut off.
The check fails when a card has a gap under 8 px to one clip edge and at
least 6 px of gutter on the other side, while the scroller has not been
scrolled.
Category: `quality`. Severity: `warning`.

Keep a consistent inset on both sides.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `overflowX` | string | The scroller's computed `overflow-x`. |
| `scrollWidth`, `clientWidth` | numbers, px | How far the content overflows its clip. |
| `scrollLeft` | number, px | How far the scroller has been scrolled. |
| `scrollerRect` | rect | The scroller's position and size. |
| `cardRect` | rect | Each card-shaped descendant's position and size. |
| `cardBackground`, `cardBorders` | style | Whether the card paints a face or an edge. |

## 3. Extraction

```mermaid
flowchart LR
  A[scroller and cards] --> B[content edges and card gaps] --> C[flush gate] --> D[pass or fail]
```

### 3.1 Live server

The check does not apply. HTTP bytes cannot prove scroller geometry or a
rest position. Return `not-applicable`.

### 3.2 Live browser

This is the only surface. The engine is `check_edge_flush_cards_dom` in
`crates/core/src/browser/page_checks.rs`. For every element that is a
scroller, read `overflow-x` (the `SCROLL_RE` gate accepts `auto` or
`scroll`), `scrollWidth`, `clientWidth`, `scrollLeft`, and the rectangles.
For each card-shaped descendant read its rectangle, its background color
alpha, and its four border widths.

The scroller is skipped when `scrollWidth <= clientWidth + 8` (not enough
overflow), when `scrollLeft > 4` (already scrolled), when its rectangle is
under 120 by 60 px, or when its top plus the page scroll sits more than two
viewport heights down.

### 3.3 HTML or SVG file

The check does not apply. A parsed tree has no layout, so it has no clip
edge and no gap. Return `not-applicable`.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A horizontally scrolling list whose first
or last card touches the clip edge is the same shape in a Compose
`LazyRow` or a SwiftUI horizontal `ScrollView`. Read the declared content
padding. A declared inset is not a measured gap. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

A card counts when its rectangle is at least 80 by 40 px, its nearest
scrolling owner is this scroller, it is not a table part, and it paints a
face or an edge: a background color with alpha above 0.5, or at least two
borders with width above 0.

The content edge is `rect.left + clientLeft` on the left and
`clientLeft + clientWidth` added to that on the right. For each card:

| Side | Condition | Constant |
|---|---|---|
| Flush right | `leftGutter >= 6` and `rightGap < 8` and `rightGap > -24` | 6, 8, -24 |
| Flush left | `rightGap >= 6` and `leftGutter < 8` and `leftGutter > -24` | 6, 8, -24 |
| Page gutter | a gap inside `12..=48` px of the viewport edge is not flush | 12, 48 |
| Row shape | at least two cards side by side: `firstRight <= lastLeft + 1` | 1 |

`scroller_page_insets` gives the distance from the viewport edge to the
scroller edge on each side where nothing draws an edge there; a card sitting
in the page's own gutter is not flush. The worst card is the one with the
smallest gap.

`FAINT_PAINT_ALPHA` is 0.05, from `crates/foundation/src/css/measures.rs`
(re-exported as `crates/core/src/checks/measures.rs`): the alpha at or above
which a paint layer counts.

`border_side_shows(dom, el, side, surface)` decides whether one side of an
element draws a visible border. It reads `border{side}Width`,
`border{side}Style`, and `border{side}Color`. The border must be at least 0.5
px wide, a style other than `none` or `hidden`, and a colour alpha at or
above `FAINT_PAINT_ALPHA`; anything else answers no. Without a `surface` to
compare against (or when the border colour cannot be parsed), a passing
border counts as shown. With a surface, the border counts only when the edge
colour, composited over the element's own fill, moves a channel by at least
`CARD_EDGE_MIN_CHANNEL_DELTA` (8.0) from the surface: a hairline the same
colour as its panel does not count as an edge.

Pass: no card meets a flush side, or the scroller is skipped. Fail: one
scroller has at least one flush card. There is no advisory condition.

```rust
let flush_right = left_gutter >= 6.0 && right_gap < 8.0 && right_gap > -24.0
    && !(right_gap >= 0.0 && in_page_gutter(right_inset));
```

### Portable algorithm

Inputs: `overflowX`, `scrollWidth`, `clientWidth`, `scrollLeft`,
`scrollerRect`, `cardRect`, `cardBackground`, `cardBorders`.

1. Skip the document element and the body. They scroll the page, not a row.
2. `overflowX` must be `auto` or `scroll`. Anything else is not a scroller.
3. Skip the scroller when any holds: `scrollWidth <= clientWidth + 8`;
   `scrollLeft > 4`; its rectangle is under 120 by 60 px; or its top plus the
   page scroll is more than two viewport heights down.
4. `contentLeft = scrollerRect.left + clientLeft`.
   `contentRight = contentLeft + clientWidth`.
5. Compute the page insets on each side. The inset is the distance from the
   viewport edge to the scroller edge on that side, and it is 0 when the
   scroller or a panel edge within 2 px draws a fill, border, image, or
   shadow there, or when the viewport width is unknown.
6. For each card-shaped descendant: it is rendered; its nearest scrolling
   owner is this scroller; its rectangle is at least 80 by 40 px; it is not a
   table part; and it paints a face or an edge: a background colour with alpha
   above 0.5, or at least two borders with width above 0.
7. `leftGutter = cardRect.left - contentLeft`.
   `rightGap = contentRight - cardRect.right`.
8. A card is flush right when `leftGutter >= 6` and `rightGap < 8` and
   `rightGap > -24`, and not a page gutter: `rightGap < 0`, or the right
   inset is outside the 12 to 48 px page-gutter range. A card is flush left
   with the mirrored test on `leftGutter` and the left inset.
9. A row needs at least two cards side by side: `firstRight <= lastLeft + 1`,
   where `firstRight` is the smallest card right edge and `lastLeft` the
   largest card left edge.
10. Pass when no card is flush or the cards are not a row. Fail when a
    scroller has at least one flush card: one finding per scroller. The worst
    card is the one with the smallest gap; the finding names the edge, the
    rounded gap, the card count, and one example card.

Severity: warning. There is no advisory condition.

## 5. Result JSON

```json
{
  "check": "edge-flush-cards",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "edge-flush-cards",
      "severity": "warning",
      "message": "2 cards flush against the right edge of .track at rest (0px gap, e.g. .card)",
      "selector": ".track",
      "file": null,
      "line": 0,
      "snippet": null,
      "values": { "edge": "right", "gapPx": 0, "cards": 2 },
      "advisory": false
    }
  ],
  "inputs": { "edge": "right", "gapPx": 0 },
  "evidence": { "url": "https://example.com/" },
  "notes": []
}
```

## 6. Examples

Should flag. A track with no side padding cuts the last card at rest.

```html
<style>
  .track { overflow-x: auto; display: flex; width: 360px; }
  .card { flex: none; width: 200px; height: 100px; background: #fff; border: 1px solid #ddd; }
</style>
<div class="track"><div class="card">One</div><div class="card">Two</div></div>
```

Should pass. The same track keeps an equal inset on both sides.

```html
<style>
  .track { overflow-x: auto; display: flex; width: 360px; padding: 0 16px; gap: 12px; }
  .card { flex: none; width: 200px; height: 100px; background: #fff; border: 1px solid #ddd; }
</style>
<div class="track"><div class="card">One</div><div class="card">Two</div></div>
```

Fixture: `tests/fixtures/antipatterns/edge-flush-cards.html`. The table
fixture `edge-flush-cards-table.html` shows that table parts are not cards
and do not report.

Verified against: fixtures `tests/fixtures/antipatterns/edge-flush-cards.html` and `edge-flush-cards-table.html`; their detect goldens have no edge-flush-cards finding because the rule is browser-only.

## 7. Source fidelity

The Rust law is `check_edge_flush_cards_dom` in
`crates/core/src/browser/page_checks.rs`, with `is_scroller`,
`scroller_page_insets`, `in_page_gutter`, and `is_table_part`. The
JavaScript original is `checks.mjs#checkEdgeFlushCardsDOM`. No `JS-PARITY`
note exists. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `live` or `audit` verb.
With no runner, the runnable script below uses `playwright`. It finds each
element with a scrolling `overflow-x`, reads `scrollWidth`, `clientWidth`,
`scrollLeft`, and the rectangles, applies the flush gates, and prints the
`CheckResult`. It does not compute the page-gutter inset, so it cannot drop a
card that sits in the page's own 12 to 48 px gutter.

```javascript
#!/usr/bin/env node
// Fallback for edge-flush-cards. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(250);

  const data = await page.evaluate(() => {
    const vh = window.innerHeight || 800;
    const scrollY = window.scrollY || 0;
    const results = [];
    const inGutter = (inset) => inset >= 12 && inset <= 48;

    for (const scroller of document.querySelectorAll("*")) {
      if (scroller === document.documentElement || scroller === document.body) continue;
      const cs = getComputedStyle(scroller);
      const overflowX = cs.overflowX;
      if (!/^(auto|scroll)$/.test(overflowX)) continue;
      if (scroller.scrollWidth <= scroller.clientWidth + 8) continue;
      if (scroller.scrollLeft > 4) continue;
      const r = scroller.getBoundingClientRect();
      if (r.width < 120 || r.height < 60) continue;
      if (r.top + scrollY > 2 * vh) continue;
      const contentLeft = r.left + scroller.clientLeft;
      const contentRight = contentLeft + scroller.clientWidth;

      const isTablePart = (el) => {
        const tag = el.tagName.toLowerCase();
        if (["td", "th", "tr", "thead", "tbody", "tfoot", "caption", "colgroup", "col"].includes(tag)) return true;
        return ["table-cell", "table-row", "table-row-group", "table-header-group", "table-footer-group", "table-caption", "table-column", "table-column-group"].includes(getComputedStyle(el).display);
      };
      const nearestScroller = (el) => {
        let cur = el.parentElement;
        while (cur) {
          if (cur === scroller || /^(auto|scroll)$/.test(getComputedStyle(cur).overflowX)) return cur;
          cur = cur.parentElement;
        }
        return null;
      };

      let firstRight = Infinity, lastLeft = -Infinity;
      const flush = [];
      for (const card of scroller.querySelectorAll("*")) {
        if (nearestScroller(card) !== scroller) continue;
        const cr = card.getBoundingClientRect();
        if (cr.width < 80 || cr.height < 40) continue;
        if (isTablePart(card)) continue;
        const ccs = getComputedStyle(card);
        const bg = ccs.backgroundColor;
        const hasBg = /^rgba?\(/.test(bg) && (parseFloat(bg.split(",").pop()) || 1) > 0.5;
        const borderSides = ["Top", "Right", "Bottom", "Left"].filter((s) => parseFloat(ccs[`border${s}Width`]) > 0).length;
        if (!hasBg && borderSides < 2) continue;
        firstRight = Math.min(firstRight, cr.right);
        lastLeft = Math.max(lastLeft, cr.left);
        const leftGutter = cr.left - contentLeft;
        const rightGap = contentRight - cr.right;
        const flushRight = leftGutter >= 6 && rightGap < 8 && rightGap > -24 && !(rightGap >= 0 && inGutter(0));
        const flushLeft = rightGap >= 6 && leftGutter < 8 && leftGutter > -24 && !(leftGutter >= 0 && inGutter(0));
        if (!flushRight && !flushLeft) continue;
        flush.push({ card, edge: flushRight ? "right" : "left", gap: Math.round(flushRight ? rightGap : leftGutter) });
      }
      if (!flush.length || firstRight > lastLeft + 1) continue;
      const worst = flush.reduce((a, b) => (b.gap < a.gap ? b : a), flush[0]);
      results.push({
        selector: scroller.tagName.toLowerCase() + (scroller.className ? "." + String(scroller.className).trim().split(/\s+/).join(".") : ""),
        cards: flush.length,
        edge: worst.edge,
        gap: worst.gap,
        example: worst.card.tagName.toLowerCase() + (worst.card.className ? "." + String(worst.card.className).trim().split(/\s+/).join(".") : ""),
      });
    }
    return results;
  });

  const findings = data.map((d) => ({
    check: "edge-flush-cards",
    severity: "warning",
    message: `${d.cards} card${d.cards === 1 ? "" : "s"} flush against the ${d.edge} edge of ${d.selector} at rest (${d.gap}px gap, e.g. ${d.example})`,
    selector: d.selector,
    file: null,
    line: 0,
    snippet: null,
    values: { edge: d.edge, gapPx: d.gap, cards: d.cards },
    advisory: false,
  }));

  console.log(JSON.stringify({
    check: "edge-flush-cards",
    surface: "browser",
    target: process.argv[2] || "https://example.com/",
    status: findings.length ? "fail" : "pass",
    severity: "warning",
    findings,
    inputs: {},
    evidence: {},
    notes: [],
  }, null, 2));

  await browser.close();
})();
```

## 9. Limits

- A scroller already scrolled past 4 px is not at rest and passes.
- A single card or a column of cards is not a row and passes.
- A data table that scrolls sideways is not a row of cards and passes.
- A card inset in the page's own 12 to 48 px gutter is not flush and passes.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkEdgeFlushCardsDOM` is not in this
checkout; the Rust port below is the reference implementation.

```rust
// crates/foundation/src/css/measures.rs:876
pub const FAINT_PAINT_ALPHA: f64 = 0.05;
```

```rust
// crates/core/src/browser/page_checks.rs:567-601
const CARD_EDGE_MIN_CHANNEL_DELTA: f64 = 8.0;

fn border_side_shows(dom: &dyn Dom, el: ElId, side: &str, surface: Option<&Rgba>) -> bool {
    let width = parse_float(&dom.style(el, &format!("border{side}Width")));
    let style = dom.style(el, &format!("border{side}Style"));
    let color = dom.style(el, &format!("border{side}Color"));
    if !(width >= 0.5
        && style != "none"
        && style != "hidden"
        && crate::checks::measures::css_color_alpha(Some(&color))
            >= crate::checks::measures::FAINT_PAINT_ALPHA)
    {
        return false;
    }
    let (Some(surface), Some(edge)) = (surface, parse_any_color(Some(&color))) else {
        return true;
    };
    let under = super::element_checks::own_fill_over(dom, el, surface);
    let shown = composite_color_over(&edge, &under);
    math_max(
        math_max((shown.r - surface.r).abs(), (shown.g - surface.g).abs()),
        (shown.b - surface.b).abs(),
    ) >= CARD_EDGE_MIN_CHANNEL_DELTA
}
```

```rust
// crates/core/src/browser/page_checks.rs:3725-3756
fn is_scroller(dom: &dyn Dom, el: ElId) -> bool {
    SCROLL_RE.is_match(&super::text_geometry::overflow_x(dom, el))
}

fn is_table_part(dom: &dyn Dom, el: ElId) -> bool {
    matches!(
        tag_lower(dom, el).as_str(),
        "td" | "th" | "tr" | "thead" | "tbody" | "tfoot" | "caption" | "colgroup" | "col"
    ) || matches!(
        dom.style(el, "display").as_str(),
        "table-cell"
            | "table-row"
            | "table-row-group"
            | "table-header-group"
            | "table-footer-group"
            | "table-caption"
            | "table-column"
            | "table-column-group"
    )
}

const EDGE_FLUSH_PAGE_GUTTER_PX: (f64, f64) = (12.0, 48.0);

fn in_page_gutter(inset: f64) -> bool {
    (EDGE_FLUSH_PAGE_GUTTER_PX.0..=EDGE_FLUSH_PAGE_GUTTER_PX.1).contains(&inset)
}
```

```rust
// crates/core/src/browser/page_checks.rs:3763-3807
fn scroller_page_insets(dom: &dyn Dom, scroller: ElId, rect: &Rect) -> (f64, f64) {
    let vw = dom.inner_width();
    if !(vw > 0.0) || !rect.all_finite() {
        return (0.0, 0.0);
    }
    let paints_surface = |el: ElId| {
        parse_any_color(Some(&dom.style(el, "backgroundColor"))).is_some_and(|c| c.alpha_or_one() > 0.0)
            || {
                let image = dom.style(el, "backgroundImage");
                !image.is_empty() && image != "none"
            }
            || crate::checks::measures::parse_shadow_layers(&dom.style(el, "boxShadow")).iter().any(|l| {
                l.alpha >= crate::checks::measures::FAINT_PAINT_ALPHA
                    && (l.x != 0.0 || l.y != 0.0 || l.blur > 0.0 || l.spread != 0.0)
            })
    };
    if paints_surface(scroller) {
        return (0.0, 0.0);
    }
    let border = |el: ElId, side: &str| border_side_shows(dom, el, side, None);
    let panel_edge = |side: &str| {
        let mut cur = dom.parent(scroller);
        for _ in 0..6 {
            let Some(a) = cur else { return false };
            if Some(a) == dom.body() || Some(a) == dom.document_element() {
                return false;
            }
            let r = dom.rect(a);
            let at_edge = if side == "Left" { (r.left - rect.left).abs() <= 2.0 } else { (r.right - rect.right).abs() <= 2.0 };
            if at_edge && (border(a, side) || paints_surface(a)) {
                return true;
            }
            cur = dom.parent(a);
        }
        false
    };
    let left = if border(scroller, "Left") || panel_edge("Left") { 0.0 } else { rect.left.max(0.0) };
    let right = if border(scroller, "Right") || panel_edge("Right") { 0.0 } else { (vw - rect.right).max(0.0) };
    (left, right)
}
```

```rust
// crates/core/src/browser/page_checks.rs:3810-3957
pub fn check_edge_flush_cards_dom(dom: &dyn Dom) -> Vec<ElFinding> {
    let mut findings = Vec::new();
    let vh = {
        let h = dom.inner_height();
        if num_truthy(h) {
            h
        } else {
            800.0
        }
    };
    let scroll_y = {
        let y = dom.scroll_y();
        if num_truthy(y) {
            y
        } else {
            0.0
        }
    };

    for scroller in dom.query_all(None, "*").unwrap_or_default() {
        if Some(scroller) == dom.document_element() || Some(scroller) == dom.body() {
            continue;
        }
        if !is_scroller(dom, scroller) {
            continue;
        }
        if dom.scroll_width(scroller) <= dom.client_width(scroller) + 8.0 {
            continue;
        }
        if dom.scroll_left(scroller) > 4.0 {
            continue;
        }
        let sc_rect = dom.rect(scroller);
        if sc_rect.width < 120.0 || sc_rect.height < 60.0 {
            continue;
        }
        if sc_rect.top + scroll_y > 2.0 * vh {
            continue;
        }
        let content_left = sc_rect.left + dom.client_left(scroller);
        let content_right = content_left + dom.client_width(scroller);
        let (left_inset, right_inset) = scroller_page_insets(dom, scroller, &sc_rect);

        struct Flush {
            card: ElId,
            edge: &'static str,
            gap: f64,
        }
        let mut flush: Vec<Flush> = Vec::new();
        let mut first_right = f64::INFINITY;
        let mut last_left = f64::NEG_INFINITY;
        for card in dom.query_all(Some(scroller), "*").unwrap_or_default() {
            if !is_rendered_for_browser_rule(dom, card) {
                continue;
            }
            let mut owner = dom.parent(card);
            while let Some(o) = owner {
                if o == scroller || is_scroller(dom, o) {
                    break;
                }
                owner = dom.parent(o);
            }
            if owner != Some(scroller) {
                continue;
            }
            let rect = dom.rect(card);
            if rect.width < 80.0 || rect.height < 40.0 {
                continue;
            }
            if is_table_part(dom, card) {
                continue;
            }
            let bg = parse_any_color(Some(&dom.style(card, "backgroundColor")));
            let has_bg = bg.map_or(false, |c| c.alpha_or_one() > 0.5);
            let border_sides = ["Top", "Right", "Bottom", "Left"]
                .iter()
                .filter(|s| style_px(dom, card, &format!("border{s}Width")) > 0.0)
                .count();
            if !has_bg && border_sides < 2 {
                continue;
            }
            first_right = math_min(first_right, rect.right);
            last_left = math_max(last_left, rect.left);
            let left_gutter = rect.left - content_left;
            let right_gap = content_right - rect.right;
            let flush_right = left_gutter >= 6.0
                && right_gap < 8.0
                && right_gap > -24.0
                && !(right_gap >= 0.0 && in_page_gutter(right_inset));
            let flush_left = right_gap >= 6.0
                && left_gutter < 8.0
                && left_gutter > -24.0
                && !(left_gutter >= 0.0 && in_page_gutter(left_inset));
            if !flush_right && !flush_left {
                continue;
            }
            flush.push(Flush {
                card,
                edge: if flush_right { "right" } else { "left" },
                gap: math_round(if flush_right { right_gap } else { left_gutter }),
            });
        }
        if flush.is_empty() {
            continue;
        }
        if first_right > last_left + 1.0 {
            continue;
        }
        let mut worst = &flush[0];
        for f in &flush[1..] {
            if f.gap < worst.gap {
                worst = f;
            }
        }
        findings.push(ElFinding {
            el: Some(scroller),
            finding: BrowserFinding::new(
                "edge-flush-cards",
                format!(
                    "{} card{} flush against the {} edge of {} at rest ({}px gap, e.g. {})",
                    flush.len(),
                    if flush.len() == 1 { "" } else { "s" },
                    worst.edge,
                    class_selector(dom, scroller),
                    number_to_string(worst.gap),
                    class_selector(dom, worst.card)
                ),
            ),
        });
    }
    findings
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/page_checks.rs`.
