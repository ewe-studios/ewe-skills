> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Colorize

Colorize introduces color as hierarchy, meaning, and atmosphere. It preserves
confirmed brand and semantic conventions. It does not replace the visual world
under the guise of coloring it.

## Use it when

- The task is to add, tune, or complete a color system for an existing surface.
- The brand colors and semantic conventions are confirmed or can be inferred.

## Do not use it when

- A new identity is required. Route that to [new-work.md](new-work.md).
- A binding brand decision cannot be inferred. Ask the user instead of
  guessing.

## What color means by mode

- **Persuade and Experience:** color may carry the voice and own large regions
  when the selected world calls for it.
- **Operate and Read:** color encodes action, selection, status, wayfinding,
  and reading hierarchy. Rarity gives an accent its force.

## Procedure

### 1. Audit before choosing

Read `DESIGN.md`, the tokens, the assets, the current themes, and the
representative states. See [../tokens/README.md](../tokens/README.md) for the
design system record. Identify:

- which colors are confirmed brand commitments;
- the current surface, text, action, and semantic roles;
- places where grayscale hides hierarchy or state;
- contrast failures and color-only communication;
- light, dark, or data-visualization requirements;
- whether the task asks for more color or a new identity.

### 2. Choose a strategy

Name the intended emotional temperature, the dominant relationship, the
contrast range, and the color dosage before editing. The strategy may be
restrained or immersive. It must follow the brief and the selected world, not a
fixed percentage rule.

Build roles, not a bag of swatches:

- canvas and elevated surfaces;
- primary and secondary text;
- action, focus, and selection;
- borders and separators;
- success, warning, error, and information;
- data categories or scales when needed.

Use the project's existing color space. For a new web palette, prefer OKLCH (a
color space with separate lightness and chroma axes) because lightness and
chroma can be adjusted predictably. Choose hue from product meaning and visual
direction, never from a default category association.

```mermaid
flowchart TD
    A[Audit: DESIGN.md, tokens, themes, states] --> B[Choose a strategy]
    B --> C[Apply at system scale]
    C --> D[Verify contrast and non-color cues]
    D -->|gap found| B
    D -->|passes| E[Hand off to polish.md]
```

### 3. Apply at system scale

- Let the strongest color own a deliberate region or role. Do not scatter tiny
  accents.
- Keep the primary action easy to find. Do not spend its color on decoration.
- Tint neutrals only when the brand hue genuinely creates cohesion. Neutral
  gray is valid when it serves the world.
- On colored surfaces, derive secondary text from the foreground or surface
  hue. Do not use washed-out generic gray.
- Keep semantic meanings consistent. Respect platform and domain conventions
  instead of assuming fixed hues.
- For data, use distinct lightness, chroma, shape, label, or pattern so color
  is not the only code.
- In dark mode, design surface elevation and contrast explicitly. Do not invert
  the light theme mechanically.
- Define primitive values and semantic tokens when the project has a token
  system. Theme changes should normally remap semantic roles.

Decoration without a relationship to hierarchy, state, content, or the visual
world is not a color strategy.

### 4. Verify contrast and perception

Check computed foreground and background pairs:

| Content | Web Content Accessibility Guidelines (WCAG) AA minimum ratio |
|---|---|
| body text | 4.5:1 |
| large text | 3:1 |
| controls, icons, focus indicators | 3:1 |

Do not rely on eyesight alone. Check interactive states, overlays, text on
images, disabled content, and both themes. Simulate common vision deficiencies.
Information carried by color also needs text, shape, iconography, or position.

When you derive OKLCH ramps, vary lightness and reduce chroma near white and
black. Do not keep high chroma at extreme lightness merely to make the math
uniform. Prefer explicit colors over chains of translucent overlays when alpha
would make contrast depend on context.

### 5. Verify the result

- Every color has a stable role or a world-specific atmospheric purpose.
- Attention lands on the intended action, content, or state.
- The palette works across quiet, dense, interactive, error, and empty states.
- Light and dark themes are each composed, not mechanically inverted.
- Contrast and non-color cues pass in all relevant states.
- The result is recognizably this product, not a generic "colorful" treatment.

