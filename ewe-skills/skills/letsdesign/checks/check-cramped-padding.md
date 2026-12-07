---
id: cramped-padding
name: Cramped padding
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs
  adapters: crates/html/src/quality.rs, crates/core/src/browser/hidden_mockup.rs, crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/cramped-padding.html, tests/fixtures/antipatterns/cramped-padding-measured.html, tests/fixtures/antipatterns/cramped-padding-edges.html, tests/fixtures/antipatterns/cramped-padding-dividers.html, tests/fixtures/antipatterns/cramped-padding-shell.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: cramped-padding

## 1. The law

Text is too close to the edge of its container.
The check fails in two shapes: an element whose own text has too little
space inside its border box for its font size, and a wrapper whose
children's text sits flush against a visible boundary with nothing to inset
it.
Category: `quality`. Severity: `warning`.

Add space inside bordered, outlined, or colored containers.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `fontSize` | number, px | The element's font size. |
| `textInsets` | four numbers, px | The measured space between the rendered glyphs and the inside of each border side. |
| `padding` | four numbers, px | The declared padding on each side. |
| `borderWidths`, `borderColors` | four numbers, four colors | Whether a visible border draws each side. |
| `background`, `outline` | style | Whether a fill or an outline draws a boundary. |
| `childRects` | list of rects | Where each child sits, to test insulation and overflow. |

## 3. Extraction

```mermaid
flowchart LR
  A[box with text or a boundary] --> B[measured inset or flush sides] --> C[cramped gate] --> D[pass or fail]
```

### 3.1 Live server

The check does not apply. There is no text or regex engine for this check,
and HTTP bytes cannot prove a measured inset. Return `not-applicable`.

### 3.2 Live browser

The engine is the cramped-padding block of `check_quality` in
`crates/core/src/browser/quality.rs`. Shape 1: for an element with its own
text and a visible boundary (at least two visible borders, or a visible
background), read the font size, the declared padding, and the measured
insets from `direct_text_insets`. Shape 2: for a wrapper with no direct text
and a visible boundary, read the declared padding, the child rectangles, and
the measured glyph sides from `text_descendants_flush_sides`.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static form is the
cramped-padding block of `check_quality` in `crates/html/src/quality.rs`. It
implements only the flush shape, from declared padding and child insulation.
The measured shape is rect-gated and never fires statically. Limits: no
layout, so no measured glyph inset and no margin-collapse measurement.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A label flush against its filled button is
the same shape in SwiftUI `padding`, Compose `Modifier.padding`, UIKit
`contentEdgeInsets`, and Android Views `setPadding`. Read the declared
padding. A declared inset is not a measured glyph gap. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

Shape 1, the measured form, is browser-only:

| Gate | Condition | Constant |
|---|---|---|
| Vertical floor | `max(4, fontSize * 0.3)` | 4.0, 0.3 |
| Horizontal floor | `max(8, fontSize * 0.5)` | 8.0, 0.5 |
| Cramped | declared padding below the floor and measured inset below it | both |

The glyph inset, not the font content area, decides. The finding reports the
measured inset and the floor, for example "3px of space beside the text
(need >=8px for 16px text)".

Shape 2, the flush form, runs in both engines:

| Gate | Condition | Constant |
|---|---|---|
| Padding | declared padding at or below 2 px counts as no inset | 2.0 |
| Child insulation | a child at least 4 px inside clears a side | 4.0 |
| Overflow | a child past the box by more than 1 px is clipped, not snug | 1.0 |
| Boundary | a visible border, outline, or background draws the side | exclusion |

The browser engine also requires the measured glyphs to be flush. The static
engine cannot measure them and relies on declared padding and child
insulation alone. The finding names the boundary and the sides, for example
"children flush against border+bg on all sides (no inset)".

Pass: no side is cramped. Fail: one finding. There is no advisory condition,
except that a finding inside a drawn product mockup reports as advisory.

```rust
let v_thresh = js::math_max(4.0, font_size * 0.3);
let h_thresh = js::math_max(8.0, font_size * 0.5);
```

### Portable algorithm

Run the two shapes in order. The measured shape is browser-only. The flush
shape runs in both engines.

Measured shape (browser):

1. Require the element to have its own text longer than 20 characters, a
   rendered box wider than 100 px and taller than 30 px, a display that is
   not `inline`, and to not be a `code` outside a `pre`.
2. Read the four border widths and colors. A side is visible when its width
   is above 0 and its color is not transparent. Count the visible sides.
3. `hasBackground` is true when the element draws a visible background. When
   the visible border count is below 2 and there is no visible background,
   stop this shape.
4. Measure the glyph band. The inset on a side is the gap between the glyph
   band and the inside of that border side. A glyph band that runs past the
   border box clamps to the border, an inset of zero.
5. Choose the vertical sides: top when there is a background or the top
   border is visible; bottom when there is a background or the bottom border
   is visible. Choose the horizontal sides: left and right likewise. A
   background that spans the window (its box reaches both window edges
   within 2 px) does not count as a left or right side.
6. Read the declared padding on the chosen sides. Compute the smallest
   declared padding (`minPad`) and the smallest measured inset (`minInset`)
   over the vertical sides, then over the horizontal sides.
7. The vertical floor is `max(4, fontSize * 0.3)`. The horizontal floor is
   `max(8, fontSize * 0.5)`.
8. A side pair is cramped when `minPad < floor` and `minInset < floor`.
   Report the vertical pair first. When it does not cramp, report the
   horizontal pair. One finding per element.

Flush shape (both engines):

1. Require the element to be outside `FLUSH_SKIP_TAGS` (`HTML, BODY, MAIN,
   HEADER, FOOTER, NAV, ARTICLE, ASIDE, BUTTON, A, LABEL, SUMMARY, CODE,
   PRE, INPUT, TEXTAREA, SELECT, FORM, FIGURE, TABLE, TBODY, THEAD, TR, TD,
   TH`), to have no direct text, to be positioned neither `fixed` nor
   `absolute`, to draw a box (width and height above 0, display not
   `inline`), and to have children.
2. Read the visible border sides (width above 0 and a non-transparent
   color), the visible outline (width above 0, a non-transparent color, and
   a style other than `none`; a shorthand `outline` value is read with
   `OUTLINE_W_RE`, `OUTLINE_STYLE_RE`, and `OUTLINE_COLOR_RE`), and the
   visible background. A background is visible when it is not transparent,
   it differs from the canvas or from any opaque ancestor fill it sits on,
   and no same-filled layer or neighbor makes its edge invisible. Stop when
   none of the three is visible.
3. Read the declared padding per side. `PAD_THRESHOLD` is 2 px,
   `CHILD_INSULATE_THRESHOLD` is 4 px, `OVERFLOW_TOLERANCE` is 1 px.
4. A side overflows when a direct child's box runs past the box on that
   side by more than 1 px. Past-the-edge content is clipped, not snug, so a
   clipped child does not make the side flush.
5. A side insulates when a child's box edge sits at least 4 px inside the
   box on that side, or when a statically positioned child declares at
   least 4 px of its own padding or margin on that side. A child's margin
   maps to the parent's side: its top or bottom margin counts only while it
   is held inside the box, which holds whenever the parent or an unwrapped
   transparent shell stops margin collapse on that side (a border or
   padding on the side, an overflow clip, or a display that holds child
   margins: flex, grid, `flow-root`, a float, or any display other than
   block and `list-item`). The static walk descends at most
   `MAX_INSULATE_DEPTH` (4) levels through single-child shells.
