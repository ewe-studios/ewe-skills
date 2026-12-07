---
id: side-tab
name: Side-tab accent border
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/core/src/checks/css_scan.rs, crates/core/src/checks/row_stripe.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/side-tab-far-corners.html, tests/fixtures/antipatterns/side-tab-status-rows.html, tests/fixtures/antipatterns/side-tab-stylesheet-forms.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: side-tab

## 1. The law

A card that carries a thick colored border on one side and that is rounded
away from that side is a side-tab accent. The check also reads the same shape
when it is drawn with a pseudo-element stripe, an inset box-shadow stripe, or
a dedicated stripe child. Category: `slop`. Severity: `warning`.

The side-tab is the most recognizable tell of a generated interface. It matters
because a single colored edge is a default, not a decision.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | The element tag. |
| `widths` | four numbers, px | The top, right, bottom, and left border widths. |
| `colors` | four colors | The border color on each side. |
| `radius` | number, px | The leading computed border-radius value. |
| `corners` | four numbers, px | The four corner radii, or unknown. |
| `boxSize` | two numbers, px | The border-box width and height, or unknown. |
| `statusContext` | boolean | The element sits in a live-region role. |
| `tabContext` | boolean | The element sits in a tab or nav context. |
| `badgeLike` | boolean | A `span` that paints its own background. |

A surface that cannot read the corner radii reports the stripe anyway. The
source says unknown corners keep the finding, they do not drop it.

## 3. Extraction

```mermaid
flowchart LR
  A[surface] --> B[border widths and colors, radius, corners] --> C[dominant chromatic side and rounded-away gate] --> D[pass, fail, or advisory]
```

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body and the linked Cascading
Style Sheets (CSS). Parse the HyperText Markup Language (HTML) with `html5ever`
or `scraper` and the CSS with `cssparser`. Read each rule block. The two CSS
text scans in `scan_css_text_for_pseudo_stripe` and
`scan_css_text_for_inset_stripe` read a stripe 3 to 12 pixels (px) wide that
sits at a card edge. A third scan, `scan_css_text_for_row_stripe` in
`crates/core/src/checks/row_stripe.rs`, reads a stripe 2 to 6 px wide on a
table row or cell, or an Accessible Rich Internet Applications (ARIA) row or
cell. A server read has no layout, so it cannot prove the card
is rounded. It reads the declared radius from the same rule or an enclosing
rule.

### 3.2 Live browser

Read the computed style of each element with the browser Application
Programming Interface (API): `getComputedStyle`. Read
`borderTopWidth`, `borderRightWidth`, `borderBottomWidth`, `borderLeftWidth`,
`borderTopColor`, `borderRightColor`, `borderBottomColor`,
`borderLeftColor`, `borderRadius`, `backgroundColor`, `boxShadow`, and
`getBoundingClientRect()`. The browser form is
`check_element_borders_dom`. It skips a box narrower than 20 px or shorter
than 20 px. It also drops the finding when `unpainted_text_box` says the card
shows no edge at rest, for example a closed menu at opacity 0.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. Read the author cascade with
`cssparser` and `selectors`. The static border adapter is
`check_element_borders`. It reads the same widths, colors, radius, and
corners. Limits: no layout, no media evaluation, and no interaction state. A
percentage radius resolves against a nominal card width of 1000 px.

### 3.4 Mobile, Kotlin, or Swift file

The side-tab is a web convention. For a native surface it is
`not-applicable`: native cards do not draw a single colored edge as an accent.
A SwiftUI `RoundedRectangle` stroke or a Compose `Modifier.border` can draw
one side, but no shared rule reads it as slop. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The core law is `check_borders` in `crates/core/src/checks/rules.rs`. For
each side `i`:

- The side width `w` must be at least 2.0 px, and the widest other side must
  be at most 1.0 px or at most half of `w`.
- The color must not be neutral. `is_neutral_color` reads an RGB spread below
  30 as neutral.
- The card must be rounded away from the stripe. The two corners the stripe
  does not touch must each be at least `SIDE_ACCENT_MIN_RADIUS_PX` = 4.0 px.

| Surface | Threshold | Constant |
|---|---|---|
| Border stripe, left or right | width >= 2 px, far corners >= 4 px each | `SIDE_ACCENT_MIN_RADIUS_PX` = 4.0 |
| Square card stripe | width >= 3 px when radius is 0 | 3.0 |
| Pseudo-element stripe | 3 to 12 px, at a card edge | 3.0, 12.0 |
| Inset shadow stripe | 3 to 12 px on a card, 2 to 6 px on a row | 3.0, 12.0, 2.0, 6.0 |
| Row stripe | 2 to 6 px on a row or cell, state-marked or stripe-only | 2.0, 6.0 |
| Stripe child | width 2 to 12 px, background alpha > 0.1 | 2.0, 12.0, 0.1 |

The short law from the source:

```rust
if !(w >= 2.0 && (max_other <= 1.0 || w >= max_other * 2.0)) {
    continue;
}
```

Pass: no side meets all gates. Fail: at least one side meets all gates. There
is no advisory condition for this check. The regex engine reports at 2 px on
a rounded class, 3 px on plain CSS, and 4 px on a square Tailwind class.

### Portable algorithm

1. Read, per element: the tag name; the four border widths and colors in the
   order top, right, bottom, left; the leading border-radius; the four corner
   radii, or unknown; the border-box width and height, or unknown; and the
   status, tab, and badge context flags.
2. Skip when the tag is in `BORDER_SAFE_TAGS`. The browser adapter
   (`check_element_borders_dom`) skips every `BORDER_SAFE_TAGS` tag
   unconditionally, so it skips a badge-like `span` too. The card law
   (`check_borders`) and the static adapter (`check_element_borders`) keep the
   badge-like `span` exemption: they skip a `BORDER_SAFE_TAGS` tag only when
   the element is not a badge-like `span`. `BORDER_SAFE_TAGS` is `SAFE_TAGS`
   without `label`, in
   order: `blockquote`, `nav`, `a`, `input`, `textarea`, `select`, `pre`,
   `code`, `span`, `th`, `td`, `tr`, `li`, `button`, `hr`, `html`, `head`,
   `body`, `script`, `style`, `link`, `meta`, `title`, `br`, `img`, `svg`,
   `path`, `circle`, `rect`, `line`, `polyline`, `polygon`, `g`, `defs`,
   `use`. A badge-like `span` is a `span` that paints its own background, so
   the card and static reads keep it. Skip when the status context is set. Skip when the box
   is a circle: the box size and the four corners are read, the width and the
   height are each above 0, the larger side is at most `CIRCLE_MAX_ASPECT` =
   1.1 times the smaller side, and every corner is rounded to at least half
   the shorter side, with a 0.5 px tolerance. A box whose size or corners are
   unknown is not a circle.
