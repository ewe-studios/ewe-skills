---
id: shape-assembled-illustration
name: Shape-assembled illustration
category: slop
severity: advisory
engines: [regex, static-html]
surfaces: [server, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/html_patterns.rs
  adapters: crates/html/src/engine.rs
  fixtures: tests/fixtures/antipatterns/shape-assembled-illustration.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: shape-assembled-illustration

## 1. The law

A large inline Scalable Vector Graphics (SVG) that builds a scene from a pile
of primitive shapes reads as placeholder clip art. The check reports an SVG
of at least 200 px square that holds at least 8 primitive shapes, whose
primitives are at least a quarter of its drawn shapes, with at least 3 fill
colors. Category: `slop`. Severity: `advisory`.

Icons, logos, and data graphics are fine at their scale. A hero-sized visual
deserves real artwork, a photograph, or a deliberately drawn graphic.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `svg block` | string | One inline `<svg>` element with its children. |
| `primitives` | number | The count of `rect`, `circle`, `ellipse`, and `polygon`. |
| `drawn shapes` | number | The count of drawn shapes, `use` references included. |
| `width` | number, px | The resolved SVG width. |
| `height` | number, px | The resolved SVG height. |
| `fill colors` | string list | The distinct fill values. |
| `text nodes` | number | The count of `<text>` and `<tspan>`. |

## 3. Extraction

```mermaid
flowchart LR
  A[server or html or svg] --> B[svg blocks, primitive and drawn counts, size, fills] --> C[primitives share, size, and color gates] --> D[advisory or pass]
```

### 3.1 Live server

Read the HTTP body. The scan runs on the raw HTML text, so a server read can
prove this check. Parse the `<svg>` blocks with the regex scan
`scan_html_for_shape_assembled_illustration` or a lightweight HTML tokenizer.
A server read cannot prove the rendered size, but the scan uses the declared
`width`, `height`, or `viewBox`.

### 3.2 Live browser

This check has no browser form. The scan reads source text. A live browser
read returns `not-applicable` for the computed form and falls back to the
page source.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The scan is
`scan_html_for_shape_assembled_illustration` in
`crates/core/src/checks/html_patterns.rs`. It reads each `<svg>` block,
counts primitives and drawn shapes, and resolves the size from `width`,
`height`, an `em` or `rem` size against 16 px, or the `viewBox`. Limits: no
layout, so the declared size is a proxy, not a rendered size.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A SwiftUI `Canvas` or a Compose `Canvas`
built from many `drawRect` and `drawCircle` calls with several colors is the
same shape. Read the draw calls. A declared draw list is not a rendered
composition. See `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `scan_html_for_shape_assembled_illustration`.

| Gate | Condition | Constant |
|---|---|---|
| Primitives | at least 8 | 8 |
| Primitive share | primitives >= drawn * 0.25 | `SVG_PRIMITIVE_SHARE_MIN` = 0.25 |
| Size | width >= 200 px and height >= 200 px | 200.0 |
| Fills | at least 3 distinct fill colors | 3 |
| Text | at most 2 text nodes | 2 |
| Bar series | at most 400 primitives; half or more are `rect`s sharing one width or one height (within 1 px) while the other side varies; fewer than a quarter are circles, ellipses, or polygons | exclusion |
| Pattern | no `<pattern>` | exclusion |

The short law from the source:

```rust
if primitives < 8 { continue; }
if (primitives as f64) < drawn as f64 * SVG_PRIMITIVE_SHARE_MIN { continue; }
// ...
if w < 200.0 || h < 200.0 { continue; }
```

Pass: no SVG meets all gates. Advisory: one does. There is no hard failure.
Shapes inside `<defs>` count only when a `<use>` draws them.

### Portable algorithm

1. For each inline `<svg>` block, read the open tag and the children.
2. Skip when the block holds more than 2 `<text>` or `<tspan>` nodes, or when
   it holds a `<pattern>`.
3. Count the primitive shapes: `rect`, `circle`, `ellipse`, and `polygon`.
   Shapes inside `<defs>` count only when a `<use>` draws them. Skip when the
   count is under 8.
4. Skip when the primitive count is under a quarter of the drawn-shape count
   (0.25). Skip as a bar series when, with at most 400 primitives and fewer
   than a quarter of them circles, ellipses, or polygons, half or more of the
   `rect`s whose width and height are both written as numeric attributes
   share one width within 1 px while their heights take more than one value,
   or share one height within 1 px while their widths take more than one
   value. Equal tiles (a stack of equal blocks) share both sides and are a
   scene, not a bar series.
5. Resolve the size from `width` and `height`, an `em` or `rem` value against
   16 px, or the `viewBox`. Skip when the width or the height is under 200 px.
6. Count the distinct fill values, ignoring `none`, `transparent`,
   `currentcolor`, and `inherit`. Skip when there are fewer than 3.
7. Report as advisory. Pass otherwise.

## 5. Result JSON

```json
{
  "check": "shape-assembled-illustration",
  "surface": "html",
  "target": "src/Hero.svg",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "shape-assembled-illustration",
      "severity": "advisory",
      "message": "An inline SVG builds a scene from 12 primitive shapes.",
      "selector": null,
      "file": "src/Hero.svg",
      "line": 0,
      "snippet": "<svg viewBox=\"0 0 640 480\"><rect .../><circle .../></svg>",
      "values": { "primitives": 12, "widthPx": 640, "heightPx": 480, "fillColors": 6 },
      "advisory": true
    }
  ],
  "inputs": { "primitives": 12, "widthPx": 640, "heightPx": 480, "fillColors": 6 },
  "evidence": { "file": "src/Hero.svg" },
  "notes": ["Advisory. A hero visual deserves real artwork or a photograph."]
}
```

## 6. Examples

Should flag as advisory. Eight primitive shapes clear the eight-shape floor,
and five fill colors clear the three-fill floor.

```html
<svg viewBox="0 0 320 240">
  <rect x="0" y="0" width="100" height="100" fill="#111"/>
  <circle cx="150" cy="60" r="40" fill="#e11d48"/>
  <ellipse cx="200" cy="180" rx="50" ry="30" fill="#0d9488"/>
  <polygon points="0,240 40,180 80,240" fill="#f59e0b"/>
  <rect x="120" y="120" width="60" height="60" fill="#6366f1"/>
  <circle cx="60" cy="180" r="20" fill="#e11d48"/>
  <ellipse cx="280" cy="60" rx="30" ry="20" fill="#0d9488"/>
  <polygon points="240,240 280,180 320,240" fill="#f59e0b"/>
