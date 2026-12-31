---
id: radial-spotlight-glow
name: Decorative radial spotlight glow
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/measures.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/radial-spotlight-glow.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Decorative radial spotlight glow

## 1. The law

An accent-coloured radial gradient fading to transparent, dropped behind a
hero or section as a spotlight and bright enough against its surface to read
as a cloud floating over the copy, is a reflex Artificial Intelligence (AI)
decoration. The category is `slop`. The severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `gradientValue` | string | The element `background-image` or `background` value that holds the radial gradient. |
| `width` | number, px | The element width, for the size gate. |
| `height` | number, px | The element height, for the size gate. |
| `opacity` | number, 0 to 1 | The effective opacity of the painting element. |
| `backdrop` | color or null | The surface the glow paints over, null when a photo or an unreadable stack sits under it. |
| `behindText` | boolean | Whether any element's own text paints over the glowing box. |
| `label` | string or null | The element `data-name`, id, first class, or tag, for the finding. |

A surface that cannot resolve the backdrop passes null and skips the contrast
test.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `background-image`,
`background`, `width`, `height`, and `opacity` declarations. The static
engine resolves the backdrop from the author cascade.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
these values:

- `getComputedStyle(el).backgroundImage` and `.background`
- `el.getBoundingClientRect()` for width and height
- the effective opacity product of the element and its ancestors
- the backdrop through the ancestor chain
- whether any text rectangle overlaps the glowing box

The browser measures the page text once per scan and shares it across
elements.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared values. State the limits: no layout, so the width
and height must be declared in pixels, and the text-overlap test reads the
declared structure instead of rectangles. Scalable Vector Graphics (SVG) has
no CSS radial-gradient background here, so the check is `not-applicable` to
SVG gradient elements.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a translucent radial gradient behind copy.

- SwiftUI: `RadialGradient` with low alpha behind `Text`.
- Jetpack Compose: `Brush.radialGradient` with low alpha.

A source read can find the declared gradient. It cannot prove the rendered
cloud or the contrast against the surface. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The declaration gate, `radial_spotlight_stops` in
`crates/core/src/checks/measures.rs`, needs all of these:

| Condition | Value |
|---|---|
| Stops | Two or more. |
| Far end | The last stop is `transparent`, or its alpha is 0.05 or less. |
| Coloured stops | One or two stops with alpha over 0.05. |
| Translucent centre | Every coloured stop has alpha under 0.45. |
| Chroma | At least one coloured stop has channel spread 24 or more. |

The size gate, `radial_spotlight_fits`, needs width 240 px or more and height
160 px or more.

The prominence gate, `radial_glow_prominent_stop` in the same file, measures
every stop and needs all of these:

| Condition | Value |
|---|---|
| Effective alpha | Stop alpha times element opacity is 0.14 or more. |
| Contrast | When a backdrop resolves, the peak composited over the backdrop has contrast ratio 1.30 or more. |
| Behind text | Some text paints over the glow box. |

The constants are `RADIAL_GLOW_MIN_EFFECTIVE_ALPHA` (0.14) and
`RADIAL_GLOW_MIN_CONTRAST` (1.30). The strongest passing stop names the
finding.

The shipped finding is this three-gate path. The pure
`check_radial_spotlight` export in `crates/core/src/checks/measures.rs` runs
only the declaration gate and the size gate and names the first chromatic
stop; the browser and static adapters never report that finding directly and
instead run the prominence gate and name the strongest stop.

The file (static) engine resolves the two inputs no layout can measure:

- `static_glow_backdrop`: the surface the glow paints on. It walks from the
  glow element up to the root, painting one element at a time. The glow
  element's own image layers that sit beneath the spotlight (everything
  after the first plain `radial-gradient` in its background value) come
  first, then its background color, then each ancestor's background image
  layers and color. Translucent paint is composited over the first opaque
  surface, and the canvas under everything is white. The result is `None`
  only when an image shows through or a colour does not parse.
- `static_glow_behind_text`: whether text paints over the glow, read from
  structure because a file has no rectangles. The glowing element carries
  copy itself, or it is `position: absolute` or `fixed` and an ancestor up
  to 8 levels up carries copy. An in-flow element with no copy of its own
  does not borrow an ancestor's text.

