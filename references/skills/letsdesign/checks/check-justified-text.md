---
id: justified-text
name: Justified text
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs, crates/foundation/src/rules/text.rs
  adapters: crates/html/src/quality.rs, crates/foundation/src/css/measures.rs
  fixtures: tests/fixtures/antipatterns/justified-text.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Justified text

## 1. The law

In a narrow column, justifying without hyphenation stretches the word spaces
until vertical rivers of white run down the block.

The check flags `text-align: justify` when the column is narrow, the text is
not hyphenated, and the text renders on more than one line. Scripts that
justify on a character grid or by elongating glyphs are not affected and are
not reported.

The category is `quality`. The severity is `warning`. The check matters
because a generated layout often justifies a two-column block and leaves the
rivers in place.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `textAlign` | string | The computed `text-align`. |
| `hyphens` | string | The computed `hyphens`, or `-webkit-hyphens`. |
| `fontSize` | number, px | The computed font size. |
| `measurePx` | number, px | The column width the block is set in. |
| `text` | string | The element's own text. |
| `rendersTwoLines` | boolean | Whether the text renders on at least two lines. |

The check needs the column width and the font size to estimate characters per
line. A surface that cannot supply the width cannot run the narrow test.

## 3. Extraction

### 3.1 Live server

Get the HTTP response bytes and the linked CSS. Parse with `html5ever` (or the
`scraper` wrapper) and `cssparser`. Read `text-align`, `hyphens`,
`font-size`, and the declared `width` on the element and its ancestors. The
static engine reads `declared_measure_px`, which walks up the ancestors for a
declared width that is not a percentage. It cannot prove the rendered line
count; it compares the text length to the characters-per-line estimate.

### 3.2 Live browser

Read the DOM, computed style, and layout through the browser API. The
properties are `textAlign`, `hyphens`, `webkitHyphens`, `fontSize`, and the
element width. For an inline run, the measure is the enclosing block. The
browser engine counts the rendered lines through `text_line_rects` or the
text box height.

### 3.3 HTML or SVG file

Parse with `html5ever`. Use `scraper` and `selectors` to find each text
element and build the author cascade with `cssparser`. Read the same values
and apply the static measure walk. The static read cannot prove the rendered
line count or the rendered measure.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. SwiftUI reads `Text` alignment plus frame,
and Jetpack Compose reads `TextStyle` with `textAlign = TextAlign.Justify`.
A declared justify is not a proven narrow measure or a proven river. A source
read can raise a candidate only. Point to
`../guidance/mobile-extraction.md`.

## 4. Evaluation

The check reports when all of these hold.

1. The element has direct text.
2. The computed `text-align` is `justify`.
3. The rectangle width is greater than 0 and the font size is greater than 0.
4. The hyphens value is not `auto` (checked for `hyphens` and then
   `-webkit-hyphens`).
5. The measure is narrow: the estimated characters per line is at most
   `JUSTIFY_NARROW_CHARS_PER_LINE`.
6. The text renders on two lines or more. The browser engine counts lines.
   The static engine treats the text as multi-line when its length is greater
   than the characters-per-line estimate.
7. The script justifies on word spaces. CJK, Thai, and Arabic script do not,
   so they are not reported.

The characters-per-line estimate is:

```
charsPerLine = measurePx / (fontSizePx * 0.5)
```

An average glyph runs about half the font size wide. The source constant is:

| Constant | Value | Meaning |
|---|---|---|
| `JUSTIFY_NARROW_CHARS_PER_LINE` | 45.0 | Longest measure, in characters per line, that still opens rivers. |

