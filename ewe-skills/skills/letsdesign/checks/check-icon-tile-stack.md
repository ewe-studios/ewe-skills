---
id: icon-tile-stack
name: Icon tile stacked above heading
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/html/src/engine.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/icon-tile-stack.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: icon-tile-stack

## 1. The law

A small rounded-square icon tile that sits above a heading is the universal
generated feature-card shape. The check reports a heading whose previous
sibling is a 32 to 128 px square-ish tile with a visible background or border
that holds an icon. Category: `slop`. Severity: `warning`.

The shape matters because it repeats in every generator output and reads as a
default nobody chose.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `headingTag` | string | `h1` to `h6`. |
| `headingText` | string | The heading text. |
| `headingTop` | number, px | The heading box top edge, browser only. |
| `headingLeft` | number, px | The heading box left edge, browser only. |
| `siblingTag` | string | The tag of the previous sibling. |
| `siblingWidth` | number, px | The tile width. |
| `siblingHeight` | number, px | The tile height. |
| `siblingBottom` | number, px | The tile box bottom edge, browser only. |
| `siblingRight` | number, px | The tile box right edge, browser only. |
| `siblingBgColor` | color | The tile background color. |
| `siblingBgImage` | string | The tile background image. |
| `siblingBorderWidth` | number, px | The tile border or ring width. |
| `siblingBorderRadius` | number, px | The tile corner radius. |
| `hasIconChild` | boolean | The tile holds an icon, an SVG, or an emoji. |
| `iconChildWidth` | number, px | The icon width. |

## 3. Extraction

```mermaid
flowchart LR
  A[surface] --> B[heading and previous sibling box] --> C[size, ratio, paint, and icon gate] --> D[pass or fail]
```

### 3.1 Live server

A server read cannot prove this check: it needs the sibling order and the
computed or declared sizes. A server read that only has HTTP bytes returns
`unknown`.

### 3.2 Live browser

Read `getComputedStyle` and `getBoundingClientRect` for each heading and its
previous element sibling. The browser form reads the same `IconTileOpts` the
static adapter does, plus the measured tile position so a tile far above the
heading does not count.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static engine runs
`icon-tile-stack` on `h1,h2,h3,h4,h5,h6` and calls `check_element_icon_tile`
in `crates/html/src/adapters.rs`. It reads the previous sibling, its declared
width, height, background, border, and radius, and looks for an `svg`,
`i[data-lucide]`, `i[class*="fa-"]`, `i[class*="icon"]`, or an inline emoji.
Limits: no layout, so a tile wrapped several levels up is not measured.

### 3.4 Mobile, Kotlin, or Swift file

The rule has no native analogue. Native feature cards do not use the same
icon-tile-above-heading shape as a slop signal. It is `not-applicable`. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `check_icon_tile` in `crates/core/src/checks/rules.rs`.

| Gate | Condition |
|---|---|
| Heading | tag is `h1` to `h6`, or a card title |
| Sibling | exists, and is not a heading |
| Width | 32 to 128 px inclusive |
| Height | 32 to 128 px inclusive |
| Ratio | width / height between 0.7 and 1.4 |
| Paint | background alpha >= 0.05, a background image, or a border width above 0 |
| Not a circle | radius < half the width |
| Icon | an icon child, or an inline emoji, and the icon is not the whole tile |

The short law from the source:

```rust
if !(w >= 32.0 && w <= 128.0) { return Vec::new(); }
if !(h >= 32.0 && h <= 128.0) { return Vec::new(); }
let ratio = w / h;
if ratio < 0.7 || ratio > 1.4 { return Vec::new(); }
```

The background alpha floor is `ICON_TILE_MIN_BG_ALPHA` = 0.05. A Tailwind
`/10` tint computes to alpha 0.1 and still counts. A zero-blur box-shadow
ring counts as the tile border when the layer paints at alpha at least
`FAINT_PAINT_ALPHA` (0.05), has no offset and no blur, and has spread at
least 0.5 px. `heading_is_card_title` widens the anchor to a card title set
on a non-heading tag: a `div` or `span` laid out as `block` or `flow-root`,
with 2 to 80 UTF-16 code units of its own text, no element children, a
computed `font-weight` of 600 or more and `font-size` of 16 px or more, and
no heading, `a`, `button`, or `label` ancestor. The static engine always
passes `false`, so only the browser recognises the card title.
`masked_icon_child` reads a masked icon: a descendant of the tile whose
computed `mask-image` or `-webkit-mask-image` is `url(...)` over a fill,
the way Framer ships its icon component. The browser tries it when the
standard icon selector finds nothing. Pass: no heading meets all gates.
Fail: one does. There is no advisory condition.

