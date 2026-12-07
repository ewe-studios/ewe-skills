---
id: dark-glow
name: Glowing shadow accents
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/glow.html, tests/fixtures/antipatterns/contrast-surfaces.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Glowing shadow accents

## 1. The law

A zero-offset chromatic halo drawn as a `box-shadow` or `text-shadow` on any
background, or any coloured blurred shadow on a dark background, is the
default cool look of an Artificial Intelligence (AI) generated user
interface. The category is `slop`. The severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `boxShadow` | string | The computed `box-shadow` value, one or more layers. |
| `textShadow` | string | The computed `text-shadow` value, one or more layers. |
| `effectiveBg` | color or null | The background the shadow lands on, for the dark test and the lift test. |
| `opacity` | number, 0 to 1 | The element opacity that scales the shadow ink. |
| `elementSize` | width, height in px | The element box, browser only, for the scale test. |
| `surface` | color or null | The surface the shadow lands on, browser only, for the lift test. |
| `styleText` | string | The stylesheet text, for the file form. |

A surface that cannot measure layout passes `elementSize` as null and skips
the scale test.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `box-shadow` and
`text-shadow` declarations. The file form in section 4 runs over the
stylesheet text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
these computed values:

- `box-shadow`
- `text-shadow`
- `opacity`
- `el.getBoundingClientRect()` for the element box
- the resolved background the shadow lands on

The browser can also measure the surface lift and the lit area. The file
engines cannot.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared shadow values. State the limits: no layout, so the
element size and the surface stay unknown and the decision runs on the blur,
the spread, and the alpha alone. Scalable Vector Graphics (SVG) has `filter`
and `feDropShadow`, not `box-shadow`, so the check is `not-applicable` to SVG
filter glows.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a coloured shadow modifier.

- SwiftUI: `.shadow(color:radius:x:y:)`.
- Jetpack Compose: `Modifier.shadow(elevation, shape, ambientColor,
  spotColor)`.

A source read can find a coloured shadow declaration. It cannot prove the
rendered glow or the dark ground it lands on. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law, `check_glow` in `crates/core/src/checks/rules.rs`, reads each shadow
layer. A layer qualifies when all of these hold:

| Condition | Value |
|---|---|
| Colour chroma | Channel spread 30 or more. |
| Blur | More than 4 px. |
| Perceptibility | Extent `blur / 2 + spread` is more than 0, and `blur * colorAlpha * opacity` is 3 or more. |
| Scale, browser only | The lit ring around the box is at most 2 times the element area. |
| Lift, browser only | The surface lift is 20 or more in 0 to 255 channel units. |

The constants are `GLOW_MIN_STRENGTH_PX` (3.0), `GLOW_MAX_AREA_RATIO` (2.0),
and `GLOW_MIN_LIFT` (20.0) in the same file.

Then the form decides:

| Offset | Background | Finding text |
|---|---|---|
| Zero on both axes | Any background | `Zero-offset box-shadow glow (#hex)` or `Zero-offset text-shadow glow (#hex)` |
| Not zero | Dark, relative luminance under 0.1 | `Colored box-shadow glow (#hex) on dark background` or `Colored text-shadow glow (#hex) on dark background` |
| Not zero | Not dark | Pass |

The file form, `scan_css_text_for_glow` in
`crates/core/src/checks/css_scan.rs`, decides dark from the stylesheet text
through `css_text_has_dark_root_bg`, which reads three sources:

- A `background` or `background-color` declaration whose value is a dark
  hexadecimal (hex) colour: a six-digit hex whose leading channel is `00`
  to `23`, or a three-digit hex whose leading digit is `0` or `1`, or a
  plain `rgb()` value. The parsed colour must have relative luminance under
  0.1; a value that does not parse still counts dark when the pattern
  matched. A token named after a background, such as
  `--color-background: #0a0a0a`, is a custom property, not a background, and
  is not read.
- A Tailwind dark background class. The exact rule, `TW_DARK_BG_RE`, is a
  class token `bg-` plus one of `gray`, `slate`, `zinc`, `neutral`, or
  `stone`, plus a hyphen, plus either the shade `800` or a three-digit shade
  from `900` to `999` (a leading `9` and two digits), bounded on both sides
  by word boundaries so the class name is a whole token. `bg-slate-900`,
  `bg-neutral-800`, `bg-gray-950`, and `bg-zinc-925` match; `bg-red-900` and
  `bg-slate-700` do not.
