---
id: kicker-above-heading
name: Kicker / eyebrow label above heading
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs, crates/core/src/checks/text_rules.rs
  adapters: crates/core/src/browser/text_collectors.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/kicker-above-heading.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Kicker / eyebrow label above heading

## 1. The law

A tiny tracked uppercase or small-caps label that sits as its own block
directly above a heading is banned outright, repeated or not.

The check catches a label directly above an `h1` to `h4`, or above an element
with `role="heading"` and `aria-level` 1 to 4, when the label is uppercase or
small caps, is tracked, and is smaller than the heading by the source's scale.

The category is `slop`. The severity is `warning`. The check matters because
a generated kicker never earns its place. The heading already carries the
weight.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `headingLevel` | number | The heading level, 1 to 4. |
| `headingText` | string | The heading text, for the message. |
| `headingFontSize` | number, px | The computed heading font size. |
| `kickerTag` | string | The label tag. |
| `kickerText` | string | The label text. |
| `kickerTextTransform` | string | The computed `text-transform`. |
| `kickerFontVariant` | string | `font-variant` plus `font-variant-caps`. |
| `kickerFontSize` | number, px | The label font size. |
| `kickerLetterSpacing` | number, px | The computed letter spacing. |

The check needs the label font size and letter spacing. A surface that cannot
supply them cannot run the size and tracking gates.

## 3. Extraction

### 3.1 Live server

Get the HTTP response bytes and the linked CSS. Parse with `html5ever` (or the
`scraper` wrapper) and `cssparser`. Find each heading that matches
`h1, h2, h3, h4, [role="heading"]` and read its previous element sibling as
the candidate label. Read `font-size`, `letter-spacing`, `text-transform`,
`font-variant`, and `font-variant-caps` from the cascade of both elements.

### 3.2 Live browser

Read the DOM and computed style through the browser API. Find the same
headings and their previous siblings. The properties are `fontSize`,
`letterSpacing`, `textTransform`, `fontVariant`, and `fontVariantCaps`. The
browser engine also reads `label_type_element`: the element that holds the
label text, up to three levels down. It reads `label_before_heading` to find
the label and its wrapper depth, and `label_near_heading` to keep the label
within 96 px of the heading, and `label_beside_heading` to drop a label beside
the heading rather than above it.

### 3.3 HTML or SVG file

Parse with `html5ever`. Use `scraper` and `selectors` to find the headings
and their previous siblings. Build the author cascade with `cssparser` and
read the same values. The static read cannot prove rendered tracking in
pixels; the adapter resolves an em value against the label font size. It
cannot prove layout.

### 3.4 Mobile, Kotlin, or Swift file

This rule is web-only. It reads document flow, where a label is its own block
directly above a heading. A SwiftUI `Text` above another `Text` has no
document heading level and no computed letter spacing in the web sense. Write
`not-applicable` for `ios`, `android`, `kotlin`, `swift`, `react-native`, and
`flutter`, and say why in `notes`.

## 4. Evaluation

Run the gates in `is_kicker_candidate`. A gate that fails drops the candidate.

1. The heading level is 1 to 4.
2. The heading text is not empty and is at least 3 UTF-16 code units, and is
   not a slash path like `/docs/start`.
3. The heading font size is at least 20px.
4. The label tag is one of `p`, `span`, `div`, `small`, and is not a heading.
5. The label text is 2 to 34 UTF-16 code units.
6. The label text is not "Step N", not a bare one- or two-digit number, not
   meta text (`·`, `•`, `|`, a `/` or `>` separator, or a year), and not
   document numbering (`§`, a dotted index, "Section 1", "Chapter One").
7. The label is uppercase, typed all caps, or small caps.
8. The label font size is greater than 0 and at most
   `label_size_ceiling(headingFontSize, KICKER_BASE_MAX_PX)`.
9. The letter spacing is at least the label font size times 0.06.

The size ceiling is:

```
label_size_ceiling(heading, base) = max(base, min(heading * 0.45, 16.0))
```

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `KICKER_BASE_MAX_PX` | 14.0 | Fixed label ceiling, in px. |
| `LABEL_HEADING_SIZE_RATIO` | 0.45 | Label size share of the heading size. |
| `LABEL_MAX_PX` | 16.0 | Absolute label ceiling, in px. |
| tracking floor | 0.06 | Em of the label size. |
| heading floor | 20.0 | Minimum heading font size, in px. |
| label length | 2 to 34 | UTF-16 code units. |

The collector also drops headings and labels under `KICKER_SKIP_SELECTOR`,
headings in an application context, and labels beside the heading rather
than above it. The exact `KICKER_SKIP_SELECTOR` list is:

`nav, form, table, thead, tbody, tfoot, figure, figcaption, ol, ul, li,
[role="navigation"], [aria-label*="breadcrumb" i], [class*="breadcrumb" i],
[aria-hidden="true"], [data-impeccable-allow-kickers]`

A heading or label inside one of those is skipped. The card-context
exclusion is `is_kicker_card_context`: the nearest ancestor of the heading
that matches `article, button, a, li, [role="listitem"], [role="option"]`
(`KICKER_CARD_CONTEXT_SELECTOR`). The label is a card's own metadata, not a
kicker, when that ancestor contains the label. In the browser the ancestor
must also not be page-scale: an ancestor taller than 2 viewports (the
`KICKER_CARD_MAX_VIEWPORTS` limit) is the page's frame, not a card. The
browser adds a second card test, `kicker_in_painted_card`, for a card drawn
as a box around an h3-or-lower title. It is true when the heading level is
3 or 4 (an `h3` or `h4`, or a `role="heading"` with `aria-level` 3 or 4)
and, walking the heading's ancestors up to but not past `body`, the nearest
ancestor drawn as a card by `is_card_like_dom` is shorter than one viewport
and contains the label. `is_card_like_dom` reads the computed box: the
element is a card when it casts a shadow or is rounded, and either paints a
boundary on at least three sides (a border, or a shadow that reaches past
the box there) or paints a fill that differs from the surface under it
by more than 3 in one channel. A heading at display size (font size 24 px
or more, the
`LEADING_DISPLAY_TYPE_PX` floor) still counts only when the label is pinned
to that card as a badge (`kicker_is_badge`): `position: absolute`, and
either its box top reaches to within 2 px of the card's top, or its
background colour paints at alpha 0.9 or more (`BADGE_MIN_FILL_ALPHA`) and
differs from the card's fill by more than 3 in one channel.

