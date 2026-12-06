# Comp

`comp.md` holds the comp-led build: measure a comp into a spec, diff a build
against it, keep the approved comp fixed, and gate the phases.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp-verbs/src/comp_spec.rs`,
`crates/comp-verbs/src/comp_diff.rs`,
`crates/comp-verbs/src/build_phase.rs`,
`crates/comp-verbs/src/approved_comp.rs`.

## When to use

Use this file on a comp-led build, after the comp round approves a comp. It
turns the comp into a measured region map, scores builds and plates against it,
and advances the build only when the gates pass.

Do not use it on a code-led build. Do not use it to replace the approval point
in `../guidance/visualize.md`. The comp is a spatial contract, never a mood
board.

The procedures that drive these measurements are in
`../guidance/region-map.md` and `../guidance/component-review.md`.

## The pipeline

```mermaid
flowchart LR
    A[approved comp] --> B[comp-spec: regions, palette, bands]
    B --> C[font-match: type per text region]
    C --> D[plates gate]
    D --> E[hero gate]
    E --> F[responsive gate]
    F --> G[review]
```

The phases in order are: `comps`, `spec`, `plates`, `hero`, `sections`,
`motion`, `responsive`, `review`.

## The approved comp is fixed

Every gate measures against the comp the user approved. The engine keeps a byte
copy and a pixel identity, and refuses to measure against an edited comp.

- The identity is a SHA-256 (Secure Hash Algorithm 256) digest. The `sha2`
  crate, version 0.10, provides `sha2::Sha256`. The hasher takes three inputs in
  this order:
  1. `img.width.to_le_bytes()`: the width as little-endian bytes.
  2. `img.height.to_le_bytes()`: the height as little-endian bytes.
  3. `&img.data`: the decoded red, green, blue, and alpha (RGBA) bytes, 4
     bytes per pixel, row by row from the top.

  The source type of `width` and `height` is `usize`. On a 32-bit or wasm32
  target each dimension is a 4-byte little-endian `u32`. On a 64-bit target
  each dimension is 8 bytes. The digest is written as 64
  lowercase hexadecimal characters. It is `compSha256` in the spec. A
  metadata-only rewrite keeps the identity.
- The copy lives at `.impeccable/build/approved-comp.<ext>` and the record at
  `.impeccable/build/approved-comp.json`.
- Every entry point that measures calls the issue check first and refuses
  without measuring when the pixels changed.
- `build-phase restore-comp` puts the kept copy back.

The absolute bans: never edit the approved comp, never composite into it, and
never regenerate it. A comp the user newly approves saves under a new file name.

## Measure the comp

`comp-spec --comp <png> --grid` writes a 10 by 10 labeled grid image, a palette,
and horizontal bands. The letter is the column (`A` through `J`). The digit is
the row (`0` through `9`). Cell `A0` is the top-left cell. Cell `J9` is the
bottom-right cell. A span is inclusive at both ends.

The grid image resizes to at most 1536 wide. Its width is
`min(1536, comp.width)`. Its height is
`round((comp.height / comp.width) * width)`. It draws red grid lines and labels
each cell.

`grid_to_box` turns a span into fractions of the comp. The span parser is a
`regex::Regex` from the `regex` crate, version 1. It is stored in a
`once_cell::sync::Lazy`, version 1. It accepts
`<column><row>:<column><row>`, for example `E0:J4`, and ignores letter case.
For columns `c0` and `c1` and rows `r0` and `r1`, the box is:

```text
x = min(c0, c1) / 10
y = min(r0, r1) / 10
w = (max(c0, c1) - min(c0, c1) + 1) / 10
h = (max(r0, r1) - min(r0, r1) + 1) / 10
```

The measure then converts each fraction to a pixel value. It multiplies the
fraction by the comp dimension and rounds the result. The rule is the
JavaScript `Math.round` rule: round one half toward positive infinity.

```text
px_x = round(x * comp.width)
px_y = round(y * comp.height)
px_w = round(w * comp.width)
px_h = round(h * comp.height)
```

Each value rounds on its own. The crop uses `px_x`, `px_y`, `px_w`, and
`px_h`. The right edge is `px_x + px_w`, so it can differ by one pixel from
`round((c1 + 1) / 10 * comp.width)`.

A region uses exactly one coordinate form:

| Form | Rule |
|---|---|
| `grid` | `"E0:J4"`, inclusive coarse cells. |
| `box` | Fractions of the comp, 0 through 1, at least one comp pixel of size. |
| `pixelBox` | Whole pixels in the original comp, inside the frame. |

`--regions <json>` measures every region into the spec. `--auto` writes a band
draft only; it never replaces an authored map.

### Region kinds

| Kind | Medium | Meaning |
|---|---|---|
| `plate` | raster | A designed illustration, diagram, or figure. |
| `image` | raster | A photograph or illustrated image. |
| `texture` | raster | A seamless material surface the page tiles. |
| `text` | semantic | Lettering code draws. |
| `control` | semantic | A code control. |
| `chrome` | semantic | A rule, bar, or frame code draws. |
| `band` | none | A horizontal slice, scaffolding only. |

Constants and gates in the measure:

- `MAX_CODE_REGION_AREA = 0.25`. A code region larger than 25 percent of the
  comp is refused unless it sets `container: true`.
- `EDGE_CONTACT_MIN = 0.35`. A raster region whose artwork reaches an edge over
  35 percent of that side, and is not at the comp edge, is flagged `clipped`.
- The painted reading runs over a fixed 64 by 64 pixel window
  (`PAINTED_WINDOW = 64`). It takes the strongest reading over the windows. The
  stride is half a window. A crop smaller than a window is one window. A window
  needs at least half its pixels and at least 64 samples.
- A window samples on a 2 by 2 box average, so comp grain averages out. It
  finds the ground tone as the most common 4-bit colour bin. It finds the ink
  tone as the first ranked bin at least 48 away from the ground. The count
  `colours` is the number of distinct 4-bit bins more than 24 off the
  ground-to-ink line, with each bin holding at least `max(2, 0.002 * samples)`.
- The value `soft` is the share of pixels in busy 8 by 8 blocks whose luma sits
  strictly between 0.25 and 0.75 of the block range. A block is busy when its
  luma range is at least 24. A busy block adds 64 pixels. With no busy block,
  `soft = 0`.
- A region reads painted when any clause holds: `colours >= 18` AND
  `soft >= 0.44`, or `colours >= 28` AND `soft >= 0.38`, or `colours >= 60`.
  A painted `text`, `control`, or `chrome` region is flagged, never silently
  refused.
- The palette samples 5 dominant colors per region and for the whole comp.
- Region detail energy uses `detail_grid` at 4 by 4 with a work width of 256.
- Snap to ink shrinks a grid `text` or `control` region to its ink. It runs only
  when the region has a `grid` span, no `box`, and `snap` is not `false`. The
  steps are:
  1. Reject a crop under 8 by 8 pixels.
  2. Mark an ink pixel when `|gray - ground| > 60.0`. The gray is
     `0.299 R + 0.587 G + 0.114 B`. The ground is the page ground: the median
     gray of the whole comp.
  3. Reject a crop with no ink pixel.
  4. Set the cell size to `max(6, round(min(width, height) / 40))`. A cell is
     on when its ink count is at least `cell * cell * 0.04`, that is, 4 percent
     of the cell area.
  5. Grow the mask by one cell in all 8 directions.
  6. Find 8-connected components in the grown mask. The ink weight of a
     component is the sum of the ink counts of its cells. The source calls it
     `n`. A component that touches the left or right cell edge is a side
     component.
  7. Choose a component. The first component becomes the best component.
     - When the best touches a side and the candidate does not, the candidate
       replaces it when `candidate.n * 3 >= best.n`.
     - When the best does not touch a side and the candidate does, the best
       stays when `candidate.n < best.n * 3`.
     - In every other case, the candidate replaces the best when
       `candidate.n > best.n`.

     With no component, the ink bounding box from step 2 stands.
  8. Set the box from the on-cells of the chosen component:
     `x0 = bx0 * cell`,
     `y0 = by0 * cell`, `x1 = min(width - 1, (bx1 + 1) * cell - 1)`, and
     `y1 = min(height - 1, (by1 + 1) * cell - 1)`.
  9. Pad the box by 6 pixels on each side. Clamp the result to the crop.
  10. Accept the snap only when the snapped area is at least 6 percent smaller:
      `1 - snapped_area / original_area >= 0.06`.
  11. Keep the ink. If more than 5 percent of the original ink pixels fall
      outside the snapped box, reject the snap and keep the supplied span. The
      test is `lost * 100 <= total * 5`.

  A smaller shrink means no snap. A crop under 8 by 8 pixels, or a crop with no
  ink, also means no snap. When the snap succeeds, the spec records the
  supplied span as `coverBox`.

### The spec JSON

`comp-spec` parses and writes the spec with `serde_json`, version 1.

```json
{
  "tool": "comp-spec",
  "version": 1,
  "comp": ".impeccable/mocks/comp.png",
  "compSize": {"width": 1536, "height": 1024},
  "aspect": 1.5,
  "orientation": "landscape",
  "palette": [{"hex": "#f7e8e8", "coverage": 0.62}],
  "bands": [{"y": 0.18, "strength": 0.4}],
  "regions": [{
    "id": "masthead",
    "kind": "chrome",
    "note": "navy bar",
    "box": {"x": 0, "y": 0, "w": 1, "h": 0.06},
    "px": {"x": 0, "y": 0, "w": 1536, "h": 61},
    "aspect": 25.2,
    "palette": [{"hex": "#0b1f3a", "coverage": 0.9}],
    "detail": {"energy": 3.1},
    "medium": "semantic"
  }]
}
```

Every raster region also carries a `plate` path. Regions may carry `coverBox`
when snapped, `clipped` sides, `flags`, `surface`, and `type`.

## Diff a build

`comp-diff --comp <png> --build <png>` scores a build screenshot against the
comp and writes a report plus artifacts.

### Alignment

`align_build(comp, build, align)`:

- `stretch` resizes the build to the comp size.
- `cover` scales so the build covers the comp, then center-crops.
- `top` (default) scales to the comp width, keeps the top, and pads white below
  when the build is shorter.

### Best shift

`best_shift(comp, build, work_width=256)` resizes both to 256 wide, blurs with
radius 2, and searches the shift grid `[-m, -m/2, 0, m/2, m]` with
`m = max(2, round(ww * 0.04))`. It keeps the shift that beats the base score by
more than `0.01` and scales it back to comp pixels.

### Score weights

`score_pair(a, b, kind)` mixes structure, color, detail, and bands.

| Kind | structure | color | detail | bands |
|---|---|---|---|---|
| `plate`, `image` | 0.25 | 0.2 | 0.5 | 0.05 |
| `texture` | 0.15 | 0.35 | 0.5 | 0.0 |
| `text` | 0.5 | 0.25 | 0.15 | 0.1 |
| `control` | 0.45 | 0.35 | 0.2 | 0.0 |
| other | 0.35 | 0.25 | 0.25 | 0.15 |

Each measure comes from `metrics.md`. The overall score is the weighted sum,
rounded to 4 decimals.

### Verdicts

`verdict_for(score, kind)` returns `match`, `drift`, `contradicted`, or
`missing`.

1. `detailRaw < 0.15` is `missing`.
2. A painted kind with `detail < 0.5` is `missing`.
3. A non-painted kind with `detail < 0.35` and `structure < 0.6`:
   `missing` when `detailRaw < 0.2`, `drift` when `structure >= 0.5` and
   `color >= 0.5`, else `contradicted`.
4. `detail < 0.35` and `structure < 0.6` is `missing`.
5. `structure < 0.3` is `contradicted`.
6. A painted kind with `structure < 0.45` or `detailAdded > 0.4` is
   `contradicted`.
7. `text` with `color >= 0.5`: `match` when `overall >= 0.8`, else `drift`.
8. `chrome` or `control` with `structure >= 0.5` and `color >= 0.5`: `match`
   when `overall >= 0.8`, else `drift`.
9. `overall >= 0.8` is `match`, `overall >= 0.6` is `drift`, else
   `contradicted`.

### Artifacts

The report writes a side-by-side sheet, a heatmap (red marks the difference,
from `diff_map` at 384 wide), and one region pair per region. The report JSON
carries the scores object from `metrics.md`, a per-region array with `score`,
`verdict`, `inkBox`, and `offset`, and the comp and build palettes.

## The gates

The build phase state advances one gate at a time. The numeric bars are:

| Gate | Minimum overall |
|---|---|
| hero | 0.72 |
| responsive | 0.65 |
| plate | 0.4 |
| plate structure | 0.4 |
| invented ink | 0.04 of cells |

The hero gate reads `hero.md`. The plates gate reads `production.md`. The
responsive gate captures the page at 1440 wide full page and 390 wide full
page, compares the desktop capture against the comp, and reports displaced
regions. After 3 failed responsive attempts with no accepted first viewport,
the gate stops iterating and presents the first-viewport review.

The spec gate refuses, among others: a spec with no regions, a spec of only
bands, a draft, a region with no known kind, and a `text` region with no
measured type. The lead text region, the one with the largest cap height, must
carry a stamped `chosen` face (see `fonts.md`).

## Invariants

- The approved comp is the fixed reference. Nothing measures against an edited
  comp. The identity hashes the width and height as little-endian bytes, then
  the RGBA bytes, in that order.
- One region has exactly one coordinate form.
- The grid letter is the column and the grid digit is the row. Each fraction
  becomes a pixel value by a separate round operation.
- The painted reading uses a fixed 64 by 64 window and the three clauses
  above. Do not change the window size or the clauses.
- The snap-to-ink pad is 6 pixels and the minimum shrink is 6 percent. A
  smaller shrink means no snap.
- The metric constants in `metrics.md` and the gate bars above never change.
- A gate that fails refuses. Force is quoted and recorded, never silent.

## Evidence

Keep the spec JSON, the report JSON, and the side-by-side, heatmap, and region
pair images. Keep the gate state with its score, verdict, and reasons. A gate
reason names the region and the two numbers that differ.

## Report shape

The gate evidence is a JSON report with the comp-diff report plus an
`interpretation` field naming the gate, and a `rawReport` path to the untouched
diff. The compact summary is:

```text
COMP-DIFF [hero] overall 71% (drift) structure 82% color 74% detail 55% bands 68%
PALETTE comp #f7e8e8(62%) ...
REGION masthead drift 78% ...
WORST title (contradicted, 41%); ...
OPEN the side-by-side and the worst region pairs before deciding anything.
```

## Tokens and system decisions

A comp whose palette is adopted by the project becomes a design-system color.
Record it through `../tokens/establish.md` and validate it with
`../tokens/validation.md`. A measured spec is a build contract, not a token; see
`../tokens/artifacts.md` for which artifacts own what.

## Embedded source

The decisive scoring functions. The path and the line range name the source.
`r4f` rounds to 4 decimals. The hash uses the `sha2` crate, version 0.10, and
its `Sha256` type.

```rust
// crates/comp-verbs/src/approved_comp.rs:37-45 — pixel_sha256
pub fn pixel_sha256(img: &Image) -> String {
    let mut hasher = Sha256::new();
    hasher.update(img.width.to_le_bytes());
    hasher.update(img.height.to_le_bytes());
    hasher.update(&img.data);
    format!("{:x}", hasher.finalize())
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:64-80 — grid_to_box
pub fn grid_to_box(span: &str) -> Result<(f64, f64, f64, f64), String> {
    static RE: Lazy<Regex> = Lazy::new(|| Regex::new(r"(?i)^([A-J])([0-9]):([A-J])([0-9])$").unwrap());
    let trimmed = span.trim();
    let caps = RE
        .captures(trimmed)
        .ok_or_else(|| format!("grid span \"{span}\" is not <colrow>:<colrow>, e.g. E0:J4"))?;
    let col = |s: &str| COLS.iter().position(|&c| c == s.to_ascii_uppercase().as_bytes()[0]).unwrap() as f64;
    let c0 = col(&caps[1]);
    let r0: f64 = caps[2].parse().unwrap();
    let c1 = col(&caps[3]);
    let r1: f64 = caps[4].parse().unwrap();
    let x0 = c0.min(c1);
    let x1 = c0.max(c1);
    let y0 = r0.min(r1);
    let y1 = r0.max(r1);
    Ok((x0 / 10.0, y0 / 10.0, (x1 - x0 + 1.0) / 10.0, (y1 - y0 + 1.0) / 10.0))
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:687-691 — grid fraction to pixel box
let px_x = round(boxf.0 * w) as i64;
let px_y = round(boxf.1 * h) as i64;
let px_w = round(boxf.2 * w) as i64;
let px_h = round(boxf.3 * h) as i64;
```

```rust
// crates/comp-verbs/src/comp_spec.rs:126-142 — gray_no_alpha and median_gray
fn gray_no_alpha(data: &[u8], i: usize) -> f64 {
    0.299 * data[i] as f64 + 0.587 * data[i + 1] as f64 + 0.114 * data[i + 2] as f64
}

fn median_gray(img: &Image) -> f64 {
    let n = img.width * img.height;
    let step = (n / 6000).max(1);
    let mut sample: Vec<f64> = Vec::new();
    let mut j = 0;
    while j < n {
        sample.push(gray_no_alpha(&img.data, j * 4));
        j += step;
    }
    sample.sort_by(|a, b| a.partial_cmp(b).unwrap());
    sample[sample.len() / 2]
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:431-516 — painted reading
pub struct PaintedPixels { pub colours: usize, pub soft: f64 }

pub const PAINTED_CLAUSES: [(usize, f64); 3] = [(18, 0.44), (28, 0.38), (60, 0.)];

pub const PAINTED_WINDOW: usize = 64;

fn seg_dist(p: [f64; 3], a: [f64; 3], b: [f64; 3]) -> f64 {
    let ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let l2 = ab.iter().map(|v| v * v).sum::<f64>();
    let t = if l2 == 0. { 0. } else { ((0..3).map(|k| (p[k] - a[k]) * ab[k]).sum::<f64>() / l2).clamp(0., 1.) };
    (0..3).map(|k| (a[k] + t * ab[k] - p[k]).powi(2)).sum::<f64>().sqrt()
}

fn painted_window(img: &Image, skip: &dyn Fn(usize, usize) -> bool, x0: usize, y0: usize, w: usize, h: usize) -> Option<PaintedPixels> {
    let d = &img.data;
    let px = |x: usize, y: usize| { let i = (y * img.width + x) * 4; [d[i] as f64, d[i + 1] as f64, d[i + 2] as f64] };
    let key = |p: [f64; 3]| ((p[0] as u32 >> 4) << 8) | ((p[1] as u32 >> 4) << 4) | (p[2] as u32 >> 4);
    let mut samples: Vec<[f64; 3]> = Vec::new();
    for y in (y0..y0 + h).step_by(2) { for x in (x0..x0 + w).step_by(2) {
        let cells = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)];
        if cells.iter().any(|&(cx, cy)| skip(cx, cy)) { continue; }
        let s = cells.iter().fold([0.; 3], |a, &(cx, cy)| { let p = px(cx, cy); [a[0] + p[0], a[1] + p[1], a[2] + p[2]] });
        samples.push([(s[0] / 4.).floor(), (s[1] / 4.).floor(), (s[2] / 4.).floor()]);
    }}
    if samples.len() < 64 || samples.len() * 8 < w * h { return None; }
    let mut bins: std::collections::BTreeMap<u32, (usize, [f64; 3])> = Default::default();
    for &p in &samples { let e = bins.entry(key(p)).or_insert((0, [0.; 3])); e.0 += 1; for k in 0..3 { e.1[k] += p[k]; } }
    let mut ranked: Vec<(usize, [f64; 3])> = bins.values().map(|&(n, s)| (n, [s[0] / n as f64, s[1] / n as f64, s[2] / n as f64])).collect();
    ranked.sort_by(|a, b| b.0.cmp(&a.0));
    let ground = ranked[0].1;
    let ink = ranked.iter().map(|r| r.1).find(|c| seg_dist(*c, ground, ground) > 48.).unwrap_or(ground);
    let mut off: std::collections::HashMap<u32, usize> = Default::default();
    for &p in &samples { if seg_dist(p, ground, ink) > 24. { *off.entry(key(p)).or_default() += 1; } }
    let min = (samples.len() as f64 * 0.002).max(2.);
    let colours = off.values().filter(|&&n| n as f64 >= min).count();
    let (mut mid, mut busy) = (0usize, 0usize);
    for by in (y0..y0 + h.saturating_sub(7)).step_by(8) { for bx in (x0..x0 + w.saturating_sub(7)).step_by(8) {
        let cells: Vec<(usize, usize)> = (0..64).map(|k| (bx + k % 8, by + k / 8)).collect();
        if cells.iter().any(|&(x, y)| skip(x, y)) { continue; }
        let l: Vec<f64> = cells.iter().map(|&(x, y)| { let p = px(x, y); 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] }).collect();
        let (lo, hi) = l.iter().fold((f64::MAX, f64::MIN), |(a, b), &v| (a.min(v), b.max(v)));
        if hi - lo < 24. { continue; }
        busy += 64;
        mid += l.iter().filter(|&&v| (v - lo) / (hi - lo) > 0.25 && (v - lo) / (hi - lo) < 0.75).count();
    }}
    Some(PaintedPixels { colours, soft: if busy == 0 { 0. } else { mid as f64 / busy as f64 } })
}

