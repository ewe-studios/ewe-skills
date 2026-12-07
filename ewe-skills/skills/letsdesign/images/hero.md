# Hero

`hero.md` holds the hero gate checks that name a comp or build miss as a
number: ink box, ink color, text region readings, chrome strip, invented ink,
and plate clipping.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/hero.rs`, `crates/comp-verbs/src/build_phase.rs`.

## When to use

Use this file at the hero gate, when the assembled first viewport is compared
with the comp region by region. The checks run on the aligned build crop.

Do not use it to score the whole page. That is `comp.md`. Do not use it to
judge a plate asset. That is `production.md`.

## Ink box

```text
ink_box(img) -> { x, y, w, h }
```

The ink box is the bounding box of the pixels that differ from the ground.

1. Convert to gray.
2. Sample up to 4000 pixels (step `max(1, len / 4000)`) and take the median
   as the ground gray level. An all-zero median means ground is 255.
3. A pixel is ink when `|gray - ground| > 48.0`.
4. Return the bounding box of the ink pixels. No ink returns nothing.

## Ink color

```text
ink_color(img) -> { ground, ink }
```

- `ground` is the heaviest of 4 dominant colors (see `metrics.md`).
- `ink` is the first non-ground color whose CIELAB (the International
  Commission on Illumination L*a*b* space) distance from the ground is above
  `20.0`.

`text_ink_color` is the diagnostic variant. It adds two filters before naming a
color as lettering ink:

1. A color that spans a long edge of the crop is a surrounding panel, not ink.
   The span check tolerates 1 pixel gaps and requires a run over more than a
   quarter of the edge.
2. The polarity from the fingerprint (ink darker or lighter than the ground)
   must match.

## Text region check

```text
text_region_check(region, comp_crop, build_crop) -> { findings, metrics }
```

Constants: `cap_tol = 0.22`, `min_cap = 10.0`.

1. Fingerprint the comp crop. No lettering means a color-only check.
2. The comp fingerprint must have at least 6 glyphs and a cap height at least
   10 pixels. A crop whose cap height is above 60 percent of the crop height,
   or with at least 5 lines but fewer than 3 glyphs per line, falls back to
   color-only.
3. Fingerprint the build crop. Fewer than 4 glyphs means color-only.
4. Cap height: when
   `|build_cap - comp_cap| / comp_cap > 0.22`, report the sizes and the ranked
   face.
5. Line count: when the comp has at least 2 lines and the line counts differ,
   report the wrap change.
6. Line pitch: when both have at least 3 lines, the same count, and matching
   cap height, compare the ink box height per line. A pitch change above 20
   percent reports the line-height fix.
7. Letter spacing: with at least 8 glyphs on each side and matching cap height,
   compare the `gap` feature. A change above `max(0.03, comp_gap * 0.5)`
   reports the letter-spacing fix in pixels.
8. Weight: when `densTall` differs by more than 25 percent either way, report
   the face as heavier or lighter and say to drop or raise a weight step.
9. Ink color: when the comp cap height is at least 16 pixels and the ink colors
   differ by more than `deltaE 22.0`, report both colors.
10. Position: for a non-control region, when the ink box top moves more than
    `max(12, height * 0.15)` pixels, or the left moves the same way, report the
    spacing or start position.

The metrics object carries `comp`, `build`, and `capDelta` rounded to 3
decimals. A control keeps its kind and its lettering advice, but its placement
and shape stay with the independent region comparison.

## Chrome strip check

```text
chrome_strip_check(region, comp_crop, build_crop) -> { findings, comp, build }
```

A strip is a crop whose height is at most 35 percent of its width. A `control`
strip needs an ink box at least 60 percent of the width.

`rule_rows(img, span=0.5, step=28)` finds horizontal rules:

1. Compute the grayscale as `0.299*r + 0.587*g + 0.114*b`.
2. A row is strong when
   `max(|gray(y) - gray(y-1)|, |gray(y) - gray(y+1)|) > 28`.
3. A row qualifies when at least 50 percent of its pixels are strong.
4. Keep qualifying rows more than 3 rows apart.

When both crops carry a rule, compare the first rule row. A difference above
`max(5, height * 0.06)` reports the rule position and strip height. When there
is no rule, compare the ink boxes: a wide, short ink box compares by height
with tolerance `max(10, comp_h * 0.25)`.

## Invented ink

```text
invented_ink(comp, build) -> { cells, fraction }
```

Constants: `cols = 10`, `rows = 10`, `floor = 10.0`, `added = 12.0`,
`ratio = 2.5`.

1. Compute the detail grid for both images at 10 by 10, work width 512.
2. A cell is invented ink when the comp cell is below `10.0` and the build cell
   is above `max(12.0, comp_cell * 2.5)`.
3. Drop a cell whose 8 neighbours average at least `20.0` in the comp. A busy
   neighbourhood is not calm ground.
4. `fraction` is the invented share of the 100 cells.

The hero gate reports invented ink when `fraction >= 0.04` or when at least 2
cells reach a build detail of 22.0 or more.

## Plate clip check

```text
plate_clip_check(region, comp_crop, build_crop) -> { sides, comp, build }
```

Constants: `margin = 6`.

A side is clipped when the comp ink box keeps at least a 6 pixel margin on that
side and the build ink box is flush (at most 1 pixel) against it. The check
runs on `plate` and `image` regions at the hero gate.

## The hero gate

The hero gate runs the diff first (see `comp.md`), then these checks. The
overall bar is `0.72`. The palette check fails when the color intersection is
below `0.2`. The material vetoes never pass through a first-viewport
acceptance:

- a missing or unreferenced plate,
- a clipped plate,
- invented ink,
- a painted region drawn in code,
- an illustration drawn as inline Scalable Vector Graphics (SVG) instead of a
  plate, when it is over 64 pixels or has many paths.

A text, control, or chrome region the user's accepted first viewport also lacks
is settled by the acceptance. A plate the accepted viewport lacks is a question
for the user, never a silent drop. The inline SVG and organic clip vetoes match
`../checks/check-buried-raster.md` and
`../checks/check-organic-clip-path.md`.

## Invariants

- Never change the ink threshold `48.0`, the color threshold `20.0`, or the cap
  tolerance `0.22`.
- Never report invented ink from a busy neighbourhood.
- Never waive a material veto with a first-viewport acceptance.

## Evidence

Keep the comp crop, the build crop, and each reading. Record the cap heights,
line counts, ink boxes, and colors the check compared. The hero gate evidence
is the diff report plus the readings, in the report shape of `comp.md`.

## Report shape

A text reading is a single sentence:

```text
text title: cap height 38px in the build, 42px in the comp (-10%);
set font-size so the cap height renders at 42px
(font-match ranked Inter 500 at 60px)
```

## Embedded source

The decisive hero functions. The path and the line range name the source.

```rust
// crates/comp/src/hero.rs:37-97 — ink_box and ink_color
pub fn ink_box(img: &Image) -> Option<InkBox> {
    let g = to_gray(img);
    let len = g.data.len();
    let step = (len / 4000).max(1);
    let mut sample: Vec<f64> = Vec::new();
    let mut i = 0;
    while i < len {
        sample.push(g.data[i] as f64);
        i += step;
    }
    sample.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let mid = sample.len() / 2;
    let ground = match sample.get(mid) {
        Some(&v) if v != 0.0 => v,
        _ => 255.0,
    };
    let (w, h) = (img.width, img.height);
    let (mut x0, mut y0, mut x1, mut y1) = (w as i64, h as i64, -1i64, -1i64);
    for y in 0..h {
        for x in 0..w {
            if (g.data[y * w + x] as f64 - ground).abs() > 48.0 {
                if (x as i64) < x0 {
                    x0 = x as i64;
                }
                if (x as i64) > x1 {
                    x1 = x as i64;
                }
                if (y as i64) < y0 {
                    y0 = y as i64;
                }
                if (y as i64) > y1 {
                    y1 = y as i64;
                }
            }
        }
    }
    if x1 < 0 {
        return None;
    }
    Some(InkBox { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 })
}