A pass is a heading with no qualifying label. A fail is one qualifying label.
There is no advisory tier for this check.

The pipeline:

```mermaid
flowchart LR
  A["Surface: heading and previous sibling"] --> B["Inputs: level, sizes, tracking, case, variant"]
  B --> C["Law: tiny tracked uppercase or small-caps label above h1-h4"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

Use the input names from section 2. A gate that fails drops the candidate.

1. `headingLevel` is 1 to 4.
2. `headingText` is not empty, is at least 3 UTF-16 code units, and is not a
   slash path such as `/docs/start`.
3. `headingFontSize >= 20.0`.
4. `kickerTag` is `p`, `span`, `div`, or `small`, and is not a heading tag.
5. `kickerText` is 2 to 34 UTF-16 code units.
6. `kickerText` is not `Step N`, not a bare one- or two-digit number, not
   meta text (`·`, `•`, `|`, a `/` or `>` separator, or a 1900-to-2099
   year), and not document numbering (`§`, a dotted index, `Section 1`,
   `Chapter One`, and kin).
7. The label is uppercase: `kickerTextTransform` is `uppercase`, the text is
   typed all caps, or `kickerFontVariant` contains `small-caps`.
8. `kickerFontSize > 0` and
   `kickerFontSize <= max(14.0, min(headingFontSize * 0.45, 16.0))`.
9. `kickerLetterSpacing >= kickerFontSize * 0.06`.
10. Exclusions: drop a heading or label inside any element that matches
    `KICKER_SKIP_SELECTOR` (`nav, form, table, thead, tbody, tfoot,
    figure, figcaption, ol, ul, li, [role="navigation"],
    [aria-label*="breadcrumb" i], [class*="breadcrumb" i],
    [aria-hidden="true"], [data-impeccable-allow-kickers]`), in an
    application context (`[role="tabpanel"], [role="dialog"],
    [role="application"], dialog`), or beside the heading rather than above
    it. The beside test is browser-only and measures rectangles: take the
    label type box (the label, or the one child that holds its text, at
    most 3 levels down) and the heading box. Drop the label when the label
    type box starts at or below the heading's bottom
    (`labelTop >= headingBottom - 1.0`), or when it lies wholly to one side
    of the heading (`labelRight <= headingLeft + 1.0` or
    `labelLeft >= headingRight - 1.0`) and its bottom is more than half its
    own height below the heading's top
    (`labelBottom > headingTop + labelHeight / 2.0`). A label box with no
    area is not measured and keeps the candidate. Drop a label that
    `is_kicker_card_context` reads as a card's own metadata: the heading's
    nearest ancestor matching `article, button, a, li, [role="listitem"],
    [role="option"]` contains the label, and, in the browser, that ancestor
    is at most 2 viewports tall. Drop a label that the browser-only
    `kicker_in_painted_card` test reads as a card's own metadata: the
    heading level is 3 or 4, and the heading's nearest ancestor drawn as a
    card by `is_card_like_dom` (walking up to but not past `body`) is
    shorter than one viewport and contains the label. At display size
    (heading font size 24 px or more, the `LEADING_DISPLAY_TYPE_PX` floor)
    this drop needs the label pinned to that card as a badge
    (`kicker_is_badge`): `position: absolute`, and either its box top
    reaches to within 2 px of the card's top, or its background colour
    paints at alpha 0.9 or more (`BADGE_MIN_FILL_ALPHA`) and differs from
    the card's fill by more than 3 in one channel. Hand a tracked label
    over a display `h1` (size 48 or more) to hero-eyebrow-chip.

Fail when a candidate survives every gate. There is no advisory tier.

The hero handoff. A label above a display `h1` belongs to hero-eyebrow-chip,
and is dropped from this check, exactly when the heading tag is `h1`, the
heading font size is at least 48 px, and one of two tracking gates holds:
the label letter spacing is at least `HERO_EYEBROW_TRACKING_PX` (1.6 px),
or the label font size is 14 px or less and the label passes
`hero_eyebrow_tracked` at `HERO_EYEBROW_TRACKING_EM` (0.08) and
`check_element_hero_eyebrow`. `hero_eyebrow_tracked(letter_spacing_px,
font_size_px, floor_em)` is true when the spacing is 1.6 px or more, or,
when a floor is supplied and the size is above 0, when the spacing is above
0 and at least the size times the floor minus 1e-9. `check_element_hero_eyebrow`
reads the `h1`'s previous sibling and calls `check_hero_eyebrow`, which
needs the sibling to not be a heading, the sibling text to be 2 to 60
UTF-16 code units, and the sibling font size to be above 0 and 14 px or
less. Its case predicate is `text-transform: uppercase`, or typed all caps
(the text has an ASCII uppercase letter and no ASCII lowercase letter);
small caps do not count. Under the fixed 1.6 px floor a dated meta line
(a `<time>`, or text naming a year) is not an eyebrow. The label then must
be tracked caps, accent bold (weight 700 or more in an accent colour), or
dash-prefixed. A label that fails any part of that gate stays with
kicker-above-heading. In the browser the em-floor branch also needs the
label to be the `h1`'s own previous sibling, not a wrapper climb
(`label_before_heading` levels 0).

The accent test. `is_accent_color(css_color)` is true only when the colour
has visible chroma:

- `rgb(...)` or `rgba(...)` with three integer channels: the channel spread
  `max(r, g, b) - min(r, g, b)` is 40 or more. The alpha is not read.
- a `#hex` of 3, 4, 6, or 8 digits: a 3- or 4-digit value is doubled to 6
  digits and a 6- or 8-digit value keeps its first 6, then the channel
  spread is 40 or more.
- `oklch(...)`: the second number (the chroma) is 0.05 or more.
- `hsl(...)` or `hsla(...)`: the saturation percent is 20 or more.
- Anything else, including `var(...)` and colour names, is not an accent.