3. For each side `i` with width `w` and color `c`:
   1. Skip when `w < 1.0` or the color is neutral (the RGB channel spread is
      below 30).
   2. Let `max_other` be the largest width on the other three sides. Skip
      unless `w >= 2.0` and (`max_other <= 1.0` or `w >= max_other * 2.0`).
   3. For a left or right side, not a badge-like span:
      - Skip unless the side is rounded away from the stripe: the two far
        corners are each at least `SIDE_ACCENT_MIN_RADIUS_PX` = 4.0 px.
      - Report `side-tab` when `radius > 0`; else, when `w >= 3.0`, report
        `side-tab`; else, when the smaller of the two far corners is above 0,
        report `side-tab` with that radius.
   4. For a top or bottom side: report `border-accent-on-rounded` when
      `radius > 0` and `w >= 2.0`; else, when the tab context is off,
      `3.0 <= w <= 12.0`, and the side is rounded away, report `side-tab`.
4. Pass when no side meets the gates. Fail when one does. There is no
   advisory condition. The regex engine reports at 2 px on a rounded class,
   3 px on plain CSS, and 4 px on a square Tailwind class. The CSS text scans
   read a pseudo-element or inset-shadow stripe 3 to 12 px wide. The text
   engine reads a stripe child as a width utility 2 to 12 px wide inside a
   markup tag that passes every gate: the tag carries a solid chromatic
   background, the tag is empty or self-closing, the tag carries a cue class
   (`shrink-0`, `rounded-*`, `left-0`, `right-0`, `inset-0`, or `inset-y-0`),
   the tag has no fixed height, the tag has no `rounded-full`, and the tag
   has no `aria-current` or `aria-selected`.
5. The row-stripe text scan reads each CSS rule whose subject is a table row
   or cell: a `tr`, `td`, or `th`; an ARIA `row`, `cell`, `gridcell`, or
   `rowheader`; or a class named for a row, cell, or gridcell, but not a
   layout utility such as `flex-row` or `row-span-2`. Skip a subject that is
   a state indicator (`:hover`, `.is-selected`, `[aria-current]`) or a
   selection attribute (`[data-state="selected"]`). Skip a rule whose `width`
   resolves to 40 px or less. A rounded class-only row reads as a card, so it
   stays with the card scans unless it is a table or ARIA row. Read a stripe
   only when it is an inset box-shadow with one nonzero horizontal offset and
   zero vertical offset, blur, and spread, at 2 to 6 px, or a left or right
   side border 2 to 6 px wide in a drawing style, and its colour is an
   accent: alpha 0.1 or more, RGB channel spread 30 or more, and OKLCH
   chroma 0.07 or more (`MIN_ROW_STRIPE_CHROMA`). Report only when the rule
   paints nothing but the stripe, or its
   selector carries a status marker (an `is-*` or `has-*` class, a Block
   Element Modifier (BEM) modifier, a `data-*` attribute, or
   `[aria-invalid]`). Report `side-tab`
   with `<selector> — inset box-shadow <n>px stripe on a row or cell (<edge>
   edge)` or `<selector> — <prop> <n>px stripe on a row or cell (<edge>
   edge)`, where `<edge>` is `left` or `right`.

## 5. Result JSON

```json
{
  "check": "side-tab",
  "surface": "browser",
  "target": "src/Card.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "side-tab",
      "severity": "warning",
      "message": "A 4px colored left border sits on a card rounded 12px away from it.",
      "selector": ".card",
      "file": "src/Card.tsx",
      "line": 42,
      "snippet": "border-left: 4px solid #6366f1; border-radius: 12px;",
      "values": {
        "form": "border",
        "side": "left",
        "widthPx": 4,
        "radiusPx": 12
      },
      "advisory": false
    }
  ],
  "inputs": { "widthsPx": [0, 0, 0, 4], "radiusPx": 12 },
  "evidence": { "file": "src/Card.tsx", "line": 42 },
  "notes": []
}
```

`values.form` is `border`, `pseudo`, `inset-shadow`, or `stripe-child`.

## 6. Examples

Should flag. A 4 px colored left border on a rounded card.

```html
<div class="card" style="border-left: 4px solid #6366f1; border-radius: 12px;">Card</div>
```

Should pass. The same border on a square box, which is an older callout
convention.

```html
<div class="card" style="border-left: 2px solid #6366f1; border-radius: 0;">Card</div>
```

Fixture: `tests/fixtures/antipatterns/side-tab-far-corners.html`. The golden
file `detect-fixture-text-side-tab-far-corners-html.json` reports 5 side-tab
findings and 2 border-accent findings, 7 in all.

Verified against: fixture `tests/fixtures/antipatterns/side-tab-far-corners.html`; golden `tests/oracle/golden/detect-fixture-text-side-tab-far-corners-html.json` (five side-tab findings and two border-accent findings, seven in all).

## 7. Source fidelity

The Rust law is `check_borders` in `crates/core/src/checks/rules.rs`. The
browser adapter is `check_element_borders_dom` in
`crates/core/src/browser/element_checks.rs`. The static adapter is
`check_element_borders` in `crates/html/src/adapters.rs`. The CSS text scans
are `scan_css_text_for_pseudo_stripe` and `scan_css_text_for_inset_stripe` in
`crates/core/src/checks/css_scan.rs`, and the row scan is
`scan_css_text_for_row_stripe` in `crates/core/src/checks/row_stripe.rs`. The
tab and status context helpers are `is_tab_context_element` and
`is_status_context_element` in both `crates/core/src/browser/element_checks.rs`
and `crates/html/src/adapters.rs`. The stripe-child helpers live in
`crates/detect/src/regex_matchers.rs` and `crates/core/src/checks/rules.rs`.
The JavaScript original is `checks.mjs#checkBorders`. The Rust and the
JavaScript keep the same thresholds. No `JS-PARITY` note exists for this
check.

The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write the smallest browser probe with `playwright` or `puppeteer`:
read the four computed border widths and colors, the radius, and the corner
radii for every element, then apply the gate in section 4. The probe cannot
prove the author intent; it reads only the computed box.

A runnable browser probe that applies the portable algorithm:

