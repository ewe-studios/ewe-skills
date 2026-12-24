---
id: ai-color-palette
name: AI color palette
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/ai-color-palette-muted-violet.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: AI color palette

## 1. The law

Purple or violet gradients and cyan on dark are the most common tells of an
Artificial Intelligence (AI) generated user interface. A gradient in one of
those hues is the tell on its own. Flat neon ink on a dark ground is charged
once a second tell hue joins it on the page. The category is `slop`. The
severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `backgroundImage` | string | The computed gradient the element paints as its surface. |
| `color` | string | The computed text colour. |
| `opacity` | number, 0 to 1 | The element opacity that scales a stop or ink. |
| `rect` | width, height in px | The element border box, for the size gates. |
| `fontSize` | number, px | The text size, for the heading and large-text gates. |
| `tagName` | string | The element tag, for the heading gate. |
| `classList` | string | The element `class` attribute, for the Tailwind form. |
| `styleText` | string | The stylesheet text, for the file form. |
| `designSystem` | object or null | The declared DESIGN.md colours, to switch purple forms off. |

A surface that cannot read computed style reads the declaration text and the
class list. It must say so.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the gradient and colour
declarations and the `class` attributes. The file form in section 4 runs over
the stylesheet text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
these computed values:

- `background-image`
- `color`
- `opacity`
- `font-size`
- `el.getBoundingClientRect()` for the border box
- `el.className`

The browser also reads the parent background colour for the neon-ink form,
and the element `filter` blur for the gradient gate.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared gradient and colour values. State the limits: no
layout, no media evaluation, no real interaction state. A Scalable Vector
Graphics (SVG) file paints text with `fill` and `stroke`. The hue test can
run on an SVG `fill` value, but the heading, size, and opacity gates need
HyperText Markup Language (HTML) and CSS layout, so the result is limited to
a colour-name reading.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a purple or cyan colour literal.

- SwiftUI: `Color.purple`, `Color.cyan`, `Color(red:green:blue:)`.
- UIKit: `UIColor.purple`, `UIColor.systemIndigo`.
- Jetpack Compose: `Color(0xFF7C3AED)`, `Color(0xFF22D3EE)`.
- Flutter: `Colors.purple`, `Colors.cyan`.

A source read can parse a colour literal and run the hue test. It cannot prove
the rendered colour or a gradient ramp. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The rule has four forms. The hue bands are fixed.

| Hue | Range, degrees | Extra gate |
|---|---|---|
| Purple or violet | 260 to 310, inclusive | None. |
| Cyan | 170 to 197, inclusive | Hue Saturation Lightness (HSL) saturation 0.4 or more. |
| Bridge blue | 197 to 260, exclusive of 260 | Not a tell on its own. |

The band constants are `AI_PALETTE_PURPLE_HUES`, `AI_PALETTE_CYAN_HUES`, and
`AI_PALETTE_BRIDGE_HUES` in `crates/core/src/browser/element_checks.rs`. The
declared-purple band is wider: hue 250 to 320 with a channel spread of 30 or
more, from `is_declared_purple` in `crates/core/src/checks/rules.rs`.

Form gates:

| Form | Gate | Finding text |
|---|---|---|
| Purple text | Channel spread 50 or more, hue 260 to 310, and a heading (`h1`, `h2`, `h3`), or font 20 px or more with HSL saturation 0.3 or more. | `Purple/violet text (#hex) on heading` |
| Purple or cyan gradient | Two or more stops, not all one colour, border box side 8 px or more and area 256 px squared or more, widest ancestor-inclusive `filter` blur under 24 px, stop alpha times opacity 0.15 or more, stop channel spread 50 or more, and in-band stops are at least half of the painted stops. | `Purple/violet gradient background` or `Cyan gradient background` |
| Neon text | Two or more glyph characters, not SVG, not a code token, alpha times opacity 0.15 or more, channel spread 80 or more, in a band, and the parent background relative luminance under 0.1. Held until a second tell hue appears on the page. | `Purple/violet neon text on dark background` or `Cyan neon text on dark background` |
| Tailwind class | `text-purple|violet|indigo-<shade>` on a heading or with `text-2xl` and up, or `from-purple|violet|indigo` plus `to-purple|violet|indigo|blue|cyan|pink|fuchsia`. | `text-violet-600 on heading`, `Purple/violet gradient (Tailwind)` |

A painted stop is a gradient stop the hue test counts: it is not a DESIGN.md
declared colour, its alpha times the element's own opacity is 0.15 or more,
and its channel spread is 50 or more. A colour reads as declared when
DESIGN.md lists one whose Red Green Blue (RGB) channels each sit within the
`browser_colors_close` tolerance of 6, on a 0 to 255 scale, of the stop's
channels; that test is `is_declared_design_color`. The blur subject is the widest `blur()`
radius in pixels read from the element's own `filter` plus every ancestor
`filter` (`em` and `rem` read at 16 px); `backdrop-filter` is not read. A
gradient is dropped when that value is 24 px or more, so the check reports
only when the widest blur is under 24 px.

A code token is a syntax highlighter's token: text in a monospace face whose
white space is kept (`white-space: pre`, `pre-wrap`, or `break-spaces`;
`pre-line` collapses it as prose does), displayed inline, and set beside at
least one other inline run, or the parent's own text, in a different colour.
The other colour differs when the sum of the absolute Red Green Blue (RGB)
channel differences is above 24, or the alpha difference is above 0.1. The
colours come from the language, not a palette. A one-colour terminal line on
a neon hero is not a highlighted sample and is still read, and so is one
whose other run paints nothing (hidden, transparent, or at opacity 0).

The neon-ink dark ground is the parent's resolved background, not the
parent's own computed `background-color`. `ai_palette_text_hit` asks
`resolve_background_info` of the immediate parent: a walk that climbs from
the parent, composites the translucent fills above alpha 0.1 over the first
opaque fill, and ends on the white canvas when it finds no opaque fill. When
the walk finds a gradient and no single colour, the ground falls back to
`gradient_ancestor_average`: the stops of the nearest ancestor that paints a
gradient, averaged per channel and rounded to whole numbers. The luminance is
the Web Content Accessibility Guidelines (WCAG) relative luminance: each
8-bit channel is divided by 255 and linearized — a value at or under 0.03928
is divided by 12.92, otherwise it is raised as `((value + 0.055) / 1.055)`
to the power 2.4 — and the result is `0.2126 * red + 0.7152 * green + 0.0722
* blue`. The ground must score under 0.1.

The file form reports `Purple/violet accent colors detected` only when two
tests both pass. First, the stylesheet text must contain one of the nine
stock accent hexes `7c3aed`, `8b5cf6`, `a855f7`, `9333ea`, `7e22ce`,
`6d28d9`, `6366f1`, `764ba2`, or `667eea`. Second, the same text must match
`PURPLE_TEXT_RE` in `crates/core/src/checks/html_patterns.rs`: a `color:`
declaration that starts the stylesheet text or follows a `;`, whose value
holds `7c3aed`, `8b5cf6`, `a855f7`, `9333ea`, `7e22ce`, or `6d28d9`; or a
`gradient(...)` value that holds `7c3aed`, `8b5cf6`, `a855f7`, `764ba2`, or
`667eea`. A bare accent hex with no such declaration does not report. This
`PURPLE_TEXT_RE` is not the matcher of the same name in
`crates/detect/src/regex_matchers.rs`, which reads the
`text-purple|violet|indigo-<shade>` class form.

A DESIGN.md that declares a purple switches the purple forms off. The cyan
forms stay. Pass: no form fires. Fail: one or more forms fire. The neon-ink
form alone never fires. The two-tell hold-and-charge rule holds it: each
element's neon-ink hit is held in a page list, and each element's tell hues
(from its gradient and its ink) vote into a page tally only when the element
is painted at capture and not inside an ignored subtree. At the end of the
page pass the held ink is released only when the tally holds at least one
cyan tell and at least one purple tell. Two different tell hues on one page
is the palette; one is an accent, so a single tell hue leaves every held ink
finding unreported.