The dash test. `sibling_has_accent_dash_pseudo` is a boolean that says the
sibling paints a short chromatic dash through its own `::before` or
`::after` pseudo. In the static engine it is
`StaticDocument::has_accent_dash_pseudo`, set by the pseudo pre-pass
`mark_pseudo_rule`: a `::before` or `::after` rule whose pseudo has width 8
to 80 px and height 1 to 6 px, and a background colour that parses to a
colour with alpha 0.1 or more and channel spread 30 or more. The browser
passes the same flag in as `siblingHasAccentDashPseudo`.

## 5. Result JSON

```json
{
  "check": "kicker-above-heading",
  "surface": "browser",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "kicker-above-heading",
      "severity": "warning",
      "message": "kicker \"Features\" above h2 \"Everything you need\"",
      "selector": "section",
      "file": "index.html",
      "line": 0,
      "snippet": "Features",
      "values": {
        "headingTag": "h2",
        "headingText": "Everything you need",
        "kickerText": "Features"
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
`tests/fixtures/antipatterns/kicker-above-heading.html` holds 15 flag
findings.

```html
<style>
  .kicker {
    text-transform: uppercase;
    letter-spacing: 0.1em;
    font-size: 12px;
  }
  h2 { font-size: 32px; }
</style>
<p class="kicker">Features</p>
<h2>Everything you need</h2>
```

The label is uppercase. Its letter spacing is 0.1em at 12px, which is 1.2px,
above the 0.72px floor (12 times 0.06). The label is 12px, under the ceiling
for a 32px heading (max(14, min(14.4, 16)) is 14.4). It flags.

Should pass. The fixture
`tests/fixtures/antipatterns/kicker-above-heading-beside.html` is the pass
counterpart. A label beside the heading, not above it, does not flag. A dated
meta line does not flag.

```html
<p class="kicker">Sep 2, 2026</p>
<h2>Everything you need</h2>
```

The label text names a year, so the meta-text gate drops it.

Verified against: fixture `tests/fixtures/antipatterns/kicker-above-heading.html`; golden `tests/oracle/golden/detect-fixture-json-kicker-above-heading-html.json` (15 kicker-above-heading findings, plus incidental findings from other rules).

## 7. Source fidelity

The pure law is `is_kicker_candidate` in
`crates/core/src/checks/text_rules.rs`, and `check_kicker_above_heading` in
`crates/core/src/checks/rules.rs` turns candidates into findings. The browser
collector is `collect_kicker_candidates_with_elements` and
`check_kicker_above_heading_dom` in
`crates/core/src/browser/text_collectors.rs`. The browser's position tests
are `label_before_heading`, `label_near_heading`, `label_beside_heading`,
and `label_type_element` in the same file. The static collector is
`collect_kicker_candidates` in `crates/html/src/adapters.rs`. All three share
the same pure gates and constants.

A label above a display `h1` that `hero-eyebrow-chip` reports is handed to
that rule and not repeated here. The handoff gate is: heading tag `h1`,
heading font size at least 48px, and either letter spacing at or above 1.6px,
or a label at 14px or less that the hero rule reports. The code is embedded
in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
run this Python script on an HTML file. It walks the tree with the standard
library `html.parser`, reads each heading's previous sibling, applies the
gates on the declared inline styles, and prints the `CheckResult`.

```python
#!/usr/bin/env python3
"""kicker-above-heading fallback: check each heading's previous sibling
label, print the CheckResult. Stdlib html.parser only."""
import json
import re
import sys
from html.parser import HTMLParser

VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}
PROP = re.compile(r"([a-z-]+)\s*:\s*([^;]+)", re.I)
META = re.compile(r"[·•|]|\s[/›»>]\s|\b(19|20)\d{2}\b")
DOC_NUM = re.compile(r"^(§|\d+(\.\d+)+|(section|article|clause|appendix|exhibit|schedule|chapter|part|rule|title)\s+([0-9ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve))", re.I)
STEP = re.compile(r"^step\s*\d+", re.I)
TWO_DIGITS = re.compile(r"^\d{1,2}$")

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

def ceiling(heading):
    return max(14.0, min(heading * 0.45, 16.0))

class KickerParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.findings = []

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
        if t in ("h1", "h2", "h3", "h4"):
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

    def check(self, heading_tag, heading, kicker):
        hs = decls(heading["style"])
        heading_size = px(hs.get("font-size", ""))
        if heading_size is None or heading_size < 20.0:
            return
        heading_text = heading["text"].strip()
        if len(heading_text) < 3 or re.match(r"^/[0-9A-Za-z_-]+", heading_text):
            return
        ks = decls(kicker["style"])
        text = kicker["text"].strip()
        if not (2 <= len(text) <= 34):
            return
        if STEP.match(text) or TWO_DIGITS.match(text) or META.search(text) or DOC_NUM.match(text):
            return
        variant = (ks.get("font-variant", "") + " " + ks.get("font-variant-caps", "")).lower()
        upper = (ks.get("text-transform", "").lower() == "uppercase"
                 or (any(c.isupper() for c in text) and not any(c.islower() for c in text))
                 or "small-caps" in variant)
        if not upper:
            return
        size = px(ks.get("font-size", ""))
        if size is None or not (0.0 < size <= ceiling(heading_size)):
            return
        spacing = px(ks.get("letter-spacing", "")) or 0.0
        if spacing < size * 0.06:
            return
        snippet = "kicker \"%s\" above %s \"%s\"" % (text[:40], heading_tag, heading_text[:60])
        self.findings.append({"headingTag": heading_tag, "headingText": heading_text[:60],
                              "kickerText": text[:40], "snippet": snippet})

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    parser = KickerParser()
    parser.feed(text)
    result = {
        "check": "kicker-above-heading", "surface": "html", "target": target,
        "status": "fail" if parser.findings else "pass", "severity": "warning",
        "findings": [{"check": "kicker-above-heading", "severity": "warning",
                      "message": "kicker \"%s\" above %s \"%s\"" % (f["kickerText"], f["headingTag"], f["headingText"]),
                      "selector": f["headingTag"], "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in parser.findings],
        "inputs": {}, "evidence": {},
        "notes": ["Declared inline styles only. Skip-selector, application-context, beside-heading, and hero handoff exclusions are not applied here."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The probe cannot prove the rendered label position; it proves the declared
values.

## 9. Limits

- A label placed above the heading only by CSS positioning is not read; the
  rule reads the document previous sibling.
- The 0.06em tracking floor is per the source. A label that is uppercase and
  tracked at less than 0.06em of its size passes.
- The static read cannot prove that a label renders on its own block line
  above the heading.
- Small caps are read from `font-variant` and `font-variant-caps`; a browser
  that computes a different spelling of small caps may not match.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The skip and card-context selectors, `is_kicker_card_context` in both
engine forms, the browser's `kicker_in_painted_card` card test, and the hero
handoff helpers `is_accent_color` and the accent-dash pseudo marking are
embedded below.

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
// crates/core/src/browser/text_collectors.rs:73-144
/// Whether `kicker` sits in the card that holds `heading`: the nearest
/// ancestor of the heading drawn as a card (a boundary of its own, read from
/// the computed box), shorter than the viewport, whatever its tag. A label in
/// a card beside its title is the card's metadata, as it is in an `article`
/// or `li` card: aina-tech.io's white press card names its source ("The
/// Future Media") over its 20px h3 headline in a `div`. Only a card title
/// counts: an h3 or lower set under display size. A section's own heading in
/// a painted panel (redoubt.agency's h2 in the hero's side panel,
/// vestra.ai's 40px h3 across a feature band) keeps its eyebrow reported.
///
/// A label pinned to the card as a badge (absolutely positioned) is the
/// card's own at any title size: void5.lovable.app's "Most popular"
/// straddles the top edge of its pricing card over a 24px h3.
fn kicker_in_painted_card(dom: &dyn Dom, heading: ElId, kicker: ElId) -> bool {
    if kicker_heading_level(dom, heading) < 3.0 {
        return false;
    }
    let display_size = font_size_of(dom, heading) >= LEADING_DISPLAY_TYPE_PX;
    let viewport = {
        let h = dom.inner_height();
        if num_truthy(h) {
            h
        } else {
            800.0
        }
    };
    let body = dom.body();
    let mut cur = dom.parent(heading);
    while let Some(c) = cur {
        if Some(c) == body {
            return false;
        }
        if super::page_checks::is_card_like_dom(dom, c) {
            return dom.rect(c).height < viewport
                && dom.contains(c, kicker)
                && (!display_size || kicker_is_badge(dom, kicker, c));
        }
        cur = dom.parent(c);
    }
    false
}

/// Whether `kicker` is pinned to `card` as a badge: absolutely positioned,
/// out of the flow the heading sits in, and set on the card's top edge (its
/// box reaching to within 2px of the card's top or across it:
/// void5.lovable.app's `-top-3` "Most popular") or painted in a fill of its
/// own apart from the card's. An eyebrow placed absolutely inside the
/// card's padding, in the card's colour, is still an eyebrow. A filled pill
/// in flow is not enough either: integroai.tech sets its "What we do"
/// eyebrow as an amber pill over a card's 24px title, and quoin.ai's
/// "Early-adopter rate" pill in an offer panel has the same shape, so the
/// in-flow pill keeps the size test.
fn kicker_is_badge(dom: &dyn Dom, kicker: ElId, card: ElId) -> bool {
    if dom.style(kicker, "position") != "absolute" {
        return false;
    }
    let (k, c) = (dom.rect(kicker), dom.rect(card));
    let on_top_edge = k.all_finite() && c.all_finite() && k.top <= c.top + 2.0 && k.bottom > c.top - 2.0;
    let own_fill = crate::color::parse_any_color(Some(&dom.style(kicker, "backgroundColor")))
        .filter(|f| f.alpha_or_one() >= BADGE_MIN_FILL_ALPHA)
        .is_some_and(|f| {
            let card_fill = crate::color::parse_any_color(Some(&dom.style(card, "backgroundColor")));
            card_fill.map_or(true, |cf| {
                (f.r - cf.r).abs() > 3.0 || (f.g - cf.g).abs() > 3.0 || (f.b - cf.b).abs() > 3.0
            })
        });
    on_top_edge || own_fill
}

/// The fill alpha a badge has to paint to read as its own colour
/// ([`kicker_is_badge`]).
const BADGE_MIN_FILL_ALPHA: f64 = 0.9;
```

The browser position tests: how the collector finds the label, how far it
may climb, and the exact rectangle rule that keeps a label above the heading
and drops one beside or under it.

```rust
// crates/core/src/browser/text_collectors.rs:836-939
/// How many wrappers a label collector climbs when the heading leads its
/// wrapper. Framer nests a card heading four single-child boxes deep.
pub const LABEL_CLIMB_LEVELS: usize = 4;

/// The widest gap a label may leave to its heading once the collector has
/// climbed past a wrapper: the label has to sit just above or just before it.
pub const LABEL_CLIMBED_MAX_GAP_PX: f64 = 96.0;

/// A label candidate and how many wrappers the collector climbed to reach it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LabelBefore {
    pub label: ElId,
    pub levels: usize,
}

/// The element a label before `heading` would be: its previous element
/// sibling, or, while the heading (then each wrapper above it) is the first
/// element child of its parent, that wrapper's previous element sibling, at
/// most [`LABEL_CLIMB_LEVELS`] wrappers up. `body` and `html` end the climb.
pub fn label_before_heading(dom: &dyn Dom, heading: ElId) -> Option<LabelBefore> {
    let mut current = heading;
    for levels in 0..=LABEL_CLIMB_LEVELS {
        if let Some(label) = dom.previous_element_sibling(current) {
            return Some(LabelBefore { label, levels });
        }
        let parent = dom.parent(current)?;
        if Some(parent) == dom.body() || Some(parent) == dom.document_element() {
            return None;
        }
        current = parent;
    }
    None
}

/// Whether `label` sits just above or just before `heading`: it does not start
/// below the heading, and the gap between the two boxes is at most
/// [`LABEL_CLIMBED_MAX_GAP_PX`]. A label with no box is not measured and does
/// not count.
pub fn label_near_heading(dom: &dyn Dom, label: ElId, heading: ElId) -> bool {
    let l = dom.rect(label);
    let h = dom.rect(heading);
    if l.width <= 0.0 || l.height <= 0.0 || h.width <= 0.0 || h.height <= 0.0 {
        return false;
    }
    if l.top >= h.bottom {
        return false;
    }
    let gap = (h.top - l.bottom).max(h.left - l.right).max(0.0);
    gap <= LABEL_CLIMBED_MAX_GAP_PX
}

/// Whether the box that sets a label's text (`label_type`, from
/// [`label_type_element`]) sits beside `heading` or under it rather than
/// above it: it lies wholly to one side of the heading and does not end
/// above the heading's top by at least half its own height (cronwatch.dev's
/// "RUNS" column at the h2's own top, 40px to its left), or it starts at or
/// below the heading's bottom (pfgc.com's portrait caption in the next
/// column, whose 480px wrapper starts higher than the heading). A label with
/// no box is not measured and keeps the candidate.
///
/// The kicker collector's own test; [`label_near_heading`] is shared with
/// the numbered-label and hero-eyebrow rules and stays as it is.
pub fn label_beside_heading(dom: &dyn Dom, label_type: ElId, heading: ElId) -> bool {
    let l = dom.rect(label_type);
    let h = dom.rect(heading);
    if !l.all_finite() || !h.all_finite() {
        return false;
    }
    if l.width <= 0.0 || l.height <= 0.0 || h.width <= 0.0 || h.height <= 0.0 {
        return false;
    }
    if l.top >= h.bottom - 1.0 {
        return true;
    }
    let to_one_side = l.right <= h.left + 1.0 || l.left >= h.right - 1.0;
    to_one_side && l.bottom > h.top + l.height / 2.0
}

/// The element that sets a label's type: the label itself when it has text of
/// its own, else the one element child that holds its text, at most three
/// levels down. Framer sets an eyebrow's size, tracking and case on a `p`
/// inside a bare `div`, and a mono index often sits in a `span` inside a sized
/// column. A chip puts an icon beside its text span (redoubt.agency's flag
/// svg, uncoverroads.com's status dot): children that hold no text are the
/// chip's marks, and the one that holds the text sets the type. A wrapper
/// with two children that both hold text is read as itself.
pub fn label_type_element(dom: &dyn Dom, label: ElId) -> ElId {
    let mut el = label;
    for _ in 0..3 {
        if !clean_inline_text(dom, el).is_empty() {
            return el;
        }
        let children = dom.children(el);
        let mut with_text = children
            .iter()
            .copied()
            .filter(|&c| !js::trim(&dom.text_content(c)).is_empty());
        let (Some(only), None) = (with_text.next(), with_text.next()) else {
            return el;
        };
        el = only;
    }
    el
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
// crates/core/src/checks/text_rules.rs:28-71
/// JS: checks.mjs#KICKER_META_TEXT_RE (`/[·•|]|\s[\/›»>]\s|\b(19|20)\d{2}\b/`).
pub static KICKER_META_TEXT_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"[·•|]|{ws}[/›»>]{ws}|(?-u:\b)(19|20){d}{{2}}(?-u:\b)",
        ws = WS,
        d = D
    ))
    .expect("KICKER_META_TEXT_RE")
});

