---
id: body-text-viewport-edge
name: Body text touching viewport edge
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs
  adapters: crates/core/src/browser/quality.rs, crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/body-text-viewport-edge.html, tests/fixtures/antipatterns/body-text-viewport-edge-phone.html, tests/fixtures/antipatterns/body-text-viewport-edge-display.html, tests/fixtures/antipatterns/body-text-viewport-edge-track.html, tests/fixtures/antipatterns/body-text-viewport-edge-truncated.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: body-text-viewport-edge

## 1. The law

A body paragraph renders flush against the left or right viewport edge with
no container providing horizontal padding.
The check fails when the text runs closer than 16 px to an edge, or closer
than 12 px on a viewport 480 px wide or narrower.
Category: `quality`. Severity: `warning`.

Wrap content in a container with at least 16 px of horizontal padding, or
apply a maximum width with centred margins.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `textSpan` | two numbers, px | The left and right edge of the paragraph's rendered text. |
| `viewportWidth` | number, px | The window width. |
| `textLength` | number | The character count of the paragraph. |
| `tagName` | string | `p`, `li`, or a prose block. |
| `contentEdges` | two numbers, px | The paragraph's content box, for list-item and wrap handling. |

## 3. Extraction

```mermaid
flowchart LR
  A[paragraph text span] --> B[gutter floor by viewport width] --> C[edge gate] --> D[pass or fail]
```

### 3.1 Live server

The check does not apply. HTTP bytes cannot prove a rendered text span.
Return `not-applicable`.

### 3.2 Live browser

This is the only surface. The engine is the body-text block of
`check_quality` in `crates/core/src/browser/quality.rs`, with
`body_text_edge_span`. It measures a `p` or `li` (or a prose block) with
more than 40 characters, outside a `nav` and a site header, with no fill of
its own, not positioned, and wider than half the viewport. It reads the
rendered text span from the text line rects, with list-marker and
truncation handling.

Text that runs past the viewport edge is a page-width defect, not a missing
gutter. The page-level form `check_page_overflow_dom` in the same file
reports it once per page and names the widest element.

### 3.3 HTML or SVG file

The check does not apply. A parsed tree has no layout and no rendered text
span. Return `not-applicable`.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. Body text flush against a screen edge is the
same shape in Compose `Modifier.padding(horizontal = ...)` or SwiftUI
`padding(.horizontal)`. Read the declared horizontal padding. A declared
inset is not a measured gutter. See `../guidance/mobile-extraction.md` for
the shared method.

## 4. Evaluation

The gutter floor comes from two constants:

| Viewport | Gutter floor | Constant |
|---|---|---|
| 480 px or narrower | 12 px | `BODY_TEXT_GUTTER_PHONE_PX` |
| wider than 480 px | 16 px | `BODY_TEXT_GUTTER_PX` |

```rust
pub fn body_text_gutter_floor(viewport_width: f64) -> f64 {
    if viewport_width <= BODY_TEXT_PHONE_VIEWPORT_MAX_PX {
        BODY_TEXT_GUTTER_PHONE_PX
    } else {
        BODY_TEXT_GUTTER_PX
    }
}
```

`BODY_TEXT_PHONE_VIEWPORT_MAX_PX` is 480.0. The left side is close when the
left edge is at least 0 and under the floor. The right side is close when
the right edge is more than `viewportWidth - floor`. A side that reports
names its distance, for example "left 0px".

Pass: both sides keep at least the floor. Fail: one side is closer. There is
no advisory condition.

### Portable algorithm

Element form:

1. Choose the candidate. A `p` or `li` qualifies with its own text, or with
   only phrasing text (`holds_only_phrasing`: every child paints nothing, or
   is an inline phrasing tag that itself holds only phrasing). Any other tag
   qualifies as a prose block (`is_prose_block`) when all hold: it has
   direct text, its tag is `div`, `section`, `article`, `aside`, or `main`,
   its font size is under 24 px, its display is `block` or `flow-root`, its
   `white-space` does not start with `pre`, it holds only phrasing, and it
   is not inside a control or contenteditable selector. The text must be
   over 40 characters, the viewport width above 0, and the box wider than
   half the viewport.
2. Stand down when the element is inside a `nav` or a site header (a
   `header` no taller than the viewport), has its own background fill, or is
   positioned (`fixed` or `absolute`).
3. Stand down for motion and chrome. `moves_mid_animation` is true when the
   element or an ancestor, up to 64 levels, has a running animation or
   transition on a property that moves it sideways (`left`, `right`,
   `margin-left`, `margin-right`, `inset-inline-*`, or a `transform` or
   `translate` with a non-zero x translation) and the page traces that
   animation to an end. A vertical move does not count. `in_a_fixed_bar` is
   true when an ancestor before the body is positioned `fixed` and its
   height is above 0 and under 50% of the viewport height; text in such a
   bar stands down only when it keeps at least `FIXED_BAR_EDGE_FLOOR_PX`
   (4 px) off each edge.
