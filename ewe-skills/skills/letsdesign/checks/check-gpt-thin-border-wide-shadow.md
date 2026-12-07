---
id: gpt-thin-border-wide-shadow
name: Hairline border with wide shadow
category: slop
severity: advisory
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/measures.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/gpt-thin-border-wide-shadow.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: gpt-thin-border-wide-shadow

## 1. The law

A row of cards that each wear a hairline border and a wide, diffuse shadow
reads as a default nobody chose. The check reports the pair when at least
three comparable boxes of one row carry it. Category: `slop`. Severity:
`advisory`.

One floating panel earns both a defined edge and a soft elevation. A whole
row wearing both is the generated signature. This check is advice, not a
failure.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `borderWidths` | four numbers, px | The four border widths. |
| `borderColors` | four colors | The four border colors. |
| `boxShadow` | string | The computed box-shadow value. |
| `row boxes` | elements | The comparable siblings of one row. |
| `surface` | color | The fill under the element, or unknown. |

A surface the engine cannot read does not drop the check. The halo then
counts without a visibility test against the surface.

## 3. Extraction

```mermaid
flowchart LR
  A[surface] --> B[hairline sides and halo blur on one box] --> C[pair repeated on 3 same-size row boxes] --> D[advisory or pass]
```

### 3.1 Live server

A server read cannot prove this check: it needs the row and the computed
sizes. A server read that only has HTTP bytes returns `unknown`.

### 3.2 Live browser

Read `borderTopWidth`, `borderRightWidth`, `borderBottomWidth`,
`borderLeftWidth`, the border colors, `boxShadow`, and `getBoundingClientRect`
from `getComputedStyle`. The browser form is
`check_element_gpt_border_shadow_dom` in
`crates/core/src/browser/element_checks.rs`. It walks the row with
`gpt_border_shadow_row_size`, which climbs up to two wrapper levels and reads
up to 24 siblings per side.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static engine runs
`gpt-thin-border-wide-shadow` on every element and calls
`check_element_gpt_border_shadow` in `crates/html/src/adapters.rs`, which
uses the same row walk over the static tree. Limits: no layout, so the static
row walk reads the DOM structure, not the rendered grid.

### 3.4 Mobile, Kotlin, or Swift file

The rule has no native analogue: a native row of cards with a hairline and a
shadow is not a shared slop signal. It is `not-applicable`. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `gpt_thin_border_wide_shadow_pair` and
`gpt_border_shadow_row_finding` in `crates/core/src/checks/measures.rs`.

| Gate | Condition | Constant |
|---|---|---|
| Hairline side | width above 0 and at most 1.5 px, alpha >= 0.28 | 1.5, 0.28 |
| Halo | outer layer, alpha >= 0.12, blur >= 32 px | `GPT_BORDER_SHADOW_HALO_MIN_ALPHA` = 0.12, `GPT_BORDER_SHADOW_MIN_BLUR_PX` = 32.0 |
| Pair | at least two hairline sides and one halo | two sides |
| Row | at least 3 comparable boxes | `GPT_BORDER_SHADOW_MIN_ROW` = 3 |
| Same card | width and height within 25 percent | `GPT_BORDER_SHADOW_SIZE_TOLERANCE` = 0.25 |

The short law from the source:

```rust
if row_size < GPT_BORDER_SHADOW_MIN_ROW {
    return vec![];
}
```

Pass: no box carries the pair, or the row has fewer than three boxes.
Advisory: at least one row of three carries it. There is no hard failure.

The single-element JavaScript signature used a 16 px blur floor. The engines
report the narrowed row rule with the 32 px blur floor. Mark that difference
`JS-PARITY`.

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. For one box, read `borderWidths` (top, right, bottom, left),
   `borderColors`, `boxShadow`, and the `surface` under it (unknown when an
   ancestor paints an image or gradient).
2. Resolve the `surface` under the box with `painted_surface_under` (see
   Defined terms). When `painted_surface_under` is `None` but
   `gradient_surfaces_under` yields surfaces, drop the pair unless the halo
   shows over a strict majority of them: `shows * 2 > surfaces.len()`. When
   both are absent, the halo counts without a visibility test against the
   surface.
3. A side is a hairline when its width is above 0 and at most 1.5 px AND its
   color alpha is at or above 0.28. The alpha is `css_color_alpha` of the
   side's border color. A missing or empty border color reads as
   `css_color_alpha(None)` = 0.0, so that side never counts as a hairline
   (see Defined terms). A color that does not show over the element's own
   fill composited over the surface (`own_fill_over(el, surface)`, see
   Defined terms) counts as transparent. When the surface or the fill is
   unknown, or the color does not parse, the color counts as visible.
4. A shadow layer is a halo when it is an outer layer (not `inset`) with
   alpha at or above 0.12 and a halo blur at or above 32 px. Halo blur is
   `blur + min(spread, 0)`, so a negative spread pulls the blur down. When
   the surface is known and the layer names a color that does not show over
   it, the layer does not count. The halo blur is the widest qualifying
   layer's own blur.
5. The pair is present when there are at least 2 hairline sides AND a halo.
   The pair value is (widest hairline width, halo blur). A box with one of
   the two, or neither, carries no pair.
6. Count the row of a box that carries the pair:
   - Two boxes are the same card when their width and height are each within
     25 percent of the larger of the two (`|x - y| / max(x, y) <= 0.25`), and
     a box with no area matches nothing.
   - Start at the box itself (depth 0: its element siblings). Climb up to 2
     wrapper levels; at each level read at most 24 siblings per side, outward
     from the element. Inside a sibling cell read at most 32 nodes, one child
     level at a time, down to the element's depth.
   - A row mate must be the same card, carry the pair, and paint at rest (an
     in-flow box shows at rest; a box lifted out of the flow that is hidden,
     transparent, or parked off the page does not).
   - `rowSize` counts the element itself plus its row mates.
7. Report a finding when `rowSize >= 3`. Otherwise pass. Severity is
   advisory; there is no hard failure. Tie-break: the message prints the
   widest hairline and the rounded halo blur.

### Defined terms

- **`GptBorderShadowRowTree`**: the tree interface one row walk reads, with
  `parent`, `previous_sibling`, `next_sibling`, `first_child`, and four
  engine-specific answers: `same_cell`, `same_card`, `carries_pair`, and
  `paints_at_rest`.
- **`same_cell(cell, other)`**: `other` is a cell of the same kind as `cell`
  when the two wrappers share a tag.
- **`same_card(card, other)`** (browser): the two rects are comparable:
  `|x - y| / max(x, y) <= 0.25` for width and for height, and a box with no
  area matches nothing. Static: same tag and every declared px width and
  height comparable; a length only one of them declares, or neither,
  compares as unknown rather than a mismatch.