An element is painted at capture when `unpainted_for(dom, el,
PaintGate::Box)` returns `None`. That predicate reads the element's own
opacity and requires a box with area. It is false when the element or an
ancestor has `display: none` or `content-visibility: hidden`; when the
element has `visibility: hidden` or `collapse`, or `checkVisibility()`
answers false; when a dialog is switched off with `inert`; when the
effective opacity is at or under 0.02; when a clipping ancestor leaves no
area; when the box sits outside the scrollable document or the viewport;
when the box is visually hidden or has no area; or when the box is fallback
content, turned away by `backface-visibility: hidden`, left at opacity 0 by
a one-shot animation, or masked out.

`visually hidden` and `masked out` have exact thresholds. A box is visually
hidden when its width and height are each 1.0 px or less, and one of these
conditions holds. The box is `position: absolute` or `fixed` and its
`clip: rect()` removes it. Its `clip-path: inset()` or
`-webkit-clip-path: inset()` removes it. Or the box has a positive width and
height, and both `overflow-x` and `overflow-y` are `hidden` or `clip`. A box
with no area is left to the area test.

A box is masked out when the product of the mask alphas at the centre of its
text, or at the centre of its box when it has no text, is under 0.2
(`MASKED_OUT_ALPHA`). The gate reads `mask-image`, or `-webkit-mask-image`
when `mask-image` is empty or `none`, on the element and on each ancestor.
The alpha is taken from the mask at that point on the element's layout box.
A mask counts only when it is a single `linear-gradient` along a vertical or
horizontal axis, and every stop has a readable colour at a `px` or `%`
position or no position. Any other mask, and any box the capture did not
measure, counts as painted.

An element is not inside an ignored subtree when `scoped_ignore_active(dom,
el, "ai-color-palette")` is false. That predicate reads
`data-impeccable-ignore` on the element and every ancestor. It splits the
value on whitespace and commas, lowercases it, and returns true when the
value is empty, is `*`, or lists `ai-color-palette`.

At release, a held ink finding is added only when `rule_ok(&finding.type_)`
is true. `rule_ok` is true when the extension's disabled-rule list is empty
or does not hold the rule id. The insertion helper
`add_browser_findings` also applies `scoped_ignore_active` to each held
finding, so ignored content still drops its own ink at release.

### Portable algorithm

1. Read, per element: the computed text color, the computed background image,
   the element opacity, the font size, the tag, the class list, and the border
   box.
2. Convert a color to hue, lightness, and saturation (HSL). A color is
   chromatic when its channel spread is 50 or more; a declared purple uses a
   spread of 30 or more.
3. Purple text: the text color is chromatic, its hue is 260 to 310, and it is
   a heading (`h1` to `h3`) or font 20 px or more with HSL saturation 0.3 or
   more. Report `Purple/violet text (#hex) on heading`.
4. Gradient: the background image is a gradient with two or more stops that
   are not all one colour (a same-colour fade whose every stop keeps alpha
   0.75 or more reads as that colour laid flat, not a ramp). The border box
   side is 8 px or more and the area 256 px squared or more. The blur is the
   widest `blur()` radius in pixels over the element's `filter` and every
   ancestor `filter` (`em` and `rem` at 16 px, `backdrop-filter` excluded),
   and it must be under 24 px. A direct media child drops the gradient: an
   `img`, `video`, `canvas`, `picture`, or `object` child that covers the
   whole box within 1 px, is switched on (its display is not `none`, its
   visibility is not `hidden` or `collapse`, and its opacity is 0.95 or
   more), and whose `object-fit` is empty, `fill`, or `cover` (`contain` and
   `scale-down` letterbox, so the gradient still shows). For a `picture` the
   `object-fit` is read from the `img` it holds, never the wrapper. At rest
   the box may still show one colour
   even when its declared stops do not: when `background-clip` is the border
   box (empty, or every layer `border-box`), sample the element's own
   gradient layers across the whole border box, and drop the gradient when
   the samples are all one colour — each sample within 12.0
   (`RAMP_MIN_CHANNEL_DELTA`) of the first on every channel, alpha included.
   A hover wipe drawn as two hard stops on a tile twice the box's width shows
   one of its colours at rest and is dropped by this gate. A painted stop is
   a stop that is not a
   DESIGN.md declared colour, has alpha times the element's own opacity 0.15
   or more, and has channel spread 50 or more. The in-band painted stops
   (hue 260 to 310, purple; or hue 170 to 197 with HSL saturation 0.4 or
   more, cyan) must be at least half of the painted stops; a cyan ramp whose
   in-band stops tie the out-of-band stops stands only when every out-of-band
   stop is a bridge blue (hue 197 to 260, exclusive of 260). A gradient that
   only fades the box's own fill in at an edge is a flat fill, not a ramp.
   This test is `is_fade_strip_on_own_fill`. It is true when all of these
   conditions hold. The computed `background-color` parses to a colour, and
   that colour has alpha 1.0. Every gradient stop has alpha 1.0. At least one
   painted stop exists. Every painted stop is within 12.0
   (`RAMP_MIN_CHANNEL_DELTA`) of the fill on each of the Red, Green, and Blue
   channels. The fill shows at half or more of the sampled points, and at
   least one sample exists. A sample shows the fill when its alpha is 1.0 or
   more and its Red, Green, and Blue channels are each within 12.0 of the
   fill.

   `own_gradient_under` builds the samples. It reads the element's own
   background layers and its border box, border widths, padding, background
   size, background position, and background shorthand. It samples 15 points
   inside the given box: three rows at one sixth, one half, and five sixths
   of the height, and five columns at one sixth, one half, and five sixths of
   the width plus the two line ends. Each line end is inset by
   `min(width / 2, 0.5)` px. The first background layer paints on top. The
   function composites the layers from the last layer up. A sample with alpha
   under 0.005 (`CLEAR_ALPHA`) paints nothing. The function returns
   `Paint(samples)` when it reads the geometry and at least one sample
   paints, `Misses` when no sample paints, and `Unknown` when a layer or the
   geometry cannot be read.
   Report `Purple/violet gradient background` or
   `Cyan gradient background`. When the in-band stops span both bands, the
   label is the band of the first in-band stop in the stop list: the code
   keeps the first in-band stop's band and never overwrites it.
5. Neon ink: two or more glyph characters, not SVG, not a code token, alpha
   times opacity 0.15 or more, channel spread 80 or more, in a band, and the
   parent background relative luminance under 0.1. A neon-ink colour that
   matches a colour declared in DESIGN.md is suppressed. When
   `is_declared_design_color` is true for the text colour, the element makes
   no neon-ink finding. A colour is declared when DESIGN.md lists it and its
   Red, Green, and Blue channels are each within the `browser_colors_close`
   tolerance of 6, on a 0 to 255 scale, of the text colour. When DESIGN.md
   declares no colours, no colour is suppressed. The luminance is the WCAG
   relative luminance of the parent's resolved background (the composited
   surface under the text, not the parent's own computed `background-color`):
   each 8-bit channel is divided by 255 and linearized — a divided value at
   or under 0.03928 is divided by 12.92, otherwise it is raised as `((value +
   0.055) / 1.055)` to the power 2.4 — and the result is `0.2126 * red +
   0.7152 * green + 0.0722 * blue`. A code token is a
   monospace-face run whose white space is kept (`pre`, `pre-wrap`, or
   `break-spaces`), displayed inline, beside another inline run or the
   parent's own text in a different colour (RGB channel difference sum above
   24, or alpha difference above 0.1). Hold the finding: report it only when
   the page, across its painted and non-ignored elements, has at least one
   cyan tell and at least one purple tell.
6. Tailwind class: `text-purple|violet|indigo-<shade>` on a heading or with
   `text-2xl` and up, or `from-purple|violet|indigo` plus
   `to-purple|violet|indigo|blue|cyan|pink|fuchsia`.
7. File form: report `Purple/violet accent colors detected` only when the
   stylesheet text holds one of the nine stock accent hexes and also matches
   the file form's `PURPLE_TEXT_RE`: a `color:` declaration that starts the
   text or follows a `;` and carries an accent hex, or a `gradient(...)`
   value that carries an accent hex. A bare accent hex does not report.
8. Pass when no form fires. Fail otherwise. A declared DESIGN.md purple
   switches the purple forms off; the cyan forms stay.

