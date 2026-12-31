---
id: hero-eyebrow-chip
name: Hero eyebrow / pill chip
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs, crates/foundation/src/rules/types.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/hero-eyebrow-chip.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Hero eyebrow / pill chip

## 1. The law

A tiny uppercase tracked label that sits directly above an oversized hero
headline is the default AI SaaS hero and is slop.

The check catches a label directly above an `h1` that is set at display size
when the label has one of three shapes:

- tracked caps, or
- an accent color at bold weight, or
- an accent dash prefix from a pseudo-element.

The category is `slop`. The severity is `warning`. The check matters because
this shape is the strongest marker of an unmodified generated hero, and the
label usually repeats a word the headline already carries.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `headingTag` | string | The tag of the headline. The check runs only when it is `h1`. |
| `headingText` | string | The headline text, for the message. |
| `headingFontSize` | number, px | The computed font size of the headline. |
| `headingInApplicationContext` | boolean | True when an ancestor has role tabpanel, dialog, or application, or is a `dialog`. |
| `siblingTag` | string | The tag of the element directly above the `h1`. |
| `siblingText` | string | The label text. |
| `siblingTextTransform` | string | The computed `text-transform`. |
| `siblingFontSize` | number, px | The label font size. |
| `siblingLetterSpacing` | number, px | The computed letter spacing. |
| `siblingFontWeight` | string | The computed `font-weight`. |
| `siblingColor` | string | The computed text color. |
| `siblingHasAccentDashPseudo` | boolean | True when the label draws an accent dash through a `::before` or `::after`. |
| `siblingHoldsTime` | boolean | True when the label is, or holds, a `time` element. |

The check needs the letter spacing and the font size of the label. A surface
that cannot supply a computed letter spacing cannot run the tracked-caps test.

## 3. Extraction

### 3.1 Live server

Get the HyperText Transfer Protocol (HTTP) response bytes and the linked CSS.
Parse them with `html5ever` (or the `scraper` wrapper) and `cssparser`. Read
each `h1` element and its previous element sibling. Read `font-size`,
`letter-spacing`, `font-weight`, `color`, and `text-transform` from the
cascaded style of both elements. Look for a dash pseudo-element on the label.
The static engine cannot resolve an em letter spacing to pixels from raw text
alone; it resolves lengths against the font size.

### 3.2 Live browser