### Portable algorithm

Use the input names from section 2. Run the gates in order; a gate that
fails stops the check.

1. Heading: `headingTag` is `h1` to `h6`, or a card title. A card title is
   a `div` or `span` with `display: block` or `flow-root`, 2 to 80 UTF-16
   code units of own text, no element children, `font-weight >= 600`,
   `font-size >= 16`, and no heading, `a`, `button`, or `label` ancestor.
   The static engine does not read a card title and keeps the `h1` to `h6`
   anchor alone.
2. Sibling, with the browser wrapper climb. The static engine reads the
   previous element sibling only. The browser finds the tile by
   `label_before_heading`: the heading's previous element sibling, or,
   while the heading (then each wrapper above it) is the first element
   child of its parent, that wrapper's previous element sibling, at most 4
   wrapper levels up (`LABEL_CLIMB_LEVELS`). `body` and `html` end the
   climb. The found element is then resolved by `tile_box`: a
   `display: contents` wrapper stands for its last element child, and a
   wrapper that paints nothing around a single child of its own size
   stands for that child, at most 3 wrappers deep. `siblingTag` must not
   be a heading tag.
3. Climb gap, browser only: when the tile was found by climbing at least
   one wrapper, keep it only when it sits near and above the heading. The
   tile box must not start below the heading's bottom, and the gap
   `max(headingTop - siblingBottom, headingLeft - siblingRight, 0)` must be
   at most 96 px (`LABEL_CLIMBED_MAX_GAP_PX`). The static engine measures
   neither and keeps the declared finding.
4. Width: `32 <= siblingWidth <= 128` (px).
5. Height: `32 <= siblingHeight <= 128` (px).
6. Ratio: `0.7 <= siblingWidth / siblingHeight <= 1.4`.
7. Paint: `siblingBgColor` has alpha 0.05 or more, or `siblingBgImage` is a
   non-empty value other than `none`, or `siblingBorderWidth > 0`. A
   zero-blur box-shadow ring counts as the border when the layer paints at
   alpha at least 0.05 (`FAINT_PAINT_ALPHA`), has zero offset (`x == 0` and
   `y == 0`), has zero blur (`blur == 0`), and has spread 0.5 or more.
8. Not a circle: `siblingBorderRadius < siblingWidth / 2`.
9. Icon: `hasIconChild` is true, and the icon is not the whole tile
   (`iconChildWidth < 0.95 * siblingWidth` when the width is known).
10. Browser only, when both `headingTop` and `siblingBottom` are measured:
    `siblingBottom <= headingTop + 4.0`. The tile's bottom edge must not
    extend more than 4 px below the heading's top edge; when it does, the
    tile is not sitting above the heading and the check passes.

Fail when every gate holds. Report `values.tileWidthPx`,
`values.tileHeightPx`, `values.headingTag`, and `values.headingText`.

## 5. Result JSON

```json
{
  "check": "icon-tile-stack",
  "surface": "browser",
  "target": "src/Features.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "icon-tile-stack",
      "severity": "warning",
      "message": "An 80x80px icon tile sits above the h3 heading.",
      "selector": "h3",
      "file": "src/Features.tsx",
      "line": 170,
      "snippet": "<div class=\"icon-pastel\"><svg>...</svg></div><h3>Lightning Fast</h3>",
      "values": {
        "tileWidthPx": 80,
        "tileHeightPx": 80,
        "headingTag": "h3",
        "headingText": "Lightning Fast"
      },
      "advisory": false
    }
  ],
  "inputs": { "tileWidthPx": 80, "tileHeightPx": 80, "headingTag": "h3" },
  "evidence": { "file": "src/Features.tsx", "line": 170 },
  "notes": []
}
```

## 6. Examples

Should flag. An 80 px rounded tile with an SVG above a heading.

```html
<div class="icon" style="width:80px;height:80px;border-radius:20px;background:#eff6ff"><svg width="40" height="40"></svg></div>
<h3>Lightning Fast</h3>
```

