---
id: numbered-section-labels
name: Tiny numbered section labels
category: slop
severity: advisory
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/text_rules.rs
  adapters: crates/core/src/browser/text_collectors.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/numbered-section-labels.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Tiny numbered section labels

## 1. The law

Small numeric index labels that ride next to section headings, repeated
section after section, are AI editorial scaffolding.

The check catches a small label beside an `h2`, `h3`, or `h4` that parses as
a number index and is styled as a tiny label, when at least two such labels
with two different indexes appear on the page.

The category is `slop`. The severity is `advisory`. The check matters because
a page numbering its own chapters instead of earning structure is a common
generated pattern. An advisory finding never fails an automation gate.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `headingTag` | string | The heading tag. Only `h2`, `h3`, `h4` qualify. |
| `headingText` | string | The heading text, for the message. |
| `headingFontSize` | number, px | The computed heading font size. |
| `labelTag` | string | The label tag. |
| `labelIndex` | number or null | The parsed number index. |
| `labelText` | string | The label text. |
| `labelFontSize` | number, px | The label font size. |
| `labelLetterSpacing` | number, px | The computed letter spacing. |
| `labelFontWeight` | string | The computed `font-weight`. |
| `labelFontFamily` | string | The computed `font-family`. |
| `labelTextTransform` | string | The computed `text-transform`. |
| `labelColor` | string | The computed text color. |

The check needs the label font size and the heading font size. A surface that
cannot supply them cannot run the size gates.

## 3. Extraction

### 3.1 Live server

Get the HTTP response bytes and the linked CSS. Parse with `html5ever` (or the
`scraper` wrapper) and `cssparser`. Find each `h2`, `h3`, `h4` and read its
previous element sibling as the candidate label. Read `font-size`,
`letter-spacing`, `font-weight`, `font-family`, `text-transform`, and `color`
from the cascade of both elements.

### 3.2 Live browser

Read the DOM and computed style through the browser API. Find each `h2`,
`h3`, `h4` and its previous sibling. The properties are `fontSize`,
`letterSpacing`, `fontWeight`, `fontFamily`, `textTransform`, and `color`.
The browser engine reads `label_type_element` to find the element that holds
the label text, up to three levels down, and reads `label_before_heading` to
find the label and its wrapper depth.

### 3.3 HTML or SVG file

Parse with `html5ever`. Use `scraper` and `selectors` to find the headings
and their previous siblings. Build the author cascade with `cssparser` and
read the same values. The static read cannot prove the rendered size of the
label; it resolves declared lengths against the font size.

### 3.4 Mobile, Kotlin, or Swift file

This rule is web-only. It reads a label beside an `h2` to `h4` in document
flow and a page-level count of distinct indexes. A SwiftUI `Text` or a
Jetpack Compose `TextStyle` carries no document heading level and no
page-level section sequence. Write `not-applicable` for `ios`, `android`,
`kotlin`, `swift`, `react-native`, and `flutter`, and say why in `notes`.

## 4. Evaluation

Run the candidate gates in `is_numbered_section_label_candidate`. A gate that
fails drops the candidate.

1. The heading tag is `h2`, `h3`, or `h4`, and the heading text is at least 3
   UTF-16 code units.
2. The label tag is one of `span`, `p`, `div`, `small`, `em`, `strong`, `b`.
3. The label parses as a number index through `parse_numbered_label_text`: a
   bare two-digit index, or a one- or two-digit index plus a non-word
   separator plus a short label. The index is at most 40, and the label text
   is at most 40 UTF-16 code units.
4. The label font size is greater than 0 and at most
   `label_size_ceiling(headingFontSize, NUMBERED_LABEL_BASE_MAX_PX)`.
5. The heading font size is at least the label font size times 1.3.
6. One label style holds: monospace family, weight at least 600, letter
   spacing at least 0.5px, `text-transform: uppercase`, or an accent color.

The size ceiling is:

```
label_size_ceiling(heading, base) = max(base, min(heading * 0.45, 16.0))
```

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `NUMBERED_LABEL_BASE_MAX_PX` | 13.0 | Fixed label ceiling, in px. |
| `LABEL_HEADING_SIZE_RATIO` | 0.45 | Label size share of the heading size. |
| `LABEL_MAX_PX` | 16.0 | Absolute label ceiling, in px. |
| size ratio | 1.3 | Heading must be this much larger than the label. |
| weight floor | 600.0 | Minimum weight for the bold style. |
| spacing floor | 0.5 | Minimum letter spacing, in px. |
| index cap | 40.0 | Maximum parsed index. |