When the palette earns its place, hand off to [polish.md](polish.md) for the
final pass.

## Evidence to collect

Run the checks runner over the target:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The color scan is this check set. The source registers only `type` and
`layout` as `--scope` tags, so a color scan is a check list, not a scope
value. A reader who has no runner can implement each check from the numbered
algorithm and the embedded code below. The full per-check spec, examples, and
fallback scripts live in `../checks/`.

### The color checks

Channel spread is the difference between a color's largest and smallest red,
green, or blue channel, each read on the 0 to 255 scale.

1. `low-contrast` (warning). Compute the standard Red Green Blue (sRGB)
   relative luminance of the ink
   and of the background, then the ratio
   `(max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)`. The bar is 3.0 when the
   font size is 24 px or more, or 18.67 px or more at weight 700 or more;
   otherwise the bar is 4.5. Fail when the ratio is under the bar. Advisory
   when it sits in the near band: 4.2 to 4.5 for the 4.5 bar, 2.8 to 3.0 for
   the 3.0 bar.
2. `gray-on-color` (warning). Fail when the ink is gray (saturation under 0.2
   and lightness between 0.3 and 0.85) and every background reads as color
   (channel spread at least 40 scaled by the dark luminance, and either OKLCH
   lightness under 0.9 or OKLCH chroma at least 0.09). Use a darker shade of
   the background color instead.
3. `ai-color-palette` (warning). Fail a purple, violet, or indigo ink on a
   heading, or a purple-to-color gradient. For text, hue 260 to 310 with
   channel spread at least 50; a large non-heading text counts only when its
   saturation is at least 0.3. The Tailwind form is
   `from-purple|violet|indigo-*` plus a `to-*` color.

   For an arbitrary Cascading Style Sheets (CSS) gradient, no single stop
   must be purple, and the purple stop need not be first. A stop is painted
   when it is not a `DESIGN.md` color, its alpha times the element opacity is
   0.15 or more, and its channel spread is 50 or more. A painted stop is in
   band when its hue is 260 to 310 (purple), or 170 to 197 with Hue
   Saturation Lightness (HSL) saturation 0.4 or more (cyan). At least one
   in-band stop must exist, and the in-band stops must be at least half of the
   painted stops. A tie of exactly half stands only when an in-band stop is
   purple, or when every out-of-band stop is a bridge blue (hue 197 up to
   260). The stops must not all be one color. A same-color fade whose every
   stop keeps alpha 0.75 or more is a flat fill and passes; a same-color fade
   below 0.75 is a real ramp. The finding names the band of the first in-band
   stop. The full predicate is in
   [../checks/check-ai-color-palette.md](../checks/check-ai-color-palette.md).

   Verified against: `crates/core/src/browser/element_checks.rs::ai_palette_gradient_hit`
   (lines 3940-4054) and the test
   `ai_palette_gradient_skips_a_colour_that_barely_fades` (lines 9475-9497);
   `../checks/check-ai-color-palette.md`.
4. `cream-palette` (warning). Fail a page background that is a warm cream:
   `min(r, g, b) >= 209`, `r >= g >= b`, and `6 <= (r - b) <= 48`. The
   near-cream band starts at warmth 2 and changes one decision. When a
   full-width surface covers the body from top to bottom, the check keeps the
   finding if that covering surface is full cream or near cream, or if a cream
   band still shows. The full
   cream test needs warmth `r - b` from 6 to 48. The near-cream test keeps the
   channel floor `min(r, g, b) >= 209` and the order `r >= g >= b`, but needs
   only `r - b >= 2` and has no upper warmth bound. A covering surface that
   is plainly not warm paper, such as a cold grey or white, drops the finding.
   The band therefore stops a warm ground just below the cream floor (warmth
   2 to 5) from silencing a real cream body.

   The band test (`cream_band_shows`) walks in-flow descendants of the body up
   to 8 levels deep. A child is a band when its position is `static`,
   `relative`, `sticky`, or empty, its rectangle is finite with a positive
   height and a width of at least 0.95 times the body width, it is painted at
   capture, and its own `background-color` has alpha 0.95 or more and passes
   the strict cream test. The band test does not read the child's opacity. The
   sibling `covering_ground` test does. It decides the page ground as follows:

   - A band is an in-flow child of the body whose position is `static`,
     `relative`, `sticky`, or empty, that is painted at capture, whose
     rectangle is finite with a positive height, and whose horizontal overlap
     with the body is at least 0.95 times the body width.
   - The walk looks through a child that paints no fill (no background color,
     or alpha 0) only while the walk stays under the depth of three;
     `body > main > section` reaches level 2.
   - A band counts only when its effective opacity is 0.95 or more, its own
     fill alpha is 0.95 or more, and its background image is empty or `none`.
   - The bands must cover at least 0.95 of the page height from the body top
     to the document bottom.
   - The ground is the fill that covers the most height.

   A half-opacity band therefore never hides the body cream. The full
   predicate is in
   [../checks/check-cream-palette.md](../checks/check-cream-palette.md).

   Verified against: `crates/core/src/browser/page_checks.rs::covering_ground`
   (lines 2659-2763) and
   `cream_palette_reads_the_bands_that_cover_the_body`;
   `../checks/check-cream-palette.md`.
