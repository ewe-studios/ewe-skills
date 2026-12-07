---
id: buried-raster
name: Raster buried under a wash or opacity
category: quality
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/css_scan.rs
  adapters: crates/core/src/browser/quality.rs, crates/html/src/quality.rs, crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/buried-raster.html, tests/fixtures/antipatterns/buried-raster-tracking-pixel.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: buried-raster

## 1. The law

A raster that never reaches the screen is a compliance token, not material.
The check reports two shapes: a background image under a near-opaque gradient
wash in the same background stack, and an `<img>` or raster element at
near-zero opacity. Category: `quality`. Severity: `warning`.

Let the material show with a tint under 0.9 alpha, a blend mode, or a visible
opacity. Otherwise remove the file.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `background` | string | The `background` or `background-image` value. |
| `opacity` | number | The computed element opacity. |
| `tagName` | string | `img` or another element. |
| `src` | string | The image source, for `img`. |
| `alt` or text | string | The label for the finding. |

## 3. Extraction

```mermaid
flowchart LR
  A[server or html or browser] --> B[background stack, gradient alphas, and opacity] --> C[wash or near-zero opacity gate] --> D[pass or fail]
```

### 3.1 Live server

Read the HTTP body and the linked CSS. The scan is
`scan_css_text_for_buried_raster` in `crates/core/src/checks/css_scan.rs`.
It reads each `background` declaration that holds a `url()` and a
`gradient()`. A server read cannot prove the rendered opacity, so it reports
only the wash form.

### 3.2 Live browser

Read `opacity`, `backgroundImage`, and the tag from `getComputedStyle` and
the Document Object Model (DOM). The browser form is the buried-raster block
of `check_quality` in `crates/core/src/browser/quality.rs`. It reports an
element at opacity below 0.15 and at least 0, when the element is an `img`
or carries a raster background. `raster_is_state_layer` drops vector art,
icon-sized boxes up to 48 px, blurred placeholders, and a frame stacked under
a painted raster.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static form is the
buried-raster block of `check_quality` in `crates/html/src/quality.rs`. It
reads the declared `opacity` and `backgroundImage`. `raster_source_is_svg`
drops a raster whose source is an SVG. Limits: no layout, no real opacity
stack, no media evaluation.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. SwiftUI `Color.clear` over an image or a
Compose `Image` with a near-transparent alpha is the same shape. Read the
declared alpha. A declared alpha is not a rendered pixel. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The wash form of the law is `scan_css_text_for_buried_raster`. Layers paint
first-on-top, so only a gradient listed before the `url()` covers it.

| Gate | Condition | Constant |
|---|---|---|
| Wash | a gradient before the `url()`, every stop alpha >= 0.9 | 0.9 |
| Blend | a non-normal blend mode in the rule passes; `normal` after whitespace also passes (JS-PARITY) | exclusion |
| Opacity | opacity >= 0 and < 0.15 on an `img` or raster background | 0.15 |
| State layer | SVG source, icon box up to 48 px, blur at least 4 px, frame under a painted raster | exclusion |

The short law from the browser source:

```rust
let op = parse_float(&st("opacity"));
if op.is_finite() && op < 0.15 && op >= 0.0 {
    let bg = st("backgroundImage");
    if (tag == "img" || QUALITY_RASTER_URL_RE.is_match(&bg)) ...
}
```

Pass: no wash and no near-zero-opacity raster. Fail: one is found. There is
no advisory condition.

### Portable algorithm

Run the wash form over the CSS text, once per `background` or
`background-image` declaration. Run the opacity form over each element. Use
the input names from section 2.

Wash form:

1. Read `background`. Require the value to hold a `url()` and a
   `gradient()`.
2. Blend-mode exclusion, `JS-PARITY`. Read the enclosing rule, from its
   `{` to its `}`. If the rule declares `background-blend-mode` or
   `mix-blend-mode` with a value that is not `normal`, pass. The port keeps
   the JavaScript guard's backtracking bug: `normal` reads as `normal` only
   when it immediately follows the colon with no whitespace at all. A
   `normal` value that follows the colon through any JavaScript whitespace
   (a tab, a newline, a space, a non-breaking space, or any other `\s` code
   point) still reads as not-normal, so the blend exclusion applies and the
   check passes.
