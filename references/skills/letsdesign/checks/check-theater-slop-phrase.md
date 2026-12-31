---
id: theater-slop-phrase
name: Theater framing copy
category: slop
severity: advisory
engines: [static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/html_patterns.rs
  adapters: crates/core/src/checks/html_patterns.rs
  fixtures: tests/fixtures/antipatterns/gpt-tells.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Theater framing copy

## 1. The law

Copy must not dismiss a practice as "theater". The check flags body text
where a word from a fixed, closed list sits immediately before the word
"theater". Category: slop. Severity: advisory. This matters because "X
theater" is a recurring generated-copy tic. The source says to say plainly
what the thing does or does not do.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| body text | string | The body copy with script, style, and tags removed. |
| head word | string | The word before "theater", lowercased, checked against the list. |

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body. The check lives in
`check_html_patterns` in `crates/core/src/checks/html_patterns.rs`. It strips
the `script` blocks, the `style` blocks, and every tag, then runs `THEATER_RE`
over the remaining text and keeps the first match whose head word is in the
list. Use `html5ever` or `scraper` to strip tags if you reimplement it.

### 3.2 Live browser

The browser runs the same pattern pass. The driver calls
`check_html_patterns_picking` in `crates/core/src/checks/html_patterns.rs`
over the page markup, with script text removed. The browser adds nothing for
this rule; the copy test is the same as the static one.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Strip the script and style blocks and the
tags, and run the regex and the list. Limit: no rendered text, so text
inserted by script is not read.

### 3.4 Mobile, Kotlin, or Swift file

The rule applies to copy on every surface. Read the user-facing strings.

- Swift / SwiftUI: the `String` literals in views and `Localizable.strings`.
- Kotlin / Jetpack Compose: the `stringResource` values and the
  `strings.xml` entries.
- React Native: the `Text` component strings.
- Flutter: the `Text` widget strings and the `.arb` files.

A source read can match the phrase in the declared copy. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

`THEATER_RE` in `crates/core/src/checks/html_patterns.rs` matches a word
boundary, a word, whitespace, and the word `theater` at a word boundary. The
head word is lowercased and compared against `THEATER_DISMISSIVE_HEADS`, a
closed list. Copy the list exactly:

```text
accessibility
accountability
agile
alignment
compliance
diversity
engagement
governance
growth
hiring
hygiene
innovation
inclusion
kindness
leadership
metrics
privacy
process
productivity
quality
safety
security
strategy
sustainability
transparency
trust
wellness
```

The list is closed because any other word before "theater" names a building,
a stage, or a war zone, not the dismissive idiom. The check reports the first
match whose head word is in the list, with the snippet as the trimmed match
in quotes.

- Pass: no match, or every match has a head word outside the list.
- Advisory: the first listed match. Severity: advisory.

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. Read the body text. Strip every `script` block, every `style` block, and
   every tag, leaving plain text.
2. Match the regular expression `\b(\w+)\s+theater\b` over the remaining
   text. The match is case-insensitive on the head word and on `theater`.
3. For each match in order, lowercase the captured head word (the word
   immediately before `theater`). When the head word is in the closed list in
   section 4, report that match and stop. Otherwise continue to the next
   match.
4. The list is closed because any other word before `theater` names a
   building, a stage, or a war zone, not the dismissive idiom.

Tie-break: the first match whose head word is in the list reports; later
matches are not read. The snippet is the trimmed match in quotes.

## 5. Result JSON

```json
{
  "check": "theater-slop-phrase",
  "surface": "server",
  "target": "index.html",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "theater-slop-phrase",
      "severity": "advisory",
      "message": "Copy dismisses a practice as theater.",
      "selector": null,
      "file": "index.html",
      "line": 0,
      "snippet": "\"security theater\"",
      "values": { "head": "security", "phrase": "security theater" },
      "advisory": true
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
<p>Compliance theater does not keep the data safe.</p>
```

```html
<p>What looks like safety theater hides the real controls.</p>
```

Should pass.

```html
<p>The official theater of the ballet company opens in the spring.</p>
```

Fixture: `tests/fixtures/antipatterns/gpt-tells.html`. The golden file
`detect-fixture-json-gpt-tells-html.json` reports one advisory finding,
`"growth theater"`.

Verified against: fixture `tests/fixtures/antipatterns/gpt-tells.html`; golden `tests/oracle/golden/detect-fixture-json-gpt-tells-html.json` (one advisory finding, `"growth theater"`).

## 7. Source fidelity

Rust logic: `check_html_patterns` with `THEATER_RE` and
`THEATER_DISMISSIVE_HEADS` in `crates/core/src/checks/html_patterns.rs`. The
browser call site is `check_html_patterns_picking` in the same file, called
from `crates/core/src/browser/driver.rs`. The static HTML call site is
`crates/html/src/engine.rs`. The source says the Rust and JavaScript (JS)
implementations must stay faithful. No known difference is marked for this
rule. The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file, or the browser engine on a
live page. When there is no runner, the smallest script:

1. Strip the script and style blocks and every tag.
2. Match `\b(\w+)\s+theater\b` over the remaining text.
3. Lowercase the head word and compare it against the list above.
4. Report the first match whose head word is in the list.

The script needs `scraper` or `html5ever` to strip tags, and a regular
expression engine. The list must be copied exactly.

Runnable fallback, static HTML surface:

```python
#!/usr/bin/env python3
"""theater-slop-phrase on an HTML file. Pure Python.

It strips script/style blocks and tags with regex, then matches the phrase.
It reads markup text only; text inserted by script is not read.
Usage: python theater_slop.py index.html
"""
import json, re, sys

HEADS = ["accessibility", "accountability", "agile", "alignment",
         "compliance", "diversity", "engagement", "governance", "growth",
         "hiring", "hygiene", "innovation", "inclusion", "kindness",
         "leadership", "metrics", "privacy", "process", "productivity",
         "quality", "safety", "security", "strategy", "sustainability",
         "transparency", "trust", "wellness"]


def run(path):
    html = open(path, encoding="utf-8").read()
    no_script = re.sub(r"<script\b[^>]*>.*?</script>", " ", html,
                       flags=re.S | re.I)
    no_style = re.sub(r"<style\b[^>]*>.*?</style>", " ", no_script,
                      flags=re.S | re.I)
    body = re.sub(r"<[^>]+>", " ", no_style)
    findings = []
    for m in re.finditer(r"\b(\w+)\s+theater\b", body, flags=re.I):
        head = m.group(1).lower()
        if head in HEADS:
            snippet = m.group(0).strip()
            findings.append({"check": "theater-slop-phrase", "severity": "advisory",
                             "message": "Copy dismisses a practice as theater.",
                             "file": path, "line": 0,
                             "snippet": f'"{snippet}"',
                             "values": {"head": head, "phrase": snippet},
                             "advisory": True})
            break
    print(json.dumps({"check": "theater-slop-phrase", "surface": "server",
                      "target": path, "status": "advisory" if findings else "pass",
                      "severity": "advisory", "findings": findings,
                      "inputs": {}, "evidence": {}, "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
```

## 9. Limits

- The list is closed. A word outside the list before "theater" does not fire,
  even when the intent is dismissive.
- The match is case-insensitive on "theater" and on the head word.
- The phrase must be in the body text. A phrase inside a script or a style
  block is stripped first.
- The check reads the phrase, not the claim behind it.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/core/src/checks/html_patterns.rs:474-489
re!(
    SCRIPT_BLOCK_RE,
    format!(
        r"<{script}{B}[^>]*>{ANY}*?</{script}>",
        script = ci("script")
    )
);
re!(
    STYLE_BLOCK_STRIP_RE,
    format!(r"<{style}{B}[^>]*>{ANY}*?</{style}>", style = ci("style"))
);
re!(ANY_TAG_RE, r"<[^>]+>".to_string());
re!(
    THEATER_RE,
    format!(r"{B}({W}+){WS}+{theater}{B}", theater = ci("theater"))
);
```

```rust
// crates/core/src/checks/html_patterns.rs:596-624
const THEATER_DISMISSIVE_HEADS: &[&str] = &[
    "accessibility",
    "accountability",
    "agile",
    "alignment",
    "compliance",
    "diversity",
    "engagement",
    "governance",
    "growth",
    "hiring",
    "hygiene",
    "innovation",
    "inclusion",
    "kindness",
    "leadership",
    "metrics",
    "privacy",
    "process",
    "productivity",
    "quality",
    "safety",
    "security",
    "strategy",
    "sustainability",
    "transparency",
    "trust",
    "wellness",
];
```

```rust
// crates/core/src/checks/html_patterns.rs:952-968
{
    let no_script = SCRIPT_BLOCK_RE.replace_all(html, " ");
    let no_style = STYLE_BLOCK_STRIP_RE.replace_all(&no_script, " ");
    let body_text = ANY_TAG_RE.replace_all(&no_style, " ");
    if let Some(tm) = THEATER_RE
        .captures_iter(&body_text)
        .find(|c| THEATER_DISMISSIVE_HEADS.contains(&js::to_lower_case(&c[1]).as_str()))
        .and_then(|c| c.get(0))
    {
        findings.push(pf(
            "theater-slop-phrase",
            format!("\"{}\"", js::trim(tm.as_str())),
            None,
        ));
    }
}
```

The browser runs the same pattern pass through `check_html_patterns_picking`
with script text removed; the static engine calls the same
`check_html_patterns` from `crates/html/src/engine.rs`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/html_patterns.rs`,
`crates/core/src/browser/driver.rs`, `crates/html/src/engine.rs`.