4. Measure the text span `(left, right)` from the rendered line rects.
   `scrolling_ancestor_cuts` is true when an ancestor, walked on the flat
   tree, scrolls on the x axis (or holds a script-moved track on the light
   tree) and its rect cuts the text: `text.left < clip.left - 1` or
   `text.right > clip.right + 1`. `rides_a_running_track` is true when an
   ancestor with `overflow-x: hidden` or `clip` holds a track whose content
   runs past the clip, that a running, endlessly repeating animation
   transforms, and that lays out a row. Stand down when a scroller cuts the
   text, when the text rides a running track, or when the text is wholly
   past either side (`right <= 0` or `left >= viewportWidth`).
5. When the box truncates its own line, clamp the span to its own clip.
   `truncates_its_own_line` is true when the element generates a box
   (display not `inline` and not `contents`) and truncates by design: a
   `text-overflow` other than `clip` on a box whose inline overflow is
   hidden or clipped, or a `-webkit-line-clamp`. `clamp_to_own_clip` clamps
   the span to `[rect.left + clientLeft, rect.left + clientLeft +
   clientWidth]`.
6. Apply the content-edge rewrite first. Count the lines with
   `text_line_count` from the text height, the line pitch, and the font
   size; the pitch is the computed line height when it is above 0, else the
   font size times `NORMAL_LINE_HEIGHT_EM` (1.2). `glyphs_keep_gutter` is
   true when `textAlign` is not `justify` and the measured span already
   keeps a full gutter on both sides: `left >= 16` and
   `right <= viewportWidth - 16`. When the text renders on two or more
   lines, spans at least the content width times `TEXT_FILLS_MEASURE`
   (0.9), and `glyphs_keep_gutter` is false, replace the span with
   `(content_left, content_right)`.
7. When step 6 did not rewrite the span and the display is `list-item`, the
   start side extends to the content edge: on a left-to-right page the start
   side reaches `contentLeft`; on a right-to-left page the end side reaches
   `contentRight`. Otherwise the span is `(left, right)` as measured.
8. Compute the floor: `floor = 12` when `viewportWidth <= 480`, else
   `floor = 16`.
9. A left side is close when `round(left) >= 0` and `left < floor`. A right
   side is close when `round(viewportWidth - right) >= 0` and
   `right > viewportWidth - floor`.
10. Report when either side is close, naming "left Npx", "right Npx", or
    both.

Page form, reported once per page for text that runs past the edge:

11. Collect each measured paragraph that runs past a side, where a side's
    reach is `-left` on the left and `right - viewportWidth` on the right,
    rounded and above 0. Skip paragraphs under the paint gate or a scoped
    ignore.
12. `viewport_clips_x` is true when the root's `overflow-x` is `hidden` or
    `clip`, or the body's when the root's is `visible`. `scroll_side` is
    `left` under `direction: rtl` on the root or body, else `right`.
13. The text is cut off when the viewport clips x, the text runs past the
    side the page never scrolls to, the root's recorded scroll width is at
    most 1 px past the viewport, or a clip cuts the text of every paragraph
    on that side. Otherwise the page scrolls sideways.
14. Name the widest element. On a scrolling page, `widest_past_edge` walks
    the boxes under the root (skipping `display: none`, fixed, non-rendered,
    and `contents`, and not descending into a box that clips x or an SVG),
    and keeps the box reaching furthest past the side between 1 px and the
    scroll limit. On a cut-off page, `widest_holding_text` walks each
    paragraph and its ancestors below the root and keeps the widest, passing
    over a translated row that runs further past one side than the other.
15. `overflow_element_name` names that element: its class selector when it
    is not a bare `div`, else its id, else the nearest ancestor's id or
    class, else the start of its text.

Pass: both sides keep the floor. Fail: one side is closer, or the page
reports one page-width finding.

### Named helpers

- `paints_nothing(dom, el)` is true when the element's tag is one of
  `NON_RENDERED_TAGS` or its `display` is `none`.
- `NON_RENDERED_TAGS` is `script, style, title, noscript, template, head,
  meta, link, base, param, source, track, datalist, col, colgroup, area`.
- `phrasing_text_extent(dom, el)` is the union of the text rects of the
  element's own text and of the inline phrasing elements under it; it is
  `None` when none of that text can be measured. It is the extent of the
  text the element sets in its own line boxes.
- `text_line_count(text_height, pitch, font_size)` is how many line boxes a
  text rect `text_height` tall spans on lines `pitch` apart. It is 1 when
  the height or the pitch is not finite or the pitch is 0 or below.
  Otherwise the content area is `font_size * 1.2`, the lines after the first
  are `round((text_height - content_area) / pitch)`, and the count is
  `1 + max(0, after_first)`.
- `glyphs_keep_gutter` is true when `textAlign` is not `justify` and the
  measured span keeps a full gutter on both sides: `left >= 16` and
  `right <= viewportWidth - 16`, the fixed `BODY_TEXT_GUTTER_PX`.
- `content_left` and `content_right` are the element's content box:
  `rect.left` plus the left border and padding, and `rect.right` minus the
  right border and padding.
