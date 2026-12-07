---
id: oversized-h1
name: Oversized hero headline
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/measures.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/oversized-h1.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: oversized-h1

## 1. The law

A headline of 40 or more characters set at 72px or larger dominates the
viewport. The category is `slop`. The severity is `warning`.

A punchy one-word or two-word headline at that size is fine. The problem is a
long headline blown up too large. It leaves no room for anything else above
the fold.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | Must be `h1`. |
| `fontSize` | number, px | The heading size. |
| `headingText` | string | The headline text. Length is counted in UTF-16 (Unicode Transformation Format, 16-bit) units. |
| `rect` | object or null | The heading box. The browser supplies it. |
| `viewportWidth` | number, px | The viewport width. |
| `viewportHeight` | number, px | The viewport height. |

The static engine has no rect and no viewport, so the viewport gate does not
run there.

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

Read the computed `fontSize` of each `h1`. Read the rendered text content,
less the descendants that paint nothing at capture. Read the heading
rectangle and the window inner width and height. Skip an `h1` that starts
below the fold: when the rectangle top plus the scroll offset is at or past
the viewport height, the heading is not a first-screen claim.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read the resolved `font-size` and
the text content. Pass `rect: null` and viewport sizes of zero, so the
viewport gate is off. The static engine has no layout and cannot measure a
rendered height.

### 3.4 Mobile, Kotlin, or Swift file

The size-and-length law has a native analogue: a long headline set at a
display size. SwiftUI uses `Font.system(size:)` on a `Text` headline. UIKit
uses `UIFont.systemFont(ofSize:)`. Jetpack Compose uses
`MaterialTheme.typography.displayLarge` or a custom `TextStyle.fontSize`.
Android Views use `TextView.setTextSize`. The viewport ratio gates do not
apply: a native screen has no viewport in the web sense. The 72px threshold
is a web pixel and must be re-expressed in pt or sp. A declared value is not
a rendered size. See `../guidance/mobile-extraction.md`.

## 4. Evaluation

Constants, from `crates/core/src/checks/measures.rs`:

| Constant | Value | Meaning |
|---|---|---|
| `OVERSIZED_H1_FONT_PX` | `72.0` | The display-size floor. |
| `OVERSIZED_H1_MIN_CHARS` | `40` | The fewest characters that count as long. |
| `OVERSIZED_H1_MIN_VIEWPORT_HEIGHT_RATIO` | `0.28` | The height share that dominates. |
| `OVERSIZED_H1_MIN_VIEWPORT_AREA_RATIO` | `0.25` | The area share that dominates. |

The algorithm, from `check_oversized_h1`:

1. The tag must be `h1`.
2. The font size must be at or above 72px.
3. The text length in UTF-16 units must be at or above 40.
4. When a rectangle and a viewport are present, the heading must dominate:
   `height / viewportHeight >= 0.28` or `(width * height) /
   (viewportWidth * viewportHeight) >= 0.25`. When they are not present, the
   viewport gate is off and steps 1 to 3 alone decide.

Pass: any of steps 1 to 3 is false, or step 4 is false. Fail: all hold.

### Portable algorithm

Inputs: `tagName`, `fontSize` (px), `headingText`, `rect` (object or null),
`viewportWidth` (px), `viewportHeight` (px).

1. `tagName` is not `h1`: pass.
2. Count `headingText` in UTF-16 units. Call it `textLen`.
3. `fontSize` is under 72: pass. `textLen` is under 40: pass.
4. `rect` is null, or `viewportWidth` is 0 or less, or `viewportHeight` is 0
   or less: fail. Steps 1 to 3 alone decide; there is no viewport gate.
5. Otherwise compute `heightRatio = rect.height / viewportHeight` and
   `areaRatio = (rect.width * rect.height) / (viewportWidth *
   viewportHeight)`.
6. `heightRatio` is 0.28 or more, or `areaRatio` is 0.25 or more: fail.
   Otherwise: pass.

Fail produces one finding. The snippet prints the font size rounded to a whole
number, `textLen`, and, in the browser only, the height ratio as a whole
percent.

## 5. Result JSON