6. In the browser engine, a side is text-flush when a descendant's measured
   glyphs land within the flush threshold of the side's outer edge and no
   clip cuts them there. The drawn scale is `scale = rect.width / layout
   width` when the layout width is known, above zero, and the ratio is over
   0.05 and under 0.95; otherwise 1. The threshold is 4 px times the scale.
   In a chip under 27.5 px tall the glyphs are measured, and the threshold
   is `min(4, fontSize * 0.25)` px, times the scale. Text more than the
   threshold past the edge is not flush.
7. A side is flush when all four hold: `padding <= 2`, not insulated, not
   overflowing, and (browser only) text-flush.
8. A side is bounded when it draws a visible border, a visible outline, or a
   visible background, except a full-width background band on the left or
   right, or a fill that continues past the side onto a same-filled
   neighbor.
9. When at least one flush side is bounded and a child holds text longer
   than 4 characters, report one finding naming the boundary and the sides.
   Tie-break: all four sides report as "all sides".

Pass: no side is cramped or flush. Fail: one finding.

### Named helpers

- `line_pitch_px(dom, el, own)` is the line pitch the element's text lands
  on. For a block (a display other than `inline`) it is `own`, the element's
  own resolved line-height. For an inline it climbs to the first block or
  `contents` ancestor and uses that block's resolved line-height when the
  value is finite and taller than `own`; otherwise `own`. The block's strut
  sets the pitch an inline's line boxes land on.
- `text_line_count(text_height, pitch, font_size)` is how many line boxes a
  text rect `text_height` tall spans on lines `pitch` apart. It is 1 when
  the height or the pitch is not finite or the pitch is 0 or below.
  Otherwise the content area is `font_size * 1.2`, the lines after the first
  are `round((text_height - content_area) / pitch)`, and the count is
  `1 + max(0, after_first)`.
- `NORMAL_LINE_HEIGHT_EM` is `1.2`. It is the default line-height, in ems,
  used when an element's own `line-height` does not resolve.
- `CANVAS_BACKGROUND` is `rgb(255, 255, 255)`, the white canvas a browser
  paints behind a page that sets no background of its own under the light
  colour scheme.
- `canvas_is_light(scheme)` is true when the lowercased `color-scheme` does
  not contain `dark`. Only a plainly light scheme lets the canvas comparison
  run.
- `gradient_paints_only(dom, node, el, fill)` is true when `node`'s
  `background-image` is gradients alone and every colour they paint that
  shows (alpha over 0.05) nearly matches `fill`, so a box of that fill laid
  on it draws no edge. It is false for an empty or `none` image, a `url(...)`
  image, a gradient drawn at a `background-size` that does not fill the box,
  or colours that do not match. A transparent lead is read only in the one
  hard-edge shape `linear-gradient(to <side>, transparent <len>, <colour>
  <len>)`, and only when `el` lies wholly in the filled part.
- `colors_nearly_match(a, b)` is true when both colours parse, their alpha
  differs by at most 0.03, and their largest red, green, or blue channel
  differs by at most 3.0. It is false when either colour does not parse.
- `drawn_inner_edge(dom, el)` is the depth, per side `[top, right, bottom,
  left]`, an edge is drawn into the box by an inset `box-shadow` ring or by
  an outline a negative `outline-offset` pulls inside. For a visible inset
  layer with x, y, blur, and spread lengths, the depth is `spread + y` on
  top, `spread - x` on right, `spread - y` on bottom, and `spread + x` on
  left. A pulled-in outline adds the offset's depth on every side. The value
  is infinite (no reading) when the capture recorded neither `box-shadow`
  nor `outline-offset`.
- `candidates` is the result of querying the wrapper's descendants with the
  text-edge query `a, button, code, dd, dt, figcaption, h1..h6, li, p, pre,
  span, td, th`, then keeping each node that is one of those tags, holds its
  own meaningful text, is not set to a font size under 1 px without a
  measurable rect, has a box with width and height above 0, intersects the
  wrapper's box, and reaches at least one side within the edge threshold.
- `cut_top`, `cut_right`, `cut_bottom`, and `cut_left` are the clip cuts the
  flush walk reads. Each is true when a clipping box between the text node
  and the wrapper cuts the text past that box's inner edge by more than
  `CLIP_CUT_TOLERANCE_PX` (0.5 px) times the drawn scale. Text cut that way
  is cut off, not flush.
- `holds_child_margins(dom, e)` (the browser form) is true when the element
  keeps its children's vertical margins inside it: its display is anything
  other than empty, `block`, or `list-item` (flex, grid, `flow-root`, and so
  on), or, for those displays, its float is set and not `none`. Only plain
  block flow lets the margins collapse through.
- `is_transparent_shell_for_flush(dom, child)` is true for a padding-free
  wrapper with no edge of its own: not a table part, stacked (block flow or
  a column flex), no padding, no `box-shadow`, not positioned `fixed` or
  `absolute`, no scroll or clip on any axis, no visible border, no visible
  outline, no visible background, no meaningful direct text, and with
  children.
- `is_offset_box(dom, e)` is true when a transform (other than empty or
  `none`), or a `relative` or `sticky` position with a `top`, `right`,
  `bottom`, or `left` that is not `auto` and not zero, moves the box off
  where the layout put it.
- `raster_covers(dom, layer, r)` is true when a box laid under the element's
  rect paints a photo there: an `img` or `video`, itself or inside it, whose
  own rect covers `r` and that paints (not `display: none` or `visibility:
  hidden`, and no opacity at or under 0.05 between it and the layer).
- `painted_at_capture(dom, el)` is true when a visitor sees the element
  painted at rest, counting its own opacity: nothing the paint gate reads
  marks it unpainted.

## 5. Result JSON

```json
{
  "check": "cramped-padding",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "cramped-padding",
      "severity": "warning",
      "message": "4px of space beside the text (need >=8px for 16px text)",
      "selector": ".chip",
      "file": null,
      "line": 0,
      "snippet": "padding: 2px 4px;",
      "values": { "shape": "measured", "insetPx": 4, "thresholdPx": 8 },
      "advisory": false
    }
  ],
  "inputs": { "shape": "measured", "insetPx": 4, "thresholdPx": 8 },
  "evidence": { "url": "https://example.com/" },
  "notes": []
}
```

## 6. Examples

Should flag. A colored chip holds 16 px text with 4 px of side padding.

```html
<style>
  .chip { display: inline-block; background: #eee; padding: 2px 4px; font-size: 16px; }
</style>
<span class="chip">Label</span>
```

Should pass. The same chip gives the text 8 px on each side.

```html
<style>
  .chip { display: inline-block; background: #eee; padding: 4px 8px; font-size: 16px; }
</style>
<span class="chip">Label</span>
```

Fixture: `tests/fixtures/antipatterns/cramped-padding.html`. The measured,
edges, dividers, and shell variants cover the two shapes and the exclusions.

Verified against: the `cramped-padding*.html` fixtures in `tests/fixtures/antipatterns/`; their `tests/oracle/golden/detect-fixture-json-*-html.json` goldens report 5, 6, 8, 4, and 9 cramped-padding findings.

## 7. Source fidelity

