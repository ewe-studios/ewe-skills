---
id: tiny-text
name: Tiny body text
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs, crates/html/src/quality.rs
  adapters: crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/tiny-text-svg.html, tests/fixtures/antipatterns/small-text-labels.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: tiny-text

## 1. The law

Body text below 12px is hard to read, especially on a high-density screen.
The category is `quality`. The severity is `warning`.

Use at least 14px for body content. 16px is ideal. This check reports body
text, not labels. A label set in capitals is not body text. A command in a
monospace face with its whitespace kept is code, not body text.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `fontSize` | number, px | The computed or resolved font size. |
| `hasDirectText` | boolean | The element has its own text longer than 10 chars. |
| `textLength` | number | The UTF-16 (Unicode Transformation Format, 16-bit) length of the trimmed text. Must be over 20. |
| `tagName` | string | The element tag. Some tags are exempt. |
| `textTransform` | string | Uppercase text is a label, not body text. |

The browser engine also scales Scalable Vector Graphics (SVG) text by its
viewBox.

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

Read the computed `fontSize` of each text element. For SVG text, the drawn
size is the computed size times the scale the `svg` takes from its viewBox:
the rendered content box over the viewBox size, the smaller axis under the
default fit, plus any even scale on the text or a group around it. Use that
drawn size instead of the computed size. Read the direct text and the total
text length.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read the resolved `font-size` for
the quality text tags. The static engine cannot scale SVG text, because it
has no layout and no viewBox rendering. An SVG file read this way cannot
prove the drawn size.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue: body text set too small to read. SwiftUI uses
`Font.system(size:)` on body text. UIKit uses `UIFont.systemFont(ofSize:)`.
Jetpack Compose uses `MaterialTheme.typography.bodyLarge` and
`TextStyle.fontSize`. Android Views use `TextView.setTextSize`. The 12px floor
is a web pixel. The platform unit is pt or sp, and sp scales with the user
font size, so the floor must be re-expressed. A declared value is not a
rendered size. See `../guidance/mobile-extraction.md`.

## 4. Evaluation

The threshold is 12px. The algorithm, from `check_quality`:

1. The element must have direct text longer than 10 characters.
2. The total text must be longer than 20 characters.
3. The font size must be below 12px.
4. Stand down when the tag is `sub, sup, code, kbd, samp, var, caption,
   figcaption`.
5. Stand down when the element is in a UI context. The context selector is
   `button, a, label, summary, pre, [role="button"], [role="link"],
   [role="tab"], [role="menuitem"], [role="option"], nav, footer,
   [aria-hidden="true"]`, plus any class part that names `badge, caption,
   chip, code, console, diff, label, meta, mock, pill, preview, tag,
   terminal, writes`. A label drawn as a button is UI, unless it is fine
   print.
6. Stand down when the text is uppercase, from `text-transform` or from
   capitals typed into the markup.
7. Stand down when the run is code: a monospace family with `white-space`
   that starts with `pre`.
8. Stand down for non-rendered text.

Pass: any stand-down applies, or the size is at or above 12px. Fail: the size
is below 12px and no stand-down applies. Fine print reports as `advisory`. A
legal or footnote block reports nothing.

### Portable algorithm

1. Require the element to have its own text longer than 10 characters and a
   total text longer than 20 characters.
2. Read the font size. In the browser engine, for SVG text, scale it by the
   `svg` viewBox ratio first. Use that drawn size.
3. Report when the drawn size is below 12 px.
4. Stand down when the tag is `sub`, `sup`, `code`, `kbd`, `samp`, `var`,
   `caption`, or `figcaption`.
5. Stand down in a UI context: an ancestor that matches `button, a, label,
   summary, pre, [role="button"], [role="link"], [role="tab"],
   [role="menuitem"], [role="option"], nav, footer, [aria-hidden="true"]`, or
   a class part naming `badge, caption, chip, code, console, diff, label,
   meta, mock, pill, preview, tag, terminal, writes`. A label drawn as a
   button is UI, unless it is fine print.