Should pass. A round avatar above a name, which is a circle and not a
rounded square.

```html
<div class="avatar" style="width:64px;height:64px;border-radius:50%;background:#f59e0b"></div>
<h3>Sarah Chen</h3>
```

Fixture: `tests/fixtures/antipatterns/icon-tile-stack.html`. The golden file
`detect-fixture-text-icon-tile-stack-html.json` reports 7 icon-tile-stack
findings.

Verified against: fixture `tests/fixtures/antipatterns/icon-tile-stack.html`; golden `tests/oracle/golden/detect-fixture-text-icon-tile-stack-html.json` (seven icon-tile-stack findings, plus incidental findings from other rules).

## 7. Source fidelity

The Rust law is `check_icon_tile` in `crates/core/src/checks/rules.rs`. The
static adapter is `check_element_icon_tile` in `crates/html/src/adapters.rs`,
wired from `crates/html/src/engine.rs`. The JavaScript original is
`checks.mjs#checkIconTile`. No `JS-PARITY` note exists for this check. The
code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, run this Python script on an HTML file. It walks the tree with the
standard library `html.parser`, reads each heading's previous sibling tile,
applies the portable algorithm, and prints the `CheckResult`.

```python
#!/usr/bin/env python3
"""icon-tile-stack fallback: check each heading's previous sibling tile,
print the CheckResult. Stdlib html.parser only."""
import json
import re
import sys
from html.parser import HTMLParser

HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}
PROP = re.compile(r"([a-z-]+)\s*:\s*([^;]+)", re.I)

def parse_decls(style):
    out = {}
    for m in PROP.finditer(style):
        out[m.group(1).strip().lower()] = m.group(2).strip()
    return out

def px(v):
    v = v.strip()
    if v.endswith("px"):
        try:
            return float(v[:-2])
        except ValueError:
            return None
    try:
        return float(v)
    except ValueError:
        return None

def alpha_of(color):
    m = re.search(r"rgba?\(([^)]*)\)", color, re.I)
    if m:
        parts = [p.strip() for p in re.split(r"[,/]", m.group(1))]
        if len(parts) >= 4:
            p = parts[3]
            return (float(p.rstrip("%")) / 100.0) if p.endswith("%") else float(p)
    if re.match(r"^#[0-9a-fA-F]{8}$", color):
        return int(color[7:9], 16) / 255.0
    if re.match(r"^#[0-9a-fA-F]{4}$", color):
        return int(color[4] * 2, 16) / 255.0
    return None

class IconTileParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.findings = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        icon = tag == "svg" or (tag == "i" and (
            "data-lucide" in d or "fa-" in (d.get("class", "") or "") or "icon" in (d.get("class", "") or "")))
        node = {"tag": tag.lower(), "style": d.get("style", ""), "icon": icon,
                "text": "", "children": []}
        if self.stack:
            self.stack[-1]["children"].append(node)
        if tag.lower() not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if not self.stack:
            return
        t = tag.lower()
        if t in HEADINGS:
            node = self.stack.pop()
            parent = self.stack[-1] if self.stack else None
            if parent is not None:
                siblings = parent["children"]
                if node in siblings and siblings.index(node) > 0:
                    self.check(t, node["text"].strip(), siblings[siblings.index(node) - 1])
            if node["icon"] and self.stack:
                self.stack[-1]["icon"] = True
            return
        # pop matching tag (best effort)
        if self.stack[-1]["tag"] == t:
            node = self.stack.pop()
            if node["icon"] and self.stack:
                self.stack[-1]["icon"] = True

    def handle_data(self, data):
        if self.stack:
            self.stack[-1]["text"] += data

    def check(self, heading_tag, heading_text, sib):
        style = parse_decls(sib["style"])
        w, h = px(style.get("width", "")), px(style.get("height", ""))
        if w is None or h is None:
            return
        if not (32.0 <= w <= 128.0) or not (32.0 <= h <= 128.0):
            return
        ratio = w / h
        if ratio < 0.7 or ratio > 1.4:
            return
        bg = style.get("background-color", "")
        img = style.get("background-image", style.get("background", ""))
        bg_visible = (alpha_of(bg) or 0.0) >= 0.05 or (img and img.strip().lower() not in ("", "none"))
        border = px(style.get("border-top-width", style.get("border-width", "0"))) or 0.0
        if not bg_visible and border <= 0.0:
            return
        radius = px(style.get("border-radius", "")) or 0.0
        if radius >= w / 2.0:
            return
        if not sib["icon"]:
            return
        text = heading_text[:60]
        self.findings.append({"tileWidthPx": round(w), "tileHeightPx": round(h),
                              "headingTag": heading_tag, "headingText": text,
                              "snippet": "%sx%spx icon tile above %s \"%s\"" % (round(w), round(h), heading_tag, text)})

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    parser = IconTileParser()
    parser.feed(text)
    result = {
        "check": "icon-tile-stack", "surface": "html", "target": target,
        "status": "fail" if parser.findings else "pass", "severity": "warning",
        "findings": [{"check": "icon-tile-stack", "severity": "warning",
                      "message": "An %sx%spx icon tile sits above the %s heading." % (
                          f["tileWidthPx"], f["tileHeightPx"], f["headingTag"]),
                      "selector": f["headingTag"], "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in parser.findings],
        "inputs": {}, "evidence": {},
        "notes": ["Computed values and stylesheet rules are not resolved; only inline styles are read. The icon-fills-tile sub-gate is not applied."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove a mockup, and it reads inline styles only, not the
author cascade or computed values.

## 9. Limits

- A tile below 32 px or above 128 px is out of range and passes.
- A tile whose radius is at least half its width is a circle and passes.
- A tile whose icon fills the whole tile is a picture, not a tile.
- In the browser the tile must sit near and above the heading. The 4 px
  bottom-overlap gate always applies; a tile found by climbing a wrapper
  (`label_before_heading`, at most 4 wrapper levels, then `tile_box`, at
  most 3 box-resolving wrappers) is also kept only when the gap between the
  two boxes is at most 96 px (`LABEL_CLIMBED_MAX_GAP_PX`) and the tile does
  not start below the heading. The static engine measures neither and keeps
  the declared finding.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`is_heading_tag` checks the h1-to-h6 set. The static adapter resolves the
declared values into `IconTileOpts` and calls the shared law; the browser
adapter fills the same struct with measured values, sets
`heading_is_card_title` from `is_card_title`, and reads the ring alpha floor
`FAINT_PAINT_ALPHA`, all embedded below. The browser adapter finds the tile
through the wrapper climb — `label_before_heading`, then `tile_box` — and
gates a climbed tile on `label_near_heading` and its 96 px gap.

```rust
// crates/core/src/checks/rules.rs:1691-1757
/// The background alpha at which an icon tile's tint is drawn.
pub const ICON_TILE_MIN_BG_ALPHA: f64 = 0.05;

