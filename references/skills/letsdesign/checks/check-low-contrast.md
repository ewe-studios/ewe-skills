---
id: low-contrast
name: Low contrast text
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/low-contrast-paint-grounds.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Low contrast text

## 1. The law

Text must meet the Web Content Accessibility Guidelines (WCAG) AA contrast
ratio: 4.5 to 1 for body text and 3 to 1 for large text. The check fails a
text whose ratio against its worst background is under the bar for its size
and weight. The category is `quality`. The severity is `warning`, and it is
`advisory` when the ratio sits inside the near-bar band.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `textColor` | color with alpha | The ink colour of the element. |
| `visibleText` | color with alpha or null | The ink the adapter says a reader sees, when known. |
| `effectiveBg` | color or null | The composited background, or null when no opaque surface resolves. |
| `effectiveBgStops` | list of colors | The gradient stops to score when no opaque surface resolves. |
| `fontSize` | number, px | The computed font size. |
| `fontWeight` | number | The computed font weight. |
| `fontFamily` | string | The computed font family, for the heavy-face name. |
| `bgSource` | string or null | The source name to print after the snippet. |

A surface that cannot resolve a background returns `status: "unknown"`, never
a pass.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `color`, `background`,
`font-size`, `font-weight`, and `font-family` declarations. The static engine
scores the declared values; it cannot read a photo or a gradient under the
text as a browser can.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
these computed values:

- `color`
- `background-color`
- `background-image`
- `font-size`
- `font-weight`
- `font-family`

The browser resolves the effective background through the ancestor chain and
samples a gradient where the text sits. It composites translucent ink over
the background before scoring.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared values listed in 3.1. State the limits: no layout,
no font metrics, no real interaction state. The declared `font-size` in a
relative unit cannot be resolved without a viewport. An SVG file has no WCAG
text-colour model here, so the check is `not-applicable` to SVG glyphs.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a strong native analogue. A source read can score a declared
pair.

- SwiftUI: `Font`, `foregroundStyle`, `dynamicTypeSize`.
- UIKit: `UIFont`, `UIColor`, `contentSizeCategory`.
- Jetpack Compose: `TextStyle`, `MaterialTheme.typography`, `colorScheme`.
- Android Views: `TextView.setTextSize`, `textColor`.
- Flutter: `TextStyle`, `ThemeData`.

Run the formula in section 4 on the declared colours and the declared size.
The limit: a declared value is not a rendered size or a measured contrast.
Point to `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The colour space is sRGB. Each channel is linearized per WCAG 2.x, then the
luminance is a weighted sum.

Relative luminance, from `relative_luminance` in
`crates/foundation/src/color.rs`:

```text
for each channel c in red, green, blue, scaled to 0 to 1:
  if c <= 0.03928: linear = c / 12.92
  else:            linear = ((c + 0.055) / 1.055) ^ 2.4