- `clip_cuts_text(dom, el, side, reach, vw)` is true when the element itself
  or an ancestor below the body, at `overflow-x: hidden` or `clip`, has its
  edge on that side inside the viewport while the text, reaching `reach`
  past the viewport, runs past it. A box whose own edge is past the viewport
  hides nothing of what the page could scroll to.

## 5. Result JSON

```json
{
  "check": "body-text-viewport-edge",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "body-text-viewport-edge",
      "severity": "warning",
      "message": "<p> with 92-char body bleeds to viewport edge (left 0px)",
      "selector": "p",
      "file": null,
      "line": 0,
      "snippet": "A long paragraph with no horizontal padding and no container.",
      "values": { "leftPx": 0, "rightPx": 0, "floorPx": 16 },
      "advisory": false
    }
  ],
  "inputs": { "leftPx": 0, "rightPx": 0, "floorPx": 16 },
  "evidence": { "url": "https://example.com/" },
  "notes": []
}
```

## 6. Examples

Should flag. A full-width paragraph with no horizontal padding.

```html
<style>body { margin: 0; } p { width: 100vw; }</style>
<p>A long paragraph of body text with no horizontal padding and no
container, so its first and last words sit on the screen edge.</p>
```

Should pass. The same paragraph keeps a 16 px gutter.

```html
<style>body { margin: 0; } p { padding: 0 16px; }</style>
<p>A long paragraph of body text that keeps a sixteen pixel gutter on
each side, so no word touches the screen edge.</p>
```

Fixture: `tests/fixtures/antipatterns/body-text-viewport-edge.html`. The
phone fixture covers the 12 px floor, and the track, display, and truncated
fixtures cover the exclusions.

Verified against: fixture `tests/fixtures/antipatterns/body-text-viewport-edge.html` and its phone, track, display, and truncated variants; the detect goldens have no body-text-viewport-edge finding because the rule is browser-only.

## 7. Source fidelity

The Rust law is the body-text block of `check_quality` and
`check_page_overflow_dom` in `crates/core/src/browser/quality.rs`, with
`body_text_edge_span`, `body_text_gutter_floor`, and the three gutter
constants. The rule is paint-gated by `PAINT_GATED_TEXT_RULES` in
`crates/core/src/browser/painted.rs`. The JavaScript original is
`checks.mjs#checkQuality`. No `JS-PARITY` note exists. The code is embedded in
section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `live` or `audit` verb.
With no runner, this Node script uses `playwright` to read the viewport
width and the text span, and applies the floor. It cannot prove the
list-marker and truncation clamps, the site-header test, or the page-level
overflow form.

```javascript
// body-text-viewport-edge-fallback.mjs — run: node body-text-viewport-edge-fallback.mjs <url>
// Library: playwright (npm i playwright). It measures the rendered text span
// with Range rects. It cannot reproduce the site-header test, the list-marker
// clamp, or the once-per-page overflow form.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const vw = window.innerWidth;
  const floor = vw <= 480 ? 12 : 16;
  const out = [];
  for (const el of document.querySelectorAll("p, li")) {
    const cs = getComputedStyle(el);
    const text = el.textContent.trim();
    if (text.length <= 40) continue;
    if (el.closest("nav")) continue;
    if (cs.position === "fixed" || cs.position === "absolute") continue;
    if (cs.backgroundColor && !/rgba\(0,\s*0,\s*0,\s*0\)|transparent/i.test(cs.backgroundColor)) continue;
    const rect = el.getBoundingClientRect();
    if (!(rect.width / vw > 0.5)) continue;
    const range = document.createRange();
    range.selectNodeContents(el);
    const rects = [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
    if (rects.length === 0) continue;
    const left = Math.min(...rects.map((r) => r.left));
    const right = Math.max(...rects.map((r) => r.right));
    if (right <= 0 || left >= vw) continue;
    const l = Math.round(left);
    const r = Math.round(vw - right);
    const leftClose = l >= 0 && left < floor;
    const rightClose = r >= 0 && right > vw - floor;
    if (leftClose || rightClose) {
      const which = leftClose && rightClose ? `left ${l}px / right ${r}px`
        : leftClose ? `left ${l}px` : `right ${r}px`;
      out.push({
        check: "body-text-viewport-edge",
        severity: "warning",
        message: `<${el.tagName.toLowerCase()}> with ${text.length}-char body bleeds to viewport edge (${which})`,
        selector: el.tagName.toLowerCase(),
        file: null, line: 0, snippet: text.slice(0, 80),
        values: { leftPx: l, rightPx: r, floorPx: floor },
        advisory: false,
      });
    }
  }
  return out;
});

console.log(JSON.stringify({
  check: "body-text-viewport-edge",
  surface: "browser",
  target: url,
  status: findings.length ? "fail" : "pass",
  severity: "warning",
  findings,
  inputs: {},
  evidence: { url },
  notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- Text in a navigation or a site header is chrome and passes.
- Text on its own fill, or positioned, is not body text and passes.
- A generic box is a prose block only when it is one of `div`, `section`,
  `article`, `aside`, `main`, set under 24 px, laid out `block` or
  `flow-root`, with `white-space` that does not start with `pre`, holding
  only phrasing, and outside a control or contenteditable selector.
- The animation stand-down reads only a move on the x axis that the page
  traces to an end; a vertical move never counts, and an animation whose
  keyframes the capture could not read keeps the measurement.
- A fixed bar counts only when it is under 50% of the viewport height; a
  fixed layer as tall as the window is a scroll library and its prose is
  still measured.
- Text cut by a scroller or a moving track is not the page edge and passes.
- The content-edge rewrite and the list-item extension read rendered line
  counts and content edges, so they are browser-only; the fallback script in
  section 8 measures the text span but does not reproduce them.
- Text that runs past the edge reports once per page as a page-width defect,
  not once per paragraph. A page that cannot scroll to the text (the
  viewport clips x, or the text runs past the side the page never scrolls
  to) reports the cut-off wording instead of the scroll wording.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Browser engine, element form

```rust
// crates/core/src/browser/quality.rs:2747-2779
    if let Some((left, right)) = body_text_edge_span(dom, q) {
        let floor = body_text_gutter_floor(viewport_width);
        let l = math_round(left);
        let r = math_round(viewport_width - right);
        let left_close = l >= 0.0 && left < floor;
        let right_close = r >= 0.0 && right > viewport_width - floor;
        if left_close || right_close {
            let l = number_to_string(l);
            let r = number_to_string(r);
            let which = if left_close && right_close {
                format!("left {}px / right {}px", l, r)
            } else if left_close {
                format!("left {}px", l)
            } else {
                format!("right {}px", r)
            };
            findings.push(RuleHit::new(
                "body-text-viewport-edge",
                format!(
                    "<{}> with {}-char body bleeds to viewport edge ({})",
                    js::to_lower_case(tag),
                    text_len,
                    which
                ),
            ));
        }
    }