5. `gradient-text` (warning). Fail text whose `background-clip` is `text` and
   whose `background-image` is a gradient with more than one distinct color.
   The Tailwind form is `bg-clip-text` plus `bg-gradient-to-*`.
6. `radial-halo` (warning). On a dark page, fail a plain `radial-gradient`
   (not repeating) with two or more color stops when all of these hold: no
   stop position sits within 24 px of zero, the last stop is `transparent` or
   alpha 0.05 or less, the first stop has alpha 0.7 or more, and the first
   stop's channel spread is 24 or more.

   Read each stop's position from the trailing length tokens of its
   argument. A `px` position is a pixel distance as written. A percentage
   position converts to pixels as `percent / 100 * rx`, where `rx` is the
   horizontal radius of the radial gradient's ending shape (the gradient line
   length for a linear gradient). The box is the element border box: width
   `w`, height `h`, center `cx`, and center `cy`, where `cx = at.x.resolve(w)`
   and `cy = at.y.resolve(h)`. Set
   `dx_min = min(cx, w - cx)`, `dx_max = max(cx, w - cx)`,
   `dy_min = min(cy, h - cy)`, and `dy_max = max(cy, h - cy)`.

   - `circle`: `rx = ry` is one radius. `closest-side` gives
     `r = min(dx_min, dy_min)`. `farthest-side` gives
     `r = max(dx_max, dy_max)`. `closest-corner` gives
     `r = hypot(dx_min, dy_min)`. `farthest-corner` gives
     `r = hypot(dx_max, dy_max)`. A single length `r` gives `r`.
   - `ellipse 60% 40%`: `rx = 0.60 * w` and `ry = 0.40 * h`.
   - `ellipse closest-side`: `rx = dx_min` and `ry = dy_min`.
     `farthest-side` uses `dx_max` and `dy_max`. `closest-corner` uses
     `dx_min * sqrt(2)` and `dy_min * sqrt(2)`. `farthest-corner` uses
     `dx_max * sqrt(2)` and `dy_max * sqrt(2)`.
   - The default when the declaration states no shape or size is
     `ellipse farthest-corner`.

   A stop is a pixel stop when the resolved absolute position is 24 px or
   less. The text form of this check has no layout and therefore no `rx`: it
   reads literal `px` tokens only (`PX_STOP_RE`), and a percentage stop never
   exempts a halo. A browser form that knows the box converts the percentage
   first with the formula above, then applies the same 24 px comparison.

   Verified against: `crates/core/src/checks/gradient_geometry.rs::parse_radial_spec`
   (lines 428-496) and `Gradient::color_at` (lines 557-596). The full check is
   in [../checks/check-radial-halo.md](../checks/check-radial-halo.md).
7. `dark-glow` (warning). Fail a shadow layer whose color has channel spread
   30 or more, blur above 4 px, `blur / 2 + spread` above 0, and
   `blur * alpha * opacity >= 3`, when the offset is zero on any background,
   or non-zero on a dark background (relative luminance under 0.1).

   In `blur * alpha * opacity`, `opacity` is the element's own computed
   `opacity`, read as 1 when it does not parse and clamped to the range 0 to
   1. Ancestor opacity is not read, so the check keeps a constant cost per
   element. This source differs from `radial-spotlight-glow`, whose effective
   alpha multiplies every ancestor's opacity.
