---
id: blinking-cursor
name: Decorative blinking cursor
category: slop
severity: advisory
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/element_checks.rs
  adapters: crates/core/src/browser/element_checks.rs
  fixtures: tests/fixtures/antipatterns/blinking-cursor.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Decorative blinking cursor

## 1. The law

A caret-shaped element that blinks forever in the first viewport, outside a
real editable field, is a fake dev-tool prompt. The check flags an element
that runs an infinite `blink`, `caret`, or `cursor` animation, or keyframes
that toggle visibility, when its shape is a single cursor glyph, a thin
vertical bar, or a short underscore bar. Category: slop. Severity: advisory.
The severity rises to warning when the cursor sits in the hero region. This
matters because the blinking caret borrows the dev-tool look as decoration.
Real editable fields draw their own caret.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | The element tag. Input, textarea, select, img, svg, script, and style are skipped. |
| `animationIterationCount` | string | Must contain `infinite`. |
| `animationName` | string | The animation name or list of names. |
| keyframes | list of declarations | The keyframes for a name, to test the visibility toggle. |
| `contentEditable` / ancestors | boolean | Whether the element or an ancestor is editable or a textbox. |
| rect | four numbers | The element bounding box: top, left, width, height. |
| `textContent` | string | The element text, for the glyph-cursor test. |
| `backgroundColor`, border widths | colors and numbers | The fill for a block cursor. |
| `borderRadius` | number, px | The radius, for the round-dot exclusion. |
| `scrollY` | number, px | The page scroll offset. |

## 3. Extraction

### 3.1 Live server

A HyperText Transfer Protocol (HTTP) response cannot prove this check. The
blink is a computed animation plus a rendered box. Return `unknown` on the
server surface. The rule is browser-only.

### 3.2 Live browser

`check_element_blinking_cursor_dom` in
`crates/core/src/browser/element_checks.rs` reads, per element:

1. `tagName` and the animation styles:
   `getComputedStyle(el).animationIterationCount` and
   `getComputedStyle(el).animationName`.
2. The blink name: a name matching `BLINK_NAME_RE`, which is the
   case-insensitive alternation `blink|caret|cursor`, or a name whose
   keyframes `keyframes_toggle_visibility_dom` reads as a toggle. A toggle
   means a frame declares `opacity` at or below 0.15, or `visibility: hidden`,
   and no other property except `animation-timing-function`.
3. The editable exemption: `el.isContentEditable` or any ancestor matching
   `[contenteditable=""], [contenteditable="true"], [role="textbox"]`.
4. The box: `el.getBoundingClientRect()`, `scrollY`, `textContent`,
   `backgroundColor`, the left, right, and bottom border widths, and the
   `borderRadius`.

### 3.3 HTML or SVG file

A parsed tree cannot prove this check. The caret shape needs the rendered box
and the computed animation. A static read has no layout and no keyframe
resolution. Return `unknown` on the `html` and `svg` surfaces.

### 3.4 Mobile, Kotlin, or Swift file

Not applicable. The fake terminal caret is a web decoration. Native text
fields draw their own caret from the platform. There is no native analogue
for a decorative caret outside an editable field.

## 4. Evaluation

### Portable algorithm

The algorithm in `check_element_blinking_cursor_dom`:

1. Skip `input`, `textarea`, `select`, `img`, `svg`, `script`, and `style`.
2. Skip when no animation iteration count is `infinite`.
3. Skip when no animation name matches `blink|caret|cursor` or toggles
   visibility.
4. Skip when the element or an ancestor is editable or a textbox.
5. Skip when the rect width or height is 0 or less.
6. Skip when `page_top = rect.top + scrollY` is above
   `CURSOR_FIRST_VIEWPORT_PX`, which is 1200.0 pixels.
7. Shape test. A glyph cursor: the text is one character and matches
   `CURSOR_GLYPH_RE`, which is `^[_|▀-▟■▮❙❚｜]$`. A block cursor: the text is
   empty and the element has no children, is filled (background alpha above
   0.2) or bordered (left, right, or bottom border width at least 1.0 pixel),
   and its box is a vertical bar (width 1.0 to 24.0 pixels, height 6.0 to
   48.0 pixels, height at least the width) or an underscore (height 1.0 to
   6.0 pixels, width 4.0 to 24.0 pixels). A block cursor whose radius is at
   least 0.4 times the shortest side is a round dot, not a caret.
