---
id: extreme-negative-tracking
name: Crushed letter spacing
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/text_rules.rs
  adapters: crates/core/src/browser/quality.rs, crates/html/src/quality.rs
  fixtures: tests/fixtures/antipatterns/extreme-negative-tracking.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: extreme-negative-tracking

## 1. The law

Letter spacing pulled tighter than the point where the characters keep their
own shapes costs legibility. The category is `slop`. The severity is
`warning`.

Display type can tighten further than reading copy. Reading copy tightens
optically, not destructively.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `letterSpacing` | number, px | The computed or declared `letter-spacing`. |
| `fontSize` | number, px | The computed or declared `font-size`. |
| `textContent` | string | The text. The check skips Chinese, Japanese, Korean (CJK) text. |
| `hasDirectText` | boolean | At least one direct text node of the element, trimmed, is longer than 10 UTF-16 units. |
| `textLength` | number | The UTF-16 (Unicode Transformation Format, 16-bit) length of the trimmed total text of the whole subtree. Must be over 20. |

The tracking in em is `letterSpacing / fontSize`. It is negative by the rule
of this check.

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

Read the computed `letterSpacing` and `fontSize` of each text element. The
browser resolves `letter-spacing` to pixels, so the em value is exact. Skip
an element whose total text (the whole subtree, trimmed) is 20 UTF-16 units
or fewer, or that has no direct text node longer than 10 UTF-16 units. Skip
CJK text, which uses negative tracking by convention.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Resolve `letter-spacing` to pixels
against the `font-size` with `resolve_length_px`. The static engine has no
layout, so it reads the declared value, not the rendered one.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue. The em thresholds are unitless, so they
transfer. SwiftUI uses `.tracking(_:)` with an em value. UIKit uses
`NSAttributedString.Key.kern`. Jetpack Compose uses `TextStyle.letterSpacing`
with an `em` value. Android Views use `TextView.setLetterSpacing`. A declared
tracking is not a rendered one. See `../guidance/mobile-extraction.md`.

## 4. Evaluation

Constants, from `crates/core/src/checks/text_rules.rs`:

| Constant | Value | Meaning |
|---|---|---|
| `DISPLAY_FONT_SIZE_PX` | `40.0` | Where display type starts. |
| `CRUSHED_TRACKING_EM` | `-0.07` | The reading-copy limit. |
| `CRUSHED_TRACKING_EM_DISPLAY` | `-0.09` | The display-type limit. |

The algorithm, from `tracking_is_crushed`:

1. The letter spacing must be negative.
2. Compute `trackingEm = letterSpacing / fontSize`.
3. The limit is `-0.09` when the font size is at or above 40px, else
   `-0.07`.
4. The tracking is crushed when `trackingEm < limit`.

Pass: the tracking is at or above the limit, or the text is CJK. Fail: the
tracking is below the limit and the text is not CJK.

Examples: `-1.28px` at `16px` is `-0.08em`, below `-0.07`, so it fails.
`-4.32px` at `72px` is `-0.06em`, above `-0.09`, so it passes.

The CJK exemption, from `is_cjk_char` and `is_cjk_text` in the same file. A
character is CJK when its Unicode code point sits in one of these ranges:

| Block | Code point range | Script |
|---|---|---|
| Hangul Jamo | U+1100–U+11FF | Hangul |
| Hiragana and Katakana | U+3040–U+30FF | Japanese kana |
| Hangul compatibility Jamo | U+3130–U+318F | Hangul |
| Katakana phonetic extensions | U+31F0–U+31FF | Japanese kana |
| CJK Unified Ideographs extension A | U+3400–U+4DBF | Han |
| CJK Unified Ideographs | U+4E00–U+9FFF | Han |
| Hangul Jamo extended-A | U+A960–U+A97F | Hangul |
| Hangul syllables and Jamo extended-B | U+AC00–U+D7FF | Hangul |
| CJK compatibility ideographs | U+F900–U+FAFF | Han |
| Halfwidth Katakana | U+FF66–U+FF9F | Japanese kana |
| CJK extensions B and later | U+20000–U+3FFFF | Han |