8. `radial-spotlight-glow` (warning). Fail a radial gradient with one or two
   chromatic stops of alpha over 0.05 and under 0.45, a last stop of
   `transparent` or alpha 0.05 or less, a stop channel spread of 24 or more,
   a box of at least 240 by 160 px, a stop whose alpha times opacity is 0.14
   or more, a composited contrast ratio of 1.30 or more, and text painted
   over it.

   - Effective alpha. `effective = stop.alpha * opacity`, where `stop.alpha`
     is `alpha_or_one`, so an opaque stop reads as 1. `opacity` is
     `clamp(opacity, 0, 1)`, or 1 when it is not finite. The opacity source
     is the painting element's own `opacity` times every ancestor's. The
     browser also multiplies it by the share left visible by a later sibling
     `<video>` or `<img>` that covers the glow. The share starts at 1. A
     later element sibling counts only when it is a `<video>` or `<img>` that
     shows a picture, both it and the glow have `z-index: auto`, the media is
     positioned or the glow is not, the media paints after the glow, its
     `object-fit` is `cover`, `fill`, or empty, it is painted at capture, and
     it is not masked or clipped. The media box covers the glow box when the
     media and glow rectangles intersect on every edge within 1 px:
     `media.left <= glow.left + 1`, `media.top <= glow.top + 1`,
     `media.right >= glow.right - 1`, and
     `media.bottom >= glow.bottom - 1`. Each covering media multiplies the
     share by `1 - media_opacity`, with the media opacity clamped to 0 to 1.
     A video shows a picture when `readyState` is 2 or more and it has a
     poster that cannot be transparent. An image shows a picture when the
     capture saw it complete, its natural width and height are above 0, and
     its source cannot be transparent. Anything the capture cannot tell
     leaves the share at 1. The full predicate is in
     [../checks/check-radial-spotlight-glow.md](../checks/check-radial-spotlight-glow.md).

     Verified against: `crates/core/src/browser/element_checks.rs::share_left_by_covering_media`
     (lines 4483-4555) and `glow_reads_element_opacity_and_size`;
     `../checks/check-radial-spotlight-glow.md`.
   - Composited contrast ratio. The test paints the stop over the backdrop at
     `effective` alpha: each channel is
     `round(stop.channel * effective + backdrop.channel * (1 - effective))`.
     The ratio is `contrast_ratio(peak, backdrop)`, where `peak` is that
     composited color and `backdrop` is the surface the glow paints on. It
     is not measured against the text. The ratio must be 1.30 or more. The
     test is skipped when the backdrop cannot resolve, such as over a
     photograph; the stop is then scored by its `effective` alpha. The stop
     with the most contrast (or the most effective alpha when the backdrop is
     unknown) names the finding.
   - Text painted over it. The browser needs a text rectangle that overlaps
     the glow box: `text.left < box.right`, `text.right > box.left`,
     `text.top < box.bottom`, and `text.bottom > box.top`. Each element's own
     direct text supplies the rectangles. The page measures them once, reads
     at most 5000 elements, and keeps only finite rectangles with a positive
     width and height. The static form reads structure: the glow element
     carries non-blank text of its own, or it is `position: absolute` or
     `fixed` and an ancestor within 8 levels carries text.
9. `design-system-color` (advisory). Fail a literal color whose largest red,
   green, or blue channel difference from every `DESIGN.md` color is above
   6 of 255. For a shadow color, the alpha must also differ by at most 0.02.
   The allowed set is every value in the `DESIGN.md` frontmatter `colors`
   object, every sidecar `colorMeta` `canonical` value, and every value in its
   `tonalRamp`. Shadow colors are the sidecar `shadows` values. A literal is
   hex, `rgb()`, `rgba()`, `hsl()`, `hsla()`, or `oklch()`. The extraction
   rule is in [../tokens/design-md.md](../tokens/design-md.md). The full
   check is in
   [../checks/check-design-system-color.md](../checks/check-design-system-color.md).

   Verified against: `crates/detect/src/design_system.rs::normalize_design_system`
   and `colors_close`; `../checks/check-design-system-color.md`;
   `../tokens/design-md.md`.