```

### The gutter floor and its constants

```rust
// crates/core/src/browser/quality.rs:1985-2003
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

### The measure, line-height, and fixed-bar constants

```rust
// crates/core/src/browser/quality.rs:1812, 1819, 2140
const NORMAL_LINE_HEIGHT_EM: f64 = 1.2;

const TEXT_FILLS_MEASURE: f64 = 0.9;

const FIXED_BAR_EDGE_FLOOR_PX: f64 = 4.0;
```

### The text-span extraction

```rust
// crates/core/src/browser/quality.rs:2033-2136
fn body_text_edge_span(dom: &dyn Dom, q: &QualityInput) -> Option<(f64, f64)> {
    let el = q.el;
    let tag = q.tag.as_str();
    let viewport_width = q.viewport_width;
    let has_direct_text = q.has_direct_text;
    let rect = &q.rect;
    let st = |k: &str| dom.style(el, k);
    let spx = |k: &str| style_px(dom, el, k);
    let is_edge_tag = matches!(js::to_upper_case(tag).as_str(), "P" | "LI");
    let edge_prose = !has_direct_text && is_edge_tag && holds_only_phrasing(dom, el);
    let prose_block = !is_edge_tag && is_prose_block(dom, el, tag, has_direct_text);
    if !((has_direct_text || edge_prose) && q.text_len > 40 && (is_edge_tag || prose_block) && viewport_width > 0.0) {
        return None;
    }
    let in_nav_header = closest_or_none(dom, el, "nav").is_some()
        || closest_or_none(dom, el, "header").is_some_and(|h| is_site_header(dom, h));
    let bg = st("backgroundColor");
    let has_own_bg = !bg.is_empty() && bg != "rgba(0, 0, 0, 0)" && bg != "transparent";
    let pos = st("position");
    let is_positioned = pos == "fixed" || pos == "absolute";
    let width_ratio = rect.width / viewport_width;
    if in_nav_header || has_own_bg || is_positioned || !(width_ratio > 0.5) {
        return None;
    }
    if super::painted::moves_mid_animation(dom, el) {
        return None;
    }
    let (left, right) = match phrasing_text_extent(dom, el) {
        Some(t) if scrolling_ancestor_cuts(dom, el, &t) => return None,
        Some(_) if rides_a_running_track(dom, el) => return None,
        Some(t) => {
            let t = if super::element_checks::truncates_its_own_line(dom, el) {
                let (t_left, t_right) = clamp_to_own_clip(dom, el, t.left, t.right);
                if t_right > t_left {
                    Rect::from_xywh(t_left, t.top, t_right - t_left, t.height)
                } else {
                    t
                }
            } else {
                t
            };
            let content_left = rect.left + spx("borderLeftWidth") + spx("paddingLeft");
            let content_right = rect.right - spx("borderRightWidth") - spx("paddingRight");
            let pitch = q
                .line_height_px
                .filter(|lh| *lh > 0.0)
                .unwrap_or(q.font_size * NORMAL_LINE_HEIGHT_EM);
            let floor = BODY_TEXT_GUTTER_PX;
            let glyphs_keep_gutter = st("textAlign") != "justify"
                && t.left >= floor
                && t.right <= viewport_width - floor;
            if text_line_count(t.height, pitch, q.font_size) >= 2.0
                && t.width >= (content_right - content_left) * TEXT_FILLS_MEASURE
                && !glyphs_keep_gutter
            {
                (content_left, content_right)
            } else if st("display") == "list-item" {
                if st("direction") == "rtl" {
                    (t.left, js::math_max(t.right, content_right))
                } else {
                    (js::math_min(t.left, content_left), t.right)
                }
            } else {
                (t.left, t.right)
            }
        }
        None if has_direct_text && !prose_block => (rect.left, rect.right),
        None => return None,
    };
    if in_a_fixed_bar(dom, el)
        && js::math_min(left, viewport_width - right) >= FIXED_BAR_EDGE_FLOOR_PX
    {
        return None;
    }
    if right > 0.0 && left < viewport_width {
        Some((left, right))
    } else {
        None
    }
}
```

