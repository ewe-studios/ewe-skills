# Region map

A region map names what is actually visible in the approved comp before asset
production. It is not a page build and not an asset approval.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/region-map.md`.

## When to use

Use `region-map` after the comp round approves a comp and before plates are
produced. It turns the comp into a measured map of regions.

Do not use it for a code-led build. Do not treat it as an approval. The plan
and asset review in `component-review.md` is where the user approves the
plates.

## Image methods

The measurement, the crops, and the inspection reports are image work. Read
`../images/comp.md` for the methods behind these commands.

## Step 1: Grid the comp

Run the comp-spec verb with a grid and open the original and the gridded
images:

```bash
"$LETS_DESIGN_RUNNER" comp-spec --comp <comp.png> --grid
```

## Step 2: Write the regions file

Run the schema to get the JSON fields:

```bash
"$LETS_DESIGN_RUNNER" comp-spec --schema
```

Write `regions.json` with a `regions` array. Each region needs:

- a stable `id`;
- a `kind`;
- a `note`;
- exactly one of `pixelBox`, a normalized `box`, or a `grid`.

Use the original comp's dimensions.

## Step 3: Inspect the map

Run the inspection:

```bash
"$LETS_DESIGN_RUNNER" comp-spec --comp <comp.png> --regions regions.json --inspect-map
```

The output points to a report, an overlay, exact crops, and comparison sheets
of masked references.

Open the comparison sheets first to inspect the affected crops together. Then
open individual crops where more detail is needed. Compare their bounds with
the original. Inspect excluded foreground pixels as well as geometry errors.

Every overlapping non-container code box is masked in full, including empty
space inside it. Bound separate text elements separately so artwork in the gaps
stays visible. A container describes their layout extent and never replaces its
children.

Correct the map and inspect again. Use a new output directory each time. Zero
errors does not certify crop accuracy. Coverage warnings are hints, not proof
of completeness.

If the request ends at mapping, stop with the map, the inspection report, and
the unresolved findings. To continue a build, measure the inspected map:

```bash
"$LETS_DESIGN_RUNNER" comp-spec --comp <comp.png> --regions regions.json
```

Then follow `new-work.md`.

The `--auto` flag produces horizontal band scaffolding, not element
identification. It is optional and does not replace authoring a map.

## Containment

`parentId` identifies an enclosing `container: true` region. Parent and
children keep separate IDs and crops. Containment never transfers approval.

## What varies independently

Split regions by what varies independently:

- Content the site swaps: room photos, products, people.
- Moving parts: anything a hover or the signature interaction moves.
- Structure: frames, surrounds, ornament.

A window with open shutters onto a room is three kinds of region: the surround
as a plate with a transparent opening, the room as an image region beneath it,
and each shutter as its own plate. Overlapping regions are composited in the
page.

## Painted material

When measuring, the runner flags a `text`, `control`, or `chrome` region,
containers included, whose crop looks painted. That is many colors and soft
gradients. It also flags regions marked `codeDrawn`. The plan and asset review
shows those to the user first.

Do not leave the catch to the user. If a region is painted material, a figure,
a photograph, a metal or paper surface, classify it `plate`, `image`, or
`texture` now.

Comp crops are reference evidence only. They are never production assets. The
map inspector marks its PNGs as comp-derived.

## The painted-material check: fixed algorithm

The `comp-spec` measurement flags a code region whose crop reads painted. The
flag is not a refusal. It sends the region to the plan and asset review. The
fixed test behind the flag:

### Region kinds

`kind` is one of `plate`, `image`, `texture` (painted material, ships as a
raster) or `text`, `control`, `chrome` (code draws it), plus `band` in a
draft. A note that names painted material under a code kind is refused unless
the region sets `codeDrawn: true`.

```rust
// crates/comp-verbs/src/comp_spec.rs:28-38
pub(crate) fn is_raster_kind(k: &str) -> bool {
    matches!(k, "plate" | "image" | "texture")
}
pub(crate) fn is_kind(k: &str) -> bool {
    matches!(k, "plate" | "image" | "texture" | "text" | "control" | "chrome" | "band")
}