/// The year clause of [`KICKER_META_TEXT_RE`]: a four-digit year from 1900 to
/// 2099 standing as its own word, which marks a dated meta line ("Sep 2,
/// 2026", "Engineering / 2 September 2026").
pub static KICKER_META_YEAR_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(r"(?-u:\b)(19|20){d}{{2}}(?-u:\b)", d = D)).expect("KICKER_META_YEAR_RE")
});

/// JS: checks.mjs#KICKER_DOC_NUMBERING_RE (JS `/i`).
pub static KICKER_DOC_NUMBERING_RE: Lazy<Regex> = Lazy::new(|| {
    let words = [
        "section", "article", "clause", "appendix", "exhibit", "schedule", "chapter", "part",
        "rule", "title",
    ]
    .iter()
    .map(|w| ci(w))
    .collect::<Vec<_>>()
    .join("|");
    let numbers = [
        "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
        "twelve",
    ]
    .iter()
    .map(|w| ci(w))
    .collect::<Vec<_>>()
    .join("|");
    Regex::new(&format!(
        r"^(§|{d}+(\.{d}+)+(?-u:\b)|({words}){ws}+([0-9ivxlcIVXLC]+(?-u:\b)|{numbers})(?-u:\b))",
        d = D,
        ws = WS,
        words = words,
        numbers = numbers
    ))
    .expect("KICKER_DOC_NUMBERING_RE")
});
```

```rust
// crates/core/src/checks/text_rules.rs:150-209
/// JS: checks.mjs#isKickerCandidate.
pub fn is_kicker_candidate(o: &KickerCandidateInput) -> bool {
    re!(SLASH_PATH_RE, r"^/[0-9A-Za-z_-]+");
    re!(
        STEP_RE,
        format!(r"^{}{ws}*{d}+", ci("step"), ws = WS, d = D)
    );
    re!(TWO_DIGITS_RE, format!(r"^{d}{{1,2}}$", d = D));
    if !num_truthy(o.heading_level) || o.heading_level > 4.0 {
        return false;
    }
    if o.heading_text.is_empty() || utf16_len(o.heading_text) < 3 {
        return false;
    }
    let unquoted = strip_edge_quotes(o.heading_text);
    if SLASH_PATH_RE.is_match(js::trim(&unquoted)) {
        return false;
    }
    if !(o.heading_font_size >= 20.0) {
        return false;
    }
    if o.kicker_tag.is_empty() || HEADING_TAGS.contains(&o.kicker_tag) {
        return false;
    }
    if !["p", "span", "div", "small"].contains(&o.kicker_tag) {
        return false;
    }
    let kicker_len = utf16_len(o.kicker_text);
    if o.kicker_text.is_empty() || kicker_len < 2 || kicker_len > 34 {
        return false;
    }
    if STEP_RE.is_match(o.kicker_text) || TWO_DIGITS_RE.is_match(o.kicker_text) {
        return false;
    }
    if KICKER_META_TEXT_RE.is_match(o.kicker_text) {
        return false;
    }
    if KICKER_DOC_NUMBERING_RE.is_match(o.kicker_text) {
        return false;
    }

    let is_small_caps = o.kicker_font_variant.contains("small-caps");
    let has_upper = o.kicker_text.chars().any(|c| c.is_ascii_uppercase());
    let has_lower = o.kicker_text.chars().any(|c| c.is_ascii_lowercase());
    let is_uppercased =
        o.kicker_text_transform == "uppercase" || (has_upper && !has_lower) || is_small_caps;
    if !is_uppercased {
        return false;
    }
    if !(o.kicker_font_size > 0.0
        && o.kicker_font_size <= label_size_ceiling(o.heading_font_size, KICKER_BASE_MAX_PX))
    {
        return false;
    }
    let min_tracked_spacing = o.kicker_font_size * 0.06;
    if !(o.kicker_letter_spacing >= min_tracked_spacing) {
        return false;
    }
    true
}
```

```rust
// crates/core/src/checks/text_rules.rs:211-233
/// The size a kicker was always allowed, whatever the heading.
pub const KICKER_BASE_MAX_PX: f64 = 14.0;
/// The size a numbered label was always allowed, whatever the heading.
pub const NUMBERED_LABEL_BASE_MAX_PX: f64 = 13.0;
/// A label reads as a label beside a heading at most this share of the
/// heading's size: a 15px eyebrow over a 44px h2 is as small, relative to it,
/// as a 12px one over a 32px h2.
pub const LABEL_HEADING_SIZE_RATIO: f64 = 0.45;
/// The absolute cap on a label's size, whatever the heading: past it the text
/// is a subheading.
pub const LABEL_MAX_PX: f64 = 16.0;