### Element-form helpers

The prose-block and phrasing tests:

```rust
// crates/core/src/browser/quality.rs:1786-1809
const PROSE_BLOCK_TAGS: &[&str] = &["div", "section", "article", "aside", "main"];

const PROSE_BLOCK_SKIP_SELECTOR: &str = "a, button, label, summary, select, textarea, [role=\"button\"], [role=\"link\"], [role=\"tab\"], [role=\"menuitem\"], [role=\"option\"], [contenteditable=\"true\"], [contenteditable=\"\"]";

fn is_prose_block(dom: &dyn Dom, el: ElId, tag: &str, has_direct_text: bool) -> bool {
    has_direct_text
        && PROSE_BLOCK_TAGS.contains(&tag)
        && !(parse_float(&dom.style(el, "fontSize")) >= LEADING_DISPLAY_TYPE_PX)
        && matches!(dom.style(el, "display").as_str(), "block" | "flow-root")
        && !dom.style(el, "whiteSpace").starts_with("pre")
        && holds_only_phrasing(dom, el)
        && closest_or_none(dom, el, PROSE_BLOCK_SKIP_SELECTOR).is_none()
}
```

`LEADING_DISPLAY_TYPE_PX` is 24.0 (`crates/foundation/src/rules/text.rs:52`).

```rust
// crates/core/src/browser/text_geometry.rs:20-24, 63-76
pub const PHRASING_TAGS: &[&str] = &[
    "a", "abbr", "b", "bdi", "bdo", "br", "cite", "code", "data", "del", "dfn", "em", "font", "i",
    "ins", "kbd", "mark", "q", "s", "samp", "small", "span", "strong", "sub", "sup", "time", "u",
    "var", "wbr",
];

fn is_inline_phrasing(dom: &dyn Dom, el: ElId) -> bool {
    PHRASING_TAGS.contains(&tag_lower(dom, el).as_str())
        && matches!(dom.style(el, "display").as_str(), "inline" | "")
}

pub fn holds_only_phrasing(dom: &dyn Dom, el: ElId) -> bool {
    dom.children(el)
        .into_iter()
        .all(|c| paints_nothing(dom, c) || (is_inline_phrasing(dom, c) && holds_only_phrasing(dom, c)))
}
```

The mid-animation stand-down:

```rust
// crates/core/src/browser/painted.rs:2272-2293, 2324-2344
pub(crate) fn moves_mid_animation(dom: &dyn Dom, el: ElId) -> bool {
    const MAX_ANCESTORS: usize = 64;
    let mut cur = Some(el);
    for _ in 0..MAX_ANCESTORS {
        let Some(c) = cur else { return false };
        if Some(c) == dom.body() || Some(c) == dom.document_element() {
            return false;
        }
        if let Some(props) = dom.running_animation_properties(c) {
            if props.iter().any(|p| moves_sideways(dom, c, p) && traced_to_an_end(dom, c, p)) {
                return true;
            }
        }
        cur = dom.parent(c);
    }
    false
}

fn moves_sideways(dom: &dyn Dom, el: ElId, p: &str) -> bool {
    match p {
        "left" | "right" | "margin-left" | "margin-right" => true,
        _ if p.starts_with("inset-inline") => true,
        "transform" => {
            let t = js::trim(&dom.style(el, "transform")).replace(' ', "");
            let x = if let Some(body) = t.strip_prefix("matrix3d(").and_then(|b| b.strip_suffix(')')) {
                body.split(',').nth(12).map(js::parse_float)
            } else if let Some(body) = t.strip_prefix("matrix(").and_then(|b| b.strip_suffix(')')) {
                body.split(',').nth(4).map(js::parse_float)
            } else {
                None
            };
            x.is_some_and(|x| x.is_finite() && x.abs() >= 1.0) && !keyframes_hold_x(dom, el, p)
        }
        "translate" => {
            let t = dom.style(el, "translate");
            t.split_whitespace().next().map(js::parse_float).is_some_and(|x| x.is_finite() && x.abs() >= 1.0)
                && !keyframes_hold_x(dom, el, p)
        }
        _ => false,
    }
}
```

`traced_to_an_end` holds when every animation that sets `p` is finite (a
positive iteration count), on the document timeline, and not paused, or a
transition names `p`; an animation whose keyframes the capture could not
read keeps the move. `keyframes_hold_x` is true when at least two keyframes
set `p` and all state the same x, so the x offset is where the box ends
rather than part of a move.

