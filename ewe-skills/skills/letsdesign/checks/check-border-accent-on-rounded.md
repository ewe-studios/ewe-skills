---
id: border-accent-on-rounded
name: Border accent on rounded element
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/border-accent-blank-lines.css
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: border-accent-on-rounded

## 1. The law

A thick accent border on the top or the bottom of a rounded element clashes
with the rounded corners. The check reports a top or bottom band that is at
least 2 px wide, chromatic, and dominant, on a box whose radius is above 0.
Category: `slop`. Severity: `warning`.

The side-tab rule covers the left and right sides. This rule covers the top
and bottom band on a rounded card.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | The element tag. |
| `widths` | four numbers, px | The top, right, bottom, and left border widths. |
| `colors` | four colors | The border color on each side. |
| `radius` | number, px | The leading computed border-radius value. |
| `corners` | four numbers, px | The four corner radii, or unknown. |
| `statusContext` | boolean | The element sits in a live-region role. |
| `tabContext` | boolean | The element sits in a tab or nav context. |
| `badgeLike` | boolean | A `span` that paints its own background. |

## 3. Extraction

```mermaid
flowchart LR
  A[surface] --> B[top and bottom widths, colors, radius] --> C[dominant chromatic band on a rounded box] --> D[pass or fail]
```

### 3.1 Live server

Read the HTTP body and the linked CSS. Parse the HTML with `html5ever` or
`scraper` and the CSS with `cssparser`. The regex engine reads
`border-top` or `border-bottom` declarations. A server read cannot prove
layout; it reads the declared radius from the same rule or scope.

### 3.2 Live browser

Read `borderTopWidth`, `borderBottomWidth`, `borderTopColor`,
`borderBottomColor`, and `borderRadius` from `getComputedStyle`. The browser
form is the top or bottom branch of `check_element_borders_dom`. It reports
`border-accent-on-rounded` when the radius is above 0 and the band is at
least 2 px. It reads `statusContext` from the DOM by walking the ancestor
chain for a live region; when set, the check drops the element before the
branch runs.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. Read the author cascade with
`cssparser` and `selectors`. The static adapter `check_element_borders` reads
the same values, and reads `statusContext` from the parsed tree with the same
live-region `closest` walk as the browser. Limits: no layout, no media
evaluation, no interaction state. An elliptical corner is read by its
horizontal radius only.

### 3.4 Mobile, Kotlin, or Swift file

This rule is web-only. Native surfaces use `not-applicable`: a top or bottom
accent on a native card has no shared slop reading. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is the top or bottom branch of `check_borders`. For a top or bottom
side:

- The width must be at least 2.0 px and dominant: the widest other side is at
  most 1.0 px or at most half of the band.
- The color must not be neutral. Neutral is an RGB spread below 30.
- The radius must be above 0.

| Gate | Condition |
|---|---|
| Width | `w >= 2.0` |
| Dominance | `max_other <= 1.0` or `w >= max_other * 2.0` |
| Color | not `is_neutral_color` |
| Radius | `radius > 0.0` |

The short law from the source:

```rust
} else if radius > 0.0 && w >= 2.0 {
    findings.push(RuleHit::new(
        "border-accent-on-rounded",
        format!("border-{sn}: {w_s}px + border-radius: {r_s}px"),
    ));
}
```

Pass: no top or bottom side meets the gates. Fail: one meets all gates. There
is no advisory condition. The regex engine reports at 1 px in a Tailwind
class inside a rounded scope and at 3 px in plain CSS that declares a radius.

### Portable algorithm

1. Read, per element: the tag name; the four border widths and colors in the
   order top, right, bottom, left; the leading border-radius; the four corner
   radii, or unknown; and the status, tab, and badge context flags.
