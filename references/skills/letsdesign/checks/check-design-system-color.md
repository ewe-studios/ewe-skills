---
id: design-system-color
name: Color outside DESIGN.md
category: quality
severity: advisory
engines: [regex, static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/design_system.rs
  adapters: crates/html/src/static_engine.rs, crates/core/src/browser/driver.rs, crates/detect/src/config.rs
  fixtures: null
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: design-system-color

## 1. The law

A literal color is outside the DESIGN.md palette and the sidecar tonal ramps.
The check reports an advisory when a color is not within tolerance of any
allowed color.
Category: `quality`. Severity: `advisory`.

This may be legitimate, but it should be an intentional design-system
addition rather than drift.

The DESIGN.md format is in `../tokens/design-md.md`. The shared comparison
and status rules are in `../tokens/validation.md`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `colorValue` | string | A literal color: hex, `rgb()`, `rgba()`, `hsl()`, `hsla()`, or `oklch()`. |
| `allowedColors` | list of colors | Every `colors.*` value, every sidecar `colorMeta` canonical and tonal ramp value. |
| `allowedShadowColors` | list of colors | Every color in the sidecar `shadows` values. |
| `hasColors` | boolean | True when DESIGN.md or the sidecar declares at least one color. |

## 3. Extraction

```mermaid
flowchart LR
  A[DESIGN.md and sidecar] --> B[allowed colors and ramps] --> C[parse each literal] --> D[channel tolerance] --> E[pass or advisory]
```

### 3.1 Live server

Read the source text and linked CSS. The engine is
`check_source_design_system` in `crates/detect/src/design_system.rs`. It
scans each line with `CSS_COLOR_RE`, keeps a match only when
`is_probably_color_literal` confirms a style or script color context, and
passes the label to `is_allowed_color_raw`. A color in a `box-shadow` or
`text-shadow` context is checked against the sidecar shadow colors with the
stricter alpha rule.

### 3.2 Live browser

Read the computed `color`, `backgroundColor`, each visible side's
`border*Color`, and `outlineColor`. The engine is
`check_browser_design_system` in `crates/core/src/browser/driver.rs`. The
browser resolves `var(...)` to a computed color, so it judges what the
source scan cannot.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The engine is
`collect_static_design_system_findings` in `crates/html/src/static_engine.rs`.
It reads the same computed colors from the author cascade. Limits: no
resolved custom properties.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A color outside the palette is the same
shape in SwiftUI `foregroundStyle`, UIKit `UIColor`, Compose
`MaterialTheme.colorScheme`, and Android Views `textColor`. Read the declared
color and compare it to the palette. A declared color is not a measured
contrast. See `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The allowed set is built in `normalize_design_system`: every string in the
frontmatter `colors` object, every sidecar `colorMeta` entry's `canonical`
value, and every value in its `tonalRamp`. Shadow colors come from the
sidecar `shadows` list.

The parser `parse_design_color` accepts hex, `rgb()`, `rgba()`, `hsl()`,
`hsla()`, and `oklch()`, with a fallback for the common comma-separated
`hsl()` form. The comparison (`colors_close`) is the maximum absolute
difference in any red, green, or blue channel, against the constant
`COLOR_CHANNEL_TOLERANCE`. A shadow color also checks the alpha difference
against `SHADOW_ALPHA_TOLERANCE`.

| Value | Tolerance | Constant |
|---|---|---|
| Color channel | at most 6.0 of 255 in any red, green, or blue channel | `COLOR_CHANNEL_TOLERANCE` |
| Shadow color alpha | at most 0.02 absolute alpha difference | `SHADOW_ALPHA_TOLERANCE` |

### oklch conversion

`parse_any_color` reads `oklch(L C H)` with `L` in 0..1 (0..100 when it
writes `%`), `C` as the chroma, and `H` in degrees. It converts
`a = C * cos(H * pi / 180)` and `b = C * sin(H * pi / 180)`, then applies
the Ottosson OKLab-to-linear-sRGB matrix (reference white D65):

```text
l' = L + 0.3963377774*a + 0.2158037573*b
m' = L - 0.1055613458*a - 0.0638541728*b
s' = L - 0.0894841775*a - 1.2914855480*b
r =  4.0767416621*l'^3 - 3.3077115913*m'^3 + 0.2309699292*s'^3
g = -1.2684380046*l'^3 + 2.6097574011*m'^3 - 0.3413193965*s'^3
b = -0.0041960863*l'^3 - 0.7034186147*m'^3 + 1.7076147010*s'^3
```

Each channel is then hard-clamped to [0, 1] (no hue-preserving gamut
mapping), encoded through the sRGB transfer function
(`c <= 0.0031308 ? 12.92*c : 1.055*c^(1/2.4) - 0.055`), and rounded to the
nearest 0-255 integer. Alpha comes from the optional `/ A` part.

These values always pass: an empty value, `transparent`, `currentcolor`,
`inherit`, `initial`, a value that contains `var(...)`, a value with alpha at
or below 0.05, and a value the parser cannot read.

Status rules:

| Situation | Status |
|---|---|
| No DESIGN.md | `not-applicable` |
| DESIGN.md with no colors | `not-applicable` for this check |
| `var()` in a source scan | `unknown` for that value |
| Color outside the set | `advisory` |
| Every sampled color allowed | `pass` |

```rust
const COLOR_CHANNEL_TOLERANCE: f64 = 6.0;
const SHADOW_ALPHA_TOLERANCE: f64 = 0.02;
```

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. When there is no DESIGN.md, or `hasColors` is false, the check is
   `not-applicable`. A check with no allowlist proves nothing.
2. Build `allowedColors` from every string in the frontmatter `colors`
   object, every sidecar `colorMeta` entry's `canonical` value, and every
   value in its `tonalRamp`. Build `allowedShadowColors` from every color
   read out of the sidecar `shadows` values.
3. Parse a color: hex, `rgb()`/`rgba()`, `hsl()`/`hsla()`, `oklch()`, with a
   fallback for the common comma-separated `hsl()` form. Convert every
   parsed color to red, green, blue, alpha channels.
4. Normalize the label: trim and collapse whitespace runs to one space.
5. Judge a color:
   - Always pass: empty, `transparent`, `currentcolor`, `inherit`,
     `initial`, a value containing `var(`, a value the parser cannot read,
     and a value with alpha at or below 0.05.
   - Otherwise compare the parsed color against every allowed color. Two
     colors match when the maximum absolute difference in any red, green, or
     blue channel is at or below `COLOR_CHANNEL_TOLERANCE` = 6.0 (of 255).
   - Match: pass. No match: advisory.
6. In a `box-shadow` or `text-shadow` context, use the shadow rule instead:
   the color must also be within `SHADOW_ALPHA_TOLERANCE` = 0.02 absolute
   alpha of a shadow color. With no shadow colors in the sidecar, the value
   is not allowed and reports.

Status rules: `var()` in a source scan yields `unknown`; the browser judges
the computed color. Tie-breaks: a color key is the rounded red, green, blue
triple; duplicate keys are merged.

## 5. Result JSON

```json
{
  "check": "design-system-color",
  "surface": "server",
  "target": "src/theme.css",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "design-system-color",
      "severity": "advisory",
      "message": "Undocumented color #ff0000 is outside DESIGN.md colors",
      "selector": null,
      "file": "src/theme.css",
      "line": 7,
      "snippet": "color: #ff0000;",
      "values": { "color": "#ff0000", "channelDelta": 255 },
      "advisory": true
    }
  ],
  "inputs": { "color": "#ff0000" },
  "evidence": { "file": "src/theme.css", "line": 7 },
  "notes": []
}
```

## 6. Examples

Should flag. A red not in the palette.

```css
.accent { color: #ff0000; }
```

Should pass. The declared primary color.

```css
.accent { color: #b8422e; }
```

There is no fixture directory entry for this check.

Verified against: no antipattern fixture and no detect golden; the source tests in `crates/detect/src/design_system.rs` and `crates/browser/tests/design_system_palette.rs` cover the rule.

## 7. Source fidelity

The Rust law is `is_allowed_color_raw`, `is_allowed_shadow_color_raw`,
`parse_design_color`, `colors_close`, and `css_color_label` in
`crates/detect/src/design_system.rs`. The static adapter is
`collect_static_design_system_findings` in `crates/html/src/static_engine.rs`.
The browser adapter is `check_browser_design_system` in
`crates/core/src/browser/driver.rs`. The value-level ignore uses a color key
in `crates/detect/src/config.rs`. The JavaScript original is
`design-system.mjs`. No `JS-PARITY` note exists. The code is embedded in
section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small script that parses the palette and ramps, then reads
each literal color with `cssparser`, converts it to red, green, blue
channels, and compares the maximum channel difference against 6.0. The
script cannot resolve `var(...)` in source; the browser can.

Runnable fallback, source-scan surface:

```python
#!/usr/bin/env python3
"""design-system-color on a source file. Pure Python.

It reads the frontmatter `colors` object and the sidecar `DESIGN.json`
`extensions.colorMeta` / `extensions.shadows`, then scans the target for
hex/rgb/hsl/oklch literals in color-ish contexts. It cannot resolve `var(...)`
and it does not run a browser, so it judges literal colors only.
Usage: python design_system_color.py DESIGN.md DESIGN.json src/theme.css
"""
import json, math, re, sys

CHANNEL_TOL = 6.0
SHADOW_ALPHA_TOL = 0.02


def encode_srgb_channel(x):
    c = min(1.0, max(0.0, x))
    v = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055
    return round(v * 255)


def oklab_to_rgb(l, a, b):
    l_ = l + 0.3963377774 * a + 0.2158037573 * b
    m_ = l - 0.1055613458 * a - 0.0638541728 * b
    s_ = l - 0.0894841775 * a - 1.2914855480 * b
    lc, mc, sc = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc
    g = -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc
    b = -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc
    return r, g, b


def parse_oklch(v):
    m = re.match(
        r"oklch\(\s*([0-9.]+)(%?)\s*[, ]\s*([0-9.]+)\s*[, ]\s*(-?[0-9.]+)"
        r"(?:deg)?(?:\s*/\s*([0-9.]+)(%?))?\s*\)",
        v,
    )
    if not m:
        return None
    l = float(m.group(1))
    if m.group(2) == "%":
        l /= 100.0
    c = float(m.group(3))
    h = float(m.group(4))
    a = c * math.cos(h * math.pi / 180.0)
    b = c * math.sin(h * math.pi / 180.0)
    r, g, b = oklab_to_rgb(l, a, b)
    alpha = 1.0
    if m.group(5) is not None:
        alpha = float(m.group(5))
        if m.group(6) == "%":
            alpha /= 100.0
    return (encode_srgb_channel(r), encode_srgb_channel(g),
            encode_srgb_channel(b), alpha)


def parse_color(v):
    v = v.strip().lower()
    if v.startswith("#"):
        h = v[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (1.0,)
        if len(h) == 8:
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (int(h[6:8], 16) / 255.0,)
        return None
    m = re.match(r"rgba?\(([^)]+)\)", v)
    if m:
        parts = [p.strip() for p in m.group(1).replace("/", ",").split(",")]
        nums = [float(p) for p in parts if re.match(r"^[0-9.]+$", p)]
        if len(nums) == 3:
            return tuple(nums) + (1.0,)
        if len(nums) == 4:
            return tuple(nums)
        return None
    m = re.match(r"hsla?\(([^)]+)\)", v)
    if m:
        parts = [p.strip() for p in m.group(1).replace("/", ",").split(",")]
        nums = [float(p.rstrip("%")) for p in parts if re.match(r"^[0-9.]+%?$", p)]
        if len(nums) >= 3:
            h, s, l = nums[0] % 360, min(1.0, nums[1] / 100.0), min(1.0, nums[2] / 100.0)
            q = l * (1 + s) if l < 0.5 else l + s - l * s
            p = 2 * l - q

            def hue(t):
                t = t % 1.0
                if t < 1 / 6:
                    return p + (q - p) * 6 * t
                if t < 1 / 2:
                    return q
                if t < 2 / 3:
                    return p + (q - p) * (2 / 3 - t) * 6
                return p

            a = nums[3] if len(nums) == 4 else 1.0
            return (round(hue(h / 360 + 1 / 3) * 255), round(hue(h / 360) * 255),
                    round(hue(h / 360 - 1 / 3) * 255), a)
    if v.startswith("oklch("):
        return parse_oklch(v)
    return None


def colors_close(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2])) <= CHANNEL_TOL


def load_allowed(design_path, sidecar_path):
    try:
        text = open(design_path, encoding="utf-8").read()
    except OSError:
        return [], [], False
    m = re.search(r"^---\s*\n(.*?)\n---", text, re.S)
    fm = m.group(1) if m else text
    allowed, shadow = [], []
    for val in re.findall(r"(?:^|\n)\s*[\w.-]+\s*:\s*(['\"]?)(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|hsla?\([^)]*\)|oklch\([^)]*\))\1[^\n]*\n", fm):
        c = parse_color(val[1])
        if c:
            allowed.append(c)
    try:
        side = json.load(open(sidecar_path, encoding="utf-8"))
    except (OSError, ValueError):
        side = {}
    for meta in (side.get("extensions", {}).get("colorMeta") or {}).values():
        if isinstance(meta, dict):
            if isinstance(meta.get("canonical"), str):
                c = parse_color(meta["canonical"])
                if c:
                    allowed.append(c)
            for v in (meta.get("tonalRamp") or []):
                c = parse_color(v) if isinstance(v, str) else None
                if c:
                    allowed.append(c)
    for entry in (side.get("extensions", {}).get("shadows") or []):
        if isinstance(entry, dict) and isinstance(entry.get("value"), str):
            for m in re.finditer(r"#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|hsla?\([^)]*\)|oklch\([^)]*\)", entry["value"]):
                c = parse_color(m.group(0))
                if c:
                    shadow.append(c)
    return allowed, shadow, True


def shadow_allowed(c, shadows):
    return any(colors_close(c, s) and abs(c[3] - s[3]) <= SHADOW_ALPHA_TOL
               for s in shadows)


def run(design_path, sidecar_path, target):
    allowed, shadows, has = load_allowed(design_path, sidecar_path)
    if not has:
        print(json.dumps({"check": "design-system-color", "status": "not-applicable",
                          "findings": []}, indent=2))
        return
    if not allowed:
        print(json.dumps({"check": "design-system-color", "status": "not-applicable",
                          "findings": [], "notes": ["no colors"]}, indent=2))
        return
    color_re = re.compile(r"#[0-9a-fA-F]{3,8}(?![a-zA-Z0-9])|rgba?\([^)]+\)|hsla?\([^)]+\)|oklch\([^)]+\)")
    ctx = re.compile(r"(?:color|background(?:-color|-image)?|border(?:-(?:top|right|bottom|left))?(?:-color)?|outline(?:-color)?|box-shadow|text-shadow|fill|stroke)\s*:\s*", re.I)
    out = []
    for i, line in enumerate(open(target, encoding="utf-8"), 1):
        if re.match(r"\s*(//|/\*|\*|<!--)", line):
            continue
        for m in color_re.finditer(line):
            raw = m.group(0)
            before = line[:m.start()]
            if not ctx.search(before):
                continue
            if "var(" in raw or raw.lower() in ("transparent", "currentcolor",
                                                "inherit", "initial"):
                continue
            c = parse_color(raw)
            if c is None or c[3] <= 0.05:
                continue
            if any(colors_close(c, a) for a in allowed):
                continue
            if re.search(r"(box-shadow|text-shadow)\s*:", before, re.I) \
                    and shadow_allowed(c, shadows):
                continue
            out.append({"check": "design-system-color", "severity": "advisory",
                        "message": f"Undocumented color {raw} is outside DESIGN.md colors",
                        "file": target, "line": i, "snippet": line.strip(),
                        "values": {"color": raw}, "advisory": True})
    print(json.dumps({"check": "design-system-color", "surface": "server",
                      "target": target, "status": "advisory" if out else "pass",
                      "severity": "advisory", "findings": out,
                      "inputs": {}, "evidence": {}, "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
```

## 9. Limits

- A `var(...)` value is a blind spot in a source scan and passes there.
- A value with alpha at or below 0.05 is effectively transparent and passes.
- The browser judges the computed value, not the source that produced it.
- The check judges membership in the declared system, not taste.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/detect/src/design_system.rs:31-32,97-105
const COLOR_CHANNEL_TOLERANCE: f64 = 6.0;
const SHADOW_ALPHA_TOLERANCE: f64 = 0.02;

re!(
    CSS_COLOR_RE,
    format!(
        "#[0-9a-fA-F]{{3,8}}(?-u:\\b)|{rgb}[aA]?\\([^)]+\\)|{oklch}\\([^)]+\\)|{hsl}[aA]?\\([^)]+\\)",
        rgb = ci("rgb"),
        oklch = ci("oklch"),
        hsl = ci("hsl")
    )
);
```

```rust
// crates/detect/src/design_system.rs:633-711
pub fn css_color_label(raw: &str) -> String {
    WS_RUN_RE.replace_all(js::trim(raw), " ").into_owned()
}

pub fn color_key(color: &Rgba) -> String {
    format!(
        "{},{},{}",
        number_to_string(color.r),
        number_to_string(color.g),
        number_to_string(color.b)
    )
}

fn colors_close(a: &Rgba, b: &Rgba) -> bool {
    js::math_max3((a.r - b.r).abs(), (a.g - b.g).abs(), (a.b - b.b).abs())
        <= COLOR_CHANNEL_TOLERANCE
}

fn hsl_to_rgb(hh: f64, ss: f64, ll: f64, alpha: f64) -> Rgba {
    let h = (((hh % 360.0) + 360.0) % 360.0) / 360.0;
    let s = js::math_max(0.0, js::math_min(1.0, ss));
    let l = js::math_max(0.0, js::math_min(1.0, ll));
    let hue2rgb = |p: f64, q: f64, mut t: f64| {
        if t < 0.0 {
            t += 1.0;
        }
        if t > 1.0 {
            t -= 1.0;
        }
        if t < 1.0 / 6.0 {
            return p + (q - p) * 6.0 * t;
        }
        if t < 1.0 / 2.0 {
            return q;
        }
        if t < 2.0 / 3.0 {
            return p + (q - p) * (2.0 / 3.0 - t) * 6.0;
        }
        p
    };
    let q = if l < 0.5 {
        l * (1.0 + s)
    } else {
        l + s - l * s
    };
    let p = 2.0 * l - q;
    Rgba::new(
        math_round(hue2rgb(p, q, h + 1.0 / 3.0) * 255.0),
        math_round(hue2rgb(p, q, h) * 255.0),
        math_round(hue2rgb(p, q, h - 1.0 / 3.0) * 255.0),
        alpha,
    )
}

re!(
    HSL_FALLBACK_RE,
    format!(
        "{hsl}[aA]?\\({WS}*([-0-9.]+)(?:{deg})?{WS}*,?{WS}*([0-9.]+)%{WS}*,?{WS}*([0-9.]+)%(?:{WS}*[,/]{WS}*([0-9.]+))?{WS}*\\)",
        hsl = ci("hsl"),
        deg = ci("deg")
    )
);

pub fn parse_design_color(value: &str) -> Option<Rgba> {
    let text = js::trim(value);
    if let Some(parsed) = parse_any_color(Some(text)) {
        return Some(parsed);
    }
    let m = HSL_FALLBACK_RE.captures(text)?;
    Some(hsl_to_rgb(
        parse_float(&m[1]),
        parse_float(&m[2]) / 100.0,
        parse_float(&m[3]) / 100.0,
        m.get(4).map(|a| parse_float(a.as_str())).unwrap_or(1.0),
    ))
}
```

```rust
// crates/detect/src/design_system.rs:1556-1595
pub fn is_allowed_color_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| d.has_colors) else {
        return true;
    };
    let text = js::to_lower_case(js::trim(raw));
    if text.is_empty()
        || text == "transparent"
        || text == "currentcolor"
        || text == "inherit"
        || text == "initial"
    {
        return true;
    }
    if text.contains("var(") {
        return true;
    }
    let Some(parsed) = parse_design_color(&text) else {
        return true;
    };
    if parsed.alpha_or_one() <= 0.05 {
        return true;
    }
    ds.allowed_color_keys
        .iter()
        .any(|(_, entry)| colors_close(&parsed, &entry.color))
}

pub fn is_allowed_shadow_color_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| !d.allowed_shadow_colors.is_empty()) else {
        return false;
    };
    let Some(parsed) = parse_design_color(&js::to_lower_case(js::trim(raw))) else {
        return false;
    };
    ds.allowed_shadow_colors.iter().any(|entry| {
        colors_close(&parsed, entry)
            && (parsed.alpha_or_one() - entry.alpha_or_one()).abs() <= SHADOW_ALPHA_TOLERANCE
    })
}
```

```rust
// crates/detect/src/design_system.rs:799-854,1079-1096
fn add_design_color(out: &mut DesignSystem, value: &str, label: Option<&str>) {
    let Some(parsed) = parse_design_color(value) else {
        return;
    };
    let key = color_key(&parsed);
    let label = label
        .map(|l| l.to_string())
        .unwrap_or_else(|| css_color_label(value));
    if let Some((_, entry)) = out.allowed_color_keys.iter_mut().find(|(k, _)| *k == key) {
        entry.labels.push(label);
    } else {
        out.allowed_color_keys.push((
            key,
            AllowedColor {
                color: parsed,
                labels: vec![label],
            },
        ));
    }
}

fn add_color_object(out: &mut DesignSystem, colors: Option<&Value>, prefix: &str) {
    let Some(Value::Object(colors)) = colors else {
        return;
    };
    for (name, value) in colors {
        if let Value::String(s) = value {
            add_design_color(out, s, Some(&format!("{prefix}.{name}")));
        }
    }
}

fn add_sidecar_colors(out: &mut DesignSystem, sidecar: Option<&Value>) {
    let Some(color_meta) = sidecar
        .and_then(|s| s.get("extensions"))
        .and_then(|e| e.get("colorMeta"))
        .and_then(|c| c.as_object())
    else {
        return;
    };
    for (name, meta) in color_meta {
        let Some(meta) = meta.as_object() else {
            continue;
        };
        if let Some(Value::String(c)) = meta.get("canonical") {
            add_design_color(out, c, Some(&format!("sidecar.{name}")));
        }
        if let Some(Value::Array(ramp)) = meta.get("tonalRamp") {
            for (index, value) in ramp.iter().enumerate() {
                if let Value::String(v) = value {
                    add_design_color(out, v, Some(&format!("sidecar.{name}.tonalRamp[{index}]")));
                }
            }
        }
    }
}

fn add_sidecar_shadows(out: &mut DesignSystem, sidecar: Option<&Value>) {
    let Some(Value::Array(shadows)) = sidecar
        .and_then(|s| s.get("extensions"))
        .and_then(|e| e.get("shadows"))
    else {
        return;
    };
    for entry in shadows {
        let Some(Value::String(value)) = entry.get("value") else {
            continue;
        };
        for m in CSS_COLOR_RE.find_iter(value) {
            if let Some(parsed) = parse_design_color(m.as_str()) {
                out.allowed_shadow_colors.push(parsed);
            }
        }
    }
}
```

```rust
// crates/detect/src/design_system.rs:1997-2019
if ds.has_colors {
    for m in CSS_COLOR_RE.find_iter(line) {
        if !is_probably_color_literal(line, m.start(), m.as_str()) {
            continue;
        }
        let raw = css_color_label(m.as_str());
        if is_allowed_color_raw(&raw, Some(ds)) {
            continue;
        }
        if is_shadow_property_context(line, m.start())
            && is_allowed_shadow_color_raw(&raw, Some(ds))
        {
            continue;
        }
        findings.push(make_design_finding(
            "design-system-color",
            file_path,
            &format!("Undocumented color {raw} is outside DESIGN.md colors"),
            line_num,
            &raw,
        ));
    }
}
```

```rust
// crates/html/src/static_engine.rs:243-284
if ds.has_colors {
    let mut color_checks: Vec<(String, &str)> = Vec::new();
    if has_direct_text(&el) {
        color_checks.push(("text color".to_string(), sv(style, "color")));
    }
    if !is_transparent_css(sv(style, "backgroundColor")) {
        color_checks.push(("background".to_string(), sv(style, "backgroundColor")));
    }
    for side in ["Top", "Right", "Bottom", "Left"] {
        if pf0(sv(style, &format!("border{side}Width"))) > 0.0 {
            color_checks.push((
                format!("border-{}", side.to_ascii_lowercase()),
                sv(style, &format!("border{side}Color")),
            ));
        }
    }
    if pf0(sv(style, "outlineWidth")) > 0.0 {
        color_checks.push(("outline".to_string(), sv(style, "outlineColor")));
    }

    for (kind, raw) in color_checks {
        let label = css_color_label(raw);
        if is_allowed_color_raw(&label, Some(ds)) {
            continue;
        }
        let key = format!("{kind}:{label}");
        if seen_colors.contains(&key) {
            continue;
        }
        seen_colors.push(key);
        findings.push(make_design_finding(
            "design-system-color",
            file_path,
            &format!(
                "{kind} {label} on {tag}{} is outside DESIGN.md colors",
                sample_text(&el)
            ),
            0.0,
            &label,
        ));
    }
}
```

```rust
// crates/core/src/browser/driver.rs:430-472
if ds.has_colors {
    let mut color_checks: Vec<(String, String)> = Vec::new();
    if browser_has_direct_text(dom, el) {
        color_checks.push(("text color".to_string(), dom.style(el, "color")));
    }
    let bg = dom.style(el, "backgroundColor");
    if !is_browser_transparent_css(&bg) {
        color_checks.push(("background".to_string(), bg));
    }
    for side in ["Top", "Right", "Bottom", "Left"] {
        if super::dom::style_px(dom, el, &format!("border{side}Width")) > 0.0 {
            color_checks.push((
                format!("border-{}", crate::js::to_lower_case(side)),
                dom.style(el, &format!("border{side}Color")),
            ));
        }
    }
    if super::dom::style_px(dom, el, "outlineWidth") > 0.0 {
        color_checks.push(("outline".to_string(), dom.style(el, "outlineColor")));
    }
    for (kind, raw) in color_checks {
        let label = WS_RE.replace_all(crate::js::trim(&raw), " ").into_owned();
        if is_browser_design_color_allowed(&label, Some(ds)) {
            continue;
        }
        let key = format!("{kind}:{label}");
        if seen.colors.contains(&key) {
            continue;
        }
        seen.colors.push(key);
        findings.push(ignore(
            "design-system-color",
            format!(
                "{} {} on {}{} is outside DESIGN.md colors",
                kind,
                label,
                tag,
                browser_sample_text(dom, el)
            ),
            label,
        ));
    }
}
```

The source-scan gates `is_probably_color_literal` and
`is_shadow_property_context` test that the match sits in a style or script
color-property context (the `color`, `background*`, `border*-color`,
`outline-color`, `box-shadow`, `text-shadow`, `fill`, `stroke` properties, or
their `fontSize`-style camelCase forms); a `#` value in an attribute selector
or a `>` `<` context is not a color literal.

```rust
// crates/foundation/src/color.rs:468-478,500-543
fn clamp01(x: f64) -> f64 {
    if x.is_finite() {
        math_max(0.0, math_min(1.0, x))
    } else {
        0.0
    }
}

fn encode_srgb_channel(x: f64) -> f64 {
    let c = clamp01(x);
    let v = if c <= 0.0031308 {
        12.92 * c
    } else {
        1.055 * math_pow(c, 1.0 / 2.4) - 0.055
    };
    math_round(v * 255.0)
}

fn linear_srgb_to_color(r: f64, g: f64, b: f64) -> Rgba {
    Rgba::new(
        encode_srgb_channel(r),
        encode_srgb_channel(g),
        encode_srgb_channel(b),
        1.0,
    )
}

pub fn oklab_to_rgb(l: f64, a: f64, b: f64) -> Rgba {
    let l_ = l + 0.3963377774 * a + 0.2158037573 * b;
    let m_ = l - 0.1055613458 * a - 0.0638541728 * b;
    let s_ = l - 0.0894841775 * a - 1.2914855480 * b;
    let lc = l_ * l_ * l_;
    let mc = m_ * m_ * m_;
    let sc = s_ * s_ * s_;
    linear_srgb_to_color(
        4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc,
        -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc,
        -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc,
    )
}

pub fn oklch_to_rgb(l: f64, c: f64, h: f64) -> Rgba {
    let h_rad = (h * std::f64::consts::PI) / 180.0;
    oklab_to_rgb(l, c * math_cos(h_rad), c * math_sin(h_rad))
}
```

The OKLab matrix above is the Ottosson matrix built on the D65 reference
white. Out-of-gamut channels are hard-clamped by `clamp01`, then encoded by
the sRGB transfer function in `encode_srgb_channel` and rounded to 0-255.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/design_system.rs`,
`crates/html/src/static_engine.rs`, `crates/core/src/browser/driver.rs`,
`crates/detect/src/config.rs`.