`is_cjk_text` reads at most the first 256 characters (`SCRIPT_SAMPLE_CHARS`
is 256). It counts `cjk` (characters in the ranges above) and `scripted`
(CJK characters plus every other alphabetic character). The text is CJK only
when `cjk > 0` and `cjk * 2 >= scripted`: the text must be mostly CJK. One
Han character inside a Latin sentence does not exempt the element, and a
`lang` attribute alone does not exempt it either, because the test reads the
text itself.

### Portable algorithm

Inputs: `letterSpacing` (px), `fontSize` (px), `textContent` (string),
`hasDirectText` (boolean), `textLength` (number, UTF-16 units).

1. `hasDirectText` (at least one direct text node, trimmed, longer than 10
   UTF-16 units) is false: pass. `textLength` (the trimmed total text of the
   whole subtree, in UTF-16 units) is 20 or fewer: pass. `fontSize` is 0 or
   less: pass.
2. `letterSpacing` is 0 or more: pass. The check only reads crushed, negative
   tracking.
3. Compute `trackingEm = letterSpacing / fontSize`.
4. The limit is `-0.09` when `fontSize` is 40 or more, else `-0.07`.
5. `trackingEm` is at or above the limit: pass. Below it: continue.
6. `textContent` is mostly Chinese, Japanese, or Korean (CJK) text: pass.
   Otherwise: fail, severity warning.

Step 6 reads the first 256 characters of `textContent` and counts CJK code
points (U+1100–U+11FF, U+3040–U+30FF, U+3130–U+318F, U+31F0–U+31FF,
U+3400–U+4DBF, U+4E00–U+9FFF, U+A960–U+A97F, U+AC00–U+D7FF, U+F900–U+FAFF,
U+FF66–U+FF9F, U+20000–U+3FFFF) against all alphabetic characters. The text
passes as CJK only when there is at least one CJK character and the CJK count
is at least half the alphabetic count.

Fail produces one finding per element. The snippet prints the tracking in em
to two decimal places, the font size in px, and up to 40 UTF-16 units of the
text.

## 5. Result JSON

```json
{
  "check": "extreme-negative-tracking",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "extreme-negative-tracking",
      "severity": "warning",
      "message": "The letter spacing is -0.08em at 16px, past the -0.07em reading limit.",
      "selector": "p",
      "file": null,
      "line": 0,
      "snippet": "letter-spacing: -0.08em at 16px \"Tracking crushed em paragraph copy\"",
      "values": { "trackingEm": -0.08, "fontSizePx": 16, "limitEm": -0.07 },
      "advisory": false
    }
  ],
  "inputs": { "letterSpacingPx": -1.28, "fontSizePx": 16 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: -1.28px at 16px is -0.08em, below -0.07em -->
<p style="letter-spacing: -1.28px; font-size: 16px">Tracking crushed paragraph copy.</p>
```

```html
<!-- should pass: -4.32px at 72px is -0.06em, above the -0.09em display limit -->
<h1 style="letter-spacing: -4.32px; font-size: 72px">Optical tighten display headline</h1>
```

```html
<!-- should pass: CJK text uses negative tracking by convention -->
<p lang="zh" style="letter-spacing: -1.8px; font-size: 18px">赓续长征精神奋进复兴征程</p>
```

Fixture `tests/fixtures/antipatterns/extreme-negative-tracking.html` produces
three findings: `-0.08em at 16px`, `-0.10em at 14px`, and `-0.10em at 48px`.

Verified against: fixture `tests/fixtures/antipatterns/extreme-negative-tracking.html`; golden `tests/oracle/golden/detect-fixture-json-extreme-negative-tracking-html.json` (three findings: -0.08em at 16px, -0.10em at 14px, and -0.10em at 48px).

## 7. Source fidelity

The Rust law is `tracking_is_crushed` in
`crates/core/src/checks/text_rules.rs`. The browser adapter is
`check_quality` in `crates/core/src/browser/quality.rs`. The static adapter
is `check_quality` in `crates/html/src/quality.rs`. The JavaScript path is
`checks.mjs#checkElementQuality`.