- A `body`, `html`, or `:root` rule, or a `<body style="...">` attribute,
  whose `background` or `background-color` declaration resolves, after
  custom-property substitution, to a colour with alpha above 0.5 and
  relative luminance under 0.1.

A dark shadow cast darker than its surface in about its own hue is shade,
not light, and does not count.

Pass: no layer qualifies. Fail: one qualifying layer meets a form. There is
no advisory condition.

### Portable algorithm

Run this per shadow declaration, and per element in the browser. Use the
input names from section 2.

1. Read `boxShadow`, then `textShadow`. Skip a value that is empty or
   `none`.
2. Split the value into layers at commas outside parentheses. For each
   layer, in source order:
   a. Find the shadow colour: a colour function, a hex, or a named colour.
      If none parses, skip the layer.
   b. Read the lengths in order: offset x, offset y, blur, spread. A `rem`
      or `em` length multiplies by 16. A layer must have at least 3 lengths
      (x, y, blur).
   c. Chroma gate: the colour's channel spread, `max(r,g,b) - min(r,g,b)`,
      is 30 or more.
   d. Blur gate: `blur > 4.0`.
   e. Perceptibility gate: `extent = blur / 2 + spread` is above 0, and
      `blur * colorAlpha * opacity >= 3.0`. With no layout, stop here and
      treat the layer as perceptible.
   f. Scale gate, browser only: with `elementSize` known, the element area
      must be above 0 and the lit ring
      `(w + 2*extent) * (h + 2*extent) - w*h` must be at most `2.0 * w*h`.
   g. Lift gate, browser only: with a resolved `surface`, the surface lift
      is 20.0 or more. Lift is the sum over chromatic layers of
      `0.5 * colorAlpha * opacity * largest channel difference between the
      colour and the surface`, where a shade layer adds 0: a shade is an
      offset layer whose HSL lightness is under 0.25, darker than the
      surface, on a surface with chroma 30 or more, within 50 degrees of
      the surface's hue.
3. Form decision for the first layer that passes steps a to e (and f and g
   where the engine measures them):
   - Zero offset (`x == 0` and `y == 0`): fail with
     `Zero-offset box-shadow glow (#hex)` or `Zero-offset text-shadow glow
     (#hex)`.
   - Non-zero offset and a dark background (relative luminance under 0.1):
     fail with `Colored box-shadow glow (#hex) on dark background` or
     `Colored text-shadow glow (#hex) on dark background`.
   - Non-zero offset and not dark: pass.
4. Tie-break: the first qualifying layer in source order names the finding.
   `boxShadow` is scanned before `textShadow`.

## 5. Result JSON

```json
{
  "check": "dark-glow",
  "surface": "browser",
  "target": "src/Button.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "dark-glow",
      "severity": "warning",
      "message": "A chromatic shadow glow reads as the AI dark-mode accent.",
      "selector": ".btn",
      "file": "src/Button.tsx",
      "line": 0,
      "snippet": "Zero-offset box-shadow glow (#7c6af7)",
      "values": {
        "property": "box-shadow",
        "color": "#7c6af7",
        "offsetX": 0,
        "offsetY": 0,
        "blurPx": 20
      },
      "advisory": false
    }
  ],
  "inputs": {
    "boxShadow": "0 0 20px #7c6af7"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag:

```html
<button style="box-shadow: 0 0 20px #7c6af7">Primary</button>
```

Should flag on a dark page with an offset:

```html
<button style="box-shadow: 4px 4px 20px #22d3ee; background:#0b0d13">Primary</button>
```

Should pass, a neutral elevation shadow:

```html
<button style="box-shadow: 0 4px 12px rgba(0,0,0,0.15)">Primary</button>
```

```mermaid
flowchart LR
  A[surface] --> B[read box and text shadow]
  B --> C[colour chroma and blur and perceptibility]
  C --> D{zero offset or dark ground}
  D -->|yes| E[fail]
  D -->|no| F[pass]