## 5. Result JSON

```json
{
  "check": "ai-color-palette",
  "surface": "browser",
  "target": "src/Hero.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "ai-color-palette",
      "severity": "warning",
      "message": "A purple or violet gradient is the AI palette tell.",
      "selector": ".hero",
      "file": "tests/fixtures/antipatterns/ai-color-palette.html",
      "line": 0,
      "snippet": "Purple/violet gradient background",
      "values": {
        "hueBand": "purple",
        "hueDeg": 262
      },
      "advisory": false
    }
  ],
  "inputs": {
    "backgroundImage": "linear-gradient(90deg, #7c3aed, #22d3ee)"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag, from the fixture
`tests/fixtures/antipatterns/ai-color-palette-muted-violet.html`:

```html
<p class="subtitle-violet">Create a memorial page in minutes</p>
```

with `.subtitle-violet { font-size: 20px; color: #7c3aed; }`. The violet ink
is at hue 262 and HSL saturation over 0.3, so the large-text gate fires.

Should pass, same fixture:

```html
<p class="subtitle-muted">Share stories and photos with the people who knew them</p>
```

with `.subtitle-muted { font-size: 20px; color: #7a6699; }`. The hue is
violet but the HSL saturation is 0.2, under the 0.3 floor, so it reads as
neutral secondary text.

The golden cases are `detect-fixture-json-ai-color-palette-*.json`.

```mermaid
flowchart LR
  A[surface] --> B[read colour or gradient]
  B --> C[compute hue and saturation]
  C --> D{in purple or cyan band}
  D -->|yes| E[fail form]
  D -->|no| F[pass]
```

Verified against: fixture `tests/fixtures/antipatterns/ai-color-palette-muted-violet.html`; golden `tests/oracle/golden/detect-fixture-json-ai-color-palette-muted-violet-html.json` (three findings: two heading hits and one declared accent).

## 7. Source fidelity

Rust: `check_colors` in `crates/core/src/checks/rules.rs` builds the text and
Tailwind forms. `check_element_ai_palette_dom` in
`crates/core/src/browser/element_checks.rs` builds the gradient and neon-ink
forms. The file form is `check_html_patterns` in
`crates/core/src/checks/html_patterns.rs`. The text engine matchers are in
`crates/detect/src/regex_matchers.rs`. The JavaScript is `checkColors` and
`checkElementAIPaletteDOM` in `checks.mjs`. The hue and saturation numbers
must stay the same on both sides. No `JS-PARITY` mark is needed.

The code is embedded in section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, use `puppeteer` or `playwright` for a live
page: read `getComputedStyle` and `getBoundingClientRect`, convert the colour
to HSL, and test the bands in section 4. For a file, use `scraper` with
`html5ever` and `cssparser`. The script cannot prove which stop a gradient
shows under the text, only that the declaration names the hue.

A runnable browser probe for the purple and cyan band tests:

```javascript
// ai-color-palette-probe.mjs — run: node ai-color-palette-probe.mjs <url>
// Needs playwright: npm i playwright. It reads computed colours and gradients.
import { chromium } from "playwright";

function rgbToHsl(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  const l = (max + min) / 2;
  if (max === min) return { h: 0, s: 0, l };
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  let h;
  if (max === r) h = (g - b) / d + (g < b ? 6 : 0);
  else if (max === g) h = (b - r) / d + 2;
  else h = (r - g) / d + 4;
  return { h: h * 60, s, l };
}
function parseRgb(s) {
  const m = /rgba?\(([^)]+)\)/.exec(s);
  if (!m) return null;
  const [r, g, b] = m[1].split(",").map((v) => parseFloat(v));
  return { r, g, b };
}
function chroma(c) { return Math.max(c.r, c.g, c.b) - Math.min(c.r, c.g, c.b); }

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const findings = await page.evaluate(({ rgbToHsl, parseRgb, chroma }) => {
  const out = [];
  for (const el of document.querySelectorAll("*")) {
    const cs = getComputedStyle(el);
    const text = parseRgb(cs.color);
    const size = parseFloat(cs.fontSize) || 0;
    const tag = el.tagName.toLowerCase();
    if (text && chroma(text) >= 50) {
      const { h, s } = rgbToHsl(text.r, text.g, text.b);
      const heading = ["h1", "h2", "h3"].includes(tag);
      const large = size >= 20 && s >= 0.3;
      if (h >= 260 && h <= 310 && (heading || large)) {
        out.push(`Purple/violet text on heading (${el.tagName}, hue ${h.toFixed(0)})`);
      }
    }
    const image = cs.backgroundImage;
    const stops = [...image.matchAll(/(?:#[0-9a-f]{3,8}|rgba?\([^)]*\))/gi)].map((m) => m[0]);
    const colors = stops.map((s) => parseRgb(s)).filter(Boolean);
    if (image.includes("gradient") && new Set(stops.map((s) => s.toLowerCase())).size >= 2) {
      for (const c of colors) {
        if (chroma(c) < 50) continue;
        const { h, s } = rgbToHsl(c.r, c.g, c.b);
        const purple = h >= 260 && h <= 310;
        const cyan = h >= 170 && h <= 197 && s >= 0.4;
        if (purple) out.push("Purple/violet gradient background");
        if (cyan) out.push("Cyan gradient background");
      }
    }
  }
  return [...new Set(out)];
}, { rgbToHsl, parseRgb, chroma });
console.log(JSON.stringify({ check: "ai-color-palette", status: findings.length ? "fail" : "pass", findings }, null, 2));
await browser.close();
```

The probe skips the size, blur, alpha, opacity, neon-ink, and DESIGN.md gates
and the two-tell holding rule, so it over-reports small or faded gradients.
It also skips `painted_at_capture` (`unpainted_for` with `PaintGate::Box`),
the `scoped_ignore_active` vote filter, and the release-side `rule_ok`
check.

## 9. Limits

- The hue bands are deliberate and do not read warm hues, greens, or sky
  blue. A violet-to-cyan ramp is the palette; a teal-only brand accent is not.
- A gradient with unreadable stops is not scored.
- A neon-ink finding alone is held, not reported.
- A declared DESIGN.md purple switches the purple forms off.
- SVG and native reads can name a hue, not a rendered gradient.
- The blur compared against 24 px is the widest `blur()` radius in the
  element's `filter` and every ancestor `filter` (`em` and `rem` read at
  16 px). `backdrop-filter` is not read: it blurs what sits behind the
  element, while the element's own background paints on top, sharp. 24 px is
  a ceiling: at or past it the gradient is atmosphere and does not report.
- Visibility is read only from `display: none` and `visibility: hidden` or
  `collapse` up the ancestor chain. The inherited opacity product is not part
  of it: a scroll-reveal wrapper at opacity 0 still holds the content a
  visitor sees, so opacity is judged per element against the colour that
  element declares.
- A tell hue inside an ignored subtree casts no vote in the page tally. Its
  own held ink is still filtered at insertion by `scoped_ignore_active`, and
  release applies `rule_ok` for the extension's disabled rules.