Read the Document Object Model (DOM) and computed style through the browser
Application Programming Interface (API). For each `h1`, read
`getComputedStyle` on the headline and on the previous element sibling. The
properties are `fontSize`, `letterSpacing`, `fontWeight`, `color`, and
`textTransform`. The in-page probe reads the same values and snapshots them.
The browser engine also asks `label_type_element`: the element that holds the
label text, up to three levels down, so a chip whose text sits in an inner
`span` is read on that span.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` and `selectors` to find each
`h1` and its previous element sibling. Build the author cascade with
`cssparser`. Read the same six values from the cascade. The static read cannot
prove the rendered letter spacing in pixels when the author wrote an em value;
the adapter resolves it against the font size. It cannot prove layout at all.

### 3.4 Mobile, Kotlin, or Swift file

This rule is web-only. It reads a label directly above an `h1` in the document
flow. A native screen has no document heading order of that kind, and a
declared SwiftUI `Font` or Jetpack Compose `TextStyle` carries no "directly
above an `h1`" relation. Write `not-applicable` for `ios`, `android`, `kotlin`,
`swift`, `react-native`, and `flutter`, and say why in `notes`.

## 4. Evaluation

Run the gates in order. A gate that fails stops the check.

1. The headline tag is `h1`.
2. The headline is not in an application context.
3. The headline font size is at least 48px.
4. A previous element sibling exists and is not a heading tag.
5. The label text length is 2 to 60 UTF-16 code units.
6. The label font size is greater than 0 and at most 14px.

Then classify the label. The check reports when at least one shape holds.

Tracked caps:

- The label is uppercase. It is uppercase when `text-transform` is
  `uppercase`, or when the text has capital letters and no lowercase letters.
- The label is not a dated meta line. A dated line is a label under the fixed
  floor that is, or holds, a `time` element, or whose text names a four-digit
  year from 1900 to 2099.
- The label is tracked. Tracked means the letter spacing is at least
  `HERO_EYEBROW_TRACKING_PX` (1.6px), or at least
  `HERO_EYEBROW_TRACKING_EM` (0.08) times the label font size when the engine
  passes that floor.

Accent bold:

- The label weight is at least 700, and the label color is an accent color.
  An accent color is one of:
  - `rgb()` where the largest channel minus the smallest is at least 40,
  - a hex color where the same spread is at least 40,
  - `oklch()` with chroma at least 0.05,
  - `hsl()` with saturation at least 20 percent.

Dash prefix:

- The label has an accent dash pseudo-element. The rule reads a `::before`
  or `::after` on the label that paints a short chromatic dash: a box 8 to
  80 px wide and 1 to 6 px tall, with a background colour whose alpha is
  0.1 or more and whose channel spread (maximum minus minimum) is 30 or
  more. The browser measures the pseudo-element's computed width, height,
  and background colour; the static engine reads the same box from the
  author cascade of the `::before` or `::after` rule.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `HERO_EYEBROW_TRACKING_PX` | 1.6 | Fixed tracking floor, in px. |
| `HERO_EYEBROW_TRACKING_EM` | 0.08 | Tracking floor, in em of the label size. |
| headline floor | 48.0 | Minimum hero font size, in px. |
| label ceiling | 14.0 | Maximum label font size, in px. |
| label length | 2 to 60 | UTF-16 code units. |
| bold floor | 700.0 | Minimum weight for the accent-bold shape. |

A pass is a headline with no qualifying label. A fail is one qualifying
label. There is no advisory tier for this check.

The pipeline:

```mermaid
flowchart LR
  A["Surface: h1 and previous sibling"] --> B["Inputs: sizes, tracking, case, color, dash"]
  B --> C["Law: tracked caps, accent bold, or dash prefix above a 48px h1"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

Use the input names from section 2. Run the gates in order; a gate that
fails stops the check.

1. `headingTag` is `h1`, `headingInApplicationContext` is false, and
   `headingFontSize >= 48.0`.
2. A previous element sibling exists, and `siblingTag` is not a heading tag.
3. `siblingText` has 2 to 60 UTF-16 code units, and `siblingFontSize` is
   above 0 and at most 14.0.
4. Classify the label. Report when at least one shape holds.
   - Tracked caps. The label is uppercase: `siblingTextTransform` is
     `uppercase`, or the text has capital letters and no lowercase letters.
     It is not a dated meta line (a label under the fixed floor that is, or
     holds, a `time` element, or whose text names a 1900-to-2099 year). It
     is tracked: `siblingLetterSpacing >= 1.6`, or, where the engine passes
     the em floor, `siblingLetterSpacing > 0` and
     `siblingLetterSpacing >= 0.08 * siblingFontSize - 1e-9`.
   - Accent bold. `siblingFontWeight >= 700`, and `siblingColor` is an
     accent colour: `rgb()` or hex with channel spread 40 or more, `oklch()`
     with chroma 0.05 or more, or `hsl()` with saturation 20 percent or
     more.
   - Dash prefix. `siblingHasAccentDashPseudo` is true: a `::before` or
     `::after` on the label paints an 8-to-80 px wide and 1-to-6 px tall
     dash with a background alpha of 0.1 or more and a channel spread
     (`max - min`) of 30 or more.
5. Tie-break: report the first shape in the order tracked-caps, accent-bold,
   dash-prefix. Report `values.style` accordingly.

## 5. Result JSON

```json
{
  "check": "hero-eyebrow-chip",
  "surface": "browser",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "hero-eyebrow-chip",
      "severity": "warning",
      "message": "eyebrow chip (tracked-caps) \"AI-NATIVE WORKFLOWS\" above h1 \"Eyebrow Above Hero\"",
      "selector": "h1",
      "file": "index.html",
      "line": 0,
      "snippet": "AI-NATIVE WORKFLOWS",
      "values": {
        "style": "tracked-caps",
        "headingFontSizePx": 88,
        "siblingFontSizePx": 12,
        "siblingLetterSpacingPx": 1.8
      },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

The `values.style` field is one of `tracked-caps`, `accent-bold`, or
`dash-prefix`.

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/hero-eyebrow-chip.html` holds 5 flag cases.

```html
<style>
  .eyebrow-classic {
    text-transform: uppercase;
    letter-spacing: 0.15em;
    font-size: 12px;
  }
  .hero { font-size: 88px; }
</style>
<div class="eyebrow-classic">AI-NATIVE WORKFLOWS</div>
<h1 class="hero">Eyebrow Above Hero</h1>
```

The label is uppercase. Its letter spacing is 0.15em at 12px, which is 1.8px,
above the 1.6px floor. It flags as `tracked-caps`.

Should pass. The same fixture holds pass cases.

```html
<style>
  .pass-eyebrow-no-tracking {
    text-transform: uppercase;
    letter-spacing: normal;
    font-size: 12px;
  }
  .hero { font-size: 88px; }
</style>
<div class="pass-eyebrow-no-tracking">NO TRACKING</div>
<h1 class="hero">Eyebrow Above Hero</h1>
```

The label is uppercase but not tracked. It does not flag.

Verified against: fixture `tests/fixtures/antipatterns/hero-eyebrow-chip.html`; golden `tests/oracle/golden/detect-fixture-json-hero-eyebrow-chip-html.json` (five hero-eyebrow-chip findings, plus incidental findings from other rules).

## 7. Source fidelity

The pure law is `check_hero_eyebrow` in
`crates/core/src/checks/rules.rs`. The constants live in
`crates/foundation/src/rules/types.rs`. The browser adapter is
`check_element_hero_eyebrow_dom` in
`crates/core/src/browser/element_checks.rs`. The static adapter is
`check_element_hero_eyebrow` in `crates/html/src/adapters.rs`. Both adapters
build the same `HeroEyebrowOpts` and call the same pure function.

`JS-PARITY`: the em floor (0.08) and the dated-meta exemption are Rust-engine
refinements. The source comments say the JavaScript contract keeps only the
fixed 1.6px floor and reads no `time` exemption. The recorded vectors pin the
JavaScript behavior. A JavaScript port that reports only on the fixed floor
matches the original; the Rust engines add the two refinements. The code is
embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult` for this check.
With no runner, run this Python script on an HTML file. It walks the tree
with the standard library `html.parser`, reads each `h1` and its previous
sibling, applies the gates on the declared inline styles, and prints the
`CheckResult`.

```python
#!/usr/bin/env python3
"""hero-eyebrow-chip fallback: check each h1's previous sibling label,
print the CheckResult. Stdlib html.parser only."""
import json
import re
import sys
from html.parser import HTMLParser

VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}
PROP = re.compile(r"([a-z-]+)\s*:\s*([^;]+)", re.I)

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
    m = re.match(r"hsl\([^,]*,\s*([0-9.]+)%", color, re.I)
    if m:
        return float(m.group(1)) >= 20.0
    return False