```

Fixture: `tests/fixtures/antipatterns/glow.html`. The golden file
`detect-fixture-json-glow-html.json` reports 17 dark-glow findings. The
`contrast-surfaces.html` golden adds two.

Verified against: fixture `tests/fixtures/antipatterns/glow.html`; golden `tests/oracle/golden/detect-fixture-json-glow-html.json` (17 dark-glow findings). The `contrast-surfaces.html` golden adds two.

## 7. Source fidelity

Rust: `check_glow` and `glow_is_perceptible` in
`crates/core/src/checks/rules.rs`. The file scanner is
`scan_css_text_for_glow` in `crates/core/src/checks/css_scan.rs`. The text
engine analyzer is `analyze_dark_glow` in
`crates/detect/src/regex_matchers.rs`. The JavaScript is `checkGlow` and
`scanCssTextForGlow` in `checks.mjs`. The constants must stay the same on
both sides. No `JS-PARITY` mark is needed. The code is embedded in
section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, run this Python script on an HTML or CSS
file. It scans the shadow declarations, applies the layer gates and the
dark-page form, and prints the `CheckResult`. It uses the standard library
`re` only. The script decides the dark page from the stylesheet text and
skips the browser-only scale and lift tests.

```python
#!/usr/bin/env python3
"""dark-glow fallback: scan box-shadow/text-shadow declarations in CSS text,
apply the layer gates and the dark-page form, print the CheckResult."""
import json
import re
import sys

DECL = re.compile(r"(?<!-)(box-shadow|text-shadow)\s*:\s*([^;{}]+)", re.I)
LEN = re.compile(r"(-?\d*\.?\d+)(px|rem|em)?")
HEX = re.compile(r"^#([0-9a-fA-F]{3,8})$")

def parse_color(tok):
    t = tok.strip()
    if t.lower() == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    m = HEX.match(t)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c + c for c in h)
        if len(h) == 8:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16) / 255.0)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
    m = re.match(r"rgba?\(([^)]*)\)", t, re.I)
    if m:
        parts = [p.strip() for p in re.split(r"[,/]", m.group(1))]
        if len(parts) >= 3:
            a = 1.0
            if len(parts) >= 4:
                p = parts[3]
                a = (float(p.rstrip("%")) / 100.0) if p.endswith("%") else float(p)
            return (float(parts[0]), float(parts[1]), float(parts[2]), a)
    return None

def find_color(layer):
    for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", layer):
        c = parse_color(m.group())
        if c is not None:
            return c, m.start(), m.end()
    return None, None, None

def lengths(layer, span):
    s = (layer[:span[0]] + " " + layer[span[1]:]) if span is not None else layer
    out = []
    for m in LEN.finditer(s):
        v = float(m.group(1))
        if m.group(2) in ("rem", "em"):
            v *= 16.0
        out.append(v)
    return out

def chroma(c):
    return max(c[0], c[1], c[2]) - min(c[0], c[1], c[2])

def hex_of(c):
    return "#%02x%02x%02x" % tuple(min(255, max(0, int(round(v)))) for v in c[:3])

def rel_luminance(c):
    def ch(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])

