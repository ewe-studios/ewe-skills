---
id: text-overflow
name: Content overflowing its container
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/element_checks.rs, crates/core/src/browser/painted.rs
  adapters: crates/foundation/src/rules/text.rs
  fixtures: tests/fixtures/antipatterns/text-overflow.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: text-overflow

## 1. The law

Content renders wider than its container, and the spill does harm. The
category is `quality`. The severity is `warning`.

Harm means a clipping ancestor cuts the text off, the text runs into another
box, or the text reaches the viewport edge. Let text wrap, constrain widths,
or give the region a deliberate scroll affordance. This check is browser-only.
It needs real layout measurements.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `clientWidth` | number, px | The element's content width. |
| `scrollWidth` | number, px | The element's scroll width. |
| `rect` | object | The element's drawn box. |
| `directTextRect` | object or null | The drawn rectangle of the element's own text. |
| `overflowX` | string | The element's `overflow-x`. |
| `fontSize` | number, px | The spilling text size, for the em tolerance. |
| `ancestors` | list | Ancestors that clip, scroll, or draw boxes. |

## 3. Extraction

### 3.1 Live server

A server read cannot get these inputs. The HyperText Transfer Protocol (HTTP)
bytes have no layout. Return `status: "unknown"` for this surface.

### 3.2 Live browser

Read the layout via the browser Application Programming Interface (API) over
the Document Object Model (DOM). Read `clientWidth`, `scrollWidth`,
`getBoundingClientRect`, the text rectangle, and the computed `overflow-x`
and `font-size`. The browser engine is the only engine that runs this check.

### 3.3 HTML or SVG file

A parsed file cannot prove layout. The static engine does not run this check.
Return `status: "not-applicable"` for the file surface.

### 3.4 Mobile, Kotlin, or Swift file

A native source read cannot prove a rendered overflow. Native layouts wrap or
clip, and the overflow only exists at runtime. The check is web-only for a
source read. A running app with a layout inspector could measure the same
fact, but the check file does not promise one. See
`../guidance/mobile-extraction.md`.

## 4. Evaluation

Constants, from `crates/core/src/browser/element_checks.rs`:

| Constant | Value | Meaning |
|---|---|---|
| `TEXT_OVERFLOW_MIN_PX` | `16.0` | The fewest pixels a spill counts at. |
| `PAINTED_SPILL_MIN_PX` | `2.0` | The fewest pixels a spill past a painted edge counts at. |
| `SPILL_MEETS_EM` | `0.25` | How close, in ems, a spill must come to another box or the edge. |

Skip tags, from `TEXT_OVERFLOW_SKIP_TAGS`: `textarea, svg, canvas, select,
option, marquee`. Also skip elements in the Scalable Vector Graphics (SVG)
namespace, elements not rendered, elements with no direct text,
screen-reader-only text, and scroll regions (`overflow-x` of `auto` or
`scroll`).

The three paths:

1. Scroll path. When `clientWidth > 0`, compute
   `delta = scrollWidth - clientWidth`. When `delta >= 16`, measure the
   painted overflow extent, then test `spill_does_harm`. Report
   `overflows its box by {delta}px`.
2. Painted box path. When the scroll test did not fire and the element draws
   a visible box, test `spill_past_painted_box`: the text runs out of the
   content box by 16px or more and past the border box by a quarter em or
   more, with a 2px floor. Report `overflows its box by {spill}px`.
3. Zero-width path. When `clientWidth == 0` and the rect has width, walk up
   to the nearest ancestor with a nonzero `clientWidth`. When
   `spill >= 16px` and the spill does harm, report
   `overflows its container by {spill}px`.

`spill_does_harm` is true when a clipping ancestor cuts the spill, the spill
meets another box within a quarter em, or the spill reaches the viewport edge
within a quarter em. A spill into free space does not report. Code is special:
a clip around code is the author's, so only code that reaches the viewport
edge or runs into another box reports.

Also stand down for a box that truncates by design, such as `text-overflow:
ellipsis` or a line clamp, and for a box that still opens under an animation.

