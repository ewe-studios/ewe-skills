---
id: wide-tracking
name: Wide letter spacing on body text
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs, crates/html/src/quality.rs
  adapters: crates/core/src/browser/painted.rs, crates/core/src/checks/measures.rs
  fixtures: tests/fixtures/antipatterns/wide-tracking.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: wide-tracking

## 1. The law

Letter spacing above 0.05em on body text disrupts the natural character
groupings and slows reading. The category is `quality`. The severity is
`warning`.

Reserve wide tracking for short uppercase labels only. The em value is the
`letter-spacing` in pixels divided by the `font-size` in pixels.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `letterSpacing` | number, px | The computed or declared `letter-spacing`. |
| `fontSize` | number, px | The computed or declared `font-size`. |
| `textTransform` | string | Uppercase labels are exempt. |
| `textContent` | string | The text. Chinese, Japanese, Korean (CJK) text is exempt. |
| `hasDirectText` | boolean | The element has its own text longer than 10 chars. |
| `textLength` | number | The UTF-16 (Unicode Transformation Format, 16-bit) length of the trimmed text. Must be over 20. |

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

Read the computed `letterSpacing` and `fontSize` of each text element. The
browser resolves `letter-spacing` to pixels, so the em value is exact. Skip
an element whose total text is 20 characters or fewer, or that has no direct
text longer than 10 characters.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Resolve `letter-spacing` to pixels
against the `font-size` with `resolve_length_px`. The static engine reads the
declared value, not the rendered one.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue. The 0.05em threshold is unitless, so it
transfers. SwiftUI uses `.tracking(_:)`. UIKit uses
`NSAttributedString.Key.kern`. Jetpack Compose uses
`TextStyle.letterSpacing` with an `em` value. Android Views use
`TextView.setLetterSpacing`. A declared tracking is not a rendered one. See
`../guidance/mobile-extraction.md`.

## 4. Evaluation

The threshold is 0.05em. The algorithm:

1. The element must have direct text longer than 10 characters.
2. The total text must be longer than 20 characters.
3. The letter spacing must be positive.
4. Compute `trackingEm = letterSpacing / fontSize`.
5. The tracking is wide when `trackingEm > 0.05`.

Stand-downs:

- A caps label. That is `text-transform: uppercase`, or capitals typed into
  the markup where every letter is a capital and the run is under 80
  characters, or a run at 40 characters or fewer that reads as capitals.
  `text-transform: lowercase` removes the exemption, because it renders no
  capitals.
- A control label: a link or button label on one short line.
- CJK text, which uses open tracking by convention.

Pass: the tracking is at or below 0.05em, or a stand-down applies. Fail: the
tracking is above 0.05em and no stand-down applies.

### Portable algorithm

1. Require the element to have its own text longer than 10 characters and a
   total text longer than 20 characters.
2. Require the letter spacing to be positive and the font size to be above 0.
3. Compute `trackingEm = letterSpacing / fontSize`. The tracking is wide when
   `trackingEm > 0.05`.
4. Stand down for a caps label: `text-transform: uppercase`, or capitals
   typed into the markup where every letter is a capital and the run is
   under `ALL_CAPS_LONG_RUN` (80) characters, or (static engine) a run at
   `TRACKED_LABEL_MAX_CHARS` (40) or fewer that reads as capitals.
   `text-transform: lowercase` removes the exemption.
5. Stand down for a control label: an ancestor that matches `a[href],
   button, [role="button"], [role="link"], [role="tab"]`, on one short line.
6. Stand down for CJK text, which uses open tracking by convention. The
   script is read from the element's own text; text with no letters of its
   own is read whole.
7. Report `letter-spacing: {trackingEm}em on body text` when the tracking is
   wide and no stand-down applies.

## 5. Result JSON

```json
{
  "check": "wide-tracking",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "wide-tracking",
      "severity": "warning",
      "message": "Body text is set at 0.15em, above the 0.05em limit.",
      "selector": "p.body",
      "file": null,
      "line": 0,
      "snippet": "letter-spacing: 0.15em on body text",
      "values": { "trackingEm": 0.15, "thresholdEm": 0.05 },
      "advisory": false
    }
  ],
  "inputs": { "letterSpacingPx": 2.4, "fontSizePx": 16 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: 0.15em on a lowercase paragraph -->
<p style="letter-spacing: 0.15em; font-size: 16px">
  Letter spacing this wide holds every character at arm's length.
</p>
```

```html
<!-- should pass: 0.18em on an uppercase eyebrow is the standard treatment -->
<span style="letter-spacing: 0.18em; text-transform: uppercase">Fall 2026 technology preview</span>
```

```html
<!-- should pass: a hair of positive tracking under the limit -->
<p style="letter-spacing: 0.01em; font-size: 16px">A hair of positive tracking keeps a face from crowding itself.</p>
```

Fixture `tests/fixtures/antipatterns/wide-tracking.html` produces three
wide-tracking findings: `0.15em`, `0.12em`, and `0.18em`. The same fixture
also produces one all-caps-body finding for a long uppercase run.

Verified against: fixture `tests/fixtures/antipatterns/wide-tracking.html`; golden `tests/oracle/golden/detect-fixture-json-wide-tracking-html.json` (three wide-tracking findings and one all-caps-body finding).

## 7. Source fidelity

The browser law is `check_quality` in `crates/core/src/browser/quality.rs`.
The static law is `check_quality` in `crates/html/src/quality.rs`. The label
length constant `TRACKED_LABEL_MAX_CHARS = 40` sits in
`crates/core/src/checks/measures.rs`. The JavaScript path is
`checks.mjs#checkElementQuality` and the static `detect-html.mjs`.