The Rust browser law is the cramped-padding block of `check_quality` in
`crates/core/src/browser/quality.rs`, with `direct_text_insets` and
`text_descendants_flush_sides`. The static law is the matching block in
`crates/html/src/quality.rs`. The measured shape never fires statically.
`cramped-padding` sits in `DROP_RULES` in
`crates/core/src/browser/hidden_mockup.rs` and in the paint-gated text rules
in `crates/core/src/browser/painted.rs`. The JavaScript original is
`checks.mjs#checkQuality`. No `JS-PARITY` note exists. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `audit` verb. With no
runner, this Node script uses `playwright` to read the computed style and the
glyph rects, and applies the measured shape. It cannot reproduce the flush
shape's child-insulation walk, and it reports only the first cramped element.

```javascript
// cramped-padding-fallback.mjs — run: node cramped-padding-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the measured inset; it
// does not run the static engine's cascade or the flush shape.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
await page.goto(url, { waitUntil: "networkidle" });

const finding = await page.evaluate(() => {
  const union = (a, b) => {
    const left = Math.min(a.left, b.left), top = Math.min(a.top, b.top);
    return { left, top, right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom) };
  };
  const transparent = (c) => !c || c === "transparent" || /rgba\(\s*0+,?\s*0+,?\s*0+,?\s*0(?:\.0+)?\s*\)/i.test(c);
  const round1 = (v) => Math.round(v * 10) / 10;
  const SIDES = ["Top", "Right", "Bottom", "Left"];
  for (const el of document.querySelectorAll("body *")) {
    const cs = getComputedStyle(el);
    if (cs.display === "inline") continue;
    const rect = el.getBoundingClientRect();
    if (!(rect.width > 100 && rect.height > 30)) continue;
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (own.trim().length <= 20) continue;
    const size = parseFloat(cs.fontSize) || 16;
    const border = SIDES.map((s) => parseFloat(cs["border" + s + "Width"]) || 0);
    const borderVisible = SIDES.map((s) => border[SIDES.indexOf(s)] > 0 && !transparent(cs["border" + s + "Color"]));
    const borderCount = borderVisible.filter(Boolean).length;
    const bg = cs.backgroundColor;
    const hasBg = !transparent(bg);
    if (!(borderCount >= 2 || hasBg)) continue;
    let t = null;
    for (const n of el.childNodes) {
      if (n.nodeType !== Node.TEXT_NODE) continue;
      const r = document.createRange();
      r.selectNodeContents(n);
      for (const rr of r.getClientRects()) {
        if (rr.width <= 0 || rr.height <= 0) continue;
        t = t ? union(t, rr) : rr;
      }
    }
    if (!t) continue;
    const pad = SIDES.map((s) => parseFloat(cs["padding" + s]) || 0);
    const insets = [
      t.top - (rect.top + border[0]),
      (rect.right - border[1]) - t.right,
      (rect.bottom - border[2]) - t.bottom,
      t.left - (rect.left + border[3]),
    ];
    const layoutWidth = document.documentElement.clientWidth || window.innerWidth;
    const fullBleed = hasBg && rect.left <= 2 && rect.right >= layoutWidth - 2;
    const vSides = [hasBg || borderVisible[0] ? 0 : null, hasBg || borderVisible[2] ? 2 : null].filter((x) => x !== null);
    const hSides = [(hasBg && !fullBleed) || borderVisible[3] ? 3 : null, (hasBg && !fullBleed) || borderVisible[1] ? 1 : null].filter((x) => x !== null);
    const min = (sides, arr) => Math.min(...sides.map((s) => arr[s]));
    const vThresh = Math.max(4, size * 0.3);
    const hThresh = Math.max(8, size * 0.5);
    if (min(vSides, pad) < vThresh && min(vSides, insets) < vThresh) {
      return `${round1(min(vSides, insets))}px of space above and below the text (need >=${vThresh.toFixed(1)}px for ${size}px text)`;
    }
    if (min(hSides, pad) < hThresh && min(hSides, insets) < hThresh) {
      return `${round1(min(hSides, insets))}px of space beside the text (need >=${hThresh.toFixed(1)}px for ${size}px text)`;
    }
  }
  return null;
});

console.log(JSON.stringify({
  check: "cramped-padding",
  surface: "browser",
  target: url,
  status: finding ? "fail" : "pass",
  severity: "warning",
  findings: finding ? [{
    check: "cramped-padding", severity: "warning", message: finding,
    selector: null, file: null, line: 0, snippet: null, values: {}, advisory: false,
  }] : [],
  inputs: {},
  evidence: { url },
  notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- The static engine cannot measure glyphs and reports only the flush shape.
- The background boundary's photo and paint reads (`raster_covers`,
  `painted_at_capture`) are browser-only; the static engine compares only
  the declared background colours.
- A full-bleed background that spans the window is not a side boundary.
- A box whose content runs past its edge is clipped, not snug, and passes.
- A child's own padding or margin at least 4 px clears its side; a child's
  vertical margin clears only while the parent or an unwrapped shell stops
  margin collapse on that side (a border, padding, clip, or a display that
  holds child margins). A statically positioned child moved by an offset has
  its declared padding cancelled.
- The static insulation walk looks at most `MAX_INSULATE_DEPTH` (4) levels
  below a child.
- The drawn scale reads only a transform that shrinks the box to under 0.95
  of its layout width and over 0.05; any other box measures at scale 1.
- A same-filled neighbor removes a fill's edge only when it abuts within
  1.5 px and overlaps at least 90% of the side; the walk climbs at most 4
  ancestors, descends at most 6 levels, and reads at most 200 boxes per
  side.
- The glyph band moves only the vertical edges of a text rect; a rect
  already no taller than its em boxes is returned as it is.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Browser engine, measured shape

```rust
// crates/core/src/browser/quality.rs:2324-2434
    if !is_inline_code
        && has_direct_text
        && text_len > 20
        && rect.width > 100.0
        && st("display") != "inline"
        && rect.height > 30.0
    {
        let borders = [
            spx("borderTopWidth"),
            spx("borderRightWidth"),
            spx("borderBottomWidth"),
            spx("borderLeftWidth"),
        ];
        let border_visible = [
            borders[0] > 0.0 && !css_color_is_transparent(Some(&st("borderTopColor"))),
            borders[1] > 0.0 && !css_color_is_transparent(Some(&st("borderRightColor"))),
            borders[2] > 0.0 && !css_color_is_transparent(Some(&st("borderBottomColor"))),
            borders[3] > 0.0 && !css_color_is_transparent(Some(&st("borderLeftColor"))),
        ];
        let border_count = border_visible.iter().filter(|v| **v).count();
        let has_bg = has_visible_background_boundary(dom, el);
        if let Some(insets) = (border_count >= 2 || has_bg)
            .then(|| direct_text_insets(dom, el, rect, &borders))
            .flatten()
        {
            let mut v_sides: Vec<usize> = Vec::new();
            let mut h_sides: Vec<usize> = Vec::new();
            if has_bg || border_visible[0] {
                v_sides.push(0);
            }
            if has_bg || border_visible[2] {
                v_sides.push(2);
            }
            let layout_width = dom
                .document_element()
                .map(|h| dom.client_width(h))
                .filter(|w| *w > 0.0 && *w <= viewport_width)
                .unwrap_or(viewport_width);
            let full_bleed_bg = has_bg
                && viewport_width > 0.0
                && rect.left <= 2.0
                && rect.right >= layout_width - 2.0;
            if (has_bg && !full_bleed_bg) || border_visible[3] {
                h_sides.push(3);
            }
            if (has_bg && !full_bleed_bg) || border_visible[1] {
                h_sides.push(1);
            }
            let pad_names = ["paddingTop", "paddingRight", "paddingBottom", "paddingLeft"];
            let min_over = |sides: &[usize], f: &dyn Fn(usize) -> f64| {
                sides.iter().map(|&s| f(s)).fold(f64::INFINITY, js::math_min)
            };
            let pad_of = |s: usize| spx(pad_names[s]);
            let v_min = min_over(&v_sides, &pad_of);
            let h_min = min_over(&h_sides, &pad_of);
            let v_thresh = js::math_max(4.0, font_size * 0.3);
            let h_thresh = js::math_max(8.0, font_size * 0.5);
            let inset_of = |s: usize| insets[s];
            let v_inset = min_over(&v_sides, &inset_of);
            let h_inset = min_over(&h_sides, &inset_of);
            let v_cramped = v_min < v_thresh && v_inset < v_thresh;
            let h_cramped = h_min < h_thresh && h_inset < h_thresh;
            let px = |v: f64| number_to_string(math_round(v * 10.0) / 10.0);
            if v_cramped {
                findings.push(RuleHit::new(
                    "cramped-padding",
                    format!(
                        "{}px of space above and below the text (need ≥{}px for {}px text)",
                        px(v_inset),
                        to_fixed(v_thresh, 1),
                        number_to_string(font_size)
                    ),
                ));
            } else if h_cramped {
                findings.push(RuleHit::new(
                    "cramped-padding",
                    format!(
                        "{}px of space beside the text (need ≥{}px for {}px text)",
                        px(h_inset),
                        to_fixed(h_thresh, 1),
                        number_to_string(font_size)
                    ),
                ));
            }
        }
    }