3. Find the first `url()` in the value. Only gradients listed before it can
   cover the raster, because layers paint first-on-top.
4. For each gradient before the first `url()`, collect the alpha of every
   colour stop. Normalize a percent alpha by dividing by 100. A plain
   `rgb()` or `hsl()` stop with no alpha token reads as 1.0. A 4-digit hex
   stop reads its alpha as its doubled last nibble over 255, an 8-digit hex
   stop as its last two digits over 255, and any other hex stop as 1.0. A
   named near-white or black colour reads as 1.0.
5. A gradient is an opaque wash when it has at least one alpha and every
   alpha is 0.9 or more.
6. Fail with `values.form = "wash"` when any gradient before the `url()` is
   an opaque wash. Otherwise pass.

Opacity form:

7. Read `opacity`. Require it to be finite, at least 0, and below 0.15.
8. Require `tagName` to be `img`, or `background` to hold a raster `url()`.
9. Exclusion. Drop an element whose raster source is an SVG: an `img`
   whose `src` is a `data:image/svg+xml` URI or a path ending in `.svg`
   before any query or fragment, or a background whose every `url()` is
   one. The browser also drops a state layer, one of four shapes from
   `raster_is_state_layer`:
   a. An icon-sized box: a measured box whose width and height are both
      above 0 and at most 48 px.
   b. A blurred placeholder: a computed `filter` whose largest `blur()`
      radius is 4 px or more. This is the blur-up placeholder for a
      low-resolution image.
   c. A frame stacked under a painted raster: the buried element's box
      overlaps, by at least half its own area, a sibling (any child of the
      same parent other than itself) or an ancestor up to two levels up
      that paints a visible raster — an `img`, `picture`, `video`, or
      `canvas` tag, or a raster background `url()` — with `display` other
      than `none` and an opacity that is non-finite or at least 0.15. This
      is a crossfade whose visible frame is a sibling, or a placeholder
      under a parent that paints the loaded picture.
   d. Vector art, already covered by the SVG drop above.
10. Fail with `values.form = "opacity"` and `values.opacity` when steps 7
    and 8 hold and step 9 does not drop it. Otherwise pass.

There is no advisory condition.

## 5. Result JSON

```json
{
  "check": "buried-raster",
  "surface": "browser",
  "target": "src/Hero.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "buried-raster",
      "severity": "warning",
      "message": "An image sits at opacity 0.04 and never reaches the screen.",
      "selector": "img",
      "file": "src/Hero.tsx",
      "line": 22,
      "snippet": "<img src=\"texture.jpg\" style=\"opacity:0.04\">",
      "values": { "form": "opacity", "opacity": 0.04, "target": "<img>" },
      "advisory": false
    }
  ],
  "inputs": { "form": "opacity", "opacity": 0.04 },
  "evidence": { "file": "src/Hero.tsx", "line": 22 },
  "notes": []
}
```

`values.form` is `wash` for the gradient form and `opacity` for the element
form.

## 6. Examples

Should flag. A raster under a near-opaque gradient wash.

```html
<style>.hero { background: linear-gradient(rgba(240,237,226,0.96), rgba(240,237,226,0.96)), url("paper.png"); }</style>
```

Should pass. A tint under 0.9 alpha lets the texture show.

```html
<style>.hero { background: linear-gradient(rgba(240,237,226,0.5), rgba(240,237,226,0.5)), url("paper.png"); }</style>
```

Fixture: `tests/fixtures/antipatterns/buried-raster.html`. The golden file
`detect-fixture-text-buried-raster-html.json` reports eight buried-raster
findings and one incidental low-contrast finding, nine findings in all.

Verified against: fixture `tests/fixtures/antipatterns/buried-raster.html`; golden `tests/oracle/golden/detect-fixture-text-buried-raster-html.json` (nine findings: eight buried-raster and one incidental low-contrast). The tracking-pixel fixture adds two buried-raster findings in its golden.