The browser scales its measured element opacity by
`share_left_by_covering_media`: the share of the glow left visible by a
later-sibling video or image laid over it. The share starts at 1. A later
element sibling counts when it is a `<video>` or `<img>` that shows a
picture at capture and covers the glow box. A media box covers the glow
when each media edge reaches the glow edge within 1 px:
`media.left <= glow.left + 1`, `media.top <= glow.top + 1`,
`media.right >= glow.right - 1`, and `media.bottom >= glow.bottom - 1`.
The media must paint above the glow: the glow `z-index` is `auto`, the
media `z-index` is `auto`, the media is positioned or the glow is not
positioned, the media `object-fit` is `cover`, `fill`, or empty, and the
media is not masked or clipped. A video counts only with a `poster` that
cannot be transparent and a decoded frame (`readyState` 2 or more); an
image counts only when the capture saw it complete with a natural size
above 0. Each covering media multiplies the share by `1 - opacity`, the
media opacity clamped to 0 to 1. Anything the capture cannot tell leaves
the share at 1.

`backdrop_paint` averages the gradient layers of a `background-image`
value into one colour for the static backdrop. `parse_gradient_layer_stops`
reads one gradient layer into stops, and `gradient_layer_mean` averages
them: the sum of each stop colour times its alpha, divided by the sum of
the alphas, at the mean alpha. `transparent` counts as a stop at alpha 0,
and stop positions are not weighed, so a fade from a colour to
`transparent` reads as that colour at half its alpha. The layers composite
top layer first: `clear` starts at 1 and is multiplied by `1 - alpha` for
each layer, and the walk stops when `clear` is 0.01 or less. The kept
layers then composite over each other from the bottom up, and the result
is the averaged colour at the composite alpha. A layer whose stops name no
colour, or an `url`, `image`, `image-set`, `element`, or `cross-fade`
layer, answers `Image`. When the composite alpha is 0.01 or less, nothing
paints and the answer is `Nothing`.

Pass: no gradient meets all three gates. Fail: one gradient meets all three.
There is no advisory condition.

Finding text:

```text
radial-gradient spotlight glow "Hero Spotlight Blue" (#506fff a0.26 → transparent) on 360x560 surface
```

The arrow is the source separator in that literal.

### Portable algorithm

Use the input names from section 2. Run the three gates in order.

Declaration gate:

1. Parse the radial-gradient stops in order. Require at least 2 stops.
2. Far end: the last stop's alpha is 0 when it is `transparent`, otherwise
   its colour alpha or 1. Require the last alpha to be 0.05 or less.
3. Coloured stops: every stop that is not `transparent` and has alpha over
   0.05. Require 1 or 2 such stops.
4. Translucent centre: no coloured stop may have alpha 0.45 or more.
5. Chroma: at least one coloured stop has channel spread
   `max(r,g,b) - min(r,g,b)` of 24 or more. Keep the chromatic stops that
   pass the chroma gate, in declaration order.

Size gate:

6. Require `width >= 240.0` and `height >= 160.0`.

Prominence gate:

7. `opacity` = `clamp(opacity, 0, 1)`, or 1 when it is not finite.
8. For each chromatic stop, `effective = stopAlpha * opacity`. Require
   `effective >= 0.14`.
9. Contrast, only when `backdrop` resolves: composite the stop at
   `effective` alpha over the backdrop, and require the contrast ratio to
   be 1.30 or more. Score the stop by that ratio. When the backdrop is null
   (a photograph), skip the contrast test and score the stop by its
   `effective` alpha.

The contrast ratio is the standard two-colour luminance ratio. The helper
`composite_color_over(top, base)` paints `top` over `base` and returns an
opaque colour whose channel is
`round(top_channel * top_alpha + base_channel * (1 - top_alpha))`, rounded
to the nearest integer with a half rounding up. The helper
`relative_luminance(c)` linearises each channel: for a channel `v` on 0 to
255, `ch = v / 255`; a channel at 0.03928 or less is `ch / 12.92`, and the
rest is `((ch + 0.055) / 1.055) ^ 2.4`. The luminance is
`0.2126 * R + 0.7152 * G + 0.0722 * B`. The ratio is
`(max(L1, L2) + 0.05) / (min(L1, L2) + 0.05)`, where `L1` and `L2` are the
two luminances. The call order is `contrast_ratio(peak, backdrop)`: the
stop composited over the backdrop is the first operand and the backdrop is
the second. The compositing call is
`composite_color_over(stop_at_effective_alpha, backdrop)`, stop first.

10. Pick the strongest stop: the highest score. Tie-break: the first stop
    in declaration order keeps its place on an equal score.
11. Behind text: some element's own text must paint over the glowing box.
    If nothing paints over it, pass.
12. Fail, naming the strongest stop. Report `values.stop`, `values.alpha`,
    `values.width`, and `values.height`.

## 5. Result JSON