```

The measured inset comes from `direct_text_insets`, which reads the direct
text rect, keeps the line boxes that cross it, clips to the glyph band and
the border box, and returns the four gaps to the inner border sides.

```rust
// crates/core/src/browser/quality.rs:715-763
fn direct_text_insets(dom: &dyn Dom, el: ElId, rect: &Rect, border: &[f64; 4]) -> Option<[f64; 4]> {
    let t = dom.direct_text_rect(el)?;
    if t.width <= 0.0 || t.height <= 0.0 {
        return None;
    }
    let t = match dom.text_line_rects(el) {
        Some(lines) if !lines.is_empty() => {
            let crosses = |l: &Rect, b: &Rect| {
                l.top < b.bottom && l.bottom > b.top && l.left < b.right && l.right > b.left
            };
            let kept = lines
                .iter()
                .filter(|l| l.all_finite() && crosses(l, &t) && crosses(l, rect))
                .fold(None::<Rect>, |acc, l| {
                    Some(match acc {
                        None => *l,
                        Some(a) => {
                            let left = js::math_min(a.left, l.left);
                            let top = js::math_min(a.top, l.top);
                            Rect::from_xywh(
                                left,
                                top,
                                js::math_max(a.right, l.right) - left,
                                js::math_max(a.bottom, l.bottom) - top,
                            )
                        }
                    })
                })?;
            clamp_to(&kept, &t)?
        }
        _ => t,
    };
    let t = glyph_band(dom, el, &t);
    let t = clamp_to(&t, rect)?;
    Some([
        t.top - (rect.top + border[0]),
        (rect.right - border[1]) - t.right,
        (rect.bottom - border[2]) - t.bottom,
        t.left - (rect.left + border[3]),
    ])
}
```

### Browser engine, flush shape

The middle of the block computes `children_overflow`, `children_insulate`
(from child rects and declarations, after unwrapping transparent shells) and
`text_flush` (from `text_descendants_flush_sides`). The decisive gate and
return follow.

```rust
// crates/core/src/browser/quality.rs:2438-2745
    {
        let upper_tag = js::to_upper_case(tag);
        let el_position = st("position");
        let children = dom.children(el);
        let el_is_box = rect.width > 0.0 && rect.height > 0.0 && st("display") != "inline";
        if !FLUSH_SKIP_TAGS.contains(&upper_tag.as_str())
            && !has_direct_text
            && el_position != "fixed"
            && el_position != "absolute"
            && el_is_box
            && !children.is_empty()
        {
            let border_w = [
                spx("borderTopWidth"),
                spx("borderRightWidth"),
                spx("borderBottomWidth"),
                spx("borderLeftWidth"),
            ];
            let bc = |k: &str| css_color_is_transparent(Some(&st(k)));
            let border_visible = [
                border_w[0] > 0.0 && !bc("borderTopColor"),
                border_w[1] > 0.0 && !bc("borderRightColor"),
                border_w[2] > 0.0 && !bc("borderBottomColor"),
                border_w[3] > 0.0 && !bc("borderLeftColor"),
            ];
            let mut outline_w = spx("outlineWidth");
            let mut outline_style_val = st("outlineStyle");
            let mut outline_color_val = st("outlineColor");
            let outline_short = st("outline");
            if outline_w == 0.0 && !outline_short.is_empty() {
                if let Some(m) = OUTLINE_W_RE.captures(&outline_short) {
                    outline_w = pf0(m.get(1).map(|x| x.as_str()).unwrap_or(""));
                }
                if outline_style_val.is_empty() {
                    outline_style_val = if OUTLINE_STYLE_RE.is_match(&outline_short) {
                        "solid".to_string()
                    } else {
                        String::new()
                    };
                }
                if outline_color_val.is_empty() {
                    if let Some(m) = OUTLINE_COLOR_RE.captures(&outline_short) {
                        outline_color_val = m.get(1).map(|x| x.as_str()).unwrap_or("").to_string();
                    }
                }
            }
            let outline_visible = outline_w > 0.0
                && !css_color_is_transparent(Some(&outline_color_val))
                && !outline_style_val.is_empty()
                && outline_style_val != "none";
            let bg_visible = has_visible_background_boundary(dom, el) && !backdrop_layer_matches(dom, el);
            let any_visible = border_visible.iter().any(|b| *b) || outline_visible || bg_visible;
            if any_visible {
                let len = |e: ElId, k: &str| {
                    resolve_length_px(Some(&dom.style(e, k)), font_size).unwrap_or(0.0)
                };
                let pad = [
                    len(el, "paddingTop"),
                    len(el, "paddingRight"),
                    len(el, "paddingBottom"),
                    len(el, "paddingLeft"),
                ];
                const PAD_THRESHOLD: f64 = 2.0;
                const CHILD_INSULATE_THRESHOLD: f64 = 4.0;
                const OVERFLOW_TOLERANCE: f64 = 1.0;
                let mut children_overflow = [false; 4];
                let mut children_insulate = [false; 4];
                // A single padding-free wrapper with no edge of its own renders
                // where its children do, so the inset is measured at its
                // children (one level, up to 3 deep). Overflow stays on the
                // direct children. Insulation through an unwrapped shell needs
                // every child to hold its side.
                let mut effective: Vec<ElId> = children.clone();
                let mut unwrapped = false;
                let mut shells_stop_collapse = [holds_child_margins(dom, el); 4];
                for _ in 0..3 {
                    if effective.len() != 1 {
                        break;
                    }
                    let only = effective[0];
                    if !is_transparent_shell_for_flush(dom, only) {
                        break;
                    }
                    let inner = dom.children(only);
                    if inner.is_empty() {
                        break;
                    }
                    let held = holds_child_margins(dom, only);
                    for (s, side) in ["Top", "Right", "Bottom", "Left"].iter().enumerate() {
                        if held || style_px(dom, only, &format!("border{side}Width")) > 0.0 {
                            shells_stop_collapse[s] = true;
                        }
                    }
                    effective = inner;
                    unwrapped = true;
                }
                for &child in &children {
                    // A shell an offset carried past the edge is not content
                    // running out of the box; the measured text decides.
                    if unwrapped && is_offset_box(dom, child) {
                        continue;
                    }
                    let cr = dom.rect(child);
                    if cr.width > 0.0 && cr.height > 0.0 {
                        if rect.top - cr.top > OVERFLOW_TOLERANCE {
                            children_overflow[0] = true;
                        }
                        if cr.right - rect.right > OVERFLOW_TOLERANCE {
                            children_overflow[1] = true;
                        }
                        if cr.bottom - rect.bottom > OVERFLOW_TOLERANCE {
                            children_overflow[2] = true;
                        }
                        if rect.left - cr.left > OVERFLOW_TOLERANCE {
                            children_overflow[3] = true;
                        }
                    }
                }
                // The measured glyphs settle a side: a declared padding a
                // transform deeper down cancels (`padding: 32px` with a child
                // carried 30px left) cannot clear text the browser sees on the
                // boundary, and neither can a short label sitting on it.
                let text_flush = text_descendants_flush_sides(dom, el, rect);
                // A child's vertical margin only escapes the coloured box when
                // no border, padding or clip on that side holds it there.
                let clips = ["overflow", "overflowX", "overflowY"].iter().any(|key| {
                    matches!(
                        js::to_lower_case(js::trim(&dom.style(el, key))).as_str(),
                        "hidden" | "scroll" | "auto"
                    )
                });
                let mut eff_insulate: Vec<[bool; 4]> = Vec::with_capacity(effective.len());
                for &child in &effective {
                    let mut ins = [false; 4];
                    let child_pad = [
                        len(child, "paddingTop"),
                        len(child, "paddingRight"),
                        len(child, "paddingBottom"),
                        len(child, "paddingLeft"),
                    ];
                    let child_margin = [
                        len(child, "marginTop"),
                        len(child, "marginRight"),
                        len(child, "marginBottom"),
                        len(child, "marginLeft"),
                    ];
                    let cr = dom.rect(child);
                    if cr.width > 0.0 && cr.height > 0.0 {
                        if cr.top - rect.top >= CHILD_INSULATE_THRESHOLD {
                            ins[0] = true;
                        }
                        if rect.right - cr.right >= CHILD_INSULATE_THRESHOLD {
                            ins[1] = true;
                        }
                        if rect.bottom - cr.bottom >= CHILD_INSULATE_THRESHOLD {
                            ins[2] = true;
                        }
                        if cr.left - rect.left >= CHILD_INSULATE_THRESHOLD {
                            ins[3] = true;
                        }
                    }
                    // A relatively positioned child can cancel its own declared
                    // padding with an offset, and an out-of-flow child's
                    // declarations describe its own box, not this one. For
                    // those the measured rect above is the whole answer; only
                    // statically laid out children earn clearance from their
                    // declarations.
                    let child_pos = js::to_lower_case(js::trim(&dom.style(child, "position")));
                    // Inside an unwrapped shell a vertical margin collapses
                    // through it unless the shell or this box stops collapse.
                    let margin_counts = |s: usize| {
                        !(unwrapped
                            && (s == 0 || s == 2)
                            && !shells_stop_collapse[s]
                            && !(border_w[s] > 0.0 || pad[s] > 0.0 || clips))
                    };
                    if matches!(child_pos.as_str(), "" | "static") {
                        for s in 0..4 {
                            if child_pad[s] >= CHILD_INSULATE_THRESHOLD
                                || (margin_counts(s)
                                    && child_margin[s] >= CHILD_INSULATE_THRESHOLD)
                            {
                                ins[s] = true;
                            }
                        }
                    }
                    for s in 0..4 {
                        if ins[s] {
                            // Direct children keep the historical any-child
                            // clears; unwrapped shells are resolved below.
                            if !unwrapped {
                                children_insulate[s] = true;
                            }
                        }
                    }
                    eff_insulate.push(ins);
                }
                if unwrapped && !eff_insulate.is_empty() {
                    for s in 0..4 {
                        if eff_insulate.iter().all(|ins| ins[s]) && !text_flush[s] {
                            children_insulate[s] = true;
                        }
                    }
                }
                let full_bleed_bg_band = viewport_width > 0.0
                    && rect.width >= viewport_width * 0.94
                    && bg_visible
                    && !outline_visible;
                let side_names = ["top", "right", "bottom", "left"];
                let mut flush_sides: Vec<&str> = Vec::new();
                for s in 0..4 {
                    if !(pad[s] <= PAD_THRESHOLD
                        && !children_insulate[s]
                        && !children_overflow[s]
                        && text_flush[s])
                    {
                        continue;
                    }
                    let side_bounded = border_visible[s]
                        || outline_visible
                        || (bg_visible
                            && !(full_bleed_bg_band && (s == 1 || s == 3))
                            && !side_meets_same_fill(dom, el, rect, s));
                    if side_bounded {
                        flush_sides.push(side_names[s]);
                    }
                }

                if !flush_sides.is_empty() {
                    let mut has_text_child = false;
                    for &child in &children {
                        let child_text = js::trim(&dom.text_content(child)).to_string();
                        if utf16_len(&child_text) > 4 {
                            has_text_child = true;
                            break;
                        }
                    }
                    if has_text_child {
                        let cls_all = dom.class_name_prop(el).unwrap_or_default();
                        let cls_all = js::trim(&cls_all).to_string();
                        let cls = if cls_all.is_empty() {
                            String::new()
                        } else {
                            WS_RE.split(&cls_all).next().unwrap_or("").to_string()
                        };
                        let mut boundary_parts: Vec<String> = Vec::new();
                        let border_sides_visible: Vec<&str> = (0..4)
                            .filter(|i| border_visible[*i])
                            .map(|i| side_names[i])
                            .collect();
                        if border_sides_visible.len() == 4 {
                            boundary_parts.push("border".to_string());
                        } else if !border_sides_visible.is_empty() {
                            boundary_parts.push(format!("border-{}", border_sides_visible.join("/")));
                        }
                        if outline_visible {
                            boundary_parts.push("outline".to_string());
                        }
                        if bg_visible {
                            boundary_parts.push("bg".to_string());
                        }
                        let sides_label = if flush_sides.len() == 4 {
                            "all sides".to_string()
                        } else {
                            flush_sides.join("/")
                        };
                        let tl = js::to_lower_case(tag);
                        let ident = if !cls.is_empty() {
                            format!("<{}> \"{}\"", tl, cls)
                        } else {
                            format!("<{}>", tl)
                        };
                        findings.push(RuleHit::new(
                            "cramped-padding",
                            format!(
                                "{}: children flush against {} on {} (no inset)",
                                ident,
                                boundary_parts.join("+"),
                                sides_label
                            ),
                        ));
                    }
                }
            }
        }
    }