</svg>
```

Should pass. A small icon SVG of one color, under the 200 px floor.

```html
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#111">
  <circle cx="12" cy="12" r="10"/>
</svg>
```

Fixture: `tests/fixtures/antipatterns/shape-assembled-illustration.html`. The
golden file `detect-fixture-text-shape-assembled-illustration-html.json`
reports 2 advisory notes.

Verified against: fixture `tests/fixtures/antipatterns/shape-assembled-illustration.html`; golden `tests/oracle/golden/detect-fixture-text-shape-assembled-illustration-html.json` (two advisory findings).

## 7. Source fidelity

The Rust law is `scan_html_for_shape_assembled_illustration` in
`crates/core/src/checks/html_patterns.rs`, called from `check_html_patterns`
and exported for the text engine. The JavaScript original is
`checks.mjs#scanHtmlForShapeAssembledIllustration`. No `JS-PARITY` note
exists for this check.

The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small script that reads each `<svg>` block, counts the
primitive and drawn tags, resolves the size, and applies the gates. Name the
library `html5ever` or `scraper`. The script cannot prove the rendered size
or the visual quality of the result.

A runnable script that reads each `<svg>` block and applies the gates:

```javascript
// shape-assembled-illustration.mjs — run: node shape-assembled-illustration.mjs <file>
import { readFileSync } from "node:fs";

const html = readFileSync(process.argv[2], "utf8");
const findings = [];
for (const m of html.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/gi)) {
  const block = m[0];
  const openTag = block.slice(0, block.indexOf(">") + 1);
  const textCount = (block.match(/<(?:text|tspan)\b/gi) || []).length;
  if (textCount > 2) continue;
  if (/<pattern\b/i.test(block)) continue;
  const painted = block.replace(/<defs\b[\s\S]*?<\/defs>/gi, "");
  const primitives = (painted.match(/<(?:rect|circle|ellipse|polygon)\b/gi) || []).length;
  const drawn = (painted.match(/<(?:rect|circle|ellipse|polygon|path|line|polyline)\b/gi) || []).length;
  if (primitives < 8) continue;
  if (primitives < drawn * 0.25) continue;
  const dim = (attr) => {
    const mm = openTag.match(new RegExp(`${attr}="([^"]+)"`, "i"));
    if (!mm) return null;
    const v = parseFloat(mm[1]);
    return Number.isFinite(v) ? v : null;
  };
  const vb = /viewBox="[^"]*\s([\d.]+)\s([\d.]+)/.exec(openTag);
  const w = dim("width") ?? (vb ? parseFloat(vb[1]) : null);
  const h = dim("height") ?? (vb ? parseFloat(vb[2]) : null);
  if (w == null || h == null || w < 200 || h < 200) continue;
  const fills = new Set();
  for (const f of block.matchAll(/fill="([^"]+)"/gi)) {
    const paint = f[1].trim().toLowerCase();
    if (!paint || ["none", "transparent", "currentcolor", "inherit"].includes(paint)) continue;
    fills.add(paint);
  }
  if (fills.size < 3) continue;
  findings.push(`inline <svg> scene: ${primitives} primitive shapes, ~${Math.round(w)}x${Math.round(h)}px, ${fills.size} fill colors`);
}
console.log(JSON.stringify({ check: "shape-assembled-illustration", status: findings.length ? "advisory" : "pass", severity: findings.length ? "advisory" : null, findings }, null, 2));
```

The script reads only attribute sizes, not `em` or `rem` against 16 px, and it
does not resolve `<use>` references or detect a bar series.

## 9. Limits

- A logo or a traced drawing is mostly paths with a few primitives, so it
  stays under the 0.25 share and passes.
- A bar chart passes: a set of rects is a bar series only when at most 400
  primitives are read, fewer than a quarter of them are circles, ellipses, or
  polygons, and half or more of the rects with numeric width and height
  attributes share one width (within 1 px) while their heights vary, or share
  one height (within 1 px) while their widths vary. Equal tiles share both
  sides and are a scene, not a bar series.
- An SVG whose size is set only in `em` or `rem` resolves against 16 px,
  which is an assumption, not a measurement.
- A scene drawn with `<path>` only has no primitives and passes.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Constants

```rust
// crates/core/src/checks/html_patterns.rs:131-137
/// The font size an `em` or `rem` SVG size is read against: the browser
/// default, since the source does not say what the SVG inherits.
const SVG_FONT_SIZE_PX: f64 = 16.0;