```javascript
// side-tab-probe.mjs — run: node side-tab-probe.mjs <url>
// Needs playwright: npm i playwright. It reads the computed box, not intent.
import { chromium } from "playwright";

const MIN_RADIUS = 4.0;
const NEUTRAL_SPREAD = 30;

function parseRgb(s) {
  const m = /rgba?\(([^)]+)\)/.exec(s);
  if (!m) return null;
  const [r, g, b] = m[1].split(",").map((v) => parseFloat(v));
  return { r, g, b };
}
function spread(c) { return Math.max(c.r, c.g, c.b) - Math.min(c.r, c.g, c.b); }

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const findings = await page.evaluate(({ MIN_RADIUS, NEUTRAL_SPREAD }) => {
  const SIDES = ["Top", "Right", "Bottom", "Left"];
  const CORNERS = ["TopLeft", "TopRight", "BottomRight", "BottomLeft"];
  // Corners far from the stripe for each side index: 0 top, 1 right, 2 bottom, 3 left.
  const FAR = [[2, 3], [0, 3], [0, 1], [1, 2]];
  const out = [];
  for (const el of document.querySelectorAll("*")) {
    const cs = getComputedStyle(el);
    const widths = SIDES.map((s) => parseFloat(cs[`border${s}Width`]) || 0);
    if (!widths.some((w) => w >= 1)) continue;
    const colors = SIDES.map((s) => cs[`border${s}Color`]);
    const radius = parseFloat(cs.borderRadius) || 0;
    const cornerPx = CORNERS.map((c) => parseFloat(cs[`border${c}Radius`]) || 0);
    for (let i = 0; i < 4; i++) {
      const w = widths[i];
      if (w < 1) continue;
      const c = parseRgb(colors[i]);
      if (!c || spread(c) < NEUTRAL_SPREAD) continue;
      const maxOther = Math.max(...widths.filter((_, j) => j !== i));
      if (!(w >= 2.0 && (maxOther <= 1.0 || w >= maxOther * 2.0))) continue;
      const side = i === 1 || i === 3;
      const away = FAR[i].every((k) => cornerPx[k] >= MIN_RADIUS);
      const sn = SIDES[i].toLowerCase();
      if (side) {
        if (!away) continue;
        if (radius > 0) out.push(`side-tab border-${sn}: ${w}px + border-radius: ${radius}px`);
        else if (w >= 3.0) out.push(`side-tab border-${sn}: ${w}px`);
      } else if (radius > 0 && w >= 2.0) {
        out.push(`border-accent-on-rounded border-${sn}: ${w}px + border-radius: ${radius}px`);
      } else if (w >= 3.0 && w <= 12.0 && away) {
        out.push(`side-tab border-${sn}: ${w}px`);
      }
    }
  }
  return out;
}, { MIN_RADIUS, NEUTRAL_SPREAD });
console.log(JSON.stringify({ check: "side-tab", status: findings.length ? "fail" : "pass", findings }, null, 2));
await browser.close();
```

The probe cannot read status or tab context, the badge-like span, or the
pseudo-element, inset-shadow, and stripe-child forms.

## 9. Limits

- A circle with a border on one side is an arc, not a stripe. The circle test
  needs the box size and the corners. A static read of a padded box cannot
  prove a circle, so it keeps the finding.
- A neutral color stripe passes. A gray or black edge is a divider.
- A closed panel at opacity 0 or `visibility: hidden` shows no stripe in the
  browser. The static and regex engines do not see opacity, so they may
  report a stripe the browser drops.
- A percentage radius the engine cannot resolve keeps the finding as unknown
  corners, not square corners.
- The row-stripe scan reads a row or cell only by its selector subject, not by
  layout. A class named `row`, `cell`, or `gridcell` that is really a layout
  utility (`flex-row`, `grid-row`, `row-span-2`, `row-gap-4`, `row-cols-3`)
  is not a row. A selection or hover indicator (`:hover`, `.is-selected`,
  `[aria-current]`, `[data-state="selected"]`) stays silent, exactly as it
  does on a card. A rounded row named only by class (`.row-card`) is a card,
  so the card scans read it; a table or ARIA row or cell stays a row whatever
  its corners.
- The row-stripe scan cannot prove which colour a token resolves to. A token
  that resolves neutral or transparent, or does not resolve and names no
  colour, is not a stripe.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}`, `{D}`, and `{WS}` expand to word boundary, digit, and whitespace.

### Regex matcher

```rust
// crates/detect/src/regex_matchers.rs:1548-1611
re!(SIDE_TAB_TW_RE, format!("{B}border-[lrse]-({D}+){B}"));
re!(
    SIDE_TAB_CSS_RE,
    format!(
        "{}(?:{}|{}){WS}*:{WS}*({D}+){}{WS}+{}[^;]*",
        ci("border-"),
        ci("left"),
        ci("right"),
        ci("px"),
        ci("solid")
    )
);
re!(TRAILING_SEMI_RE, format!("{WS}*;?{WS}*$"));
re!(
    SIDE_TAB_WIDTH_RE,
    format!(
        "{}(?:{}|{}){}{WS}*:{WS}*({D}+){}",
        ci("border-"),
        ci("left"),
        ci("right"),
        ci("-width"),
        ci("px")
    )
);
re!(
    SIDE_TAB_INLINE_RE,
    format!(
        "{}(?:{}|{}){WS}*:{WS}*({D}+){}{WS}+{}",
        ci("border-inline-"),
        ci("start"),
        ci("end"),
        ci("px"),
        ci("solid")
    )
);
re!(
    SIDE_TAB_INLINE_WIDTH_RE,
    format!(
        "{}(?:{}|{}){}{WS}*:{WS}*({D}+){}",
        ci("border-inline-"),
        ci("start"),
        ci("end"),
        ci("-width"),
        ci("px")
    )
);
re!(
    SIDE_TAB_JS_RE,
    format!("border(?:Left|Right){WS}*[:=]{WS}*[\"'`]({D}+)px{WS}+solid")
);
re!(
    SIDE_TAB_STRIPE_CHILD_TW_RE,
    r"w-(?:0\.5|1(?:\.5)?|2(?:\.5)?|3|\[(?:[2-9]|1[0-2])px\])"
);
```

```rust
// crates/detect/src/regex_matchers.rs:2481-2564
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_TW_RE, l),
    test: |m, line| {
        let n = num(m.g(1));
        if has_rounded(line) {
            n >= 2.0
        } else {
            n >= 4.0
        }
    },
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_CSS_RE, l),
    test: |m, line| {
        if is_safe_element(line) {
            return false;
        }
        if is_neutral_border_color(m.whole()) {
            return false;
        }
        let n = num(m.g(1));
        if has_border_radius(line) {
            n >= 2.0
        } else {
            n >= 3.0
        }
    },
    fmt: |m, _| TRAILING_SEMI_RE.replace(m.whole(), "").into_owned(),
},
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_WIDTH_RE, l),
    test: |m, line| !is_safe_element(line) && num(m.g(1)) >= 3.0,
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_INLINE_RE, l),
    test: |m, line| !is_safe_element(line) && num(m.g(1)) >= 3.0,
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_INLINE_WIDTH_RE, l),
    test: |m, line| !is_safe_element(line) && num(m.g(1)) >= 3.0,
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_JS_RE, l),
    test: |m, _| num(m.g(1)) >= 3.0,
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "side-tab",
    find_all: |l| all(&SIDE_TAB_STRIPE_CHILD_TW_RE, l),
    test: |m, line| {
        if !hyphen_safe_prefix(line, m.index)
            || !hyphen_safe_suffix(line, m.index + m.whole().len())
        {
            return false;
        }
        let scope = containing_markup_tag(line)(m.index);
        find_solid_chromatic_bg(&scope).is_some()
            && stripe_child_markup_empty(line, m.index)
            && STRIPE_CHILD_CUE_RE.find_iter(&scope).any(|cue| {
                hyphen_safe_prefix(&scope, cue.start())
                    && hyphen_safe_suffix(&scope, cue.end())
            })
            && !scope_has_fixed_height(&scope)
            && !STRIPE_CHILD_ROUNDED_FULL_RE.is_match(&scope)
            && !STRIPE_CHILD_ARIA_RE.is_match(&scope)
    },
    fmt: |m, line| {
        let scope = containing_markup_tag(line)(m.index);
        let bg = find_solid_chromatic_bg(&scope).unwrap();
        format!("{} + {bg} stripe child", m.whole())
    },
},
```

### Constants

```rust
// crates/foundation/src/constants.rs:44-82
/// JS `BORDER_SAFE_TAGS`: `SAFE_TAGS` without `label` (card-shaped clickable
/// labels are a canonical side-tab shape and must stay detectable).
pub const BORDER_SAFE_TAGS: &[&str] = &[
    "blockquote",
    "nav",
    "a",
    "input",
    "textarea",
    "select",
    "pre",
    "code",
    "span",
    "th",
    "td",
    "tr",
    "li",
    "button",
    "hr",
    "html",
    "head",
    "body",
    "script",
    "style",
    "link",
    "meta",
    "title",
    "br",
    "img",
    "svg",
    "path",
    "circle",
    "rect",
    "line",
    "polyline",
    "polygon",
    "g",
    "defs",
    "use",
];
```

```rust
// crates/core/src/checks/rules.rs:310-331
/// How far apart a circle's width and height may be: a ring drawn at 64px
/// by 62px is still a ring.
pub const CIRCLE_MAX_ASPECT: f64 = 1.1;

