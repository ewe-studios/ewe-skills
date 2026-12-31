---
id: gray-on-color
name: Gray text on colored background
category: quality
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/gray-on-color.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Gray text on colored background

## 1. The law

Gray text looks washed out on a coloured background. The check fails an
element whose ink is gray and whose surface reads as colour. The category is
`quality`. The severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `textColor` | color | The ink colour of the element. |
| `effectiveBg` | color or null | The composited background, or null when no opaque surface resolves. |
| `effectiveBgStops` | list of colors | The gradient stops to score when no opaque surface resolves. |
| `classList` | string | The element `class` attribute, for the Tailwind form. |

A surface that cannot read computed colour reads the class list instead.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `color` and
`background` declarations and the `class` attributes. The class form in
section 4 runs over the class text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
these computed values:

- `color`
- `background-color`
- `background-image`

The browser resolves the effective background through the ancestor chain. It
composites translucent ink over the background before scoring. Read
`el.className` for the class form.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared `color` and `background`. State the limits: no
layout, no compositing over an image, no real interaction state. A Scalable
Vector Graphics (SVG) file paints text with `fill`; the gray and colour
tests can run on `fill` and the underlying paint, but the class form is for
HyperText Markup Language (HTML) only.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a gray foreground on a coloured fill.

- SwiftUI: `Text("x").foregroundStyle(.gray)` over a coloured `background`.
- UIKit: `UILabel.textColor` and `view.backgroundColor`.
- Jetpack Compose: `TextStyle(color = Color.Gray)` over a coloured
  `Modifier.background`.
- Flutter: `TextStyle(color: Colors.grey)` over a coloured `Container`.

