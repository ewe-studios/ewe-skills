---
id: first-viewport-column-overflow
name: One column stretches the first viewport
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/page_checks.rs
  adapters: crates/core/src/browser/page_checks.rs
  fixtures: tests/fixtures/antipatterns/first-viewport-column-overflow.html, tests/fixtures/antipatterns/first-viewport-column-overflow-stacked.html, tests/fixtures/antipatterns/first-viewport-column-overflow-menu.html, tests/fixtures/antipatterns/first-viewport-column-overflow-clipped.html, tests/fixtures/antipatterns/first-viewport-column-overflow-outline.html, tests/fixtures/antipatterns/first-viewport-column-overflow-tabs.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: first-viewport-column-overflow

## 1. The law

A multi-column opening section lets one column run far past the fold while
its sibling fits in a single viewport, so the short column floats in dead
space and the fold falls deep inside one section.
The check fails when the tallest column is taller than 1.4 viewport heights
while a sibling that starts with it fits in one viewport height.
Category: `quality`. Severity: `warning`.

Balance the columns, cap the tall one, or let the long content flow below the
opening row.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `display` | string | The section's computed `display`, which must be `grid` or `flex` (or the `inline-` form). |
| `sectionRect` | rect | The multi-column section's position and size. |
| `columnRects` | list of rects | Each in-flow column child's position and size. |
| `columnContentBottom` | number, px | The bottom of each column's visible content, after clips. |
| `viewportWidth`, `viewportHeight` | numbers, px | The viewport size, defaulting to 1280 by 800. |

## 3. Extraction

```mermaid
flowchart LR
  A[grid or flex section] --> B[column content heights] --> C[tall vs short gate] --> D[pass or fail]
```

### 3.1 Live server

The check does not apply. HTTP bytes cannot prove column heights or the
fold. Return `not-applicable`.

### 3.2 Live browser

This is the only surface. The engine is
`check_first_viewport_column_overflow_dom` in
`crates/core/src/browser/page_checks.rs`. For every element whose computed
`display` matches `grid`, `inline-grid`, `flex`, or `inline-flex`, read its
rectangle. Read each in-flow child rectangle and the bottom of its painted
descendants, cut by any scrolling or clipping ancestor
(`column_visible_bottom`). The viewport defaults to 1280 by 800 px when the
page did not measure it.

### 3.3 HTML or SVG file