/// JS: checks.mjs#checkIconTile
pub fn check_icon_tile(opts: &IconTileOpts) -> Vec<RuleHit> {
    if !is_heading_tag(&opts.heading_tag) && !opts.heading_is_card_title {
        return Vec::new();
    }
    let sibling_tag = match opts.sibling_tag.as_deref() {
        None | Some("") => return Vec::new(),
        Some(t) => t,
    };
    if is_heading_tag(sibling_tag) {
        return Vec::new();
    }
    let w = opts.sibling_width;
    let h = opts.sibling_height;
    if !(w >= 32.0 && w <= 128.0) {
        return Vec::new();
    }
    if !(h >= 32.0 && h <= 128.0) {
        return Vec::new();
    }
    let ratio = w / h;
    if ratio < 0.7 || ratio > 1.4 {
        return Vec::new();
    }
    // Tailwind's `/10` tint computes to an alpha of exactly 0.1, and a tint
    // that faint still draws the tile.
    let bg_visible = opts
        .sibling_bg_color
        .map_or(false, |c| c.a.map_or(false, |a| a >= ICON_TILE_MIN_BG_ALPHA))
        || opts
            .sibling_bg_image
            .as_deref()
            .map_or(false, |s| !s.is_empty() && s != "none");
    let border_visible = opts.sibling_border_width > 0.0;
    if !bg_visible && !border_visible {
        return Vec::new();
    }
    if opts.sibling_border_radius >= w / 2.0 {
        return Vec::new();
    }
    if !opts.has_icon_child {
        return Vec::new();
    }
    if num_truthy(opts.icon_child_width) && opts.icon_child_width >= w * 0.95 {
        return Vec::new();
    }
    if num_truthy(opts.heading_top)
        && num_truthy(opts.sibling_bottom)
        && opts.sibling_bottom > opts.heading_top + 4.0
    {
        return Vec::new();
    }
    let text = slice_utf16_start(js::trim(opts.heading_text.as_deref().unwrap_or("")), 60);
    vec![RuleHit::new(
        "icon-tile-stack",
        format!(
            "{}x{}px icon tile above {} \"{}\"",
            number_to_string(math_round(w)),
            number_to_string(math_round(h)),
            opts.heading_tag,
            text
        ),
    )]
}
```

```rust
// crates/html/src/adapters.rs:1327-1383
/// JS: checks.mjs#checkElementIconTile(el, tag, window)
pub fn check_element_icon_tile(el: &StaticElement<'_>, tag: &str) -> Vec<RuleHit> {
    if !is_heading_tag(tag) {
        return Vec::new();
    }
    let Some(sibling) = el.previous_element_sibling() else {
        return Vec::new();
    };
    let sib_style = sibling.style();
    let sib_width = pf0(sv(sib_style, "width"));
    let sib_height = pf0(sv(sib_style, "height"));
    let icon_child =
        sibling.query_selector("svg, i[data-lucide], i[class*=\"fa-\"], i[class*=\"icon\"]");
    let mut icon_width = 0.0;
    if let Some(icon) = icon_child.as_ref() {
        let w = parse_float(sv(icon.style(), "width"));
        if num_truthy(w) {
            icon_width = w;
        } else {
            let a = parse_float(icon.get_attribute("width").unwrap_or(""));
            icon_width = if num_truthy(a) { a } else { 0.0 };
        }
    }
    let sib_direct_text = sibling.direct_text();
    let has_inline_emoji_icon =
        sibling.children().is_empty() && is_emoji_only_text(&sib_direct_text);
    check_icon_tile(&IconTileOpts {
        heading_tag: tag.to_string(),
        heading_text: Some(el.text_content()),
        heading_top: 0.0,
        sibling_tag: Some(sibling.tag_lower()),
        sibling_width: sib_width,
        sibling_height: sib_height,
        sibling_bottom: 0.0,
        sibling_bg_color: parse_rgb(sv_opt(sib_style, "backgroundColor")),
        sibling_bg_image: Some(sv(sib_style, "backgroundImage").to_string()),
        // A ring drawn by a zero-blur box-shadow (`ring-1`) is the tile's
        // border as far as a reader can tell.
        sibling_border_width: pf0(sv(sib_style, "borderTopWidth")).max(
            impeccable_core::checks::measures::parse_shadow_layers(sv(sib_style, "boxShadow"))
                .iter()
                .filter(|l| {
                    l.alpha >= impeccable_core::checks::measures::FAINT_PAINT_ALPHA
                        && l.x == 0.0
                        && l.y == 0.0
                        && l.blur == 0.0
                        && l.spread >= 0.5
                })
                .map(|l| l.spread)
                .fold(0.0, f64::max),
        ),
        sibling_border_radius: resolve_border_radius_px(sib_style, sib_width),
        has_icon_child: icon_child.is_some() || has_inline_emoji_icon,
        icon_child_width: icon_width,
        heading_is_card_title: false,
    })
}
```

```rust
// crates/foundation/src/css/measures.rs:875-876
/// The alpha under which a shadow or a border paints nothing a reader sees.
pub const FAINT_PAINT_ALPHA: f64 = 0.05;
```

```rust
// crates/core/src/browser/element_checks.rs:3363-3393
/// The weight and size a card title set on a `div` carries: shadcn's
/// `CardTitle` is `div.font-semibold` at `text-lg` or `text-2xl`.
const CARD_TITLE_MIN_WEIGHT: f64 = 600.0;
const CARD_TITLE_MIN_PX: f64 = 16.0;
/// The longest text a card title holds.
const CARD_TITLE_MAX_CHARS: usize = 80;