/// The largest size a label beside a heading of `heading_font_size` may be:
/// the old fixed ceiling `base`, raised to [`LABEL_HEADING_SIZE_RATIO`] of the
/// heading where that is larger, and never past [`LABEL_MAX_PX`].
pub fn label_size_ceiling(heading_font_size: f64, base: f64) -> f64 {
    let relative = if heading_font_size.is_finite() && heading_font_size > 0.0 {
        heading_font_size * LABEL_HEADING_SIZE_RATIO
    } else {
        0.0
    };
    base.max(relative.min(LABEL_MAX_PX))
}
```

```rust
// crates/core/src/checks/rules.rs:2028-2042
/// JS: checks.mjs#checkKickerAboveHeading
pub fn check_kicker_above_heading(candidates: &[KickerCandidate]) -> Vec<RuleHit> {
    candidates
        .iter()
        .map(|c| {
            RuleHit::new(
                "kicker-above-heading",
                format!(
                    "kicker \"{}\" above {} \"{}\"",
                    c.kicker_text, c.heading_tag, c.heading_text
                ),
            )
        })
        .collect()
}
```

The static collector walks `h1, h2, h3, h4, [role="heading"]`, applies the
skip and application-context exclusions, reads the previous sibling, applies
the hero handoff, and calls the pure gates.

```rust
// crates/html/src/adapters.rs:208-298
pub fn collect_kicker_candidates(doc: &StaticDocument) -> Vec<KickerCandidate> {
    let mut candidates = Vec::new();
    for heading in doc.query_selector_all("h1, h2, h3, h4, [role=\"heading\"]") {
        let heading_level = kicker_heading_level(&heading);
        if !num_truthy(heading_level) || heading_level > 4.0 {
            continue;
        }
        if heading.closest(KICKER_SKIP_SELECTOR).is_some() {
            continue;
        }
        if heading
            .closest("[role=\"tabpanel\"], [role=\"dialog\"], [role=\"application\"], dialog")
            .is_some()
        {
            continue;
        }
        let Some(kicker) = heading.previous_element_sibling() else {
            continue;
        };
        if kicker.closest(KICKER_SKIP_SELECTOR).is_some() {
            continue;
        }
        if is_kicker_card_context(&heading, &kicker) {
            continue;
        }
        let heading_style = heading.style();
        let kicker_style = kicker.style();
        let heading_tag = heading.tag_lower();
        let heading_text = collapsed_text_content(&heading);
        let kicker_text = {
            let t = clean_inline_text(&kicker);
            if t.is_empty() {
                collapsed_text_content(&kicker)
            } else {
                t
            }
        };
        let heading_font_size = font_size_of(heading_style);
        let kicker_font_size = font_size_of(kicker_style);
        let kicker_letter_spacing =
            resolve_len_or_zero(sv(kicker_style, "letterSpacing"), kicker_font_size);
        let kicker_font_variant = format!(
            "{} {}",
            sv(kicker_style, "fontVariant"),
            sv(kicker_style, "fontVariantCaps")
        );
        if !is_kicker_candidate(&KickerCandidateInput {
            heading_level,
            heading_text: &heading_text,
            heading_font_size,
            kicker_tag: &kicker.tag_lower(),
            kicker_text: &kicker_text,
            kicker_text_transform: sv(kicker_style, "textTransform"),
            kicker_font_variant: &kicker_font_variant,
            kicker_font_size,
            kicker_letter_spacing,
        }) {
            continue;
        }
        // The hero rule takes a tracked label over a display h1, at eyebrow
        // size once its em floor is what counts. Under the fixed 1.6px floor
        // the label is handed off only where the hero rule reports it: that
        // rule reads case from text-transform and typed capitals (not
        // small-caps) and passes over a dated meta line, so a label it leaves
        // is kept here.
        if heading_tag == "h1"
            && heading_font_size >= 48.0
            && (kicker_letter_spacing >= 1.6
                || (kicker_font_size <= 14.0
                    && impeccable_core::checks::rules::hero_eyebrow_tracked(
                        kicker_letter_spacing,
                        kicker_font_size,
                        Some(impeccable_core::checks::rules::HERO_EYEBROW_TRACKING_EM),
                    )
                    && !check_element_hero_eyebrow(&heading, heading_style, "h1").is_empty()))
        {
            continue;
        }
        candidates.push(KickerCandidate {
            heading_tag,
            heading_text: strip_edge_quotes_slice(&heading_text, 60),
            kicker_text: slice_utf16_prefix(&kicker_text, 40),
        });
    }
    candidates
}