2. Skip when the tag is in `BORDER_SAFE_TAGS` and the element is not a
   badge-like `span`. `BORDER_SAFE_TAGS` is `SAFE_TAGS` without `label`, in
   order: `blockquote`, `nav`, `a`, `input`, `textarea`, `select`, `pre`,
   `code`, `span`, `th`, `td`, `tr`, `li`, `button`, `hr`, `html`, `head`,
   `body`, `script`, `style`, `link`, `meta`, `title`, `br`, `img`, `svg`,
   `path`, `circle`, `rect`, `line`, `polyline`, `polygon`, `g`, `defs`,
   `use`. A badge-like `span` is a `span` that paints its own background, so
   it is not skipped. Skip when the status context is set: the element or an
   ancestor matches `[role="status"]`, `[role="alert"]`,
   `[role="alertdialog"]`, `[role="log"]`, `[aria-live="polite"]`, or
   `[aria-live="assertive"]`. Skip when the box
   is a circle: the box size and the four corners are read, the width and the
   height are each above 0, the larger side is at most `CIRCLE_MAX_ASPECT` =
   1.1 times the smaller side, and every corner is rounded to at least half
   the shorter side, with a 0.5 px tolerance. A box whose size or corners are
   unknown is not a circle.
3. For a top or bottom side only, with width `w` and color `c`:
   1. Skip when `w < 1.0` or the color is neutral (the RGB channel spread is
      below 30).
   2. Let `max_other` be the largest width on the other three sides. Skip
      unless `w >= 2.0` and (`max_other <= 1.0` or `w >= max_other * 2.0`).
   3. Report `border-accent-on-rounded` when `radius > 0.0` and `w >= 2.0`.
4. Pass when no top or bottom side meets the gates. Fail when one does. There
   is no advisory condition. The left and right sides are the `side-tab`
   rule. The regex engine reports at 1 px in a Tailwind class inside a rounded
   scope and at 3 px in plain CSS that declares a radius.

## 5. Result JSON

```json
{
  "check": "border-accent-on-rounded",
  "surface": "browser",
  "target": "src/Panel.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "border-accent-on-rounded",
      "severity": "warning",
      "message": "A 3px colored top band sits on a box rounded 4px.",
      "selector": ".panel",
      "file": "src/Panel.tsx",
      "line": 18,
      "snippet": "border-top: 3px solid #eb5747; border-radius: 4px;",
      "values": { "side": "top", "widthPx": 3, "radiusPx": 4 },
      "advisory": false
    }
  ],
  "inputs": { "widthsPx": [3, 0, 0, 0], "radiusPx": 4 },
  "evidence": { "file": "src/Panel.tsx", "line": 18 },
  "notes": []
}
```

## 6. Examples

Should flag. A colored top band on a rounded panel.

```html
<div class="panel" style="border-top: 3px solid #eb5747; border-radius: 4px;">Panel</div>
```

Should pass. The same band on a square box is a section rule, not an accent.

```html
<div class="panel" style="border-top: 3px solid #eb5747; border-radius: 0;">Panel</div>
```

Fixture: `tests/fixtures/antipatterns/side-tab-far-corners.html` holds two
should-flag panels with `border-top: 3px` and a 4 px radius. The golden file
`detect-fixture-text-side-tab-far-corners-html.json` reports them.

The declared fixture `tests/fixtures/antipatterns/border-accent-blank-lines.css`
proves that blank lines do not change the answer. Its golden file
`detect-fixture-json-border-accent-blank-lines-css.json` reports five
findings, one for each FLAG case, and none for the PASS cases.

Verified against: fixture `tests/fixtures/antipatterns/border-accent-blank-lines.css`; golden `tests/oracle/golden/detect-fixture-json-border-accent-blank-lines-css.json` (five findings). The example fixture `side-tab-far-corners.html` adds two findings in `tests/oracle/golden/detect-fixture-text-side-tab-far-corners-html.json`.

## 7. Source fidelity

The Rust law is `check_borders` in `crates/core/src/checks/rules.rs`, the
same function as `side-tab`. The browser adapter is
`check_element_borders_dom` in `crates/core/src/browser/element_checks.rs`.
The static adapter is `check_element_borders` in
`crates/html/src/adapters.rs`. The JavaScript original is
`checks.mjs#checkBorders`. No `JS-PARITY` note exists for this check.

The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small probe with `playwright` or `puppeteer` that reads the
two border widths, the two colors, and the radius, then applies the gate. The
probe cannot prove author intent.

A runnable browser probe that applies the portable algorithm:

