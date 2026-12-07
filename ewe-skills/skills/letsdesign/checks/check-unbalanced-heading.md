---
id: unbalanced-heading
name: Unbalanced heading
category: quality
severity: advisory
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/line_breaks.rs
  adapters: crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/unbalanced-heading.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Unbalanced heading

## 1. The law

A heading wraps with its last line far shorter than the line above it, often
one word alone.

The check finds a heading of two or three rendered lines whose last line is
far shorter than the line above it. The fix is `text-wrap: balance`, or
rewriting the heading to fit.

The category is `quality`. The severity is `advisory`. An uneven break can be
the design, so this check is advice, not a failure.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tag` | string | The heading tag, `h1` to `h6`. |
| `lineWidths` | array of px | One rendered width per line box, top to bottom. |
| `words` | array of string | The words of the text, in order. |
| `textWrapStyle` | string | The computed `text-wrap-style` or `text-wrap`. |

The check is layout-only. It reads rendered line widths. A surface that lays
out nothing cannot supply them.

## 3. Extraction

### 3.1 Live server

The server surface cannot prove layout. Return `status: "unknown"` for this
check on the server surface, with the reason in `notes`.

### 3.2 Live browser

Read the DOM and layout through the browser API. For each `h1` to `h6`, read
the line boxes through `text_line_rects`, one width per line, top to bottom.
Read the computed `text-wrap-style`, falling back to `text-wrap`.

### 3.3 HTML or SVG file

A parsed file has no layout. The static engine lays out nothing, so this
check never reports from an HTML or SVG file. Return `status: "unknown"` and
say that layout is missing.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a weak native analogue: a declared `text-wrap: balance` has no
native match, and no source read can prove where a line breaks. A source read
cannot run this check. Return `status: "unknown"` for the native surfaces and
say that a rendered run is required.

## 4. Evaluation

The source function is `check_unbalanced_heading` in
`crates/core/src/browser/line_breaks.rs`. It runs the gates below.

1. The element is a heading, `h1` to `h6`.
2. The heading does not use `text-wrap: balance`.
3. The heading does not use authored breaks (`<br>` or preformatted text).
4. There are 2 or 3 rendered lines. More than `HEADING_MAX_LINES` lines is a
   statement set as a heading, and its last line is a paragraph's last line.
5. The last line width is below `HEADING_MIN_TAIL_RATIO` times the line above
   it.
6. The heading has at least `MIN_WORDS` words.
7. The text is painted.
8. When the text uses one face, the widest line holds at least
   `HEADING_MIN_COLUMN_CHARS` characters.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `HEADING_MAX_LINES` | 3 | Maximum lines for a heading. |
| `HEADING_MIN_TAIL_RATIO` | 0.35 | Last line share of the line above it. |
| `HEADING_MIN_COLUMN_CHARS` | 20.0 | Minimum column characters per line. |
| `MIN_WORDS` | 3 | Minimum words before the wrap can change. |

The finding message is
`last of {n} lines is {pct}% as wide as the line above`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: rendered line boxes of a heading"] --> B["Inputs: line widths, words, wrap"]
  B --> C["Law: last line under 35 percent of the line above on a 2-3 line heading"]
  C --> D["Result: advisory or pass"]
```

### Portable algorithm

1. Require the element to be a heading, `h1` to `h6`.
2. Stand down when the computed `text-wrap` (or `text-wrap-style`) holds
   `balance`, or when the breaks are authored (`<br>` or preformatted text).
3. Read the rendered line widths, top to bottom. Require 2 or 3 lines. More
   than `HEADING_MAX_LINES` (3) is a statement set as a heading.
4. Read `tail` as the last width and `above` as the width before it. Stand
   down when `tail >= above * HEADING_MIN_TAIL_RATIO` (0.35), when the
   heading has fewer than `MIN_WORDS` (3) words, or when the text is
   unpainted.
5. When the text uses one face, compute `charsPerPx` and stand down when
   `widest * charsPerPx < HEADING_MIN_COLUMN_CHARS` (20).
6. Report, at advisory severity:
   `last of {n} lines is {pct}% as wide as the line above`, where
   `pct = round(tail / above * 100)`.

Pass: any stand-down applies. Advisory: the last line is under 35 percent of
the line above it on a two- or three-line heading.

## 5. Result JSON

```json
{
  "check": "unbalanced-heading",
  "surface": "browser",
  "target": "https://example.com",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "unbalanced-heading",
      "severity": "advisory",
      "message": "last of 2 lines is 28% as wide as the line above",
      "selector": "h1",
      "file": null,
      "line": 0,
      "snippet": null,
      "values": {
        "lines": 2,
        "tailShare": 0.28
      },
      "advisory": true
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/unbalanced-heading.html` is browser-only, so the
static golden file is empty.