The collectors also drop a label that is a picture or a card's metadata.
`NUMBERED_LABEL_MEDIA_SELECTOR` is `img, picture, video, canvas`: a label
that holds such an element, or an `svg` whose parent box's own text parses
as the number, is a photo or an icon set, not a section number. The
card-context exclusion is `is_kicker_card_context`, the same one the kicker
rule uses: the heading's nearest ancestor matching
`article, button, a, li, [role="listitem"], [role="option"]` contains the
label (in the browser, that ancestor must also be at most 2 viewports tall).
The browser alone also reads a leading-`#` label and drops a hash-ranked
list; both `#` rules are in the portable algorithm.

Then the page-level rule `check_numbered_section_labels` runs. It reports only
when there are at least 2 candidates and at least 2 distinct indexes. The
default minimum count is 2. Every candidate is reported.

A pass is a page with fewer than 2 qualifying labels or fewer than 2 distinct
indexes. A fail is not used here. The findings are advisory, so the status is
`advisory` when any finding is reported.

The pipeline:

```mermaid
flowchart LR
  A["Surface: h2-h4 and previous sibling"] --> B["Inputs: index, sizes, weight, family, spacing, color"]
  B --> C["Law: two or more tiny numbered labels with distinct indexes"]
  C --> D["Result: advisory or pass"]
```

### Portable algorithm

Use the input names from section 2. A gate that fails drops the candidate.

1. `headingTag` is `h2`, `h3`, or `h4`, and `headingText` is at least 3
   UTF-16 code units.
2. `labelTag` is one of `span`, `p`, `div`, `small`, `em`, `strong`, `b`.
3. Parse the label. Collapse whitespace runs to one space and trim. The
   text must be at most 40 UTF-16 code units, and it must be one of:
   a. a bare two-digit index, or
   b. a one- or two-digit index, a non-word separator, and a short label, or
   c. browser only: a leading `#` plus one or two digits, then nothing or a
      space and a word. The first word after the `#` must not be a ranking
      word (`rated`, `ranked`, `rank`, `best`, `top`, `in`, `pick`,
      `choice`, `overall`, `seller`, `bestseller`, `selling`, `voted`,
      `place`, `trending`).
   The parsed index must be at most 40 in every case. Otherwise drop.
4. `labelFontSize > 0` and
   `labelFontSize <= max(13.0, min(headingFontSize * 0.45, 16.0))`.
5. `headingFontSize >= labelFontSize * 1.3`.
6. One label style holds: a monospace family, weight 600 or more, letter
   spacing 0.5 or more, `labelTextTransform` is `uppercase`, or an accent
   colour.
7. Collector exclusions, before the candidate is kept:
   a. Skip a heading or label inside `KICKER_SKIP_SELECTOR`.
   b. Drop a label that `is_kicker_card_context` reads as a card's own
      metadata: the heading's nearest ancestor matching
      `article, button, a, li, [role="listitem"], [role="option"]`
      contains the label, and, in the browser, that ancestor is at most 2
      viewports tall.
   c. Drop a label that holds media: it contains an element matching
      `NUMBERED_LABEL_MEDIA_SELECTOR` (`img, picture, video, canvas`), or an
      `svg` whose parent box's own text parses as the number.
   d. Browser only, the hash-rank drop. After the walk, if at least 2 `#`
      candidates exist and they all share the same first word after the
      number (`#1 Connect`, `#2 Connect`), drop every `#` candidate: the
      list is ranked, not section numbering.
8. Page-level: after the walk, report only when there are at least 2
   candidates and at least 2 distinct indexes. Distinct means two indexes
   differ under `same_value_zero` (two zeros are equal). Report every
   candidate. Tie-break: each label reports once.

## 5. Result JSON

```json
{
  "check": "numbered-section-labels",
  "surface": "browser",
  "target": "index.html",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "numbered-section-labels",
      "severity": "advisory",
      "message": "tiny numbered label \"01\" beside h2 \"Pricing\" (3 on page)",
      "selector": "h2",
      "file": "index.html",
      "line": 0,
      "snippet": "01",
      "values": {
        "index": 1,
        "labelText": "01",
        "headingTag": "h2",
        "headingText": "Pricing",
        "onPage": 3
      },
      "advisory": true
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/numbered-section-labels.html` holds 5 findings.