def dark_page(text):
    for m in re.finditer(r"background(?:-color)?\s*:\s*([^;{}]+)", text, re.I):
        c = parse_color(m.group(1).strip())
        if c is not None and c[3] > 0.5 and rel_luminance(c) < 0.1:
            return True
    return bool(re.search(r"\bdark\b", text, re.I))

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    dark = dark_page(text)
    findings = []
    for m in DECL.finditer(text):
        prop = m.group(1).lower()
        for layer in [l.strip() for l in m.group(2).split(",")]:
            color, s, e = find_color(layer)
            if color is None or chroma(color) < 30.0:
                continue
            vals = lengths(layer, (s, e) if s is not None else None)
            if len(vals) < 3 or vals[2] <= 4.0:
                continue
            blur, spread = vals[2], (vals[3] if len(vals) >= 4 else 0.0)
            extent = blur / 2.0 + spread
            if extent <= 0.0 or blur * color[3] < 3.0:
                continue
            if vals[0] == 0.0 and vals[1] == 0.0:
                findings.append({"property": prop, "color": hex_of(color), "offsetX": 0,
                                 "offsetY": 0, "blurPx": blur,
                                 "snippet": "Zero-offset %s glow (%s)" % (prop, hex_of(color))})
            elif dark:
                findings.append({"property": prop, "color": hex_of(color), "offsetX": vals[0],
                                 "offsetY": vals[1], "blurPx": blur,
                                 "snippet": "Colored %s glow (%s) on dark page" % (prop, hex_of(color))})
            break
    result = {
        "check": "dark-glow", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "dark-glow", "severity": "warning",
                      "message": "A chromatic shadow glow reads as the AI dark-mode accent.",
                      "selector": None, "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["Named and non-rgb colour functions are skipped; the browser scale and lift tests are not run."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove the surface lift or the lit area without measuring
the element and the surface; those two browser tests are skipped.

## 9. Limits

- The file engines run the perceptibility floor on the declaration alone.
  The blur and the alpha decide; the scale and lift tests are skipped.
- A dark shadow in about its surface's hue is shade, not glow.
- Neutral shadows are elevation, not this tell.
- SVG filter glows and native shadow modifiers are named, not measured.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`collect_css_custom_props`, `resolve_var_refs`,
`starts_css_property_token`, and `split_commas_outside_parens` are CSS-text
helpers; `relative_luminance` turns a colour into a luminance. The element
form decides dark from the measured background (`relative_luminance(bg) <
0.1`). The file form decides dark through `css_text_has_dark_root_bg`,
embedded in full below.

The dark-page reader and its patterns:

```rust
// crates/core/src/checks/css_scan.rs:68-145
re!(
    DARK_BG_RE,
    format!(
        r"{bg}(?:-{color})?{WS}*:{WS}*(?:#(?:0[0-9a-fA-F]|1[0-9a-fA-F]|2[0-3])[0-9a-fA-F]{{4}}{B}|#(?:0|1)[0-9a-fA-F]{{2}}{B}|{rgb}\({WS}*({D}{{1,2}}){WS}*,{WS}*({D}{{1,2}}){WS}*,{WS}*({D}{{1,2}}){WS}*\))",
        bg = ci("background"),
        color = ci("color"),
        rgb = ci("rgb")
    )
);
re!(
    TW_DARK_BG_RE,
    format!(r"{B}bg-(?:gray|slate|zinc|neutral|stone)-(?:9{D}{{2}}|800){B}")
);
re!(
    ROOT_BLOCK_RE,
    format!(
        r"(?:^|[}}{WS_CHARS},;>])(?:{body}|{html}|:{root}){WS}*(?:,[^{{]*)?\{{([^}}]*)\}}",
        body = ci("body"),
        html = ci("html"),
        root = ci("root")
    )
);
re!(
    INLINE_BODY_STYLE_RE,
    format!(
        r#"<{body}[^>]*{B}{style}{WS}*={WS}*"([^"]*)""#,
        body = ci("body"),
        style = ci("style")
    )
);
re!(
    BG_DECL_RE,
    format!(
        r"{bg}(?:-{color})?{WS}*:{WS}*([^;{{}}]+)",
        bg = ci("background"),
        color = ci("color")
    )
);

/// JS: checks.mjs#cssTextHasDarkRootBg
pub fn css_text_has_dark_root_bg(content: &str, custom_props: &CustomProps) -> bool {
    // A token such as `--color-background: #0a0a0a` is not a background.
    // The pattern reads only the leading channel of a hex (`#00` to `#23`),
    // so the colour it matched has to be dark as a whole: a bright mint
    // `#00d68f` leads with `00` (observations-1010 row 4).
    if DARK_BG_RE.find_iter(content).any(|m| {
        starts_css_property_token(content, m.start())
            && m.as_str()
                .split_once(':')
                .and_then(|(_, v)| parse_any_color(Some(js::trim(v))))
                .map_or(true, |c| relative_luminance(&c) < 0.1)
    }) || TW_DARK_BG_RE.is_match(content)
    {
        return true;
    }
    let mut root_scopes: Vec<&str> = Vec::new();
    for m in ROOT_BLOCK_RE.captures_iter(content) {
        root_scopes.push(m.get(1).unwrap().as_str());
    }
    if let Some(m) = INLINE_BODY_STYLE_RE.captures(content) {
        root_scopes.push(m.get(1).unwrap().as_str());
    }
    for scope in root_scopes {
        for bm in BG_DECL_RE.captures_iter(scope) {
            if !starts_css_property_token(scope, bm.get(0).unwrap().start()) {
                continue;
            }
            let resolved = resolve_var_refs(js::trim(&bm[1]), custom_props);
            if let Some(c) = parse_any_color(Some(&resolved)) {
                if c.alpha_or_one() > 0.5 && relative_luminance(&c) < 0.1 {
                    return true;
                }
            }
        }
    }
    false
}
```

The text/regex matcher:

```rust
// crates/core/src/checks/css_scan.rs:148-227
re!(
    SHADOW_DECL_RE,
    format!(
        r"{B}({box}-{shadow}|{text}-{shadow}){WS}*:{WS}*([^;{{}}]+)",
        box = ci("box"),
        text = ci("text"),
        shadow = ci("shadow")
    )
);