### Embedded source

The code that turns a scope into a check set, then the decisive function per
check. The path and line range name the source.

```rust
// crates/foundation/src/registry.rs:812-844
pub fn rule_scopes() -> Vec<&'static str> {
    let mut out: Vec<&'static str> = Vec::new();
    for rule in all_antipatterns() {
        for scope in rule.scopes.unwrap_or(&[]) {
            if !out.contains(scope) {
                out.push(scope);
            }
        }
    }
    out
}

pub fn filter_by_scopes<F, G>(findings: Vec<F>, scopes: &[&str], antipattern_of: G) -> Vec<F>
where
    G: Fn(&F) -> &str,
{
    if scopes.is_empty() {
        return findings;
    }
    findings
        .into_iter()
        .filter(|f| {
            get_antipattern(antipattern_of(f))
                .and_then(|rule| rule.scopes)
                .unwrap_or(&[])
                .iter()
                .any(|scope| scopes.contains(scope))
        })
        .collect()
}
```

```rust
// crates/foundation/src/color.rs:216-232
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
```

```rust
// crates/foundation/src/color.rs:374-391,411-413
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
// crates/core/src/checks/rules.rs:1414-1453
const GRAY_ON_COLOR_BG_SPREAD: f64 = 40.0;
const GRAY_ON_COLOR_DARK_LUMINANCE: f64 = 0.01;
const GRAY_ON_COLOR_PALE_LIGHTNESS: f64 = 0.9;
const GRAY_ON_COLOR_PALE_CHROMA: f64 = 0.09;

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
```

```rust
// crates/foundation/src/color.rs:374-378 (channel spread / chroma gate)
pub fn has_chroma(c: Option<&Rgba>, threshold: Option<f64>) -> bool {
    let Some(c) = c else { return false };
    let threshold = threshold.unwrap_or(30.0);
    (math_max3(c.r, c.g, c.b) - math_min3(c.r, c.g, c.b)) >= threshold
}
```

```rust
// crates/foundation/src/color.rs:427-446 (hue in degrees, 0 to 360)
pub fn get_hue(c: Option<&Rgba>) -> f64 {
    let Some(c) = c else { return 0.0 };
    let r = c.r / 255.0;
    let g = c.g / 255.0;
    let b = c.b / 255.0;
    let max = math_max3(r, g, b);
    let min = math_min3(r, g, b);
    if max == min {
        return 0.0;
    }
    let d = max - min;
    let h = if max == r {
        ((g - b) / d + if g < b { 6.0 } else { 0.0 }) / 6.0
    } else if max == g {
        ((b - r) / d + 2.0) / 6.0
    } else {
        ((r - g) / d + 4.0) / 6.0
    };
    math_round(h * 360.0)
}
```

```rust
// crates/foundation/src/color.rs:527-538 (OKLCH lightness and chroma)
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

`decode_srgb_channel` converts one sRGB channel on the 0 to 1 scale to linear
light. It keeps the sign, and a non-finite input reads as 0.

```rust
// crates/foundation/src/color.rs:487-497
/// JS `decodeSrgbChannel(x)`.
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

A stop argument carries one whole colour token as its first token. The
accepted grammar is: a function call to `rgb`/`rgba`, `hsl`/`hsla`, `oklch`,
`oklab`, `lab`, `lch`, `hwb`, or `color-mix` (ASCII case-insensitive, with one
nested pair of parentheses allowed for `color-mix`); a `#` followed by 3 to 8
hexadecimal digits, ending on an ASCII word boundary; or the word
`transparent` (ASCII case-insensitive, whole word). The first token names the
stop's colour. `transparent`, or a parsed colour with alpha 0.05 or less, is a
transparent stop. An argument with no accepted token is a stop with no colour.