```html
<style>
  .sec-index {
    font-family: monospace;
    font-size: 11px;
    font-weight: 700;
    display: block;
  }
  h2 { font-size: 28px; }
</style>
<span class="sec-index">01</span>
<h2>Pricing</h2>
<span class="sec-index">02</span>
<h2>Teams</h2>
```

The labels are monospace and bold, parse as indexes 1 and 2, and sit under
the size ceiling for a 28px heading. Two distinct indexes exist, so the page
rule reports.

Should pass. A label that is too large, or not styled, does not qualify.

```html
<style>
  .big-index { font-size: 16px; font-weight: 700; }
  h2 { font-size: 28px; }
</style>
<span class="big-index">01</span>
<h2>Pricing</h2>
```

The label is 16px, above the ceiling for a 28px heading
(max(13, min(12.6, 16)) is 13). It does not qualify.

Verified against: fixture `tests/fixtures/antipatterns/numbered-section-labels.html`; golden `tests/oracle/golden/detect-fixture-json-numbered-section-labels-html.json` (five advisory findings).

## 7. Source fidelity

The pure law is `is_numbered_section_label_candidate` and
`check_numbered_section_labels` in
`crates/core/src/checks/text_rules.rs`. The parser
`parse_numbered_label_text` lives in `crates/foundation/src/rules/text.rs`.
The browser collector is `collect_numbered_section_label_candidates` and
`check_numbered_section_labels_dom` in
`crates/core/src/browser/text_collectors.rs`. The static collector is
`collect_numbered_section_label_candidates` and
`check_numbered_section_labels_from_doc` in `crates/html/src/adapters.rs`.
Both engines share the same gates and the same page-level minimum. The code
is embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
run this Python script on an HTML file. It walks the tree with the standard
library `html.parser`, reads each `h2` to `h4` and its previous sibling,
applies the gates and the page-level minimum, and prints the `CheckResult`.