/// JS: checks.mjs#scanCssTextForGlow
pub fn scan_css_text_for_glow(content: &str) -> Vec<IndexedHit> {
    scan_css_text_for_glow_with(content, None)
}

/// [`scan_css_text_for_glow`] with the page's own answer to "is the page
/// dark": `Some` where an engine read the painted root background, `None` to
/// decide from the stylesheet text as the file engines do.
pub fn scan_css_text_for_glow_with(content: &str, dark_page: Option<bool>) -> Vec<IndexedHit> {
    let custom_props = collect_css_custom_props(content);
    let has_dark_bg =
        dark_page.unwrap_or_else(|| css_text_has_dark_root_bg(content, &custom_props));
    let mut results = Vec::new();
    for m in SHADOW_DECL_RE.captures_iter(content) {
        // A custom property named after a shadow (`--bprogress-box-shadow`)
        // declares a token, not a shadow on anything.
        if !starts_css_property_token(content, m.get(1).unwrap().start()) {
            continue;
        }
        let prop = js::to_lower_case(&m[1]);
        let value = resolve_var_refs(js::trim(&m[2]), &custom_props);
        for layer in split_commas_outside_parens(&value) {
            let info = match find_shadow_color(layer) {
                Some(i) => i,
                None => continue,
            };
            let color = match info.color {
                Some(c) => c,
                None => continue,
            };
            if !has_chroma(Some(&color), Some(30.0)) {
                continue;
            }
            let vals = extract_shadow_lengths(layer, Some((info.start, info.end)));
            if vals.len() < 3 || vals[2] <= 4.0 {
                continue;
            }
            // Stylesheet text carries no layout, so the floor is what the
            // declaration itself says: blur, spread and alpha.
            if !glow_is_perceptible(
                vals[2],
                vals.get(3).copied().unwrap_or(0.0),
                color.alpha_or_one(),
                None,
                None,
                None,
            ) {
                continue;
            }
            let zero_offset = vals[0] == 0.0 && vals[1] == 0.0;
            if !zero_offset && !has_dark_bg {
                continue;
            }
            results.push(IndexedHit {
                index: m.get(0).unwrap().start(),
                snippet: if zero_offset {
                    format!("Zero-offset {} glow ({})", prop, color_to_hex(Some(&color)))
                } else {
                    format!(
                        "Colored {} glow ({}) on dark page",
                        prop,
                        color_to_hex(Some(&color))
                    )
                },
            });
            break;
        }
    }
    results
}
```

The shared colour and length helpers:

```rust
// crates/foundation/src/rules/types.rs:465-537
    pub color: Option<Rgba>,
    pub start: usize,
    pub end: usize,
}

re!(
    SHADOW_COLOR_FN,
    format!(
        r"(?:{}[aA]?|{}[aA]?|{}|{}|{}|{}|{}|{})\([^)]*\)",
        ci("rgb"),
        ci("hsl"),
        ci("hwb"),
        ci("oklch"),
        ci("oklab"),
        ci("lch"),
        ci("lab"),
        ci("color")
    )
);

re!(SHADOW_HEX, format!(r"#[0-9a-fA-F]{{3,8}}{B}"));

re!(SHADOW_WORD, r"[a-zA-Z][a-zA-Z]*".to_string());