```json
{
  "check": "radial-spotlight-glow",
  "surface": "html",
  "target": "tests/fixtures/antipatterns/radial-spotlight-glow.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "radial-spotlight-glow",
      "severity": "warning",
      "message": "A bright radial spotlight glow floats behind the copy.",
      "selector": ".flag-hero-blue",
      "file": "tests/fixtures/antipatterns/radial-spotlight-glow.html",
      "line": 23,
      "snippet": "radial-gradient spotlight glow \"Hero Spotlight Blue\" (#506fff a0.26 → transparent) on 360x560 surface",
      "values": {
        "label": "Hero Spotlight Blue",
        "stop": "#506fff",
        "alpha": 0.26,
        "width": 360,
        "height": 560
      },
      "advisory": false
    }
  ],
  "inputs": {
    "gradientValue": "radial-gradient(circle at 52% 38%, rgba(80,111,255,0.26), transparent 44%)",
    "width": 360,
    "height": 560
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag, from the fixture
`tests/fixtures/antipatterns/radial-spotlight-glow.html`:

```css
.flag-hero-blue {
  width: 360px; height: 560px;
  background-image: radial-gradient(circle at 52% 38%, rgba(80,111,255,0.26), transparent 44%);
}
```

The expected finding count is 11 across the fixture.

Should pass, a faint wash under the effective-alpha floor:

```css
.pass-faint-wash {
  width: 900px; height: 620px;
  background-image: radial-gradient(circle at 50% 0%, rgba(26,189,226,0.10), transparent 70%);
}
```

Should pass, too small:

```css
.pass-badge {
  width: 40px; height: 40px;
  background-image: radial-gradient(circle, rgba(80,111,255,0.30), transparent);
}
```

The golden case is `detect-fixture-json-radial-spotlight-glow-html.json`.

```mermaid
flowchart LR
  A[surface] --> B[read gradient width height opacity]
  B --> C[stops and size gate]
  C --> D[prominence gate]
  D --> E[fail or pass]
```

Verified against: fixture `tests/fixtures/antipatterns/radial-spotlight-glow.html`; golden `tests/oracle/golden/detect-fixture-json-radial-spotlight-glow-html.json` (11 radial-spotlight-glow findings and one radial-halo finding).

## 7. Source fidelity

Rust: `radial_spotlight_stops`, `radial_spotlight_fits`,
`radial_spotlight_finding`, and `radial_glow_prominent_stop` in
`crates/core/src/checks/measures.rs`. The browser adapter is
`check_element_radial_spotlight_dom_with` in
`crates/core/src/browser/element_checks.rs`. The file adapter is
`check_element_radial_spotlight` in `crates/html/src/adapters.rs`.
`check_radial_spotlight` in `measures.rs` is the pure wasm export: it runs
only the declaration and size gates and names the first stop. The engines do
not report that finding; they report the adapter path, which adds the
prominence gate and names the strongest stop. The
JavaScript is `checkRadialSpotlight` and `checkElementRadialSpotlightDOM` in
`checks.mjs`. The constants must stay the same on both sides. No `JS-PARITY`
mark is needed. The code is embedded in section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, run this Python script on an HTML or CSS
file. It reads each rule block with a radial gradient, applies the
declaration gate, the size gate, and a text-only prominence gate, and prints
the `CheckResult`. It uses the standard library `re` only.

```python
#!/usr/bin/env python3
"""radial-spotlight-glow fallback: score radial-gradient declarations with
declared width/height, print the CheckResult."""
import json
import re
import sys

BLOCK = re.compile(r"\{([^{}]*)\}", re.S)
COLOR = re.compile(r"rgba?\([^)]*\)|#[0-9a-fA-F]{3,8}\b|\btransparent\b", re.I)

def parse_color(tok):
    t = tok.strip()
    if t.lower() == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    if t.startswith("#"):
        h = t[1:]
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

def spotlight_stops(gradient):
    stops = [{"tok": m.group(), "c": parse_color(m.group())}
             for m in COLOR.finditer(gradient)]
    if len(stops) < 2:
        return []
    last = stops[-1]
    last_alpha = 0.0 if last["tok"].lower() == "transparent" else (last["c"][3] if last["c"] else 1.0)
    if last_alpha > 0.05:
        return []
    colored = [s["c"] for s in stops
               if s["tok"].lower() != "transparent" and s["c"] and s["c"][3] > 0.05]
    if not colored or len(colored) > 2 or any(c[3] >= 0.45 for c in colored):
        return []
    return [c for c in colored if (max(c[:3]) - min(c[:3])) >= 24.0]