/// Whether the box is a circle: width and height within
/// [`CIRCLE_MAX_ASPECT`] of each other, and every corner rounded to at least
/// half the shorter side. A border on one side of a circle is an arc (a
/// spinner, an orbit ring around an icon, observations-1010 row 6), not a
/// stripe on a card. A box whose size or corners the caller could not read
/// is not a circle.
fn is_circle(opts: &BorderOpts) -> bool {
    let (Some([w, h]), Some(c)) = (opts.box_size, opts.corners.as_ref()) else {
        return false;
    };
    if !(w > 0.0 && h > 0.0) || w.max(h) > w.min(h) * CIRCLE_MAX_ASPECT {
        return false;
    }
    let half = w.min(h) / 2.0;
    [c.top_left, c.top_right, c.bottom_right, c.bottom_left]
        .iter()
        .all(|&r| r >= half - 0.5)
}
```

### Static HTML adapter

```rust
// crates/core/src/checks/rules.rs:333-423
/// JS: checks.mjs#checkBorders
pub fn check_borders(
    tag: &str,
    widths: &Sides<f64>,
    colors: &Sides<Option<&str>>,
    radius: f64,
    opts: &BorderOpts,
) -> Vec<RuleHit> {
    let span_badge = tag == "span" && opts.badge_like;
    if set_has(BORDER_SAFE_TAGS, tag) && !span_badge {
        return Vec::new();
    }
    if opts.status_context {
        return Vec::new();
    }
    if is_circle(opts) {
        return Vec::new();
    }
    let mut findings = Vec::new();
    for i in 0..4 {
        let w = widths.get(i);
        if w < 1.0 || is_neutral_color(colors.get(i)) {
            continue;
        }
        let mut max_other = f64::NEG_INFINITY;
        for j in 0..4 {
            if j != i {
                max_other = math_max(max_other, widths.get(j));
            }
        }
        if !(w >= 2.0 && (max_other <= 1.0 || w >= max_other * 2.0)) {
            continue;
        }
        let sn = SIDE_NAMES[i].to_lowercase();
        let is_side = i == 1 || i == 3;
        let w_s = number_to_string(w);
        let r_s = number_to_string(radius);
        if is_side {
            if span_badge {
                continue;
            }
            if !is_rounded_away_from_side(opts.corners.as_ref(), i) {
                continue;
            }
            if radius > 0.0 {
                findings.push(RuleHit::new(
                    "side-tab",
                    format!("border-{sn}: {w_s}px + border-radius: {r_s}px"),
                ));
            } else if w >= 3.0 {
                findings.push(RuleHit::new("side-tab", format!("border-{sn}: {w_s}px")));
            } else if let Some((a, b)) = opts.corners.as_ref().map(|c| c.away_from(i)) {
                // `radius` is the leading value of the computed shorthand. A
                // card rounded only away from the stripe leads with 0, so the
                // far pair's smaller radius carries the wording.
                let far = a.min(b);
                if far > 0.0 {
                    findings.push(RuleHit::new(
                        "side-tab",
                        format!("border-{sn}: {w_s}px + border-radius: {}px", number_to_string(far)),
                    ));
                }
            }
        } else if radius > 0.0 && w >= 2.0 {
            findings.push(RuleHit::new(
                "border-accent-on-rounded",
                format!("border-{sn}: {w_s}px + border-radius: {r_s}px"),
            ));
        } else if !opts.tab_context
            && w >= 3.0
            && w <= 12.0
            && is_rounded_away_from_side(opts.corners.as_ref(), i)
        {
            findings.push(RuleHit::new("side-tab", format!("border-{sn}: {w_s}px")));
        }
    }
    findings
}
```

```rust
// crates/html/src/adapters.rs:610-655
/// JS: checks.mjs#checkElementBorders(tag, style, overrides = null, resolvedRadius, el)
pub fn check_element_borders(
    tag: &str,
    style: &StyleValues,
    resolved_radius: f64,
    el: &StaticElement<'_>,
) -> Vec<RuleHit> {
    let widths = Sides {
        top: pf0(sv(style, "borderTopWidth")),
        right: pf0(sv(style, "borderRightWidth")),
        bottom: pf0(sv(style, "borderBottomWidth")),
        left: pf0(sv(style, "borderLeftWidth")),
    };
    let colors = Sides {
        top: Some(sv(style, "borderTopColor")),
        right: Some(sv(style, "borderRightColor")),
        bottom: Some(sv(style, "borderBottomColor")),
        left: Some(sv(style, "borderLeftColor")),
    };
    let own_bg = parse_any_color(sv_opt(style, "backgroundColor"));
    let box_size = declared_px_size(style).filter(|_| !sv(style, "borderRadius").contains('/'));
    let corners = if widths.top > 0.0 || widths.right > 0.0 || widths.bottom > 0.0 || widths.left > 0.0 {
        resolve_side_accent_corners(el, style, box_size.map_or_else(|| pf0(sv(style, "width")), |[w, _]| w))
    } else {
        None
    };
    check_borders(
        tag,
        &widths,
        &colors,
        resolved_radius,
        &BorderOpts {
            tab_context: is_tab_context_element(el),
            status_context: is_status_context_element(el),
            badge_like: own_bg.is_some_and(|c| c.alpha_or_one() > 0.1),
            corners,
            box_size,
        },
    )
}
```

```rust
// crates/core/src/checks/css_scan.rs:885-1003
/// JS: checks.mjs#scanCssTextForInsetStripe
pub fn scan_css_text_for_inset_stripe(content: &str) -> Vec<PatternFinding> {
    let custom_props = collect_css_custom_props(content);
    let mut findings = Vec::new();
    let mut seen: Vec<String> = Vec::new();
    for m in CSS_RULE_BLOCK_RE.captures_iter(content) {
        let selector = js::trim(&m[1]);
        if STATE_PSEUDO_TARGET_RE.is_match(selector)
            || ARIA_SELECTED_TRUE_RE.is_match(selector)
            || has_aria_current_not_false(selector)
            || selector_has_state_word(selector, false)
        {
            continue;
        }
        if selector_has_tag(
            selector,
            &["button", "hr", "tr", "td", "th", "table", "blockquote", "pre", "code"],
        ) {
            continue;
        }
        let decls = parse_css_decl_block(&m[2]);
        let shadow = match decls.get("box-shadow") {
            Some(s) if !s.is_empty() && INSET_RE.is_match(s) => s,
            _ => continue,
        };
        let declared_width = css_length_to_px(&resolve_var_refs(
            get_or(&decls, "width", "inline-size"),
            &custom_props,
        ));
        if declared_width.map_or(false, |w| w <= 40.0) {
            continue;
        }
        let value = resolve_var_refs(shadow, &custom_props);
        for layer in split_commas_outside_parens(&value) {
            if !INSET_RE.is_match(layer) {
                continue;
            }
            let info = match find_shadow_color(layer) {
                Some(i) => i,
                None => continue,
            };
            let c = match info.color {
                Some(c) => c,
                None => continue,
            };
            if c.alpha_or_one() < 0.1 {
                continue;
            }
            let chroma = js::math_max3(c.r, c.g, c.b) - js::math_min3(c.r, c.g, c.b);
            if chroma < 30.0 {
                continue;
            }
            let vals = extract_shadow_lengths(layer, Some((info.start, info.end)));
            let or0 = |i: usize| -> f64 {
                match vals.get(i) {
                    Some(v) if *v != 0.0 && !v.is_nan() => *v,
                    _ => 0.0,
                }
            };
            let x = or0(0);
            let y = or0(1);
            let blur = or0(2);
            let sp = or0(3);
            if blur != 0.0 || sp != 0.0 {
                continue;
            }
            let ax = x.abs();
            let ay = y.abs();
            let is_stripe =
                (ax >= 3.0 && ax <= 12.0 && ay == 0.0) || (ay >= 3.0 && ay <= 12.0 && ax == 0.0);
            if !is_stripe {
                continue;
            }
            if seen.iter().any(|s| s == selector) {
                break;
            }
            seen.push(selector.to_string());
            let edge = if ay == 0.0 {
                if x > 0.0 { "left" } else { "right" }
            } else if y > 0.0 {
                "top"
            } else {
                "bottom"
            };
            findings.push(PatternFinding {
                id: "side-tab".to_string(),
                snippet: format!(
                    "{} — inset box-shadow {}px stripe ({})",
                    selector,
                    number_to_string(if ay == 0.0 { ax } else { ay }),
                    edge
                ),
                selector: Some(selector.to_string()),
                index: None,
                severity: None,
            });
            break;
        }
    }
    findings
}
```

The pseudo-element scan `scan_css_text_for_pseudo_stripe`
(`crates/core/src/checks/css_scan.rs:704-879`) applies the same 3-to-12 px
band to an absolutely positioned `::before` or `::after` strip and emits
`<selector> — absolute <n>px pseudo-element stripe (<edge>: 0)`. The stripe
child gate `check_stripe_child` (`crates/core/src/checks/rules.rs:425-456`)
keeps a dedicated stripe child only when its width is 2 to 12 px, its
background alpha is above 0.1, and its channel spread is at least 30.

### Row-stripe adapter

`scan_css_text_for_row_stripe` in `crates/core/src/checks/row_stripe.rs` is
the row half of the inset-shadow band. The card scans in `css_scan` skip every
selector with a table tag, and a row or cell is never a rounded card, so a
stripe marking a broken or new row reports here. The band is 2 to 6 px, and
the subject must be a row or cell whose rule is about the row's state or
paints nothing but the stripe. A selection or hover indicator stays silent,
as it does on a card.

```rust
// crates/core/src/checks/row_stripe.rs:102-104
/// Stripe thickness, in px, read as a row or cell marker.
const MIN_PX: f64 = 2.0;
const MAX_PX: f64 = 6.0;
```

```rust
// crates/core/src/checks/row_stripe.rs:65-88
re!(INSET_WORD_RE, r"(?i)\binset\b");
re!(
    VAR_NAME_RE,
    r"(?i)var\(\s*(--[-_A-Za-z0-9]+)\s*(?:,[^)]*)?\)"
);
// A token named for a colour or a status reads as that colour when no
// declaration of it is in reach.
re!(
    COLOUR_TOKEN_NAME_RE,
    format!(
        "(?i)(?:^|-)(?:{})(?:-|$)",
        [
            "accent", "red", "orange", "amber", "yellow", "lime", "green", "emerald", "teal",
            "cyan", "blue", "indigo", "violet", "purple", "magenta", "pink", "rose", "coral",
            "crimson", "scarlet", "danger", "error", "warning", "warn", "success", "critical",
            "negative", "positive", "alert",
        ]
        .join("|")
    )
);
re!(
    NO_PAINT_RE,
    r"(?i)^(?:none|transparent|inherit|initial|unset|revert|currentcolor)$"
);
```

```rust
// crates/core/src/checks/row_stripe.rs:238-270
/// What a colour value paints: `Some(true)` an accent, `Some(false)` a
/// neutral or nothing, `None` unknown (an unresolved token with no colour in
/// its name).
fn accent_colour(value: &str, lookup: &dyn Fn(&str) -> Option<String>) -> Option<bool> {
    let resolved = resolve_var_refs(value, &|name: &str| lookup(name), 0);
    let resolved = js::trim(&resolved);
    if resolved.is_empty() || NO_PAINT_RE.is_match(resolved) {
        return Some(false);
    }
    if let Some(caps) = VAR_NAME_RE.captures(resolved) {
        return COLOUR_TOKEN_NAME_RE.is_match(&caps[1]).then_some(true);
    }
    let colour = parse_any_color(Some(resolved))
        .or_else(|| find_shadow_color(resolved).and_then(|c| c.color));
    Some(colour.is_some_and(|c| is_accent(&c)))
}