```python
#!/usr/bin/env python3
"""numbered-section-labels fallback: check h2-h4 previous-sibling labels,
apply the page-level minimum, print the CheckResult. Stdlib html.parser."""
import json
import re
import sys
from html.parser import HTMLParser

VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}
PROP = re.compile(r"([a-z-]+)\s*:\s*([^;]+)", re.I)
TWO_DIGIT = re.compile(r"^(\d{2})$")
SEP = re.compile(r"^(\d{1,2})\s*[^0-9A-Za-z_\s]\s*\S")
LABEL_TAGS = {"span", "p", "div", "small", "em", "strong", "b"}

def decls(style):
    out = {}
    for m in PROP.finditer(style):
        out[m.group(1).strip().lower()] = m.group(2).strip()
    return out

def px(v):
    v = v.strip().lower()
    m = re.match(r"^(-?\d*\.?\d+)(px|rem|em|%)?$", v)
    if not m:
        return None
    n = float(m.group(1))
    u = m.group(2) or ""
    if u in ("rem", "em"):
        return n * 16.0
    if u == "%":
        return n * 0.16
    return n

def parse_label(raw):
    text = re.sub(r"\s+", " ", raw or "").strip()
    if not text or len(text) > 40:
        return None
    m = TWO_DIGIT.match(text) or SEP.match(text)
    if not m:
        return None
    index = int(m.group(1))
    if index > 40:
        return None
    return {"index": index, "text": text}

def is_accent(color):
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", color, re.I)
    if m:
        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return max(r, g, b) - min(r, g, b) >= 40.0
    m = re.match(r"^#([0-9a-fA-F]{6})$", color)
    if m:
        h = m.group(1)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return max(r, g, b) - min(r, g, b) >= 40.0
    return False

def ceiling(heading):
    return max(13.0, min(heading * 0.45, 16.0))

class NumberedLabelParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.candidates = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        node = {"tag": tag.lower(), "style": d.get("style", ""), "text": "", "children": []}
        if self.stack:
            self.stack[-1]["children"].append(node)
        if tag.lower() not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        t = tag.lower()
        if not self.stack:
            return
        if t in ("h2", "h3", "h4"):
            node = self.stack.pop()
            parent = self.stack[-1] if self.stack else None
            if parent is not None and node in parent["children"]:
                i = parent["children"].index(node)
                if i > 0:
                    self.check(t, node, parent["children"][i - 1])
            return
        if self.stack[-1]["tag"] == t:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack:
            self.stack[-1]["text"] += data

    def check(self, heading_tag, heading, label):
        if label["tag"] in ("h2", "h3", "h4") or label["tag"] not in LABEL_TAGS:
            return
        heading_text = heading["text"].strip()
        if len(heading_text) < 3:
            return
        parsed = parse_label(label["text"])
        if parsed is None:
            return
        hs, ls = decls(heading["style"]), decls(label["style"])
        heading_size = px(hs.get("font-size", ""))
        label_size = px(ls.get("font-size", ""))
        if heading_size is None or label_size is None:
            return
        if not (0.0 < label_size <= ceiling(heading_size)):
            return
        if heading_size < label_size * 1.3:
            return
        weight = float(ls.get("font-weight", "400") or "400")
        spacing = px(ls.get("letter-spacing", "")) or 0.0
        styled = ("mono" in ls.get("font-family", "").lower() or weight >= 600.0
                  or spacing >= 0.5 or ls.get("text-transform", "").lower() == "uppercase"
                  or is_accent(ls.get("color", "")))
        if not styled:
            return
        self.candidates.append({"index": parsed["index"], "labelText": parsed["text"][:24],
                                "headingTag": heading_tag, "headingText": heading_text[:60]})

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    parser = NumberedLabelParser()
    parser.feed(text)
    candidates = parser.candidates
    distinct = set(c["index"] for c in candidates)
    report = len(candidates) >= 2 and len(distinct) >= 2
    findings = []
    if report:
        for c in candidates:
            snippet = "tiny numbered label \"%s\" beside %s \"%s\" (%d on page)" % (
                c["labelText"], c["headingTag"], c["headingText"], len(candidates))
            findings.append({**c, "onPage": len(candidates), "snippet": snippet})
    result = {
        "check": "numbered-section-labels", "surface": "html", "target": target,
        "status": "advisory" if findings else "pass", "severity": "advisory",
        "findings": [{"check": "numbered-section-labels", "severity": "advisory",
                      "message": "tiny numbered label \"%s\" beside %s \"%s\"" % (
                          f["labelText"], f["headingTag"], f["headingText"]),
                      "selector": f["headingTag"], "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": True} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["Declared inline styles only; skip-selector, media, and hash-rank exclusions are not applied here."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The probe cannot prove the rendered label position; it proves the declared
values and the index sequence.

## 9. Limits

- The check needs at least 2 distinct indexes. A single numbered section does
  not report.
- The parser accepts only a limited index shape. A label like "Section 1" is
  kicker document numbering, not a numbered label.
- The static read cannot prove that the label renders beside the heading; it
  reads the document previous sibling.
- A hash-ranked list is dropped in the browser: a `#` label whose first word
  after the number is a ranking word never becomes a candidate, and when at
  least 2 `#` candidates all share the same first word, every `#` candidate
  is dropped. The static engine does not read `#` labels.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The collector exclusions this check names — `KICKER_SKIP_SELECTOR`,
`is_kicker_card_context`, `NUMBERED_LABEL_MEDIA_SELECTOR`, and the browser's
`#`-label and hash-rank rules — are embedded in full after the collectors.

```rust
// crates/foundation/src/rules/text.rs:31-32, 354-384
/// JS: checks.mjs#NUMBERED_LABEL_TAGS.
pub const NUMBERED_LABEL_TAGS: &[&str] = &["span", "p", "div", "small", "em", "strong", "b"];

/// JS: checks.mjs#parseNumberedLabelText. A zero-padded / two-digit bare
/// index, or a 1-2 digit index, a non-word separator, and a short label.
pub fn parse_numbered_label_text(raw_text: Option<&str>) -> Option<NumberedLabel> {
    re!(WS_RE, format!("{}+", WS));
    re!(TWO_DIGIT_RE, format!(r"^({d}{{2}})$", d = D));
    re!(
        SEP_RE,
        format!(
            r"^({d}{{1,2}}){ws}*[^0-9A-Za-z_{wsc}]{ws}*[^{wsc}]",
            d = D,
            ws = WS,
            wsc = WS_CHARS
        )
    );
    let collapsed = WS_RE.replace_all(raw_text.unwrap_or(""), " ");
    let text = js::trim(&collapsed);
    if text.is_empty() || utf16_len(text) > 40 {
        return None;
    }
    let m = TWO_DIGIT_RE
        .captures(text)
        .or_else(|| SEP_RE.captures(text))?;
    let index = parse_int(&m[1], 10);
    if !index.is_finite() || index > 40.0 {
        return None;
    }
    Some(NumberedLabel {
        index,
        text: text.to_string(),
    })
}
```