The Rust and the JavaScript must stay faithful on the two em limits and the
40px display boundary. There is no `JS-PARITY` note for the threshold. The
code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, the runnable script below uses `playwright`. It reads the
computed `letter-spacing` and `font-size`, divides, and compares against the
limit for the size. The gates match the source: it skips an element with no
direct text node longer than 10 UTF-16 units, with a trimmed total
`textContent` of 20 UTF-16 units or fewer, or with a font size of 0 or less.
It runs the CJK test on the element's total text, which is the same text the
source reads.

```javascript
#!/usr/bin/env node
// Fallback for extreme-negative-tracking. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

function isCjkText(s) {
  const CJK_CHAR = /[ᄀ-ᇿ぀-ヿ㄰-㆏ㇰ-ㇿ㐀-䶿一-鿿ꥠ-꥿가-퟿豈-﫿ｦ-ﾟ\u{20000}-\u{3FFFF}]/u;
  let cjk = 0, scripted = 0, n = 0;
  for (const ch of s) {
    if (n++ >= 256) break;
    if (CJK_CHAR.test(ch)) { cjk += 1; scripted += 1; }
    else if (/\p{L}/u.test(ch)) { scripted += 1; }
  }
  return cjk > 0 && cjk * 2 >= scripted;
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(process.argv[2] || "https://example.com/");
  await page.waitForTimeout(250);

  const items = await page.evaluate(() =>
    Array.from(document.querySelectorAll("body *")).map((el) => {
      const cs = getComputedStyle(el);
      const directNodes = Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .map((n) => n.textContent);
      const total = (el.textContent || "").replace(/\s+/g, " ").trim();
      return {
        tag: el.tagName.toLowerCase(),
        text: total,
        directNodes,
        fontSize: parseFloat(cs.fontSize) || 0,
        letterSpacing: parseFloat(cs.letterSpacing) || 0,
      };
    })
  );

  const DISPLAY_PX = 40.0, EM = -0.07, EM_DISPLAY = -0.09;
  const findings = [];
  for (const it of items) {
    const hasDirectText = it.directNodes.some((t) => t.trim().length > 10);
    const textLen = it.text.length;
    if (!hasDirectText || !(textLen > 20) || !(it.fontSize > 0)) continue;
    if (!(it.letterSpacing < 0)) continue;
    const trackingEm = it.letterSpacing / it.fontSize;
    const limit = it.fontSize >= DISPLAY_PX ? EM_DISPLAY : EM;
    if (!(trackingEm < limit)) continue;
    if (isCjkText(it.text)) continue;
    findings.push({
      check: "extreme-negative-tracking",
      severity: "warning",
      message: `The letter spacing is ${trackingEm.toFixed(2)}em at ${it.fontSize}px, past the ${limit}em reading limit.`,
      selector: it.tag,
      file: null,
      line: 0,
      snippet: `letter-spacing: ${trackingEm.toFixed(2)}em at ${it.fontSize}px "${it.text.slice(0, 40)}"`,
      values: { trackingEm: +trackingEm.toFixed(2), fontSizePx: it.fontSize, limitEm: limit },
      advisory: false,
    });
  }

  console.log(JSON.stringify({
    check: "extreme-negative-tracking",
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

The static engine reads the declared `letter-spacing` and cannot resolve a
value that needs a real layout box. CJK text is exempt only when it is mostly
CJK: the first 256 characters must hold at least one CJK character and the
CJK count must be at least half the alphabetic count. The script is read from
the text itself, so a `lang` attribute alone does not exempt an element, and
one Han character in a Latin sentence does not exempt it either. A value that
is exactly the limit passes, because the test is strict less-than.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[letterSpacing and fontSize]
  B --> C[trackingEm = letterSpacing over fontSize]
  C --> D[limit -0.07em, or -0.09em at 40px and up]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkElementQuality` is not in this
checkout; the Rust port below is the reference implementation.

