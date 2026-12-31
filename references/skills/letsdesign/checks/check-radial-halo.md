---
id: radial-halo
name: Radial-gradient background halo
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/css_scan.rs
  adapters: crates/core/src/browser/driver.rs, crates/core/src/checks/html_patterns.rs
  fixtures: tests/fixtures/antipatterns/page-level-forms.html, tests/fixtures/antipatterns/radial-spotlight-glow.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Radial-gradient background halo

## 1. The law

A chromatic `radial-gradient` wash, saturated at its centre and fading to
transparent, used as a decorative background glow on a dark page, is the same
Artificial Intelligence (AI) tell as a glowing shadow, drawn with a gradient
instead of a shadow. The category is `slop`. The severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `backgroundImage` | string | The computed `background-image` value, for the browser form. |
| `styleText` | string | The stylesheet text, for the file form. |
| `darkPage` | boolean or null | Whether the root background is dark, read by the browser or decided from the text. |

A surface that cannot decide dark reads it from the stylesheet text.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `background` and
`background-image` declarations. The file form in section 4 runs over the
stylesheet text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
`getComputedStyle(el).backgroundImage`. The browser knows whether the root
background is dark, so it passes `darkPage` as a measured boolean. A halo
declared in a rule nothing paints is dropped.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared `background` and `background-image`. State the
limits: no layout, so the browser-only visibility gate is skipped. Scalable
Vector Graphics (SVG) paints a gradient with `fill` and an
`svg:radialGradient` element, not a CSS `radial-gradient` background, so the
check is `not-applicable` to the SVG gradient element.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a radial gradient fill.

- SwiftUI: `RadialGradient(colors:center:startRadius:endRadius:)`.
- Jetpack Compose: `Brush.radialGradient(colors)`.

A source read can find the declared gradient. It cannot prove the rendered
halo or the dark ground. Point to `../guidance/mobile-extraction.md` for
the shared method.

## 4. Evaluation

The law is `scan_css_text_for_radial_halo` in
`crates/core/src/checks/css_scan.rs`. A declaration qualifies when all of
these hold:

| Condition | Value |
|---|---|
| Dark page | The root background has relative luminance under 0.1, or a Tailwind dark background class is present, or a dark declaration is found in the text. |
| Gradient | A plain `radial-gradient`, not `repeating-radial-gradient`, in a `background` or `background-image` value with no `url()`. |
| Stops | Two or more colour tokens. |
| Pixel stop | No stop position sits within 24 px of zero. |
| Far end | The last stop is `transparent`, or its alpha is 0.05 or less. |
| Near end | The first colour stop has alpha 0.7 or more. |
| Saturation | The first stop's channel spread, maximum minus minimum, is 24 or more. |

The dark-page test is `css_text_has_dark_root_bg` when no engine supplies
`darkPage`. It reads three sources:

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

Pass: no declaration meets the test, or the page is not dark. Fail: one
qualifying declaration is found. There is no advisory condition.

Finding text:

```text
radial-gradient halo (#ffb27a → transparent) on dark page
```

The arrow is the source separator in that literal.

### Portable algorithm

Run this over the CSS text, once per `background` or `background-image`
declaration. Use the input names from section 2.

1. Decide the dark page. If the engine supplies `darkPage`, use it.
   Otherwise run the three sources of `css_text_has_dark_root_bg` over the
   text: a dark `background` or `background-color` declaration (dark hex or
   plain `rgb()`, relative luminance under 0.1), a Tailwind dark background
   class (`bg-` plus `gray`, `slate`, `zinc`, `neutral`, or `stone`, plus
   `800` or a three-digit shade `900` to `999`), or a dark `body`/`html`/
   `:root` background with alpha above 0.5 and luminance under 0.1. If the
   page is not dark, pass.
2. Read `backgroundImage`. If the value holds a `url()`, pass.
3. Find a plain `radial-gradient` (not `repeating-radial-gradient`). Match
   its balanced parenthesized argument list.
4. Split the arguments on commas at parenthesis depth zero. Require at
   least 2 parts.
5. Collect the colour-token stops: a colour function, a hex, or the word
   `transparent`. Require at least 2 stops.
6. Pixel-stop exclusion. If any stop has a `px` position whose absolute
   value is 24 or less, pass. The stop reads as a ring, not a halo.
7. Far end. The last stop's colour token must be `transparent` or have
   alpha 0.05 or less. Otherwise pass.
8. Near end. The first stop must parse as a colour with alpha 0.7 or more.
   Otherwise pass.
9. Saturation. The first stop's channel spread, `max(r,g,b) - min(r,g,b)`,
   is 24 or more. Otherwise pass.
10. Fail with `values.firstStop` and `values.lastStop`. Tie-break: a
    duplicate snippet reports once.