/// JS: checks.mjs#checkKickerAboveHeadingFromDoc(doc, win)
pub fn check_kicker_above_heading_from_doc(doc: &StaticDocument) -> Vec<RuleHit> {
    check_kicker_above_heading(&collect_kicker_candidates(doc))
}
```

```rust
// crates/foundation/src/rules/types.rs:419-437
/// The fixed tracking floor of the hero eyebrow's tracked-caps signature.
pub const HERO_EYEBROW_TRACKING_PX: f64 = 1.6;

/// The tracking, in em, at which an uppercase label reads as tracked caps
/// whatever its size: Tailwind's `tracking-widest` (0.1em) at 12px is 1.2px,
/// under the fixed floor, and it is the most common eyebrow setting
/// (redoubt.agency). kicker-above-heading's own floor is 0.06em.
pub const HERO_EYEBROW_TRACKING_EM: f64 = 0.08;

/// Whether `letter_spacing_px` at `font_size_px` is tracked caps for the hero
/// eyebrow: at least the fixed floor, or, where the engine passes one, at
/// least `floor_em` of the size.
pub fn hero_eyebrow_tracked(letter_spacing_px: f64, font_size_px: f64, floor_em: Option<f64>) -> bool {
    if letter_spacing_px >= HERO_EYEBROW_TRACKING_PX {
        return true;
    }
    match floor_em {
        Some(em) if font_size_px > 0.0 => letter_spacing_px > 0.0 && letter_spacing_px >= font_size_px * em - 1e-9,
        _ => false,
    }
}
```

```rust
// crates/core/src/checks/rules.rs:1949-2026
pub fn check_hero_eyebrow(opts: &HeroEyebrowOpts) -> Vec<RuleHit> {
    if opts.heading_tag != "h1" {
        return Vec::new();
    }
    if opts.heading_in_application_context {
        return Vec::new();
    }
    if !(opts.heading_font_size >= 48.0) {
        return Vec::new();
    }
    let sibling_tag = match opts.sibling_tag.as_deref() {
        None | Some("") => return Vec::new(),
        Some(t) => t,
    };
    if is_heading_tag(sibling_tag) {
        return Vec::new();
    }
    let text = js::trim(opts.sibling_text.as_deref().unwrap_or(""));
    let text_len = utf16_length(text);
    if text_len < 2 || text_len > 60 {
        return Vec::new();
    }
    if !(opts.sibling_font_size > 0.0 && opts.sibling_font_size <= 14.0) {
        return Vec::new();
    }
    let is_uppercased = opts.sibling_text_transform.as_deref() == Some("uppercase")
        || (text.bytes().any(|b| b.is_ascii_uppercase())
            && !text.bytes().any(|b| b.is_ascii_lowercase()));
    // The em floor reaches the common tracked setting of a blog's date line
    // (Tailwind's tracking-widest at 12px is 1.2px), so under the fixed
    // floor a dated line is the post's meta, not an eyebrow: a `<time>`, or
    // text naming a year. At the fixed floor and above nothing changes.
    let em_floor_only = opts.sibling_letter_spacing < HERO_EYEBROW_TRACKING_PX;
    let dated_meta = em_floor_only
        && (opts.sibling_holds_time || crate::checks::text_rules::KICKER_META_YEAR_RE.is_match(text));
    let is_classic_tracked = is_uppercased
        && !dated_meta
        && hero_eyebrow_tracked(
            opts.sibling_letter_spacing,
            opts.sibling_font_size,
            opts.sibling_tracking_floor_em,
        );

    let weight = {
        let n = match opts.sibling_font_weight.as_deref() {
            None => f64::NAN,
            Some(s) => string_to_number(s),
        };
        if num_truthy(n) {
            n
        } else {
            400.0
        }
    };
    let is_accent_bold =
        weight >= 700.0 && is_accent_color(opts.sibling_color.as_deref().unwrap_or(""));
    let is_dash_prefixed = opts.sibling_has_accent_dash_pseudo;
    if !is_classic_tracked && !is_accent_bold && !is_dash_prefixed {
        return Vec::new();
    }
    let heading_text_snippet =
        slice_utf16_start(js::trim(opts.heading_text.as_deref().unwrap_or("")), 60);
    let eyebrow_snippet = slice_utf16_start(text, 40);
    let style = if is_classic_tracked {
        "tracked-caps"
    } else if is_accent_bold {
        "accent-bold"
    } else {
        "dash-prefix"
    };
    vec![RuleHit::new(
        "hero-eyebrow-chip",
        format!(
            "eyebrow chip ({}) \"{}\" above {} \"{}\"",
            style, eyebrow_snippet, opts.heading_tag, heading_text_snippet
        ),
    )]
}
```

```rust
// crates/core/src/checks/rules.rs:1846-1898
// ─── isAccentColor ──────────────────────────────────────────────────────────
re!(
    ACCENT_RGB_STRICT,
    format!(r"rgba?\({WS}*({D}+){WS}*,{WS}*({D}+){WS}*,{WS}*({D}+)")
);
re!(ACCENT_HEX, format!(r"^#([0-9a-fA-F]{{3,8}}){B}"));
re!(ACCENT_OKLCH_HEAD, format!(r"^{}\(", ci("oklch")));
re!(ACCENT_NUMS, format!(r"{D}*\.{D}+|{D}+"));
re!(
    ACCENT_HSL,
    format!(r"{}[aA]?\({WS}*[0-9.]+{WS}*,{WS}*([0-9.]+)%", ci("hsl"))
);