The scroller and running-track stand-downs:

```rust
// crates/core/src/browser/text_geometry.rs:232-260
pub fn scrolling_ancestor_cuts(dom: &dyn Dom, el: ElId, text: &Rect) -> bool {
    let root = dom.document_element();
    let body = dom.body();
    let mut cur = dom.flat_parent(el);
    while let Some(p) = cur {
        if Some(p) == root || Some(p) == body {
            break;
        }
        let light = || std::iter::successors(dom.parent(el), |a| dom.parent(*a)).any(|a| a == p);
        if scrolls_x(dom, p) || (light() && moves_a_track(dom, el, p)) {
            let cr = dom.rect(p);
            if cr.all_finite() && (text.left < cr.left - 1.0 || text.right > cr.right + 1.0) {
                return true;
            }
        }
        cur = dom.flat_parent(p);
    }
    false
}
```

`scrolls_x` is true when `overflow-x` is `auto` or `scroll` and the scroll
width exceeds the client width by more than 1 px. `moves_a_track` is true
when a clip with `overflow-x: hidden` or `clip` holds, between the text and
the clip, a box whose content runs past the clip's width, moved by a
`transform` or `translate`, that lays out a row.

```rust
// crates/core/src/browser/text_geometry.rs:297-316, 318-341
pub fn rides_a_running_track(dom: &dyn Dom, el: ElId) -> bool {
    let root = dom.document_element();
    let body = dom.body();
    let mut cur = dom.parent(el);
    while let Some(clip) = cur {
        if Some(clip) == root || Some(clip) == body {
            break;
        }
        if runs_a_track_inside(dom, el, clip) {
            return true;
        }
        cur = dom.parent(clip);
    }
    false
}

pub(crate) fn runs_a_track_inside(dom: &dyn Dom, el: ElId, clip: ElId) -> bool {
    if !matches!(overflow_x(dom, clip).as_str(), "hidden" | "clip") {
        return false;
    }
    let client = dom.client_width(clip);
    if !(client.is_finite() && client > 0.0) {
        return false;
    }
    let mut inner = dom.parent(el);
    while let Some(t) = inner {
        if t == clip {
            break;
        }
        let content = dom.scroll_width(t);
        if content.is_finite()
            && content > client + 1.0
            && is_transformed(dom, t)
            && runs_endless_animation(dom, t)
            && holds_row(dom, t)
        {
            return true;
        }
        inner = dom.parent(t);
    }
    false
}
```

`is_transformed` is true when `transform` or `translate` is other than
`none`. `holds_row` is true when two consecutive children with area sit side
by side on overlapping lines. `runs_endless_animation` is true for a running
CSS animation that never ends and moves the box.

The own-line truncation and the clip clamp:

```rust
// crates/core/src/browser/element_checks.rs:6002-6025
fn truncates_by_design(dom: &dyn Dom, el: ElId) -> bool {
    let overflow_x = dom.style(el, "overflowX");
    let axis = if overflow_x.is_empty() {
        dom.style(el, "overflow").split_whitespace().next().unwrap_or("").to_string()
    } else {
        overflow_x
    };
    if axis != "hidden" && axis != "clip" {
        return false;
    }
    let marker = dom.style(el, "textOverflow");
    if !marker.is_empty() && marker != "clip" {
        return true;
    }
    let clamp = dom.style(el, "webkitLineClamp");
    !clamp.is_empty() && clamp != "none"
}

pub(crate) fn truncates_its_own_line(dom: &dyn Dom, el: ElId) -> bool {
    generates_box(dom, el) && truncates_by_design(dom, el)
}
```

`generates_box` is true when the display is not `inline` and not `contents`.

```rust
// crates/core/src/browser/text_geometry.rs:391-404
pub fn clamp_to_own_clip(dom: &dyn Dom, el: ElId, left: f64, right: f64) -> (f64, f64) {
    let r = dom.rect(el);
    if !(r.all_finite() && r.width > 0.0) {
        return (left, right);
    }
    let border = dom.client_left(el);
    let clip_left = r.left + if border.is_finite() && border > 0.0 { border } else { 0.0 };
    let client = dom.client_width(el);
    let clip_right = if client.is_finite() && client > 0.0 { clip_left + client } else { r.right };
    (js::math_max(left, clip_left), js::math_min(right, clip_right))
}
```

The fixed-bar stand-down:

```rust
// crates/core/src/browser/quality.rs:2155-2175
fn in_a_fixed_bar(dom: &dyn Dom, el: ElId) -> bool {
    let vh = dom.inner_height();
    if !(vh.is_finite() && vh > 0.0) {
        return false;
    }
    let body = dom.body();
    let mut cur = dom.parent(el);
    while let Some(c) = cur {
        if Some(c) == body {
            break;
        }
        if dom.style(c, "position") == "fixed" {
            let r = dom.rect(c);
            if r.all_finite() && r.height > 0.0 && r.height < vh * FIXED_BAR_MAX_VIEWPORT_SHARE {
                return true;
            }
        }
        cur = dom.parent(c);
    }
    false
}
```