```rust
// crates/core/src/checks/text_rules.rs:236-309
/// JS: checks.mjs#isNumberedSectionLabelCandidate.
pub fn is_numbered_section_label_candidate(o: &NumberedLabelCandidateInput) -> bool {
    re!(MONO_RE, ci("mono"));
    if !["h2", "h3", "h4"].contains(&o.heading_tag) {
        return false;
    }
    if o.heading_text.is_empty() || utf16_len(o.heading_text) < 3 {
        return false;
    }
    if o.label_tag.is_empty() || !NUMBERED_LABEL_TAGS.contains(&o.label_tag) {
        return false;
    }
    if o.label_index.is_none() || o.label_text.is_empty() {
        return false;
    }
    if !(o.label_font_size > 0.0
        && o.label_font_size <= label_size_ceiling(o.heading_font_size, NUMBERED_LABEL_BASE_MAX_PX))
    {
        return false;
    }
    if o.heading_font_size > 0.0 && o.heading_font_size < o.label_font_size * 1.3 {
        return false;
    }
    let weight_n = string_to_number(o.label_font_weight);
    let weight = if num_truthy(weight_n) {
        weight_n
    } else {
        400.0
    };
    let spacing = if num_truthy(o.label_letter_spacing) {
        o.label_letter_spacing
    } else {
        0.0
    };
    MONO_RE.is_match(o.label_font_family)
        || weight >= 600.0
        || spacing >= 0.5
        || o.label_text_transform == "uppercase"
        || is_accent_color(o.label_color)
}

/// JS: checks.mjs#checkNumberedSectionLabels (`min_count` default 2).
pub fn check_numbered_section_labels(
    candidates: &[NumberedLabelCandidate],
    min_count: Option<f64>,
) -> Vec<Finding> {
    let min_count = min_count.unwrap_or(2.0);
    if (candidates.len() as f64) < min_count {
        return vec![];
    }
    let mut distinct: Vec<f64> = Vec::new();
    for c in candidates {
        if !distinct.iter().any(|d| same_value_zero(*d, c.index)) {
            distinct.push(c.index);
        }
    }
    if distinct.len() < 2 {
        return vec![];
    }
    candidates
        .iter()
        .map(|c| {
            Finding::new(
                "numbered-section-labels",
                format!(
                    "tiny numbered label \"{}\" beside {} \"{}\" ({} on page)",
                    c.label_text,
                    c.heading_tag,
                    c.heading_text,
                    candidates.len()
                ),
            )
        })
        .collect()
}
```