fn is_accent(c: &Rgba) -> bool {
    is_row_stripe_accent(c)
}
```

```rust
// crates/core/src/checks/row_stripe.rs:41-64
re!(
    ROW_TAG_RE,
    r"(?i)(?:^|[^-_A-Za-z0-9.#\[:])(?:tr|td|th)(?:$|[^-_A-Za-z0-9])"
);
re!(
    ROW_ROLE_RE,
    r#"(?i)\[role\s*=\s*["']?(?:row|cell|gridcell|rowheader)["']?\s*\]"#
);
re!(
    STATUS_MARKER_RE,
    r"(?i)\.(?:is|has)-[-_A-Za-z0-9]|\.[A-Za-z0-9_-]+--[A-Za-z0-9]|\[\s*(?:data-[-_A-Za-z0-9]+|aria-invalid)"
);
re!(
    SELECTION_ATTR_RE,
    r#"(?i)\[\s*data-[-_A-Za-z0-9]+\s*[*^$|~]?=\s*["']?(?:selected|active|current|checked)(?:["'\s\]]|$)"#
);
```

```rust
// crates/core/src/checks/row_stripe.rs:255-312
/// OKLCH chroma a row stripe needs: a status colour sits well above it, a
/// slate divider below, though its channels spread past the card scans' 30.
pub const MIN_ROW_STRIPE_CHROMA: f64 = 0.07;