/// Whether `el` is a card title set on a non-heading tag: a `div` or `span`
/// laid out as a block, outside any heading, whose own text is one short
/// bold line (kin-ai.replit.app's shadcn feature cards). The tile rule
/// anchors on it as on a heading. A `p` is copy, not a title: a dropzone's
/// bold prompt under its upload icon stays silent.
fn is_card_title(dom: &dyn Dom, el: ElId, tag: &str) -> bool {
    if !matches!(tag, "div" | "span") {
        return false;
    }
    if !matches!(dom.style(el, "display").as_str(), "block" | "flow-root") {
        return false;
    }
    let text = js::trim(&direct_text(dom, el)).to_string();
    let len = utf16_len(&text);
    if !(2..=CARD_TITLE_MAX_CHARS).contains(&len) || !dom.children(el).is_empty() {
        return false;
    }
    let weight = parse_float(&dom.style(el, "fontWeight"));
    let size = parse_float(&dom.style(el, "fontSize"));
    if !(weight >= CARD_TITLE_MIN_WEIGHT && size >= CARD_TITLE_MIN_PX) {
        return false;
    }
    closest_or_none(dom, el, "h1, h2, h3, h4, h5, h6, [role=\"heading\"], a, button, label").is_none()
}
```

```rust
// crates/core/src/browser/element_checks.rs:3278-3338
/// JS: checks.mjs#checkElementIconTileDOM(el)
pub fn check_element_icon_tile_dom(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    let tag = tag_lower(dom, el);
    let card_title = !HEADING_TAGS.contains(&tag.as_str()) && is_card_title(dom, el, &tag);
    if !HEADING_TAGS.contains(&tag.as_str()) && !card_title {
        return Vec::new();
    }
    let Some(found) = super::text_collectors::label_before_heading(dom, el) else {
        return Vec::new();
    };
    let sibling = tile_box(dom, found.label);
    if found.levels > 0 && !super::text_collectors::label_near_heading(dom, sibling, el) {
        return Vec::new();
    }
    let sib_rect = dom.rect(sibling);
    let head_rect = dom.rect(el);
    let icon_child = dom
        .query_one(
            Some(sibling),
            "svg, i[data-lucide], i[class*=\"fa-\"], i[class*=\"icon\"]",
        )
        .unwrap_or(None)
        .or_else(|| masked_icon_child(dom, sibling));
    let sib_direct = direct_text(dom, sibling);
    let has_inline_emoji_icon =
        dom.children(sibling).is_empty() && is_emoji_only_text(&sib_direct);
    // An emoji set in a span of its own inside the tile
    // (ytbulktranscript.app's `span.text-brand-400` holding one emoji) is the
    // same icon. Its rect stands for the icon's, so a glyph that fills the
    // tile is still not a tile around an icon.
    let emoji_child = if icon_child.is_none() && !has_inline_emoji_icon {
        emoji_only_child(dom, sibling, &sib_direct)
    } else {
        None
    };
    let icon_rect = icon_child.or(emoji_child).map(|c| dom.rect(c));
    check_icon_tile(&IconTileOpts {
        heading_tag: tag,
        heading_text: Some(dom.text_content(el)),
        heading_top: head_rect.top,
        sibling_tag: Some(tag_lower(dom, sibling)),
        sibling_width: sib_rect.width,
        sibling_height: sib_rect.height,
        sibling_bottom: sib_rect.bottom,
        // Tailwind 4 computes `bg-primary/10` to an `oklab(... / 0.1)` fill.
        sibling_bg_color: parse_rgb_or_any(&dom.style(sibling, "backgroundColor")),
        sibling_bg_image: Some(dom.style(sibling, "backgroundImage")),
        sibling_border_width: math_max(
            style_px(dom, sibling, "borderTopWidth"),
            shadow_ring_px(&dom.style(sibling, "boxShadow")),
        ),
        sibling_border_radius: style_px(dom, sibling, "borderRadius"),
        has_icon_child: icon_child.is_some() || has_inline_emoji_icon || emoji_child.is_some(),
        // JS `iconRect?.width || 0`
        icon_child_width: icon_rect
            .map(|r| r.width)
            .filter(|w| num_truthy(*w))
            .unwrap_or(0.0),
        heading_is_card_title: card_title,
    })
}
```

```rust
// crates/core/src/browser/element_checks.rs:3395-3438
/// The box a tile is drawn on. A `display: contents` wrapper generates no box,
/// so its last element child stands for it, and a wrapper that paints nothing
/// around a single child of its own size (a Framer `-container`) stands for
/// that child. At most three wrappers deep.
fn tile_box(dom: &dyn Dom, el: ElId) -> ElId {
    let mut current = el;
    for _ in 0..3 {
        let children = dom.children(current);
        if dom.style(current, "display") == "contents" {
            match children.last() {
                Some(&last) => {
                    current = last;
                    continue;
                }
                None => break,
            }
        }
        if children.len() == 1 && box_paints_nothing(dom, current) {
            let (outer, inner) = (dom.rect(current), dom.rect(children[0]));
            let same = |a: f64, b: f64| (a - b).abs() <= 1.0;
            if outer.width > 0.0
                && same(outer.left, inner.left)
                && same(outer.top, inner.top)
                && same(outer.width, inner.width)
                && same(outer.height, inner.height)
            {
                current = children[0];
                continue;
            }
        }
        break;
    }
    current
}