```rust
// crates/foundation/src/css/measures.rs:439-453 (accepted colour-token grammar)
pub static SPOTLIGHT_COLOR_TOKEN_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"(?:{rgb}[aA]?|{hsl}[aA]?|{oklch}|{oklab}|{lab}|{lch}|{hwb}|{colormix})\([^)]*(?:\([^)]*\))?[^)]*\)|#[0-9a-fA-F]{{3,8}}(?-u:\b)|(?-u:\b){transparent}(?-u:\b)",
        rgb = ci("rgb"),
        hsl = ci("hsl"),
        oklch = ci("oklch"),
        oklab = ci("oklab"),
        lab = ci("lab"),
        lch = ci("lch"),
        hwb = ci("hwb"),
        colormix = ci("color-mix"),
        transparent = ci("transparent"),
    ))
    .expect("SPOTLIGHT_COLOR_TOKEN_RE")
});
```

`ci(word)` expands an ASCII keyword to a case-insensitive fragment, such as
`[oO][kK][lL][cC][hH]`. The ASCII word boundaries reject a hex token that runs
on into a longer word.

Verified against: `crates/core/src/checks/measures.rs::parse_radial_gradient_stops_cases`
(an 8-digit alpha hex, a bare `transparent`, and a one-stop reject);
`tests/oracle/vectors/calls/rules.checks/checkRadialSpotlight.jsonl` (the
`#506fff3d` stop reads `#506fff` at alpha 0.24); and the fixture plus golden
`tests/fixtures/antipatterns/radial-spotlight-glow.html` and
`tests/oracle/golden/detect-fixture-json-radial-spotlight-glow-html.json`.