The static collector walks `h2, h3, h4`, applies the skip and media
exclusions, reads the previous sibling (or the parent's previous sibling
when the heading is the parent's first child), parses the label, applies the
pure gates, and reports once per label.

```rust
// crates/html/src/adapters.rs:301-395
pub fn collect_numbered_section_label_candidates(
    doc: &StaticDocument,
) -> Vec<NumberedLabelCandidate> {
    let mut candidates = Vec::new();
    let mut seen_labels: HashSet<ego_tree::NodeId> = HashSet::new();
    for heading in doc.query_selector_all("h2, h3, h4") {
        if heading.closest(KICKER_SKIP_SELECTOR).is_some() {
            continue;
        }
        let mut label = heading.previous_element_sibling();
        if label.is_none() {
            if let Some(parent) = heading.parent_element() {
                let first_child = parent.children().into_iter().next();
                if first_child.is_some_and(|fc| fc == heading) {
                    label = parent.previous_element_sibling();
                }
            }
        }
        let Some(label) = label else {
            continue;
        };
        if seen_labels.contains(&label.id()) {
            continue;
        }
        if label.closest(KICKER_SKIP_SELECTOR).is_some() {
            continue;
        }
        if HEADING_TAGS.contains(&label.tag_lower().as_str()) {
            continue;
        }
        if is_kicker_card_context(&heading, &label)
            || label
                .query_selector(impeccable_core::browser::text_collectors::NUMBERED_LABEL_MEDIA_SELECTOR)
                .is_some()
            || label.query_selector_all("svg").iter().any(|svg| {
                svg.parent_element().is_some_and(|box_| {
                    impeccable_core::browser::text_collectors::holds_number_text(&box_.direct_text())
                })
            })
        {
            continue;
        }
        let label_text = {
            let t = clean_inline_text(&label);
            if t.is_empty() {
                collapsed_text_content(&label)
            } else {
                t
            }
        };
        let Some(parsed) = parse_numbered_label_text(Some(&label_text)) else {
            continue;
        };
        let heading_style = heading.style();
        let label_style = label.style();
        let heading_text = collapsed_text_content(&heading);
        let heading_font_size = font_size_of(heading_style);
        let label_font_size = font_size_of(label_style);
        if !is_numbered_section_label_candidate(&NumberedLabelCandidateInput {
            heading_tag: &heading.tag_lower(),
            heading_text: &heading_text,
            heading_font_size,
            label_tag: &label.tag_lower(),
            label_index: Some(parsed.index),
            label_text: &parsed.text,
            label_font_size,
            label_letter_spacing: resolve_len_or_zero(
                sv(label_style, "letterSpacing"),
                label_font_size,
            ),
            label_font_weight: sv(label_style, "fontWeight"),
            label_font_family: sv(label_style, "fontFamily"),
            label_text_transform: sv(label_style, "textTransform"),
            label_color: sv(label_style, "color"),
        }) {
            continue;
        }
        seen_labels.insert(label.id());
        candidates.push(NumberedLabelCandidate {
            index: parsed.index,
            label_text: slice_utf16_prefix(&parsed.text, 24),
            heading_tag: heading.tag_lower(),
            heading_text: strip_edge_quotes_slice(&heading_text, 60),
        });
    }
    candidates
}

/// JS: checks.mjs#checkNumberedSectionLabelsFromDoc(doc, win)
pub fn check_numbered_section_labels_from_doc(doc: &StaticDocument) -> Vec<RuleHit> {
    hits(check_numbered_section_labels(
        &collect_numbered_section_label_candidates(doc),
        None,
    ))
}
```

```rust
// crates/foundation/src/rules/text.rs:24-29
/// JS: checks.mjs#KICKER_SKIP_SELECTOR.
pub const KICKER_SKIP_SELECTOR: &str = "nav,form,table,thead,tbody,tfoot,figure,figcaption,ol,ul,li,[role=\"navigation\"],[aria-label*=\"breadcrumb\" i],[class*=\"breadcrumb\" i],[aria-hidden=\"true\"],[data-impeccable-allow-kickers]";

/// JS: checks.mjs#KICKER_CARD_CONTEXT_SELECTOR.
pub const KICKER_CARD_CONTEXT_SELECTOR: &str =
    "article,button,a,li,[role=\"listitem\"],[role=\"option\"]";
```

```rust
// crates/core/src/browser/text_collectors.rs:51-71
/// How many viewports tall a card-context element may be before it is the
/// page's frame rather than a card: outreign.io wraps its whole page in
/// `main > article`, 11,527px tall, and a card on a phone runs under two
/// screens.
pub const KICKER_CARD_MAX_VIEWPORTS: f64 = 2.0;

/// JS: checks.mjs#isKickerCardContext(heading, kicker), less a page-scale
/// ancestor: an `article` (or list item, link, button) more than
/// [`KICKER_CARD_MAX_VIEWPORTS`] viewports tall holds the page, and a label
/// and heading inside it share no card. Where the box or the viewport is not
/// measured the ancestor counts, as before.
pub fn is_kicker_card_context(dom: &dyn Dom, heading: ElId, kicker: ElId) -> bool {
    match dom.closest(heading, KICKER_CARD_CONTEXT_SELECTOR) {
        Ok(Some(item)) => {
            let viewport = dom.inner_height();
            let height = dom.rect(item).height;
            let page_scale = viewport.is_finite()
                && viewport > 0.0
                && height.is_finite()
                && height > viewport * KICKER_CARD_MAX_VIEWPORTS;
            !page_scale && dom.contains(item, kicker)
        }
        _ => false,
    }
}
```

```rust
// crates/html/src/adapters.rs:153-159
/// JS: checks.mjs#isKickerCardContext(heading, kicker)
fn is_kicker_card_context(heading: &StaticElement<'_>, kicker: &StaticElement<'_>) -> bool {
    match heading.closest(KICKER_CARD_CONTEXT_SELECTOR) {
        Some(item) => item.contains(kicker),
        None => false,
    }
}
```

```rust
// crates/core/src/browser/text_collectors.rs:606-628
/// The media that make a numbered label a picture rather than a section
/// number: a photo, a video or a canvas inside it.
pub const NUMBERED_LABEL_MEDIA_SELECTOR: &str = "img, picture, video, canvas";

/// Whether `label` is a badge or a picture, not a section number: it holds a
/// photo ([`NUMBERED_LABEL_MEDIA_SELECTOR`]), or an icon set in the same box
/// as the number's own text (a people icon and "35"). An icon in a tile
/// beside a card's "02" leaves the "02" a number.
fn numbered_label_holds_media(dom: &dyn Dom, label: ElId) -> bool {
    let found = |selector: &str| dom.query_all(Some(label), selector).unwrap_or_default();
    found(NUMBERED_LABEL_MEDIA_SELECTOR).iter().any(|&el| el != label)
        || found("svg").iter().any(|&svg| {
            dom.parent(svg)
                .is_some_and(|box_| holds_number_text(&super::dom::direct_text(dom, box_)))
        })
}

/// Whether a box's own text is the number a numbered label reads: an icon
/// beside other words ("Feature") is not beside the number.
pub fn holds_number_text(own_text: &str) -> bool {
    let text = js::trim(&collapse_ws(own_text)).to_string();
    !text.is_empty() && parse_numbered_label_text(Some(&text)).is_some()
}
```

```rust
// crates/core/src/browser/text_collectors.rs:449-455
    // `#` labels that all carry the same word after the number ("#1 Rated",
    // "#2 Rated", "#3 Rated") are a ranked list, not named sections.
    let hash_words: Vec<Option<String>> =
        candidates.iter().filter(|c| c.label_text.starts_with('#')).map(|c| hash_label_word(&c.label_text)).collect();
    if hash_words.len() >= 2 && hash_words[0].is_some() && hash_words.iter().all(|w| *w == hash_words[0]) {
        candidates.retain(|c| !c.label_text.starts_with('#'));
    }
    candidates
}
```

```rust
// crates/core/src/browser/text_collectors.rs:480-517
/// A numbered label written with a leading `#`: "#1 Connect", "#6
/// Experiment" (nousresearch.com's feature labels), or a bare "#03". One or
/// two digits right after the `#`, then nothing or a space and a word.
static HASH_LABEL_RE: Lazy<Regex> =
    Lazy::new(|| Regex::new(r"^#([0-9]{1,2})(?: [^ ].*)?$").expect("HASH_LABEL_RE"));