```

### Flush shape helpers

The skip tags and the outline shorthand patterns:

```rust
// crates/core/src/browser/quality.rs:52-72
re!(OUTLINE_W_RE, r"([0-9]+(?:\.[0-9]+)?)\s*px");
re!(
    OUTLINE_STYLE_RE,
    r"(?-u:\b)(solid|dashed|dotted|double|groove|ridge|inset|outset)(?-u:\b)"
);
re!(
    OUTLINE_COLOR_RE,
    format!(r"(rgba?\([^)]+\)|#[0-9a-fA-F]{{3,8}}|[a-zA-Z]+){}*$", js::WS)
);

const FLUSH_SKIP_TAGS: &[&str] = &[
    "HTML", "BODY", "MAIN", "HEADER", "FOOTER", "NAV", "ARTICLE", "ASIDE", "BUTTON", "A", "LABEL",
    "SUMMARY", "CODE", "PRE", "INPUT", "TEXTAREA", "SELECT", "FORM", "FIGURE", "TABLE", "TBODY",
    "THEAD", "TR", "TD", "TH",
];
```

A background is a boundary when it is not transparent and not the same
color as the ground it sits on:

```rust
// crates/core/src/browser/quality.rs:284-306
pub fn has_visible_background_boundary(dom: &dyn Dom, el: ElId) -> bool {
    let bg = dom.style(el, "backgroundColor");
    if css_color_is_transparent(Some(&bg)) {
        return false;
    }
    let mut parent = dom.parent(el);
    while let Some(p) = parent {
        if gradient_paints_only(dom, p, el, &bg) {
            return false;
        }
        let parent_bg = dom.style(p, "backgroundColor");
        if !css_color_is_transparent(Some(&parent_bg)) {
            return !colors_nearly_match(Some(&bg), Some(&parent_bg));
        }
        parent = dom.parent(p);
    }
    if !canvas_is_light(&dom.style(el, "colorScheme")) {
        return true;
    }
    !colors_nearly_match(Some(&bg), Some(CANVAS_BACKGROUND))
}
```

A fill that lies on a layer or a neighbor painting the same color draws no
edge a reader sees:

```rust
// crates/core/src/browser/quality.rs:553-591
fn backdrop_layer_matches(dom: &dyn Dom, el: ElId) -> bool {
    let bg = dom.style(el, "backgroundColor");
    if css_color_is_transparent(Some(&bg)) {
        return false;
    }
    let r = dom.rect(el);
    let mut node = el;
    for _ in 0..12 {
        let mut prev = dom.previous_element_sibling(node);
        while let Some(s) = prev {
            prev = dom.previous_element_sibling(s);
            if dom.style(s, "display") == "none" {
                continue;
            }
            let sr = dom.rect(s);
            let covers = sr.left <= r.left + 1.0
                && sr.right >= r.right - 1.0
                && sr.top <= r.top + 1.0
                && sr.bottom >= r.bottom - 1.0;
            let fill = dom.style(s, "backgroundColor");
            if covers && !css_color_is_transparent(Some(&fill)) {
                return colors_nearly_match(Some(&bg), Some(&fill));
            }
            if raster_covers(dom, s, &r) {
                return true;
            }
        }
        let Some(parent) = dom.parent(node) else { return false };
        if !css_color_is_transparent(Some(&dom.style(parent, "backgroundColor"))) {
            return false;
        }
        node = parent;
    }
    false
}
```

```rust
// crates/core/src/browser/quality.rs:603-673
fn side_meets_same_fill(dom: &dyn Dom, el: ElId, rect: &Rect, side: usize) -> bool {
    let bg = dom.style(el, "backgroundColor");
    if css_color_is_transparent(Some(&bg)) {
        return false;
    }
    let across = |a0: f64, a1: f64, b0: f64, b1: f64| {
        js::math_min(a1, b1) - js::math_max(a0, b0) >= (a1 - a0) * 0.9
    };
    let abuts = |sr: &Rect| match side {
        0 => (sr.bottom - rect.top).abs() <= 1.5 && across(rect.left, rect.right, sr.left, sr.right),
        2 => (sr.top - rect.bottom).abs() <= 1.5 && across(rect.left, rect.right, sr.left, sr.right),
        1 => (sr.left - rect.right).abs() <= 1.5 && across(rect.top, rect.bottom, sr.top, sr.bottom),
        _ => (sr.right - rect.left).abs() <= 1.5 && across(rect.top, rect.bottom, sr.top, sr.bottom),
    };
    let reaches = |sr: &Rect| match side {
        0 => (sr.bottom - rect.top).abs() <= 1.5,
        2 => (sr.top - rect.bottom).abs() <= 1.5,
        1 => (sr.left - rect.right).abs() <= 1.5,
        _ => (sr.right - rect.left).abs() <= 1.5,
    };
    let shown = |s: ElId| {
        if dom.style(s, "display") == "none" {
            return None;
        }
        let sr = dom.rect(s);
        (sr.width > 0.0 && sr.height > 0.0).then_some(sr)
    };
    let mut budget = SAME_FILL_MAX_VISITS;
    let mut node = el;
    for _ in 0..=SAME_FILL_CLIMB {
        let Some(parent) = dom.parent(node) else { return false };
        for s in dom.children(parent) {
            if s == node {
                continue;
            }
            let Some(sr) = shown(s) else { continue };
            if !reaches(&sr) {
                continue;
            }
            let mut stack = vec![(s, sr, 0usize)];
            while let Some((b, br, depth)) = stack.pop() {
                if budget == 0 {
                    return false;
                }
                budget -= 1;
                if abuts(&br)
                    && colors_nearly_match(Some(&bg), Some(&dom.style(b, "backgroundColor")))
                    && super::painted::painted_at_capture(dom, b)
                {
                    return true;
                }
                if depth < SAME_FILL_DESCENT {
                    for k in dom.children(b) {
                        if let Some(kr) = shown(k) {
                            if reaches(&kr) {
                                stack.push((k, kr, depth + 1));
                            }
                        }
                    }
                }
            }
        }
        node = parent;
    }
    false
}
```

`side_meets_same_fill` climbs at most `SAME_FILL_CLIMB` (4) ancestors,
descends at most `SAME_FILL_DESCENT` (6) levels along the abutting edge, and
visits at most `SAME_FILL_MAX_VISITS` (200) boxes per side.

The glyph band is each line's em box, one font size tall and centred on the
line's content area:

```rust
// crates/core/src/browser/quality.rs:803-807, 816-854
pub const SMALL_CHIP_HEIGHT_UNDER_PX: f64 = 27.5;