6. Stand down when the text is uppercase, from `text-transform` or from
   capitals typed into the markup.
7. Stand down when the run is code: a monospace family with `white-space`
   that starts with `pre`.
8. Stand down for non-rendered text.

Tie-break: fine print reports as advisory; a legal or footnote block reports
nothing. The message names the size: `{n}px body text`.

## 5. Result JSON

```json
{
  "check": "tiny-text",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "tiny-text",
      "severity": "warning",
      "message": "Body text is 10px, below the 12px reading floor.",
      "selector": "p.fine",
      "file": null,
      "line": 0,
      "snippet": "10px body text",
      "values": { "fontSizePx": 10, "floorPx": 12 },
      "advisory": false
    }
  ],
  "inputs": { "fontSizePx": 10 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: 10px body text -->
<p style="font-size: 10px">Cited report with sources for every claim in the corpus.</p>
```

```html
<!-- should pass: a small uppercase label is not body text -->
<p style="font-size: 10px; text-transform: uppercase">On-prem data residency</p>
```

```html
<!-- should pass: body text at 16px -->
<p style="font-size: 16px">Body copy at a comfortable reading size.</p>
```

Fixture `tests/fixtures/antipatterns/tiny-text-svg.html` covers the browser
SVG scaling. The static engine reports zero findings for that fixture,
because it cannot scale SVG text. The finding in the browser engine is a
plain `<p>` at a small size, which the static engine does catch. Fixture
`tests/fixtures/antipatterns/small-text-labels.html` is that plain-`<p>`
case: its golden `detect-fixture-json-small-text-labels-html.json` reports
two tiny-text findings, `10px body text` and `11px body text`.

Verified against: fixtures `tests/fixtures/antipatterns/tiny-text-svg.html` (detect golden no tiny-text finding, because the static engine cannot scale SVG text) and `small-text-labels.html` (golden two tiny-text findings); the browser tests in `crates/core/src/browser/quality.rs` cover the rule.

## 7. Source fidelity

The Rust law sits in `check_quality` in `crates/core/src/browser/quality.rs`
and `crates/html/src/quality.rs`. The browser SVG scaling is `svg_text_scale`
in `crates/core/src/browser/quality.rs`. The JavaScript path is
`checks.mjs#checkElementQuality` and the static `detect-html.mjs`.

The static engine has no layout and cannot measure the SVG viewBox scale.
This is a known static-engine limit, not a parity break. The code is embedded
in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, this Node script uses `playwright` to read the computed
`font-size` and applies the stand-downs. Without layout it cannot scale SVG
text, so it over-reports SVG labels.