```rust
// crates/core/src/checks/text_rules.rs:313-331
/// Size at which type is read as display rather than as reading copy.
pub const DISPLAY_FONT_SIZE_PX: f64 = 40.0;
pub const CRUSHED_TRACKING_EM: f64 = -0.07;
pub const CRUSHED_TRACKING_EM_DISPLAY: f64 = -0.09;

pub fn tracking_is_crushed(tracking_em: f64, font_size_px: f64) -> bool {
    let limit = if font_size_px >= DISPLAY_FONT_SIZE_PX {
        CRUSHED_TRACKING_EM_DISPLAY
    } else {
        CRUSHED_TRACKING_EM
    };
    tracking_em < limit
}
```

```rust
// crates/core/src/checks/text_rules.rs:333-372
const SCRIPT_SAMPLE_CHARS: usize = 256;

pub(crate) fn is_cjk_char(c: char) -> bool {
    matches!(
        c as u32,
        0x1100..=0x11FF        // Hangul Jamo
        | 0x3040..=0x30FF      // Hiragana and Katakana
        | 0x3130..=0x318F      // Hangul compatibility Jamo
        | 0x31F0..=0x31FF      // Katakana phonetic extensions
        | 0x3400..=0x4DBF      // CJK unified ideographs extension A
        | 0x4E00..=0x9FFF      // CJK unified ideographs
        | 0xA960..=0xA97F      // Hangul Jamo extended-A
        | 0xAC00..=0xD7FF      // Hangul syllables and Jamo extended-B
        | 0xF900..=0xFAFF      // CJK compatibility ideographs
        | 0xFF66..=0xFF9F      // halfwidth Katakana
        | 0x20000..=0x3FFFF // CJK extensions B and later
    )
}

pub fn is_cjk_text(text: &str) -> bool {
    let mut cjk = 0usize;
    let mut scripted = 0usize;
    for c in text.chars().take(SCRIPT_SAMPLE_CHARS) {
        if is_cjk_char(c) {
            cjk += 1;
            scripted += 1;
        } else if c.is_alphabetic() {
            scripted += 1;
        }
    }
    cjk > 0 && cjk * 2 >= scripted
}
```

```rust
// crates/core/src/browser/quality.rs:3136-3157 (browser adapter)
    // --- Crushed letter spacing ---
    if has_direct_text && text_len > 20 && font_size > 0.0 {
        if let Some(ls) = q.letter_spacing_px {
            if ls < 0.0 {
                let tracking_em = ls / font_size;
                if tracking_is_crushed(tracking_em, font_size) {
                    let text = collapse_ws(js::trim(&dom.text_content(el)));
                    if !is_cjk_text(&text) {
                        findings.push(RuleHit::new(
                            "extreme-negative-tracking",
                            format!(
                                "letter-spacing: {}em at {}px — \"{}\"",
                                to_fixed(tracking_em, 2),
                                number_to_string(font_size),
                                slice_utf16_prefix(&text, 40)
                            ),
                        ));
                    }
                }
            }
        }
    }
```

```rust
// crates/html/src/quality.rs:1152-1174 (static HTML adapter)
    // --- Crushed letter spacing ---
    if q.has_direct_text && text_len > 20 {
        if let (Some(ls), Some(font_size)) = (q.letter_spacing_px, font_size) {
            if ls < 0.0 && font_size > 0.0 {
                let tracking_em = ls / font_size;
                if tracking_is_crushed(tracking_em, font_size) {
                    let text = collapse_ws(js::trim(&el.text_content()));
                    if !is_cjk_text(&text) {
                        findings.push(RuleHit::new(
                            "extreme-negative-tracking",
                            format!(
                                "letter-spacing: {}em at {}px — \"{}\"",
                                to_fixed(tracking_em, 2),
                                number_to_string(font_size),
                                slice_utf16_prefix(&text, 40)
                            ),
                        ));
                    }
                }
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/text_rules.rs`,
`crates/core/src/browser/quality.rs`, `crates/html/src/quality.rs`.
