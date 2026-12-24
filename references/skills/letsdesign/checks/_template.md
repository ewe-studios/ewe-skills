---
id: check-id
name: Check name
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/<rule-id>.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: <name>

## 1. The law

State the falsifiable claim in one sentence. Say what the check catches and why
it matters. Name the category (`slop` or `quality`) and the severity (`error`,
`warning`, or `advisory`).

## 2. Inputs

List every value the check needs. Example:

| Input | Type | Meaning |
|---|---|---|
| `borderWidths` | four numbers, px | The top, right, bottom, and left border widths. |
| `borderColors` | four colors | The border color on each side. |
| `tagName` | string | The element tag. |
| `radius` | number, px | The border radius. |

If the check needs a value the surface cannot supply, say so here. Do not
assume a value.

## 3. Extraction

### 3.1 Live server

How to get the inputs from an HTTP response and its linked CSS. Name the
parser or library. Do not copy a full HTML parser; state which library to use
and what to read.

### 3.2 Live browser

How to get the inputs from the DOM and computed style. Name the property names
and the browser Application Programming Interface (API). If the in-page probe
supplies a fact, name the probe method and the snapshot field.

### 3.3 HTML or SVG file

How to get the inputs from a parsed file and an author cascade. Name the
library (`html5ever`, `scraper`, `cssparser`, `selectors`). State the
limitations: no layout, no media evaluation, no real interaction state.

### 3.4 Mobile, Kotlin, or Swift file

How to get the inputs from source. Cover iOS/SwiftUI/UIKit, Android/Compose/
Views, React Native, and Flutter where they apply. Name the platform rule
(Human Interface Guidelines or Material 3), the source API, and the limit: a
source read cannot prove a rendered size or a pixel. If the check does not
apply to a platform, say so and why.

## 4. Evaluation

State the exact threshold or algorithm. Include the pass condition, the fail
condition, and the advisory condition. If the source has a measured corpus or
a constant, name it and its value. Do not change a threshold without a source.

### Portable algorithm

Give the check as numbered, language-neutral steps. A reader who has never
opened Impeccable must be able to implement this in their own runner. State
each formula, comparison, and tie-break. Use names for the inputs, not Rust
function names. The embedded code in section 10 is the reference
implementation, not the only specification.

## 5. Result JSON

Return the common `CheckResult` from `checks/README.md`. Add the check-specific
values under `findings[].values`:

```json
{
  "check": "<id>",
  "surface": "browser",
  "target": "<target>",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "<id>",
      "severity": "warning",
      "message": "<one sentence>",
      "selector": "<css selector or null>",
      "file": "<path or null>",
      "line": 0,
      "snippet": "<source text or null>",
      "values": {},
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Include one should-flag example and one should-pass example. Use a short,
byte-exact snippet. Give the fixture path and the expected finding count. If
the source has a golden case, name it.

```html
<!-- should flag: <what to look at> -->
```

```html
<!-- should pass: <what to look at> -->
```

## 7. Source fidelity

Name the Rust function and the JavaScript or adapter path. If the source says
the Rust and JavaScript must stay faithful, say how the two compare. Mark an
odd behavior with `JS-PARITY` if the source does. Do not invent behavior the
source does not have.

## 8. Runner and fallback

What the runner must return for this check. If there is no runner, give a
small runnable script in JavaScript or Python for the primary surface. The
script must get the inputs, apply the portable algorithm, and print the
`CheckResult`. Name the library it uses and what it cannot prove. A list of
library names is not a fallback.

## 9. Limits

State the cases the check cannot decide, the inputs it cannot get, and the
false positives the source documents. Mark any open question.

## 10. Embedded source

Embed the code that makes this check run. Quote the exact Rust or JavaScript
function, with its file path and line range. Trim only unrelated branches and
comments. Do not quote the HTML parser, the DOM traversal framework, or the
harness plumbing.

```rust
// crates/core/src/checks/rules.rs:340-420
<the exact code>
```

If more than one engine decides the check, give one block per engine. If the
code is longer than about 150 lines, embed the decisive function and the
constants it reads, and summarize the helper.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `<paths>`.