The static engine counts a CJK label with a Latin acronym as one line,
because it has no layout. This is a known static-engine limit, not a parity
break. The code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, this Node script uses `playwright` to read the computed
`letter-spacing` and `font-size`, divides, and applies the stand-downs. It
uses a coarse script test, so it may over-report CJK.

```javascript
// wide-tracking-fallback.mjs — run: node wide-tracking-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered em value. It
// uses a coarse script test, so it may over-report CJK.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const CONTROL = "a[href], button, [role=button], [role=link], [role=tab]";
  const cjk = (s) => /[⺀-鿿぀-ヿ가-힯]/.test(s);
  for (const el of document.querySelectorAll("body *")) {
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (own.trim().length <= 10) continue;
    if (el.textContent.trim().length <= 20) continue;
    const cs = getComputedStyle(el);
    const size = parseFloat(cs.fontSize) || 0;
    const ls = parseFloat(cs.letterSpacing);
    if (!(ls > 0 && size > 0)) continue;
    const em = ls / size;
    if (!(em > 0.05)) continue;
    if (cs.textTransform === "uppercase") continue;
    if (cs.textTransform !== "lowercase" && /^[^a-z]*$/.test(own.trim()) && own.trim().length < 80) continue;
    if (el.closest(CONTROL)) continue;
    if (cjk(el.textContent)) continue;
    out.push({
      check: "wide-tracking",
      severity: "warning",
      message: `Body text is set at ${em.toFixed(2)}em, above the 0.05em limit.`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: `letter-spacing: ${em.toFixed(2)}em on body text`,
      values: { trackingEm: Number(em.toFixed(2)), thresholdEm: 0.05 },
      advisory: false,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "wide-tracking", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

The static engine cannot resolve a value that needs a real layout box. A
mixed-case label at 40 characters or fewer still reports, because the caps
exemption needs every letter to be a capital. A capital label past 80
characters does not get the typed-caps exemption, and its length then falls
to all-caps-body.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[letterSpacing and fontSize]
  B --> C[trackingEm above 0.05]
  C --> D[not a caps or control label, not CJK]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The control-label selector

```rust
// crates/core/src/browser/quality.rs:1822
const TRACKED_CONTROL_LABEL: &str = "a[href], button, [role=\"button\"], [role=\"link\"], [role=\"tab\"]";
```

### Browser engine

`typed_caps_text` and `typed_caps_label` read capitals typed into the
markup; `short_one_line_label` bounds the control label to one line.

```rust
// crates/core/src/browser/quality.rs:3085-3134
    if has_direct_text && text_len > 20 {
        if let Some(ls) = q.letter_spacing_px {
            if ls > 0.0 && font_size > 0.0 {
                let tracking_em = ls / font_size;
                if tracking_em > 0.05 {
                    let control_label = closest_or_none(dom, el, TRACKED_CONTROL_LABEL).is_some()
                        && short_one_line_label(dom, el, q.line_height_px);
                    let lowered = st("textTransform") == "lowercase";
                    let caps_label = st("textTransform") == "uppercase"
                        || (!lowered
                            && (typed_caps_text(dom, el) || typed_caps_label(dom, el, q.line_height_px, false)));
                    let cjk = {
                        let own = collapse_ws(js::trim(&direct_text(dom, el)));
                        if own.chars().any(char::is_alphabetic) {
                            is_cjk_text(&own)
                        } else {
                            is_cjk_text(&collapse_ws(js::trim(&dom.text_content(el))))
                        }
                    };
                    if !caps_label && !control_label && !cjk {
                        findings.push(RuleHit::new(
                            "wide-tracking",
                            format!("letter-spacing: {}em on body text", to_fixed(tracking_em, 2)),
                        ));
                    }
                }
            }
        }
    }
```

### Static HTML adapter

```rust
// crates/html/src/quality.rs:1107-1150
    if q.has_direct_text && text_len > 20 {
        if let (Some(ls), Some(font_size)) = (q.letter_spacing_px, font_size) {
            if ls > 0.0 && font_size > 0.0 {
                let tracking_em = ls / font_size;
                if tracking_em > 0.05 {
                    let own = collapse_ws(js::trim(&el.text_content()));
                    let every_letter_caps = utf16_len(&own) < ALL_CAPS_LONG_RUN
                        && is_capitalized_run(&own)
                        && own.chars().filter(|c| c.is_alphabetic()).all(|c| c.is_uppercase());
                    let lowered = sv_opt(style, "textTransform") == Some("lowercase");
                    let caps_label = sv_opt(style, "textTransform") == Some("uppercase")
                        || (!lowered
                            && (every_letter_caps
                                || (text_len <= TRACKED_LABEL_MAX_CHARS && is_capitalized_run(&own))));
                    let cjk = {
                        let direct = collapse_ws(js::trim(&el.direct_text()));
                        let sample = if direct.chars().any(char::is_alphabetic) { &direct } else { &own };
                        impeccable_core::checks::text_rules::is_cjk_text(sample)
                    };
                    if !caps_label && !cjk {
                        findings.push(RuleHit::new(
                            "wide-tracking",
                            format!(
                                "letter-spacing: {}em on body text",
                                to_fixed(tracking_em, 2)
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
Source files: `crates/core/src/browser/quality.rs`,
`crates/html/src/quality.rs`, `crates/core/src/checks/measures.rs`.