A source read can run the gray-ink and colour-surface tests on declared
colours. It cannot prove the rendered colour or the composited surface. Point
to `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The ink test, `is_gray_ink` in `crates/foundation/src/color.rs`, needs all of
these:

| Condition | Value |
|---|---|
| Hue Saturation Lightness (HSL) saturation | Less than 0.2. |
| HSL lightness | More than 0.3 and less than 0.85. |

Near-white and near-black are the two neutral inks a coloured surface is
meant to carry, so they are not gray. `GRAY_INK_MIN_LIGHTNESS` is 0.3 and
`GRAY_INK_MAX_LIGHTNESS` is 0.85.

The surface test, `background_reads_as_colour` in
`crates/core/src/checks/rules.rs`, needs both of these:

| Condition | Value |
|---|---|
| Channel spread | 40 or more, and the floor rises by the square root of how far the colour sits under a relative luminance of 0.01. |
| Pale tint guard | Oklab lightness-chroma-hue (OKLCH) lightness under 0.9, or OKLCH chroma 0.09 or more. |

Two linearizations appear and use different thresholds, both from the
source. The channel-spread scale reads relative luminance with the WCAG 2.x
rule (`c <= 0.03928`). The OKLCH conversion linearizes with the sRGB
transfer (`c <= 0.04045`). They are not interchangeable.

The class form pairs a gray text utility with a solid colour fill utility:

- Gray text: `text-gray|slate|zinc|neutral|stone-<shade>` with shade under
  700, not behind a state variant.
- Colour fill: `bg-<hue>-<shade>` with shade not 50 and not 100, not an
  opacity tint, not behind a state variant.

The exact class regexes, all case-sensitive with an ASCII word boundary and
ASCII digits:

- `TW_GRAY_TEXT` (`crates/core/src/checks/rules.rs`):
  `\btext-(?:gray|slate|zinc|neutral|stone)-[0-9]+\b`
- `TW_COLOR_BG` (`crates/core/src/checks/rules.rs`):
  `\bbg-(?:red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-[0-9]+\b`
- `GRAY_TEXT_RE` (`crates/detect/src/regex_matchers.rs`, the line matcher):
  `\btext-(?:gray|slate|zinc|neutral|stone)-([0-9]+)\b`, with the shade as
  capture group 1.

`in_state_variant(s, start)` decides whether the utility starting at `start`
sits behind a state variant. The class token's prefix (from the last
whitespace before `start` up to `start`) must end with `:`, and one of the
`:`-separated variants, with a leading `!` trimmed, must be `hover`, `focus`,
`focus-visible`, `focus-within`, `active`, `visited`, `disabled`, `checked`,
`open`, `enabled`, `invalid`, or `placeholder`, or start with `group-`,
`peer-`, `aria-`, or `data-`. Those paint only in that state, so they say
nothing about the resting colours. Breakpoint and theme variants (`md:`,
`dark:`) apply at rest and still count.

`gray_on_color_pairs(line, gray_class, index)` in
`crates/detect/src/regex_matchers.rs` returns the scopes a gray text class
may pair with: the containing markup tag of the byte at `index`, split into
exclusive ternary-arm scopes (`exclusive_class_scopes`), filtered to the
scopes that still contain `gray_class`. A gray class only pairs with a
chromatic background inside the same markup tag and the same ternary arm.

Pass: the ink is not gray, or the surface does not read as colour, or no
class pair matches. Fail: gray ink sits on a surface that reads as colour.
There is no advisory condition.

Finding text:

- `text #hex on bg #hex`
- `text #hex on bg gradient(#hex, #hex)`
- `text-gray-400 on bg-blue-600`

### Portable algorithm

Inputs: `textColor` (color), `effectiveBg` (color or null),
`effectiveBgStops` (list of colors), `classList` (string).

Computed form.

1. Parse `textColor` and each background into red, green, blue channels on a
   0 to 255 scale. When `effectiveBg` is null, score every stop in
   `effectiveBgStops`. When both are missing, the surface cannot decide and
   must not report.
2. Relative luminance of a colour: linearize each channel
   (`c / 12.92` when `c <= 0.03928`, else `((c + 0.055) / 1.055) ^ 2.4`),
   then `0.2126 R + 0.7152 G + 0.0722 B`.
3. The ink is gray when both hold. Hue-Saturation-Lightness (HSL):
   `max` and `min` are the largest and smallest channel over 255,
   `lightness = (max + min) / 2`, `d = max - min`, and
   `saturation = 0` when `d <= 0` or the lightness is 0 or 1, else
   `d / (1 - abs(2 * lightness - 1))`.
   - `saturation < 0.2`.
   - `0.3 < lightness < 0.85`.
4. A background reads as colour when both hold:
   - `L` is its relative luminance. `scale = 1` when `L >= 0.01`, else
     `sqrt(0.01 / max(L, 0.0001))`. The channel spread, `max - min` on 0 to
     255, must be at least `40 * scale`.
   - Convert to Oklab Lightness-Chroma-Hue (OKLCH). Linearize each channel
     with the sRGB transfer (`c / 12.92` when `c <= 0.04045`, else
     `((c + 0.055) / 1.055) ^ 2.4`), then:
     `l = (0.4122214708 R + 0.5363325363 G + 0.0514459929 B) ^ (1/3)`,
     `m = (0.2119034982 R + 0.6806995451 G + 0.1073969566 B) ^ (1/3)`,
     `s = (0.0883024619 R + 0.2817188376 G + 0.6299787005 B) ^ (1/3)`,
     `lightness = 0.2104542553 l + 0.7936177850 m - 0.0040720468 s`,
     `a = 1.9779984951 l - 2.4285922050 m + 0.4505937099 s`,
     `bb = 0.0259040371 l + 0.7827717662 m - 0.8086757660 s`,
     `chroma = sqrt(a^2 + bb^2)`.
     Colour when `lightness < 0.9` or `chroma >= 0.09`.
5. Computed fail: the ink is gray and every background reads as colour.

Class form.

6. A gray text utility is `text-gray|slate|zinc|neutral|stone-<shade>` with
   shade under 700, not behind a state variant. A colour fill is
   `bg-<hue>-<shade>` with shade not 50 and not 100, not an opacity tint
   (`bg-blue-500/10`), not behind a state variant.
7. Class fail: a gray text utility and a colour fill utility apply at rest in
   the same class scope.

Pass: neither form fires. Fail: either form fires, severity warning. There is
no advisory condition.

## 5. Result JSON

```json
{
  "check": "gray-on-color",
  "surface": "browser",
  "target": "tests/fixtures/antipatterns/gray-on-color.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "gray-on-color",
      "severity": "warning",
      "message": "Gray text sits on a coloured background and reads washed out.",
      "selector": "#flag-gray-on-navy",
      "file": "tests/fixtures/antipatterns/gray-on-color.html",
      "line": 29,
      "snippet": "text #d1d5db on bg #1e3a8a",
      "values": {
        "ink": "#d1d5db",
        "bg": "#1e3a8a"
      },
      "advisory": false
    }
  ],
  "inputs": {
    "textColor": "#d1d5db",
    "effectiveBg": "#1e3a8a"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag, from the fixture
`tests/fixtures/antipatterns/gray-on-color.html`:

```html
<div class="swatch" id="flag-gray-on-navy" style="background: #1e3a8a; color: #d1d5db">Gray copy on a mid navy panel reads washed out.</div>
```

The expected finding count is 6 across the fixture.

Should pass, same fixture:

```html
<div class="swatch" id="pass-off-white-on-navy" style="background: #1e3a8a; color: #e5e7eb">Off-white copy on a mid navy panel is the light neutral ink.</div>
```

Should pass by class:

```html
<div class="swatch text-gray-800 bg-yellow-400" id="pass-tailwind-gray-800">A gray-800 utility on a yellow fill is near-black ink.</div>
```

The golden case is `detect-fixture-json-gray-on-color-html.json`.

```mermaid
flowchart LR
  A[surface] --> B[read ink and background]
  B --> C{ink is gray and background reads as colour}
  C -->|yes| D[fail]
  C -->|no| E[pass]
```

Verified against: fixture `tests/fixtures/antipatterns/gray-on-color.html`; golden `tests/oracle/golden/detect-fixture-json-gray-on-color-html.json` (six findings).

## 7. Source fidelity

Rust: the computed form is `contrast_findings` in
`crates/core/src/checks/rules.rs`, which calls `is_gray_ink` and
`background_reads_as_colour`. The class form uses `find_resting_gray_text` and
`find_gray_on_color_bg` in the same file. The text engine matcher is in
`crates/detect/src/regex_matchers.rs`. The JavaScript is `checkColors` in
`checks.mjs`. The numbers must stay the same on both sides. No `JS-PARITY`
mark is needed. The code is embedded in section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, the runnable script below uses `playwright`.
It reads the computed `color` and `background-color`, converts to HSL and
OKLCH, tests the computed form of section 4, and prints the `CheckResult`. It
does not implement the class form, and it cannot prove which colour the ink
takes under a gradient or an image.

```javascript
#!/usr/bin/env node
// Fallback for gray-on-color, computed form only. Node.js + playwright.
const { chromium } = require("playwright");

function parseRgb(s) {
  const m = s.match(/rgba?\(([^)]+)\)/);
  if (!m) return null;
  const parts = m[1].split(",").map(Number);
  return { r: parts[0], g: parts[1], b: parts[2], a: parts.length > 3 ? parts[3] : 1 };
}