```json
{
  "check": "oversized-h1",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "oversized-h1",
      "severity": "warning",
      "message": "A 96px h1 runs 73 characters and dominates the viewport.",
      "selector": "h1",
      "file": null,
      "line": 0,
      "snippet": "96px h1, 73 chars \"A sweeping product headline that runs on far too long to sit\"",
      "values": { "fontSizePx": 96, "characters": 73 },
      "advisory": false
    }
  ],
  "inputs": { "fontSizePx": 96, "characters": 73 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: a long headline at display size -->
<h1 style="font-size: 96px">A sweeping product headline that runs on far too long to sit at this size</h1>
```

```html
<!-- should pass: a punchy short headline at display size -->
<h1 style="font-size: 168px">Bold.</h1>
```

```html
<!-- should pass: a long headline at a sane size -->
<h1 style="font-size: 40px">A perfectly ordinary headline that is reasonably long but set at a sane, readable size</h1>
```

Fixture `tests/fixtures/antipatterns/oversized-h1.html` produces two
findings: `96px h1, 73 chars` and `80px h1, 76 chars`. The browser companion
fixtures are `oversized-h1-browser.html` and `oversized-h1-rendered.html`.

Verified against: fixture `tests/fixtures/antipatterns/oversized-h1.html`; golden `tests/oracle/golden/detect-fixture-json-oversized-h1-html.json` (two findings: 96px h1 with 73 characters and 80px h1 with 76 characters).

## 7. Source fidelity

The Rust law is `check_oversized_h1` in
`crates/core/src/checks/measures.rs`. The browser adapter is
`check_element_oversized_h1_dom` in `crates/core/src/browser/element_checks.rs`.
The static adapter is `check_element_oversized_h1` in
`crates/html/src/adapters.rs`. The JavaScript path is
`checks.mjs#checkOversizedH1`.

The static engine passes no rectangle and no viewport, so the viewport gate
is off there. The browser engine also skips an `h1` that starts below the
fold. This is a known static-engine limit, not a parity break. The code is
embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, the runnable script below uses `playwright`. It reads the
computed `font-size`, the text length, the rectangle, and the viewport, and
applies the four constants. It cannot run the static engine's no-rectangle
path, and it cannot prove a font the stylesheet does not resolve.

```javascript
#!/usr/bin/env node
// Fallback for oversized-h1. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(process.argv[2] || "https://example.com/");
  await page.waitForTimeout(250);

  const viewport = await page.evaluate(() => ({
    width: window.innerWidth,
    height: window.innerHeight,
    scrollY: window.scrollY,
  }));

  const headings = await page.evaluate(() =>
    Array.from(document.querySelectorAll("h1")).map((el) => {
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return {
        tag: "h1",
        fontSize: parseFloat(cs.fontSize) || 0,
        text: (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim(),
        rect: { width: r.width, height: r.height, top: r.top },
      };
    })
  );

  const FONT_PX = 72.0, MIN_CHARS = 40;
  const H_RATIO = 0.28, A_RATIO = 0.25;
  const findings = [];
  for (const h of headings) {
    const textLen = h.text.length; // JS string length is UTF-16 code units
    if (h.fontSize < FONT_PX || textLen < MIN_CHARS) continue;
    if (h.rect.top + viewport.scrollY >= viewport.height) continue; // below the fold
    const heightRatio = h.rect.height / viewport.height;
    const areaRatio = (h.rect.width * h.rect.height) /
      (viewport.width * viewport.height);
    const dominates = heightRatio >= H_RATIO || areaRatio >= A_RATIO;
    if (!dominates) continue;
    findings.push({
      check: "oversized-h1",
      severity: "warning",
      message: `A ${Math.round(h.fontSize)}px h1 runs ${textLen} characters and dominates the viewport.`,
      selector: "h1",
      file: null,
      line: 0,
      snippet: `${Math.round(h.fontSize)}px h1, ${textLen} chars "${h.text.slice(0, 60)}"`,
      values: { fontSizePx: Math.round(h.fontSize), characters: textLen },
      advisory: false,
    });
  }

  console.log(JSON.stringify({
    check: "oversized-h1",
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

The static engine cannot prove the viewport dominance, so it reports any
long 72px-plus headline. A long headline that sits below the fold is a
false positive for the static engine only; the browser engine drops it. A
long headline that wraps into a short rectangle is a false positive for the
static engine.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[fontSize and text length]
  B --> C[at least 72px and 40 chars]
  C --> D[viewport dominance, when measured]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkOversizedH1` is not in this checkout;