luminance = 0.2126 * linearRed + 0.7152 * linearGreen + 0.0722 * linearBlue
```

Contrast ratio, from `contrast_ratio` in the same file:

```text
ratio = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
```

The alpha compositing rule, from `composite_color_over` in the same file, is
source-over with straight alpha. It is applied to `visible_text` only, and
only when `visible_text` is known and its alpha is under 1, over each
background before scoring:

```text
channel = top.channel * top.alpha + base.channel * (1 - top.alpha)
```

Each channel is then rounded to the nearest whole number. A known
`visible_text` with alpha 1 (or no recorded alpha) is used raw, and
`text_color` is used raw whenever `visible_text` is absent: `text_color` is
never composited in `contrast_findings`.

The threshold comes from the font size and weight. Large text needs 3 to 1;
all other text needs 4.5 to 1.

| Condition | Threshold |
|---|---|
| Font size 24 px or more | 3.0 |
| Font size 18.67 px or more and font weight 700 or more | 3.0 |
| Everything else | 4.5 |

The two size constants are `WCAG_LARGE_TEXT_PX` (18 points at 96 pixels per
inch, which is 24 px) and `WCAG_LARGE_BOLD_TEXT_PX` (14 points, which is
18.67 px) in `crates/foundation/src/constants.rs`. A family whose name says
bold is read as weight 700 by `contrast_font_weight` in
`crates/core/src/checks/rules.rs`.

`family_names_heavy_face(font_family)` reads only the first family in the
list, strips surrounding quotes, splits it at anything that is not a letter
or digit and at a lower-to-upper step, and returns true when any word is one
of: `bold`, `semibold`, `demibold`, `extrabold`, `ultrabold`, `heavy`,
`black`. So `demi-bold` reads as `demi` + `bold`, while `Blackletter` and
`Kobold` read as neither. Only the first family is read, because the engine
cannot see which face was actually loaded.

When the background is a list of gradient stops, every stop is scored and the
worst, the smallest ratio, is the one reported. When two stops tie, the
earlier stop wins: `contrast_findings` replaces the worst index only on a
strictly smaller ratio.

The one exception is gradient-clipped text. When the glyphs themselves paint
a gradient (`background-clip: text` under a transparent fill) over a solid
ground, `clipped_gradient_text_contrast` scores the stops by the best, the
largest ratio, and reports only when even that stop fails; a tie keeps the
earlier stop. A gradient with a translucent stop, a picture layer, or no
stop the parser reads is not scored, and neither is a translucent ground.

The advisory band, from `contrast_near_bar` in
`crates/core/src/checks/rules.rs`:

| Bar | Advisory band |
|---|---|
| 4.5 | ratio 4.2 or more and under 4.5 |
| 3.0 | ratio 2.8 or more and under 3.0 |

`NEAR_BAR_FLOOR_NORMAL` is 4.2 and `NEAR_BAR_FLOOR_LARGE` is 2.8.

Pass: the ratio is at or over the bar. Fail: the ratio is under the bar and
outside the advisory band. Advisory: the ratio sits in the advisory band.

Finding text:

```text
2.2:1 (need 4.5:1) — text #c9a3c8 on #ffffff
```

The em dash is the source separator in that literal.

### Portable algorithm

Inputs: `textColor` (color with alpha), `visibleText` (color or null),
`effectiveBg` (color or null), `effectiveBgStops` (list of colors),
`fontSize` (px), `fontWeight` (number), `fontFamily` (string), `bgSource`
(string or null).

1. Take the backgrounds: `effectiveBg` when present, else the stops of
   `effectiveBgStops` when non-empty. When neither resolves, the surface
   cannot decide and must return `unknown`.
2. Take the ink: `visibleText` when known, else `textColor`. When
   `visibleText` is known and its alpha is under 1, composite it over each
   background first, per channel:
   `channel = round(top.channel * top.alpha + base.channel * (1 -
   top.alpha))`. A known `visibleText` with alpha 1 (or no recorded alpha) is
   used raw. When `visibleText` is absent, use `textColor` raw; `textColor`
   is never composited.
3. Relative luminance of a colour, sRGB: linearize each channel on 0 to 1
   (`c / 12.92` when `c <= 0.03928`, else `((c + 0.055) / 1.055) ^ 2.4`),
   then `0.2126 R + 0.7152 G + 0.0722 B`.
4. Contrast ratio of ink and background:
   `(max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)`.
5. The threshold is 3.0 when `fontSize >= 24`, or when `fontSize >= 18.67`
   and the effective weight is 700 or more. The effective weight is
   `fontWeight`, or 700 when `fontWeight` is under 700 and the first family
   name holds one of the heavy-face tokens (`bold`, `semibold`, `demibold`,
   `extrabold`, `ultrabold`, `heavy`, `black`). Otherwise 4.5.
6. Score every background, one per stop. The reported ratio is the worst: the
   smallest ratio, and its stop is the one reported. On a tie the earlier
   stop wins. The exception is gradient-clipped text (`background-clip: text`
   over a solid ground), which is scored by the best stop, the largest
   ratio, and reported only when even that stop fails; a tie keeps the
   earlier stop.
7. Ratio at or above the threshold: pass. Ratio under the threshold: fail,
   or advisory in the near-bar band. The band is read off the printed ratio:
   `4.2 <= printed < 4.5` for the 4.5 bar, `2.8 <= printed < 3.0` for the 3.0
   bar.
8. The ratio prints with one decimal. When one decimal would round a failing
   ratio up to the bar, print two decimals. When two decimals would also
   reach the bar, print the exact value cut to two decimals. A ratio under
   the bar never prints as the bar.

Pass: ratio at or over the bar. Advisory: ratio inside the band. Fail: ratio
under the bar and outside the band.

## 5. Result JSON

```json
{
  "check": "low-contrast",
  "surface": "browser",
  "target": "tests/fixtures/antipatterns/low-contrast-paint-grounds.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "low-contrast",
      "severity": "warning",
      "message": "Text contrast is under the WCAG AA bar.",
      "selector": "p",
      "file": "tests/fixtures/antipatterns/low-contrast-paint-grounds.html",
      "line": 0,
      "snippet": "2.4:1 (need 4.5:1) — text #a9a9a9 on #ffffff",
      "values": {
        "ratio": 2.4,
        "threshold": 4.5,
        "ink": "#a9a9a9",
        "background": "#ffffff"
      },
      "advisory": false
    }
  ],
  "inputs": {
    "textColor": "#a9a9a9",
    "effectiveBg": "#ffffff",
    "fontSize": 16,
    "fontWeight": 400
  },
  "evidence": {},
  "notes": []
}
```

A near-bar finding uses `severity: "advisory"`, `advisory: true`, and the
top-level `status: "advisory"` when no failing pair remains.

## 6. Examples

Should flag, from the fixture
`tests/fixtures/antipatterns/low-contrast-paint-grounds.html`:

```html
<p style="color:#a9a9a9; background:#ffffff">2.4:1 body copy</p>
```

Should pass:

```html
<p style="color:#111111; background:#ffffff">High contrast body copy</p>
```

The golden cases are `detect-fixture-json-low-contrast-*.json`.

```mermaid
flowchart LR
  A[surface] --> B[read ink background size weight]
  B --> C[composite alpha then compute ratio]
  C --> D{ratio under bar for size}
  D -->|yes| E[fail or advisory]
  D -->|no| F[pass]