The finding message is `text-align: justify without hyphens: auto`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: computed text-align and measure"] --> B["Inputs: align, hyphens, measure, size"]
  B --> C["Law: justify without hyphens in a column at or under 45 characters"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

1. Require the element to have its own text, a computed `text-align` of
   `justify`, a width above 0, and a font size above 0.
2. Read `hyphens`, falling back to `-webkit-hyphens`. Stand down when it is
   `auto`.
3. Choose the measure: a block uses its own width. An inline run uses the
   enclosing block's width, but only when that block has no direct text
   longer than 10 characters; otherwise the block reports on its own.
4. Compute `charsPerLine = measurePx / (fontSizePx * 0.5)`. The measure is
   narrow when `charsPerLine <= JUSTIFY_NARROW_CHARS_PER_LINE` (45).
5. Require two rendered lines. The browser engine counts the line boxes (a
   text box height of two or more line boxes). The static engine treats the
   text as multi-line when its trimmed length is greater than
   `charsPerLine`.
6. Stand down for a script that justifies without word spaces: CJK, Thai, or
   Arabic. The sample is the element's own text.
7. Report `text-align: justify without hyphens: auto` when the hyphens are
   not `auto`, the measure is narrow, the text renders on two lines or more,
   and the script justifies on word spaces.

Tie-break: an inline run is measured by its enclosing block only when that
block has no text of its own. A single-line justified block never flags,
because its last line is set ragged and no word space stretches.

## 5. Result JSON

```json
{
  "check": "justified-text",
  "surface": "browser",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "justified-text",
      "severity": "warning",
      "message": "text-align: justify without hyphens: auto",
      "selector": "p",
      "file": "index.html",
      "line": 0,
      "snippet": "text-align: justify;",
      "values": {
        "charsPerLine": 32,
        "measurePx": 256,
        "fontSizePx": 16
      },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/justified-text.html` holds 5 findings.

```html
<style>
  .narrow {
    width: 256px;
    font-size: 16px;
    text-align: justify;
  }
</style>
<p class="narrow">
  A justified paragraph in a column narrow enough that the stretched word
  spaces open rivers down the block.
</p>
```

The measure is 256px. The estimate is 256 divided by 8, which is 32
characters per line, at or under 45. The hyphens value is not `auto`. It
flags.

Should pass. The same fixture holds pass cases.

```html
<style>
  .wide {
    width: 720px;
    font-size: 16px;
    text-align: justify;
    hyphens: auto;
  }
</style>
<p class="wide">
  A justified paragraph in a wide measure with hyphenation enabled.
</p>
```

The measure is wide, so the estimate is above 45, and `hyphens: auto` is set.
It passes.

Verified against: fixture `tests/fixtures/antipatterns/justified-text.html`; golden `tests/oracle/golden/detect-fixture-json-justified-text-html.json` (five findings).

## 7. Source fidelity

The pure law is the justified text block of `check_quality` in
`crates/core/src/browser/quality.rs`, with its static twin in
`crates/html/src/quality.rs`. The `chars_per_line` estimate lives in
`crates/foundation/src/css/measures.rs`, and the narrow threshold
`JUSTIFY_NARROW_CHARS_PER_LINE` and the script test
`justifies_without_word_spaces_text` live in
`crates/foundation/src/rules/text.rs`. The static engine reads
`declared_measure_px` in `crates/html/src/quality.rs` instead of a rendered
width. The code is embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
this Node script uses `playwright` to read the computed alignment, hyphens,
font size, and measure, and applies the estimate. It does not reproduce the
inline-run measure walk exactly, and it uses a coarse script test.

```javascript
// justified-text-fallback.mjs — run: node justified-text-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered measure for
// block text. It cannot reproduce the inline-run measure walk exactly.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const wordSpaceFree = (s) => /[⺀-鿿぀-ヿ가-힯฀-๿؀-ۿ]/.test(s);
  for (const el of document.querySelectorAll("body *")) {
    const cs = getComputedStyle(el);
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (own.trim().length <= 10) continue;
    if (cs.textAlign !== "justify") continue;
    const size = parseFloat(cs.fontSize) || 16;
    if (size <= 0) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0) continue;
    const hyphens = cs.hyphens && cs.hyphens !== "none" ? cs.hyphens : cs.webkitHyphens;
    if (hyphens === "auto") continue;
    const charsPerLine = rect.width / (size * 0.5);
    if (!(charsPerLine <= 45)) continue;
    if (wordSpaceFree(el.textContent.trim())) continue;
    out.push({
      check: "justified-text",
      severity: "warning",
      message: "text-align: justify without hyphens: auto",
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: "text-align: justify;",
      values: { charsPerLine: Math.round(charsPerLine), measurePx: Math.round(rect.width), fontSizePx: size },
      advisory: false,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "justified-text", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- The static engine estimates the line count from the text length. It cannot
  prove the rendered line count.
- The characters-per-line value is an estimate, not a true glyph count.
- A single-line justified block never flags, because its last line is set
  ragged and no word space stretches.
- CJK, Thai, and Arabic script are exempt by the source.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The characters-per-line estimate and the narrow threshold

```rust
// crates/foundation/src/css/measures.rs:395-397
pub fn chars_per_line(width_px: f64, font_size_px: f64) -> f64 {
    width_px / (font_size_px * 0.5)
}
```

```rust
// crates/foundation/src/rules/text.rs:267
pub const JUSTIFY_NARROW_CHARS_PER_LINE: f64 = 45.0;
```

### Browser engine

```rust
// crates/core/src/browser/quality.rs:2896-2955
    let justify_block = || -> Option<ElId> {
        let mut cur = dom.parent(el);
        while let Some(p) = cur {
            let display = dom.style(p, "display");
            if display != "inline" && display != "contents" {
                return if has_direct_text_longer_than(dom, p, 10) { None } else { Some(p) };
            }
            cur = dom.parent(p);
        }
        None
    };
    let justify_measure = || -> Option<f64> {
        if st("display") != "inline" {
            return Some(rect.width);
        }
        justify_block().map(|p| dom.rect(p).width)
    };
    let line_extent = || {
        if st("display") == "inline" {
            match justify_block() {
                Some(p) => phrasing_text_extent(dom, p).or_else(|| dom.direct_text_rect(el)),
                None => dom.direct_text_rect(el),
            }
        } else {
            phrasing_text_extent(dom, el).or_else(|| dom.direct_text_rect(el))
        }
    };
    let renders_two_lines = || match line_extent() {
        Some(t) => {
            let own = q.line_height_px.unwrap_or(font_size * 1.2);
            text_line_count(t.height, line_pitch_px(dom, el, own), font_size) >= 2.0
        }
        None => true,
    };
    if has_direct_text && st("textAlign") == "justify" && rect.width > 0.0 && font_size > 0.0 {
        let hyphens = {
            let a = st("hyphens");
            if !a.is_empty() {
                a
            } else {
                st("webkitHyphens")
            }
        };
        if hyphens != "auto"
            && justify_measure()
                .is_some_and(|w| w > 0.0 && chars_per_line(w, font_size) <= JUSTIFY_NARROW_CHARS_PER_LINE)
            && renders_two_lines()
            && !justifies_without_word_spaces_text(&direct_text(dom, el))
        {
            findings.push(RuleHit::new(
                "justified-text",
                "text-align: justify without hyphens: auto".to_string(),
            ));
        }
    }
```

### Static HTML adapter

```rust
// crates/html/src/quality.rs:969-994
    if let Some(font_size) = font_size
        .filter(|fs| q.has_direct_text && sv_opt(style, "textAlign") == Some("justify") && *fs > 0.0)
    {
        let hyphens = {
            let a = sv(style, "hyphens");
            if !a.is_empty() {
                a
            } else {
                sv(style, "webkitHyphens")
            }
        };
        let direct = el.direct_text();
        let narrow = declared_measure_px(el, font_size).is_some_and(|w| {
            let per_line = chars_per_line(w, font_size);
            per_line <= JUSTIFY_NARROW_CHARS_PER_LINE && utf16_len(js::trim(&direct)) as f64 > per_line
        });
        if hyphens != "auto" && narrow && !justifies_without_word_spaces_text(&direct) {
            findings.push(RuleHit::new(
                "justified-text",
                "text-align: justify without hyphens: auto".to_string(),
            ));
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/html/src/quality.rs`, `crates/foundation/src/rules/text.rs`,
`crates/foundation/src/css/measures.rs`.