/// Whether a colour reads as an accent on a row: visible, and coloured
/// rather than a tinted grey.
pub fn is_row_stripe_accent(c: &Rgba) -> bool {
    c.alpha_or_one() >= 0.1
        && js::math_max3(c.r, c.g, c.b) - js::math_min3(c.r, c.g, c.b) >= 30.0
        && rgb_to_oklch_lc(c).1 >= MIN_ROW_STRIPE_CHROMA
}

fn in_band(px: f64) -> bool {
    (MIN_PX..=MAX_PX).contains(&px)
}

/// An inset box-shadow layer that is a stripe down the left or right edge:
/// `(thickness, edge)`.
fn inset_stripe(
    value: &str,
    lookup: &dyn Fn(&str) -> Option<String>,
) -> Option<(f64, &'static str)> {
    for layer in split_commas_outside_parens(value) {
        let layer = js::trim(layer);
        if !INSET_WORD_RE.is_match(layer) {
            continue;
        }
        let layer = resolve_var_refs(layer, &|name: &str| lookup(name), 0);
        let (colour, lengths) = match VAR_NAME_RE.find(&layer) {
            Some(var) => (
                accent_colour(var.as_str(), lookup),
                extract_shadow_lengths(&layer, Some((var.start(), var.end()))),
            ),
            None => match find_shadow_color(&layer) {
                Some(info) => (
                    Some(info.color.is_some_and(|c| is_accent(&c))),
                    extract_shadow_lengths(&layer, Some((info.start, info.end))),
                ),
                None => continue,
            },
        };
        if colour != Some(true) || lengths.len() < 2 {
            continue;
        }
        let at = |i: usize| lengths.get(i).copied().filter(|v| v.is_finite()).unwrap_or(0.0);
        let (x, y, blur, spread) = (at(0), at(1), at(2), at(3));
        if y != 0.0 || blur != 0.0 || spread != 0.0 || !in_band(x.abs()) {
            continue;
        }
        return Some((x.abs(), if x > 0.0 { "left" } else { "right" }));
    }
    None
}
```

`rgb_to_oklch_lc` reads a colour's OKLab lightness and chroma as the pair
`(lightness, chroma)`. The row-stripe accent test reads the second value, the
chroma, against `MIN_ROW_STRIPE_CHROMA`. It first decodes each 8-bit channel
to linear sRGB.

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

```rust
// crates/foundation/src/color.rs:524-538
/// A colour's OKLab lightness and chroma, `(L, C)`: the inverse of
/// [`oklab_to_rgb`] for the sRGB gamut, alpha ignored. Lightness runs 0..1;
/// chroma is about 0.37 at most for sRGB.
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

`.cbrt()` is the cube root, the same as a power of one third. The side-border
reader resolves each side's width, style, and colour as the
rule's own cascade leaves them: a later declaration wins unless an earlier one
is `!important`, so a shared `border-style: none` after the side border hides
it, and a reset before it does not. A box drawn top and bottom too is a frame.

```rust
// crates/core/src/checks/row_stripe.rs:315-354, 474-485
struct BorderSide {
    width: f64,
    styled: bool,
    colour: String,
    important: [bool; 3],
    named: Option<&'static str>,
}

impl BorderSide {
    fn initial() -> Self {
        BorderSide {
            width: 3.0,
            styled: false,
            colour: "currentcolor".to_string(),
            important: [false; 3],
            named: None,
        }
    }
    fn visible(&self) -> bool {
        self.styled
            && self.width > 0.0
            && !matches!(js::to_lower_case(&self.colour).as_str(), "transparent" | "none")
    }
}

// The side-border gate inside `border_stripe`: one visible chromatic side
// border 2 to 6 px wide on the left or right only, alone when no other side
// is drawn.
if sides[0].visible() && sides[2].visible() {
    return None;
}
for (side, edge, fallback) in [(3, "left", "border-left"), (1, "right", "border-right")] {
    let s = &sides[side];
    if s.visible() && in_band(s.width) && accent_colour(&s.colour, lookup) == Some(true) {
        let alone = (0..4).all(|other| other == side || !sides[other].visible());
        return Some((s.named.unwrap_or(fallback), s.width, edge, alone));
    }
}
None
```