/// JS: PAINTED_NOTE.
static PAINTED_NOTE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(r"(?i)\b(diagram|drawing|drawn|illustration|illustrations|illustrated|figure|schematic|exploded|photo|photos|photograph\w*|picture|painting|painted|render|rendered|rendering|artwork|engraving|etching|linework|line art|texture|textured|textures|grain|fabric|halftone|watercolou?r|sketch|sketched|blueprint|geometry|leader lines?|callout lines?|thumbnail|silhouette|product shot|hero image|3d)\b").unwrap()
});
```

### The painted reading

A window of at most 64 pixels on each side reads pixels with a 2-by-2 box
average. It ranks color bins, takes the most common as the ground, finds the
first bin more than 48 away as the ink, counts the colors more than 24 away
from the ground-ink segment, and measures the share of mid-tone pixels in busy
8-by-8 blocks. The window reads painted when any clause holds: (colors, soft)
at least (18, 0.44) or (28, 0.38), or 60 colors alone.

```rust
// crates/comp-verbs/src/comp_spec.rs:438
pub const PAINTED_CLAUSES: [(usize, f64); 3] = [(18, 0.44), (28, 0.38), (60, 0.)];
```

```rust
// crates/comp-verbs/src/comp_spec.rs:451
pub const PAINTED_WINDOW: usize = 64;
```

The outer placement and the inner sampling use two different strides. The
half-window stride spaces the window origins. Inside one window, the 2-by-2
box average steps two pixels in x and two pixels in y.

```rust
// crates/comp-verbs/src/comp_spec.rs:456-471
pub fn painted_pixels_window(img: &Image, skip: &dyn Fn(usize, usize) -> bool, win: usize) -> Option<PaintedPixels> {
    let starts = |n: usize| -> Vec<usize> { let w = win.min(n) & !1; if w == 0 { return vec![]; }
        let mut v: Vec<usize> = (0..=(n - w)).step_by((w / 2).max(2) & !1).collect(); if *v.last().unwrap() != (n - w) & !1 { v.push((n - w) & !1); } v };
    let (ww, wh) = (win.min(img.width) & !1, win.min(img.height) & !1);
    let score = painted_score;
    let mut best: Option<PaintedPixels> = None;
    for &y in &starts(img.height) { for &x in &starts(img.width) {
        let Some(p) = painted_window(img, skip, x, y, ww, wh) else { continue; };
        if best.as_ref().map_or(true, |b| score(&p) > score(b)) { best = Some(p); }
    }}
    best
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:473-507
fn painted_window(img: &Image, skip: &dyn Fn(usize, usize) -> bool, x0: usize, y0: usize, w: usize, h: usize) -> Option<PaintedPixels> {
    let d = &img.data;
    let px = |x: usize, y: usize| { let i = (y * img.width + x) * 4; [d[i] as f64, d[i + 1] as f64, d[i + 2] as f64] };
    let key = |p: [f64; 3]| ((p[0] as u32 >> 4) << 8) | ((p[1] as u32 >> 4) << 4) | (p[2] as u32 >> 4);
    // 2x box average: comp grain and paper noise average out, painted tone does not.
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
```

`seg_dist` is the Euclidean distance in red, green, blue space from point `p`
to the segment `a` to `b`. The projection `t` is the dot product of `p - a`
with `b - a`, divided by the squared length of `b - a`, clamped to 0 to 1. A
degenerate segment with `a == b` has zero length and sets `t` to 0. The clamp
makes a point that projects past either endpoint measure to that endpoint.

The ink test uses `seg_dist(color, ground, ground)`, which is the distance to
the one-point ground segment. The off-segment test uses
`seg_dist(pixel, ground, ink)`, which is the distance to the ground-to-ink
segment.

```rust
// crates/comp-verbs/src/comp_spec.rs:440-445
fn seg_dist(p: [f64; 3], a: [f64; 3], b: [f64; 3]) -> f64 {
    let ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let l2 = ab.iter().map(|v| v * v).sum::<f64>();
    let t = if l2 == 0. { 0. } else { ((0..3).map(|k| (p[k] - a[k]) * ab[k]).sum::<f64>() / l2).clamp(0., 1.) };
    (0..3).map(|k| (a[k] + t * ab[k] - p[k]).powi(2)).sum::<f64>().sqrt()
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:510-516
fn painted_score(p: &PaintedPixels) -> f64 {
    PAINTED_CLAUSES.iter().map(|&(c, s)| (p.colours as f64 / c as f64).min(if s > 0. { p.soft / s } else { f64::MAX })).fold(0., f64::max)
}

pub fn reads_painted(p: &PaintedPixels) -> bool {
    PAINTED_CLAUSES.iter().any(|&(c, s)| p.colours >= c && p.soft >= s)
}
```

### Portable algorithm

Inputs: the comp crop pixels of one region, and a `skip` mask for pixels
another raster region owns.

1. Size the window. It is `min(64, crop width)` by `min(64, crop height)`,
   each rounded down to an even number. A crop smaller than 64 pixels uses its
   own size. A dimension below 2 pixels gives a window side of 0, and the crop
   is not scored.
2. Place the windows. The x origins are 0, then steps of half the window
   width rounded down to even with a floor of 2, up to `crop width - window
   width`. If the last start is not already the far edge, append a window
   anchored at `(crop width - window width)` rounded down to even. Place the y
   origins the same way. Score every window and keep the strongest by
   `painted_score`.
3. Sample inside one window with a 2-by-2 box average, at a stride of 2
   pixels in x and y. If any of the four pixels in a cell is in the `skip`
   mask, drop that cell. A window with fewer than 64 samples, or fewer than
   half its pixels kept, is not scored.
4. Group samples into color bins by the top 4 bits of each channel. The
   most frequent bin is the ground. The ink is the first bin at a red, green,
   blue channel distance greater than 48 from the ground, or the ground when
   none is.
5. Count the off-segment colors: bins at distance greater than 24 from the
   ground-ink segment, each with a count of at least `max(2, 0.002 * samples)`.
6. Measure softness in 8-by-8 blocks. A block is busy when its luma range
   (0.299 R + 0.587 G + 0.114 B) is at least 24. A pixel is mid-tone when its
   luma sits above 25 percent and below 75 percent of the block range. `soft`
   is the mid-tone count over the busy count.
7. The window reads painted when `colors >= 18 and soft >= 0.44`, or
   `colors >= 28 and soft >= 0.38`, or `colors >= 60`. The flag goes on the
   region when its crop reads painted.
8. The flag never refuses the region. It marks `painted-pixels` and sends the
   region to the plan and asset review.

Verified against: `crates/comp-verbs/src/comp_spec.rs` tests
`a_painted_patch_reads_the_same_in_a_tight_box_and_a_generous_one` (the same
strongest window and the same reading at crop widths 120, 240, 400, and 640),
`continuous_tone_crop_reads_painted_and_is_flagged_on_a_code_region`,
`flat_type_on_grained_ground_does_not_read_painted`, and
`containers_flag_on_unmapped_painted_material_between_their_raster_children`.
`tests/oracle/golden/comp-spec-refuses-painted-chrome.json` pins the note
refusal, and `tests/oracle/golden/comp-spec-regions.json` pins the region
measurement path. `tests/fixtures/comp-fidelity/sample.png` and
`crates/comp/tests/parity.rs` check the image pipeline parity, not the painted
window. No test pins the final anchored window or the minimum stride of 2; the
source defines them. The ink and off-segment tests are strict, `> 48` and
`> 24`, at `crates/comp-verbs/src/comp_spec.rs:491` and
`crates/comp-verbs/src/comp_spec.rs:493`. No test pins either boundary.

## Invariants

- One region has exactly one box form.
- A container never replaces its children.
- Containment never transfers approval.
- A crop of the comp is never a production asset.

## Evidence

The map is the evidence. The runner's inspection report, overlay, and crops
prove the bounds. When no runner implements the comp-spec verb, use the methods
in `../images/comp.md` to reproduce the crops and the overlay, and check the
geometry against `../checks/check-clipped-overflow-container.md` for a box that
cuts artwork.

## Report shape

Return:

1. The `regions.json` path and the region count.
2. The inspection report path and the unresolved findings.
3. The flagged painted-material regions and their new kinds.
4. One line saying whether the map ends here or continues into `new-work.md`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/region-map.md`.