- The file form needs both an accent hex and a matching `color:` or
  `gradient(...)` declaration. An accent hex alone does not report.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}`, `{D}`, and `{WS}` expand to word boundary, digit, and whitespace.

### Regex matcher

```rust
// crates/detect/src/regex_matchers.rs:1703-1723
re!(
    PURPLE_TEXT_RE,
    format!("{B}text-(?:purple|violet|indigo)-({D}+){B}")
);
re!(
    HEADING_CTX_RE,
    format!(
        "{B}{}(?:[2-9]{xl}|[3-9]{xl}){B}|<{h}[1-3]",
        ci("text-"),
        xl = ci("xl"),
        h = ci("h")
    )
);
re!(
    FROM_PURPLE_RE,
    format!("{B}from-(?:purple|violet|indigo)-({D}+){B}")
);
re!(
    TO_COLOR_RE,
    format!("{B}to-(?:purple|violet|indigo|blue|cyan|pink|fuchsia)-{D}+{B}")
);
```

```rust
// crates/detect/src/regex_matchers.rs:2629-2640
Matcher {
    id: "ai-color-palette",
    find_all: |l| all(&PURPLE_TEXT_RE, l),
    test: |_, line| HEADING_CTX_RE.is_match(line),
    fmt: |m, _| format!("{} on heading", m.whole()),
},
Matcher {
    id: "ai-color-palette",
    find_all: |l| all(&FROM_PURPLE_RE, l),
    test: |_, line| TO_COLOR_RE.is_match(line),
    fmt: |m, _| format!("{} gradient", m.whole()),
},
```

### Shared law (static and browser, text and Tailwind forms)

```rust
// crates/core/src/checks/rules.rs:989-1006
        if has_chroma(Some(&text_color), Some(50.0)) {
            let hue = get_hue(Some(&text_color));
            // Large type that is not a heading reports only when it reads as
            // purple: a muted lavender-gray subtitle measures violet and reads
            // as neutral secondary text.
            let large_and_saturated = opts.font_size >= 20.0
                && lightness_saturation(&text_color).1 >= PURPLE_LARGE_TEXT_MIN_SATURATION;
            if hue >= 260.0 && hue <= 310.0 && (is_heading_123(tag) || large_and_saturated) {
                findings.push(RuleHit::new(
                    "ai-color-palette",
                    format!(
                        "Purple/violet text ({}) on heading",
                        color_to_hex(Some(&text_color))
                    ),
                ));
            }
        }
```

```rust
// crates/core/src/checks/rules.rs:1050-1063
        if let Some(p) = TW_PURPLE_TEXT.find(class_str) {
            if is_heading_123(tag) || TW_TEXT_XL.is_match(class_str) {
                findings.push(RuleHit::new(
                    "ai-color-palette",
                    format!("{} on heading", p.as_str()),
                ));
            }
        }
        if TW_FROM_PURPLE.is_match(class_str) && TW_TO_PURPLE.is_match(class_str) {
            findings.push(RuleHit::new(
                "ai-color-palette",
                "Purple/violet gradient (Tailwind)".to_string(),
            ));
        }
```

```rust
// crates/core/src/checks/rules.rs:540-553
re!(TW_PURPLE_TEXT, format!(r"{B}text-(?:purple|violet|indigo)-{D}+{B}"));
re!(TW_TEXT_XL, format!(r"{B}text-(?:[2-9]xl){B}"));
re!(
    TW_FROM_PURPLE,
    format!(r"{B}from-(?:purple|violet|indigo)-{D}+{B}")
);
re!(
    TW_TO_PURPLE,
    format!(r"{B}to-(?:purple|violet|indigo|blue|cyan|pink|fuchsia)-{D}+{B}")
);
```

With `{B}` = ASCII word boundary and `{D}` = `[0-9]`:
`TW_PURPLE_TEXT` is `\btext-(?:purple|violet|indigo)-[0-9]+\b`,
`TW_TEXT_XL` is `\btext-(?:[2-9]xl)\b`,
`TW_FROM_PURPLE` is `\bfrom-(?:purple|violet|indigo)-[0-9]+\b`, and
`TW_TO_PURPLE` is
`\bto-(?:purple|violet|indigo|blue|cyan|pink|fuchsia)-[0-9]+\b`. The text
engine's regex matchers in section 10 of this file (`PURPLE_TEXT_RE`,
`HEADING_CTX_RE`, `FROM_PURPLE_RE`, `TO_COLOR_RE`) are the same shapes read
from source text.

```rust
// crates/core/src/checks/rules.rs:933-950
pub fn is_purple_palette_finding(id: &str, snippet: &str) -> bool {
    if id != "ai-color-palette" {
        return false;
    }
    let lower = snippet.to_ascii_lowercase();
    lower.contains("purple") || lower.contains("violet") || lower.contains("indigo")
}

pub fn is_declared_purple(c: &Rgba) -> bool {
    if !has_chroma(Some(c), Some(30.0)) {
        return false;
    }
    let hue = get_hue(Some(c));
    (250.0..=320.0).contains(&hue)
}
```

`PURPLE_LARGE_TEXT_MIN_SATURATION` is `0.3` (`rules.rs:954`). The DESIGN.md
switch uses `is_purple_palette_finding` to turn the purple forms off.

### Static file scan

```rust
// crates/core/src/checks/html_patterns.rs:721-731
    // --- Color ---
    if PURPLE_HEX_RE.is_match(style_text) {
        if let Some(pm) = PURPLE_TEXT_RE.find(style_text) {
            let idx = advance_utf16(style_text, pm.start(), 1);
            findings.push(pf(
                "ai-color-palette",
                "Purple/violet accent colors detected".to_string(),
                enclosing_css_selector(style_text, idx),
            ));
        }
    }
```

`PURPLE_HEX_RE` matches the nine stock accent hexes `7c3aed`, `8b5cf6`,
`a855f7`, `9333ea`, `7e22ce`, `6d28d9`, `6366f1`, `764ba2`, `667eea`.

```rust
// crates/core/src/checks/html_patterns.rs:370-392
pub const PURPLE_ACCENT_HEXES: [&str; 9] = [
    "7c3aed", "8b5cf6", "a855f7", "9333ea", "7e22ce", "6d28d9", "6366f1", "764ba2", "667eea",
];
fn ci_alt(alts: &str) -> String {
    alts.split('|').map(ci).collect::<Vec<_>>().join("|")
}
static PURPLE_HEX_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"#(?:{}){B}",
        ci_alt(&PURPLE_ACCENT_HEXES.join("|"))
    ))
    .expect("PURPLE_HEX_RE")
});
static PURPLE_TEXT_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"(?:(?:^|;){WS}*{color}{WS}*:{WS}*(?:{DOT}*?)(?:#(?:{a}))|{gradient}{DOT}*?#(?:{b}))",
        color = ci("color"),
        gradient = ci("gradient"),
        a = ci_alt("7c3aed|8b5cf6|a855f7|9333ea|7e22ce|6d28d9"),
        b = ci_alt("7c3aed|8b5cf6|a855f7|764ba2|667eea")
    ))
    .expect("PURPLE_TEXT_RE")
});
```

This `PURPLE_TEXT_RE` is the file form's second test. The first test is
`PURPLE_HEX_RE`. The file form reports only when both match. The matcher of
the same name in `crates/detect/src/regex_matchers.rs` is a different regex:
it reads a `text-purple|violet|indigo-<shade>` class.

### Browser adapter (gradient and neon-ink forms)

```rust
// crates/core/src/browser/element_checks.rs:4239-4271
const AI_PALETTE_CYAN_HUES: std::ops::RangeInclusive<f64> = 170.0..=197.0;
const AI_PALETTE_CYAN_MIN_SATURATION: f64 = 0.4;
const AI_PALETTE_PURPLE_HUES: std::ops::RangeInclusive<f64> = 260.0..=310.0;
const AI_PALETTE_BRIDGE_HUES: std::ops::Range<f64> = 197.0..260.0;

impl TellHue {
    pub(crate) fn of_hue(hue: f64) -> Option<TellHue> {
        if AI_PALETTE_CYAN_HUES.contains(&hue) {
            Some(TellHue::Cyan)
        } else if AI_PALETTE_PURPLE_HUES.contains(&hue) {
            Some(TellHue::Purple)
        } else {
            None
        }
    }