Pass: no path reports. Fail: one path reports.

### Portable algorithm

1. Stand down for the skip tags `textarea, svg, canvas, select, option,
   marquee`, for the SVG namespace, for an element that is not rendered, for
   an element with no direct text, for screen-reader-only text, for a scroll
   region (or an ancestor that scrolls, except code in a page shell), for a
   box that truncates by design (`text-overflow` other than `clip`, or a line
   clamp), and for a box that still opens under an animation.
2. Scroll path. When `clientWidth > 0`, compute
   `delta = scrollWidth - clientWidth`. When `delta >= TEXT_OVERFLOW_MIN_PX`
   (16), measure the painted overflow reach, then test harm. Report
   `overflows its box by {delta}px`.
3. Painted box path. When the scroll test did not fire and the element draws
   a visible box, test the painted-box spill: the text runs past the content
   box by 16 px or more and past the border box by
   `max(fontSize * SPILL_MEETS_EM, PAINTED_SPILL_MIN_PX)` (a quarter em, or
   2 px). Report `overflows its box by {spill}px`.
4. Zero-width path. When `clientWidth == 0` and the rect has width, walk up
   to the nearest ancestor with a nonzero `clientWidth`. Stand down for a
   truncating or transformed ancestor. Compute
   `spill = rect.right - (container.left + clientLeft + clientWidth)`. When
   `spill >= 16` and the spill does harm, report
   `overflows its container by {spill}px`.