8. Severity. `in_hero_region` means `page_top <= 900.0` pixels or an ancestor
   matching `header, nav, [role="banner"], [role="navigation"]`. In the hero
   region the severity is `warning`. Otherwise it is the default `advisory`.

The paint gate is `PaintGate::Toggle` in `crates/core/src/browser/painted.rs`.
The off phase of an opacity or visibility blink still counts as the cursor.

- Pass: no element meets the gates.
- Advisory: a cursor below the hero region.
- Warning (still a finding, not advisory): a cursor in the hero region.

## 5. Result JSON

```json
{
  "check": "blinking-cursor",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "advisory",
  "severity": "warning",
  "findings": [
    {
      "check": "blinking-cursor",
      "severity": "warning",
      "message": "A decorative caret blinks in the hero region.",
      "selector": ".flag-block-cursor",
      "file": null,
      "line": 0,
      "snippet": ".flag-block-cursor: 10x18px blinking cursor (animation \"blink-anim\") in the first viewport",
      "values": { "widthPx": 10, "heightPx": 18, "animation": "blink-anim", "inHeroRegion": true },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. Fixture: `tests/fixtures/antipatterns/blinking-cursor.html`,
expected 3 findings (the block cursor, the glyph cursor, and the underscore
cursor in the hero terminal).

```css
@keyframes blink-anim { 50% { opacity: 0; } }
.flag-block-cursor {
  display: inline-block; width: 10px; height: 18px;
  background: #33d17a;
  animation: blink-anim 1.1s steps(1) infinite;
}
```

```html
<p>user@host:~$ run demo <span class="flag-block-cursor" aria-hidden="true"></span></p>
<span class="flag-glyph-cursor" aria-hidden="true">▌</span>
```

Should pass.

```css
/* Same shape, but below the landing region. */
.pass-below-fold-cursor { width: 10px; height: 18px; background: #33d17a; animation: blink-anim 1.1s steps(1) infinite; }
```

```html
<!-- Inside a real editable surface. -->
<div contenteditable="true"><p>prompt <span class="pass-editable-cursor"></span></p></div>
```

```css
/* Round dot: the pulsing-dot rule owns it. */
.pass-round-dot { width: 8px; height: 8px; border-radius: 50%; animation: blink-anim 2s steps(1) infinite; }
```

Verified against: fixture `tests/fixtures/antipatterns/blinking-cursor.html`; the detect golden `tests/oracle/golden/detect-fixture-json-blinking-cursor-html.json` has no blinking-cursor finding because the rule is browser-only, and reports the pass round dot as one pulsing-dot finding. The fixture marks three FLAG cursors.

## 7. Source fidelity

Rust logic: `check_element_blinking_cursor_dom` and
`keyframes_toggle_visibility_dom` in
`crates/core/src/browser/element_checks.rs`. Constants:
`CURSOR_GLYPH_RE` and `CURSOR_FIRST_VIEWPORT_PX` in
`crates/foundation/src/rules/text.rs`. Paint gate: `paint_gate` and
`PaintGate::Toggle` in `crates/core/src/browser/painted.rs`. The source says
the Rust and JavaScript (JS) implementations must stay faithful. No known
difference is marked for this rule.

The code is embedded in section 10.

## 8. Runner and fallback

The runner uses the browser engine only. There is no static fallback that can
prove the caret shape. The smallest browser script uses `playwright` or
`puppeteer`:

1. For each element, read `getComputedStyle` for the animation name and
   iteration count.
2. Read the rect, the scroll offset, the text, and the radius.
3. Apply the shape and region gates.

A script that only reads the Cascading Style Sheets (CSS) text cannot prove
this check and must return `unknown`.

A runnable browser probe that applies the shape and region gates:

```javascript
// blinking-cursor-probe.mjs — run: node blinking-cursor-probe.mjs <url>
// Needs playwright: npm i playwright. This check is browser-only.
import { chromium } from "playwright";

const CURSOR_FIRST_VIEWPORT_PX = 1200;
const CURSOR_GLYPH = /^[_|▀-▟■▮❙❚｜]$/;
const BLINK = /blink|caret|cursor/i;

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const findings = await page.evaluate(({ CURSOR_FIRST_VIEWPORT_PX, CURSOR_GLYPH, BLINK }) => {
  const SKIP = ["input", "textarea", "select", "img", "svg", "script", "style"];
  const out = [];
  for (const el of document.querySelectorAll("*")) {
    const tag = el.tagName.toLowerCase();
    if (SKIP.includes(tag)) continue;
    const cs = getComputedStyle(el);
    const iterations = cs.animationIterationCount.split(",").map((s) => s.trim());
    if (!iterations.includes("infinite")) continue;
    const names = cs.animationName.split(",").map((s) => s.trim()).filter((n) => n && n !== "none");
    const blinkName = names.find((n) => BLINK.test(n));
    if (!blinkName) continue;
    if (el.isContentEditable || el.closest('[contenteditable=""], [contenteditable="true"], [role="textbox"]')) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    const pageTop = r.top + window.scrollY;
    if (pageTop > CURSOR_FIRST_VIEWPORT_PX) continue;
    const text = (el.textContent || "").trim();
    const glyph = text.length === 1 && CURSOR_GLYPH.test(text);
    let block = false;
    if (!glyph) {
      if (text || el.children.length) continue;
      const bg = getComputedStyle(el).backgroundColor;
      const filled = /rgba?\(([^)]+)\)/.test(bg) && parseFloat(/rgba?\([^,]+,[^,]+,[^,]+,\s*([\d.]+)\)/.exec(bg)?.[1] ?? "1") > 0.2;
      const bordered = ["Left", "Right", "Bottom"].some((s) => (parseFloat(cs[`border${s}Width`]) || 0) >= 1);
      if (!filled && !bordered) continue;
      const vertical = r.width >= 1 && r.width <= 24 && r.height >= 6 && r.height <= 48 && r.height >= r.width;
      const underscore = r.height >= 1 && r.height <= 6 && r.width >= 4 && r.width <= 24;
      if (!vertical && !underscore) continue;
      const radius = parseFloat(cs.borderRadius) || 0;
      if (radius >= 0.4 * Math.min(r.width, r.height)) continue;
      block = true;
    }
    const inHero = pageTop <= 900 || !!el.closest('header, nav, [role="banner"], [role="navigation"]');
    out.push({ snippet: `${el.tagName.toLowerCase()}: ${Math.round(r.width)}x${Math.round(r.height)}px blinking cursor (animation "${blinkName}")`, severity: inHero ? "warning" : "advisory" });
  }
  return out;
}, { CURSOR_FIRST_VIEWPORT_PX, CURSOR_GLYPH, BLINK });
console.log(JSON.stringify({ check: "blinking-cursor", status: findings.length ? (findings.some((f) => f.severity === "warning") ? "fail" : "advisory") : "pass", findings }, null, 2));
await browser.close();
```

The probe cannot read the keyframes, so it misses a cursor whose animation
name is neutral but whose keyframes toggle visibility.

## 9. Limits

- The caret must be in the first 1200 pixels of the page. A caret deeper in
  the page is not read.
- A blinking word or a large blinking panel is not a caret shape and passes.
- A real terminal widget with a caret is flagged. The check does not detect a
  terminal application, only the decoration.
- The glyph set is fixed. A caret drawn with another character passes.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment.

### Constants

```rust
// crates/foundation/src/rules/text.rs:234-239
/// JS: checks.mjs#CURSOR_GLYPH_RE (`/^[_|▀-▟■▮❙❚｜]$/`).
pub static CURSOR_GLYPH_RE: Lazy<Regex> =
    Lazy::new(|| Regex::new(r"^[_|▀-▟■▮❙❚｜]$").expect("CURSOR_GLYPH_RE"));