pub const SMALL_CHIP_AIR_EM: f64 = 0.25;

pub fn glyph_band(dom: &dyn Dom, node: ElId, t: &Rect) -> Rect {
    glyph_band_at(dom, node, t, 1.0)
}

fn glyph_band_at(dom: &dyn Dom, node: ElId, t: &Rect, scale: f64) -> Rect {
    let font_size = parse_float(&dom.style(node, "fontSize")) * scale;
    if !(font_size.is_finite() && font_size > 0.0) {
        return *t;
    }
    let own = resolve_length_px(Some(&dom.style(node, "lineHeight")), font_size / scale)
        .filter(|lh| lh.is_finite() && *lh > 0.0)
        .unwrap_or(font_size / scale * NORMAL_LINE_HEIGHT_EM);
    let pitch = line_pitch_px(dom, node, own) * scale;
    let lines = text_line_count(t.height, pitch, font_size);
    let content = t.height - (lines - 1.0) * pitch;
    let inset = (content - font_size) / 2.0;
    if !(inset > 0.0) || inset * 2.0 >= t.height {
        return *t;
    }
    Rect::from_xywh(t.left, t.top + inset, t.width, t.height - inset * 2.0)
}
```

The drawn scale and the exact per-side text-flush rule:

```rust
// crates/core/src/browser/quality.rs:919-930
fn drawn_scale(dom: &dyn Dom, el: ElId, rect: &Rect) -> f64 {
    let layout = dom.offset_width(el);
    if !(layout.is_finite() && layout > 0.0 && rect.width > 0.0) {
        return 1.0;
    }
    let scale = rect.width / layout;
    if scale > 0.05 && scale < 0.95 {
        scale
    } else {
        1.0
    }
}
```

```rust
// crates/core/src/browser/quality.rs:1419-1445, 1568-1599 (decisive core)
pub fn text_descendants_flush_sides(dom: &dyn Dom, el: ElId, rect: &Rect) -> [bool; 4] {
    let mut flush = [false; 4];
    // Rects are screen pixels and the thresholds layout pixels: a box drawn
    // at a transform's scale is measured at that scale.
    let scale = drawn_scale(dom, el, rect);
    let edge_threshold = 4.0 * scale;
    let small_chip = rect.height > 0.0 && rect.height / scale < SMALL_CHIP_HEIGHT_UNDER_PX;
    // In a small chip the glyphs are measured, and the air they need scales
    // with them: a quarter of the font size, capped at 4px.
    let land_threshold = |node: ElId| -> f64 {
        if !small_chip {
            return edge_threshold;
        }
        let font_size = parse_float(&dom.style(node, "fontSize"));
        if !(font_size.is_finite() && font_size > 0.0) {
            return edge_threshold;
        }
        js::math_min(4.0, font_size * SMALL_CHIP_AIR_EM) * scale
    };
    // Each side's drawn inner edge: the border width where a visible border
    // draws (infinite when the capture recorded none), or the inset
    // box-shadow ring / pulled-in outline from `drawn_inner_edge`, whichever
    // is deeper. A drawn border is not air: the same gap read from its inner
    // edge stays flush.
    let inner_edge = drawn_inner_edge(dom, el);
    let border_drawn: [f64; 4] = std::array::from_fn(|i| {
        let side = ["Top", "Right", "Bottom", "Left"][i];
        let width = parse_float(&dom.style(el, &format!("border{side}Width")));
        let color = dom.style(el, &format!("border{side}Color"));
        let border = if !width.is_finite() || color.is_empty() {
            f64::INFINITY
        } else if width > 0.0 && !css_color_is_transparent(Some(&color)) {
            width
        } else {
            0.0
        };
        js::math_max(border, inner_edge[i])
    });
    // The loop walks every descendant text node whose box reaches an edge,
    // measures its glyph rect (the glyph band in a small chip or under a lone
    // hairline divider), and reads the four gaps from `el`'s outer edge.
    // `lands` is the exact flush test; `cut_*` is true where a clip cuts the
    // glyphs by more than CLIP_CUT_TOLERANCE_PX (0.5 px) times the scale,
    // which is cut off, not flush.
    for node in candidates {
        let land = land_threshold(node);
        let lands = |gap: f64, side: usize| {
            gap <= land && gap - border_drawn[side] * scale < land && gap >= -edge_threshold
        };
        let sides = [
            !cut_top && lands(top - rect.top, 0),
            !cut_right && lands(rect.right - right, 1),
            !cut_bottom && lands(rect.bottom - bottom, 2),
            !cut_left && lands(left - rect.left, 3),
        ];
        for s in 0..4 {
            flush[s] |= sides[s];
        }
    }
    flush
}
```

The exact per-side flush rule: a descendant's glyphs land on a side when
`gap <= land`, `gap - border_drawn[side] * scale < land`, and
`gap >= -edge_threshold`, where `gap` runs from the outer edge of the
wrapper's box and `land` is 4 px times the drawn scale (or
`min(4, fontSize * 0.25)` px times the scale in a chip under 27.5 px tall).
Text more than the threshold past the edge, or cut by a clip there, is not
flush. The side is text-flush when any surviving descendant lands on it.

### Static HTML adapter, flush shape

```rust
// crates/html/src/quality.rs:748-908
    {
        let upper_tag = js::to_upper_case(tag);
        let el_position = sv(style, "position");
        let children = el.children();
        if !FLUSH_SKIP_TAGS.contains(&upper_tag.as_str())
            && !q.has_direct_text
            && el_position != "fixed"
            && el_position != "absolute"
            && !children.is_empty()
        {
            let bw = |k: &str| pf0(sv(style, k));
            let border_w = [
                bw("borderTopWidth"),
                bw("borderRightWidth"),
                bw("borderBottomWidth"),
                bw("borderLeftWidth"),
            ];
            let bc = |k: &str| {
                let value = sv(style, k);
                has_unresolved_var(value) || css_color_is_transparent(Some(value))
            };
            let bs = |k: &str| {
                let value = sv(style, k);
                let value = js::to_lower_case(js::trim(value));
                value.is_empty()
                    || matches!(
                        value.as_str(),
                        "solid"
                            | "dashed"
                            | "dotted"
                            | "double"
                            | "groove"
                            | "ridge"
                            | "inset"
                            | "outset"
                    )
            };
            let border_visible = [
                border_w[0] > 0.0 && !bc("borderTopColor") && bs("borderTopStyle"),
                border_w[1] > 0.0 && !bc("borderRightColor") && bs("borderRightStyle"),
                border_w[2] > 0.0 && !bc("borderBottomColor") && bs("borderBottomStyle"),
                border_w[3] > 0.0 && !bc("borderLeftColor") && bs("borderLeftStyle"),
            ];
            let outline_w = pf0(sv(style, "outlineWidth"));
            let outline_style_val = sv(style, "outlineStyle");
            let outline_color_val = sv(style, "outlineColor");
            let outline_visible = outline_w > 0.0
                && !has_unresolved_var(outline_color_val)
                && !css_color_is_transparent(Some(outline_color_val))
                && !outline_style_val.is_empty()
                && !has_unresolved_var(outline_style_val)
                && outline_style_val != "none";
            let bg_visible = has_visible_background_boundary(style, el);
            let any_visible = border_visible.iter().any(|b| *b) || outline_visible || bg_visible;
            if any_visible {
                let pad = [
                    side_len(style, "paddingTop", font_size),
                    side_len(style, "paddingRight", font_size),
                    side_len(style, "paddingBottom", font_size),
                    side_len(style, "paddingLeft", font_size),
                ];
                const PAD_THRESHOLD: f64 = 2.0;
                let clips = ["overflow", "overflowX", "overflowY"].iter().any(|key| {
                    matches!(
                        js::to_lower_case(js::trim(sv(style, key))).as_str(),
                        "hidden" | "scroll" | "auto"
                    )
                });
                let holds_margins = holds_child_margins_static(style);
                let mut children_insulate = [false; 4];
                for s in 0..4 {
                    let stops_collapse = (border_w[s] > 0.0 && bs(["borderTopStyle", "borderRightStyle", "borderBottomStyle", "borderLeftStyle"][s]))
                        || pad[s].is_some_and(|v| v > 0.0)
                        || clips
                        || holds_margins;
                    children_insulate[s] = children.iter().any(|c| {
                        insulates_side(
                            c,
                            s,
                            font_size,
                            MAX_INSULATE_DEPTH,
                            true,
                            stops_collapse,
                            children.len() == 1,
                        )
                    });
                }
                let side_names = ["top", "right", "bottom", "left"];
                let mut flush_sides: Vec<&str> = Vec::new();
                for s in 0..4 {
                    let bg_bounds_side = bg_visible;
                    let side_bounded = border_visible[s] || outline_visible || bg_bounds_side;
                    if side_bounded
                        && pad[s].is_some_and(|v| v <= PAD_THRESHOLD)
                        && !children_insulate[s]
                    {
                        flush_sides.push(side_names[s]);
                    }
                }
                if !flush_sides.is_empty() {
                    let has_text_child = children
                        .iter()
                        .any(|c| utf16_len(js::trim(&c.text_content())) > 4);
                    if has_text_child {
                        let cls_all = js::trim(el.class_name());
                        let cls = if cls_all.is_empty() {
                            ""
                        } else {
                            WS_RE.split(cls_all).next().unwrap_or("")
                        };
                        let mut boundary_parts: Vec<String> = Vec::new();
                        let border_sides_visible: Vec<&str> = (0..4)
                            .filter(|i| border_visible[*i])
                            .map(|i| side_names[i])
                            .collect();
                        if border_sides_visible.len() == 4 {
                            boundary_parts.push("border".to_string());
                        } else if !border_sides_visible.is_empty() {
                            boundary_parts
                                .push(format!("border-{}", border_sides_visible.join("/")));
                        }
                        if outline_visible {
                            boundary_parts.push("outline".to_string());
                        }
                        if bg_visible {
                            boundary_parts.push("bg".to_string());
                        }
                        let sides_label = if flush_sides.len() == 4 {
                            "all sides".to_string()
                        } else {
                            flush_sides.join("/")
                        };
                        let tag_lower = js::to_lower_case(tag);
                        let ident = if !cls.is_empty() {
                            format!("<{}> \"{}\"", tag_lower, cls)
                        } else {
                            format!("<{}>", tag_lower)
                        };
                        findings.push(RuleHit::new(
                            "cramped-padding",
                            format!(
                                "{}: children flush against {} on {} (no inset)",
                                ident,
                                boundary_parts.join("+"),
                                sides_label
                            ),
                        ));
                    }
                }
            }
        }
    }