- **`carries_pair(el)`**: `el` itself carries
  `gpt_thin_border_wide_shadow_pair`.
- **`paints_at_rest(el)`** (browser): an in-flow box shows at rest. A box
  that is absolute or fixed (itself or up to 2 wrappers up) must be visible
  (`visibility` not `hidden` or `collapse`), have effective opacity above
  0.02, and sit on the page (not past its left or top edge, nor past the
  viewport's right edge). Static: the same intent, reading the `hidden`
  attribute and `display: none` up the ancestors.
- **`paint_shows_over(paint, surface)`**: composite `paint` over the opaque
  `surface` per channel as `round(paint.c * a + surface.c * (1 - a))` with
  result alpha 1, then true when any red, green, or blue channel moved by at
  least `VISIBLE_EDGE_CHANNEL_DELTA` = 8.
- **`own_fill_over(el, surface)`**: `el`'s own background color composited
  over `surface`, or `surface` when it paints none (or none that parses).
- **`painted_surface_under(el)`**: the opaque color the box sits on: the
  nearest ancestor background composited down through translucent fills, or
  the light canvas (`rgb(255, 255, 255)`) when the color scheme is plainly
  light. `None` when an ancestor paints an image or a gradient, a color does
  not parse, or a dark scheme has nothing painted.
- **`gradient_surfaces_under(el)`**: when exactly one ancestor between the
  box and the first opaque fill paints a gradient, each of the gradient's
  stops composited with the translucent fills above and below it over that
  fill (or the light canvas). `None` when `painted_surface_under` reads one
  surface, or the walk meets a `url()`, a second gradient, or a stop that
  does not parse.
- **`css_color_alpha(value)`**: the alpha a border or shadow color paints
  with. 0.0 when the value is transparent — `None`, an empty string,
  `transparent`, `rgba(0, 0, 0, 0)`, or any parsed color with alpha at or
  below 0.05. Otherwise the parsed color's alpha, or 1.0 for a value the
  parser cannot read. So `css_color_alpha(None)` = 0.0, and a missing or
  empty border color never paints a hairline.

## 5. Result JSON

```json
{
  "check": "gpt-thin-border-wide-shadow",
  "surface": "browser",
  "target": "src/Pricing.tsx",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "gpt-thin-border-wide-shadow",
      "severity": "advisory",
      "message": "A 1px hairline border and a 40px shadow blur repeat across the row.",
      "selector": ".card",
      "file": "src/Pricing.tsx",
      "line": 30,
      "snippet": "box-shadow: 0 8px 40px rgba(0,0,0,0.12); border: 1px solid #e2e8f0;",
      "values": { "borderPx": 1, "blurPx": 40, "rowSize": 3 },
      "advisory": true
    }
  ],
  "inputs": { "borderPx": 1, "blurPx": 40, "rowSize": 3 },
  "evidence": { "file": "src/Pricing.tsx", "line": 30 },
  "notes": ["Advisory. A single floating panel with both is fine."]
}
```

## 6. Examples

Should flag as advisory. Three cards of one row, each with a 1 px border and
a 40 px blur shadow.

```html
<div class="card" style="border:1px solid #e2e8f0; box-shadow:0 8px 40px rgba(0,0,0,.12)">A</div>
<div class="card" style="border:1px solid #e2e8f0; box-shadow:0 8px 40px rgba(0,0,0,.12)">B</div>
<div class="card" style="border:1px solid #e2e8f0; box-shadow:0 8px 40px rgba(0,0,0,.12)">C</div>
```

Should pass. One dropdown with a hairline and a soft shadow is intentional.

```html
<div class="menu" style="border:1px solid #e2e8f0; box-shadow:0 8px 40px rgba(0,0,0,.12)">Menu</div>
```

Fixture: `tests/fixtures/antipatterns/gpt-thin-border-wide-shadow.html`. The
golden file `detect-fixture-text-gpt-thin-border-wide-shadow-html.json`
reports 18 advisory notes.

Verified against: fixture `tests/fixtures/antipatterns/gpt-thin-border-wide-shadow.html`; golden `tests/oracle/golden/detect-fixture-text-gpt-thin-border-wide-shadow-html.json` (18 advisory findings).

## 7. Source fidelity

The Rust law is `gpt_thin_border_wide_shadow_pair`,
`gpt_border_shadow_row_size`, and `gpt_border_shadow_row_finding` in
`crates/core/src/checks/measures.rs`. The browser adapter is
`check_element_gpt_border_shadow_dom` in
`crates/core/src/browser/element_checks.rs`. The static adapter is
`check_element_gpt_border_shadow` in `crates/html/src/adapters.rs`. The
JavaScript original is `checks.mjs#checkGptThinBorderWideShadow`. The
single-element JavaScript floor of 16 px blur differs from the engines' 32 px
row floor: `JS-PARITY`. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a `playwright` or `puppeteer` script that reads the four border
widths, the colors, the box-shadow, the ancestor backgrounds, and the rects
of the row, then applies the pair, surface, and row gates. A computed color
the script cannot parse counts as visible, matching the engine.

Runnable fallback, live browser surface (Node + Playwright):

```javascript
// gpt-thin-border-wide-shadow.mjs
// Reads the pair and row gates off a live page: the 2-level wrapper-climb
// row walk (same_cell, same_card, paints_at_rest) and the surface test
// (painted_surface_under, gradient_surfaces_under, own_fill_over,
// paint_shows_over). Computed colors it cannot parse count as visible.
import { chromium } from "playwright";

const MIN_ROW = 3;
const MIN_BLUR = 32.0;
const SIZE_TOL = 0.25;
const HAIRLINE_MAX = 1.5;
const HAIRLINE_MIN_ALPHA = 0.28;
const HALO_MIN_ALPHA = 0.12;
const EDGE_DELTA = 8.0;
const MAX_WRAPPER_DEPTH = 2;
const MAX_SIBLINGS = 24;
const MAX_CELL_NODES = 32;

const url = process.argv[2];
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url);

const findings = await page.evaluate(() => {
  const COLOR_TOKEN =
    /(?:rgba?|hsla?|hwb|oklch|oklab|lch|lab|color)\([^)]*\)|#[0-9a-f]{3,8}\b|\b(?:black|white|transparent|currentcolor)\b/gi;
  const WHITE = { r: 255, g: 255, b: 255, a: 1 };

  function clamp01(x) {
    if (!Number.isFinite(x)) return 0;
    return Math.max(0, Math.min(1, x));
  }

  function encodeSrgb(x) {
    const c = clamp01(x);
    const v = c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
    return Math.round(v * 255);
  }

  function oklabToRgb(l, a, b) {
    const l_ = l + 0.3963377774 * a + 0.2158037573 * b;
    const m_ = l - 0.1055613458 * a - 0.0638541728 * b;
    const s_ = l - 0.0894841775 * a - 1.2914855480 * b;
    const lc = l_ ** 3, mc = m_ ** 3, sc = s_ ** 3;
    return [
      4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc,
      -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc,
      -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc,
    ];
  }

  function splitAlpha(inner) {
    const slash = inner.indexOf("/");
    if (slash === -1) return { body: inner, alpha: null };
    return { body: inner.slice(0, slash), alpha: inner.slice(slash + 1).trim() };
  }

  function alphaOf(part, fallback) {
    if (part === null || part === undefined || part === "") return fallback;
    const n = parseFloat(part);
    if (Number.isNaN(n)) return fallback;
    return part.endsWith("%") ? n / 100 : n;
  }

  function parseColor(css) {
    if (!css) return null;
    const s = css.trim().toLowerCase();
    if (!s || s === "transparent" || s === "currentcolor" || s === "inherit") return null;
    let m;
    if (s.startsWith("#")) {
      let h = s.slice(1);
      if (h.length === 3 || h.length === 4) h = [...h].map((c) => c + c).join("");
      if (h.length === 6) {
        return { r: parseInt(h.slice(0, 2), 16), g: parseInt(h.slice(2, 4), 16),
                 b: parseInt(h.slice(4, 6), 16), a: 1 };
      }
      if (h.length === 8) {
        return { r: parseInt(h.slice(0, 2), 16), g: parseInt(h.slice(2, 4), 16),
                 b: parseInt(h.slice(4, 6), 16), a: parseInt(h.slice(6, 8), 16) / 255 };
      }
      return null;
    }
    m = s.match(/^rgba?\(([^)]*)\)$/);
    if (m) {
      const { body, alpha } = splitAlpha(m[1]);
      const parts = body.split(/[\s,]+/).filter((p) => p !== "");
      const nums = parts.map((p) => parseFloat(p));
      if (nums.some((n) => Number.isNaN(n))) return null;
      if (nums.length === 3) return { r: Math.round(nums[0]), g: Math.round(nums[1]), b: Math.round(nums[2]), a: 1 };
      if (nums.length === 4) return { r: Math.round(nums[0]), g: Math.round(nums[1]), b: Math.round(nums[2]), a: alphaOf(parts[3], 1) };
      return null;
    }
    m = s.match(/^hsla?\(([^)]*)\)$/);
    if (m) {
      const { body, alpha } = splitAlpha(m[1]);
      const parts = body.split(/[\s,]+/).filter((p) => p !== "");
      const nums = parts.map((p) => parseFloat(p));
      if (nums.some((n) => Number.isNaN(n))) return null;
      if (nums.length < 3) return null;
      const h = ((nums[0] % 360) + 360) % 360;
      const ss = Math.min(1, Math.max(0, nums[1] / 100));
      const ll = Math.min(1, Math.max(0, nums[2] / 100));
      const hue = (p, q, t) => {
        t = ((t % 1) + 1) % 1;
        if (t < 1 / 6) return p + (q - p) * 6 * t;
        if (t < 1 / 2) return q;
        if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
        return p;
      };
      const q = ll < 0.5 ? ll * (1 + ss) : ll + ss - ll * ss;
      const p = 2 * ll - q;
      const a = nums.length >= 4 ? alphaOf(parts[3], 1) : 1;
      return {
        r: Math.round(hue(p, q, h / 360 + 1 / 3) * 255),
        g: Math.round(hue(p, q, h / 360) * 255),
        b: Math.round(hue(p, q, h / 360 - 1 / 3) * 255),
        a,
      };
    }
    m = s.match(/^hwb\(([^)]*)\)$/);
    if (m) {
      const { body, alpha } = splitAlpha(m[1]);
      const parts = body.split(/[\s,]+/).filter((p) => p !== "");
      const nums = parts.map((p) => parseFloat(p));
      if (nums.some((n) => Number.isNaN(n))) return null;
      if (nums.length < 3) return null;
      const h = ((nums[0] % 360) + 360) % 360;
      const w = Math.min(1, Math.max(0, nums[1] / 100));
      const bl = Math.min(1, Math.max(0, nums[2] / 100));
      let r, g, b;
      if (w + bl >= 1) {
        const g0 = Math.round((w / (w + bl)) * 255);
        r = g0; g = g0; b = g0;
      } else {
        const base = hslToRgbBase(h);
        const mix = (c) => Math.round(((c / 255) * (1 - w - bl) + w) * 255);
        r = mix(base[0]); g = mix(base[1]); b = mix(base[2]);
      }
      return { r, g, b, a: alphaOf(parts.length >= 4 ? parts[3] : null, 1) };
    }
    m = s.match(/^oklch\(([^)]*)\)$/);
    if (m) {
      const { body, alpha } = splitAlpha(m[1]);
      const parts = body.split(/[\s,]+/).filter((p) => p !== "");
      if (parts.length < 3) return null;
      let l = parseFloat(parts[0]);
      const c = parseFloat(parts[1]);
      const h = parseFloat(parts[2]);
      if (Number.isNaN(l) || Number.isNaN(c) || Number.isNaN(h)) return null;
      if (parts[0].endsWith("%")) l /= 100;
      const rad = h * Math.PI / 180;
      const [r, g, b] = oklabToRgb(l, c * Math.cos(rad), c * Math.sin(rad));
      return { r: encodeSrgb(r), g: encodeSrgb(g), b: encodeSrgb(b), a: alphaOf(alpha, 1) };
    }
    m = s.match(/^oklab\(([^)]*)\)$/);
    if (m) {
      const { body, alpha } = splitAlpha(m[1]);
      const parts = body.split(/[\s,]+/).filter((p) => p !== "");
      if (parts.length < 3) return null;
      let l = parseFloat(parts[0]);
      let a = parseFloat(parts[1]);
      let b = parseFloat(parts[2]);
      if (Number.isNaN(l) || Number.isNaN(a) || Number.isNaN(b)) return null;
      if (parts[0].endsWith("%")) l /= 100;
      if (parts[1].endsWith("%")) a *= 0.004;
      if (parts[2].endsWith("%")) b *= 0.004;
      const [r, g, bb] = oklabToRgb(l, a, b);
      return { r: encodeSrgb(r), g: encodeSrgb(g), b: encodeSrgb(bb), a: alphaOf(alpha, 1) };
    }
    m = s.match(/^color\(([^)]*)\)$/);
    if (m) {
      const { body, alpha } = splitAlpha(m[1]);
      const parts = body.split(/[\s,]+/).filter((p) => p !== "");
      if (parts.length < 4) return null;
      const space = parts[0];
      const n1 = parseFloat(parts[1]), n2 = parseFloat(parts[2]), n3 = parseFloat(parts[3]);
      if (Number.isNaN(n1) || Number.isNaN(n2) || Number.isNaN(n3)) return null;
      let r, g, b;
      if (space === "srgb") {
        r = Math.round(clamp01(n1) * 255); g = Math.round(clamp01(n2) * 255); b = Math.round(clamp01(n3) * 255);
      } else if (space === "srgb-linear") {
        r = encodeSrgb(n1); g = encodeSrgb(n2); b = encodeSrgb(n3);
      } else {
        return null;
      }
      return { r, g, b, a: alphaOf(alpha, 1) };
    }
    if (s === "white") return WHITE;
    if (s === "black") return { r: 0, g: 0, b: 0, a: 1 };
    return null;
  }

  function hslToRgbBase(h) {
    const c = 1, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m0 = 0;
    if (h < 60) return [c, x, 0];
    if (h < 120) return [x, c, 0];
    if (h < 180) return [0, c, x];
    if (h < 240) return [0, x, c];
    if (h < 300) return [x, 0, c];
    return [c, 0, x];
  }

  function compositeOver(top, base) {
    const a = top.a;
    return {
      r: Math.round(top.r * a + base.r * (1 - a)),
      g: Math.round(top.g * a + base.g * (1 - a)),
      b: Math.round(top.b * a + base.b * (1 - a)),
      a: 1,
    };
  }

  function paintShowsOver(paint, surface) {
    const over = compositeOver(paint, surface);
    return Math.max(Math.abs(over.r - surface.r), Math.abs(over.g - surface.g),
                    Math.abs(over.b - surface.b)) >= EDGE_DELTA;
  }

  function isTransparentCss(css) {
    if (!css) return true;
    const s = css.trim().toLowerCase();
    if (!s || s === "transparent" || s === "rgba(0, 0, 0, 0)") return true;
    const c = parseColor(s);
    return c ? c.a <= 0.05 : false;
  }

  function canvasIsLight(scheme) {
    return !(scheme || "").toLowerCase().includes("dark");
  }

  function paintedSurfaceUnder(el) {
    const layers = [];
    let base = null;
    let p = el.parentElement;
    while (p) {
      const cs = getComputedStyle(p);
      const image = cs.backgroundImage;
      if (image && image !== "none") return null;
      const raw = cs.backgroundColor;
      if (!isTransparentCss(raw)) {
        const color = parseColor(raw);
        if (!color) return null;
        if (color.a >= 0.999) { base = color; break; }
        layers.push(color);
      }
      p = p.parentElement;
    }
    let surface;
    if (base) surface = base;
    else if (canvasIsLight(getComputedStyle(el).colorScheme)) surface = WHITE;
    else return null;
    for (let i = layers.length - 1; i >= 0; i--) surface = compositeOver(layers[i], surface);
    return surface;
  }

  function gradientColors(image) {
    const out = [];
    for (const tok of image.match(COLOR_TOKEN) || []) {
      const c = parseColor(tok);
      if (c) out.push(c);
    }
    return out;
  }

  function gradientSurfacesUnder(el) {
    const layers = [];
    let gradients = 0;
    let base = null;
    let p = el.parentElement;
    while (p) {
      const cs = getComputedStyle(p);
      const image = cs.backgroundImage;
      if (image && image !== "none") {
        const lower = image.toLowerCase();
        if (lower.includes("url(") || !lower.includes("gradient")) return null;
        const stops = gradientColors(image);
        if (!stops.length) return null;
        gradients += 1;
        layers.push(stops);
      }
      const raw = cs.backgroundColor;
      if (!isTransparentCss(raw)) {
        const color = parseColor(raw);
        if (!color) return null;
        if (color.a >= 0.999) { base = color; break; }
        layers.push([color]);
      }
      p = p.parentElement;
    }
    if (gradients !== 1) return null;
    let surfaceBase;
    if (base) surfaceBase = base;
    else if (canvasIsLight(getComputedStyle(el).colorScheme)) surfaceBase = WHITE;
    else return null;
    let surfaces = [surfaceBase];
    for (let i = layers.length - 1; i >= 0; i--) {
      const next = [];
      for (const s of surfaces) for (const c of layers[i]) next.push(compositeOver(c, s));
      surfaces = next;
    }
    return surfaces;
  }

  function ownFillOver(el, surface) {
    const raw = getComputedStyle(el).backgroundColor;
    if (isTransparentCss(raw)) return surface;
    const fill = parseColor(raw);
    return fill ? compositeOver(fill, surface) : surface;
  }

  function shadowLayers(boxShadow) {
    const layers = [];
    let depth = 0, start = 0;
    for (let i = 0; i < boxShadow.length; i++) {
      const ch = boxShadow[i];
      if (ch === "(") depth++;
      else if (ch === ")") depth--;
      else if (ch === "," && depth === 0) {
        layers.push(boxShadow.slice(start, i));
        start = i + 1;
      }
    }
    layers.push(boxShadow.slice(start));
    return layers;
  }

  function shadowLayerAlpha(layer) {
    const m = layer.match(COLOR_TOKEN);
    if (!m) return 1;
    if (m[0].toLowerCase() === "transparent") return 0;
    const c = parseColor(m[0]);
    return c ? c.a : 1;
  }

  function haloBlurOver(boxShadow, surface) {
    if (!boxShadow || boxShadow === "none") return null;
    let blur = null;
    for (const layer of shadowLayers(boxShadow)) {
      if (/\binset\b/i.test(layer)) continue;
      if (shadowLayerAlpha(layer) < HALO_MIN_ALPHA) continue;
      const colorMatch = layer.match(COLOR_TOKEN);
      const color = colorMatch ? parseColor(colorMatch[0]) : null;
      const cleaned = layer.replace(COLOR_TOKEN, " ")
                           .replace(/\binset\b/gi, " ")
                           .replace(/[a-zA-Z]+/g, " ");
      const nums = (cleaned.match(/-?[0-9]*\.?[0-9]+/g) || []).map(parseFloat);
      if (nums.length < 2) continue;
      const ownBlur = nums[2] || 0;
      const halo = ownBlur + Math.min(nums[3] || 0, 0);
      if (halo < MIN_BLUR) continue;
      if (surface && color && !paintShowsOver(color, surface)) continue;
      blur = blur === null ? ownBlur : Math.max(blur, ownBlur);
    }
    return blur;
  }

  function pairOf(el) {
    const cs = getComputedStyle(el);
    const boxShadow = cs.boxShadow;
    if (haloBlurOver(boxShadow, null) === null) return null;
    const surface = paintedSurfaceUnder(el);
    if (surface === null) {
      const surfaces = gradientSurfacesUnder(el);
      if (surfaces) {
        let shows = 0;
        for (const s of surfaces) if (haloBlurOver(boxShadow, s) !== null) shows += 1;
        if (shows * 2 <= surfaces.length) return null;
      }
    }
    const blur = haloBlurOver(boxShadow, surface);
    if (blur === null) return null;
    const fill = surface ? ownFillOver(el, surface) : null;
    const widths = ["borderTopWidth", "borderRightWidth", "borderBottomWidth",
                    "borderLeftWidth"].map((k) => parseFloat(cs[k]) || 0);
    const colors = ["borderTopColor", "borderRightColor", "borderBottomColor",
                    "borderLeftColor"].map((k) => cs[k]);
    const adjusted = colors.map((c) => {
      let shows = true;
      if (fill && c) {
        const ink = parseColor(c);
        if (ink) shows = paintShowsOver(ink, fill);
      }
      return shows ? c : "transparent";
    });
    const hairlines = [];
    for (let i = 0; i < 4; i++) {
      const alpha = isTransparentCss(adjusted[i]) ? 0 : (parseColor(adjusted[i])?.a ?? 1);
      if (widths[i] > 0 && widths[i] <= HAIRLINE_MAX && alpha >= HAIRLINE_MIN_ALPHA) {
        hairlines.push(widths[i]);
      }
    }
    if (hairlines.length < 2) return null;
    return [Math.max(...hairlines), blur];
  }

  function outOfFlow(el) {
    let node = el;
    for (let d = 0; d <= MAX_WRAPPER_DEPTH; d++) {
      if (!node) break;
      const pos = getComputedStyle(node).position;
      if (pos === "absolute" || pos === "fixed") return true;
      node = node.parentElement;
    }
    return false;
  }

  function effectiveOpacity(el) {
    let o = 1;
    let node = el;
    while (node) {
      const raw = getComputedStyle(node).opacity;
      o *= raw === "" ? 1 : parseFloat(raw) || 0;
      if (o <= 0.02) return 0;
      node = node.parentElement;
    }
    return o;
  }

  function paintsAtRest(el) {
    if (!outOfFlow(el)) return true;
    const vis = getComputedStyle(el).visibility;
    if (vis === "hidden" || vis === "collapse") return false;
    if (effectiveOpacity(el) <= 0.02) return false;
    const r = el.getBoundingClientRect();
    const vw = window.innerWidth;
    const offPage = r.right + window.scrollX <= 0 || r.bottom + window.scrollY <= 0 ||
                    (vw > 0 && r.left >= vw);
    return !offPage;
  }

  function lengthsClose(x, y) {
    const max = Math.max(x, y);
    return max > 0 && Math.abs(x - y) / max <= SIZE_TOL;
  }

  function sameCard(a, b) {
    const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    return lengthsClose(ra.width, rb.width) && lengthsClose(ra.height, rb.height);
  }

  function sameCell(cell, other) {
    return cell.tagName === other.tagName;
  }

  function carriesPair(el) {
    return pairOf(el) !== null;
  }

  function isRowMate(el, node) {
    return sameCard(el, node) && carriesPair(node) && paintsAtRest(node);
  }

  function cellRowMates(el, cell, sibling, depth) {
    if (depth === 0) return isRowMate(el, sibling) ? 1 : 0;
    if (!sameCell(cell, sibling)) return 0;
    let level = [sibling];
    let budget = MAX_CELL_NODES;
    for (let d = 0; d < depth; d++) {
      const next = [];
      outer: for (const node of level) {
        let child = node.firstElementChild;
        while (child) {
          if (budget === 0) break outer;
          budget -= 1;
          const sib = child.nextElementSibling;
          next.push(child);
          child = sib;
        }
      }
      if (!next.length) return 0;
      level = next;
    }
    let found = 0;
    for (const node of level) {
      if (found + 1 >= MIN_ROW) break;
      if (isRowMate(el, node)) found += 1;
    }
    return found;
  }

  function rowAtDepth(el, cell, depth) {
    let row = 1;
    let before = cell.previousElementSibling;
    let after = cell.nextElementSibling;
    for (let i = 0; i < MAX_SIBLINGS; i++) {
      if (!before && !after) break;
      if (before) {
        row += cellRowMates(el, cell, before, depth);
        if (row >= MIN_ROW) return row;
        before = before.previousElementSibling;
      }
      if (after) {
        row += cellRowMates(el, cell, after, depth);
        if (row >= MIN_ROW) return row;
        after = after.nextElementSibling;
      }
    }
    return row;
  }

  function rowSize(el) {
    if (!paintsAtRest(el)) return 0;
    let best = 1;
    let cell = el;
    for (let depth = 0; depth <= MAX_WRAPPER_DEPTH; depth++) {
      if (depth > 0) {
        if (!cell.parentElement) break;
        cell = cell.parentElement;
      }
      best = Math.max(best, rowAtDepth(el, cell, depth));
      if (best >= MIN_ROW) break;
    }
    return best;
  }

  const out = [];
  for (const el of document.querySelectorAll("*")) {
    const pair = pairOf(el);
    if (!pair) continue;
    const size = rowSize(el);
    if (size < MIN_ROW) continue;
    out.push({
      check: "gpt-thin-border-wide-shadow", severity: "advisory",
      message: `A ${pair[0]}px hairline border and a ${Math.round(pair[1])}px shadow blur repeat across the row.`,
      selector: el.tagName.toLowerCase(),
      values: { borderPx: pair[0], blurPx: Math.round(pair[1]), rowSize: size },
      advisory: true,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "gpt-thin-border-wide-shadow", surface: "browser", target: url,
  status: findings.length ? "advisory" : "pass", severity: "advisory",
  findings, inputs: {}, evidence: {}, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- A tight shadow under 32 px blur is ordinary resting elevation and passes.
- An inset shadow is not a halo and passes.
- A halo whose color does not show over the surface under the element is not
  visible and passes when the surface is known.
- A row of closed flyouts under a nav bar does not count: the row walk asks
  whether each box paints at rest.
- The static row walk reads the DOM structure, not the rendered grid, so it
  can count a different row than the browser.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/core/src/checks/measures.rs:482-510,902
pub const GPT_BORDER_SHADOW_MIN_ROW: usize = 3;
pub const GPT_BORDER_SHADOW_MIN_BLUR_PX: f64 = 32.0;
pub const GPT_BORDER_SHADOW_SIZE_TOLERANCE: f64 = 0.25;
pub const GPT_BORDER_SHADOW_MAX_WRAPPER_DEPTH: usize = 2;
pub const GPT_BORDER_SHADOW_MAX_SIBLINGS_PER_SIDE: usize = 24;
pub const GPT_BORDER_SHADOW_MAX_CELL_NODES: usize = 32;
const GPT_BORDER_SHADOW_HALO_MIN_ALPHA: f64 = 0.12;
```

```rust
// crates/foundation/src/css/measures.rs:908-914
pub struct GptBorderShadowInput<'a> {
    pub border_widths: &'a [f64],
    pub border_colors: Option<&'a [Option<String>]>,
    pub box_shadow: Option<&'a str>,
}
```

```rust
// crates/core/src/checks/measures.rs:513-516,521-524,794-816,911-964
pub fn gpt_border_shadow_lengths_close(x: f64, y: f64) -> bool {
    let max = math_max(x, y);
    max > 0.0 && ((x - y).abs() / max) <= GPT_BORDER_SHADOW_SIZE_TOLERANCE
}

pub fn gpt_border_shadow_sizes_match(a: &Rect, b: &Rect) -> bool {
    gpt_border_shadow_lengths_close(a.width, b.width)
        && gpt_border_shadow_lengths_close(a.height, b.height)
}

fn visible_hairline_widths(input: &GptBorderShadowInput) -> Vec<f64> {
    let mut visible_thin: Vec<f64> = Vec::new();
    for (index, &width) in input.border_widths.iter().enumerate() {
        let color = input
            .border_colors
            .and_then(|cs| cs.get(index))
            .and_then(|c| c.as_deref())
            .filter(|c| !c.is_empty());
        let alpha = css_color_alpha(color);
        if width > 0.0 && width <= 1.5 && alpha >= 0.28 {
            visible_thin.push(width);
        }
    }
    visible_thin
}

fn widest(widths: &[f64]) -> f64 {
    let mut max = 0.0f64;
    for &w in widths {
        max = math_max(max, w);
    }
    max
}

pub fn gpt_border_shadow_halo_blur_px_over(
    box_shadow: Option<&str>,
    surface: Option<&Rgba>,
) -> Option<f64> {
    let box_shadow = box_shadow?;
    let mut blur: Option<f64> = None;
    for layer in parse_shadow_layers(box_shadow) {
        if layer.inset
            || layer.alpha < GPT_BORDER_SHADOW_HALO_MIN_ALPHA
            || layer.halo_blur() < GPT_BORDER_SHADOW_MIN_BLUR_PX
        {
            continue;
        }
        if let (Some(surface), Some(color)) = (surface, layer.color.as_ref()) {
            if !paint_shows_over(color, surface) {
                continue;
            }
        }
        blur = Some(blur.map_or(layer.blur, |b| math_max(b, layer.blur)));
    }
    blur
}

pub fn gpt_thin_border_wide_shadow_pair(input: &GptBorderShadowInput) -> Option<(f64, f64)> {
    let blur = gpt_border_shadow_halo_blur_px(input.box_shadow)?;
    let visible_thin = visible_hairline_widths(input);
    if visible_thin.len() < 2 {
        return None;
    }
    Some((widest(&visible_thin), blur))
}

pub fn gpt_border_shadow_row_finding(pair: (f64, f64), row_size: usize) -> Vec<Finding> {
    if row_size < GPT_BORDER_SHADOW_MIN_ROW {
        return vec![];
    }
    let (max_border, blur) = pair;
    vec![Finding::new(
        "gpt-thin-border-wide-shadow",
        format!(
            "{}px border + {}px shadow blur, repeated across the row",
            number_to_string(max_border),
            number_to_string(math_round(blur))
        ),
    )]
}
```

```rust
// crates/core/src/checks/measures.rs:563-676
pub fn gpt_border_shadow_row_size<T: GptBorderShadowRowTree>(tree: &T, el: &T::El) -> usize {
    if !tree.paints_at_rest(el) {
        return 0;
    }
    let mut best = 1usize;
    let mut cell = el.clone();
    for depth in 0..=GPT_BORDER_SHADOW_MAX_WRAPPER_DEPTH {
        if depth > 0 {
            match tree.parent(&cell) {
                Some(parent) => cell = parent,
                None => break,
            }
        }
        best = best.max(gpt_border_shadow_row_at_depth(tree, el, &cell, depth));
        if best >= GPT_BORDER_SHADOW_MIN_ROW {
            break;
        }
    }
    best
}

fn gpt_border_shadow_row_at_depth<T: GptBorderShadowRowTree>(
    tree: &T,
    el: &T::El,
    cell: &T::El,
    depth: usize,
) -> usize {
    let mut row = 1usize;
    let mut before = tree.previous_sibling(cell);
    let mut after = tree.next_sibling(cell);
    for _ in 0..GPT_BORDER_SHADOW_MAX_SIBLINGS_PER_SIDE {
        if before.is_none() && after.is_none() {
            break;
        }
        if let Some(sibling) = before.take() {
            row += gpt_border_shadow_cell_row_mates(tree, el, cell, &sibling, depth);
            if row >= GPT_BORDER_SHADOW_MIN_ROW {
                return row;
            }
            before = tree.previous_sibling(&sibling);
        }
        if let Some(sibling) = after.take() {
            row += gpt_border_shadow_cell_row_mates(tree, el, cell, &sibling, depth);
            if row >= GPT_BORDER_SHADOW_MIN_ROW {
                return row;
            }
            after = tree.next_sibling(&sibling);
        }
    }
    row
}

fn gpt_border_shadow_is_row_mate<T: GptBorderShadowRowTree>(
    tree: &T,
    el: &T::El,
    node: &T::El,
) -> bool {
    tree.same_card(el, node) && tree.carries_pair(node) && tree.paints_at_rest(node)
}

fn gpt_border_shadow_cell_row_mates<T: GptBorderShadowRowTree>(
    tree: &T,
    el: &T::El,
    cell: &T::El,
    sibling: &T::El,
    depth: usize,
) -> usize {
    if depth == 0 {
        return usize::from(gpt_border_shadow_is_row_mate(tree, el, sibling));
    }
    if !tree.same_cell(cell, sibling) {
        return 0;
    }
    let mut level = vec![sibling.clone()];
    let mut budget = GPT_BORDER_SHADOW_MAX_CELL_NODES;
    for _ in 0..depth {
        let mut next = Vec::new();
        'collect: for node in &level {
            let mut child = tree.first_child(node);
            while let Some(current) = child {
                if budget == 0 {
                    break 'collect;
                }
                budget -= 1;
                child = tree.next_sibling(&current);
                next.push(current);
            }
        }
        if next.is_empty() {
            return 0;
        }
        level = next;
    }
    let mut found = 0usize;
    for node in &level {
        if found + 1 >= GPT_BORDER_SHADOW_MIN_ROW {
            break;
        }
        if gpt_border_shadow_is_row_mate(tree, el, node) {
            found += 1;
        }
    }
    found
}
```

```rust
// crates/core/src/browser/element_checks.rs:4666-4708,4906-4916
fn gpt_border_shadow_pair_dom(dom: &dyn Dom, el: ElId) -> Option<(f64, f64)> {
    let box_shadow = dom.style(el, "boxShadow");
    gpt_border_shadow_halo_blur_px(Some(&box_shadow))?;
    let surface = painted_surface_under(dom, el);
    if surface.is_none() {
        if let Some(surfaces) = gradient_surfaces_under(dom, el) {
            let shows = surfaces
                .iter()
                .filter(|s| gpt_border_shadow_halo_blur_px_over(Some(&box_shadow), Some(s)).is_some())
                .count();
            if shows * 2 <= surfaces.len() {
                return None;
            }
        }
    }
    let blur = gpt_border_shadow_halo_blur_px_over(Some(&box_shadow), surface.as_ref())?;
    let fill = surface.map(|s| own_fill_over(dom, el, &s));
    let style = ElStyle { dom, el };
    let widths = border_widths_from_style(&style);
    let colors: Vec<Option<String>> = border_colors_from_style(&style)
        .into_iter()
        .map(|c| {
            let shows = match (fill.as_ref(), parse_any_color(Some(&c))) {
                (Some(fill), Some(ink)) => measures::paint_shows_over(&ink, fill),
                _ => true,
            };
            Some(if shows { c } else { "transparent".to_string() })
        })
        .collect();
    gpt_thin_border_wide_shadow_pair(&GptBorderShadowInput {
        border_widths: &widths,
        border_colors: Some(&colors),
        box_shadow: Some(&box_shadow),
    })
    .map(|(border, _)| (border, blur))
}

pub fn check_element_gpt_border_shadow_dom(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    let Some(pair) = gpt_border_shadow_pair_dom(dom, el) else {
        return Vec::new();
    };
    finding_hits(gpt_border_shadow_row_finding(
        pair,
        gpt_border_shadow_row_size(&DomRowTree { dom }, &el),
    ))
}
```

```rust
// crates/html/src/adapters.rs:1580-1594,1693-1706
fn gpt_border_shadow_pair(style: &StyleValues) -> Option<(f64, f64)> {
    let box_shadow = sv(style, "boxShadow");
    gpt_border_shadow_halo_blur_px(Some(box_shadow))?;
    let s = StyleRef(style);
    let widths = border_widths_from_style(&s);
    let colors: Vec<Option<String>> = border_colors_from_style(&s)
        .into_iter()
        .map(|c| if c.is_empty() { None } else { Some(c) })
        .collect();
    gpt_thin_border_wide_shadow_pair(&GptBorderShadowInput {
        border_widths: &widths,
        border_colors: Some(&colors),
        box_shadow: Some(box_shadow),
    })
}

pub fn check_element_gpt_border_shadow(
    el: &StaticElement<'_>,
    style: &StyleValues,
) -> Vec<RuleHit> {
    let Some(pair) = gpt_border_shadow_pair(style) else {
        return Vec::new();
    };
    hits(gpt_border_shadow_row_finding(
        pair,
        gpt_border_shadow_row_size(&StaticRowTree(std::marker::PhantomData), el),
    ))
}
```

```rust
// crates/core/src/checks/measures.rs:530-553
pub trait GptBorderShadowRowTree {
    type El: Clone + PartialEq;
    fn parent(&self, el: &Self::El) -> Option<Self::El>;
    fn previous_sibling(&self, el: &Self::El) -> Option<Self::El>;
    fn next_sibling(&self, el: &Self::El) -> Option<Self::El>;
    fn first_child(&self, el: &Self::El) -> Option<Self::El>;
    /// Whether `other` is a cell of the same kind as `cell`, which holds the
    /// element somewhere below it.
    fn same_cell(&self, cell: &Self::El, other: &Self::El) -> bool;
    /// Whether `other` could be another card of the element's row.
    fn same_card(&self, card: &Self::El, other: &Self::El) -> bool;
    /// Whether `el` carries [`gpt_thin_border_wide_shadow_pair`].
    fn carries_pair(&self, el: &Self::El) -> bool;
    /// Whether `el` shows on the page before anyone interacts with it.
    fn paints_at_rest(&self, el: &Self::El) -> bool;
}
```

```rust
// crates/foundation/src/css/measures.rs:875-893
pub const VISIBLE_EDGE_CHANNEL_DELTA: f64 = 8.0;

pub fn paint_shows_over(paint: &color::Rgba, surface: &color::Rgba) -> bool {
    let over = color::composite_color_over(paint, surface);
    math_max3(
        (over.r - surface.r).abs(),
        (over.g - surface.g).abs(),
        (over.b - surface.b).abs(),
    ) >= VISIBLE_EDGE_CHANNEL_DELTA
}
```

```rust
// crates/foundation/src/css/measures.rs:399-421,894-902
pub fn css_color_is_transparent(value: Option<&str>) -> bool {
    re!(
        ZERO_RGBA,
        format!(
            r"^rgba\({ws}*{d}+{ws}*,{ws}*{d}+{ws}*,{ws}*{d}+{ws}*,{ws}*0(?:\.0+)?{ws}*\)$",
            ws = WS,
            d = D
        )
    );
    let Some(value) = value else { return true };
    if value.is_empty() {
        return true;
    }
    let s = js::to_lower_case(js::trim(value));
    if s.is_empty() || s == "transparent" || s == "rgba(0, 0, 0, 0)" {
        return true;
    }
    if let Some(parsed) = color::parse_any_color(Some(&s)) {
        return parsed.alpha_or_one() <= 0.05;
    }
    ZERO_RGBA.is_match(&s)
}

/// JS: checks.mjs#cssColorAlpha.
pub fn css_color_alpha(value: Option<&str>) -> f64 {
    if css_color_is_transparent(value) {
        return 0.0;
    }
    color::parse_any_color(value)
        .map(|c| c.alpha_or_one())
        .unwrap_or(1.0)
}
```

```rust
// crates/core/src/browser/element_checks.rs:4715-4831
pub(crate) fn painted_surface_under(dom: &dyn Dom, el: ElId) -> Option<Rgba> {
    let mut layers: Vec<Rgba> = Vec::new();
    let mut current = dom.parent(el);
    let mut base: Option<Rgba> = None;
    while let Some(p) = current {
        let image = dom.style(p, "backgroundImage");
        if !image.is_empty() && image != "none" {
            return None;
        }
        let raw = dom.style(p, "backgroundColor");
        if !measures::css_color_is_transparent(Some(&raw)) {
            let color = parse_any_color(Some(&raw))?;
            if color.alpha_or_one() >= 0.999 {
                base = Some(color);
                break;
            }
            layers.push(color);
        }
        current = dom.parent(p);
    }
    let mut surface = match base {
        Some(b) => b,
        None if super::quality::canvas_is_light(&dom.style(el, "colorScheme")) => {
            parse_any_color(Some(super::quality::CANVAS_BACKGROUND))?
        }
        None => return None,
    };
    for layer in layers.iter().rev() {
        surface = composite_color_over(layer, &surface);
    }
    Some(surface)
}

pub(crate) fn gradient_surfaces_under(dom: &dyn Dom, el: ElId) -> Option<Vec<Rgba>> {
    let mut layers: Vec<Vec<Rgba>> = Vec::new();
    let mut gradients = 0usize;
    let mut current = dom.parent(el);
    let mut base: Option<Rgba> = None;
    while let Some(p) = current {
        let image = dom.style(p, "backgroundImage");
        if !image.is_empty() && image != "none" {
            let lower = image.to_ascii_lowercase();
            if lower.contains("url(") || !lower.contains("gradient") {
                return None;
            }
            let stops = parse_gradient_colors(Some(&image));
            if stops.is_empty() {
                return None;
            }
            gradients += 1;
            layers.push(stops);
        }
        let raw = dom.style(p, "backgroundColor");
        if !measures::css_color_is_transparent(Some(&raw)) {
            let color = parse_any_color(Some(&raw))?;
            if color.alpha_or_one() >= 0.999 {
                base = Some(color);
                break;
            }
            layers.push(vec![color]);
        }
        current = dom.parent(p);
    }
    if gradients != 1 {
        return None;
    }
    let base = match base {
        Some(b) => b,
        None if super::quality::canvas_is_light(&dom.style(el, "colorScheme")) => {
            parse_any_color(Some(super::quality::CANVAS_BACKGROUND))?
        }
        None => return None,
    };
    let mut surfaces = vec![base];
    for layer in layers.iter().rev() {
        surfaces = surfaces
            .iter()
            .flat_map(|s| layer.iter().map(move |c| composite_color_over(c, s)))
            .collect();
    }
    Some(surfaces)
}

pub(crate) fn own_fill_over(dom: &dyn Dom, el: ElId, surface: &Rgba) -> Rgba {
    let raw = dom.style(el, "backgroundColor");
    if measures::css_color_is_transparent(Some(&raw)) {
        return *surface;
    }
    match parse_any_color(Some(&raw)) {
        Some(fill) => composite_color_over(&fill, surface),
        None => *surface,
    }
}

fn gpt_border_shadow_out_of_flow_dom(dom: &dyn Dom, el: ElId) -> bool {
    let mut current = Some(el);
    for _ in 0..=measures::GPT_BORDER_SHADOW_MAX_WRAPPER_DEPTH {
        let Some(node) = current else {
            break;
        };
        let position = js::to_lower_case(&dom.style(node, "position"));
        if position == "absolute" || position == "fixed" {
            return true;
        }
        current = dom.parent(node);
    }
    false
}
```

```rust
// crates/core/src/browser/element_checks.rs:4842-4903
struct DomRowTree<'a> {
    dom: &'a dyn Dom,
}

impl DomRowTree<'_> {
    fn size(&self, el: ElId) -> measures::Rect {
        let r = self.dom.rect(el);
        measures::Rect {
            width: r.width,
            height: r.height,
        }
    }
}

impl GptBorderShadowRowTree for DomRowTree<'_> {
    type El = ElId;
    fn parent(&self, el: &ElId) -> Option<ElId> {
        self.dom.parent(*el)
    }
    fn previous_sibling(&self, el: &ElId) -> Option<ElId> {
        self.dom.previous_element_sibling(*el)
    }
    fn next_sibling(&self, el: &ElId) -> Option<ElId> {
        self.dom.next_element_sibling(*el)
    }
    fn first_child(&self, el: &ElId) -> Option<ElId> {
        self.dom.first_element_child(*el)
    }
    fn same_cell(&self, cell: &ElId, other: &ElId) -> bool {
        self.dom.tag_name(*cell) == self.dom.tag_name(*other)
    }
    fn same_card(&self, card: &ElId, other: &ElId) -> bool {
        gpt_border_shadow_sizes_match(&self.size(*card), &self.size(*other))
    }
    fn carries_pair(&self, el: &ElId) -> bool {
        gpt_border_shadow_pair_dom(self.dom, *el).is_some()
    }
    fn paints_at_rest(&self, el: &ElId) -> bool {
        if !gpt_border_shadow_out_of_flow_dom(self.dom, *el) {
            return true;
        }
        let visibility = js::to_lower_case(&self.dom.style(*el, "visibility"));
        if visibility == "hidden" || visibility == "collapse" {
            return false;
        }
        if effective_opacity_dom(self.dom, *el) <= 0.02 {
            return false;
        }
        let rect = self.dom.rect(*el);
        let viewport_width = self.dom.inner_width();
        let off_page = rect.right + self.dom.scroll_x() <= 0.0
            || rect.bottom + self.dom.scroll_y() <= 0.0
            || (viewport_width > 0.0 && rect.left >= viewport_width);
        !off_page
    }
}
```

The static twin (`StaticRowTree` in `crates/html/src/adapters.rs`) gives the
same four answers without layout: `same_cell` and `same_card` compare tags
(and declared px lengths for `same_card`), `carries_pair` runs the static
pair, and `paints_at_rest` reads the `hidden` attribute, `display: none`,
visibility, and multiplied opacity up the ancestors. `parse_shadow_layers`
parses each computed `box-shadow` layer into x, y, blur, spread, inset,
alpha, and color; `ShadowLayer::halo_blur` returns `blur + min(spread, 0.0)`.
The surface and row terms are defined in section 4, Defined terms.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/measures.rs`,
`crates/core/src/browser/element_checks.rs`, `crates/html/src/adapters.rs`.