5. Harm is true when a clipping ancestor (or the element's own clip) cuts the
   spill, the spill meets another box within a quarter em, or the spill
   reaches the viewport edge within a quarter em. A spill into free space
   does not report. Code is special: a clip around code is the author's, so
   only code that reaches the viewport edge or runs into another box
   reports.

Tie-break: the scroll path runs first; the painted-box path only when the
scroll test did not fire.

## 5. Result JSON

```json
{
  "check": "text-overflow",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "text-overflow",
      "severity": "warning",
      "message": "The text overflows its box by 24px and a clipping ancestor cuts it off.",
      "selector": ".stat",
      "file": null,
      "line": 0,
      "snippet": ".stat overflows its box by 24px",
      "values": { "spillPx": 24, "minPx": 16 },
      "advisory": false
    }
  ],
  "inputs": { "clientWidth": 92, "scrollWidth": 116 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: a 92px cell holds nowrap 36px text that runs past it and is clipped -->
<div style="width: 92px; overflow: hidden">
  <span style="font-size: 36px; white-space: nowrap">99.99%</span>
</div>
```

```html
<!-- should pass: the text wraps inside its box -->
<div style="width: 300px">
  <p>This paragraph wraps inside its container and never spills.</p>
</div>
```

```html
<!-- should pass: truncation by design is not a defect -->
<div style="width: 160px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis">
  A long label that ends in an ellipsis marker.
</div>
```

Fixture `tests/fixtures/antipatterns/text-overflow.html` is browser-only.
The companion fixture `text-overflow-code-page-shell.html` covers code inside
a page shell that scrolls. The static and regex engines report zero findings
for both fixtures.

Verified against: fixtures `tests/fixtures/antipatterns/text-overflow.html` and `text-overflow-code-page-shell.html`; their detect goldens have no text-overflow finding because the rule is browser-only.

## 7. Source fidelity

The Rust law is `check_element_text_overflow_dom` in
`crates/core/src/browser/element_checks.rs`. The helpers `painted_overflow_extent`,
`spill_past_painted_box`, and `spill_does_harm` live in the same file. The
skip tags live in `crates/foundation/src/rules/text.rs`. The JavaScript path
is `checks.mjs#checkElementTextOverflowDOM`.

The browser engine and the JavaScript must stay faithful on the 16px minimum,
the quarter-em tolerance, and the three paths. The code is embedded in
section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" live <target>
```

With no runner, this Node script uses `playwright` to read `clientWidth`,
`scrollWidth`, and the rectangles, and applies the scroll path. It cannot
fully reproduce the painted-box and harm tests, which need the text
rectangles and the ancestor clip ranges.

```javascript
// text-overflow-fallback.mjs — run: node text-overflow-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the scroll path. It
// cannot fully reproduce the painted-box and harm tests.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const skip = new Set(["textarea", "svg", "canvas", "select", "option", "marquee"]);
  const visible = (el) => {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return cs.display !== "none" && cs.visibility !== "hidden" && (r.width > 0 || r.height > 0);
  };
  for (const el of document.querySelectorAll("body *")) {
    if (skip.has(el.tagName.toLowerCase())) continue;
    if (el.namespaceURI === "http://www.w3.org/2000/svg") continue;
    if (!visible(el)) continue;
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (!own.trim()) continue;
    const clientWidth = el.clientWidth;
    const scrollWidth = el.scrollWidth;
    const delta = scrollWidth - clientWidth;
    if (!(clientWidth > 0 && delta >= 16)) continue;
    let clipped = false;
    let p = el.parentElement;
    while (p) {
      const ox = getComputedStyle(p).overflowX;
      if (ox === "hidden" || ox === "clip") { clipped = true; break; }
      p = p.parentElement;
    }
    const rect = el.getBoundingClientRect();
    const reachesEdge = rect.left + clientWidth + delta >= window.innerWidth - 1;
    if (!(clipped || reachesEdge)) continue;
    out.push({
      check: "text-overflow",
      severity: "warning",
      message: `The text overflows its box by ${delta}px and a clipping ancestor cuts it off.`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: `${el.tagName.toLowerCase()} overflows its box by ${delta}px`,
      values: { spillPx: delta, minPx: 16 },
      advisory: false,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "text-overflow", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

The check cannot run on a server read or a parsed file. A scroll region
exempts everything inside it, except code in a page shell. A spill into free
space does not report, so a nowrap line with empty space beside it is a known
silent case. The static engines return nothing, which is not a clean bill of
health.

```mermaid
flowchart LR
  A[Browser layout] --> B[clientWidth, scrollWidth, rect]
  B --> C[spill of at least 16px]
  C --> D[clipped, meets a box, or reaches the edge]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The constants

```rust
// crates/core/src/browser/element_checks.rs:5277, 5731
const TEXT_OVERFLOW_MIN_PX: f64 = 16.0;

const SPILL_MEETS_EM: f64 = 0.25;
```

```rust
// crates/foundation/src/rules/text.rs:232
pub const TEXT_OVERFLOW_SKIP_TAGS: &[&str] = &["textarea", "svg", "canvas", "select", "option", "marquee"];
```

### The rule, all three paths

`painted_overflow_extent` measures where the painted text reaches;
`spill_past_painted_box` measures text past a painted edge;
`class_selector` names the element.

```rust
// crates/core/src/browser/element_checks.rs:6038-6167
pub fn check_element_text_overflow_dom(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    let tag = tag_lower(dom, el);
    if TEXT_OVERFLOW_SKIP_TAGS.contains(&tag.as_str()) {
        return Vec::new();
    }
    if dom.namespace_uri(el) == "http://www.w3.org/2000/svg" {
        return Vec::new();
    }
    if !is_rendered_for_browser_rule(dom, el) {
        return Vec::new();
    }
    if !has_direct_text_longer_than(dom, el, 0) {
        return Vec::new();
    }
    let rect = dom.rect(el);
    let style = ElStyle { dom, el };
    if is_screen_reader_only_text_style(
        Some(&style),
        &SrOnlyMetrics {
            width: Some(rect.width),
            client_width: Some(dom.client_width(el)),
            height: Some(rect.height),
            client_height: Some(dom.client_height(el)),
        },
    ) {
        return Vec::new();
    }
    if is_scroll_region(dom, el) {
        return Vec::new();
    }
    let mut p = dom.parent(el);
    while let Some(pp) = p {
        if is_scroll_region(dom, pp) && !(clipping_container_is_page_shell(dom, pp) && is_code_text(dom, el)) {
            return Vec::new();
        }
        p = dom.parent(pp);
    }
    if generates_box(dom, el) && truncates_by_design(dom, el) {
        return Vec::new();
    }
    if crate::browser::painted::resizes_mid_animation(dom, el) {
        return Vec::new();
    }
    let client_width = dom.client_width(el);
    let delta = dom.scroll_width(el) - client_width;
    if client_width > 0.0 && delta >= TEXT_OVERFLOW_MIN_PX {
        let Some(reach) = painted_overflow_extent(dom, el, &rect) else {
            return Vec::new();
        };
        let content_left = rect.left + dom.client_left(el);
        if !spill_does_harm(dom, el, (content_left, content_left + client_width), reach) {
            return Vec::new();
        }
        return vec![RuleHit::new(
            "text-overflow",
            format!(
                "{} overflows its box by {}px",
                class_selector(dom, el),
                round_str(delta)
            ),
        )];
    }
    if client_width > 0.0 {
        if let Some(spill) = spill_past_painted_box(dom, el, &rect) {
            return vec![RuleHit::new(
                "text-overflow",
                format!("{} overflows its box by {}px", class_selector(dom, el), round_str(spill)),
            )];
        }
    }
    if client_width == 0.0 && rect.width > 0.0 {
        let mut container = dom.parent(el);
        while let Some(c) = container {
            if dom.client_width(c) != 0.0 {
                break;
            }
            container = dom.parent(c);
        }
        let Some(container) = container else {
            return Vec::new();
        };
        let mut clip = dom.parent(el);
        while let Some(c) = clip {
            if generates_box(dom, c) && truncates_by_design(dom, c) {
                return Vec::new();
            }
            if c == container {
                break;
            }
            clip = dom.parent(c);
        }
        let stop = dom.parent(container);
        let mut p = Some(el);
        while let Some(pp) = p {
            if Some(pp) == stop {
                break;
            }
            let t = dom.style(pp, "transform");
            if !t.is_empty() && t != "none" {
                return Vec::new();
            }
            p = dom.parent(pp);
        }
        let c_rect = dom.rect(container);
        let content_right =
            c_rect.left + dom.client_left(container) + dom.client_width(container);
        let spill = rect.right - content_right;
        let content_left = c_rect.left + dom.client_left(container);
        if spill >= 16.0 && spill_does_harm(dom, el, (content_left, content_right), (rect.left, rect.right)) {
            return vec![RuleHit::new(
                "text-overflow",
                format!(
                    "{} overflows its container by {}px",
                    class_selector(dom, el),
                    round_str(spill)
                ),
            )];
        }
    }
    Vec::new()
}
```

### The harm test

```rust
// crates/core/src/browser/element_checks.rs:5739-5769
fn spill_does_harm(dom: &dyn Dom, el: ElId, box_: (f64, f64), reach: (f64, f64)) -> bool {
    let (box_left, box_right) = box_;
    let (reach_left, reach_right) = reach;
    let spills_right = reach_right > box_right + 1.0;
    let spills_left = reach_left < box_left - 1.0;
    if !spills_right && !spills_left {
        return false;
    }
    let font_size = {
        let n = style_px(dom, el, "fontSize");
        if n.is_finite() && n > 0.0 {
            n
        } else {
            16.0
        }
    };
    let tolerance = font_size * SPILL_MEETS_EM;
    if is_code_text(dom, el) {
        return !spill_is_clipped(dom, el, reach, Some(tolerance))
            && (spill_reaches_viewport_edge(dom, (spills_left, spills_right), reach, tolerance)
                || spill_meets_another_box(dom, el, box_, reach, (spills_left, spills_right), tolerance));
    }
    spill_is_clipped(dom, el, reach, None)
        || spill_reaches_viewport_edge(dom, (spills_left, spills_right), reach, tolerance)
        || spill_meets_another_box(dom, el, box_, reach, (spills_left, spills_right), tolerance)
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/element_checks.rs`,
`crates/core/src/browser/painted.rs`,
`crates/foundation/src/rules/text.rs`.
