---
id: aphoristic-cadence
name: Aphoristic-cadence copy
category: slop
severity: warning
engines: [regex, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/regex_matchers.rs
  adapters: crates/detect/src/regex_matchers.rs
  fixtures: none
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Aphoristic-cadence copy

## 1. The law

Copy must not land section after section on a short rebuttal sentence or a
manufactured-contrast aphorism. The check fires on three or more aphoristic
constructions: a sentence of the shape "Not a X. Y." or "X. No Y." / "X. Just
Y." Category: slop. Severity: warning. This matters because the pattern reads
as a generated cadence, not a voice. The source says once is fine; the
repetition is the tell.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| body text | string | The body copy with tags stripped. |
| count | number | The total matches across the two patterns. |

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body. `analyze_aphoristic_cadence`
in `crates/detect/src/regex_matchers.rs` strips the HTML with
`strip_html_to_text`, then runs both patterns over the text and sums the
matches. Use `scraper` or `html5ever` to strip tags if you reimplement it.

### 3.2 Live browser

The browser runs the same text-content analyzer over the rendered body text.
The id is in `TEXT_CONTENT_ANALYZER_IDS` in
`crates/detect/src/regex_matchers.rs`, which names `aphoristic-cadence`. Read
`document.body.innerText`, or `textContent` when `innerText` is empty.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`, strip the tags, and run both
patterns. Limit: no rendered text, so text inserted by script is not read.

### 3.4 Mobile, Kotlin, or Swift file

The rule applies to copy on every surface. Read the user-facing strings.

- Swift / SwiftUI: the `String` literals in views and `Localizable.strings`.
- Kotlin / Jetpack Compose: the `stringResource` values and the
  `strings.xml` entries.
- React Native: the `Text` component strings.
- Flutter: the `Text` widget strings and the `.arb` files.

A source read can count the constructions in the declared copy. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The two patterns are `NOT_A_RE` and `SHORT_REBUTTAL_RE` in
`crates/detect/src/regex_matchers.rs`:

1. `NOT_A_RE`: a word boundary, then `Not a` or `Not an`, then a lowercase
   word and 1 to 40 characters that are not `.`, `!`, or `?`, then a
   sentence end, whitespace, a capital letter, 1 to 60 characters, and a
   sentence end. This is the manufactured contrast "Not a feature. A
   platform."
2. `SHORT_REBUTTAL_RE`: a word boundary, a capital letter, 4 to 80
   characters that are not `.`, `!`, or `?`, a sentence end, whitespace,
   `No` or `Just`, whitespace, a lowercase word and 2 to 60 characters, and a
   sentence end. This is "X. No Y." or "X. Just Y."

The algorithm sums the matches of both patterns. The first match, trimmed to
80 characters, becomes the sample.

- Pass: fewer than 3 matches.
- Fail: at least 3 matches. Severity: warning. One finding per page with the
  total count.

### Portable algorithm

Inputs: `body text` (string), `count` (number).

1. Strip the HyperText Markup Language (HTML) tags from the body text.
   Remove the contents of `script` and `style` elements.
2. Match pattern A over the text: a word boundary, `Not a` or `Not an`, one
   space, a lowercase word, then 1 to 40 characters that are none of `.`, `!`,
   or `?`, a sentence end (`.`, `!`, or `?`), one or more spaces, a capital
   letter, 1 to 60 characters that are none of `.`, `!`, or `?`, and a
   sentence end.
3. Match pattern B over the text: a word boundary, a capital letter, 4 to 80
   characters that are none of `.`, `!`, or `?`, a sentence end, one or more
   spaces, `No` or `Just`, one space, a lowercase word, then 2 to 60
   characters that are none of `.`, `!`, or `?`, and a sentence end.
4. `count` is the number of matches of pattern A plus the number of matches of
   pattern B. A match is per sentence pair; each pattern may match many times.
5. The first match overall, in scan order, trimmed, cut to 80 UTF-16 units, is
   `firstSample`.
6. `count` is less than 3: pass. `count` is 3 or more: fail, severity warning,
   one finding with `count` and `firstSample`.

Tie-break: pattern A is scanned first. Its first match supplies the sample
when both patterns match.

## 5. Result JSON

```json
{
  "check": "aphoristic-cadence",
  "surface": "server",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "aphoristic-cadence",
      "severity": "warning",
      "message": "Copy repeats a short rebuttal or contrast aphorism.",
      "selector": null,
      "file": "index.html",
      "line": 0,
      "snippet": "4 aphoristic constructions: \"Not a feature. A platform.\"",
      "values": { "count": 4, "firstSample": "Not a feature. A platform." },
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
<p>Not a feature. A platform. Not a tool. A system. Not a step. A leap.</p>
```

```html
<p>Ship weekly. No ceremony. Review daily. Just the work.</p>
```

Should pass.

```html
<p>The app syncs files between two machines. A change on one shows on the other.</p>
```

There is no fixture for this rule. The source has no golden case for it.

Verified against: no antipattern fixture and no detect golden; the rule is read from `analyze_aphoristic_cadence` and the analyzer list in `crates/detect/src/regex_matchers.rs`.

## 7. Source fidelity

Rust logic: `analyze_aphoristic_cadence`, `NOT_A_RE`, and `SHORT_REBUTTAL_RE`
in `crates/detect/src/regex_matchers.rs`. The analyzer runs in order in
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
// Fallback for aphoristic-cadence. Node.js, no external libraries.
// Reads HTML on stdin and prints the CheckResult JSON.
const fs = require("fs");

const NOT_A_RE = /\bNot an? [a-z][^.!?]{1,40}[.!]\s+[A-Z][^.!?]{1,60}[.!]/g;
const SHORT_REBUTTAL_RE = /\b[A-Z][^.!?]{4,80}[.!]\s+(No|Just)\s+[a-z][^.!?]{2,60}[.!]/g;

function stripHtml(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, " ")
    .replace(/<style[\s\S]*?<\/style>/gi, " ")
    .replace(/<[^>]+>/g, " ");
}

const text = stripHtml(fs.readFileSync(0, "utf8"));

let count = 0;
let firstSample = "";
const record = (m) => {
  count += 1;
  if (firstSample === "") {
    firstSample = m[0].trim().slice(0, 80);
  }
};
for (const m of text.matchAll(NOT_A_RE)) record(m);
for (const m of text.matchAll(SHORT_REBUTTAL_RE)) record(m);

const findings = count < 3 ? [] : [{
  check: "aphoristic-cadence",
  severity: "warning",
  message: "Copy repeats a short rebuttal or contrast aphorism.",
  selector: null,
  file: "stdin",
  line: 0,
  snippet: `${count} aphoristic constructions: "${firstSample}"`,
  values: { count, firstSample },
  advisory: false,
}];
console.log(JSON.stringify({
  check: "aphoristic-cadence",
  surface: "server",
  target: "stdin",
  status: count < 3 ? "pass" : "fail",
  severity: "warning",
  findings,
  inputs: {},
  evidence: {},
  notes: [],
}, null, 2));
```

## 9. Limits

- The patterns require sentence punctuation. A copy that uses line breaks
  instead of periods does not match.
- One or two aphorisms pass. Only the repetition fires.
- The match is on sentence shape, not on whether the contrast is true.
- The patterns read English sentence endings. Copy in another language does
  not match.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/detect/src/regex_matchers.rs:2963-2970
re!(
    NOT_A_RE,
    format!("{B}Not an? [a-z][^.!?]{{1,40}}[.!]{WS}+[A-Z][^.!?]{{1,60}}[.!]")
);
re!(
    SHORT_REBUTTAL_RE,
    format!("{B}[A-Z][^.!?]{{4,80}}[.!]{WS}+(No|Just){WS}+[a-z][^.!?]{{2,60}}[.!]")
);
```

```rust
// crates/detect/src/regex_matchers.rs:2972-2997
fn analyze_aphoristic_cadence(content: &str, file_path: &str) -> Vec<Finding> {
    let text = strip_html_to_text(content);
    let mut count = 0usize;
    let mut first_sample = String::new();
    for m in NOT_A_RE.find_iter(&text) {
        count += 1;
        if first_sample.is_empty() {
            first_sample = slice_utf16_start(js::trim(m.as_str()), 80);
        }
    }
    for m in SHORT_REBUTTAL_RE.find_iter(&text) {
        count += 1;
        if first_sample.is_empty() {
            first_sample = slice_utf16_start(js::trim(m.as_str()), 80);
        }
    }
    if count < 3 {
        return vec![];
    }
    vec![finding(
        "aphoristic-cadence",
        file_path,
        &format!("{count} aphoristic constructions: \"{first_sample}\""),
        0.0,
    )]
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/regex_matchers.rs`.