```javascript
// border-accent-probe.mjs — run: node border-accent-probe.mjs <url>
// Needs playwright: npm i playwright. It reads the computed box, not intent.
import { chromium } from "playwright";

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
const findings = await page.evaluate(({ NEUTRAL_SPREAD }) => {
  const out = [];
  for (const el of document.querySelectorAll("*")) {
    const cs = getComputedStyle(el);
    const widths = ["Top", "Right", "Bottom", "Left"].map((s) => parseFloat(cs[`border${s}Width`]) || 0);
    if (widths[0] < 1 && widths[2] < 1) continue;
    const colors = ["Top", "Right", "Bottom", "Left"].map((s) => cs[`border${s}Color`]);
    const radius = parseFloat(cs.borderRadius) || 0;
    for (const i of [0, 2]) {
      const w = widths[i];
      if (w < 1) continue;
      const c = parseRgb(colors[i]);
      if (!c || spread(c) < NEUTRAL_SPREAD) continue;
      const maxOther = Math.max(...widths.filter((_, j) => j !== i));
      if (!(w >= 2.0 && (maxOther <= 1.0 || w >= maxOther * 2.0))) continue;
      if (radius > 0 && w >= 2.0) {
        const sn = ["Top", "Right", "Bottom", "Left"][i].toLowerCase();
        out.push(`border-accent-on-rounded border-${sn}: ${w}px + border-radius: ${radius}px`);
      }
    }
  }
  return out;
}, { NEUTRAL_SPREAD });
console.log(JSON.stringify({ check: "border-accent-on-rounded", status: findings.length ? "fail" : "pass", findings }, null, 2));
await browser.close();
```

The probe cannot read the safe-tag, status-context, or circle gates.

## 9. Limits

- A band on a card rounded only away from the band, with the leading radius 0,
  is reported by the `side-tab` band branch, not here.
- A neutral top or bottom rule is a divider and passes.
- The static engine cannot prove layout, so it may report a band the browser
  drops because the element paints nothing.
- A band inside a live region passes: `status_context` drops the element when
  it or an ancestor is `[role="status"]`, `[role="alert"]`,
  `[role="alertdialog"]`, `[role="log"]`, `[aria-live="polite"]`, or
  `[aria-live="assertive"]`. The browser reads that from the computed tree,
  the static engine from the parsed tree.
- The regex engine resolves the radius from the match's own element in the
  stylesheet. `element_declares_radius` reads the match's own rule scope (a
  radius on a pseudo-element rule that holds the accent counts), asks the
  stylesheet index for rules tied to the match's box, and reads indented Sass
  as its own scope. Where it cannot see through the scope it returns `None`,
  and the matcher falls back to `has_border_radius` on the surrounding text.
  A radius the reader cannot see through is asserted, not read.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}`, `{D}`, and `{WS}` expand to word boundary, digit, and whitespace.

### Regex matcher

```rust
// crates/detect/src/regex_matchers.rs:1635-1646
re!(BORDER_ACCENT_TW_RE, format!("{B}border-[tb]-({D}+){B}"));
re!(ANIMATE_SPIN_RE, format!("{B}animate-spin{B}"));
re!(
    BORDER_ACCENT_CSS_RE,
    format!(
        "{}(?:{}|{}){WS}*:{WS}*({D}+){}{WS}+{}",
        ci("border-"),
        ci("top"),
        ci("bottom"),
        ci("px"),
        ci("solid")
    )
);
```

```rust
// crates/detect/src/regex_matchers.rs:2565-2586
Matcher {
    id: "border-accent-on-rounded",
    find_all: |l| all(&BORDER_ACCENT_TW_RE, l),
    test: |m, line| {
        let scope = containing_markup_tag(line)(m.index);
        has_rounded(&scope)
            && num(m.g(1)) >= 1.0
            && !ANIMATE_SPIN_RE.is_match(&scope)
    },
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "border-accent-on-rounded",
    find_all: |l| all(&BORDER_ACCENT_CSS_RE, l),
    test: |m, scope| {
        num(m.g(1)) >= 3.0
            && scope
                .element_declares_radius(m)
                .unwrap_or_else(|| has_border_radius(scope))
    },
    fmt: |m, _| m.whole().to_string(),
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

### Core law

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

The static adapter and the browser adapter read the same four widths, colors,
radius, and corners, then call `check_borders` with the context flags. The
top or bottom branch shown earlier is the part that decides this rule; the
full adapters and the context helpers follow.

### Static HTML adapter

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
    // An accent on any edge is gated on the corners (left and right by the
    // rounded-card decision, top and bottom by r6-t2-side-tab-bands).
    // A percentage radius resolves against the border box, the size the
    // circle test reads, where that size is known.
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
            // An elliptical corner (`50% / 4px`) is read by its horizontal
            // radius only, so it leaves the circle test unread.
            box_size,
        },
    )
}
```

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
    // An accent on any edge is gated on the corners (left and right by the
    // rounded-card decision, top and bottom by r6-t2-side-tab-bands), so read
    // them out of the one radius value once any side carries a border.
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
            // `parse_radius_corners` keeps the horizontal radii only, so an
            // elliptical corner (`50% / 4px`) leaves the circle test unread.
            box_size: (!radius_value.contains('/')).then_some([rect.width, rect.height]),
        },
    );
    // A band across a rounded card's top or bottom a visitor cannot see (a
    // mega-menu panel at opacity 0, visibility hidden) shows no edge. Asked
    // only once the border path has reported.
    let edge_rule = |h: &RuleHit| h.id == "side-tab" || h.id == "border-accent-on-rounded";
    if hits.iter().any(edge_rule) && crate::browser::painted::unpainted_text_box(dom, el).is_some() {
        hits.retain(|h| !edge_rule(h));
    }
    hits
}
```