    pub(crate) fn of(c: &Rgba) -> Option<TellHue> {
        match TellHue::of_hue(get_hue(Some(c)))? {
            TellHue::Cyan if lightness_saturation(c).1 < AI_PALETTE_CYAN_MIN_SATURATION => None,
            band => Some(band),
        }
    }
    fn label(self) -> &'static str {
        match self {
            TellHue::Cyan => "Cyan",
            TellHue::Purple => "Purple/violet",
        }
    }
}
```

```rust
// crates/core/src/browser/element_checks.rs:4304-4324
pub fn check_element_ai_palette_dom(
    dom: &dyn Dom,
    el: ElId,
    design_system: Option<&DesignSystemConfig>,
) -> AiPaletteReading {
    let mut reading = AiPaletteReading::default();
    if element_rect(dom, el).is_none() || !ai_palette_is_visible(dom, el) {
        return reading;
    }
    if let Some((tell, hit)) = ai_palette_gradient_hit(dom, el, design_system) {
        reading.tells.push(tell);
        reading.hits.push(hit);
    }
    if let Some((tell, hit)) = ai_palette_text_hit(dom, el, design_system) {
        reading.tells.push(tell);
        reading.ink = Some(hit);
    }
    reading
}
```

The gradient half `ai_palette_gradient_hit` reads the constants below, defines
visibility and blur, and scores a gradient whose in-band stops are at least
half of its painted stops under a 24 px blur ceiling. When the in-band stops
span both purple and cyan, `tell` keeps the first in-band stop's band, so the
finding label is the first in-band stop's hue band. The ink half
`ai_palette_text_hit` applies `AI_PALETTE_MIN_TEXT_CHARS = 2`, the
alpha-times-opacity floor, the channel-spread floor of 80, the code-token
skip, and the dark-ground luminance test, and returns `reading.ink` to be
held by the page pass.

```rust
// crates/core/src/browser/element_checks.rs:4134-4187
/// The neon-text half: a run of glyphs the element paints itself, in band,
/// on a dark surface. SVG geometry, icon wrappers and spacer characters
/// inherit `color` without painting text, and one glyph is a texture.
fn ai_palette_text_hit(
    dom: &dyn Dom,
    el: ElId,
    design_system: Option<&DesignSystemConfig>,
) -> Option<(TellHue, RuleHit)> {
    if dom.namespace_uri(el) == SVG_NS {
        return None;
    }
    // The concatenated direct text, not the longest single node: a
    // typewriter or split-text hero puts every glyph in its own text node
    // and still paints the whole word.
    let text = direct_text(dom, el);
    if utf16_len(js::trim(&text)) < AI_PALETTE_MIN_TEXT_CHARS {
        return None;
    }
    if is_highlighted_code_token(dom, el) {
        return None;
    }
    let tc = parse_rgb_or_any(&dom.style(el, "color"))
        .filter(|c| !is_declared_design_color(design_system, c))?;
    if tc.alpha_or_one() * own_opacity(dom, el) < AI_PALETTE_MIN_STOP_ALPHA {
        return None;
    }
    if !has_chroma(Some(&tc), Some(80.0)) {
        return None;
    }
    let tell = TellHue::of(&tc)?;
    let parent = dom.parent(el);
    let parent_bg_info = match parent {
        Some(p) => resolve_background_info(dom, p),
        None => BackgroundInfo {
            color: None,
            unresolved: false,
        },
    };
    let mut effective_bg = parent_bg_info.color;
    if effective_bg.is_none() && !parent_bg_info.unresolved {
        effective_bg = gradient_ancestor_average(dom, parent);
    }
    let bg = effective_bg?;
    if relative_luminance(&bg) >= 0.1 {
        return None;
    }
    Some((
        tell,
        RuleHit::new(
            "ai-color-palette",
            format!("{} neon text on dark background", tell.label()),
        ),
    ))
}
```

```rust
// crates/foundation/src/color.rs:215-227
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
```

```rust
// crates/core/src/browser/background.rs:30-35
/// JS `{ color, unresolved }` from resolveBackgroundInfo.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct BackgroundInfo {
    pub color: Option<Rgba>,
    pub unresolved: bool,
}
```

```rust
// crates/core/src/browser/background.rs:108-130
/// JS: checks.mjs#resolveBackgroundInfo(el, win, customPropMap) in browser mode.
pub fn resolve_background_info(dom: &dyn Dom, el: ElId) -> BackgroundInfo {
    resolve_background_info_skipping_images(dom, el, &|_| false)
}

/// [`resolve_background_info`] with the background images of the boxes
/// `skip_image` names read as `none`. The SAFE_TAGS text path uses it for an
/// icon on the link or its list item: the walk gives up on any raster image,
/// and an external-link mark or an arrow bullet is not the surface the words
/// are read against.
pub fn resolve_background_info_skipping_images(
    dom: &dyn Dom,
    el: ElId,
    skip_image: &dyn Fn(ElId) -> bool,
) -> BackgroundInfo {
    let query = Query {
        skip_image,
        min_fill_alpha: LEGACY_MIN_FILL_ALPHA,
        text: None,
        font_size: None,
    };
    walk_surface(dom, el, &query).info
}
```

```rust
// crates/core/src/browser/element_checks.rs:3611-3637
/// The gradient-ancestor average color the glow / AI-palette checks fall
/// back to (JS: the `while (cur ...)` loops in checkElementGlowDOM and
/// checkElementAIPaletteDOM). `{ r, g, b }` without an alpha, as in the JS.
fn gradient_ancestor_average(dom: &dyn Dom, start: Option<ElId>) -> Option<Rgba> {
    let mut cur = start;
    while let Some(c) = cur {
        let bg_image = dom.style(c, "backgroundImage");
        let grad = parse_gradient_colors(Some(&bg_image));
        if !grad.is_empty() {
            let (mut r, mut g, mut b) = (0.0f64, 0.0f64, 0.0f64);
            for col in &grad {
                r += col.r;
                g += col.g;
                b += col.b;
            }
            let n = grad.len() as f64;
            return Some(Rgba {
                r: math_round(r / n),
                g: math_round(g / n),
                b: math_round(b / n),
                a: None,
            });
        }
        cur = dom.parent(c);
    }
    None
}
```

`walk_surface`, behind `resolve_background_info`, climbs from the box, skips
`display: contents` boxes, composites each translucent fill above alpha 0.1
(`LEGACY_MIN_FILL_ALPHA`) over the first opaque fill (or the white canvas),
and returns `unresolved: true` when a fill or a top picture cannot be read;
with no text box in the query it does not sample gradients. `has_chroma(c,
t)` is `max(r, g, b) - min(r, g, b) >= t`; `direct_text` is the element's own
text nodes joined; `utf16_len` counts UTF-16 code units; `parse_rgb_or_any`
reads an `rgb()`/`rgba()` value or a named or hex colour;
`browser_colors_close` compares two colours per channel, on a 0 to 255
scale, and is true when the largest absolute difference over the Red, Green,
and Blue channels is 6 or less (`DESIGN_COLOR_TOLERANCE` = 6.0).
`is_declared_design_color` is true when a design system declares at least one
allowed colour whose channels each sit within that tolerance of the colour.
With no design system, or with one that declares no colours, it is false.

```rust
// crates/core/src/browser/driver.rs:278-281
pub fn browser_colors_close(a: &crate::color::Rgba, b: &crate::color::Rgba) -> bool {
    crate::js::math_max3((a.r - b.r).abs(), (a.g - b.g).abs(), (a.b - b.b).abs())
        <= DESIGN_COLOR_TOLERANCE
}
```

```rust
// crates/core/src/browser/element_checks.rs:4215-4223
fn is_declared_design_color(ds: Option<&DesignSystemConfig>, c: &Rgba) -> bool {
    let Some(ds) = ds else { return false };
    if !ds.has_colors {
        return false;
    }
    ds.allowed_colors
        .iter()
        .any(|allowed| browser_colors_close(c, allowed))
}
```

```rust
// crates/core/src/browser/element_checks.rs:3759-3774
/// A stop painting under this much alpha is a tint over whatever sits behind
/// it, not a palette decision (Tailwind's `/5` and `/10` fills, 0.13 washes).
const AI_PALETTE_MIN_STOP_ALPHA: f64 = 0.15;
/// A gradient of one colour whose every stop keeps this much alpha or more
/// is that colour laid flat, not a fade.
const AI_PALETTE_SAME_COLOUR_FADE_MIN_ALPHA: f64 = 0.75;
/// Past this blur radius a gradient is atmosphere: no edge and no hue
/// survives it as something a visitor reads as a color choice.
const AI_PALETTE_MAX_BLUR_PX: f64 = 24.0;
/// A gradient needs a surface. Hairline rails, 1x2px underline dots and
/// zero-boxed nav chrome paint no palette however they are declared.
const AI_PALETTE_MIN_GRADIENT_SIDE: f64 = 8.0;
const AI_PALETTE_MIN_GRADIENT_AREA: f64 = 256.0;
/// A shorter run of glyphs is a texture or a spacer, not neon type.
const AI_PALETTE_MIN_TEXT_CHARS: usize = 2;
```

```rust
// crates/core/src/browser/element_checks.rs:3822-3851
/// The visibility model both halves of the rule use. It climbs the ancestor
/// chain for the switches that hide a subtree outright and deliberately
/// leaves out the inherited opacity product: opacity is judged per element
/// against the color that element declares.
pub fn ai_palette_is_visible(dom: &dyn Dom, el: ElId) -> bool {
    let mut cur = Some(el);
    while let Some(c) = cur {
        if dom.style(c, "display") == "none" {
            return false;
        }
        let visibility = js::to_lower_case(&dom.style(c, "visibility"));
        if visibility == "hidden" || visibility == "collapse" {
            return false;
        }
        cur = dom.parent(c);
    }
    true
}