the Rust port below is the reference implementation.

```rust
// crates/core/src/checks/measures.rs:435-475
const OVERSIZED_H1_FONT_PX: f64 = 72.0;

const OVERSIZED_H1_MIN_CHARS: usize = 40;
const OVERSIZED_H1_MIN_VIEWPORT_HEIGHT_RATIO: f64 = 0.28;
const OVERSIZED_H1_MIN_VIEWPORT_AREA_RATIO: f64 = 0.25;

pub fn check_oversized_h1(input: &OversizedH1Input) -> Vec<Finding> {
    if input.tag != "h1" {
        return vec![];
    }
    let text_len = utf16_len(input.heading_text);
    if input.font_size >= OVERSIZED_H1_FONT_PX && text_len >= OVERSIZED_H1_MIN_CHARS {
        let mut viewport_detail = String::new();
        if let Some(rect) = input.rect {
            if input.viewport_width > 0.0 && input.viewport_height > 0.0 {
                let height_ratio = rect.height / input.viewport_height;
                let area_ratio =
                    (rect.width * rect.height) / (input.viewport_width * input.viewport_height);
                let dominates = height_ratio >= OVERSIZED_H1_MIN_VIEWPORT_HEIGHT_RATIO
                    || area_ratio >= OVERSIZED_H1_MIN_VIEWPORT_AREA_RATIO;
                if !dominates {
                    return vec![];
                }
                viewport_detail =
                    format!(", {}vh", number_to_string(math_round(height_ratio * 100.0)));
            }
        }
        return vec![Finding::new(
            "oversized-h1",
            format!(
                "{}px h1, {} chars{} \"{}\"",
                number_to_string(math_round(input.font_size)),
                text_len,
                viewport_detail,
                slice_utf16_prefix(input.heading_text, 60)
            ),
        )];
    }
    vec![]
}
```

```rust
// crates/html/src/adapters.rs:1558-1574 (static HTML adapter)
pub fn check_element_oversized_h1(el: &StaticElement<'_>, tag: &str) -> Vec<RuleHit> {
    if tag != "h1" {
        return Vec::new();
    }
    let Some(font_size) = resolve_font_size_px(el) else {
        return Vec::new();
    };
    let heading_text = collapse_ws(js::trim(&el.text_content()));
    hits(check_oversized_h1(&OversizedH1Input {
        tag,
        font_size,
        heading_text: &heading_text,
        rect: None,
        viewport_width: 0.0,
        viewport_height: 0.0,
    }))
}
```

```rust
// crates/core/src/browser/element_checks.rs:4594-4621 (browser adapter)
pub fn check_element_oversized_h1_dom(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    let tag = tag_lower(dom, el);
    if tag != "h1" {
        return Vec::new();
    }
    let font_size = style_px(dom, el, "fontSize");
    let rect = dom.rect(el);
    let vw = dom.inner_width();
    let vh = dom.inner_height();
    let scroll_y = if num_truthy(dom.scroll_y()) { dom.scroll_y() } else { 0.0 };
    if num_truthy(vh) && rect.top + scroll_y >= vh {
        return Vec::new();
    }
    let heading_text = collapse_ws(js::trim(&rendered_text_content(dom, el)));
    finding_hits(check_oversized_h1(&OversizedH1Input {
        tag: &tag,
        font_size,
        heading_text: &heading_text,
        rect: Some(measures::Rect {
            width: rect.width,
            height: rect.height,
        }),
        viewport_width: if num_truthy(vw) { vw } else { 0.0 },
        viewport_height: if num_truthy(vh) { vh } else { 0.0 },
    }))
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/measures.rs`,
`crates/core/src/browser/element_checks.rs`, `crates/html/src/adapters.rs`,
`crates/html/src/engine.rs`.
