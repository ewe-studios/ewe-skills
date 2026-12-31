---
id: marketing-buzzword
name: Marketing buzzword
category: slop
severity: warning
engines: [regex, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/regex_matchers.rs
  adapters: crates/detect/src/regex_matchers.rs
  fixtures: tests/fixtures/antipatterns/icon-tile-stack.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Marketing buzzword

## 1. The law

Copy must not use a generic marketing buzzword phrase. The check flags body
text that contains any phrase from a fixed, closed list, matched
case-insensitively. Category: slop. Severity: warning. This matters because
generic phrases such as "streamline" or "empower" are a known generated-copy
tell. The source says to pick a specific verb and a noun that say what the
product literally does.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| body text | string | The body copy with tags stripped, lowercased for the match. |
| text length | number | The UTF-16 length, for the sample window. |

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body. `analyze_marketing_buzzword`
in `crates/detect/src/regex_matchers.rs` strips the HTML with
`strip_html_to_text`, lowercases it, and searches for each phrase. Use
`scraper` or `html5ever` to strip tags if you reimplement it.

### 3.2 Live browser

The browser runs the same text-content analyzer over the rendered body text.
The text-content analyzer ids are in `TEXT_CONTENT_ANALYZER_IDS` in
`crates/detect/src/regex_matchers.rs`, which names `marketing-buzzword`. Read
`document.body.innerText`, or `textContent` when `innerText` is empty.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`, strip the tags, and run the
same list. Limit: no rendered text, so text inserted by script is not read.

### 3.4 Mobile, Kotlin, or Swift file

The rule applies to copy on every surface. Read the user-facing strings.

- Swift / SwiftUI: the `String` literals in views and `Localizable.strings`.
- Kotlin / Jetpack Compose: the `stringResource` values and the
  `strings.xml` entries.
- React Native: the `Text` component strings.
- Flutter: the `Text` widget strings and the `.arb` files.

A source read can match the phrases in the declared copy. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The phrase list is `BUZZWORDS` in `crates/detect/src/regex_matchers.rs`.
Copy the list exactly:

```text
streamline your
empower your
supercharge your
unleash your
unleash the power
leverage the power
built for the modern
trusted by leading
trusted by the world
best-in-class
industry-leading
world-class
enterprise-grade
next-generation
cutting-edge
transform your business
revolutionize
game-changer
game changing
mission-critical
best of breed
future-proof
future proof
seamless experience
seamlessly integrate
drive engagement
drive growth
drive results
harness the power
```

The algorithm:

1. Lowercase the stripped text.
2. Count every occurrence of every phrase. A phrase may match more than once.
3. When the count is 0, pass.
4. When the count is at least 1, report one finding with the total count and
   the first sample. The sample is the first matched phrase with up to 12
   characters before and after it, trimmed.

- Pass: no phrase appears.
- Fail: at least one phrase appears. Severity: warning. One finding per page,
  not one per phrase.

### Portable algorithm

Inputs: `body text` (string), `text length` (number, UTF-16 units).

1. Strip the HyperText Markup Language (HTML) tags from the body text.
   Remove the contents of `script` and `style` elements. Collapse each run of
   white space to one space and trim the ends.
2. Lowercase the whole stripped text with the full Unicode case fold. Keep the
   original stripped text for the sample in step 5.
3. Take the closed phrase list in section 4. Its order is fixed.
4. For each phrase, in list order, find every occurrence in the lowercased
   text. Advance past each match, so a phrase that overlaps itself does not
   count twice. Every occurrence, of every phrase, adds 1 to `count`.
5. The first phrase in list order that matches supplies the sample. Take that
   phrase in the original stripped text, extend 12 UTF-16 units before it and
   12 after it, clamp to the text ends, and trim the ends. That is
   `firstSample`.
6. `count` is 0: pass. `count` is 1 or more: fail, severity warning, one
   finding for the whole page with `count` and `firstSample`.

Tie-break: the sample always comes from the earliest list phrase that matched,
not the phrase that matched first in the text.

## 5. Result JSON

```json
{
  "check": "marketing-buzzword",
  "surface": "server",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "marketing-buzzword",
      "severity": "warning",
      "message": "Copy uses a generic marketing buzzword phrase.",
      "selector": null,
      "file": "index.html",
      "line": 0,
      "snippet": "2 buzzword phrases: \"seamless experience\"",
      "values": { "count": 2, "firstSample": "seamless experience" },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag.

```html
<h1>A seamless experience for every team</h1>
<p>Our platform empowers your team to drive growth.</p>
```

Should pass.

```html
<h1>Share a file with one link</h1>
<p>The app keeps a copy on your machine and syncs the changes.</p>
```

Fixture: `tests/fixtures/antipatterns/icon-tile-stack.html`. The golden file
`detect-fixture-json-icon-tile-stack-html.json` reports one marketing-buzzword
finding, `1 buzzword phrase: "ure Storage Enterprise-grade security fo"`.
The matched word is `Enterprise-grade` in "Enterprise-grade security for your
peace of mind." The snippet window starts in the middle of the word `Secure`.

Verified against: fixture `tests/fixtures/antipatterns/icon-tile-stack.html`; golden `tests/oracle/golden/detect-fixture-json-icon-tile-stack-html.json` (one marketing-buzzword finding, `1 buzzword phrase: "ure Storage Enterprise-grade security fo"`).

## 7. Source fidelity

Rust logic: `analyze_marketing_buzzword` and the `BUZZWORDS` constant in
`crates/detect/src/regex_matchers.rs`. The analyzer runs in order in
`REGEX_ANALYZERS`, and its id is in `TEXT_CONTENT_ANALYZER_IDS` and
`analyzer_rule_id`. The source says the Rust and JavaScript (JS)
implementations must stay faithful. No known difference is marked for this
rule. The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file, or the browser engine on a
live page. When there is no runner, the smallest runnable script is below. It
uses Node.js, needs no library, applies the portable algorithm, and prints the
`CheckResult` as JavaScript Object Notation (JSON). Its tag strip is a plain
regular expression, so it cannot remove script and style text as exactly as
`html5ever` does, and it reads no rendered text.

```javascript
#!/usr/bin/env node
// Fallback for marketing-buzzword. Node.js, no external libraries.
// Reads HTML on stdin and prints the CheckResult JSON.
const fs = require("fs");

const BUZZWORDS = [
  "streamline your", "empower your", "supercharge your", "unleash your",
  "unleash the power", "leverage the power", "built for the modern",
  "trusted by leading", "trusted by the world", "best-in-class",
  "industry-leading", "world-class", "enterprise-grade", "next-generation",
  "cutting-edge", "transform your business", "revolutionize", "game-changer",
  "game changing", "mission-critical", "best of breed", "future-proof",
  "future proof", "seamless experience", "seamlessly integrate",
  "drive engagement", "drive growth", "drive results", "harness the power",
];

function stripHtml(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, " ")
    .replace(/<style[\s\S]*?<\/style>/gi, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

const text = stripHtml(fs.readFileSync(0, "utf8"));
const lower = text.toLowerCase();
const textLen = lower.length;

let count = 0;
let firstSample = "";
for (const phrase of BUZZWORDS) {
  let from = 0;
  for (;;) {
    const rel = lower.indexOf(phrase, from);
    if (rel === -1) break;
    count += 1;
    if (firstSample === "") {
      const start = Math.max(0, rel - 12);
      const end = Math.min(rel + phrase.length + 12, textLen);
      firstSample = text.slice(start, end).trim();
    }
    from = rel + phrase.length;
  }
}

const findings = count === 0 ? [] : [{
  check: "marketing-buzzword",
  severity: "warning",
  message: "Copy uses a generic marketing buzzword phrase.",
  selector: null,
  file: "stdin",
  line: 0,
  snippet: `${count} buzzword phrase${count === 1 ? "" : "s"}: "${firstSample}"`,
  values: { count, firstSample },
  advisory: false,
}];
console.log(JSON.stringify({
  check: "marketing-buzzword",
  surface: "server",
  target: "stdin",
  status: count === 0 ? "pass" : "fail",
  severity: "warning",
  findings,
  inputs: {},
  evidence: {},
  notes: [],
}, null, 2));
```

## 9. Limits

- The list is closed. A buzzword outside the list does not fire.
- The match is a plain substring. "trusted by leading" also matches "trusted
  by leading analysts", which is the intent.
- A phrase inside code, an attribute value, or a script is stripped only
  after tag removal; script and style text is removed by `strip_html_to_text`.
- The check reads words, not whether the claim is true.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/detect/src/regex_matchers.rs:2893-2923
const BUZZWORDS: &[&str] = &[
    "streamline your",
    "empower your",
    "supercharge your",
    "unleash your",
    "unleash the power",
    "leverage the power",
    "built for the modern",
    "trusted by leading",
    "trusted by the world",
    "best-in-class",
    "industry-leading",
    "world-class",
    "enterprise-grade",
    "next-generation",
    "cutting-edge",
    "transform your business",
    "revolutionize",
    "game-changer",
    "game changing",
    "mission-critical",
    "best of breed",
    "future-proof",
    "future proof",
    "seamless experience",
    "seamlessly integrate",
    "drive engagement",
    "drive growth",
    "drive results",
    "harness the power",
];
```

```rust
// crates/detect/src/regex_matchers.rs:2925-2961
fn analyze_marketing_buzzword(content: &str, file_path: &str) -> Vec<Finding> {
    let text = strip_html_to_text(content);
    let lower = js::to_lower_case(&text);
    let text_len = utf16_length(&text);
    let mut count = 0usize;
    let mut first_sample = String::new();
    for phrase in BUZZWORDS {
        let mut from = 0usize; // UTF-16 index into `lower`
        loop {
            let from_b = advance_utf16(&lower, 0, from);
            let Some(rel) = lower[from_b..].find(phrase) else {
                break;
            };
            let idx = utf16_index(&lower, from_b + rel);
            count += 1;
            if first_sample.is_empty() {
                let plen = utf16_length(phrase);
                let start = idx.saturating_sub(12);
                let end = (idx + plen + 12).min(text_len);
                first_sample = js::trim(&utf16_slice(&text, start, end)).to_string();
            }
            from = idx + utf16_length(phrase);
        }
    }
    if count == 0 {
        return vec![];
    }
    vec![finding(
        "marketing-buzzword",
        file_path,
        &format!(
            "{count} buzzword phrase{}: \"{first_sample}\"",
            if count == 1 { "" } else { "s" }
        ),
        0.0,
    )]
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/regex_matchers.rs`.