/// The element's own `opacity`, defaulting to 1 when the style is absent.
fn own_opacity(dom: &dyn Dom, el: ElId) -> f64 {
    let raw = dom.style(el, "opacity");
    if raw.is_empty() {
        return 1.0;
    }
    let v = parse_float(&raw);
    if v.is_finite() {
        v.clamp(0.0, 1.0)
    } else {
        1.0
    }
}
```

```rust
// crates/core/src/browser/element_checks.rs:3866-3902
/// The widest `blur()` radius in a filter-shaped value, in px.
pub(crate) fn blur_radius_px(value: &str) -> f64 {
    let mut widest = 0.0f64;
    for m in BLUR_FN_RE.captures_iter(value) {
        let n = parse_float(m.get(1).map(|g| g.as_str()).unwrap_or(""));
        if !n.is_finite() {
            continue;
        }
        let unit = js::to_lower_case(m.get(2).map(|g| g.as_str()).unwrap_or("px"));
        let px = if unit == "rem" || unit == "em" {
            n * 16.0
        } else {
            n
        };
        if px > widest {
            widest = px;
        }
    }
    widest
}

/// The blur that reaches this element's own paint: its `filter` plus every
/// ancestor `filter`, because a blurred wrapper blurs the whole subtree it
/// renders. `backdrop-filter` is deliberately not read here: it blurs what
/// sits behind the element, and the element's own background paints on top
/// of that, sharp.
pub(crate) fn ai_palette_blur_px(dom: &dyn Dom, el: ElId) -> f64 {
    let mut widest = 0.0f64;
    let mut cur = Some(el);
    while let Some(c) = cur {
        let px = blur_radius_px(&dom.style(c, "filter"));
        if px > widest {
            widest = px;
        }
        cur = dom.parent(c);
    }
    widest
}
```

```rust
// crates/core/src/browser/element_checks.rs:3940-4054
/// The gradient half of the rule: a surface whose ramp is mostly violet or
/// cyan. Stops that paint nothing (too transparent, flat repeats of one
/// color) and surfaces nobody sees (hairlines, heavy blur, covered by an
/// image) never reach the hue test.
fn ai_palette_gradient_hit(
    dom: &dyn Dom,
    el: ElId,
    design_system: Option<&DesignSystemConfig>,
) -> Option<(TellHue, RuleHit)> {
    let bg_image = dom.style(el, "backgroundImage");
    let stops = parse_gradient_colors(Some(&bg_image));
    if stops.len() < 2 {
        return None;
    }
    // Stops that repeat one color exactly are a flat fill written as a
    // gradient. Alpha is part of "one color": a same-hue fade to transparent
    // is a real ramp, and it is how a glow blob is usually written.
    let first = stops[0];
    if stops.iter().all(|c| {
        c.r == first.r
            && c.g == first.g
            && c.b == first.b
            && c.alpha_or_one() == first.alpha_or_one()
    }) {
        return None;
    }
    // One colour fading only a little still reads as that flat colour over
    // what lies behind; the ramp a glow blob draws runs down toward
    // transparent.
    if stops.iter().all(|c| c.r == first.r && c.g == first.g && c.b == first.b)
        && stops.iter().all(|c| c.alpha_or_one() >= AI_PALETTE_SAME_COLOUR_FADE_MIN_ALPHA)
    {
        return None;
    }
    let rect = element_rect(dom, el)?;
    if rect.width.min(rect.height) < AI_PALETTE_MIN_GRADIENT_SIDE
        || rect.width * rect.height < AI_PALETTE_MIN_GRADIENT_AREA
    {
        return None;
    }
    if ai_palette_blur_px(dom, el) >= AI_PALETTE_MAX_BLUR_PX {
        return None;
    }
    if gradient_occluded_by_media_child(dom, el, &rect) {
        return None;
    }
    // What the box shows at rest: a hover wipe drawn as two hard stops on a
    // tile twice the box's width shows one of its colours, a flat fill. The
    // samples read every layer over the whole border box, so a layer clipped
    // to the padding or content box is not measured. Where the geometry
    // cannot be read, the stops decide as before.
    let clip = dom.style(el, "backgroundClip");
    let clipped_to_border_box = clip.is_empty() || clip.split(',').all(|c| js::trim(c) == "border-box");
    if clipped_to_border_box {
        if let UnderText::Paint(samples) = own_gradient_under(dom, el, &rect) {
            if samples_are_one_colour(&samples) {
                return None;
            }
        }
    }
    let opacity = own_opacity(dom, el);
    let mut painted = 0usize;
    let mut in_band = 0usize;
    let mut bridge = 0usize;
    let mut tell: Option<TellHue> = None;
    let mut purple = false;
    let mut painted_stops: Vec<Rgba> = Vec::new();
    for c in &stops {
        // A stop DESIGN.md declares was picked; it is not the default
        // palette and takes no part in the count.
        if is_declared_design_color(design_system, c) {
            continue;
        }
        if c.alpha_or_one() * opacity < AI_PALETTE_MIN_STOP_ALPHA {
            continue;
        }
        if !has_chroma(Some(c), Some(50.0)) {
            continue;
        }
        painted += 1;
        painted_stops.push(*c);
        if let Some(band) = TellHue::of(c) {
            in_band += 1;
            purple |= band == TellHue::Purple;
            if tell.is_none() {
                tell = Some(band);
            }
        } else if AI_PALETTE_BRIDGE_HUES.contains(&get_hue(Some(c))) {
            bridge += 1;
        }
    }
    let tell = tell?;
    if is_fade_strip_on_own_fill(dom, el, &rect, &stops, &painted_stops) {
        return None;
    }
    // One stop grazing a band edge inside an otherwise warm or brand ramp is
    // that ramp's accident, not a violet-to-cyan palette.
    if in_band * 2 < painted {
        return None;
    }
    // Cyan collides with brand teals and greens, so a cyan ramp needs more
    // than half its stops. A tie stands only where the other stops are the
    // blues between the two bands, the stock blue-to-cyan ramp.
    if !purple && in_band * 2 == painted && bridge < painted - in_band {
        return None;
    }
    Some((
        tell,
        RuleHit::new(
            "ai-color-palette",
            format!("{} gradient background", tell.label()),
        ),
    ))
}
```

```rust
// crates/core/src/browser/element_checks.rs:4065-4085
/// Whether a gradient only fades the box's own fill in at an edge: every
/// stop that paints colour is the box's opaque `background-color`, and that
/// colour shows at half or more of the points sampled over the box.
fn is_fade_strip_on_own_fill(dom: &dyn Dom, el: ElId, rect: &Rect, stops: &[Rgba], painted: &[Rgba]) -> bool {
    let near = |a: &Rgba, b: &Rgba| {
        (a.r - b.r).abs() < RAMP_MIN_CHANNEL_DELTA
            && (a.g - b.g).abs() < RAMP_MIN_CHANNEL_DELTA
            && (a.b - b.b).abs() < RAMP_MIN_CHANNEL_DELTA
    };
    let Some(fill) = parse_any_color(Some(&dom.style(el, "backgroundColor"))) else {
        return false;
    };
    if fill.alpha_or_one() < 1.0 || painted.is_empty() || stops.iter().any(|c| c.alpha_or_one() < 1.0) {
        return false;
    }
    if !painted.iter().all(|c| near(c, &fill)) {
        return false;
    }
    let UnderText::Paint(samples) = own_gradient_under(dom, el, rect) else {
        return false;
    };
    let on_fill = samples.iter().filter(|c| c.alpha_or_one() >= 1.0 && near(c, &fill)).count();
    !samples.is_empty() && on_fill * 2 >= samples.len()
}
```

```rust
// crates/core/src/checks/gradient_geometry.rs:750-775
/// The sample points inside a text box. Three rows, at a sixth, a half and
/// five sixths of its height, keep off the top and bottom edges, where a
/// rule or an underline sits. Five columns: a sixth, a half and five sixths
/// of its width, and both ends of the line, half a pixel in so a text box
/// that ends where its painting box ends still lands inside it. A long line
/// over a horizontal gradient is read where its first and last words sit.
fn sample_points(text: &Box2) -> Vec<(f64, f64)> {
    let inset = (text.w / 2.0).min(0.5);
    let xs = [
        text.x + inset,
        text.x + text.w / 6.0,
        text.x + text.w * 0.5,
        text.x + text.w * 5.0 / 6.0,
        text.x + text.w - inset,
    ];
    let mut points = Vec::with_capacity(15);
    for fy in [1.0 / 6.0, 0.5, 5.0 / 6.0] {
        for x in xs {
            points.push((x, text.y + text.h * fy));
        }
    }
    points
}