fn painted_score(p: &PaintedPixels) -> f64 {
    PAINTED_CLAUSES.iter().map(|&(c, s)| (p.colours as f64 / c as f64).min(if s > 0. { p.soft / s } else { f64::MAX })).fold(0., f64::max)
}

pub fn reads_painted(p: &PaintedPixels) -> bool {
    PAINTED_CLAUSES.iter().any(|&(c, s)| p.colours >= c && p.soft >= s)
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:202-364 — snap_box_to_ink
pub fn snap_box_to_ink(comp: &Image, boxf: (f64, f64, f64, f64), ground: f64) -> Option<(f64, f64, f64, f64)> {
    let pad = 6i64;
    let min_shrink = 0.06;
    let comp_w = comp.width as f64;
    let comp_h = comp.height as f64;
    let pxx = round(boxf.0 * comp_w) as i64;
    let pxy = round(boxf.1 * comp_h) as i64;
    let pxw = round(boxf.2 * comp_w) as i64;
    let pxh = round(boxf.3 * comp_h) as i64;
    if pxw < 8 || pxh < 8 {
        return None;
    }
    let c = r::crop(comp, pxx as f64, pxy as f64, pxw as f64, pxh as f64);
    let w = c.width;
    let h = c.height;
    let (mut x0, mut y0, mut x1, mut y1) = (w as i64, h as i64, -1i64, -1i64);
    for y in 0..h {
        for x in 0..w {
            let i = (y * w + x) * 4;
            let g = gray_no_alpha(&c.data, i);
            if (g - ground).abs() > 60.0 {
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
    let cell = 6usize.max(round((w.min(h) as f64) / 40.0) as usize);
    let cw = w.div_ceil(cell);
    let ch = h.div_ceil(cell);
    let mut cnt = vec![0u32; cw * ch];
    for y in 0..h {
        for x in 0..w {
            let i = (y * w + x) * 4;
            let g = gray_no_alpha(&c.data, i);
            if (g - ground).abs() > 60.0 {
                cnt[(y / cell) * cw + (x / cell)] += 1;
            }
        }
    }
    let mut on = vec![0u8; cw * ch];
    let threshold = (cell * cell) as f64 * 0.04;
    for i in 0..on.len() {
        on[i] = if cnt[i] as f64 >= threshold { 1 } else { 0 };
    }
    let mut grown = vec![0u8; on.len()];
    for y in 0..ch {
        for x in 0..cw {
            if on[y * cw + x] == 0 {
                continue;
            }
            for dy in -1i64..=1 {
                for dx in -1i64..=1 {
                    let nx = x as i64 + dx;
                    let ny = y as i64 + dy;
                    if nx >= 0 && ny >= 0 && (nx as usize) < cw && (ny as usize) < ch {
                        grown[(ny as usize) * cw + nx as usize] = 1;
                    }
                }
            }
        }
    }
    let mask = &grown;
    let mut label = vec![-1i64; cw * ch];
    struct Cand {
        n: u64,
        bx0: i64,
        by0: i64,
        bx1: i64,
        by1: i64,
        touches_side: bool,
    }
    let mut best: Option<Cand> = None;
    for s0 in 0..on.len() {
        if mask[s0] == 0 || label[s0] >= 0 {
            continue;
        }
        let mut stack = vec![s0];
        label[s0] = s0 as i64;
        let mut n: u64 = 0;
        let (mut bx0, mut by0, mut bx1, mut by1) = (cw as i64, ch as i64, -1i64, -1i64);
        while let Some(k) = stack.pop() {
            let kx = (k % cw) as i64;
            let ky = (k / cw) as i64;
            if on[k] != 0 {
                n += cnt[k] as u64;
                if kx < bx0 {
                    bx0 = kx;
                }
                if kx > bx1 {
                    bx1 = kx;
                }
                if ky < by0 {
                    by0 = ky;
                }
                if ky > by1 {
                    by1 = ky;
                }
            }
            for dy in -1i64..=1 {
                for dx in -1i64..=1 {
                    let nx = kx + dx;
                    let ny = ky + dy;
                    if nx < 0 || ny < 0 || nx >= cw as i64 || ny >= ch as i64 {
                        continue;
                    }
                    let nk = (ny as usize) * cw + nx as usize;
                    if mask[nk] != 0 && label[nk] < 0 {
                        label[nk] = s0 as i64;
                        stack.push(nk);
                    }
                }
            }
        }
        let touches_side = bx0 == 0 || bx1 == cw as i64 - 1;
        let cand = Cand { n, bx0, by0, bx1, by1, touches_side };
        match &best {
            None => best = Some(cand),
            Some(b) => {
                if b.touches_side && !cand.touches_side && cand.n * 3 >= b.n {
                    best = Some(cand);
                } else if !b.touches_side && cand.touches_side && cand.n < b.n * 3 {
                    // keep inside
                } else if cand.n > b.n {
                    best = Some(cand);
                }
            }
        }
    }
    if let Some(b) = &best {
        x0 = b.bx0 * cell as i64;
        y0 = b.by0 * cell as i64;
        x1 = ((w as i64) - 1).min((b.bx1 + 1) * cell as i64 - 1);
        y1 = ((h as i64) - 1).min((b.by1 + 1) * cell as i64 - 1);
    }
    let nx0 = 0i64.max(x0 - pad);
    let ny0 = 0i64.max(y0 - pad);
    let nx1 = (w as i64).min(x1 + 1 + pad);
    let ny1 = (h as i64).min(y1 + 1 + pad);
    let shrink = 1.0 - ((nx1 - nx0) * (ny1 - ny0)) as f64 / (w * h) as f64;
    if shrink < min_shrink {
        return None;
    }
    Some((
        (pxx as f64 + nx0 as f64) / comp_w,
        (pxy as f64 + ny0 as f64) / comp_h,
        (nx1 - nx0) as f64 / comp_w,
        (ny1 - ny0) as f64 / comp_h,
    ))
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:366-387 — snap_preserving_ink
fn snap_preserving_ink(comp: &Image, boxf: (f64, f64, f64, f64), ground: f64) -> Option<(f64, f64, f64, f64)> {
    let snapped = snap_box_to_ink(comp, boxf, ground)?;
    let original = r::clamp_rect(comp, boxf.0 * comp.width as f64, boxf.1 * comp.height as f64,
        boxf.2 * comp.width as f64, boxf.3 * comp.height as f64);
    let keep = r::clamp_rect(comp, snapped.0 * comp.width as f64, snapped.1 * comp.height as f64,
        snapped.2 * comp.width as f64, snapped.3 * comp.height as f64);
    let (mut total, mut lost) = (0u64, 0u64);
    for y in original.y..original.y + original.h {
        for x in original.x..original.x + original.w {
            if (gray_no_alpha(&comp.data, (y * comp.width + x) * 4) - ground).abs() > 60. {
                total += 1;
                if x < keep.x || x >= keep.x + keep.w || y < keep.y || y >= keep.y + keep.h { lost += 1; }
            }
        }
    }
    // At most incidental noise may disappear. Preserve the supplied span when
    // the algorithm cannot distinguish a second label from unrelated content.
    (lost * 100 <= total * 5).then_some(snapped)
}
```

```rust
// crates/comp-verbs/src/comp_diff.rs:53-127 — weights, score_pair, verdict_for
fn weights(kind: Option<&str>) -> (f64, f64, f64, f64) {
    // (structure, color, detail, bands)
    match kind {
        Some("plate") | Some("image") => (0.25, 0.2, 0.5, 0.05),
        Some("texture") => (0.15, 0.35, 0.5, 0.0),
        Some("text") => (0.5, 0.25, 0.15, 0.1),
        Some("control") => (0.45, 0.35, 0.2, 0.0),
        _ => (0.35, 0.25, 0.25, 0.15),
    }
}

pub fn score_pair(a: &Image, b: &Image, kind: Option<&str>) -> Score {
    let structure = m::structure_score(a, b, 256);
    let color = m::color_score(a, b);
    let detail = m::detail_score(a, b, 12, 8);
    let bands_a = m::horizontal_bands(a, 128, 0.02);
    let bands_b = m::horizontal_bands(b, 128, 0.02);
    let bands = m::band_score(&bands_a, &bands_b, 0.04);
    let (ws, wc, wd, wb) = weights(kind);
    let overall = ws * structure + wc * color.score + wd * detail.score + wb * bands;
    Score {
        overall: r4f(overall),
        structure: r4f(structure),
        color: r4f(color.score),
        color_intersection: r4f(color.intersection),
        palette_match: r4f(color.palette_match),
        detail: r4f(detail.score),
        detail_raw: r4f(detail.raw_score),
        detail_added: r4f(detail.added_fraction),
        bands: r4f(bands),
    }
}

pub fn verdict_for(s: &Score, kind: Option<&str>) -> &'static str {
    let painted = matches!(kind, Some("plate") | Some("image") | Some("texture"));
    if s.detail_raw < 0.15 {
        return "missing";
    }
    if painted && s.detail < 0.5 {
        return "missing";
    }
    if !painted && s.detail < 0.35 && s.structure < 0.6 {
        if s.detail_raw < 0.2 {
            return "missing";
        }
        if s.structure >= 0.5 && s.color >= 0.5 {
            return "drift";
        }
        return "contradicted";
    }
    if s.detail < 0.35 && s.structure < 0.6 {
        return "missing";
    }
    if s.structure < 0.3 {
        return "contradicted";
    }
    if painted && (s.structure < 0.45 || s.detail_added > 0.4) {
        return "contradicted";
    }
    if kind == Some("text") && s.color >= 0.5 {
        return if s.overall >= 0.8 { "match" } else { "drift" };
    }
    if (kind == Some("chrome") || kind == Some("control")) && s.structure >= 0.5 && s.color >= 0.5 {
        return if s.overall >= 0.8 { "match" } else { "drift" };
    }
    if s.overall >= 0.8 {
        return "match";
    }
    if s.overall >= 0.6 {
        return "drift";
    }
    "contradicted"
}
```

```rust
// crates/comp-verbs/src/comp_diff.rs:175-201 — best_shift
pub fn best_shift(comp: &Image, build: &Image, work_width: usize) -> Shift {
    let ww = work_width as f64;
    let h = 8f64.max(round((comp.height as f64 / comp.width as f64) * ww));
    let a = m::blur_gray(&m::to_gray(&r::resize(comp, ww, h)), 2);
    let b = m::blur_gray(&m::to_gray(&r::resize(build, ww, h)), 2);
    let max_shift = 2f64.max(round(ww * 0.04));
    let mut best_dx = 0i64;
    let mut best_dy = 0i64;
    let mut best_score = m::ssim_shifted(&a, &b, 0, 0, 8);
    let steps = [-max_shift, -max_shift / 2.0, 0.0, max_shift / 2.0, max_shift];
    for &dy in &steps {
        for &dx in &steps {
            let sc = m::ssim_shifted(&a, &b, round(dx) as i64, round(dy) as i64, 8);
            if sc > best_score + 0.01 {
                best_dx = round(dx) as i64;
                best_dy = round(dy) as i64;
                best_score = sc;
            }
        }
    }
    let scale = comp.width as f64 / ww;
    Shift {
        dx: round(best_dx as f64 * scale) as i64,
        dy: round(best_dy as f64 * scale) as i64,
        score: best_score,
    }
}
```

### Portable algorithm

1. Align the build to the comp: `stretch` resizes to the comp size; `cover`
   scales to cover then center-crops; `top` scales to the comp width and pads
   white below.
2. Score the pair: structure at 256 wide, color with `color_score`, detail at
   12 by 8, bands at 128 wide with `min_gap = 0.02` and `tol = 0.04`. Mix by
   the kind weights table.
3. Verdict: apply the nine rules in `verdict_for` in order. The first match
   wins. `match`, `drift`, `contradicted`, or `missing`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp-verbs/src/comp_spec.rs`,
`crates/comp-verbs/src/comp_diff.rs`,
`crates/comp-verbs/src/build_phase.rs`,
`crates/comp-verbs/src/approved_comp.rs`.
