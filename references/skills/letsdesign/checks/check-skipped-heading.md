---
id: skipped-heading
name: Skipped heading level
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs
  adapters: crates/html/src/quality.rs
  fixtures: tests/fixtures/antipatterns/skipped-heading-footer.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Skipped heading level

## 1. The law

Heading levels must not skip.

A document must not go from an `h1` straight to an `h3` with no `h2`, or
from an `h2` straight to an `h4` with no `h3`. Screen readers use the heading
hierarchy for navigation. A skip breaks the document outline.

The category is `quality`. The severity is `warning`. The check matters
because a skipped level breaks the outline that assistive technology exposes,
and generated content often omits the middle level.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `headings` | array | Every `h1` to `h6` in document order. |
| `level` | number | The parsed heading level, 1 to 6. |
| `text` | string | The heading text, trimmed and capped at 60 UTF-16 code units. |
| `footer` | element or null | The nearest `footer`, `[role="contentinfo"]`, or `#footer` ancestor. |

The check needs the full ordered heading list. A surface that cannot read the
document outline cannot run it.

## 3. Extraction

### 3.1 Live server

Get the HTTP response bytes. Parse with `html5ever` (or the `scraper`
wrapper). Select `h1, h2, h3, h4, h5, h6` in document order with `selectors`.
Read each tag and text. This surface supplies the whole outline and runs the
check.

### 3.2 Live browser

Read the DOM through the browser API. Select
`h1, h2, h3, h4, h5, h6` in document order. The browser engine also drops
headings inside a declared mockup and headings that are not painted at
capture, so the outline reads around them.

### 3.3 HTML or SVG file

Parse with `html5ever` and select the headings in document order with
`selectors`. This surface runs the same outline walk as the static engine.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue in accessibility. SwiftUI and UIKit read
`accessibilityHeading` or `UIAccessibilityTraitHeader`, and Jetpack Compose
reads `heading()` semantics, but none of them carries a numbered level 1 to 6
in the document sense. A source read cannot prove a skipped level. Write
`not-applicable` for the native surfaces and say that the platform has no
numbered heading hierarchy.

## 4. Evaluation

The source function is `check_page_quality_from_doc` in
`crates/core/src/browser/quality.rs`, with its static twin in
`crates/html/src/quality.rs`. It walks the headings in order and keeps the
previous level and text.

The skip rule:

```
skips = previousLevel > 0 and level > previousLevel + 1
```

A skip is reported only when `skips` is true and the skip is not into a
footer. The first heading never flags, because there is no previous level.
A heading one level deeper always passes. A heading of any level after an
`h1` is fine when it is `h2` or lower by exactly one step.

The footer exemption: a skip that enters a footer, or one that continues
inside a footer, is not reported. The selector is
`footer, [role="contentinfo"], #footer`. The first heading inside a footer
that skipped into it is a column title and excuses nothing after it.

Examples of the level rule:

| Previous | Current | Result |
|---|---|---|
| none | `h1` | pass, first heading |
| `h1` | `h2` | pass |
| `h1` | `h3` | fail, missing `h2` |
| `h2` | `h4` | fail, missing `h3` |
| `h3` | `h4` | pass |
| `h4` | `h2` | pass, the level goes down |