def hex_of(c):
    return "#%02x%02x%02x" % tuple(min(255, max(0, int(round(v)))) for v in c[:3])

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    for b in BLOCK.finditer(text):
        block = b.group(1)
        bgm = re.search(r"background(?:-image)?\s*:\s*([^;]+)", block, re.I)
        if not bgm or "radial-gradient(" not in bgm.group(1).lower():
            continue
        wm = re.search(r"width\s*:\s*([0-9.]+)px", block, re.I)
        hm = re.search(r"height\s*:\s*([0-9.]+)px", block, re.I)
        if not wm or not hm:
            continue
        w, h = float(wm.group(1)), float(hm.group(1))
        if w < 240.0 or h < 160.0:
            continue
        stops = spotlight_stops(bgm.group(1))
        if not stops:
            continue
        om = re.search(r"opacity\s*:\s*([0-9.]+)", block, re.I)
        opacity = float(om.group(1)) if om else 1.0
        best = None
        for c in stops:
            eff = c[3] * opacity
            if eff < 0.14:
                continue
            if best is None or eff > best[1]:
                best = (c, eff)
        if best is None:
            continue
        stop = best[0]
        findings.append({"label": "section", "stop": hex_of(stop), "alpha": round(stop[3], 2),
                         "width": int(round(w)), "height": int(round(h)),
                         "snippet": "radial-gradient spotlight glow \"section\" (%s a%.2f → transparent) on %dx%d surface"
                         % (hex_of(stop), stop[3], int(round(w)), int(round(h)))})
    result = {
        "check": "radial-spotlight-glow", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "radial-spotlight-glow", "severity": "warning",
                      "message": "A bright radial spotlight glow floats behind the copy.",
                      "selector": None, "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["The backdrop contrast test and the behind-text test are skipped on a text-only read."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove the glow actually reaches the surface without
measuring pixels; it skips the backdrop contrast test and the behind-text
test.

## 9. Limits

- Over a photo, the backdrop is null and the contrast test is skipped. The
  alpha and the copy test still decide.
- A glow with nothing over it is surface treatment, not a spotlight.
- A stop at alpha 0.45 or more is the saturated radial halo, not this rule.
- The file engines need a declared pixel width and height. A relative size
  parses to a non-finite number, fails the size gate, and the element passes
  with no finding.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`parse_radial_gradient_stops` parses a gradient value into stops with a
colour and a `transparent` flag. The two static rules the file engine
substitutes for layout, `static_glow_backdrop` and `static_glow_behind_text`,
are embedded in full below. `backdrop_paint` reads a `background-image`
value as nothing, an unreadable image, or one composited colour (gradient
layers are averaged into one colour by `gradient_layer_mean`; an image
layer answers `Image`).
`read_cascade_background_color` and `is_no_paint_color_value` are cascade
colour plumbing. The colour helpers the prominence gate calls are embedded in
full below: `composite_color_over(top, base)` paints the stop at its
effective alpha over the backdrop and returns an opaque colour, and
`relative_luminance` with `contrast_ratio` are the standard luminance and
ratio.

```rust
// crates/foundation/src/color.rs:215-234
/// JS `relativeLuminance({ r, g, b })`.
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

/// JS `contrastRatio(c1, c2)`.
pub fn contrast_ratio(c1: &Rgba, c2: &Rgba) -> f64 {
    let l1 = relative_luminance(c1);
    let l2 = relative_luminance(c2);
    (math_max(l1, l2) + 0.05) / (math_min(l1, l2) + 0.05)
}
```

```rust
// crates/foundation/src/color.rs:814-823
/// JS `compositeColorOver(top, base)`.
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
// crates/core/src/checks/measures.rs:32-99
/// The chromatic stops a spotlight-glow declaration glows with, in declaration
/// order, or none when the value is not one of those declarations: opaque at
/// its far end, too many colors, too solid a center, or grayscale.
pub fn radial_spotlight_stops(gradient_value: Option<&str>) -> Vec<Rgba> {
    let Some(stops) = parse_radial_gradient_stops(gradient_value) else {
        return vec![];
    };
    if stops.len() < 2 {
        return vec![];
    }
    let last = &stops[stops.len() - 1];
    let last_alpha = if last.transparent {
        0.0
    } else {
        last.color.map(|c| c.alpha_or_one()).unwrap_or(1.0)
    };
    if last_alpha > 0.05 {
        return vec![];
    }
    let colored: Vec<&GradientStop> = stops
        .iter()
        .filter(|s| !s.transparent && matches!(s.color, Some(c) if c.alpha_or_one() > 0.05))
        .collect();
    if colored.is_empty() || colored.len() > 2 {
        return vec![];
    }
    if colored
        .iter()
        .any(|s| s.color.map(|c| c.alpha_or_one()).unwrap_or(1.0) >= 0.45)
    {
        return vec![];
    }
    colored
        .iter()
        .filter(|s| color::has_chroma(s.color.as_ref(), Some(24.0)))
        .filter_map(|s| s.color)
        .collect()
}

/// The size gate of `checkRadialSpotlight`: a glow on anything smaller is a
/// badge or an avatar light, not a section spotlight.
pub fn radial_spotlight_fits(width: f64, height: f64) -> bool {
    width >= 240.0 && height >= 160.0
}

/// The finding for a spotlight glow, naming the stop it glows with.
pub fn radial_spotlight_finding(
    stop: &Rgba,
    width: f64,
    height: f64,
    label: Option<&str>,
) -> Finding {
    let name = match label {
        Some(l) if !l.is_empty() => l,
        _ => "section",
    };
    Finding::new(
        "radial-spotlight-glow",
        format!(
            "radial-gradient spotlight glow \"{}\" ({} a{} → transparent) on {}x{} surface",
            name,
            color::color_to_hex(Some(stop)),
            to_fixed(stop.alpha_or_one(), 2),
            number_to_string(math_round(width)),
            number_to_string(math_round(height))
        ),
    )
}
```

```rust
// crates/core/src/checks/measures.rs:292-364
pub const RADIAL_GLOW_MIN_EFFECTIVE_ALPHA: f64 = 0.14;

pub const RADIAL_GLOW_MIN_CONTRAST: f64 = 1.30;

/// The stop that makes a declared spotlight glow prominent, or `None` when the
/// glow is a faint wash: some stop has to survive its element's opacity and
/// lift the surface it paints on, and the glow has to sit behind text rather
/// than off on its own.
///
/// Every chromatic stop is measured, not one picked in advance. A pale
/// highlight core over a saturated ring is still the ring's glow, and the same
/// hue declared at two alphas glows with the stronger one whichever way round
/// it is written. Of the stops that pass, the one with the most contrast
/// against the surface names the finding.
///
/// `behind_text` is a closure because answering it can cost a walk of the
/// document; it runs last and only when a stop has passed.
///
/// A backdrop of `None` is a surface no cascade can name (a photograph). The
/// contrast test is skipped rather than failed: the glow still has to carry
/// its alpha and sit behind copy, and silencing every glow over a photo would
/// drop the pattern's own hero case. The strongest effective alpha names the
/// finding there.
pub fn radial_glow_prominent_stop(
    stops: &[Rgba],
    p: &RadialGlowProminence,
    behind_text: impl FnOnce() -> bool,
) -> Option<Rgba> {
    let opacity = if p.opacity.is_finite() {
        p.opacity.clamp(0.0, 1.0)
    } else {
        1.0
    };
    let mut best: Option<(Rgba, f64)> = None;
    for stop in stops {
        let effective = stop.alpha_or_one() * opacity;
        if effective < RADIAL_GLOW_MIN_EFFECTIVE_ALPHA {
            continue;
        }
        let score = match p.backdrop {
            Some(backdrop) => {
                let peak = color::composite_color_over(
                    &Rgba::new(stop.r, stop.g, stop.b, effective),
                    &backdrop,
                );
                let ratio = color::contrast_ratio(&peak, &backdrop);
                if ratio < RADIAL_GLOW_MIN_CONTRAST {
                    continue;
                }
                ratio
            }
            None => effective,
        };
        if best.map_or(true, |(_, s)| score > s) {
            best = Some((*stop, score));
        }
    }
    let (stop, _) = best?;
    if behind_text() {
        Some(stop)
    } else {
        None
    }
}
```

```rust
// crates/core/src/checks/measures.rs:366-387
/// JS: checks.mjs#checkRadialSpotlight. Pure gate over the declaration,
/// naming the first chromatic stop. The element adapters do not report this
/// finding as it stands: they gate it on [`radial_glow_prominent_stop`], which
/// needs measurements this signature does not carry and names the stop that
/// passed. A caller reaching this through the pure wasm export therefore gets
/// the declaration test alone and owes itself the prominence gate. `label` is
/// a stable identifier the fixture test keys on.
pub fn check_radial_spotlight(input: &RadialSpotlightInput) -> Vec<Finding> {
    let stops = radial_spotlight_stops(input.gradient_value);
    let Some(first) = stops.first() else {
        return vec![];
    };
    if !radial_spotlight_fits(input.width, input.height) {
        return vec![];
    }
    vec![radial_spotlight_finding(
        first,
        input.width,
        input.height,
        input.label,
    )]
}
```

This function is the pure wasm export, not the shipped finding: it runs only
the declaration gate and the size gate, and names the first chromatic stop.
The shipped finding comes from the two element adapters below, which run the
declaration gate, the size gate, and the prominence gate together, and name
the strongest stop. The static adapter:

```rust
// crates/html/src/adapters.rs:536-565
/// JS: checks.mjs#checkElementRadialSpotlight(el, style, tag, window): the
/// declaration test, then the prominence gate, reporting the stop that passed.
pub fn check_element_radial_spotlight(el: &StaticElement<'_>, style: &StyleValues) -> Vec<RuleHit> {
    let gradient_value = element_gradient_value(style, el);
    if gradient_value.is_empty() {
        return Vec::new();
    }
    let stops = measures::radial_spotlight_stops(Some(&gradient_value));
    let width = pf0(sv(style, "width"));
    let height = pf0(sv(style, "height"));
    if stops.is_empty() || !measures::radial_spotlight_fits(width, height) {
        return Vec::new();
    }
    let prominence = measures::RadialGlowProminence {
        opacity: static_effective_opacity(el),
        backdrop: static_glow_backdrop(el, &gradient_value),
    };
    let Some(stop) = measures::radial_glow_prominent_stop(&stops, &prominence, || {
        static_glow_behind_text(el, style)
    }) else {
        return Vec::new();
    };
    let label = spotlight_label(el);
    hits(vec![measures::radial_spotlight_finding(
        &stop,
        width,
        height,
        Some(&label),
    )])
}
```

```rust
// crates/html/src/adapters.rs:452-534
/// How far up the tree the copy a glow sits behind may live.
const GLOW_ANCESTOR_DEPTH: usize = 8;

/// The element's own opacity times its ancestors': what the glow's declared
/// alpha is actually multiplied by. Mirrors `effectiveOpacityDOM`, the whole
/// chain and the same floor, so both engines gate on the same number.
fn static_effective_opacity(el: &StaticElement<'_>) -> f64 {
    let mut acc = 1.0;
    let mut current = Some(*el);
    while let Some(cur) = current {
        let v = parse_float(sv(cur.style(), "opacity"));
        if v.is_finite() {
            acc *= v.clamp(0.0, 1.0);
        }
        if acc <= 0.02 {
            return 0.0;
        }
        current = cur.parent_element();
    }
    acc
}

fn has_text(el: &StaticElement<'_>) -> bool {
    !collapse_ws(js::trim(&el.text_content())).is_empty()
}

/// A static page has no layout, so "the glow sits behind text" is read
/// structurally: the glowing element carries copy itself, or it is an overlay
/// layer inside a container that does. An in-flow element with no copy of its
/// own takes its own band of the page and the copy around it sits above or
/// below, which is why only an overlay may borrow an ancestor's text. The
/// browser measures the rectangles instead and needs no such stand-in.
fn static_glow_behind_text(el: &StaticElement<'_>, style: &StyleValues) -> bool {
    if has_text(el) {
        return true;
    }
    let position = sv(style, "position");
    if position != "absolute" && position != "fixed" {
        return false;
    }
    let mut current = el.parent_element();
    let mut depth = 0;
    while let Some(parent) = current {
        if depth >= GLOW_ANCESTOR_DEPTH {
            break;
        }
        if has_text(&parent) {
            return true;
        }
        current = parent.parent_element();
        depth += 1;
    }
    false
}

/// The surface a glow paints on. The glow element's own image layers beneath
/// the glow and its background color come first, then each ancestor's images
/// and color, translucent paint composited over the first opaque surface.
/// `None` only when an image shows through or a color does not parse.
fn static_glow_backdrop(el: &StaticElement<'_>, gradient_value: &str) -> Option<Rgba> {
    let mut stack = measures::BackdropStack::default();
    let mut image = Some(measures::radial_spotlight_layers_beneath(gradient_value));
    let mut current = Some(*el);
    while let Some(cur) = current {
        let style = cur.style();
        let background_image = image
            .take()
            .unwrap_or_else(|| sv(style, "backgroundImage").to_string());
        let raw = sv(style, "backgroundColor");
        let mut color = read_cascade_background_color(&cur, style, None);
        if color.is_none() && js::trim(raw).eq_ignore_ascii_case("currentcolor") {
            color = parse_any_color(sv_opt(style, "color"));
        }
        let declared = !is_no_paint_color_value(Some(raw));
        match stack.paint_element(Some(&background_image), color, declared) {
            measures::BackdropStep::Resolved(surface) => return Some(surface),
            measures::BackdropStep::Unreadable => return None,
            measures::BackdropStep::Continue => {}
        }
        current = cur.parent_element();
    }
    Some(stack.finish())
}
```

The browser adapter runs the same three gates on measured values. It scales
the effective opacity by `share_left_by_covering_media`, the share of the
glow left visible by a later-sibling video or image laid over it, and
answers the behind-text test from the measured page text:

```rust
// crates/core/src/browser/element_checks.rs:4464-4469
/// JS: checks.mjs#checkElementRadialSpotlightDOM(el), measuring the page's
/// text afresh. A scan over many elements shares one [`GlowTextRects`]
/// through [`check_element_radial_spotlight_dom_with`].
pub fn check_element_radial_spotlight_dom(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    check_element_radial_spotlight_dom_with(dom, el, &GlowTextRects::default())
}
```

```rust
// crates/core/src/browser/element_checks.rs:4559-4589
pub fn check_element_radial_spotlight_dom_with(
    dom: &dyn Dom,
    el: ElId,
    text: &GlowTextRects,
) -> Vec<RuleHit> {
    let gradient_value = element_gradient_value(dom, el);
    if gradient_value.is_empty() {
        return Vec::new();
    }
    let stops = measures::radial_spotlight_stops(Some(&gradient_value));
    let rect = dom.rect(el);
    if stops.is_empty() || !measures::radial_spotlight_fits(rect.width, rect.height) {
        return Vec::new();
    }
    let prominence = measures::RadialGlowProminence {
        opacity: effective_opacity_dom(dom, el) * share_left_by_covering_media(dom, el, &rect),
        backdrop: glow_backdrop(dom, el, &gradient_value),
    };
    let Some(stop) = measures::radial_glow_prominent_stop(&stops, &prominence, || {
        glow_behind_text(dom, &rect, text)
    }) else {
        return Vec::new();
    };
    let label = spotlight_label(dom, el);
    finding_hits(vec![measures::radial_spotlight_finding(
        &stop,
        rect.width,
        rect.height,
        Some(&label),
    )])
}
```

Both adapters report the strongest stop from `radial_glow_prominent_stop`,
never the first stop from `check_radial_spotlight`.

```rust
// crates/core/src/checks/measures.rs:101-115
/// The image layers of a glow's own background value that paint beneath the
/// spotlight: everything after the first plain `radial-gradient` layer. A
/// glow stacked over its panel's own linear gradient paints on that gradient,
/// not on the panel's background color.
pub fn radial_spotlight_layers_beneath(gradient_value: &str) -> String {
    let layers = color::split_top_level_commas(gradient_value);
    let glow = layers.iter().position(|layer| {
        let lower = js::to_lower_case(layer);
        lower.contains("radial-gradient(") && !lower.contains("repeating-radial-gradient(")
    });
    match glow {
        Some(i) => layers[i + 1..].join(", "),
        None => String::new(),
    }
}
```

```rust
// crates/core/src/checks/measures.rs:117-212
/// What one element's `background-image` paints, read as a surface a glow
/// over it could be measured against.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum BackdropPaint {
    /// No layer paints anything.
    Nothing,
    /// An image shows through, and no cascade can say what it looks like.
    Image,
    /// The gradient layers composited into one color, translucent when they
    /// let the surface beneath them through.
    Paint(Rgba),
}

/// One gradient layer as a single color: the alpha-weighted mean of its stops
/// (`transparent` counts as a stop at alpha 0) and their mean alpha. Positions
/// are not weighed; a fade from a color to `transparent` reads as that color
/// at half its alpha. `None` when no stop carries a color.
fn gradient_layer_mean(stops: &[GradientStop]) -> Option<Rgba> {
    let mut n = 0.0;
    let (mut r, mut g, mut b, mut alpha) = (0.0, 0.0, 0.0, 0.0);
    for s in stops {
        // A faint stop the spotlight parser files as transparent still paints
        // its own alpha here.
        let (c, a) = match s.color {
            Some(c) => (c, c.alpha_or_one()),
            None if s.transparent => (Rgba::new(0.0, 0.0, 0.0, 0.0), 0.0),
            None => continue,
        };
        n += 1.0;
        r += c.r * a;
        g += c.g * a;
        b += c.b * a;
        alpha += a;
    }
    if n == 0.0 {
        return None;
    }
    if alpha <= 0.0 {
        return Some(Rgba::new(0.0, 0.0, 0.0, 0.0));
    }
    Some(Rgba::new(r / alpha, g / alpha, b / alpha, alpha / n))
}

/// Read a `background-image` value as the surface a glow over it sits on.
/// Gradient layers, translucent or not, composite into one color, so a faint
/// decorative fade over a hero is measured rather than read as a wall. Only an
/// image the fade lets through (a photograph, or a gradient whose stops name no
/// color) answers [`BackdropPaint::Image`].
pub fn backdrop_paint(background_image: Option<&str>) -> BackdropPaint {
    let Some(raw) = background_image else {
        return BackdropPaint::Nothing;
    };
    let value = js::trim(raw);
    if value.is_empty() {
        return BackdropPaint::Nothing;
    }
    // Top layer first; `clear` is how much of whatever lies beneath the layers
    // read so far still shows through.
    let mut layers: Vec<Rgba> = Vec::new();
    let mut clear = 1.0;
    for layer in color::split_top_level_commas(value) {
        if clear <= 0.01 {
            break;
        }
        let lower = js::to_lower_case(&layer);
        if lower.contains("gradient(") {
            let Some(mean) = parse_gradient_layer_stops(&layer)
                .as_deref()
                .and_then(gradient_layer_mean)
            else {
                return BackdropPaint::Image;
            };
            clear *= 1.0 - mean.alpha_or_one();
            layers.push(mean);
        } else if lower.contains("url(")
            || lower.contains("image(")
            || lower.contains("image-set(")
            || lower.contains("element(")
            || lower.contains("cross-fade(")
        {
            return BackdropPaint::Image;
        }
    }
    let (mut r, mut g, mut b, mut a) = (0.0, 0.0, 0.0, 0.0);
    for l in layers.iter().rev() {
        let la = l.alpha_or_one();
        r = l.r * la + r * (1.0 - la);
        g = l.g * la + g * (1.0 - la);
        b = l.b * la + b * (1.0 - la);
        a = la + a * (1.0 - la);
    }
    if a <= 0.01 {
        return BackdropPaint::Nothing;
    }
    BackdropPaint::Paint(Rgba::new(r / a, g / a, b / a, a))
}
```

```rust
// crates/core/src/checks/measures.rs:214-290
/// One step of a backdrop walk.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum BackdropStep {
    /// Everything read so far is translucent; keep walking up.
    Continue,
    /// An opaque surface was reached; this is the color the glow paints on.
    Resolved(Rgba),
    /// An image or an unparseable color is in the way.
    Unreadable,
}

/// The surfaces under a glow, painted one element at a time from the glow up
/// to the root, flattened once an opaque one is reached.
#[derive(Debug, Clone, Default)]
pub struct BackdropStack {
    /// Translucent paint read so far, top first.
    overlays: Vec<Rgba>,
}

impl BackdropStack {
    /// Paint one element under everything read so far: its image layers, then
    /// its background color beneath them. `color_declared` says the element
    /// names a background color at all, so a value that does not parse (an
    /// unresolved custom property) is unreadable rather than absent.
    pub fn paint_element(
        &mut self,
        background_image: Option<&str>,
        background_color: Option<Rgba>,
        color_declared: bool,
    ) -> BackdropStep {
        match backdrop_paint(background_image) {
            BackdropPaint::Image => return BackdropStep::Unreadable,
            BackdropPaint::Paint(p) => {
                if let Some(surface) = self.push(p) {
                    return BackdropStep::Resolved(surface);
                }
            }
            BackdropPaint::Nothing => {}
        }
        match background_color {
            Some(c) => {
                if let Some(surface) = self.push(c) {
                    return BackdropStep::Resolved(surface);
                }
            }
            None if color_declared => return BackdropStep::Unreadable,
            None => {}
        }
        BackdropStep::Continue
    }

    fn push(&mut self, paint: Rgba) -> Option<Rgba> {
        let a = paint.alpha_or_one();
        if a <= 0.01 {
            return None;
        }
        if a >= 0.99 {
            return Some(self.flatten(Rgba::new(paint.r, paint.g, paint.b, 1.0)));
        }
        self.overlays.push(paint);
        None
    }

    fn flatten(&self, base: Rgba) -> Rgba {
        let mut acc = base;
        for o in self.overlays.iter().rev() {
            acc = color::composite_color_over(o, &acc);
        }
        acc
    }

    /// The walk reached the root: the canvas under everything is white, as
    /// `resolveBackground` assumes.
    pub fn finish(&self) -> Rgba {
        self.flatten(Rgba::new(255.0, 255.0, 255.0, 1.0))
    }
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/measures.rs`,
`crates/core/src/browser/element_checks.rs`,
`crates/html/src/adapters.rs`, `crates/html/src/engine.rs`.