```

`MAX_INSULATE_DEPTH` is 4 (`crates/html/src/quality.rs:439`): the static
insulation walk reads a child's own padding or margin at most four
descendant levels deep.

The static engine's margin-collapse stop and its side insulation walk:

```rust
// crates/html/src/quality.rs:470-477
fn holds_child_margins_static(style: &StyleValues) -> bool {
    let display = js::to_lower_case(js::trim(sv(style, "display")));
    if !matches!(display.as_str(), "" | "block" | "list-item") {
        return true;
    }
    let float = js::to_lower_case(js::trim(sv(style, "float")));
    !float.is_empty() && float != "none"
}
```

```rust
// crates/html/src/quality.rs:576-684
fn insulates_side(
    el: &StaticElement<'_>,
    s: usize,
    font_size: Option<f64>,
    depth: usize,
    margins_count: bool,
    outer_stops_collapse: bool,
    sole: bool,
) -> bool {
    const CHILD_INSULATE_THRESHOLD: f64 = 4.0;
    let style = el.style();
    // A side this engine cannot resolve (an unresolved var(), or an em or %
    // length on an unknown font size) may well insulate, so it does.
    let insulates = |key: &str| {
        side_len(style, key, font_size).is_none_or(|v| v >= CHILD_INSULATE_THRESHOLD)
    };
    if insulates(PAD_KEYS[s]) || (margins_count && insulates(MARGIN_KEYS[s])) {
        return true;
    }
    if depth == 0 || el.has_direct_text_longer_than(4) || is_offset_static(style) {
        return false;
    }
    let children = el.children();
    match children.as_slice() {
        [only] => insulates_side(
            only,
            s,
            font_size,
            depth - 1,
            margins_count,
            outer_stops_collapse,
            sole,
        ),
        _ => {
            if children.is_empty() || depth == 0 {
                return false;
            }
            if !sole || !is_transparent_wrapper_static(el, style) {
                return false;
            }
            let display = js::to_lower_case(js::trim(sv(style, "display")));
            let stacked = match display.as_str() {
                "" | "block" | "flow-root" => true,
                "flex" | "inline-flex" => {
                    let dir = js::to_lower_case(js::trim(sv(style, "flexDirection")));
                    matches!(dir.as_str(), "column" | "column-reverse")
                }
                _ => false,
            };
            if !stacked {
                return false;
            }
            let shell_border = side_len(style, ["borderTopWidth", "borderRightWidth", "borderBottomWidth", "borderLeftWidth"][s], font_size)
                .is_none_or(|v| v > 0.0);
            let shell_pad = side_len(style, PAD_KEYS[s], font_size).is_none_or(|v| v > 0.0);
            let shell_stops = holds_child_margins_static(style) || shell_border || shell_pad;
            let stops_below = outer_stops_collapse || shell_stops;
            let child_margins = s == 1 || s == 3 || stops_below;
            let in_flow: Vec<&StaticElement<'_>> = children
                .iter()
                .filter(|c| {
                    let pos = js::to_lower_case(js::trim(sv(c.style(), "position")));
                    !matches!(pos.as_str(), "absolute" | "fixed")
                })
                .collect();
            !in_flow.is_empty()
                && in_flow.iter().all(|c| {
                    let cs = c.style();
                    let child_fs = {
                        let fs = js::to_lower_case(js::trim(sv(cs, "fontSize")));
                        fs.strip_suffix("px").and_then(|n| n.trim().parse::<f64>().ok())
                    };
                    let pulled = js::trim(sv(cs, MARGIN_KEYS[s])).starts_with('-')
                        && !matches!(
                            (side_len(cs, PAD_KEYS[s], child_fs), side_len(cs, MARGIN_KEYS[s], child_fs)),
                            (Some(pad), Some(margin)) if pad + margin >= 4.0
                        );
                    !is_offset_static(cs)
                        && !pulled
                        && insulates_side(c, s, font_size, depth - 1, child_margins, stops_below, true)
                })
        }
    }
}
```

`is_offset_static` is true when a transform, or a relative or sticky offset
(`top`, `right`, `bottom`, `left` resolving to a non-zero length), moves the
box off where the layout put it; its declared padding then says nothing
about where its text lands. `is_transparent_wrapper_static` is the shell
`insulates_side` sees through: no visible background, not a table part, not
positioned `fixed` or `absolute`, no scroll or clip container, no visible
border, box-shadow, or outline.

### Where the rule is gated

```rust
// crates/core/src/browser/painted.rs:298-316 (paint-gated text rules)
pub const PAINT_GATED_TEXT_RULES: &[&str] = &[
    "all-caps-body",
    "body-text-viewport-edge",
    "cramped-padding",
    "extreme-negative-tracking",
    "gradient-text",
    "gray-on-color",
    "italic-serif-display",
    "justified-text",
    "line-length",
    "low-contrast",
    "straggler",
    "text-overflow",
    "tight-leading",
    "tiny-text",
    "unbalanced-heading",
    "undersized-ui-text",
    "wide-tracking",
];
```

```rust
// crates/core/src/browser/hidden_mockup.rs:38-45 (dropped under a declared mockup)
pub const DROP_RULES: &[&str] = &[
    "low-contrast",
    "nested-cards",
    "tiny-text",
    "undersized-ui-text",
    "cramped-padding",
    "clipped-overflow-container",
];
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/html/src/quality.rs`, `crates/core/src/browser/hidden_mockup.rs`,
`crates/core/src/browser/painted.rs`.