/// JS: checks.mjs#isAccentColor
pub fn is_accent_color(css_color: &str) -> bool {
    if css_color.is_empty() {
        return false;
    }
    let s = js::trim(css_color);
    if let Some(m) = ACCENT_RGB_STRICT.captures(s) {
        let r = string_to_number(&m[1]);
        let g = string_to_number(&m[2]);
        let b = string_to_number(&m[3]);
        return (js::math_max3(r, g, b) - js::math_min3(r, g, b)) >= 40.0;
    }
    if let Some(m) = ACCENT_HEX.captures(s) {
        let raw = &m[1];
        let h: String = if raw.len() == 3 || raw.len() == 4 {
            let doubled: String = raw.chars().flat_map(|c| [c, c]).collect();
            doubled.chars().take(6).collect()
        } else {
            raw.chars().take(6).collect()
        };
        if h.len() == 6 {
            let r = parse_int(&h[0..2], 16);
            let g = parse_int(&h[2..4], 16);
            let b = parse_int(&h[4..6], 16);
            return (js::math_max3(r, g, b) - js::math_min3(r, g, b)) >= 40.0;
        }
    }
    if ACCENT_OKLCH_HEAD.is_match(s) {
        let nums: Vec<&str> = ACCENT_NUMS.find_iter(s).map(|m| m.as_str()).collect();
        if nums.len() >= 2 {
            let c = parse_float(nums[1]);
            return !c.is_nan() && c >= 0.05;
        }
    }
    if let Some(m) = ACCENT_HSL.captures(s) {
        let sat = parse_float(&m[1]);
        return !sat.is_nan() && sat >= 20.0;
    }
    false
}
```

```rust
// crates/html/src/adapters.rs:1434-1475
/// JS: checks.mjs#checkElementHeroEyebrow(el, style, tag, window, customPropMap)
pub fn check_element_hero_eyebrow(
    el: &StaticElement<'_>,
    style: &StyleValues,
    tag: &str,
) -> Vec<RuleHit> {
    if tag != "h1" {
        return Vec::new();
    }
    let Some(sibling) = el.previous_element_sibling() else {
        return Vec::new();
    };
    let sib_style = sibling.style();
    // customPropMap is null in the static engine: raw values pass through.
    let font_size_raw = sv(sib_style, "fontSize");
    let font_weight_raw = sv(sib_style, "fontWeight");
    let letter_spacing_raw = sv_opt(sib_style, "letterSpacing");
    let color_raw = sv(sib_style, "color");
    let heading_font_size_raw = sv_opt(style, "fontSize");
    let sibling_font_size = pf0(font_size_raw);
    check_hero_eyebrow(&HeroEyebrowOpts {
        heading_tag: tag.to_string(),
        heading_text: Some(el.text_content()),
        heading_font_size: resolve_hero_heading_size_px(heading_font_size_raw),
        heading_in_application_context: el
            .closest("[role=\"tabpanel\"], [role=\"dialog\"], [role=\"application\"], dialog")
            .is_some(),
        sibling_tag: Some(sibling.tag_lower()),
        sibling_text: Some(sibling.text_content()),
        sibling_text_transform: Some(sv(sib_style, "textTransform").to_string()),
        sibling_font_size,
        sibling_letter_spacing: match resolve_length_px(letter_spacing_raw, sibling_font_size) {
            Some(n) if num_truthy(n) => n,
            _ => 0.0,
        },
        sibling_font_weight: Some(font_weight_raw.to_string()),
        sibling_color: Some(color_raw.to_string()),
        sibling_has_accent_dash_pseudo: el.doc.has_accent_dash_pseudo(sibling.id()),
        sibling_tracking_floor_em: Some(impeccable_core::checks::rules::HERO_EYEBROW_TRACKING_EM),
        sibling_holds_time: sibling.tag_lower() == "time"
            || sibling.query_selector("time").is_some(),
    })
}
```

```rust
// crates/html/src/cascade/build.rs:195-246
/// The `::before` / `::after` rule pre-pass: mark base-selector matches whose
/// pseudo paints a short chromatic dash (`setAccentDashPseudo`) or a
/// full-cover opaque surface (`setPseudoSurface`).
fn mark_pseudo_rule(
    doc: &mut StaticDocument,
    rule: &CssRule,
    base_selector: &str,
    root_custom_props: &impeccable_core::checks::css_scan::CustomProps,
) {
    let mut decls: IndexMap<String, String> = IndexMap::new();
    for d in &rule.declarations {
        decls.insert(js::to_lower_case(&d.prop), d.value.clone());
    }
    let get = |k: &str| decls.get(k).map(|s| s.as_str());
    let first_of = |a: &str, b: &str| -> String {
        match get(a) {
            Some(v) if !v.is_empty() => v.to_string(),
            _ => get(b).unwrap_or("").to_string(),
        }
    };
    let w = css_length_to_px(&resolve_root(
        &first_of("width", "inline-size"),
        root_custom_props,
    ));
    let h = css_length_to_px(&resolve_root(
        &first_of("height", "block-size"),
        root_custom_props,
    ));
    if let (Some(w), Some(h)) = (w, h) {
        if (8.0..=80.0).contains(&w) && (1.0..=6.0).contains(&h) {
            let bg_raw = resolve_root(
                &first_of("background-color", "background"),
                root_custom_props,
            );
            let token = COLOR_TOKEN_RE.find(&bg_raw).map(|m| m.as_str().to_string());
            let c = parse_any_color(Some(token.as_deref().unwrap_or(&bg_raw)));
            if let Some(c) = c {
                let mx = js::math_max3(c.r, c.g, c.b);
                let mn = js::math_min3(c.r, c.g, c.b);
                if c.alpha_or_one() >= 0.1 && mx - mn >= 30.0 {
                    let ids: Vec<NodeId> = doc
                        .query_selector_all(base_selector)
                        .iter()
                        .map(|e| e.id())
                        .collect();
                    for id in ids {
                        doc.set_accent_dash_pseudo(id);
                    }
                }
            }
        }
    }
}
```

```rust
// crates/html/src/dom.rs:360-365
pub fn set_accent_dash_pseudo(&mut self, node: NodeId) {
    self.accent_dash.insert(node);
}
pub fn has_accent_dash_pseudo(&self, node: NodeId) -> bool {
    self.accent_dash.contains(&node)
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/checks/text_rules.rs`, `crates/foundation/src/rules/text.rs`,
`crates/core/src/browser/text_collectors.rs`, `crates/html/src/adapters.rs`.