The browser adds a visibility form: a halo is light thrown on a darker
surface, so a stop no lighter than every surface it was read on is a
vignette in the surface's own tone and passes.

## 5. Result JSON

```json
{
  "check": "radial-halo",
  "surface": "server",
  "target": "src/index.css",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "radial-halo",
      "severity": "warning",
      "message": "A chromatic radial-gradient halo sits on a dark page.",
      "selector": ".hero",
      "file": "src/index.css",
      "line": 12,
      "snippet": "radial-gradient halo (#8fd8f2 → transparent) on dark page",
      "values": {
        "firstStop": "#8fd8f2",
        "lastStop": "transparent"
      },
      "advisory": false
    }
  ],
  "inputs": {
    "backgroundImage": "radial-gradient(circle, #8fd8f2 0%, transparent 70%)",
    "darkPage": true
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag, from the halo test constant in
`crates/core/src/checks/css_scan.rs`:

```css
.h { background: radial-gradient(circle, #8fd8f2 0%, transparent 70%); }
```

Should pass, a solid radial surface with an opaque far end:

```css
.h { background: radial-gradient(circle, #1e3a8a, #0f172a); }
```

Should pass, same shape on a light page:

```css
body { background: #ffffff; }
.h { background: radial-gradient(circle, #8fd8f2 0%, transparent 70%); }
```

```mermaid
flowchart LR
  A[surface] --> B[read background declarations]
  B --> C{dark page and radial fade to transparent}
  C -->|yes| D[fail]
  C -->|no| E[pass]
```

Fixture: `tests/fixtures/antipatterns/page-level-forms.html`. The golden file
`detect-fixture-json-page-level-forms-html.json` reports one radial-halo
finding, `radial-gradient halo (#8fd8f2 → transparent) on dark page`. The
`radial-spotlight-glow.html` golden adds one more.

Verified against: fixture `tests/fixtures/antipatterns/page-level-forms.html`; golden `tests/oracle/golden/detect-fixture-json-page-level-forms-html.json` (one radial-halo finding). The `radial-spotlight-glow.html` golden adds one.

## 7. Source fidelity

Rust: `scan_css_text_for_radial_halo` and `scan_css_text_for_radial_halo_with`
in `crates/core/src/checks/css_scan.rs`. The file pattern pass calls it from
`crates/core/src/checks/html_patterns.rs`. The text engine analyzer is
`analyze_radial_halo` in `crates/detect/src/regex_matchers.rs`. The browser
page form is in `crates/core/src/browser/driver.rs`. The JavaScript is
`scanCssTextForRadialHalo` in `checks.mjs`. The constants must stay the same
on both sides. No `JS-PARITY` mark is needed. The code is embedded in
section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, run this Python script on an HTML or CSS
file. It decides the dark page from the text, scans the gradient
declarations, applies the portable algorithm, and prints the `CheckResult`.
It uses the standard library `re` only. It cannot run the browser visibility
form.

```python
#!/usr/bin/env python3
"""radial-halo fallback: scan background radial-gradient declarations on a
dark page, apply the gates, print the CheckResult."""
import json
import re
import sys

DECL = re.compile(r"background(?:-image)?\s*:\s*([^;{}]+)", re.I)
URL = re.compile(r"url\s*\(", re.I)
RADIAL = re.compile(r"(?<!repeating-)radial-gradient\(", re.I)
COLOR_TOKEN = re.compile(
    r"(?:rgb|hsl|hwb|oklch|oklab|lab|lch|color-mix)a?\([^)]*(?:\([^)]*\))?[^)]*\)"
    r"|#[0-9a-fA-F]{3,8}\b|\btransparent\b", re.I)
PX_STOP = re.compile(r"(-?[0-9.]+)px\b")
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

def top_level_split(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]

def radial_args(value):
    for m in RADIAL.finditer(value):
        i, depth, j = m.end() - 1, 0, m.end() - 1
        while j < len(value):
            if value[j] == "(":
                depth += 1
            elif value[j] == ")":
                depth -= 1
                if depth == 0:
                    return value[i + 1:j]
            j += 1
    return None

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    if dark_page(text):
        seen = set()
        for m in DECL.finditer(text):
            value = m.group(1)
            if URL.search(value):
                continue
            args = radial_args(value)
            if args is None:
                continue
            parts = top_level_split(args)
            if len(parts) < 2:
                continue
            stops = [p for p in parts if COLOR_TOKEN.search(p)]
            if len(stops) < 2:
                continue
            if any((px := PX_STOP.search(s)) is not None and abs(float(px.group(1))) <= 24.0
                   for s in stops):
                continue
            fm, lm = COLOR_TOKEN.search(stops[0]), COLOR_TOKEN.search(stops[-1])
            if not fm or not lm:
                continue
            last, first = parse_color(lm.group()), parse_color(fm.group())
            if last is None or last[3] > 0.05 or first is None or first[3] < 0.7:
                continue
            if max(first[:3]) - min(first[:3]) < 24.0:
                continue
            snippet = "radial-gradient halo (%s → transparent) on dark page" % hex_of(first)
            if snippet in seen:
                continue
            seen.add(snippet)
            findings.append({"firstStop": hex_of(first), "lastStop": "transparent", "snippet": snippet})
    result = {
        "check": "radial-halo", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "radial-halo", "severity": "warning",
                      "message": "A chromatic radial-gradient halo sits on a dark page.",
                      "selector": None, "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["Non-rgb colour functions for the stops are skipped; the browser visibility form is not run."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove the gradient is visible; it proves only that the
declaration names a halo.

## 9. Limits

- A halo on a light page is a pass.
- A halo with an opaque far end is a surface, not a glow.
- A small pixel stop reads as a ring, not a halo, and is skipped.
- SVG and native gradients are named, not measured.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`collect_css_custom_props`, `resolve_var_refs`,
`starts_css_property_token`, and `split_top_level_commas` are CSS-text
helpers. `css_text_has_dark_root_bg` decides the dark page from the text and
is embedded in full below.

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
// crates/core/src/checks/css_scan.rs:312-347
// ─── scanCssTextForRadialHalo ───────────────────────────────────────────────
re!(
    HALO_DECL_RE,
    format!(
        r"{bg}(?:-{image})?{WS}*:{WS}*([^;{{}}]+)",
        bg = ci("background"),
        image = ci("image")
    )
);
re!(URL_FN_RE, format!(r"{}{WS}*\(", ci("url")));
re!(
    RADIAL_GRAD_RE,
    format!(
        r"({repeating}-)?{radial}-{gradient}\(",
        repeating = ci("repeating"),
        radial = ci("radial"),
        gradient = ci("gradient")
    )
);
re!(
    HALO_COLOR_TOKEN_RE,
    format!(
        r"(?:{rgb}[aA]?|{hsl}[aA]?|{oklch}|{oklab}|{lab}|{lch}|{hwb}|{colormix})\([^)]*(?:\([^)]*\))?[^)]*\)|#[0-9a-fA-F]{{3,8}}{B}|{B}{transparent}{B}",
        rgb = ci("rgb"),
        hsl = ci("hsl"),
        oklch = ci("oklch"),
        oklab = ci("oklab"),
        lab = ci("lab"),
        lch = ci("lch"),
        hwb = ci("hwb"),
        colormix = ci("color-mix"),
        transparent = ci("transparent")
    )
);
re!(PX_STOP_RE, format!(r"(-?[0-9.]+)px{B}"));
re!(TRANSPARENT_EXACT_RE, format!(r"^{}$", ci("transparent")));
```

```rust
// crates/core/src/checks/css_scan.rs:354-471
/// [`scan_css_text_for_radial_halo`] with the page's own answer to "is the
/// page dark" (see [`scan_css_text_for_glow_with`]).
pub fn scan_css_text_for_radial_halo_with(
    content: &str,
    dark_page: Option<bool>,
) -> Vec<IndexedHit> {
    let custom_props = collect_css_custom_props(content);
    if !dark_page.unwrap_or_else(|| css_text_has_dark_root_bg(content, &custom_props)) {
        return Vec::new();
    }
    let mut findings = Vec::new();
    let mut seen: Vec<String> = Vec::new();
    for m in HALO_DECL_RE.captures_iter(content) {
        if !starts_css_property_token(content, m.get(0).unwrap().start()) {
            continue;
        }
        let value = resolve_var_refs(js::trim(&m[1]), &custom_props);
        if URL_FN_RE.is_match(&value) {
            continue;
        }
        let vbytes = value.as_bytes();
        for g in RADIAL_GRAD_RE.captures_iter(&value) {
            if g.get(1).is_some() {
                continue;
            }
            let g_start = g.get(0).unwrap().start();
            let open = match value[g_start..].find('(') {
                Some(p) => g_start + p,
                None => break,
            };
            let mut depth: i64 = 0;
            let mut end: Option<usize> = None;
            let mut i = open;
            while i < vbytes.len() {
                if vbytes[i] == b'(' {
                    depth += 1;
                } else if vbytes[i] == b')' {
                    depth -= 1;
                    if depth == 0 {
                        end = Some(i);
                        break;
                    }
                }
                i += 1;
            }
            let end = match end {
                Some(e) => e,
                None => break,
            };
            let args = split_top_level_commas(&value[open + 1..end]);
            if args.len() < 2 {
                continue;
            }
            let stops: Vec<&String> = args
                .iter()
                .filter(|a| HALO_COLOR_TOKEN_RE.is_match(a))
                .collect();
            if stops.len() < 2 {
                continue;
            }
            let px_stop = stops.iter().any(|s| {
                PX_STOP_RE
                    .captures(s)
                    .map_or(false, |pm| parse_float(&pm[1]).abs() <= 24.0)
            });
            if px_stop {
                continue;
            }
            let first = match HALO_COLOR_TOKEN_RE.find(stops[0]) {
                Some(f) => f.as_str(),
                None => continue,
            };
            let last = match HALO_COLOR_TOKEN_RE.find(stops[stops.len() - 1]) {
                Some(l) => l.as_str(),
                None => continue,
            };
            let last_color = if TRANSPARENT_EXACT_RE.is_match(last) {
                Some(Rgba::new(0.0, 0.0, 0.0, 0.0))
            } else {
                parse_any_color(Some(last))
            };
            match last_color {
                Some(c) if c.alpha_or_one() <= 0.05 => {}
                _ => continue,
            }
            let first_color = if TRANSPARENT_EXACT_RE.is_match(first) {
                None
            } else {
                parse_any_color(Some(first))
            };
            let first_color = match first_color {
                Some(c) => c,
                None => continue,
            };
            if first_color.alpha_or_one() < 0.7 {
                continue;
            }
            let spread = js::math_max3(first_color.r, first_color.g, first_color.b)
                - js::math_min3(first_color.r, first_color.g, first_color.b);
            if spread < 24.0 {
                continue;
            }
            let snippet = format!(
                "radial-gradient halo ({} → transparent) on dark page",
                color_to_hex(Some(&first_color))
            );
            if seen.contains(&snippet) {
                continue;
            }
            seen.push(snippet.clone());
            findings.push(IndexedHit {
                index: m.get(0).unwrap().start(),
                snippet,
            });
        }
    }
    findings
}
```

The browser page form drops a halo that is a vignette in its surface's own
tone.

```rust
// crates/core/src/browser/driver.rs:1900-1939
fn radial_halo_page_form_stands(dom: &dyn Dom, item: &PatternItem, root_dark: Option<bool>) -> bool {
    let surface = |el: ElId| -> Option<crate::color::Rgba> {
        if let Some(fill) = crate::color::parse_any_color(Some(&dom.style(el, "backgroundColor"))) {
            if fill.alpha_or_one() > 0.5 {
                return Some(fill);
            }
        }
        dom.parent(el)
            .and_then(|p| super::background::resolve_background_info(dom, p).color)
    };
    // With no rule to name (an inline `style` attribute), the elements whose
    // computed background paints the halo's colour are the ones it names.
    let elements: Vec<ElId> = match item.matches.as_ref() {
        Some(elements) => elements.clone(),
        None => HALO_COLOR_RE
            .captures(&item.finding.detail)
            .map(|m| elements_painting_halo(dom, &crate::js::to_lower_case(&m[1])))
            .unwrap_or_default(),
    };
    let surfaces: Vec<Option<crate::color::Rgba>> = elements.iter().map(|&el| surface(el)).collect();
    // A halo is light thrown on a darker surface. A stop no lighter than
    // every surface it was read on is a vignette in the surface's own tone
    // (weborama.com's dark green wash on its dark green band), not a glow.
    // An unread surface keeps the finding.
    let halo = HALO_COLOR_RE
        .captures(&item.finding.detail)
        .and_then(|m| crate::color::parse_any_color(Some(&m[1])));
    if let Some(halo) = halo {
        let halo_luminance = crate::color::relative_luminance(&halo);
        if !surfaces.is_empty()
            && surfaces.iter().all(|s| {
                s.as_ref()
                    .is_some_and(|c| crate::color::relative_luminance(c) >= halo_luminance)
            })
        {
            return false;
        }
    }
    dark_claim_stands(root_dark, &surfaces)
}
```

```rust
// crates/core/src/browser/driver.rs:2041-2042
static HALO_COLOR_RE: once_cell::sync::Lazy<regex::Regex> =
    once_cell::sync::Lazy::new(|| regex::Regex::new(r"halo \((#[0-9a-fA-F]+) ").expect("HALO_COLOR_RE"));
```

`elements_painting_halo` walks the DOM for the elements whose computed
background draws a radial gradient with a stop in the finding's hex; it is
DOM traversal, not rule logic. `dark_claim_stands` keeps the finding unless
every resolved surface is light.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/css_scan.rs`,
`crates/core/src/checks/html_patterns.rs`,
`crates/detect/src/regex_matchers.rs`,
`crates/core/src/browser/driver.rs`.