```javascript
// tiny-text-fallback.mjs — run: node tiny-text-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered size for
// HTML text. It cannot scale SVG text, so SVG labels over-report.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const skipTags = new Set(["sub", "sup", "code", "kbd", "samp", "var", "caption", "figcaption"]);
  const UI = "button, a, label, summary, pre, [role=button], [role=link], [role=tab], [role=menuitem], [role=option], nav, footer, [aria-hidden=true]";
  for (const el of document.querySelectorAll("body *")) {
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (own.trim().length <= 10) continue;
    if (el.textContent.trim().length <= 20) continue;
    const cs = getComputedStyle(el);
    const size = parseFloat(cs.fontSize) || 16;
    if (!(size < 12)) continue;
    if (skipTags.has(el.tagName.toLowerCase())) continue;
    if (el.closest(UI)) continue;
    if (cs.textTransform === "uppercase") continue;
    if (/mono|courier/i.test(cs.fontFamily) && cs.whiteSpace.startsWith("pre")) continue;
    out.push({
      check: "tiny-text",
      severity: "warning",
      message: `Body text is ${size}px, below the 12px reading floor.`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: `${size}px body text`,
      values: { fontSizePx: size, floorPx: 12 },
      advisory: false,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "tiny-text", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

The static engine cannot prove the drawn size of SVG text or of any element
whose size needs a real layout box. The check cannot read intent: an
uppercase run is treated as a label, and a monospace run with kept whitespace
as code, whether or not the author meant body text. Fine print reports as
advisory, and a legal block reports nothing, so a tiny legal note is a known
silent case.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[fontSize and text length]
  B --> C[below 12px and longer than 20 chars]
  C --> D[not UI, not caps, not code]
  D --> E[pass, fail, or advisory]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The UI-context selector

```rust
// crates/core/src/browser/quality.rs:73
const TINY_TEXT_UI_CONTEXT: &str = "button, a, label, summary, pre, [role=\"button\"], [role=\"link\"], [role=\"tab\"], [role=\"menuitem\"], [role=\"option\"], nav, footer, [aria-hidden=\"true\"], [class*=\"badge\" i], [class*=\"caption\" i], [class*=\"chip\" i], [class*=\"code\" i], [class*=\"console\" i], [class*=\"diff\" i], [class*=\"label\" i], [class*=\"meta\" i], [class*=\"mock\" i], [class*=\"pill\" i], [class*=\"preview\" i], [class*=\"tag\" i], [class*=\"terminal\" i], [class*=\"writes\" i]";
```

### Browser engine

`svg_text_scale` scales SVG text by its viewBox. `typed_caps_label` reads
capitals typed into the markup; `is_fine_print` and `in_mock` set the
advisory forms.

```rust
// crates/core/src/browser/quality.rs:2966-2996
    let svg_drawn = if has_direct_text && text_len > 20 && SVG_TEXT_TAGS.contains(&tag) {
        svg_text_scale(dom, el).map(|scale| font_size * scale)
    } else {
        None
    };
    let tiny_size = svg_drawn.unwrap_or(font_size);
    if has_direct_text && text_len > 20 && tiny_size < 12.0 {
        let skip_tags = ["sub", "sup", "code", "kbd", "samp", "var", "caption", "figcaption"];
        let button_label = || is_button_box(dom, el) && !is_fine_print();
        let in_ui_context = closest_or_none(dom, el, TINY_TEXT_UI_CONTEXT).is_some() || button_label();
        let is_uppercase = st("textTransform") == "uppercase"
            || typed_caps_label(dom, el, q.line_height_px, true);
        let is_code_run = crate::checks::text_rules::is_monospace_family(&st("fontFamily"))
            && st("whiteSpace").starts_with("pre");
        if !skip_tags.contains(&tag)
            && !in_ui_context
            && !is_uppercase
            && !is_code_run
            && !is_non_rendered_text(dom, el, tag)
        {
            let hit = fine_print_hit(RuleHit::new(
                "tiny-text",
                format!("{}px body text", number_to_string(font_size)),
            ));
            findings.extend(hit.map(|hit| if hit.is_advisory() { hit } else { advisory_if(hit, in_mock()) }));
        }
    }
```

### Static HTML adapter

```rust
// crates/html/src/quality.rs:996-1028
    if let Some(font_size) =
        font_size.filter(|fs| q.has_direct_text && text_len > 20 && *fs < 12.0)
    {
        let skip_tags = [
            "sub",
            "sup",
            "code",
            "kbd",
            "samp",
            "var",
            "caption",
            "figcaption",
        ];
        let in_ui_context = el.closest(TINY_TEXT_UI_CONTEXT).is_some() || is_button_label(el);
        let is_uppercase = sv_opt(style, "textTransform") == Some("uppercase");
        if !skip_tags.contains(&tag)
            && !in_ui_context
            && !is_uppercase
            && !is_non_rendered_text(el, tag, Some(style))
        {
            let fine_print = crate::text_context::fine_print(el);
            if fine_print != FinePrint::Exempt {
                findings.push(advisory_if(
                    RuleHit::new("tiny-text", format!("{}px body text", number_to_string(font_size))),
                    fine_print == FinePrint::Advisory || crate::text_context::in_mock_context(el),
                ));
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/html/src/quality.rs`, `crates/core/src/browser/painted.rs`.