/// Words that make a `#` label a rank ("#1 Rated", "#2 Best seller"), not a
/// section number.
const RANKING_WORDS: &[&str] = &[
    "rated", "ranked", "rank", "best", "top", "in", "pick", "choice", "overall", "seller", "bestseller",
    "selling", "voted", "place", "trending",
];

/// The first word after the number of a `#` label, lowercased: "#1 Connect"
/// reads "connect", a bare "#03" reads none.
fn hash_label_word(text: &str) -> Option<String> {
    let rest = text.strip_prefix('#')?.trim_start_matches(|c: char| c.is_ascii_digit());
    rest.split_whitespace()
        .next()
        .map(|w| w.trim_matches(|c: char| !c.is_alphanumeric()).to_lowercase())
        .filter(|w| !w.is_empty())
}

/// [`parse_numbered_label_text`] for a label with a leading `#`, which the
/// shared parser (pinned by the frozen vectors) reads as no number. The text
/// is whitespace-collapsed and trimmed first, and held to the same 40
/// characters and index of 40 at most.
fn parse_hash_numbered_label(raw: &str) -> Option<NumberedLabel> {
    let text = js::trim(&collapse_ws(raw)).to_string();
    if utf16_len(&text) > 40 {
        return None;
    }
    if hash_label_word(&text).is_some_and(|w| RANKING_WORDS.contains(&w.as_str())) {
        return None;
    }
    let index = parse_int(&HASH_LABEL_RE.captures(&text)?[1], 10);
    (index.is_finite() && index <= 40.0).then_some(NumberedLabel { index, text })
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/text_rules.rs`,
`crates/foundation/src/rules/text.rs`,
`crates/core/src/browser/text_collectors.rs`, `crates/html/src/adapters.rs`.