```rust
// crates/core/src/checks/row_stripe.rs:520-606
/// Every rule in `content` that draws a side stripe on a status row or cell.
/// `tokens` are custom properties declared elsewhere in the project; the
/// sheet's own declarations win over them. `index` is the byte offset of the
/// rule's selector in `content`.
pub fn scan_css_text_for_row_stripe(content: &str, tokens: Option<&CustomProps>) -> Vec<PatternFinding> {
    if !content.contains("inset") && !content.contains("border-") {
        return Vec::new();
    }
    let text = COMMENT_RE.replace_all(content, |m: &regex::Captures| {
        m[0].bytes().map(|b| if b == b'\n' { '\n' } else { ' ' }).collect::<String>()
    });
    let own = collect_css_custom_props(&text);
    let lookup = |name: &str| -> Option<String> {
        own.get(name).or_else(|| tokens.and_then(|t| t.get(name))).cloned()
    };
    let mut findings = Vec::new();
    for m in RULE_RE.captures_iter(&text) {
        let raw = m.get(1).unwrap();
        let selector = js::trim(raw.as_str());
        if selector.is_empty() || selector.starts_with('@') {
            continue;
        }
        let kept: Vec<&str> = split_commas_outside_parens(selector)
            .into_iter()
            .map(js::trim)
            .filter(|part| {
                part_is_row_or_cell(part)
                    && !selector_is_state_indicator(part)
                    && !SELECTION_ATTR_RE.is_match(part)
            })
            .collect();
        if kept.is_empty() {
            continue;
        }
        let decls = cascade_decl_block(&m[2]);
        if decls
            .get("width")
            .and_then(|w| css_length_to_px(&resolve_var_refs(w, &lookup, 0)))
            .is_some_and(|w| w <= 40.0)
        {
            continue;
        }
        // A rounded row named only by class is a card, and the card scans
        // read it; a table or ARIA row or cell stays a row.
        let kept: Vec<&str> = if decls.iter().any(|(p, v)| p.contains("radius") && rounds(js::trim(v))) {
            kept.into_iter().filter(|part| part_is_table_or_aria_row(part)).collect()
        } else {
            kept
        };
        if kept.is_empty() {
            continue;
        }
        // The stripe, and whether the rule paints nothing else.
        let (detail, stripe_only) = if let Some((px, edge)) = decls
            .get("box-shadow")
            .and_then(|v| inset_stripe(v, &lookup))
        {
            let only = decls.iter().all(|(p, v)| !paints(p, v) || p == "box-shadow" || p.starts_with("box-shadow-"));
            (format!("inset box-shadow {}px stripe on a row or cell ({edge} edge)", number_to_string(px)), only)
        } else if let Some((prop, px, edge, alone)) = border_stripe(&m[2], &lookup) {
            let only = alone && decls.iter().all(|(p, v)| !paints(p, v) || p.starts_with("border"));
            (format!("{prop} {}px stripe on a row or cell ({edge} edge)", number_to_string(px)), only)
        } else {
            continue;
        };
        // A rule that paints more than the stripe reports for the branches
        // about a state only.
        let kept: Vec<&str> = kept.into_iter().filter(|part| stripe_only || selector_has_status_marker(part)).collect();
        if kept.is_empty() {
            continue;
        }
        let selector = collapse(&kept.join(", "));
        let snippet = format!("{selector} — {detail}");
        let leading = raw.as_str().len() - js::trim_start(raw.as_str()).len();
        findings.push(PatternFinding {
            id: "side-tab".to_string(),
            snippet,
            selector: Some(selector),
            index: Some(raw.start() + leading),
            severity: None,
        });
    }
    findings
}
```

### Context helpers

The tab and status context flags feed `BorderOpts`. `status_context` drops
the finding outright; `tab_context` gates the top or bottom band branch. The
browser reads them from the computed tree, the static adapter from the parsed
cascade.

```rust
// crates/core/src/browser/element_checks.rs:67-113
re!(
    ACTIVE_CLASS_RE,
    format!(
        "(?:^|[{ws}_-])(?:{a}|{c}|{s})(?:$|[{ws}_-])",
        ws = js::WS_CHARS,
        a = js::ci("active"),
        c = js::ci("current"),
        s = js::ci("selected")
    )
);

/// JS: checks.mjs#isTabContextElement(el)
pub fn is_tab_context_element(dom: &dyn Dom, el: ElId) -> bool {
    if closest_or_none(
        dom,
        el,
        "[aria-selected=\"true\"], [aria-current]:not([aria-current=\"false\"])",
    )
    .is_some()
    {
        return true;
    }
    let mut cur = Some(el);
    let mut depth = 0;
    while let Some(c) = cur {
        if depth >= 6 {
            break;
        }
        let cls = class_attr_or_prop(dom, c);
        if ACTIVE_CLASS_RE.is_match(&cls) {
            return true;
        }
        cur = dom.parent(c);
        depth += 1;
    }
    false
}

/// JS: checks.mjs#isStatusContextElement(el)
pub fn is_status_context_element(dom: &dyn Dom, el: ElId) -> bool {
    closest_or_none(
        dom,
        el,
        "[role=\"status\"], [role=\"alert\"], [role=\"alertdialog\"], [role=\"log\"], [aria-live=\"polite\"], [aria-live=\"assertive\"]",
    )
    .is_some()
}
```

```rust
// crates/html/src/adapters.rs:105-132
/// JS: checks.mjs#isTabContextElement(el)
pub fn is_tab_context_element(el: &StaticElement<'_>) -> bool {
    if el
        .closest("[aria-selected=\"true\"], [aria-current]:not([aria-current=\"false\"])")
        .is_some()
    {
        return true;
    }
    let mut cur = Some(*el);
    let mut depth = 0;
    while let Some(e) = cur {
        if depth >= 6 {
            break;
        }
        if ACTIVE_CLASS_RE.is_match(e.class_name()) {
            return true;
        }
        cur = e.parent_element();
        depth += 1;
    }
    false
}

/// JS: checks.mjs#isStatusContextElement(el)
pub fn is_status_context_element(el: &StaticElement<'_>) -> bool {
    el.closest("[role=\"status\"], [role=\"alert\"], [role=\"alertdialog\"], [role=\"log\"], [aria-live=\"polite\"], [aria-live=\"assertive\"]")
        .is_some()
}
```

### Stripe-child helpers

The regex engine's stripe-child matcher reads a Tailwind width utility and
gates it on the markup tag that contains it. These helpers decide that gate.