`FIXED_BAR_MAX_VIEWPORT_SHARE` is 0.5.

### Browser engine, page-level overflow form

`Side` is an enum whose `past(left, right, vw)` returns how far an extent
reaches past that side of the viewport (`-left` on the left,
`right - vw` on the right). `widest_past_edge` and `widest_holding_text`
walk the boxes for the widest one; `clip_cuts_text` tests whether a clip
cuts every paragraph on a side.

```rust
// crates/core/src/browser/quality.rs:3640-3722
pub fn check_page_overflow_dom(dom: &dyn Dom) -> Vec<BrowserFinding> {
    const RULE: &str = "body-text-viewport-edge";
    let vw = dom.inner_width();
    if !(vw.is_finite() && vw > 0.0) {
        return Vec::new();
    }
    let mut past: Vec<(ElId, Side, f64)> = Vec::new();
    for el in dom
        .query_all(None, "p, li, div, section, article, aside, main")
        .unwrap_or_default()
    {
        if !super::driver::element_is_scanned(dom, el) {
            continue;
        }
        let q = quality_input(dom, el, 0.0);
        let Some((left, right)) = body_text_edge_span(dom, &q) else {
            continue;
        };
        let sides: Vec<Side> = [Side::Left, Side::Right]
            .into_iter()
            .filter(|s| math_round(s.past(left, right, vw)) > 0.0)
            .collect();
        if sides.is_empty() {
            continue;
        }
        if super::painted::unpainted_for(dom, el, super::painted::PaintGate::Text).is_some()
            || super::driver::scoped_ignore_active(dom, el, RULE)
        {
            continue;
        }
        for s in sides {
            past.push((el, s, s.past(left, right, vw)));
        }
    }
    let Some(&(first, side, text_reach)) = past
        .iter()
        .fold(None, |acc: Option<&(ElId, Side, f64)>, p| match acc {
            Some(a) if a.2 >= p.2 => Some(a),
            _ => Some(p),
        })
    else {
        return Vec::new();
    };
    let on_side: Vec<&(ElId, Side, f64)> = past.iter().filter(|p| p.1 == side).collect();
    let blocks = on_side.len();
    let root_scroll = dom.document_element().and_then(|root| {
        let (scroll, client) = (dom.scroll_width(root), dom.client_width(root));
        let client = if client.is_finite() && client > 0.0 { client } else { vw };
        scroll.is_finite().then(|| scroll - client)
    });
    let cut_off = viewport_clips_x(dom)
        || side != scroll_side(dom)
        || root_scroll.is_some_and(|d| d <= 1.0)
        || on_side.iter().all(|&&(el, s, reach)| clip_cuts_text(dom, el, s, reach, vw));
    let scroll_reach = root_scroll.filter(|d| !cut_off && *d > 1.0);
    let widest_box = match scroll_reach {
        Some(limit) => widest_past_edge(dom, side, vw, limit + 1.0),
        None => widest_holding_text(dom, &past, side, vw),
    };
    let (widest, reach) = match widest_box {
        Some((el, d)) if d + 0.5 >= text_reach => (el, d),
        _ => (first, text_reach),
    };
    let name = overflow_element_name(dom, widest);
    let reach = number_to_string(math_round(reach));
    let blocks = format!("{} {}", blocks, if blocks == 1 { "block" } else { "blocks" });
    let vw = number_to_string(math_round(vw));
    let detail = if cut_off {
        format!(
            "text runs past the {} edge of the {vw}px viewport and is cut off: {name} reaches {reach}px past it, with text in {blocks}",
            side.name()
        )
    } else {
        format!(
            "page scrolls sideways at {vw}px: {name} reaches {reach}px past the {} edge, and text in {blocks} runs past it",
            side.name()
        )
    };
    vec![BrowserFinding::new(RULE, detail)]
}
```

### Page-overflow helpers

```rust
// crates/core/src/browser/quality.rs:3379-3390
fn viewport_clips_x(dom: &dyn Dom) -> bool {
    let root = dom
        .document_element()
        .map(|r| super::text_geometry::overflow_x(dom, r))
        .unwrap_or_default();
    let ox = if root.is_empty() || root == "visible" {
        dom.body().map(|b| super::text_geometry::overflow_x(dom, b)).unwrap_or_default()
    } else {
        root
    };
    matches!(ox.as_str(), "hidden" | "clip")
}
```

```rust
// crates/core/src/browser/quality.rs:3393-3406
fn scroll_side(dom: &dyn Dom) -> Side {
    let dir = dom
        .document_element()
        .map(|r| dom.style(r, "direction"))
        .filter(|d| !d.is_empty())
        .or_else(|| dom.body().map(|b| dom.style(b, "direction")))
        .unwrap_or_default();
    if dir == "rtl" {
        Side::Left
    } else {
        Side::Right
    }
}
```