## 7. Source fidelity

The Rust wash law is `scan_css_text_for_buried_raster` in
`crates/core/src/checks/css_scan.rs`. The browser element law is the
buried-raster block of `check_quality` in `crates/core/src/browser/quality.rs`.
The static element law is the matching block in
`crates/html/src/quality.rs`. The page-level CSS finding is gated by
`PaintGate::Raster` in `crates/core/src/browser/painted.rs`. The JavaScript
original is `checks.mjs#checkQuality` and `checks.mjs#scanCssTextForBuriedRaster`.
One `JS-PARITY` note exists: the blend-mode guard keeps the JavaScript
backtracking bug, where a `normal` value after whitespace still reads as
not-normal. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, run this Python script on an HTML or CSS file. It applies the wash
gate on background declarations and the opacity gate on inline styles, then
prints the `CheckResult`. It uses the standard library `re` only. A colour
stop with no alpha token reads as 1.0: a plain `rgb()` or `hsl()` stop, and
a named near-white or black stop such as `white`, `black`, `ivory`, `beige`,
`linen`, `snow`, or `cream`. Thus `linear-gradient(white, white), url(...)`
yields `[1.0, 1.0]` and fails the wash gate.

```python
#!/usr/bin/env python3
"""buried-raster fallback: apply the wash gate on background declarations
and the opacity gate on inline styles, print the CheckResult."""
import json
import re
import sys

DECL = re.compile(r"background(?:-image)?\s*:\s*([^;}]+)", re.I)
URL = re.compile(r"url\s*\(", re.I)
GRAD = re.compile(r"gradient\s*\(", re.I)
GRAD_FN = re.compile(r"(?:linear|radial|conic)-gradient\([^()]*(?:\([^()]*\)[^()]*)*\)", re.I)
ALPHA = re.compile(
    r"(?:rgb)a?\(\s*[0-9.]+%?\s*,?\s*[0-9.]+%?\s*,?\s*[0-9.]+%?\s*(?:[,/]\s*([0-9.]+%?))?\s*\)"
    r"|(?:hsl)a?\([^)]*?(?:[,/]\s*([0-9.]+%?))?\s*\)",
    re.I,
)
HEX = re.compile(r"#([0-9a-fA-F]{3,8})\b")
# The named near-white or black stops the Rust `BURIED_NAMED_RE` accepts.
NAMED = re.compile(r"\b(?:white|black|ivory|beige|linen|snow|cream)\b", re.I)
BLEND = re.compile(r"(?:background|mix)-blend-mode\s*:\s*", re.I)
# JavaScript `\s`: every whitespace code point the blend-mode guard's
# `\s*` may span, listed as code points so each one stays visible.
JS_WS = "".join(chr(c) for c in (
    0x0009, 0x000A, 0x000B, 0x000C, 0x000D, 0x0020, 0x00A0, 0x1680,
    0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007,
    0x2008, 0x2009, 0x200A, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000,
    0xFEFF,
))
TAG_STYLE = re.compile(r"<(img|[\w-]+)\b[^>]*\bstyle=\"([^\"]*)\"", re.I)

def alpha_of(tok):
    return float(tok.rstrip("%")) / 100.0 if tok.endswith("%") else float(tok)

def rule_has_blend(text, idx):
    start = text.rfind("{", 0, idx)
    end = text.find("}", idx)
    rule = text[start if start >= 0 else 0: end if end >= 0 else len(text)]
    for m in BLEND.finditer(rule):
        # JS `/…-blend-mode\s*:\s*(?!normal)/i`: `\s*` may stop before any
        # leading whitespace and the lookahead probes from there. Only a
        # `normal` that immediately follows the colon reads as `normal`;
        # after whitespace the probe at position 0 sees the space and the
        # negative lookahead succeeds, so the blend counts as not normal.
        colon = m.start() + m.group(0).rfind(":")
        after_colon = rule[colon + 1:]
        positions = [0]
        i = 0
        while i < len(after_colon) and after_colon[i] in JS_WS:
            i += 1
            positions.append(i)
        for k in positions:
            if not after_colon[k:].lower().startswith("normal"):
                return True
    return False

def wash_alphas(gradient):
    # The RGB branch reads its three channels then the optional alpha, so
    # `rgba(240,237,226,0.96)` yields 0.96. The HSL branch is matched loosely,
    # like the Rust `BURIED_ALPHA_RE`, so `hsla(...,0.96)` yields 0.96 too.
    # A plain `rgb(...)` or `hsl(...)` stop has no alpha token and reads 1.0,
    # as the Rust `buried_alpha_of(None)` does.
    alphas = []
    for m in ALPHA.finditer(gradient):
        tok = m.group(1) or m.group(2)
        alphas.append(alpha_of(tok) if tok else 1.0)
    stripped = re.sub(r"(?:rgb|hsl)a?\([^)]*\)", "", gradient)
    for h in HEX.finditer(stripped):
        v = h.group(1)
        if len(v) == 4:
            alphas.append(int(v[3] * 2, 16) / 255.0)
        elif len(v) == 8:
            alphas.append(int(v[6:], 16) / 255.0)
        else:
            alphas.append(1.0)
    # A named near-white or black stop is opaque. `linear-gradient(white,
    # white), url(...)` therefore yields [1.0, 1.0] and fails.
    for _ in NAMED.finditer(stripped):
        alphas.append(1.0)
    return alphas

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    for m in DECL.finditer(text):
        value, idx = m.group(1), m.start()
        if not URL.search(value) or not GRAD.search(value):
            continue
        if rule_has_blend(text, idx):
            continue
        first_url = URL.search(value).start()
        for gm in GRAD_FN.finditer(value):
            if gm.start() >= first_url:
                continue
            alphas = wash_alphas(gm.group())
            if alphas and all(a >= 0.9 for a in alphas):
                findings.append({"form": "wash", "opacity": None,
                                 "snippet": "raster under a near-opaque gradient wash"})
                break
    for tm in TAG_STYLE.finditer(text):
        tag, style = tm.group(1).lower(), tm.group(2)
        om = re.search(r"opacity\s*:\s*([0-9.]+)", style, re.I)
        if not om:
            continue
        op = float(om.group(1))
        if not (0.0 <= op < 0.15):
            continue
        if tag == "img" or (URL.search(style) and not re.search(r"\.svg", style, re.I)):
            findings.append({"form": "opacity", "opacity": op,
                             "snippet": "%s at opacity %s" % ("<img>" if tag == "img" else "raster background", op)})
    result = {
        "check": "buried-raster", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "buried-raster", "severity": "warning",
                      "message": f["snippet"], "selector": None, "file": None, "line": 0,
                      "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["The browser state-layer exclusions are not applied to inline styles here."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove what the eye sees on a low-density screen, and the
inline-style opacity form omits the browser state-layer exclusions.

## 9. Limits

- A gradient after the `url()` does not cover it, because layers paint
  first-on-top, and passes.
- A blend mode declared in the rule keeps the raster visible and passes.
  The port keeps the JavaScript guard's backtracking bug: a `normal` value
  after whitespace still counts as a non-normal blend mode and passes; only
  a `normal` value with no whitespace after the colon reads as `normal`.
- A 4- or 8-digit hex stop carries its own alpha; the scan reads it.
- A plain `rgb()` or `hsl()` stop with no alpha token reads 1.0, and a named
  near-white or black stop reads 1.0. The fallback applies both, so a stack
  of only opaque named stops fails.
- An SVG source is vector art, not a raster, and passes.
- A tracking pixel is a raster at zero size or opacity; the paint gate and
  the state-layer rules decide it separately.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`last_index_of_byte` and `enclosing_css_selector` name the enclosing rule and
selector; they are CSS-text plumbing, not rule logic.

```rust
// crates/core/src/checks/css_scan.rs:2504-2631
re!(
    BURIED_DECL_RE,
    format!(
        r"{bg}(?:-{image})?{WS}*:{WS}*([^;}}]+)",
        bg = ci("background"),
        image = ci("image")
    )
);
re!(BURIED_URL_RE, format!(r"{}\(", ci("url")));
re!(BURIED_GRADIENT_RE, format!(r"{}\(", ci("gradient")));
re!(
    BURIED_GRADIENT_FN_RE,
    format!(
        r"(?:{linear}|{radial}|{conic})-{gradient}\([^()]*(?:\([^()]*\)[^()]*)*\)",
        linear = ci("linear"),
        radial = ci("radial"),
        conic = ci("conic"),
        gradient = ci("gradient")
    )
);
re!(
    BURIED_ALPHA_RE,
    format!(
        r"{rgb}[aA]?\({WS}*[0-9.]+%?{WS}*,?{WS}*[0-9.]+%?{WS}*,?{WS}*[0-9.]+%?{WS}*(?:[,/]{WS}*([0-9.]+%?))?{WS}*\)|{hsl}[aA]?\([^)]*?(?:[,/]{WS}*([0-9.]+%?))?{WS}*\)",
        rgb = ci("rgb"),
        hsl = ci("hsl")
    )
);
re!(
    BURIED_COLOR_FN_STRIP_RE,
    format!(
        r"{rgb}[aA]?\([^)]*\)|{hsl}[aA]?\([^)]*\)",
        rgb = ci("rgb"),
        hsl = ci("hsl")
    )
);
re!(BURIED_HEX_RE, r"#([0-9a-fA-F]{3,8})(?-u:\b)".to_string());
re!(
    BURIED_NAMED_RE,
    format!(
        r"{B}(?:{}){B}",
        ["white", "black", "ivory", "beige", "linen", "snow", "cream"]
            .iter()
            .map(|w| ci(w))
            .collect::<Vec<_>>()
            .join("|")
    )
);
re!(
    BURIED_BG_BLEND_RE,
    format!(
        r"{background}-{blend}-{mode}{WS}*:{WS}*",
        background = ci("background"),
        blend = ci("blend"),
        mode = ci("mode")
    )
);
re!(
    BURIED_MIX_BLEND_RE,
    format!(
        r"{mix}-{blend}-{mode}{WS}*:{WS}*",
        mix = ci("mix"),
        blend = ci("blend"),
        mode = ci("mode")
    )
);

/// JS `/…-blend-mode\s*:\s*(?!normal)/i.test(rule)`. The lookahead's
/// backtracking means the test fails only when `normal` follows the colon
/// with no whitespace at all (with whitespace, a shorter `\s*` leaves the
/// probe on the space, where `(?!normal)` succeeds).
// JS-PARITY: checks.mjs#scanCssTextForBuriedRaster blend-mode guard,
// backtracking bug included.
fn blend_mode_declared_not_normal(rule: &str, re: &Regex) -> bool {
    for m in re.find_iter(rule) {
        let after_colon = {
            // Position right after the `:` (before `\s*`).
            let matched = m.as_str();
            let colon = matched
                .rfind(':')
                .map(|c| m.start() + c + 1)
                .unwrap_or(m.end());
            &rule[colon..]
        };
        // Every position the JS `\s*` could leave the probe at.
        let mut positions: Vec<usize> = vec![0];
        for (i, c) in after_colon.char_indices() {
            if is_js_ws(c) {
                positions.push(i + c.len_utf8());
            } else {
                break;
            }
        }
        for &k in &positions {
            let probe = after_colon[k..].as_bytes();
            let starts_normal = probe.len() >= 6 && probe[..6].eq_ignore_ascii_case(b"normal");
            if !starts_normal {
                return true;
            }
        }
    }
    false
}

fn is_js_ws(c: char) -> bool {
    matches!(
        c,
        '\t' | '\n' | '\x0B' | '\x0C' | '\r' | ' ' | '\u{A0}' | '\u{1680}' | '\u{2000}'
            ..='\u{200A}'
                | '\u{2028}'
                | '\u{2029}'
                | '\u{202F}'
                | '\u{205F}'
                | '\u{3000}'
                | '\u{FEFF}'
    )
}

/// JS alphaOf: an alpha token normalized to 0..1 ('0.8' -> 0.8, '80%' -> 0.8).
fn buried_alpha_of(a: Option<&str>) -> f64 {
    let Some(a) = a else { return 1.0 };
    let v = parse_float(a);
    if js::trim(a).ends_with('%') {
        v / 100.0
    } else {
        v
    }
}
```

`buried_alpha_of(None)` returns 1.0. Thus every plain `rgb()` or `hsl()`
stop contributes alpha 1.0. `BURIED_NAMED_RE` adds 1.0 when the gradient
holds a named near-white or black stop. The fallback in section 8 mirrors
both rules.

```rust
// crates/core/src/checks/css_scan.rs:2633-2707
/// JS: checks.mjs#scanCssTextForBuriedRaster
pub fn scan_css_text_for_buried_raster(style_text: &str) -> Vec<PatternFinding> {
    let mut findings = Vec::new();
    for m in BURIED_DECL_RE.captures_iter(style_text) {
        let value = m.get(1).map(|g| g.as_str()).unwrap_or("");
        let decl_index = m.get(0).unwrap().start();
        if !BURIED_URL_RE.is_match(value) || !BURIED_GRADIENT_RE.is_match(value) {
            continue;
        }
        // a blend mode declared in the same rule keeps the raster visible
        let rule_start = last_index_of_byte(style_text, b'{', decl_index).unwrap_or(0);
        let rule_end = style_text[decl_index..]
            .find('}')
            .map(|p| p + decl_index)
            .unwrap_or(style_text.len());
        let rule = &style_text[rule_start..rule_end];
        if blend_mode_declared_not_normal(rule, &BURIED_BG_BLEND_RE)
            || blend_mode_declared_not_normal(rule, &BURIED_MIX_BLEND_RE)
        {
            continue;
        }
        // Layers are painted first-on-top: only a wash listed BEFORE the
        // url() covers it. An image on top of a gradient is not buried.
        let first_url = match BURIED_URL_RE.find(value) {
            Some(u) => u.start(),
            None => continue,
        };
        let gradients: Vec<&str> = BURIED_GRADIENT_FN_RE
            .find_iter(value)
            .filter(|gm| gm.start() < first_url)
            .map(|gm| gm.as_str())
            .collect();
        let mut opaque_wash = false;
        for g in gradients {
            let mut alphas: Vec<f64> = BURIED_ALPHA_RE
                .captures_iter(g)
                .map(|a| buried_alpha_of(a.get(1).or_else(|| a.get(2)).map(|g| g.as_str())))
                .collect();
            let stripped = BURIED_COLOR_FN_STRIP_RE.replace_all(g, "").into_owned();
            // hex stops: 4- and 8-digit forms carry their own alpha
            for h in BURIED_HEX_RE.captures_iter(&stripped) {
                let hex = &h[1];
                if hex.len() == 4 {
                    let d = &hex[3..4];
                    alphas.push(crate::js::parse_int(&format!("{d}{d}"), 16) / 255.0);
                } else if hex.len() == 8 {
                    alphas.push(crate::js::parse_int(&hex[6..], 16) / 255.0);
                } else {
                    alphas.push(1.0);
                }
            }
            if BURIED_NAMED_RE.is_match(&stripped) {
                alphas.push(1.0);
            }
            if !alphas.is_empty() && alphas.iter().all(|a| !a.is_finite() || *a >= 0.9) {
                opaque_wash = true;
                break;
            }
        }
        if !opaque_wash {
            continue;
        }
        findings.push(PatternFinding {
            id: "buried-raster".to_string(),
            snippet: format!(
                "raster under a near-opaque gradient wash: {}",
                crate::js_ext_b::slice_utf16_prefix(js::trim(value), 90)
            ),
            selector: enclosing_css_selector(style_text, decl_index),
            index: None,
            severity: None,
        });
    }
    findings
}
```

The opacity form runs per element in the browser and in the static engine.
`QUALITY_RASTER_URL_RE` and `RASTER_URL_RE` match a raster `url()` in the
background. The browser's `raster_is_state_layer` drops four shapes: vector
art, an icon-sized box up to 48 px, a blurred low-resolution placeholder
(a `blur()` radius of 4 px or more), and a frame stacked under a painted
raster in the same box (a crossfade whose visible frame is a sibling, or a
placeholder under a parent that paints the loaded picture). The static
engine's `raster_source_is_svg` drops only the vector-art shape, because it
has no box, no filter, and no painted siblings to read.

```rust
// crates/core/src/browser/quality.rs:1899-1983
/// The largest box, on either axis, that reads as an icon rather than a
/// picture.
const RASTER_ICON_MAX_PX: f64 = 48.0;

/// The `blur()` radius past which a faint raster is a blur-up placeholder.
const RASTER_PLACEHOLDER_MIN_BLUR_PX: f64 = 4.0;

/// Whether a near-transparent raster is one state of a layer rather than
/// buried material: vector art, an icon-sized box, a blurred low-resolution
/// placeholder, or a frame stacked under a painted raster in the same box (a
/// crossfade whose visible frame is a sibling, a placeholder under a parent
/// that paints the loaded picture).
fn raster_is_state_layer(dom: &dyn Dom, el: ElId, tag: &str, bg: &str, rect: &Rect) -> bool {
    if crate::checks::measures::raster_source_is_svg(tag == "img", dom.attr(el, "src").as_deref(), bg) {
        return true;
    }
    if rect.width > 0.0
        && rect.height > 0.0
        && rect.width <= RASTER_ICON_MAX_PX
        && rect.height <= RASTER_ICON_MAX_PX
    {
        return true;
    }
    if filter_blur_px(&dom.style(el, "filter")) >= RASTER_PLACEHOLDER_MIN_BLUR_PX {
        return true;
    }
    let area = rect.width * rect.height;
    if !(area > 0.0) {
        return false;
    }
    let covers = |other: &Rect| {
        let w = (rect.right.min(other.right) - rect.left.max(other.left)).max(0.0);
        let h = (rect.bottom.min(other.bottom) - rect.top.max(other.top)).max(0.0);
        w * h >= area * 0.5
    };
    let paints_raster = |node: ElId| {
        let own = parse_float(&dom.style(node, "opacity"));
        let visible = !own.is_finite() || own >= 0.15;
        let t = tag_lower(dom, node);
        let raster = matches!(t.as_str(), "img" | "picture" | "video" | "canvas")
            || QUALITY_RASTER_URL_RE.is_match(&dom.style(node, "backgroundImage"));
        visible && raster && dom.style(node, "display") != "none" && covers(&dom.rect(node))
    };
    let Some(parent) = dom.parent(el) else {
        return false;
    };
    if dom
        .children(parent)
        .into_iter()
        .any(|sibling| sibling != el && paints_raster(sibling))
    {
        return true;
    }
    let mut ancestor = Some(parent);
    for _ in 0..2 {
        let Some(node) = ancestor else {
            break;
        };
        if Some(node) == dom.body() || Some(node) == dom.document_element() {
            break;
        }
        if paints_raster(node) {
            return true;
        }
        ancestor = dom.parent(node);
    }
    false
}

/// The largest `blur()` radius in a computed `filter`, 0 when there is none.
fn filter_blur_px(filter: &str) -> f64 {
    let mut max = 0.0f64;
    let lower = filter.to_ascii_lowercase();
    let mut rest = lower.as_str();
    while let Some(start) = rest.find("blur(") {
        let after = &rest[start + 5..];
        let end = after.find(')').unwrap_or(after.len());
        let v = parse_float(js::trim(&after[..end]));
        if v.is_finite() {
            max = max.max(v);
        }
        rest = &after[end..];
    }
    max
}
```

```rust
// crates/core/src/checks/measures.rs:855-889
/// Whether a URL names an SVG document: a `data:image/svg+xml` URI, or a path
/// ending in `.svg` before any query or fragment.
pub fn url_is_svg(url: &str) -> bool {
    let url = js::trim(url).trim_matches(|c| c == '"' || c == '\'');
    let lower = url.to_ascii_lowercase();
    if lower.starts_with("data:") {
        return lower.starts_with("data:image/svg+xml");
    }
    let path = lower.split(['?', '#']).next().unwrap_or("");
    path.ends_with(".svg")
}

/// Whether the raster a `buried-raster` candidate would report is vector art:
/// an `<img>` whose `src` is an SVG, or a background whose every `url()` is
/// one. An icon swapped by state (a copy button's glyph, a location marker's
/// granted and denied states) is drawn in SVG and held at opacity 0 on purpose.
pub fn raster_source_is_svg(is_img: bool, src: Option<&str>, background_image: &str) -> bool {
    if is_img {
        return src.is_some_and(url_is_svg);
    }
    let mut urls = 0usize;
    let mut rest = background_image;
    while let Some(start) = rest.to_ascii_lowercase().find("url(") {
        let after = &rest[start + 4..];
        let Some(end) = after.find(')') else {
            return false;
        };
        if !url_is_svg(&after[..end]) {
            return false;
        }
        urls += 1;
        rest = &after[end + 1..];
    }
    urls > 0
}
```

```rust
// crates/core/src/browser/quality.rs:46
re!(QUALITY_RASTER_URL_RE, format!(r"{}\(", js::ci("url")));
```

```rust
// crates/core/src/browser/quality.rs:2225-2256
    // A raster (<img>, or an element with a background url) at near-zero
    // opacity never reaches the screen: the produced material ships as a
    // compliance token. The CSS-text scan catches the stylesheet form; this
    // catches computed opacity on the element itself (both engines).
    {
        let op = parse_float(&st("opacity"));
        if op.is_finite() && op < 0.15 && op >= 0.0 {
            let bg = st("backgroundImage");
            if (tag == "img" || QUALITY_RASTER_URL_RE.is_match(&bg))
                && !raster_is_state_layer(dom, el, tag, &bg, rect)
            {
                let label = if tag == "img" {
                    dom.attr(el, "alt").unwrap_or_default()
                } else {
                    slice_utf16_prefix(js::trim(&dom.text_content(el)), 40)
                };
                findings.push(RuleHit::new(
                    "buried-raster",
                    format!(
                        "{} at opacity {}{}",
                        if tag == "img" { "<img>" } else { "raster background" },
                        number_to_string(op),
                        if label.is_empty() {
                            String::new()
                        } else {
                            format!(" \"{label}\"")
                        }
                    ),
                ));
            }
        }
    }
```

```rust
// crates/html/src/quality.rs:708-743
    // A raster (<img>, or an element with a background url) at near-zero
    // opacity never reaches the screen: the produced material ships as a
    // compliance token. The CSS-text scan catches the stylesheet form; this
    // catches computed opacity on the element itself (both engines).
    {
        let op = parse_float(sv(style, "opacity"));
        if op.is_finite() && op < 0.15 && op >= 0.0 {
            let bg = sv(style, "backgroundImage");
            if (tag == "img" || RASTER_URL_RE.is_match(bg))
                && !impeccable_core::checks::measures::raster_source_is_svg(
                    tag == "img",
                    el.get_attribute("src"),
                    bg,
                )
            {
                let label = if tag == "img" {
                    el.get_attribute("alt").unwrap_or("").to_string()
                } else {
                    slice_utf16_prefix(js::trim(&el.text_content()), 40)
                };
                findings.push(RuleHit::new(
                    "buried-raster",
                    format!(
                        "{} at opacity {}{}",
                        if tag == "img" { "<img>" } else { "raster background" },
                        number_to_string(op),
                        if label.is_empty() {
                            String::new()
                        } else {
                            format!(" \"{label}\"")
                        }
                    ),
                ));
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/css_scan.rs`,
`crates/core/src/browser/quality.rs`, `crates/html/src/quality.rs`,
`crates/core/src/browser/painted.rs`.