```

Verified against: fixture `tests/fixtures/antipatterns/low-contrast-paint-grounds.html`; golden `tests/oracle/golden/detect-fixture-json-low-contrast-paint-grounds-html.json` (eight low-contrast findings and two gradient-text findings).

## 7. Source fidelity

Rust: the score is `contrast_findings` in `crates/core/src/checks/rules.rs`.
The colour math is `relative_luminance`, `contrast_ratio`,
`ratio_label`, and `composite_color_over` in
`crates/foundation/src/color.rs`. The browser visual path also carries
`contrast_threshold` in `crates/core/src/browser/visual.rs`, and the pixel
path is `crates/browser/src/screenshot_contrast.rs`. The JavaScript is
`checkColors` and `checkHoverContrast` in `checks.mjs`. The formula and the
constants must stay the same on both sides. No `JS-PARITY` mark is needed. The
code is embedded in section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, the runnable script below uses `playwright`.
It reads the computed `color`, `background-color`, `font-size`, `font-weight`,
and `font-family`, implements the two formulas in section 4, and prints the
`CheckResult`. It has no `visible_text`, so it scores the computed `color`
raw, exactly as the source does when `visible_text` is absent, and never
composites it. It cannot prove the rendered contrast of a photo or a letter,
only the computed colours.

```javascript
#!/usr/bin/env node
// Fallback for low-contrast. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

function parseRgb(s) {
  const m = s.match(/rgba?\(([^)]+)\)/);
  if (!m) return null;
  const p = m[1].split(",").map(Number);
  return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
}