pub fn ink_color(img: &Image) -> Option<InkColor> {
    let cols = dominant_colors(img, 4, 3);
    if cols.is_empty() {
        return None;
    }
    let ground = cols[0].clone();
    let ink = cols
        .iter()
        .enumerate()
        .find(|(i, c)| *i != 0 && delta_e(c.lab, ground.lab) > 20.0)
        .map(|(_, c)| c.clone());
    Some(InkColor { ground, ink })
}
```

```rust
// crates/comp/src/hero.rs:407-446 — invented_ink
pub fn invented_ink(comp: &Image, build: &Image) -> Value {
    let (cols, rows) = (10usize, 10usize);
    let (floor, added, ratio): (f64, f64, f64) = (10.0, 12.0, 2.5);
    let a = detail_grid(comp, cols, rows, 512);
    let b = detail_grid(build, cols, rows, 512);
    let mut cells: Vec<Value> = Vec::new();
    for r in 0..rows {
        for c in 0..cols {
            let i = r * cols + c;
            let ai = a.cells[i] as f64;
            let bi = b.cells[i] as f64;
            if !(ai < floor && bi > added.max(ai * ratio)) {
                continue;
            }
            let mut neighbourhood = 0f64;
            let mut cnt = 0f64;
            for dr in -1i64..=1 {
                for dc in -1i64..=1 {
                    let rr = r as i64 + dr;
                    let cc = c as i64 + dc;
                    if rr < 0 || cc < 0 || rr >= rows as i64 || cc >= cols as i64 {
                        continue;
                    }
                    neighbourhood += a.cells[rr as usize * cols + cc as usize] as f64;
                    cnt += 1.0;
                }
            }
            if neighbourhood / cnt >= floor * 2.0 {
                continue;
            }
            let label = format!("{}{}", (b'A' + c as u8) as char, r);
            cells.push(json!({
                "col": c, "row": r, "label": label,
                "comp": round_fixed(ai, 1), "build": round_fixed(bi, 1)
            }));
        }
    }
    let fraction = cells.len() as f64 / (cols * rows) as f64;
    json!({ "cells": cells, "fraction": fraction })
}
```

### Portable algorithm

1. Ink box: gray, sample up to 4000 pixels (step `max(1, len / 4000)`), take
   the median as the ground (an all-zero median means 255). A pixel is ink
   when `|gray - ground| > 48.0`. Return the bounding box; no ink returns
   nothing.
2. Ink color: `ground` is the heaviest of 4 dominant colors. `ink` is the
   first other color whose CIELAB distance from the ground is above `20.0`.
3. Invented ink: detail grid 10 by 10 at work width 512. A cell is invented
   when the comp cell is below `10.0` and the build cell is above
   `max(12.0, comp_cell * 2.5)`. Drop a cell whose 8-neighbour comp average is
   at least `20.0`. Report `fraction`, the invented share of the 100 cells.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/hero.rs`, `crates/comp-verbs/src/build_phase.rs`.