/// JS: checks.mjs#findShadowColor
pub fn find_shadow_color(layer: &str) -> Option<ShadowColor> {
    if let Some(m) = SHADOW_COLOR_FN.find(layer) {
        return Some(ShadowColor {
            color: parse_any_color(Some(m.as_str())),
            start: m.start(),
            end: m.end(),
        });
    }
    if let Some(m) = SHADOW_HEX.find(layer) {
        return Some(ShadowColor {
            color: parse_any_color(Some(m.as_str())),
            start: m.start(),
            end: m.end(),
        });
    }
    for m in SHADOW_WORD.find_iter(layer) {
        // JS-PARITY: `CSS_NAMED_COLORS[word]` is a plain-object lookup, so an
        // inherited name like "constructor" would yield `{ a: 1 }` in JS;
        // no CSS shadow carries such a word, and Rust skips it.
        if let Some(named) = named_color(&js::to_lower_case(m.as_str())) {
            return Some(ShadowColor {
                color: Some(Rgba::new(named.r, named.g, named.b, 1.0)),
                start: m.start(),
                end: m.end(),
            });
        }
    }
    None
}

re!(SHADOW_LEN, format!(r"(-?{D}*\.?{D}+)(px|rem|em)?"));

/// JS: checks.mjs#extractShadowLengths
pub fn extract_shadow_lengths(layer: &str, color_span: Option<(usize, usize)>) -> Vec<f64> {
    let stripped: String = match color_span {
        Some((s, e)) => format!("{} {}", &layer[..s], &layer[e..]),
        None => layer.to_string(),
    };
    let mut vals = Vec::new();
    for m in SHADOW_LEN.captures_iter(&stripped) {
        let mut v = parse_float(&m[1]);
        if matches!(m.get(2).map(|u| u.as_str()), Some("rem") | Some("em")) {
            v *= 16.0;
        }
        vals.push(v);
    }
    vals
}
```

```rust
// crates/foundation/src/color.rs:373-378
/// JS `hasChroma(c, threshold = 30)`.
pub fn has_chroma(c: Option<&Rgba>, threshold: Option<f64>) -> bool {
    let Some(c) = c else { return false };
    let threshold = threshold.unwrap_or(30.0);
    (math_max3(c.r, c.g, c.b) - math_min3(c.r, c.g, c.b)) >= threshold
}
```

The perceptibility floor and its constants:

```rust
// crates/core/src/checks/rules.rs:2105-2203
pub const GLOW_MIN_STRENGTH_PX: f64 = 3.0;

pub const GLOW_MAX_AREA_RATIO: f64 = 2.0;

fn glow_extent_px(blur: f64, spread: f64) -> f64 {
    blur / 2.0 + spread
}

pub const GLOW_MIN_LIFT: f64 = 20.0;

const GLOW_SHADE_MAX_LIGHTNESS: f64 = 0.25;

const GLOW_SHADE_MAX_HUE_DISTANCE: f64 = 50.0;

fn hue_distance(a: f64, b: f64) -> f64 {
    let d = (a - b).abs() % 360.0;
    d.min(360.0 - d)
}

/// The share of the shadow colour's alpha a blurred shadow carries at the
/// edge of its box.
const GLOW_EDGE_DENSITY: f64 = 0.5;

/// Whether one qualifying shadow layer renders as a glow a reader can see.
/// `element_opacity` and `element_size` are `None` on the engines with no
/// layout, which leaves the blur and the alpha to carry the decision.
/// `surface_lift` is how far the whole shadow lifts the surface it lands on
/// (see [`GLOW_MIN_LIFT`]); the lift test runs only where the engine measured
/// the element (`element_size` is known) and resolved that surface, and the
/// declaration floor decides alone everywhere else.
pub(crate) fn glow_is_perceptible(
    blur: f64,
    spread: f64,
    alpha: f64,
    surface_lift: Option<f64>,
    element_opacity: Option<f64>,
    element_size: Option<(f64, f64)>,
) -> bool {
    let extent = glow_extent_px(blur, spread);
    if extent <= 0.0 {
        // A negative spread that swallows the blur keeps the light in the box.
        return false;
    }
    let ink = alpha * element_opacity.unwrap_or(1.0);
    if blur * ink < GLOW_MIN_STRENGTH_PX {
        return false;
    }
    let Some((width, height)) = element_size else {
        return true;
    };
    let element_area = width * height;
    if element_area <= 0.0 {
        // Nothing is painted, so nothing glows.
        return false;
    }
    let lit_area = (width + 2.0 * extent) * (height + 2.0 * extent) - element_area;
    if lit_area > element_area * GLOW_MAX_AREA_RATIO {
        return false;
    }
    surface_lift.map_or(true, |lift| lift >= GLOW_MIN_LIFT)
}
```

The browser and element form:

```rust
// crates/core/src/checks/rules.rs:2214-2343
fn glow_surface_lift(value: &str, surface: &Rgba, element_opacity: Option<f64>) -> f64 {
    let opacity = element_opacity.unwrap_or(1.0);
    split_commas_outside_parens(value)
        .into_iter()
        .filter_map(|layer| {
            let info = find_shadow_color(layer)?;
            let color = info.color?;
            let vals = extract_shadow_lengths(layer, Some((info.start, info.end)));
            let blur = vals.get(2).copied().unwrap_or(0.0);
            let offset = vals.first().copied().unwrap_or(0.0) != 0.0 || vals.get(1).copied().unwrap_or(0.0) != 0.0;
            (blur * color.alpha_or_one() * opacity >= GLOW_MIN_STRENGTH_PX / 2.0).then_some((color, offset))
        })
        .filter(|(color, _)| has_chroma(Some(color), Some(30.0)))
        .map(|(color, offset)| {
            let shade = offset
                && lightness_saturation(&color).0 < GLOW_SHADE_MAX_LIGHTNESS
                && relative_luminance(&color) < relative_luminance(surface)
                && has_chroma(Some(surface), Some(30.0))
                && hue_distance(get_hue(Some(&color)), get_hue(Some(surface))) <= GLOW_SHADE_MAX_HUE_DISTANCE;
            if shade {
                return 0.0;
            }
            let difference = (color.r - surface.r)
                .abs()
                .max((color.g - surface.g).abs())
                .max((color.b - surface.b).abs());
            GLOW_EDGE_DENSITY * color.alpha_or_one() * opacity * difference
        })
        .sum()
}