/// Alpha below which a sample paints nothing a reader could see.
const CLEAR_ALPHA: f64 = 0.005;
```

`gradient_paint_under_text` samples the box's own background layers (every
layer a gradient or `none`) at a grid of points inside the given box, layers
them the way the browser does, and returns `Paint(samples)` when the geometry
is readable and at least one sample paints, `Misses` when none does, and
`Unknown` when a layer cannot be read. `own_gradient_under` hands it the
box's own background geometry, and `samples_are_one_colour` decides whether
those samples read as one flat fill.

```rust
// crates/core/src/checks/gradient_geometry.rs:61-71
/// What a box's gradient layers paint inside a text box.
pub enum UnderText {
    /// The colour, possibly translucent, at each sample point.
    Paint(Vec<Rgba>),
    /// No layer paints under any sample point: the gradient is not a
    /// background of this text.
    Misses,
    /// The geometry or a layer could not be read.
    Unknown,
}
```

```rust
// crates/core/src/browser/element_checks.rs:2386-2407
/// What `node`'s own gradient layers paint inside `text`, from its computed
/// background geometry ([`geo::gradient_paint_under_text`]).
pub(crate) fn own_gradient_under(dom: &dyn Dom, node: ElId, text: &Rect) -> UnderText {
    let rect = dom.rect(node);
    let px = |prop: &str| style_px(dom, node, prop);
    let paint = PaintBox {
        border_box: Box2::new(rect.left, rect.top, rect.width, rect.height),
        border: [
            px("borderTopWidth"),
            px("borderRightWidth"),
            px("borderBottomWidth"),
            px("borderLeftWidth"),
        ],
        padding: [px("paddingTop"), px("paddingRight"), px("paddingBottom"), px("paddingLeft")],
    };
    let image = dom.style(node, "backgroundImage");
    let size = dom.style(node, "backgroundSize");
    let position = dom.style(node, "backgroundPosition");
    let shorthand = dom.style(node, "background");
    let layers = BackgroundLayers { image: &image, size: &size, position: &position, shorthand: &shorthand };
    gradient_paint_under_text(&layers, &paint, &Box2::new(text.left, text.top, text.width, text.height))
}
```

```rust
// crates/core/src/browser/element_checks.rs:2409-2421
/// Whether the painted samples show one colour: every sample within
/// [`RAMP_MIN_CHANNEL_DELTA`] of the first on every channel, alpha included.
fn samples_are_one_colour(samples: &[Rgba]) -> bool {
    let Some(first) = samples.first() else {
        return false;
    };
    samples.iter().all(|c| {
        (c.r - first.r).abs() < RAMP_MIN_CHANNEL_DELTA
            && (c.g - first.g).abs() < RAMP_MIN_CHANNEL_DELTA
            && (c.b - first.b).abs() < RAMP_MIN_CHANNEL_DELTA
            && (c.alpha_or_one() - first.alpha_or_one()).abs() * 255.0 < RAMP_MIN_CHANNEL_DELTA
    })
}
```

`RAMP_MIN_CHANNEL_DELTA` is `12.0`. A direct media child occludes the gradient
(`gradient_occluded_by_media_child`) when an `img`, `video`, `canvas`,
`picture`, or `object` child covers the whole box within 1 px, is itself
switched on (display not `none`, visibility not `hidden` or `collapse`,
opacity 0.95 or more), and its `object-fit` is empty, `fill`, or `cover`
(`contain` and `scale-down` letterbox, so the gradient still shows).

```rust
// crates/core/src/browser/element_checks.rs:3778-3813
/// Elements that paint their own pixels over a parent's background.
const OPAQUE_MEDIA_TAGS: [&str; 5] = ["img", "video", "canvas", "picture", "object"];

/// `object-fit` values that fill the box. `contain` and `scale-down`
/// letterbox, so the gradient underneath still shows.
fn object_fit_covers(value: &str) -> bool {
    let v = js::to_lower_case(js::trim(value));
    v.is_empty() || v == "fill" || v == "cover"
}

/// The element whose `object-fit` decides a media child's coverage.
/// `<picture>` is a wrapper: it renders through the `<img>` it holds and
/// `object-fit` never applies to the wrapper, so reading the wrapper's
/// computed `fill` would count a letterboxed image as full coverage. A
/// `<picture>` holding no image paints nothing.
fn media_fit_host(dom: &dyn Dom, el: ElId) -> Option<ElId> {
    if tag_lower(dom, el) != "picture" {
        return Some(el);
    }
    dom.children(el)
        .into_iter()
        .find(|&c| tag_lower(dom, c) == "img")
}

/// A media child hides what is behind it only while it is itself switched on
/// and effectively opaque.
fn media_child_paints(dom: &dyn Dom, el: ElId) -> bool {
    if dom.style(el, "display") == "none" {
        return false;
    }
    let visibility = js::to_lower_case(&dom.style(el, "visibility"));
    if visibility == "hidden" || visibility == "collapse" {
        return false;
    }
    own_opacity(dom, el) >= 0.95
}
```

```rust
// crates/core/src/browser/element_checks.rs:3904-3934
/// True when a direct child paints over the whole box: the placeholder
/// gradient behind a `position: absolute; inset: 0; object-fit: cover`
/// image is never seen, so its stops are not the page's palette.
fn gradient_occluded_by_media_child(dom: &dyn Dom, el: ElId, rect: &Rect) -> bool {
    for child in dom.children(el) {
        if !OPAQUE_MEDIA_TAGS.contains(&tag_lower(dom, child).as_str()) {
            continue;
        }
        let Some(fit_host) = media_fit_host(dom, child) else {
            continue;
        };
        if !object_fit_covers(&dom.style(fit_host, "objectFit")) {
            continue;
        }
        if !media_child_paints(dom, child) {
            continue;
        }
        let Some(cr) = element_rect(dom, child) else {
            continue;
        };
        let slack = 1.0;
        if cr.left <= rect.left + slack
            && cr.top <= rect.top + slack
            && cr.right >= rect.right - slack
            && cr.bottom >= rect.bottom - slack
        {
            return true;
        }
    }
    false
}
```

```rust
// crates/core/src/browser/element_checks.rs:4087-4132
/// A syntax highlighter's token: text in a monospace face whose spaces are
/// kept (`pre`, `pre-wrap` or `break-spaces`; `pre-line` collapses them, as
/// prose does), set inline beside at least one other inline run, or the
/// parent's own text, in a different colour. The colours come from the
/// language, not a palette. A one-colour terminal line on a neon hero is not
/// a highlighted sample and is still read, and so is one whose other run
/// paints nothing (hidden, transparent or at opacity 0).
fn is_highlighted_code_token(dom: &dyn Dom, el: ElId) -> bool {
    if !crate::checks::text_rules::is_monospace_family(&dom.style(el, "fontFamily")) {
        return false;
    }
    if !matches!(dom.style(el, "whiteSpace").as_str(), "pre" | "pre-wrap" | "break-spaces") {
        return false;
    }
    let inline = |node: ElId| dom.style(node, "display").starts_with("inline");
    if !inline(el) {
        return false;
    }
    let Some(own) = parse_rgb_or_any(&dom.style(el, "color")) else { return false };
    let Some(parent) = dom.parent(el) else { return false };
    let differs = |node: ElId| {
        parse_rgb_or_any(&dom.style(node, "color")).is_some_and(|c| {
            (c.r - own.r).abs() + (c.g - own.g).abs() + (c.b - own.b).abs() > 24.0
                || (c.alpha_or_one() - own.alpha_or_one()).abs() > 0.1
        })
    };
    if !js::trim(&direct_text(dom, parent)).is_empty() && differs(parent) {
        return true;
    }
    let paints = |node: ElId| {
        !matches!(dom.style(node, "visibility").as_str(), "hidden" | "collapse")
            && own_opacity(dom, node) > 0.0
            && parse_rgb_or_any(&dom.style(node, "color")).is_some_and(|c| c.alpha_or_one() > 0.0)
    };
    dom.children(parent).into_iter().any(|sib| {
        sib != el
            && inline(sib)
            && !js::trim(&dom.text_content(sib)).is_empty()
            && paints(sib)
            && differs(sib)
    })
}
```

```rust
// crates/core/src/browser/driver.rs:2933-2940, 3109-3118
    // The AI palette is read over the whole page: neon ink on a near-black
    // ground waits here until a second tell hue turns up somewhere, so one
    // deliberate accent stays an accent (REN-405).
    let mut palette_tells: Vec<ec::TellHue> = Vec::new();
    // ...
    let mut palette_ink: Vec<(ElId, BrowserFinding)> = Vec::new();
