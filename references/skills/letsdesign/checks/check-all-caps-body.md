---
id: all-caps-body
name: All-caps body text
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/foundation/src/rules/text.rs, crates/core/src/browser/quality.rs
  adapters: crates/html/src/quality.rs
  fixtures: tests/fixtures/antipatterns/all-caps-body.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: all-caps-body

## 1. The law

A long passage in uppercase is hard to read. The category is `quality`. The
severity is `warning`.

A reader knows words by shape, by the ascenders and the descenders. All caps
removes that shape. Uppercase stays for short labels and headings. Only a run
that reads as a sentence counts: 80 characters or more of the element's own
text.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `textTransform` | string | The declared or computed `text-transform`. |
| `ownText` | string | The element's own text, not its subtree. |
| `isHeading` | boolean | The element is a heading. |
| `hasDirectText` | boolean | The element has its own text longer than 10 chars. |

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

Read the computed `textTransform` of each text element. Read the element's
own text, not the text of its children. Trim and collapse the whitespace.
Count the length in UTF-16 (Unicode Transformation Format, 16-bit) units.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read `text-transform` and the
element's direct text. The static engine has no layout, so it reads the
declared transform, not the rendered one.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue. SwiftUI uses `Text(_:).textCase(.uppercase)`.
UIKit uses `NSAttributedString` with an uppercase transform or uppercased
source. Jetpack Compose uses `Text(text.uppercase())` or a
`TextStyle.textTransform`. Android Views use `TextView.setAllCaps`. A source
read can count the run length. A declared transform is not a rendered one.
See `../guidance/mobile-extraction.md`.

## 4. Evaluation

The threshold is 80 characters, from `ALL_CAPS_LONG_RUN` in
`crates/foundation/src/rules/text.rs`.

The algorithm:

1. The element must have direct text longer than 10 characters.
2. `textTransform` must be `uppercase`.
3. The element must not be a heading.
4. The element's own trimmed and collapsed text must be 80 UTF-16 units or
   longer.

Pass: any of steps 1 to 3 is false, or the run is under 80 characters. Fail:
the run is 80 characters or longer.

The run is the element's own text. A bar or a form control whose children
hold several short caps labels is not one long run, however its subtree adds
up.

### Portable algorithm

1. Require the element to have its own text longer than 10 characters.
2. Require the computed `text-transform` to be `uppercase`.
3. Require the element to not be a heading.
4. Read `ownText` as the element's own text, trimmed and with the whitespace
   collapsed. Count its UTF-16 units.
5. Report when `ownText` is `ALL_CAPS_LONG_RUN` (80) units or longer, with
   the message `text-transform: uppercase on {n} chars of body text`.

Tie-break: the run is the element's own text, never the sum of its
children's labels. A short uppercase kicker, button, or eyebrow stays silent.

Pass: any of steps 1 to 3 is false, or the run is under 80 characters. Fail:
the run is 80 characters or longer.

## 5. Result JSON

```json
{
  "check": "all-caps-body",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "all-caps-body",
      "severity": "warning",
      "message": "A 162-character run is set in uppercase and reads as a sentence.",
      "selector": "p.caps",
      "file": null,
      "line": 0,
      "snippet": "text-transform: uppercase on 162 chars of body text",
      "values": { "characters": 162, "threshold": 80 },
      "advisory": false
    }
  ],
  "inputs": { "textTransform": "uppercase", "characters": 162 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: a full paragraph set in capitals -->
<p style="text-transform: uppercase">
  Every plan includes unlimited seats, priority support and a full audit trail,
  so your team never waits on a procurement cycle to get started.
</p>
```

```html
<!-- should pass: a short uppercase kicker is a label, not a sentence -->
<p style="text-transform: uppercase; letter-spacing: 0.2em">On-Prem Data Residency</p>
```

```html
<!-- should pass: a short uppercase button label -->
<a href="/blog/scaling" style="text-transform: uppercase">How Teams Scale Sales</a>
```

Fixture `tests/fixtures/antipatterns/all-caps-body.html` produces three
findings: 162 characters, 140 characters, and 159 characters.

Verified against: fixture `tests/fixtures/antipatterns/all-caps-body.html`; golden `tests/oracle/golden/detect-fixture-json-all-caps-body-html.json` (three findings: 162, 140, and 159 characters).

## 7. Source fidelity

The threshold is `ALL_CAPS_LONG_RUN` in
`crates/foundation/src/rules/text.rs`. The browser law is `check_quality` in
`crates/core/src/browser/quality.rs`. The static law is `check_quality` in
`crates/html/src/quality.rs`. The JavaScript path is
`checks.mjs#checkElementQuality` and the static `detect-html.mjs`.

The static engine counts the direct text the same way. There is no
`JS-PARITY` note for the threshold. The code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, this Node script uses `playwright` to read the computed
`text-transform` and the direct text length. It is a length test only, so
author intent behind a capitalized run is not read.

```javascript
// all-caps-body-fallback.mjs — run: node all-caps-body-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered transform
// and the direct text length. It cannot read intent behind a caps run.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  for (const el of document.querySelectorAll("body *")) {
    const cs = getComputedStyle(el);
    if (cs.textTransform !== "uppercase") continue;
    if (el.closest("h1,h2,h3,h4,h5,h6")) continue;
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (own.trim().length <= 10) continue;
    const len = own.replace(/\s+/g, " ").trim().length;
    if (len < 80) continue;
    out.push({
      check: "all-caps-body",
      severity: "warning",
      message: `A ${len}-character run is set in uppercase and reads as a sentence.`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: `text-transform: uppercase on ${len} chars of body text`,
      values: { characters: len, threshold: 80 },
      advisory: false,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "all-caps-body", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

The check counts only the element's own text, so a long caps passage split
across several spans inside one block does not report, unless one span holds
80 or more characters. A heading is exempt, because uppercase headings are a
convention. The check cannot read that a run is a legal disclaimer, so a long
caps disclaimer reports.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[textTransform and own text]
  B --> C[uppercase and not a heading]
  C --> D[own text at least 80 chars]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The threshold

```rust
// crates/foundation/src/rules/text.rs:215
pub const ALL_CAPS_LONG_RUN: usize = 80;
```

### Browser engine

```rust
// crates/core/src/browser/quality.rs:3074-3082
    if has_direct_text && st("textTransform") == "uppercase" && !is_heading {
        let own_len = utf16_len(js::trim(&collapse_ws(&direct_text(dom, el))));
        if own_len >= ALL_CAPS_LONG_RUN {
            findings.push(RuleHit::new(
                "all-caps-body",
                format!("text-transform: uppercase on {} chars of body text", own_len),
            ));
        }
    }
```

### Static HTML adapter

```rust
// crates/html/src/quality.rs:1096-1104
    if q.has_direct_text && sv_opt(style, "textTransform") == Some("uppercase") && !is_heading {
        let own_len = utf16_len(js::trim(&collapse_ws(&el.direct_text())));
        if own_len >= ALL_CAPS_LONG_RUN {
            findings.push(RuleHit::new(
                "all-caps-body",
                format!("text-transform: uppercase on {} chars of body text", own_len),
            ));
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/foundation/src/rules/text.rs`,
`crates/core/src/browser/quality.rs`, `crates/html/src/quality.rs`.