/// No fill, no image, no border and no shadow.
fn box_paints_nothing(dom: &dyn Dom, el: ElId) -> bool {
    let image = dom.style(el, "backgroundImage");
    let shadow = dom.style(el, "boxShadow");
    measures::css_color_is_transparent(Some(&dom.style(el, "backgroundColor")))
        && (image.is_empty() || image == "none")
        && (shadow.is_empty() || shadow == "none")
        && !(style_px(dom, el, "borderTopWidth") > 0.0)
}
```

```rust
// crates/core/src/browser/element_checks.rs:3440-3452
/// An icon drawn as a masked box (`mask-image: url(...svg)` over a fill), the
/// way Framer ships its icon component.
fn masked_icon_child(dom: &dyn Dom, tile: ElId) -> Option<ElId> {
    dom.query_all(Some(tile), "*")
        .unwrap_or_default()
        .into_iter()
        .find(|&child| {
            ["maskImage", "webkitMaskImage"]
                .iter()
                .any(|p| dom.style(child, p).to_ascii_lowercase().contains("url("))
        })
}
```

```rust
// crates/core/src/browser/text_collectors.rs:836-868
/// How many wrappers a label collector climbs when the heading leads its
/// wrapper. Framer nests a card heading four single-child boxes deep.
pub const LABEL_CLIMB_LEVELS: usize = 4;