/// The share of an SVG's drawn shapes that must be primitives (rect, circle,
/// ellipse, polygon) before it reads as a scene assembled from them.
const SVG_PRIMITIVE_SHARE_MIN: f64 = 0.25;
```

### Core law

```rust
// crates/core/src/checks/html_patterns.rs:212-307
/// JS: checks.mjs#scanHtmlForShapeAssembledIllustration
pub fn scan_html_for_shape_assembled_illustration(html: &str) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    for m in SVG_BLOCK_RE.find_iter(html) {
        let block = m.as_str();
        let open_tag = SVG_OPEN_RE.find(block).map(|o| o.as_str()).unwrap_or("");
        let text_count = SVG_TEXT_RE.find_iter(block).count();
        if text_count > 2 {
            continue;
        }
        if SVG_PATTERN_RE.is_match(block) {
            continue;
        }
        let has_use = SVG_USE_RE.is_match(block);
        if !has_use && SVG_PRIMITIVE_RE.find_iter(block).count() < 8 {
            continue;
        }
        // Shapes in `<defs>` are assets: they are drawn only through a
        // `<use>` that names them, once per use.
        let painted = SVG_DEFS_RE.replace_all(block, "");
        let mut primitives = SVG_PRIMITIVE_RE.find_iter(&painted).count();
        let mut drawn = SVG_DRAWN_SHAPE_RE.find_iter(&painted).count();
        if has_use {
            let mut assets: Vec<(String, bool)> = Vec::new();
            for d in SVG_DEFS_RE.find_iter(block) {
                for shape in SVG_DRAWN_SHAPE_RE.find_iter(d.as_str()) {
                    let rest = &d.as_str()[shape.start()..];
                    let tag = &rest[..rest.find('>').unwrap_or(rest.len())];
                    if let Some(id) = SVG_ID_RE.captures(tag) {
                        assets.push((id[1].to_string(), SVG_PRIMITIVE_RE.is_match(tag)));
                    }
                }
            }
            for u in SVG_USE_HREF_RE.captures_iter(block) {
                if let Some((_, primitive)) = assets.iter().find(|(id, _)| *id == u[1]) {
                    drawn += 1;
                    primitives += usize::from(*primitive);
                }
            }
        }
        if primitives < 8 {
            continue;
        }
        if (primitives as f64) < drawn as f64 * SVG_PRIMITIVE_SHARE_MIN {
            continue;
        }
        let vb = SVG_VIEWBOX_RE.captures(open_tag);
        let font_dim = |re: &Regex| svg_attr_dim(open_tag, re).map(|v| v * SVG_FONT_SIZE_PX);
        let w = svg_attr_dim(open_tag, &SVG_WIDTH_RE)
            .or_else(|| font_dim(&SVG_WIDTH_FONT_RE))
            .or_else(|| vb.as_ref().map(|v| parse_float(&v[1])));
        let h = svg_attr_dim(open_tag, &SVG_HEIGHT_RE)
            .or_else(|| font_dim(&SVG_HEIGHT_FONT_RE))
            .or_else(|| vb.as_ref().map(|v| parse_float(&v[2])));
        let (w, h) = match (w, h) {
            (Some(w), Some(h)) => (w, h),
            _ => continue,
        };
        if w < 200.0 || h < 200.0 {
            continue;
        }
        let mut fills: Vec<String> = Vec::new();
        for fm in SVG_FILL_RE.captures_iter(block) {
            let paint = js::to_lower_case(js::trim(&fm[1]));
            if paint.is_empty()
                || matches!(
                    paint.as_str(),
                    "none" | "transparent" | "currentcolor" | "inherit"
                )
            {
                continue;
            }
            if !fills.contains(&paint) {
                fills.push(paint);
            }
        }
        if fills.len() < 3 || svg_is_a_bar_series(&painted, primitives) {
            continue;
        }
        findings.push(RuleHit::new(
            "shape-assembled-illustration",
            format!(
                "inline <svg> scene: {} primitive shapes, ~{}x{}px, {} fill colors",
                primitives,
                number_to_string(math_round(w)),
                number_to_string(math_round(h)),
                fills.len()
            ),
        ));
    }
    findings
}
```

The `use` and `id` readers:

```rust
// crates/core/src/checks/html_patterns.rs:41-45
re!(SVG_ID_RE, r#"(?i)\sid\s*=\s*["']([^"']+)["']"#.to_string());
re!(
    SVG_USE_HREF_RE,
    r#"(?i)<use\b[^>]*?\bhref\s*=\s*["']#([^"']+)["']"#.to_string()
);
```

The bar-series exclusion, exact:

```rust
// crates/core/src/checks/html_patterns.rs:139-153
re!(SVG_RECT_TAG_RE, format!(r"<{rect}{B}[^>]*>", rect = ci("rect")));
re!(
    SVG_ROUND_SHAPE_RE,
    format!(
        r"<(?:{circle}|{ellipse}|{polygon}){B}",
        circle = ci("circle"),
        ellipse = ci("ellipse"),
        polygon = ci("polygon")
    )
);

/// The most primitives [`svg_is_a_bar_series`] reads. Its grouping compares
/// every rect with every other, so past this an SVG keeps the base reading
/// (it reports), and the hook's cost stays bounded.
const BAR_SERIES_MAX_PRIMITIVES: usize = 400;
```

```rust
// crates/core/src/checks/html_patterns.rs:163-193
/// Whether an SVG's primitives are a series of equal bars rather than a
/// scene: half or more of them are `<rect>`s that share one width or one
/// height (within a pixel), and fewer than a quarter are circles, ellipses
/// or polygons. A skyline of equal windows with a sun and polygon roofs, and
/// a stack of equal blocks, are scenes. A rect whose size is not written as
/// attributes is not counted.
fn svg_is_a_bar_series(painted: &str, primitives: usize) -> bool {
    if primitives > BAR_SERIES_MAX_PRIMITIVES
        || (SVG_ROUND_SHAPE_RE.find_iter(painted).count() as f64) >= primitives as f64 * 0.25
    {
        return false;
    }
    let rects: Vec<(f64, f64)> = SVG_RECT_TAG_RE
        .find_iter(painted)
        .map(|tag| {
            let dim = |re: &Regex| svg_attr_dim(tag.as_str(), re).filter(|v| v.is_finite()).unwrap_or(f64::NAN);
            (dim(&SVG_WIDTH_RE), dim(&SVG_HEIGHT_RE))
        })
        .filter(|(w, h)| w.is_finite() && h.is_finite())
        .collect();
    // The rects sharing one value of `side` (within a pixel), where the
    // other side takes more than one value: bars of one width and many
    // lengths. Equal tiles (a stack of blocks) share both sides.
    let series = |side: fn(&(f64, f64)) -> f64, other: fn(&(f64, f64)) -> f64| {
        rects
            .iter()
            .map(|a| {
                let group: Vec<&(f64, f64)> = rects.iter().filter(|b| (side(b) - side(a)).abs() <= 1.0).collect();
                let varies = group.iter().any(|b| !((other(b) - other(group[0])).abs() <= 1.0));
                if varies { group.len() } else { 0 }
            })
            .max()
            .unwrap_or(0)
    };
    let half = primitives as f64 / 2.0;
    series(|r| r.0, |r| r.1) as f64 >= half || series(|r| r.1, |r| r.0) as f64 >= half
}
```

```rust
// crates/core/src/checks/html_patterns.rs:195-210
/// JS `attrDim(name)`: first `name="<num>"` in the open tag whose match is
/// not preceded by `[-\w]` (the lookbehind keeps `stroke-width` out).
fn svg_attr_dim(open_tag: &str, re: &Regex) -> Option<f64> {
    for m in re.captures_iter(open_tag) {
        let start = m.get(0).unwrap().start();
        let preceded = start > 0 && {
            let b = open_tag.as_bytes()[start - 1];
            b == b'-' || is_word_byte(b)
        };
        if preceded {
            continue;
        }
        return Some(parse_float(&m[1]));
    }
    None
}
```

The regexes `SVG_BLOCK_RE`, `SVG_USE_RE`, `SVG_OPEN_RE`, `SVG_TEXT_RE`,
`SVG_PATTERN_RE`, `SVG_PRIMITIVE_RE`, `SVG_DRAWN_SHAPE_RE`,
`SVG_VIEWBOX_RE`, `SVG_FILL_RE`, `SVG_WIDTH_RE`, `SVG_HEIGHT_RE`,
`SVG_WIDTH_FONT_RE`, and `SVG_HEIGHT_FONT_RE` are defined at the top of
`crates/core/src/checks/html_patterns.rs`; their shapes appear in the core
law above and in section 8's probe. `{B}` is the ASCII word boundary and `ci`
wraps a case-insensitive fragment.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/html_patterns.rs`.