### Context extraction

`status_context` drops the element outright; `tab_context` gates the
`side-tab` band branch beside this rule. The browser reads both from the
computed tree, the static adapter from the parsed cascade.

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

### Radius from the stylesheet

The regex engine's `Scope::element_declares_radius` decides whether a radius
declaration styles the match's own element rather than some other box.

```rust
// crates/detect/src/regex_matchers.rs:1184-1202
pub fn element_declares_radius(&self, m: &MatchCtx) -> Option<bool> {
    let e = self.element.as_ref()?;
    let source = e.source.get_or_init(|| SourceText::new(e.lines));
    let index_text = style_index_text(e.block_context, source, e.i, m.index, e.style_text)?;
    if e.sass {
        let (chunks, _) = sass_scope_statements(source, e.i);
        return Some(chunks.iter().any(|c| declares_radius(c)));
    }
    let index = e.index.get_or_init(|| CssHostIndex::new(index_text));
    let pos = source.offset(e.i, m.index);
    // With no brace or template quote before it the text around the match
    // is not one scope; the index holds a template's top-level declarations.
    let in_block = block_bounds(source.text().as_bytes(), pos).0 > 0;
    let own_scope = in_block && {
        let (chunks, _) = brace_scope_statements(source, e.i, m.index);
        chunks.iter().any(|(statements, _)| declares_radius(statements))
    };
    Some(own_scope || index.declaration_declares_radius(pos))
}
```

```rust
// crates/detect/src/regex_matchers.rs:1112-1140
/// Whether some statement declares a radius. A statement that might bring
/// one in unseen (a mixin, `@apply`) is not one.
fn declares_radius(statements: &[String]) -> bool {
    statements.iter().any(|s| {
        !is_unseen_declaration_source(s)
            && split_declaration(s).is_some_and(|(prop, _)| is_radius_property(&prop))
    })
}

/// The text a stylesheet index is built on for the match at `at` on line `i`:
/// the source itself in stylesheet text, a component file's blanked `<style>`
/// text (`style_text`) when the match sits inside one, `None` in markup.
pub fn style_index_text<'s>(
    block_context: bool,
    source: &'s SourceText,
    i: usize,
    at: usize,
    style_text: Option<&'s (String, Vec<(usize, usize)>)>,
) -> Option<&'s str> {
    if block_context {
        return Some(source.text());
    }
    let pos = source.offset(i, at);
    let (text, spans) = style_text?;
    spans
        .iter()
        .any(|(s, e)| *s <= pos && pos <= *e)
        .then_some(text.as_str())
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/browser/element_checks.rs`, `crates/html/src/adapters.rs`,
`crates/detect/src/regex_matchers.rs`.