```

```rust
// crates/core/src/browser/driver.rs:2990-3006
        let palette_painted = (!palette.tells.is_empty() || palette.ink.is_some())
            && super::painted::unpainted_for(dom, el, super::painted::PaintGate::Box).is_none();
        // An ignored subtree gets no vote in the page-wide reading.
        if palette_painted && !scoped_ignore_active(dom, el, "ai-color-palette") {
            palette_tells.extend(palette.tells.iter().copied());
        }
        if palette_painted {
            if let Some(ink) = palette.ink {
                palette_ink.push((el, BrowserFinding::new(ink.id, ink.snippet)));
            }
        }
```

```rust
// crates/core/src/browser/driver.rs:3109-3118
    // Two different tell hues on one page is the palette; one is an accent.
    if palette_tells.iter().any(|t| *t == ec::TellHue::Cyan)
        && palette_tells.iter().any(|t| *t == ec::TellHue::Purple)
    {
        for (el, finding) in palette_ink {
            if rule_ok(&finding.type_) {
                add_browser_findings(dom, &mut groups, el, vec![finding]);
            }
        }
    }
```

```rust
// crates/core/src/browser/driver.rs:2926
    let rule_ok = |id: &str| disabled.is_empty() || !disabled.iter().any(|d| d == id);
```

`rule_ok` is true when the extension's disabled-rule list is empty or does
not hold the rule id. `add_browser_findings` (below) filters each finding
through `scoped_ignore_active` again, so a held ink inside an ignored subtree
is dropped at insertion.

```rust
// crates/core/src/browser/driver.rs:16-34
/// JS: checks.mjs#scopedIgnoreActive(el, ruleId)
pub fn scoped_ignore_active(dom: &dyn Dom, el: ElId, rule_id: &str) -> bool {
    let rule = crate::js::to_lower_case(rule_id);
    // Handle 0 is JS null (a missing document.body): the walk never runs.
    let mut cur = if el == 0 { None } else { Some(el) };
    while let Some(c) = cur {
        if let Some(attr) = dom.attr(c, "data-impeccable-ignore") {
            let lowered = crate::js::to_lower_case(crate::js::trim(&attr));
            let rules: Vec<&str> = SPLIT_RE
                .split(&lowered)
                .filter(|s| !s.is_empty())
                .collect();
            if rules.is_empty() || rules.contains(&"*") || rules.contains(&rule.as_str()) {
                return true;
            }
        }
        cur = dom.parent(c);
    }
    false
}
```

`SPLIT_RE` splits on whitespace and commas. Thus the walk returns true when
the element or an ancestor carries `data-impeccable-ignore` whose value is
empty, is `*`, or lists the rule id. The tell vote is skipped when that walk
is true.

```rust
// crates/core/src/browser/painted.rs:425-434
pub fn unpainted_for(dom: &dyn Dom, el: ElId, gate: PaintGate) -> Option<Unpainted> {
    match gate {
        // A 0x0 tracking pixel at opacity 0 shows no picture to bury.
        PaintGate::Raster => unpainted_at_capture(dom, el, OwnOpacity::Measured).or_else(|| no_area(dom, el)),
        PaintGate::Box => unpainted_at_capture(dom, el, OwnOpacity::Counts).or_else(|| no_area(dom, el)),
        PaintGate::Toggle => unpainted_at_capture(dom, el, OwnOpacity::Toggled).or_else(|| no_area(dom, el)),
        PaintGate::Text => unpainted_walk(dom, el, OwnOpacity::Counts, None, &mut Visible::floored_text())
            .or_else(|| no_text(dom, el))
            .or_else(|| no_font_size(dom, el))
            .or_else(|| no_area(dom, el)),
    }
}
```

```rust
// crates/core/src/browser/painted.rs:98-100, 1116-1138
/// The mask alpha under which a point of a box is not painted.
const MASKED_OUT_ALPHA: f64 = 0.2;

/// A box at most 1px on each axis that a clip or a two-axis overflow hides.
pub(crate) fn is_visually_hidden_box(dom: &dyn Dom, el: ElId) -> bool {
    let r = dom.rect(el);
    if !r.all_finite() || r.width > 1.0 || r.height > 1.0 {
        return false;
    }
    let clip_applies = matches!(dom.style(el, "position").as_str(), "absolute" | "fixed");
    (clip_applies && clipped_by_rect(Some(&dom.style(el, "clip"))))
        || clipped_by_inset(Some(&dom.style(el, "clipPath")))
        || clipped_by_inset(Some(&dom.style(el, "webkitClipPath")))
        || (r.width > 0.0
            && r.height > 0.0
            && hides_overflow(&dom.style(el, "overflowX"))
            && hides_overflow(&dom.style(el, "overflowY")))
}
```

```rust
// crates/core/src/browser/painted.rs:112-254 (mask_alpha_at, trimmed)
/// The alpha the `mask-image` on `el` leaves at document point `y` (or `x`
/// for a horizontal gradient), when the mask is a single `linear-gradient`
/// running along an axis, every stop a readable colour at a `px` or `%`
/// position or none. `None` for any other mask: the point is taken as painted.
fn mask_alpha_at(dom: &dyn Dom, el: ElId, x: f64, y: f64) -> Option<f64> {
    let image = {
        let m = dom.style(el, "maskImage");
        if matches!(js::trim(&m), "" | "none") { dom.style(el, "webkitMaskImage") } else { m }
    };
    let image = js::trim(&image);
    let args = image.strip_prefix("linear-gradient(")?.strip_suffix(')')?;
    if args.contains("gradient(") || args.contains("url(") {
        return None;
    }
    /* direction, stops, and the interpolated alpha at (x, y) */
}
```

A mask alpha under `MASKED_OUT_ALPHA` at the centre of the text, multiplied
over the element and each ancestor, makes the box `MaskedOut`. A box at most
1.0 px on each axis with a removing clip or a two-axis hidden overflow makes
it `VisuallyHidden`.

For the palette, `PaintGate::Box` counts the element's own opacity
(`OwnOpacity::Counts`) and adds the `no_area` test. `painted_at_capture` is
therefore true when this predicate returns `None`.

Each painted, non-ignored element votes its tell hues into `palette_tells`
and pushes its held ink into `palette_ink`. The gate above releases the held
ink only when the page holds at least one cyan tell and at least one purple
tell; one hue alone leaves the ink unreported.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/browser/element_checks.rs`,
`crates/core/src/checks/html_patterns.rs`,
`crates/detect/src/regex_matchers.rs`,
`crates/foundation/src/color.rs`.