/// JS: checks.mjs#CURSOR_FIRST_VIEWPORT_PX.
pub const CURSOR_FIRST_VIEWPORT_PX: f64 = 1200.0;
```

### Browser law

```rust
// crates/core/src/browser/element_checks.rs:6171-6202
re!(HIDDEN_RE, js::ci("hidden"));
re!(
    BLINK_NAME_RE,
    format!("{}|{}|{}", js::ci("blink"), js::ci("caret"), js::ci("cursor"))
);

/// JS: checks.mjs#keyframesToggleVisibilityDOM(name)
pub fn keyframes_toggle_visibility_dom(dom: &dyn Dom, name: &str) -> bool {
    if name.is_empty() {
        return false;
    }
    let Some(frames) = dom.keyframes(name) else {
        return false;
    };
    let mut toggles_out = false;
    for frame in &frames {
        for (prop, value) in &frame.decls {
            if prop == "opacity" {
                if pf0(value) <= 0.15 {
                    toggles_out = true;
                }
            } else if prop == "visibility" {
                if HIDDEN_RE.is_match(value) {
                    toggles_out = true;
                }
            } else if prop != "animation-timing-function" {
                return false;
            }
        }
    }
    toggles_out
}
```

```rust
// crates/core/src/browser/element_checks.rs:6204-6319
/// JS: checks.mjs#checkElementBlinkingCursorDOM(el)
pub fn check_element_blinking_cursor_dom(dom: &dyn Dom, el: ElId) -> Vec<BrowserFinding> {
    let tag = tag_lower(dom, el);
    if matches!(
        tag.as_str(),
        "input" | "textarea" | "select" | "img" | "svg" | "script" | "style"
    ) {
        return Vec::new();
    }
    let iterations: Vec<String> = dom
        .style(el, "animationIterationCount")
        .split(',')
        .map(|s| js::trim(s).to_string())
        .collect();
    if !iterations.iter().any(|s| s == "infinite") {
        return Vec::new();
    }
    let names: Vec<String> = dom
        .style(el, "animationName")
        .split(',')
        .map(|s| js::trim(s).to_string())
        .filter(|n| !n.is_empty() && n != "none")
        .collect();
    if names.is_empty() {
        return Vec::new();
    }
    let blink_name = names
        .iter()
        .find(|n| BLINK_NAME_RE.is_match(n))
        .cloned()
        .or_else(|| {
            names
                .iter()
                .find(|n| keyframes_toggle_visibility_dom(dom, n))
                .cloned()
        });
    let Some(blink_name) = blink_name else {
        return Vec::new();
    };
    if dom.is_content_editable(el)
        || closest_or_none(
            dom,
            el,
            "[contenteditable=\"\"], [contenteditable=\"true\"], [role=\"textbox\"]",
        )
        .is_some()
    {
        return Vec::new();
    }
    let rect = dom.rect(el);
    if rect.width <= 0.0 || rect.height <= 0.0 {
        return Vec::new();
    }
    let scroll_y = dom.scroll_y();
    let page_top = rect.top + if num_truthy(scroll_y) { scroll_y } else { 0.0 };
    if page_top > CURSOR_FIRST_VIEWPORT_PX {
        return Vec::new();
    }
    let text = js::trim(&dom.text_content(el)).to_string();
    let glyph_cursor = utf16_len(&text) == 1 && CURSOR_GLYPH_RE.is_match(&text);
    let mut block_cursor = false;
    if !glyph_cursor {
        if !text.is_empty() || !dom.children(el).is_empty() {
            return Vec::new();
        }
        let bg = parse_any_color(Some(&dom.style(el, "backgroundColor")));
        let filled = bg.map_or(false, |b| b.alpha_or_one() > 0.2);
        let has_border_fill = ["Left", "Right", "Bottom"]
            .iter()
            .any(|side| style_px(dom, el, &format!("border{side}Width")) >= 1.0);
        if !filled && !has_border_fill {
            return Vec::new();
        }
        let vertical = rect.width >= 1.0
            && rect.width <= 24.0
            && rect.height >= 6.0
            && rect.height <= 48.0
            && rect.height >= rect.width;
        let underscore =
            rect.height >= 1.0 && rect.height <= 6.0 && rect.width >= 4.0 && rect.width <= 24.0;
        if !vertical && !underscore {
            return Vec::new();
        }
        let radius_px = style_px(dom, el, "borderRadius");
        if radius_px >= 0.4 * js::math_min(rect.width, rect.height) {
            return Vec::new();
        }
        block_cursor = true;
    }
    if !glyph_cursor && !block_cursor {
        return Vec::new();
    }
    let in_hero_region = page_top <= 900.0
        || closest_or_none(
            dom,
            el,
            "header, nav, [role=\"banner\"], [role=\"navigation\"]",
        )
        .is_some();
    vec![BrowserFinding {
        type_: "blinking-cursor".to_string(),
        detail: format!(
            "{} — {}x{}px blinking cursor (animation \"{}\") in the first viewport",
            class_selector(dom, el),
            round_str(rect.width),
            round_str(rect.height),
            blink_name
        ),
        severity: if in_hero_region {
            Some("warning".to_string())
        } else {
            None
        },
        ignore_value: None,
    }]
}
```

The paint gate is `PaintGate::Toggle` (`crates/core/src/browser/painted.rs:370-371`):
the off phase of an opacity or visibility blink still counts as the cursor.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/element_checks.rs`,
`crates/foundation/src/rules/text.rs`, `crates/core/src/browser/painted.rs`.