```rust
// crates/core/src/browser/quality.rs:3415-3444
fn widest_past_edge(dom: &dyn Dom, side: Side, vw: f64, limit: f64) -> Option<(ElId, f64)> {
    let root = dom.document_element()?;
    let body = dom.body();
    let mut best: Option<(ElId, f64)> = None;
    let mut stack: Vec<ElId> = dom.children(root).into_iter().rev().collect();
    while let Some(el) = stack.pop() {
        let display = dom.style(el, "display");
        if display == "none" || dom.style(el, "position") == "fixed" {
            continue;
        }
        if NON_RENDERED_TAGS.contains(&tag_lower(dom, el).as_str()) {
            continue;
        }
        let r = dom.rect(el);
        if display != "contents" && r.all_finite() && (r.width > 0.0 || r.height > 0.0) {
            let d = side.past(r.left, r.right, vw);
            if d >= 1.0 && d <= limit && best.map_or(true, |(_, b)| d > b + 0.5) {
                best = Some((el, d));
            }
        }
        let is_body = Some(el) == body;
        let descends = is_body
            || (!super::text_geometry::clips_x(dom, el)
                && dom.namespace_uri(el) != "http://www.w3.org/2000/svg");
        if descends {
            stack.extend(dom.children(el).into_iter().rev());
        }
    }
    best
}
```

```rust
// crates/core/src/browser/quality.rs:3460-3494
fn widest_holding_text(dom: &dyn Dom, past: &[(ElId, Side, f64)], side: Side, vw: f64) -> Option<(ElId, f64)> {
    let root = dom.document_element();
    let mut best: Option<(ElId, f64)> = None;
    for &(el, s, _) in past {
        if s != side {
            continue;
        }
        let mut chain: Option<(ElId, f64)> = None;
        let mut cur = Some(el);
        while let Some(c) = cur {
            if Some(c) == root {
                break;
            }
            let r = dom.rect(c);
            if r.all_finite() && (r.width > 0.0 || r.height > 0.0) {
                let d = side.past(r.left, r.right, vw);
                let other = side.opposite().past(r.left, r.right, vw);
                let track = other >= 1.0
                    && (other - d).abs() > TRACK_MIN_ASYMMETRY_PX
                    && super::text_geometry::holds_row(dom, c)
                    && (translates_x(dom, c) || dom.parent(c).is_some_and(|p| translates_x(dom, p)));
                if d >= 1.0 && !track && chain.map_or(true, |(_, b)| d + 0.5 >= b) {
                    chain = Some((c, d));
                }
            }
            cur = dom.parent(c);
        }
        if let Some((c, d)) = chain {
            if best.map_or(true, |(_, b)| d > b + 0.5) {
                best = Some((c, d));
            }
        }
    }
    best
}
```

`TRACK_MIN_ASYMMETRY_PX` is 16.0. `translates_x` is true when a transform
matrix (`matrix3d` x at index 12, or `matrix` x at index 4) or the
`translate` property moves the box at least 1 px on the x axis.

```rust
// crates/core/src/browser/quality.rs:3564-3618
fn overflow_element_name(dom: &dyn Dom, el: ElId) -> String {
    let name = super::element_checks::class_selector(dom, el);
    if name != "div" {
        return name;
    }
    let id_of = |e: ElId| dom.attr(e, "id").map(|v| js::trim(&v).to_string()).filter(|v| !v.is_empty());
    if let Some(id) = id_of(el) {
        return format!("div#{id}");
    }
    let root = dom.document_element();
    let body = dom.body();
    let mut cur = dom.parent(el);
    while let Some(a) = cur {
        if Some(a) == root || Some(a) == body {
            break;
        }
        let tag = js::to_lower_case(&dom.tag_name(a));
        if let Some(id) = id_of(a) {
            return format!("div in {tag}#{id}");
        }
        let cls = super::element_checks::class_selector(dom, a);
        if cls != tag {
            let mut parts = cls.split('.');
            let head = parts.next().unwrap_or_default().to_string();
            let tokens: Vec<&str> = parts.take(OVERFLOW_ANCESTOR_CLASSES).collect();
            return format!("div in {head}.{}", tokens.join("."));
        }
        cur = dom.parent(a);
    }
    let text = dom.inner_text(el).unwrap_or_else(|| dom.text_content(el));
    let words: Vec<&str> = text.split_whitespace().collect();
    if words.is_empty() {
        return name;
    }
    let mut excerpt = String::new();
    let mut cut = false;
    for w in &words {
        let next = if excerpt.is_empty() { w.chars().count() } else { excerpt.chars().count() + 1 + w.chars().count() };
        if next > OVERFLOW_EXCERPT_CHARS {
            cut = true;
            break;
        }
        if !excerpt.is_empty() {
            excerpt.push(' ');
        }
        excerpt.push_str(w);
    }
    if excerpt.is_empty() {
        excerpt = words[0].chars().take(OVERFLOW_EXCERPT_CHARS).collect();
        cut = true;
    }
    let excerpt = excerpt.replace('"', "'");
    format!("div (\"{excerpt}{}\")", if cut { "…" } else { "" })
}
```

`OVERFLOW_EXCERPT_CHARS` is 40 and `OVERFLOW_ANCESTOR_CLASSES` is 3.

The rule sits in `PAINT_GATED_TEXT_RULES`
(`crates/core/src/browser/painted.rs:298-316`).

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/core/src/browser/painted.rs`.