fn glow_scan(
    value: Option<&str>,
    prop: &str,
    on_dark_bg: bool,
    surface: Option<Rgba>,
    element_opacity: Option<f64>,
    element_size: Option<(f64, f64)>,
) -> Option<RuleHit> {
    let value = match value {
        None | Some("") | Some("none") => return None,
        Some(v) => v,
    };
    let surface_lift = surface.map(|s| glow_surface_lift(value, &s, element_opacity));
    for layer in split_commas_outside_parens(value) {
        let info = match find_shadow_color(layer) {
            Some(i) => i,
            None => continue,
        };
        let color = match info.color {
            Some(c) => c,
            None => continue,
        };
        if !has_chroma(Some(&color), Some(30.0)) {
            continue;
        }
        let vals = extract_shadow_lengths(layer, Some((info.start, info.end)));
        if vals.len() < 3 || vals[2] <= 4.0 {
            continue;
        }
        if !glow_is_perceptible(
            vals[2],
            vals.get(3).copied().unwrap_or(0.0),
            color.alpha_or_one(),
            surface_lift,
            element_opacity,
            element_size,
        ) {
            continue;
        }
        if vals[0] == 0.0 && vals[1] == 0.0 {
            return Some(RuleHit::new(
                "dark-glow",
                format!("Zero-offset {} glow ({})", prop, color_to_hex(Some(&color))),
            ));
        }
        if on_dark_bg {
            return Some(RuleHit::new(
                "dark-glow",
                format!(
                    "Colored {} glow ({}) on dark background",
                    prop,
                    color_to_hex(Some(&color))
                ),
            ));
        }
    }
    None
}

/// JS: checks.mjs#checkGlow, plus the perceptibility floor (a layer under
/// `GLOW_MIN_STRENGTH_PX`, or out of scale with its element, is passed over).
pub fn check_glow(opts: &GlowOpts) -> Vec<RuleHit> {
    let on_dark_bg = opts
        .effective_bg
        .map_or(false, |bg| relative_luminance(&bg) < 0.1);
    let opacity = opts.element_opacity;
    let size = opts.element_size;
    let found = glow_scan(
        opts.box_shadow.as_deref(),
        "box-shadow",
        on_dark_bg,
        opts.surface,
        opacity,
        size,
    )
    .or_else(|| {
        glow_scan(
            opts.text_shadow.as_deref(),
            "text-shadow",
            on_dark_bg,
            opts.surface,
            opacity,
            size,
        )
    });
    match found {
        Some(f) => vec![f],
        None => Vec::new(),
    }
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/checks/css_scan.rs`,
`crates/core/src/checks/html_patterns.rs`,
`crates/detect/src/regex_matchers.rs`,
`crates/core/src/browser/driver.rs`.