The check does not apply. A parsed tree has no layout and no fold. Return
`not-applicable`.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A two-column header where one column runs
far below the fold is the same shape in Compose `Row` or SwiftUI `HStack`.
Read the declared column content. A declared height is not a measured fold.
See `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The section is skipped when its width is under half the viewport, when it
starts at or below 0.9 viewport heights down the page, or when it ends at or
above one viewport height (all above the fold).

A column counts when it is in flow, its width share is 0.25 to 0.9 of the
section, and its own bounding-rect height is at least 40 px. The 40 px floor
is on the child's own rect, not on the content. A sticky box, a `nav`, a
tab list, and a link or wrapped rail are short by design and are skipped.

| Gate | Condition | Constant |
|---|---|---|
| Section width | at least half the viewport width | 0.5 |
| Below fold | section top past 0.9 viewport heights | 0.9 |
| Column width share | 0.25 to 0.9 of the section | 0.25, 0.9 |
| Column rect height | at least 40 px (the child's own bounding-rect height) | 40.0 |
| Column content height | at least 1 px below the child's top | 1.0 |
| Start together | sibling top within 0.25 viewport heights of the tall top | 0.25 |
| Tall | tallest column content above 1.4 viewport heights | 1.4 |
| Short | shortest sibling content at or below 1 viewport height | 1.0 |

The shortest sibling must not overlap the tall column's horizontal range
(stacked boxes are one column, not a sibling). Report when the tall column
exceeds 1.4 viewport heights and the shortest sibling fits in one viewport
height.

```rust
if tall.content_h <= vh * 1.4 { continue; }
if shortest.content_h > vh { continue; }
```

### Portable algorithm

Inputs: `display` (string), `sectionRect` (rect), `columnRects` (list),
`columnContentBottom` (px), `viewportWidth` (px), `viewportHeight` (px).

1. `display` must be `grid`, `inline-grid`, `flex`, or `inline-flex`.
   Otherwise skip.
2. The viewport defaults to 1280 by 800 px when the page did not measure it.
3. Skip the section when its width is under half the viewport, when its top
   plus the page scroll is at or past 0.9 viewport heights, or when its
   bottom is at or above one viewport height (all above the fold).
4. For each in-flow child, skip it when its position is `sticky`, `absolute`,
   or `fixed`; when it is a `nav` or carries `role="navigation"` or
   `role="tablist"`; when it is a link-list rail (`is_link_list_rail`); or
   when it only wraps a navigation rail (`is_wrapped_rail`).
   - A link-list rail is a column whose shown outermost links number at least
     3, whose link text is at least 90% of the column's non-hidden text, and
     whose mean link length is at most 40 characters (`LINK_RAIL_MEAN_CHARS`).
     A link is shown when `painted_at_capture` is true for it; a link nested
     inside another link is not counted twice.
   - A wrapped rail is a column of up to 4 nested boxes, each the only child
     of its parent with no direct text, whose innermost reached box is a
     `nav` or carries `role="navigation"`.
5. A column counts when its width share is 0.25 to 0.9 of the section and the
   child's own bounding-rect height is at least 40 px. The 40 px floor is on
   the child's rect, not on the content. The content height is the child's
   top to the bottom of its painted descendants, cut at the nearest ancestor
   between it and the section that clips or scrolls on the vertical axis. A
   descendant under `display: none` or `visibility: hidden`, an absolutely-
   or fixed-positioned descendant (and anything inside one), and a descendant
   inside a closed `<details>` (`in_closed_details`) are left out of the
   bottom. Skip the column when the content height stays under 1 px
   (`content_bottom - cr.top < 1.0`): a column with nothing painted in its
   own flow holds no content to measure the fold against.
6. Sort the columns by content height, tallest first. The tall column is the
   first. The shortest sibling is the shortest one that does not overlap the
   tall column's horizontal range and that starts with it (top within 0.25
   viewport heights of the tall top).
7. Report when `tall.content_h > 1.4 * viewportHeight` and
   `shortest.content_h <= viewportHeight`.

Pass: no section meets both gates. Fail: one does, severity warning. There is
no advisory condition.

Two named helpers decide the exclusions above.

- `painted_at_capture` (in `crates/core/src/browser/painted.rs`): a visitor
  sees the element painted at rest, counting its own opacity. It is true
  when `unpainted_at_capture(dom, el, OwnOpacity::Counts)` finds no reason
  the element is not painted (`display: none`, transparency at or below the
  floor, a visually hidden box, clipped out, outside the document, and the
  other `Unpainted` reasons).
- `in_closed_details` (in `crates/core/src/browser/page_checks.rs`): the
  descendant is the content of a closed `<details>` at or below the column:
  inside a `<details>` without the `open` attribute and not inside its
  `<summary>`. A closed disclosure shows its summary alone, whatever rects
  the rest still reports.

## 5. Result JSON

```json
{
  "check": "first-viewport-column-overflow",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "first-viewport-column-overflow",
      "severity": "warning",
      "message": ".flag opens the page with one column running 190% of the viewport tall while a sibling fits in 60%",
      "selector": ".flag",
      "file": null,
      "line": 0,
      "snippet": null,
      "values": { "tallPercent": 190, "shortPercent": 60 },
      "advisory": false
    }
  ],
  "inputs": { "tallPercent": 190, "shortPercent": 60 },
  "evidence": { "url": "https://example.com/" },
  "notes": []
}
```

## 6. Examples

Should flag. A two-column opening where the right column runs 1600 px.

```html
<style>
  .flag { display: grid; grid-template-columns: 1.4fr 1fr; gap: 40px; padding: 40px; }
  .flag .filler { height: 1600px; background: #eee; }
</style>
<section class="flag">
  <div class="short"><h1>Upload your film</h1><p>A short column.</p></div>
  <aside class="tall"><div class="filler">A tall editorial column.</div></aside>
</section>
```

Should pass. Both columns fit inside one viewport.

```html
<style>
  .flag { display: grid; grid-template-columns: 1fr 1fr; gap: 40px; padding: 40px; }
</style>
<section class="flag">
  <div><p>Left column, short.</p></div>
  <div><p>Right column, also short.</p></div>
</section>
```

Fixture: `tests/fixtures/antipatterns/first-viewport-column-overflow.html`.
The stacked, menu, clipped, outline, and tabs variants cover the exclusions.

Verified against: fixture `tests/fixtures/antipatterns/first-viewport-column-overflow.html` and its stacked, menu, clipped, outline, and tabs variants; the detect goldens have no first-viewport-column-overflow finding because the rule is browser-only.

## 7. Source fidelity

The Rust law is `check_first_viewport_column_overflow_dom` in
`crates/core/src/browser/page_checks.rs`, with `column_visible_bottom`,
`is_link_list_rail`, and `is_wrapped_rail`. The JavaScript original is
`checks.mjs#checkFirstViewportColumnOverflowDOM`. No `JS-PARITY` note
exists. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `live` or `audit` verb.
With no runner, the runnable script below uses `playwright`. It finds each
grid or flex section, skips sticky, `nav`, `role="navigation"`, and
`role="tablist"` columns, link-list rails, and wrapped rails, measures each
in-flow column's content bottom with `getBoundingClientRect`, applies the
height gates, and prints the `CheckResult`. It approximates
`painted_at_capture` with the computed style chain, and it does not cut a
column's bottom by clipping ancestors, so it can over-report a column that
scrolls inside a clipped box.

```javascript
#!/usr/bin/env node
// Fallback for first-viewport-column-overflow. Node.js + playwright.
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(250);

  const sections = await page.evaluate(() => {
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 800;
    const scrollY = window.scrollY || 0;
    const out = [];

    const columnBottom = (child, row) => {
      let bottom = child.getBoundingClientRect().bottom;
      for (const d of child.querySelectorAll("*")) {
        const cs = getComputedStyle(d);
        if (cs.display === "none" || cs.visibility === "hidden") continue;
        const pos = cs.position;
        if (pos === "absolute" || pos === "fixed") continue;
        const dr = d.getBoundingClientRect();
        if (dr.width > 0 && dr.height > 0) bottom = Math.max(bottom, dr.bottom);
      }
      return bottom;
    };

    // painted_at_capture is approximated by the computed chain: an element
    // whose chain is display:none, hidden, collapsed, or transparent is not
    // shown.
    const paintedAtCapture = (el) => {
      let cur = el;
      while (cur && cur !== document.documentElement) {
        const cs = getComputedStyle(cur);
        if (cs.display === "none" || cs.visibility === "hidden" || cs.visibility === "collapse") return false;
        if (parseFloat(cs.opacity) <= 0.02) return false;
        cur = cur.parentElement;
      }
      return true;
    };
    const roleHas = (el, roles) => {
      const v = (el.getAttribute("role") || "").trim();
      if (!v) return false;
      const want = new Set(roles);
      return v.split(/\s+/).some((t) => want.has(t.toLowerCase()));
    };
    const chars = (n) => (n.textContent || "").split(/\s+/).reduce((a, s) => a + s.length, 0);
    const isLinkListRail = (column) => {
      const total0 = chars(column);
      if (total0 <= 0) return false;
      const links = Array.from(column.querySelectorAll("a"));
      const outer = links.filter((a) => !links.some((o) => o !== a && o.contains(a)));
      const shown = [], hidden = [];
      for (const a of outer) (paintedAtCapture(a) ? shown : hidden).push(a);
      if (shown.length < 3) return false;
      const total = total0 - hidden.reduce((a, l) => a + chars(l), 0);
      const linkChars = shown.reduce((a, l) => a + chars(l), 0);
      return total > 0 && linkChars >= 0.9 * total && linkChars / shown.length <= 40;
    };
    const isWrappedRail = (column) => {
      let cur = column;
      for (let i = 0; i < 4; i++) {
        const kids = Array.from(cur.children);
        const direct = Array.from(cur.childNodes)
          .filter((n) => n.nodeType === Node.TEXT_NODE)
          .map((n) => n.textContent).join(" ").replace(/\s+/g, " ").trim();
        if (kids.length !== 1 || direct) return false;
        cur = kids[0];
        if (cur.tagName.toLowerCase() === "nav" || roleHas(cur, ["navigation"])) return true;
      }
      return false;
    };

    for (const el of document.querySelectorAll("body *")) {
      const display = getComputedStyle(el).display;
      if (!/^(grid|inline-grid|flex|inline-flex)$/.test(display)) continue;
      const rect = el.getBoundingClientRect();
      if (rect.width < 0.5 * vw) continue;
      const pageTop = rect.top + scrollY;
      const pageBottom = pageTop + rect.height;
      if (pageTop >= vh * 0.9 || pageBottom <= vh) continue;

      const cols = [];
      for (const child of el.children) {
        const cs = getComputedStyle(child);
        if (cs.display === "none") continue;
        const pos = cs.position;
        if (pos === "absolute" || pos === "fixed") continue;
        if (pos === "sticky" ||
            child.tagName.toLowerCase() === "nav" ||
            roleHas(child, ["navigation", "tablist"]) ||
            isLinkListRail(child) ||
            isWrappedRail(child)) continue;
        const cr = child.getBoundingClientRect();
        const share = cr.width / rect.width;
        if (share < 0.25 || share > 0.9) continue;
        if (cr.height < 40) continue;
        const contentH = columnBottom(child, el) - cr.top;
        if (contentH < 1) continue;
        cols.push({ top: cr.top, left: cr.left, right: cr.right, contentH });
      }
      if (cols.length < 2) continue;
      cols.sort((a, b) => b.contentH - a.contentH);
      const tall = cols[0];
      const shortest = cols.slice(1)
        .filter((c) => !(tall.left < c.right - 1 && c.left < tall.right - 1))
        .filter((c) => Math.abs(tall.top - c.top) <= 0.25 * vh)
        .sort((a, b) => a.contentH - b.contentH)[0];
      if (!shortest) continue;
      if (!(tall.contentH > vh * 1.4)) continue;
      if (shortest.contentH > vh) continue;
      out.push({
        selector: el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).join(".") : ""),
        tall: Math.round((tall.contentH / vh) * 100),
        short: Math.round((shortest.contentH / vh) * 100),
      });
    }
    return out;
  });

  const findings = sections.map((s) => ({
    check: "first-viewport-column-overflow",
    severity: "warning",
    message: `${s.selector} opens the page with one column running ${s.tall}% of the viewport tall while a sibling fits in ${s.short}%`,
    selector: s.selector,
    file: null,
    line: 0,
    snippet: null,
    values: { tallPercent: s.tall, shortPercent: s.short },
    advisory: false,
  }));

  console.log(JSON.stringify({
    check: "first-viewport-column-overflow",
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

- A section that starts below the fold or ends above it is not the opening
  screen and passes.
- A sticky outline, a navigation rail, or a tab list is short by design and
  passes.
- Two boxes that share a horizontal range are one column, not siblings.
- The 40 px floor is on the child's own rect height, not its content height;
  a column whose content height stays under 1 px is skipped.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkFirstViewportColumnOverflowDOM` is
not in this checkout; the Rust port below is the reference implementation.

```rust
// crates/core/src/browser/painted.rs:460-462
pub fn painted_at_capture(dom: &dyn Dom, el: ElId) -> bool {
    unpainted_at_capture(dom, el, OwnOpacity::Counts).is_none()
}
```

```rust
// crates/core/src/browser/page_checks.rs:5436-5454
fn in_closed_details(dom: &dyn Dom, d: ElId, within: ElId) -> bool {
    let mut cur = Some(d);
    let mut in_summary = false;
    while let Some(c) = cur {
        let tag = tag_lower(dom, c);
        if tag == "summary" {
            in_summary = true;
        } else if tag == "details" {
            if c != d && dom.attr(c, "open").is_none() && !in_summary {
                return true;
            }
            in_summary = false;
        }
        if c == within {
            break;
        }
        cur = dom.parent(c);
    }
    false
}
```

```rust
// crates/core/src/browser/page_checks.rs:5409-5430
fn column_visible_bottom(dom: &dyn Dom, d: ElId, dr: &Rect, row: ElId) -> f64 {
    let mut bottom = dr.bottom;
    let mut cur = dom.parent(d);
    while let Some(p) = cur {
        let y = {
            let v = dom.style(p, "overflowY");
            if v.is_empty() {
                dom.style(p, "overflow").split_whitespace().last().unwrap_or("").to_string()
            } else {
                v
            }
        };
        if matches!(y.as_str(), "hidden" | "clip" | "auto" | "scroll") && dom.style(p, "display") != "inline" {
            bottom = math_min(bottom, dom.rect(p).bottom);
        }
        if p == row {
            break;
        }
        cur = dom.parent(p);
    }
    bottom
}
```

```rust
// crates/core/src/browser/page_checks.rs:5459-5513
const LINK_RAIL_MEAN_CHARS: f64 = 40.0;

fn is_link_list_rail(dom: &dyn Dom, column: ElId) -> bool {
    let chars = |n: ElId| dom.text_content(n).split_whitespace().map(utf16_len).sum::<usize>() as f64;
    let total = chars(column);
    if !(total > 0.0) {
        return false;
    }
    let links = dom.query_all(Some(column), "a").unwrap_or_default();
    let outer: Vec<ElId> = links
        .iter()
        .copied()
        .filter(|&a| !links.iter().any(|&o| o != a && dom.contains(o, a)))
        .collect();
    let (shown, hidden): (Vec<ElId>, Vec<ElId>) = outer.into_iter().partition(|&a| painted_at_capture(dom, a));
    if shown.len() < 3 {
        return false;
    }
    let total = total - hidden.iter().map(|&a| chars(a)).sum::<f64>();
    let link_chars: f64 = shown.iter().map(|&a| chars(a)).sum();
    total > 0.0 && link_chars >= 0.9 * total && link_chars / shown.len() as f64 <= LINK_RAIL_MEAN_CHARS
}

fn is_wrapped_rail(dom: &dyn Dom, column: ElId) -> bool {
    let mut cur = column;
    for _ in 0..4 {
        let kids = dom.children(cur);
        if kids.len() != 1 || !js::trim(&collapse_ws(&direct_text(dom, cur))).is_empty() {
            return false;
        }
        cur = kids[0];
        if tag_lower(dom, cur) == "nav"
            || dom.attr(cur, "role").is_some_and(|r| {
                r.split_ascii_whitespace().any(|t| js::to_lower_case(t) == "navigation")
            })
        {
            return true;
        }
    }
    false
}
```

```rust
// crates/core/src/browser/page_checks.rs:5516-5675
pub fn check_first_viewport_column_overflow_dom(dom: &dyn Dom) -> Vec<ElFinding> {
    let mut findings = Vec::new();
    let vw = {
        let w = dom.inner_width();
        if num_truthy(w) {
            w
        } else {
            1280.0
        }
    };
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

    for el in dom.query_all(None, "body *").unwrap_or_default() {
        if !MULTI_COL_RE.is_match(&dom.style(el, "display")) {
            continue;
        }
        let rect = dom.rect(el);
        if rect.width < 0.5 * vw {
            continue;
        }
        let page_top = rect.top + scroll_y;
        let page_bottom = page_top + rect.height;
        if page_top >= vh * 0.9 || page_bottom <= vh {
            continue;
        }

        struct Col {
            top: f64,
            left: f64,
            right: f64,
            content_h: f64,
        }
        let mut cols: Vec<Col> = Vec::new();
        for child in dom.children(el) {
            if dom.style(child, "display") == "none" {
                continue;
            }
            let pos = dom.style(child, "position");
            if pos == "absolute" || pos == "fixed" {
                continue;
            }
            if pos == "sticky"
                || tag_lower(dom, child) == "nav"
                || dom.attr(child, "role").is_some_and(|r| {
                    r.split_ascii_whitespace()
                        .any(|t| matches!(js::to_lower_case(t).as_str(), "navigation" | "tablist"))
                })
                || is_link_list_rail(dom, child)
                || is_wrapped_rail(dom, child)
            {
                continue;
            }
            let cr = dom.rect(child);
            let w_share = cr.width / rect.width;
            if w_share < 0.25 || w_share > 0.9 {
                continue;
            }
            if cr.height < 40.0 {
                continue;
            }
            let mut content_bottom = cr.top;
            let mut lifted: Vec<ElId> = Vec::new();
            for d in dom.query_all(Some(child), "*").unwrap_or_default() {
                let dpos = dom.style(d, "position");
                if dpos == "absolute" || dpos == "fixed" {
                    lifted.push(d);
                    continue;
                }
                if lifted.iter().any(|&layer| dom.contains(layer, d)) {
                    continue;
                }
                if dom.style(d, "display") == "none" || dom.style(d, "visibility") == "hidden" {
                    continue;
                }
                if in_closed_details(dom, d, child) {
                    continue;
                }
                let dr = dom.rect(d);
                if dr.width > 0.0 && dr.height > 0.0 {
                    content_bottom = math_max(content_bottom, column_visible_bottom(dom, d, &dr, el));
                }
            }
            if content_bottom - cr.top < 1.0 {
                continue;
            }
            cols.push(Col {
                top: cr.top,
                left: cr.left,
                right: cr.right,
                content_h: content_bottom - cr.top,
            });
        }
        if cols.len() < 2 {
            continue;
        }
        cols.sort_by(|a, b| {
            b.content_h
                .partial_cmp(&a.content_h)
                .unwrap_or(std::cmp::Ordering::Equal)
        });
        let tall = &cols[0];
        let Some(shortest) = cols[1..]
            .iter()
            .filter(|c| !(tall.left < c.right - 1.0 && c.left < tall.right - 1.0))
            .filter(|c| (tall.top - c.top).abs() <= 0.25 * vh)
            .min_by(|a, b| a.content_h.partial_cmp(&b.content_h).unwrap_or(std::cmp::Ordering::Equal))
        else {
            continue;
        };
        if tall.content_h <= vh * 1.4 {
            continue;
        }
        if shortest.content_h > vh {
            continue;
        }

        findings.push(ElFinding {
            el: Some(el),
            finding: BrowserFinding::new(
                "first-viewport-column-overflow",
                format!(
                    "{} opens the page with one column running {}% of the viewport tall while a sibling fits in {}% — the fold falls deep inside the section",
                    class_selector(dom, el),
                    number_to_string(math_round(tall.content_h / vh * 100.0)),
                    number_to_string(math_round(shortest.content_h / vh * 100.0))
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