The finding message is
`<h{prev}> "{prevText}" followed by <h{level}> "{text}" (missing h{prev+1})`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: ordered h1-h6"] --> B["Inputs: level sequence, text, footer"]
  B --> C["Law: level greater than previous plus one, outside a footer"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

1. Collect every `h1` to `h6` element in document order.
2. For each heading, read its level (1 to 6), its text (trim, collapse the
   whitespace, cut at 60 UTF-16 code units), and its nearest footer ancestor
   (`footer`, `[role="contentinfo"]`, or `#footer`).
3. Keep the previous heading's level, text, and footer. Start the previous
   level at 0. The first heading never flags.
4. For each heading after the first:
   - `continues = previousLevel > 0`.
   - `opensFooter = footer present and footer != previousFooter`.
   - `intoFooter = footer present and (opensFooter or previousOpensFooter)`.
   - `skips = continues and level > previousLevel + 1`.
5. Report when `skips` is true and `intoFooter` is false.
6. Update the previous level, text, and footer, then set
   `previousOpensFooter = opensFooter and continues and not skips`.

Tie-breaks: a level that goes down never flags. A heading one step deeper
always passes. A skip into a footer, or one that continues inside a footer,
never flags. The first footer heading that skipped in excuses nothing after
it.

The message is
`<h{prev}> "{prevText}" followed by <h{level}> "{text}" (missing h{prev+1})`.

## 5. Result JSON

```json
{
  "check": "skipped-heading",
  "surface": "browser",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "skipped-heading",
      "severity": "warning",
      "message": "<h1> \"Cards and services\" followed by <h3> \"Site search\" (missing h2)",
      "selector": "h3",
      "file": "index.html",
      "line": 0,
      "snippet": "Site search",
      "values": {
        "prevLevel": 1,
        "level": 3,
        "missingLevel": 2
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
`tests/fixtures/antipatterns/skipped-heading-footer.html` holds 2 findings
for the non-footer skips, and
`tests/fixtures/antipatterns/skipped-heading-sr-only.html` holds 1.

```html
<h1>Cards and services</h1>
<h3>Site search</h3>
```

The `h1` is followed by an `h3` with no `h2`. It flags.

Should pass. The same fixtures hold pass cases. A skip into a footer does not
flag, and a hidden panel heading does not flag in the browser engine.

```html
<h1>Cards and services</h1>
<h2>Card accounts</h2>
<h3>Travel rewards</h3>
```

Each step is one level deeper. It passes.

Verified against: fixtures `tests/fixtures/antipatterns/skipped-heading-footer.html` (golden two findings) and `skipped-heading-sr-only.html` (golden one finding).

## 7. Source fidelity

The pure law is `check_page_quality_from_doc` and its twin
`check_page_quality_from_doc_in` in
`crates/core/src/browser/quality.rs`. The static twin is
`check_page_quality_from_doc` in `crates/html/src/quality.rs`. Both share the
same walk, the same `level > prevLevel + 1` rule, and the same footer
selector. The browser engine adds the mockup and paint drops. The code is
embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
this Python script uses the standard library only and reads the document
order. It cannot drop unpainted headings or declared mockups, and it does
not drop `script` or `style` text inside a heading.

```python
# skipped-heading-fallback.py — run: python3 skipped-heading-fallback.py index.html
# Standard library only (html.parser). It proves the level sequence and the
# footer exemption. It does not drop unpainted headings or declared mockups.
import json
import sys
from html.parser import HTMLParser


class Outline(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, footer_id)
        self.footers = 0
        self.current_footer = None
        self.headings = []
        self.text = None
        self.pending = None
        self.levels = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}

    def _is_footer(self, tag, attrs):
        return tag == "footer" or attrs.get("role") == "contentinfo" or attrs.get("id") == "footer"

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self._is_footer(tag, attrs):
            self.footers += 1
            self.current_footer = self.footers
        if tag in self.levels:
            self.text = []
            self.pending = (tag, self.current_footer)
        self.stack.append((tag, self.current_footer))

    def handle_endtag(self, tag):
        if tag in self.levels:
            level = self.levels[tag]
            text = " ".join("".join(self.text).split())[:60]
            self.headings.append((level, text, self.pending[1]))
            self.text = None
        if self.stack:
            self.stack.pop()  # assumes well-formed nesting
            self.current_footer = self.stack[-1][1] if self.stack else None

    def handle_data(self, data):
        if self.text is not None:
            self.text.append(data)


def run(source):
    parser = Outline()
    parser.feed(source)
    parser.close()
    findings = []
    prev_level, prev_text, prev_footer, prev_opens = 0, "", None, False
    for level, text, footer in parser.headings:
        continues = prev_level > 0
        opens = footer is not None and footer != prev_footer
        into_footer = footer is not None and (opens or prev_opens)
        skips = continues and level > prev_level + 1
        if skips and not into_footer:
            findings.append({
                "check": "skipped-heading",
                "severity": "warning",
                "message": f'<h{prev_level}> "{prev_text}" followed by <h{level}> "{text}" (missing h{prev_level + 1})',
                "selector": f"h{level}",
                "file": None, "line": 0, "snippet": text,
                "values": {"prevLevel": prev_level, "level": level, "missingLevel": prev_level + 1},
                "advisory": False,
            })
        prev_level, prev_text, prev_footer = level, text, footer
        prev_opens = opens and continues and not skips
    return findings