```rust
// Portable stop model. The source `GradientStop` at
// crates/foundation/src/css/measures.rs:456-461 carries `color` and
// `transparent`. Add `position` from the same stop argument, using the
// position type at crates/core/src/checks/gradient_geometry.rs:163-196,
// 206-243. The source halo scan reads the token separately
// (crates/core/src/checks/css_scan.rs:414-421).
pub struct GradientStop {
    pub color: Option<Rgba>,
    pub transparent: bool,
    pub position: Option<GradientPosition>,
}

pub enum GradientPosition {
    Px(f64),
    Percent(f64),
}

impl GradientPosition {
    // Percent resolves against the gradient's own length: the horizontal
    // radius `rx` of a radial ending shape, or the line length of a linear
    // gradient.
    pub fn resolve(self, basis: f64) -> f64 {
        match self {
            GradientPosition::Px(v) => v,
            GradientPosition::Percent(p) => basis * p / 100.0,
        }
    }
}

pub fn parse_radial_gradient_stops(value: Option<&str>) -> Option<Vec<GradientStop>> {
    // `re!(NAME, pattern)` builds the named regex; `ci(x)` marks a pattern
    // case-insensitive. HAS_RADIAL is /radial-gradient/i and GRAD_RE is
    // /(repeating-)?radial-gradient\(/i. `matching_paren` returns the index
    // of the `)` closing a `(`. Each stop is the first color token of its
    // argument: `transparent` or alpha 0.05 or less is a transparent stop,
    // an unparseable token a stop with no color.
    re!(HAS_RADIAL, ci("radial-gradient"));
    re!(
        GRAD_RE,
        format!(r"({}-)?{}\(", ci("repeating"), ci("radial-gradient"))
    );
    let value = value?;
    if value.is_empty() || !HAS_RADIAL.is_match(value) {
        return None;
    }
    let bytes = value.as_bytes();
    for g in GRAD_RE.captures_iter(value) {
        if g.get(1).is_some() {
            continue; // repeating-* is a pattern, not a spotlight
        }
        let start = g.get(0).map(|m| m.start()).unwrap_or(0);
        let open = match value[start..].find('(') {
            Some(i) => start + i,
            None => return None,
        };
        let end = matching_paren(bytes, open)?;
        let args = color::split_top_level_commas(&value[open + 1..end]);
        let stop_args: Vec<&String> = args
            .iter()
            .filter(|a| SPOTLIGHT_COLOR_TOKEN_RE.is_match(a))
            .collect();
        if stop_args.len() < 2 {
            return None;
        }
        return Some(
            stop_args
                .iter()
                .map(|a| spotlight_stop_from_arg(a))
                .collect(),
        );
    }
    None
}
```

The stop parser above sets only the color and the transparent flag. A reader
who adds the position field reads it from the same argument, as a trailing
`px`, `%`, or bare zero token, and resolves a percentage with
`GradientPosition::resolve`.

```rust
// crates/core/src/checks/rules.rs:989-1006 (purple text gate)
        if has_chroma(Some(&text_color), Some(50.0)) {
            let hue = get_hue(Some(&text_color));
            let large_and_saturated = opts.font_size >= 20.0
                && lightness_saturation(&text_color).1 >= PURPLE_LARGE_TEXT_MIN_SATURATION;
            if hue >= 260.0 && hue <= 310.0 && (is_heading_123(tag) || large_and_saturated) {
                findings.push(RuleHit::new(
                    "ai-color-palette",
                    format!("Purple/violet text ({}) on heading", color_to_hex(Some(&text_color))),
                ));
            }
        }
```

`PURPLE_LARGE_TEXT_MIN_SATURATION` is 0.3.

```rust
// crates/core/src/checks/measures.rs:392-414
pub fn is_cream_color(rgb: Option<&Rgba>) -> bool {
    let Some(c) = rgb else { return false };
    let (r, g, b) = (c.r, c.g, c.b);
    if math_min3(r, g, b) < 209.0 {
        return false;
    }
    if !(r >= g && g >= b) {
        return false;
    }
    let warmth = r - b;
    warmth >= 6.0 && warmth <= 48.0
}
```

The near-cream band used when a covering surface hides the body:

```rust
// crates/core/src/browser/page_checks.rs:2990-3001
/// A light warm colour within a few steps of the cream test: every channel
/// at 209 or more, red over green over blue, and red at least
/// [`NEAR_CREAM_MIN_WARMTH`] over blue.
fn near_cream(c: &crate::color::Rgba) -> bool {
    c.r.min(c.g).min(c.b) >= 209.0 && c.r >= c.g && c.g >= c.b && c.r - c.b >= NEAR_CREAM_MIN_WARMTH
}

const NEAR_CREAM_MIN_WARMTH: f64 = 2.0;
```

`check_cream_palette` keeps the body-cream finding when the covering ground is
full cream or near cream, and drops it only when that ground is plainly not
warm paper and no cream band shows:

```rust
// crates/core/src/browser/page_checks.rs:3037-3041
        if covering_ground(dom, body).is_some_and(|ground| !is_cream_color(Some(&ground)) && !near_cream(&ground))
            && !cream_band_shows(dom, body)
        {
            return findings;
        }
```

The visible-cream-band test:

```rust
// crates/core/src/browser/page_checks.rs:2661,2673,2963-2988
const GROUND_COVER_MIN_SHARE: f64 = 0.95;
const CREAM_BAND_MAX_DEPTH: usize = 8;

fn cream_band_shows(dom: &dyn Dom, body: ElId) -> bool {
    let width = dom.rect(body).width;
    let mut stack: Vec<(ElId, usize)> = vec![(body, 0)];
    while let Some((el, depth)) = stack.pop() {
        for child in dom.children(el) {
            if !matches!(dom.style(child, "position").as_str(), "static" | "relative" | "sticky" | "") {
                continue;
            }
            let r = dom.rect(child);
            if !r.all_finite() || r.height <= 0.0 || r.width < GROUND_COVER_MIN_SHARE * width {
                continue;
            }
            if !painted_at_capture(dom, child) {
                continue;
            }
            let fill = super::background::read_own_background_color(dom, child);
            if fill.is_some_and(|f| f.alpha_or_one() >= 0.95) && is_cream_color(fill.as_ref()) {
                return true;
            }
            if depth + 1 < CREAM_BAND_MAX_DEPTH {
                stack.push((child, depth + 1));
            }
        }
    }
    false
}
```

`covering_ground` (same file) adds the opacity gate that `cream_band_shows`
omits: it takes a band only when `effective_opacity_dom(dom, child) >= 0.95`,
its fill alpha is 0.95 or more, and its `background-image` is empty or `none`.

Verified against: `crates/core/src/browser/page_checks.rs::cream_palette_reads_the_bands_that_cover_the_body`
(full-width bands, the warmth 2 and 5 boundaries, a half-alpha band, a
half-opacity band, a shifted band, and a band with no measured rect) and
`cream_palette_finds_cream_deep_in_an_spa_and_skips_image_bands` (cream five
levels down, and an image band); the goldens
`tests/oracle/golden/detect-fixture-text-cream-palette-html.json` and
`detect-fixture-text-cream-palette-tailwind-html.json`; and the vector
`tests/oracle/vectors/calls/rules.checks/isCreamColor.jsonl`.

```rust
// crates/core/src/checks/measures.rs:32-76,91-99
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

pub fn radial_spotlight_fits(width: f64, height: f64) -> bool {
    width >= 240.0 && height >= 160.0
}
```

```rust
// crates/core/src/checks/measures.rs:292-294
pub const RADIAL_GLOW_MIN_EFFECTIVE_ALPHA: f64 = 0.14;

pub const RADIAL_GLOW_MIN_CONTRAST: f64 = 1.30;
```

The stop composited over the backdrop, and the prominence gate that names it:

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
// crates/core/src/checks/measures.rs:324-364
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

The `dark-glow` opacity source and its perceptibility floor:

```rust
// crates/core/src/browser/element_checks.rs:4192-4199 (own opacity only)
fn element_opacity(dom: &dyn Dom, el: ElId) -> f64 {
    let value = js::parse_float(&dom.style(el, "opacity"));
    if value.is_nan() {
        1.0
    } else {
        value.clamp(0.0, 1.0)
    }
}
```

```rust
// crates/core/src/checks/rules.rs:2177-2190 (the strength gate)
    let ink = alpha * element_opacity.unwrap_or(1.0);
    if blur * ink < GLOW_MIN_STRENGTH_PX {
        return false;
    }
```

`GLOW_MIN_STRENGTH_PX` is 3.0. The ancestor product belongs only to
`radial-spotlight-glow`: its `opacity` is `effective_opacity_dom`, the product
of the element's own computed `opacity` and every ancestor's, with an absent
value read as 1, and a product at 0.02 or below read as 0.

Verified against: `crates/core/src/browser/element_checks.rs::glow_reads_element_opacity_and_size`
(a 3 by 23 px caret at `opacity: 0.56` passes, and the same treatment on a
button reports) and the vector
`tests/oracle/vectors/calls/rules.checks/checkGlow.jsonl`.

```rust
// crates/detect/src/design_system.rs:31-32,640-644
const COLOR_CHANNEL_TOLERANCE: f64 = 6.0;
const SHADOW_ALPHA_TOLERANCE: f64 = 0.02;

fn colors_close(a: &Rgba, b: &Rgba) -> bool {
    js::math_max3((a.r - b.r).abs(), (a.g - b.g).abs(), (a.b - b.b).abs())
        <= COLOR_CHANNEL_TOLERANCE
}
```

Limits. `radial-halo` proves a declaration, not a rendered halo. A halo on a
light page passes. A gradient with an opaque far end is a surface. A small
pixel stop is a ring. A percentage stop is not converted in the text form and
does not exempt. `radial-spotlight-glow` skips the contrast test over a
photograph and still needs text painted over the glow. `cream-palette` reads
the page ground, not a local cream panel.

Keep the raw results as evidence. Judge each finding in context.

## Live-mode parameters

In live mode, every variant declares a `color-amount` parameter. Author the
Cascading Style Sheets (CSS) against `var(--p-color-amount, 0.5)` so the user
can move from neutral to the variant's full color strategy without
regeneration.

```json
{"id":"color-amount","kind":"range","min":0,"max":1,"step":0.05,"default":0.5,"label":"Color amount"}
```

Add at most two variant-specific parameters, such as palette, temperature, or
tint behavior. Follow the parameter contract in [live.md](live.md).

## Report

Return, in order:

1. the strategy (temperature, dominant relationship, contrast range, dosage);
2. the color roles you built and the value each uses;
3. the contrast results, one row per failing pair;
4. the check results, with each finding judged in context;
5. one line on the non-color cues that carry information.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/colorize.md`.