class EyebrowParser(HTMLParser):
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
        if t == "h1":
            node = self.stack.pop()
            parent = self.stack[-1] if self.stack else None
            if parent is not None and node in parent["children"]:
                i = parent["children"].index(node)
                if i > 0:
                    self.check(node, parent["children"][i - 1])
            return
        if self.stack[-1]["tag"] == t:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack:
            self.stack[-1]["text"] += data

    def check(self, h1, sib):
        hs = decls(h1["style"])
        heading_size = px(hs.get("font-size", ""))
        if heading_size is None or heading_size < 48.0:
            return
        ss = decls(sib["style"])
        text = sib["text"].strip()
        if not (2 <= len(text) <= 60):
            return
        sib_size = px(ss.get("font-size", ""))
        if sib_size is None or not (0.0 < sib_size <= 14.0):
            return
        transform = ss.get("text-transform", "").lower()
        upper = transform == "uppercase" or (any(c.isupper() for c in text) and not any(c.islower() for c in text))
        spacing = px(ss.get("letter-spacing", ""))
        spacing = spacing if spacing is not None else 0.0
        tracked = spacing >= 1.6 or (spacing > 0.0 and spacing >= sib_size * 0.08 - 1e-9)
        classic = upper and tracked
        weight = float(ss.get("font-weight", "400") or "400")
        bold = weight >= 700.0 and is_accent(ss.get("color", ""))
        if not classic and not bold:
            return
        style = "tracked-caps" if classic else "accent-bold"
        heading_text = h1["text"].strip()[:60]
        snippet = "eyebrow chip (%s) \"%s\" above h1 \"%s\"" % (style, text[:40], heading_text)
        self.findings.append({"style": style, "headingFontSizePx": round(heading_size),
                              "siblingFontSizePx": round(sib_size), "siblingLetterSpacingPx": spacing,
                              "snippet": snippet})

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    parser = EyebrowParser()
    parser.feed(text)
    result = {
        "check": "hero-eyebrow-chip", "surface": "html", "target": target,
        "status": "fail" if parser.findings else "pass", "severity": "warning",
        "findings": [{"check": "hero-eyebrow-chip", "severity": "warning",
                      "message": "eyebrow chip (%s) above the hero h1." % f["style"],
                      "selector": "h1", "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in parser.findings],
        "inputs": {}, "evidence": {},
        "notes": ["Declared inline styles only. The dash-prefix shape and the dated-meta exemption are not read here."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The probe cannot prove intent; it only proves the declared values. The
dash-prefix shape needs a pseudo-element read, so it is not applied here.

## 9. Limits

- An em letter spacing is resolved against the label font size; the static
  read cannot prove the final rendered pixels.
- A label whose uppercase letters come from `font-variant: small-caps` is not
  read as uppercase by this check. The kicker check reads small caps.
- The dated-meta exemption works only when the em floor is in use, so a dated
  line with letter spacing at or above 1.6px still flags.
- A hero headline at 47px passes the gate and is not read. The 48px floor is
  the source's definition of display size.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/foundation/src/rules/types.rs:418-438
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
// crates/core/src/checks/rules.rs:1846-1898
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
// crates/core/src/checks/rules.rs:1948-2026
/// JS: checks.mjs#checkHeroEyebrow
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
// crates/html/src/adapters.rs:1433-1475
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

The accent-dash pseudo-element rule, browser and static forms. `PSEUDOS`
is `["::before", "::after"]`. The static excerpt is `mark_pseudo_rule` from
`crates/html/src/cascade/build.rs`, trimmed at the accent-dash branch.

```rust
// crates/core/src/browser/element_checks.rs:3502-3524
/// JS: checks.mjs#domAccentDashPseudo(el)
pub fn dom_accent_dash_pseudo(dom: &dyn Dom, el: ElId) -> bool {
    for which in PSEUDOS {
        if !pseudo_present(dom, el, which) {
            continue;
        }
        let w = pseudo_px(dom, el, which, "width");
        let h = pseudo_px(dom, el, which, "height");
        if !(w >= 8.0 && w <= 80.0 && h >= 1.0 && h <= 6.0) {
            continue;
        }
        let Some(bg) = parse_rgb_or_any(&pseudo_str(dom, el, which, "backgroundColor")) else {
            continue;
        };
        if bg.alpha_or_one() < 0.1 {
            continue;
        }
        if spread(&bg) >= 30.0 {
            return true;
        }
    }
    false
}
```

```rust
// crates/html/src/cascade/build.rs:149-155,195-246
static PSEUDO_RULE_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"(?i)^(.+?){ws}*::?(?:before|after)$",
        ws = js::WS
    ))
    .expect("PSEUDO_RULE_RE")
});
```

```rust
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
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/foundation/src/rules/types.rs`,
`crates/core/src/browser/element_checks.rs`, `crates/html/src/adapters.rs`.