```rust
// crates/detect/src/regex_matchers.rs:1602-1634
re!(STRIPE_CHILD_HEIGHT_TOKEN_RE, r"h-(?:px\b|[0-9]|\[)");
re!(
    STRIPE_CHILD_ARIA_RE,
    r"(?i)aria-(?:current|selected)"
);
re!(STRIPE_CHILD_ROUNDED_FULL_RE, format!("{B}rounded-full{B}"));
re!(
    STRIPE_CHILD_CUE_RE,
    format!("{B}(?:shrink-0|rounded-[lres](?:-{W}+)?|left-0|right-0|inset-0|inset-y-0){B}")
);

/// Hyphen-safe class-token boundary: the byte before `index` must not be `-`
/// or an ASCII word character (mirrors JS `(?<![\w-])`; the `regex` crate has
/// no lookbehind).
fn hyphen_safe_prefix(text: &str, index: usize) -> bool {
    match text.as_bytes().get(index.wrapping_sub(1)) {
        Some(b) if index > 0 => !b.is_ascii_alphanumeric() && *b != b'-',
        _ => true,
    }
}

fn hyphen_safe_suffix(text: &str, end: usize) -> bool {
    !matches!(
        text.as_bytes().get(end),
        Some(b) if b.is_ascii_alphanumeric() || *b == b'-' || *b == b'.' || *b == b'/'
    )
}

fn scope_has_fixed_height(scope: &str) -> bool {
    STRIPE_CHILD_HEIGHT_TOKEN_RE.find_iter(scope).any(|m| {
        hyphen_safe_prefix(scope, m.start())
    })
}
```

```rust
// crates/detect/src/regex_matchers.rs:152-209
/// Opening-tag span that contains `index`, if any. `end` is the `>` byte.
fn markup_tag_span(line: &str, index: usize) -> Option<(usize, usize)> {
    let mut i = 0usize;
    while i < line.len() {
        let Some(rel) = line[i..].find('<') else {
            return None;
        };
        let tag_start = i + rel;
        let after = &line[tag_start + 1..];
        if !after.chars().next().is_some_and(|c| c.is_ascii_alphabetic()) {
            i = tag_start + 1;
            continue;
        }
        let mut tag_end: Option<usize> = None;
        scan_js(line, tag_start + 1, |ch, j, _p, _n, depth| {
            if ch == '>' && depth.brace == 0 {
                tag_end = Some(j);
                return true;
            }
            false
        });
        let Some(end) = tag_end else {
            return None;
        };
        if index >= tag_start && index <= end {
            return Some((tag_start, end));
        }
        i = end + 1;
    }
    None
}

/// JS: detect-text.mjs#containingMarkupTag (only its `text` is read).
fn containing_markup_tag(line: &str) -> impl Fn(usize) -> String + '_ {
    move |index: usize| {
        markup_tag_span(line, index)
            .map(|(start, end)| line[start..end + 1].to_string())
            .unwrap_or_else(|| line.to_string())
    }
}

fn is_self_closing_tag(tag: &str) -> bool {
    tag.trim_end_matches('>').trim_end().ends_with('/')
}

/// Text path cannot see the DOM. When this line holds a whole tag, require
/// it empty or self-closing. A class list with no `<` is a split JSX tag,
/// so emptiness is unknown and the other gates still apply.
fn stripe_child_markup_empty(line: &str, index: usize) -> bool {
    let Some((start, end)) = markup_tag_span(line, index) else {
        return true;
    };
    if is_self_closing_tag(&line[start..end + 1]) {
        return true;
    }
    let rest = line.get(end + 1..).unwrap_or("").trim_start();
    rest.starts_with("</")
}
```

```rust
// crates/core/src/checks/rules.rs:458-485
re!(
    TW_COLOR_BG,
    format!(
        r"{B}bg-(?:red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-{D}+{B}"
    )
);

/// JS: detect-text.mjs#TW_SOLID_CHROMATIC_BG_RE and checks.mjs#checkColors's
/// `colorBgMatch`, whose `\d+(?!\/)\b` skips a `bg-blue-500/10` opacity tint.
/// The `regex` crate has no lookahead: `\d+` is already maximal before the
/// word boundary, so the only thing left to test is the byte after it.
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
```

`{W}` in the cue regex expands to `[A-Za-z0-9_]`, the ASCII word character
class; `{B}`, `{D}`, and `{WS}` expand as stated at the top of this section.
`in_state_variant` keeps a utility behind a hover, focus, group, peer, aria,
or data variant from counting at rest; breakpoint and theme variants still
count.

### Browser adapter

```rust
// crates/core/src/browser/element_checks.rs:117-180
/// JS: checks.mjs#checkElementBordersDOM(el)
pub fn check_element_borders_dom(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    let tag = tag_lower(dom, el);
    if BORDER_SAFE_TAGS.contains(&tag.as_str()) {
        return Vec::new();
    }
    let rect = dom.rect(el);
    if rect.width < 20.0 || rect.height < 20.0 {
        return Vec::new();
    }
    let mut widths = [0.0f64; 4];
    let mut colors: [String; 4] = Default::default();
    for (i, s) in SIDES.iter().enumerate() {
        widths[i] = style_px(dom, el, &format!("border{s}Width"));
        colors[i] = dom.style(el, &format!("border{s}Color"));
    }
    let own_bg = parse_rgb_or_any(&dom.style(el, "backgroundColor"));
    let badge_like = own_bg.map_or(false, |c| c.alpha_or_one() > 0.1);
    let radius_value = dom.style(el, "borderRadius");
    let corners = if widths.iter().any(|&w| w > 0.0) {
        parse_radius_corners(Some(&radius_value), rect.width)
    } else {
        None
    };
    let mut hits = check_borders(
        &tag,
        &Sides {
            top: widths[0],
            right: widths[1],
            bottom: widths[2],
            left: widths[3],
        },
        &Sides {
            top: Some(colors[0].as_str()),
            right: Some(colors[1].as_str()),
            bottom: Some(colors[2].as_str()),
            left: Some(colors[3].as_str()),
        },
        pf0(&radius_value),
        &BorderOpts {
            badge_like,
            status_context: is_status_context_element(dom, el),
            tab_context: is_tab_context_element(dom, el),
            corners,
            box_size: (!radius_value.contains('/')).then_some([rect.width, rect.height]),
        },
    );
    let edge_rule = |h: &RuleHit| h.id == "side-tab" || h.id == "border-accent-on-rounded";
    if hits.iter().any(edge_rule) && crate::browser::painted::unpainted_text_box(dom, el).is_some() {
        hits.retain(|h| !edge_rule(h));
    }
    hits
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/browser/element_checks.rs`,
`crates/core/src/checks/css_scan.rs`, `crates/core/src/checks/row_stripe.rs`,
`crates/html/src/adapters.rs`, `crates/detect/src/regex_matchers.rs`.