function relLuminance(c) {
  const lin = (v) => {
    const ch = v / 255;
    return ch <= 0.03928 ? ch / 12.92 : Math.pow((ch + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
}

function contrastRatio(c1, c2) {
  const l1 = relLuminance(c1), l2 = relLuminance(c2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

function ratioLabel(ratio, threshold) {
  const one = ratio.toFixed(1);
  if (!isFinite(ratio) || ratio < 0 || !(ratio < threshold) || Number(one) < threshold) return one;
  const two = ratio.toFixed(2);
  if (Number(two) < threshold) return two;
  const exact = ratio.toFixed(30);
  const [int, frac] = exact.split(".");
  return `${int}.${frac.slice(0, 2)}`;
}

const hex = (c) => "#" + [c.r, c.g, c.b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");

function familyNamesHeavyFace(fontFamily) {
  const HEAVY = ["bold", "semibold", "demibold", "extrabold", "ultrabold", "heavy", "black"];
  const first = (fontFamily || "").split(",")[0].trim().replace(/^["']|["']$/g, "");
  const words = [];
  let word = "", prevLower = false;
  for (const ch of first) {
    if (!/[\p{L}\p{N}]/u.test(ch)) {
      if (word) words.push(word);
      word = "";
      prevLower = false;
      continue;
    }
    const isUpper = ch !== ch.toLowerCase() && ch === ch.toUpperCase();
    const isLower = ch !== ch.toUpperCase();
    if (isUpper && prevLower && word) {
      words.push(word);
      word = "";
    }
    prevLower = isLower;
    word += ch.toLowerCase();
  }
  if (word) words.push(word);
  return words.some((w) => HEAVY.includes(w));
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(250);

  const items = await page.evaluate(() =>
    Array.from(document.querySelectorAll("body *")).map((el) => {
      const cs = getComputedStyle(el);
      const direct = Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .map((n) => n.textContent).join(" ").trim();
      return {
        tag: el.tagName.toLowerCase(),
        hasText: direct.length > 0,
        color: cs.color,
        bg: cs.backgroundColor,
        fontSize: parseFloat(cs.fontSize) || 0,
        fontWeight: parseFloat(cs.fontWeight) || 400,
        fontFamily: cs.fontFamily,
      };
    }).filter((x) => x.hasText && /rgba?\(/.test(x.color) && /rgba?\(/.test(x.bg))
  );

  const out = [];
  for (const it of items) {
    const ink = parseRgb(it.color);
    const bg = parseRgb(it.bg);
    if (!ink || !bg) continue;
    // The script has no visible_text, so text_color (the computed color) is
    // scored raw, exactly as contrast_findings does when visible_text is
    // absent; it is never composited.
    const ratio = contrastRatio(ink, bg);
    const weight = it.fontWeight < 700 && familyNamesHeavyFace(it.fontFamily) ? 700 : it.fontWeight;
    const large = it.fontSize >= 24 || (it.fontSize >= 18.67 && weight >= 700);
    const threshold = large ? 3.0 : 4.5;
    if (ratio >= threshold) continue;
    const label = ratioLabel(ratio, threshold);
    const nearBar = Number(label) >= (threshold === 4.5 ? 4.2 : 2.8);
    out.push({
      check: "low-contrast",
      severity: nearBar ? "advisory" : "warning",
      message: "Text contrast is under the WCAG AA bar.",
      selector: it.tag,
      file: null,
      line: 0,
      snippet: `${label}:1 (need ${threshold}:1) — text ${hex(ink)} on ${hex(bg)}`,
      values: { ratio: Number(label), threshold, ink: hex(ink), background: hex(bg) },
      advisory: nearBar,
    });
  }

  console.log(JSON.stringify({
    check: "low-contrast",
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

- A static engine with no resolved background and a translucent declared ink
  skips the finding: it is a known alpha fallback false positive.
- A photo under the text has no nameable background on the file engines. The
  browser samples pixels instead.
- Decorative text is demoted to advisory.
- Gradient-clipped text (`background-clip: text` under a transparent fill,
  over a solid ground) is scored by its best stop, and only reported when
  even that stop fails. A normal gradient list of stops is scored by its
  worst stop. On a tie in either path the earlier stop wins.
- SVG and native reads score declared colours, not measured pixels.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkColors` is not in this checkout; the
Rust port below is the reference implementation.

```rust
// crates/foundation/src/color.rs:216-260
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

pub fn contrast_ratio(c1: &Rgba, c2: &Rgba) -> f64 {
    let l1 = relative_luminance(c1);
    let l2 = relative_luminance(c2);
    (math_max(l1, l2) + 0.05) / (math_min(l1, l2) + 0.05)
}

pub fn ratio_label(ratio: f64, threshold: f64) -> String {
    let one = js::to_fixed(ratio, 1);
    if !ratio.is_finite() || ratio < 0.0 || !(ratio < threshold) || string_to_number(&one) < threshold {
        return one;
    }
    let two = js::to_fixed(ratio, 2);
    if string_to_number(&two) < threshold {
        return two;
    }
    let exact = format!("{ratio:.30}");
    match exact.split_once('.') {
        Some((int_part, frac)) => format!("{int_part}.{}", &frac[..2]),
        None => two,
    }
}
```

```rust
// crates/foundation/src/color.rs:815-823
pub fn composite_color_over(top: &Rgba, base: &Rgba) -> Rgba {
    let a = top.alpha_or_one();
    Rgba::new(
        math_round(top.r * a + base.r * (1.0 - a)),
        math_round(top.g * a + base.g * (1.0 - a)),
        math_round(top.b * a + base.b * (1.0 - a)),
        1.0,
    )
}
```

```rust
// crates/foundation/src/constants.rs:200-203
pub const WCAG_LARGE_TEXT_PX: f64 = 18.0 * (96.0 / 72.0);
pub const WCAG_LARGE_BOLD_TEXT_PX: f64 = 14.0 * (96.0 / 72.0);
```

```rust
// crates/core/src/checks/rules.rs:833-868
pub const ADVISORY_SEVERITY: &str = "advisory";

pub const NEAR_BAR_FLOOR_NORMAL: f64 = 4.2;
pub const NEAR_BAR_FLOOR_LARGE: f64 = 2.8;

pub fn contrast_near_bar(ratio: f64, threshold: f64) -> bool {
    if !ratio.is_finite() || !(ratio < threshold) {
        return false;
    }
    let floor = if threshold == 4.5 {
        NEAR_BAR_FLOOR_NORMAL
    } else if threshold == 3.0 {
        NEAR_BAR_FLOOR_LARGE
    } else {
        return false;
    };
    string_to_number(&crate::color::ratio_label(ratio, threshold)) >= floor
}

pub fn contrast_severity(ratio: f64, threshold: f64) -> Option<String> {
    contrast_near_bar(ratio, threshold).then(|| ADVISORY_SEVERITY.to_string())
}
```

```rust
// crates/core/src/checks/rules.rs:871-905
const HEAVY_FACE_WORDS: &[&str] = &[
    "bold", "semibold", "demibold", "extrabold", "ultrabold", "heavy", "black",
];

/// Whether the first family in a computed `font-family` list is named as a
/// bold cut: `ploni-demi-bold`, `EMprint Semibold`, `Gotham-Black`,
/// `ProximaNovaBold`. The name is split at anything that is not a letter or
/// digit and at a lower-to-upper case step, so `demi-bold` reads as `demi`
/// + `bold` and `Blackletter` or `Kobold` as neither. Only the first family
/// is read: it is the one the page asked for, and the engine cannot see
/// which face was actually loaded.
pub fn family_names_heavy_face(font_family: &str) -> bool {
    let first = font_family.split(',').next().unwrap_or("");
    let first = first.trim().trim_matches(|c| c == '"' || c == '\'');
    let mut words: Vec<String> = Vec::new();
    let mut word = String::new();
    let mut prev_lower = false;
    for c in first.chars() {
        if !c.is_alphanumeric() {
            if !word.is_empty() {
                words.push(std::mem::take(&mut word));
            }
            prev_lower = false;
            continue;
        }
        if c.is_uppercase() && prev_lower && !word.is_empty() {
            words.push(std::mem::take(&mut word));
        }
        prev_lower = c.is_lowercase();
        word.extend(c.to_lowercase());
    }
    if !word.is_empty() {
        words.push(word);
    }
    words.iter().any(|w| HEAVY_FACE_WORDS.contains(&w.as_str()))
}
```

```rust
// crates/core/src/checks/rules.rs:912-918
pub fn contrast_font_weight(font_weight: f64, font_family: &str) -> f64 {
    if font_weight < 700.0 && family_names_heavy_face(font_family) {
        700.0
    } else {
        font_weight
    }
}
```

```rust
// crates/core/src/checks/rules.rs:1495-1540 (low-contrast portion of
// contrast_findings)
    let inks: Vec<Rgba> = bgs
        .iter()
        .map(|b| match opts.visible_text {
            Some(ink) if ink.a.map_or(false, |a| a < 1.0) => composite_color_over(&ink, b),
            Some(ink) => ink,
            None => *text_color,
        })
        .collect();
    let ratios: Vec<f64> = bgs.iter().zip(&inks).map(|(b, i)| contrast_ratio(i, b)).collect();
    let mut worst_idx = 0usize;
    for i in 1..ratios.len() {
        if ratios[i] < ratios[worst_idx] {
            worst_idx = i;
        }
    }
    let ratio = ratios[worst_idx];
    let is_large_text = opts.font_size >= WCAG_LARGE_TEXT_PX
        || (opts.font_size >= WCAG_LARGE_BOLD_TEXT_PX && opts.font_weight >= 700.0);
    let threshold = if is_large_text { 3.0 } else { 4.5 };
    if ratio < threshold {
        let is_alpha_fallback_fp = !opts.detector_is_browser
            && opts.effective_bg.is_none()
            && text_color.a.map_or(false, |a| a < 1.0);
        if !is_alpha_fallback_fp {
            let ratio_label = crate::color::ratio_label(ratio, threshold);
            let source = opts
                .bg_source
                .as_deref()
                .map(|s| format!(" ({s})"))
                .unwrap_or_default();
            let mut hit = RuleHit::new(
                "low-contrast",
                format!(
                    "{}:1 (need {}:1) — text {} on {}{}",
                    ratio_label,
                    number_to_string(threshold),
                    color_to_hex(Some(&inks[worst_idx])),
                    color_to_hex(Some(&bgs[worst_idx])),
                    source
                ),
            );
            hit.severity = contrast_severity(ratio, threshold);
            findings.push(hit);
        }
    }
```

```rust
// crates/core/src/checks/rules.rs:1551-1581 (gradient-clipped text: the best
// stop decides, and only where even that stop fails)
pub fn clipped_gradient_text_contrast(bg_image: &str, ground: &Rgba, threshold: f64) -> Option<RuleHit> {
    if ground.alpha_or_one() < 0.999 || bg_image.contains("url(") || !bg_image.contains("gradient") {
        return None;
    }
    let stops = crate::color::parse_gradient_colors(Some(bg_image));
    if stops.is_empty() || stops.iter().any(|s| s.alpha_or_one() < 0.999) {
        return None;
    }
    let (best, ratio) = stops
        .iter()
        .map(|s| (*s, contrast_ratio(s, ground)))
        .fold(None::<(Rgba, f64)>, |acc, cur| match acc {
            Some(a) if a.1 >= cur.1 => Some(a),
            _ => Some(cur),
        })?;
    if ratio >= threshold {
        return None;
    }
    let mut hit = RuleHit::new(
        "low-contrast",
        format!(
            "{}:1 (need {}:1) — gradient text, best stop {} on {}",
            crate::color::ratio_label(ratio, threshold),
            number_to_string(threshold),
            color_to_hex(Some(&best)),
            color_to_hex(Some(ground))
        ),
    );
    hit.severity = contrast_severity(ratio, threshold);
    Some(hit)
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/foundation/src/color.rs`, `crates/foundation/src/constants.rs`,
`crates/core/src/browser/visual.rs`,
`crates/browser/src/screenshot_contrast.rs`.