```html
<style>
  h1 { font-size: 48px; width: 300px; }
</style>
<h1>Everything you need to launch your first product</h1>
```

The heading wraps to two lines and the last line is one short word, well
under 35 percent of the line above it. It flags.

Should pass. The same fixture holds pass cases.

```html
<style>
  h1 { font-size: 48px; width: 300px; text-wrap: balance; }
</style>
<h1>Everything you need to launch your first product</h1>
```

`text-wrap: balance` stands the check down. A heading whose last line is at
least 35 percent as wide as the line above also passes.

Verified against: fixture `tests/fixtures/antipatterns/unbalanced-heading.html`; its detect golden has no unbalanced-heading finding because the rule is browser-only.

## 7. Source fidelity

The pure law is `check_unbalanced_heading` in
`crates/core/src/browser/line_breaks.rs`. The dispatch is
`check_element_line_breaks_dom_with` in the same file. The paint gates are in
`crates/core/src/browser/painted.rs` (`PAINT_GATED_TEXT_RULES` and
`PAINT_GATED_COVERED_RULES`). The source has no static twin: the rule is
layout-only. The code is embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
this Node script uses `playwright` to read the line boxes of each heading and
applies the tail ratio. It does not reproduce the one-face or authored-break
gates.

```javascript
// unbalanced-heading-fallback.mjs — run: node unbalanced-heading-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered tail ratio.
// It does not reproduce the one-face or authored-break gates.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const lineRects = (el) => {
    const r = document.createRange();
    r.selectNodeContents(el);
    return [...r.getClientRects()].filter((x) => x.width > 0 && x.height > 0)
      .map((x) => x.width);
  };
  for (const el of document.querySelectorAll("h1,h2,h3,h4,h5,h6")) {
    const cs = getComputedStyle(el);
    const wrap = cs.textWrapStyle || cs.textWrap;
    if (wrap.split(/\s+/).includes("balance")) continue;
    const widths = lineRects(el);
    if (widths.length < 2 || widths.length > 3) continue;
    const tail = widths[widths.length - 1];
    const above = widths[widths.length - 2];
    if (tail >= above * 0.35) continue;
    if (el.textContent.trim().split(/\s+/).filter(Boolean).length < 3) continue;
    out.push({
      check: "unbalanced-heading",
      severity: "advisory",
      message: `last of ${widths.length} lines is ${Math.round(tail / above * 100)}% as wide as the line above`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: null,
      values: { lines: widths.length, tailShare: Number((tail / above).toFixed(2)) },
      advisory: true,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "unbalanced-heading", surface: "browser", target: url,
  status: findings.length ? "advisory" : "pass", severity: "advisory",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- The check needs the rendered line boxes. A capture without them cannot run
  it.
- A heading of more than 3 lines is not read.
- A heading with fewer than 3 words is not read.
- A heading column narrower than 20 characters a line is not read when the
  text uses one face, because such a column cannot set even lines.
- The check is advisory. An intended one-word landing line is allowed by
  design.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The rule

```rust
// crates/core/src/browser/line_breaks.rs:398-427
fn check_unbalanced_heading(dom: &dyn Dom, el: ElId) -> Option<RuleHit> {
    if wraps_with(dom, el, "balance") || breaks_are_authored(dom, el) {
        return None;
    }
    let widths = line_widths(dom, el)?;
    if widths.len() < 2 || widths.len() > HEADING_MAX_LINES {
        return None;
    }
    let tail = widths[widths.len() - 1];
    let above = widths[widths.len() - 2];
    if tail >= above * HEADING_MIN_TAIL_RATIO || words(dom, el).len() < MIN_WORDS || sets_unpainted_text(dom, el) {
        return None;
    }
    if sets_one_face(dom, el) {
        let widest = widths.iter().copied().fold(0.0, js::math_max);
        if widest * chars_per_px(dom, el, &widths)? < HEADING_MIN_COLUMN_CHARS {
            return None;
        }
    }
    Some(RuleHit::new(
        "unbalanced-heading",
        format!(
            "last of {} lines is {}% as wide as the line above",
            widths.len(),
            number_to_string(math_round(tail / above * 100.0))
        ),
    ))
}
```

### The constants

```rust
// crates/core/src/browser/line_breaks.rs:45-58
const HEADING_MAX_LINES: usize = 3;

const HEADING_MIN_TAIL_RATIO: f64 = 0.35;

const HEADING_MIN_COLUMN_CHARS: f64 = 20.0;

const MIN_WORDS: usize = 3;
```

The dispatch is the same `check_element_line_breaks_dom_with` shown in
`check-straggler.md`: a heading tag goes to `check_unbalanced_heading`, a
prose tag to `check_straggler`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/line_breaks.rs`,
`crates/core/src/browser/painted.rs`.