/// The widest gap a label may leave to its heading once the collector has
/// climbed past a wrapper: the label has to sit just above or just before it.
pub const LABEL_CLIMBED_MAX_GAP_PX: f64 = 96.0;

/// A label candidate and how many wrappers the collector climbed to reach it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LabelBefore {
    pub label: ElId,
    pub levels: usize,
}

/// The element a label before `heading` would be: its previous element
/// sibling, or, while the heading (then each wrapper above it) is the first
/// element child of its parent, that wrapper's previous element sibling, at
/// most [`LABEL_CLIMB_LEVELS`] wrappers up. `body` and `html` end the climb.
pub fn label_before_heading(dom: &dyn Dom, heading: ElId) -> Option<LabelBefore> {
    let mut current = heading;
    for levels in 0..=LABEL_CLIMB_LEVELS {
        if let Some(label) = dom.previous_element_sibling(current) {
            return Some(LabelBefore { label, levels });
        }
        let parent = dom.parent(current)?;
        if Some(parent) == dom.body() || Some(parent) == dom.document_element() {
            return None;
        }
        current = parent;
    }
    None
}
```

```rust
// crates/core/src/browser/text_collectors.rs:870-885
/// Whether `label` sits just above or just before `heading`: it does not start
/// below the heading, and the gap between the two boxes is at most
/// [`LABEL_CLIMBED_MAX_GAP_PX`]. A label with no box is not measured and does
/// not count.
pub fn label_near_heading(dom: &dyn Dom, label: ElId, heading: ElId) -> bool {
    let l = dom.rect(label);
    let h = dom.rect(heading);
    if l.width <= 0.0 || l.height <= 0.0 || h.width <= 0.0 || h.height <= 0.0 {
        return false;
    }
    if l.top >= h.bottom {
        return false;
    }
    let gap = (h.top - l.bottom).max(h.left - l.right).max(0.0);
    gap <= LABEL_CLIMBED_MAX_GAP_PX
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/html/src/adapters.rs`, `crates/html/src/engine.rs`.