target = sys.argv[1]
findings = run(open(target, encoding="utf-8").read())
print(json.dumps({
    "check": "skipped-heading",
    "surface": "html",
    "target": target,
    "status": "fail" if findings else "pass",
    "severity": "warning",
    "findings": findings,
    "inputs": {},
    "evidence": {},
    "notes": [],
}, indent=2))
```

## 9. Limits

- The check reads only the document order. CSS that visually hides a heading
  is not read by the static engine.
- A heading inside a `display: none` panel still counts in the static engine;
  the browser engine drops unpainted headings.
- The footer exemption is a source decision: a skip into a footer is a column
  title, not an outline break.
- A page whose first heading is an `h3` does not flag, because the first
  heading has no previous level.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Browser engine

The helpers drop headings inside a declared mockup and headings that are not
painted at capture (`outline_skips_unpainted`), and read the heading text
without `script`, `style`, `template`, or `noscript` descendants
(`text_without_code`). `FOOTER_SELECTOR` is
`footer, [role="contentinfo"], #footer`.

```rust
// crates/core/src/browser/quality.rs:3278-3325
pub fn check_page_quality_from_doc_in(
    dom: &dyn Dom,
    mockups: Option<&super::hidden_mockup::HiddenMockups<'_>>,
) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let mut prev_level: i64 = 0;
    let mut prev_text = String::new();
    let mut prev_footer: Option<ElId> = None;
    let mut prev_opens_footer = false;
    for h in dom.query_all(None, "h1, h2, h3, h4, h5, h6").unwrap_or_default() {
        if mockups.is_some_and(|m| m.declared(h)) || outline_skips_unpainted(dom, h) {
            continue;
        }
        let tag = dom.tag_name(h);
        let level = js::parse_int(&tag.chars().nth(1).map(|c| c.to_string()).unwrap_or_default(), 10);
        let level = if level.is_nan() { 0 } else { level as i64 };
        let text = slice_utf16_prefix(&collapse_ws(js::trim(&text_without_code(dom, h))), 60);
        let footer = dom.closest(h, FOOTER_SELECTOR).ok().flatten();
        let opens_footer = footer.is_some() && footer != prev_footer;
        let into_footer = footer.is_some() && (opens_footer || prev_opens_footer);
        let continues = prev_level > 0;
        let skips = continues && level > prev_level + 1;
        if skips && !into_footer {
            findings.push(RuleHit::new(
                "skipped-heading",
                format!(
                    "<h{}> \"{}\" followed by <h{}> \"{}\" (missing h{})",
                    prev_level,
                    prev_text,
                    level,
                    text,
                    prev_level + 1
                ),
            ));
        }
        prev_level = level;
        prev_text = text;
        prev_footer = footer;
        prev_opens_footer = opens_footer && continues && !skips;
    }
    findings
}
```

### Static HTML adapter

```rust
// crates/html/src/quality.rs:1208-1246
pub fn check_page_quality_from_doc(doc: &crate::dom::StaticDocument) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let mut prev_level: i64 = 0;
    let mut prev_text = String::new();
    let mut prev_footer = None;
    let mut prev_opens_footer = false;
    for h in doc.query_selector_all("h1, h2, h3, h4, h5, h6") {
        let tag = h.tag_upper();
        let level = tag[1..2].parse::<i64>().unwrap_or(0);
        let text = slice_utf16_prefix(&collapse_ws(js::trim(&h.text_content())), 60);
        let footer = h
            .closest(impeccable_core::browser::quality::FOOTER_SELECTOR)
            .map(|f| f.id());
        let opens_footer = footer.is_some() && footer != prev_footer;
        let into_footer = footer.is_some() && (opens_footer || prev_opens_footer);
        let continues = prev_level > 0;
        let skips = continues && level > prev_level + 1;
        if skips && !into_footer {
            findings.push(RuleHit::new(
                "skipped-heading",
                format!(
                    "<h{}> \"{}\" followed by <h{}> \"{}\" (missing h{})",
                    prev_level,
                    prev_text,
                    level,
                    text,
                    prev_level + 1
                ),
            ));
        }
        prev_level = level;
        prev_text = text;
        prev_footer = footer;
        prev_opens_footer = opens_footer && continues && !skips;
    }
    findings
}
```

### Static engine dispatch

```rust
// crates/html/src/engine.rs:363-365
        push_hits(page("skipped-heading", &|| {
            check_page_quality_from_doc(&doc)
        }));
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/html/src/quality.rs`.