function relLuminance(c) {
  const lin = (v) => {
    const ch = v / 255;
    return ch <= 0.03928 ? ch / 12.92 : Math.pow((ch + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
}

function lightnessSaturation(c) {
  const max = Math.max(c.r, c.g, c.b) / 255;
  const min = Math.min(c.r, c.g, c.b) / 255;
  const l = (max + min) / 2;
  const d = max - min;
  const s = d <= 0 || l <= 0 || l >= 1 ? 0 : d / (1 - Math.abs(2 * l - 1));
  return { l, s };
}

function isGrayInk(c) {
  const { l, s } = lightnessSaturation(c);
  return s < 0.2 && l > 0.3 && l < 0.85;
}

function backgroundReadsAsColour(c) {
  const lum = relLuminance(c);
  const scale = lum >= 0.01 ? 1 : Math.sqrt(0.01 / Math.max(lum, 1e-4));
  const spread = Math.max(c.r, c.g, c.b) - Math.min(c.r, c.g, c.b);
  if (spread < 40 * scale) return false;
  const dec = (v) => {
    const ch = v / 255;
    return ch <= 0.04045 ? ch / 12.92 : Math.pow((ch + 0.055) / 1.055, 2.4);
  };
  const r = dec(c.r), g = dec(c.g), b = dec(c.b);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
  const a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
  const bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
  const chroma = Math.sqrt(a * a + bb * bb);
  return lightness < 0.9 || chroma >= 0.09;
}

const hex = (c) => "#" + [c.r, c.g, c.b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(250);

  const findings = await page.evaluate(() =>
    Array.from(document.querySelectorAll("body *")).map((el) => {
      const cs = getComputedStyle(el);
      return { tag: el.tagName.toLowerCase(), color: cs.color, bg: cs.backgroundColor };
    }).filter((x) => x.color && x.bg && /rgba?\(/.test(x.color) && /rgba?\(/.test(x.bg))
  );

  const out = [];
  for (const f of findings) {
    const ink = parseRgb(f.color);
    const bg = parseRgb(f.bg);
    if (!ink || !bg) continue;
    if (ink.a !== undefined && ink.a < 1) continue; // translucent ink: skip
    if (isGrayInk(ink) && backgroundReadsAsColour(bg)) {
      out.push({
        check: "gray-on-color",
        severity: "warning",
        message: "Gray text sits on a coloured background and reads washed out.",
        selector: f.tag,
        file: null,
        line: 0,
        snippet: `text ${hex(ink)} on bg ${hex(bg)}`,
        values: { ink: hex(ink), bg: hex(bg) },
        advisory: false,
      });
    }
  }

  console.log(JSON.stringify({
    check: "gray-on-color",
    surface: "browser",
    target: process.argv[2] || "https://example.com/",
    status: out.length ? "fail" : "pass",
    severity: "warning",
    findings: out,
    inputs: {},
    evidence: {},
    notes: [],
  }, null, 2));

  await browser.close();
})();
```

## 9. Limits

- A pale tint (`amber-100`, `blue-100`) reads as off-white, not colour, so
  gray on it is a pass.
- A near-black ink (`gray-800` and darker) is the dark neutral, not gray.
- A state-variant fill (`hover:bg-red-500`) is not the resting surface.
- The class form reads class names only. A custom scale that spells a colour
  differently is missed.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkColors` is not in this checkout; the
Rust port below is the reference implementation.

```rust
// crates/foundation/src/color.rs:374-424
pub fn has_chroma(c: Option<&Rgba>, threshold: Option<f64>) -> bool {
    let Some(c) = c else { return false };
    let threshold = threshold.unwrap_or(30.0);
    (math_max3(c.r, c.g, c.b) - math_min3(c.r, c.g, c.b)) >= threshold
}

pub fn lightness_saturation(c: &Rgba) -> (f64, f64) {
    let max = math_max3(c.r, c.g, c.b) / 255.0;
    let min = math_min3(c.r, c.g, c.b) / 255.0;
    let l = (max + min) / 2.0;
    let d = max - min;
    let s = if d <= 0.0 || l <= 0.0 || l >= 1.0 {
        0.0
    } else {
        d / (1.0 - (2.0 * l - 1.0).abs())
    };
    (l, s)
}

pub fn is_gray_ink(c: &Rgba) -> bool {
    let (l, s) = lightness_saturation(c);
    s < 0.2 && l > GRAY_INK_MIN_LIGHTNESS && l < GRAY_INK_MAX_LIGHTNESS
}

pub const GRAY_INK_MAX_LIGHTNESS: f64 = 0.85;

pub const GRAY_INK_MIN_LIGHTNESS: f64 = 0.3;
```

```rust
// crates/foundation/src/color.rs:216-227
pub fn relative_luminance(c: &Rgba) -> f64 {
    let lin = |v: f64| {
        let ch = v / 255.0;
        if ch <= 0.03928 {
            ch / 12.92
        } else {
            math_pow((ch + 0.055) / 1.055, 2.4)
        }
    };
    let (rs, gs, bs) = (lin(c.r), lin(c.g), lin(c.b));
    0.2126 * rs + 0.7152 * gs + 0.0722 * bs
}
```

```rust
// crates/foundation/src/color.rs:488-497
fn decode_srgb_channel(x: f64) -> f64 {
    let c = if x.is_finite() { x } else { 0.0 };
    let sign = if c < 0.0 { -1.0 } else { 1.0 };
    let abs = c.abs();
    sign * if abs <= 0.04045 {
        abs / 12.92
    } else {
        math_pow((abs + 0.055) / 1.055, 2.4)
    }
}
```

```rust
// crates/foundation/src/color.rs:527-538
pub fn rgb_to_oklch_lc(c: &Rgba) -> (f64, f64) {
    let r = decode_srgb_channel(c.r / 255.0);
    let g = decode_srgb_channel(c.g / 255.0);
    let b = decode_srgb_channel(c.b / 255.0);
    let l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b).cbrt();
    let m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b).cbrt();
    let s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b).cbrt();
    let lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
    let a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
    let bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    (lightness, (a * a + bb * bb).sqrt())
}
```

```rust
// crates/core/src/checks/rules.rs:1414-1453
const GRAY_ON_COLOR_BG_SPREAD: f64 = 40.0;
const GRAY_ON_COLOR_DARK_LUMINANCE: f64 = 0.01;

fn background_reads_as_colour(bg: &Rgba) -> bool {
    let lum = relative_luminance(bg);
    let scale = if lum >= GRAY_ON_COLOR_DARK_LUMINANCE {
        1.0
    } else {
        (GRAY_ON_COLOR_DARK_LUMINANCE / math_max(lum, 1e-4)).sqrt()
    };
    if !has_chroma(Some(bg), Some(GRAY_ON_COLOR_BG_SPREAD * scale)) {
        return false;
    }
    let (lightness, chroma) = crate::color::rgb_to_oklch_lc(bg);
    lightness < GRAY_ON_COLOR_PALE_LIGHTNESS || chroma >= GRAY_ON_COLOR_PALE_CHROMA
}

const GRAY_ON_COLOR_PALE_LIGHTNESS: f64 = 0.9;
const GRAY_ON_COLOR_PALE_CHROMA: f64 = 0.09;
```

```rust
// crates/core/src/checks/rules.rs:1455-1493 (computed form inside
// contrast_findings)
    if is_gray_ink(text_color) && bgs.iter().all(background_reads_as_colour) {
        let bg_label = match opts.effective_bg {
            Some(bg) => color_to_hex(Some(&bg)),
            None => format!(
                "gradient({})",
                bgs.iter()
                    .map(|b| color_to_hex(Some(b)))
                    .collect::<Vec<_>>()
                    .join(", ")
            ),
        };
        findings.push(RuleHit::new(
            "gray-on-color",
            format!("text {} on bg {}", color_to_hex(Some(text_color)), bg_label),
        ));
    }
```

```rust
// crates/core/src/checks/rules.rs:476-514, 559-566 (class form helpers)
pub fn find_solid_chromatic_bg(s: &str) -> Option<&str> {
    let mut from = 0usize;
    while let Some(m) = TW_COLOR_BG.find_at(s, from) {
        if s.as_bytes().get(m.end()) != Some(&b'/') && !in_state_variant(s, m.start()) {
            return Some(m.as_str());
        }
        from = m.start() + 1;
    }
    None
}

pub fn find_gray_on_color_bg(s: &str) -> Option<&str> {
    let mut from = 0usize;
    while let Some(m) = TW_COLOR_BG.find_at(s, from) {
        let shade = m.as_str().rsplit('-').next().unwrap_or("");
        if s.as_bytes().get(m.end()) != Some(&b'/')
            && !in_state_variant(s, m.start())
            && shade != "50"
            && shade != "100"
        {
            return Some(m.as_str());
        }
        from = m.start() + 1;
    }
    None
}

fn find_resting_gray_text(s: &str) -> Option<regex::Match<'_>> {
    TW_GRAY_TEXT
        .find_iter(s)
        .find(|m| !in_state_variant(s, m.start()) && !is_near_black_neutral_class(m.as_str()))
}

pub fn is_near_black_neutral_class(class: &str) -> bool {
    class
        .trim()
        .rsplit('-')
        .next()
        .and_then(|shade| shade.parse::<u32>().ok())
        .is_some_and(|shade| shade >= 700)
}
```

```rust
// crates/core/src/checks/rules.rs:456-466, 520-543
// With `{B}` = the ASCII word boundary `(?-u:\b)` and `{D}` = `[0-9]`:
re!(
    TW_GRAY_TEXT,
    format!(r"{B}text-(?:gray|slate|zinc|neutral|stone)-{D}+{B}")
);
re!(
    TW_COLOR_BG,
    format!(
        r"{B}bg-(?:red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-{D}+{B}"
    )
);

fn in_state_variant(s: &str, start: usize) -> bool {
    let token_start = s[..start]
        .rfind(|c: char| c.is_ascii_whitespace())
        .map_or(0, |i| i + 1);
    let prefix = &s[token_start..start];
    if !prefix.ends_with(':') {
        return false;
    }
    prefix.trim_end_matches(':').split(':').any(|variant| {
        let v = variant.trim_start_matches('!');
        matches!(
            v,
            "hover" | "focus" | "focus-visible" | "focus-within" | "active" | "visited"
                | "disabled" | "checked" | "open" | "enabled" | "invalid" | "placeholder"
        ) || v.starts_with("group-")
            || v.starts_with("peer-")
            || v.starts_with("aria-")
            || v.starts_with("data-")
    })
}
```

```rust
// crates/detect/src/regex_matchers.rs:185-191, 302-309
fn containing_markup_tag(line: &str) -> impl Fn(usize) -> String + '_ {
    move |index: usize| {
        markup_tag_span(line, index)
            .map(|(start, end)| line[start..end + 1].to_string())
            .unwrap_or_else(|| line.to_string())
    }
}

fn gray_on_color_pairs(line: &str, gray_class: &str, index: usize) -> Vec<String> {
    exclusive_class_scopes(&containing_markup_tag(line)(index))
        .into_iter()
        .filter(|scope| scope.contains(gray_class))
        .collect()
}
```

```rust
// crates/detect/src/regex_matchers.rs:1700-1703
re!(
    GRAY_TEXT_RE,
    format!("{B}text-(?:gray|slate|zinc|neutral|stone)-({D}+){B}")
);
```

```rust
// crates/detect/src/regex_matchers.rs:2611-2628 (text matcher)
        Matcher {
            id: "gray-on-color",
            find_all: |l| all(&GRAY_TEXT_RE, l),
            test: |m, line| {
                !is_near_black_neutral_class(m.whole())
                    && gray_on_color_pairs(line, m.whole(), m.index)
                        .iter()
                        .any(|scope| find_gray_on_color_bg(scope).is_some())
            },
            fmt: |m, line| {
                let pairs = gray_on_color_pairs(line, m.whole(), m.index);
                let bg = pairs
                    .iter()
                    .find_map(|scope| find_gray_on_color_bg(scope))
                    .unwrap_or("?");
                format!("{} on {}", m.whole(), bg)
            },
        },
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/foundation/src/color.rs`,
`crates/detect/src/regex_matchers.rs`.
