# Metrics

`metrics.md` holds the comparison math between a comp and a build screenshot:
gray, structural similarity, color distance, palette, detail energy, and
horizontal bands.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/metrics.rs`.

## When to use

Use this file when a build or a plate must be scored against a comp. The
`comp-diff` verb and the hero, plate, and responsive gates all read these
measures.

Do not use it to prove two images come from the same source pixels. That is
`source-pixels.md`. Do not use it to measure lettering. That is `fonts.md`.

## The pipeline

```mermaid
flowchart LR
    A[RGBA image] --> B[to_gray]
    B --> C[resize to work width]
    C --> D[box blur radius 2]
    D --> E[SSIM over windows]
    A --> F[color histogram]
    F --> G[dominant colors in CIELAB]
    G --> H[palette match]
    A --> I[detail grid]
    I --> J[detail score]
    A --> K[row means]
    K --> L[horizontal bands]
```

Gray images store as 32-bit floats at every stage, matching the JavaScript
`Float32Array`. The rounding at each store is part of numeric parity, so the
implementation keeps the 32-bit stores rather than accumulating in 64-bit.

## Number semantics

`round` and `round_fixed` follow the JavaScript number rules. `raster.md`
defines them. This file repeats the tie rules because the work widths and the
metric outputs depend on them.

- `round(x)` is `Math.round`: `floor(x + 0.5)`. An exact half tie goes toward
  positive infinity. `round(2.5) = 3`, `round(-0.5) = 0`, and `round(-1.5) = -1`.
  Do not use the Rust `f64::round`, which sends ties away from zero.
- `round_fixed(v, n)` is `+v.toFixed(n)`. It uses the exact decimal expansion
  of the double. It keeps `n` fractional digits. When the first dropped digit
  is at least 5, it adds 1 to the retained magnitude and carries through any
  9s. A negative value keeps its sign, so an exact tie goes away from zero.
  The test uses the exact expansion, not the shortest decimal literal:
  `round_fixed(1.005, 2) = 1.0` and `round_fixed(0.68515, 4) = 0.6852`.
- An 8-bit store (`u8w`) truncates toward zero, then wraps modulo 256. It does
  not round and it does not saturate. `u8w(254.9) = 254` and `u8w(256.0) = 0`.

## Resize

Every work-width resize in this file calls `resize`. The function is defined in
`images/raster.md`, in the `Steps for resize` section and in its Embedded
source. It has this contract:

- The target width and height are rounded first, then clamped to at least 1:
  `dst_w = max(1, round(width))` and `dst_h = max(1, round(height))`. A target
  equal to the source size returns a clone.
- The scales are `sx = src_w / dst_w` and `sy = src_h / dst_h`.
- Area-average shrink applies only when `sx >= 1` AND `sy >= 1` (both axes
  shrink or stay equal). For output pixel `(x, y)`, the source box is
  `x0 = floor(x * sx)`, `x1 = min(src_w, max(x0 + 1, floor((x + 1) * sx)))`,
  `y0 = floor(y * sy)`, and
  `y1 = min(src_h, max(y0 + 1, floor((y + 1) * sy)))`. Average the Red, Green,
  Blue, Alpha (RGBA) channels over that integer box and divide by the pixel
  count.
- In every other case (one or both axes grow, including a mixed shrink and
  grow), use bilinear sampling. For output pixel `(x, y)`, set
  `fx = min(src_w - 1, (x + 0.5) * sx - 0.5)` and
  `fy = min(src_h - 1, (y + 0.5) * sy - 0.5)`. Then set
  `x0 = max(0, floor(fx))`, `x1 = min(src_w - 1, x0 + 1)`,
  `y0 = max(0, floor(fy))`, `y1 = min(src_h - 1, y0 + 1)`, `wx = fx - x0`, and
  `wy = fy - y0`. For each channel:
  `v = (p00*(1-wx) + p10*wx)*(1-wy) + (p01*(1-wx) + p11*wx)*wy`, where
  `p00 = src[y0][x0]`, `p10 = src[y0][x1]`, `p01 = src[y1][x0]`, and
  `p11 = src[y1][x1]`.
- The result stores with 8-bit truncation (`u8w`): truncate toward zero, then
  wrap modulo 256. It does not round and it does not saturate.

Rule: shrink uses area averaging, grow uses bilinear sampling, each target axis
is at least 1, and each stored channel truncates to 8 bits.

## Gray

```text
to_gray(img) -> Gray
```

1. Composite the pixel over white: `c = c * a + 255 * (1 - a)` for each channel.
2. Apply the Rec. 709 luma coefficients:

```text
gray = 0.2126 * r + 0.7152 * g + 0.0722 * b
```

3. Store the result as a 32-bit float.

`blur_gray(gray, r)` is a separable box blur of radius `r` with a window of
`2r + 1`. Radius 0 or less returns a clone.

Edges clamp (replicate). A tap outside the image takes the nearest edge pixel:
`clampi(x, 0, width - 1)` on the horizontal pass and `clampi(y, 0, height - 1)`
on the vertical pass. Every output divides by the full window `2r + 1`. The
replicated edge taps count in that window. The pass does not zero-pad and does
not shorten the window at the edge.

## Structural similarity

The Structural Similarity Index Measure (SSIM) is computed per window over the
gray images.

```text
ssim(a, b, win=8) -> 0..1
```

For each non-overlapping `win` by `win` window:

```text
c1 = (0.01 * 255)^2
c2 = (0.03 * 255)^2

score = (2*ma*mb + c1) * (2*cov + c2)
        ---------------------------------
        (ma^2 + mb^2 + c1) * (va + vb + c2)
```

`ma` and `mb` are the window means. `va`, `vb`, and `cov` are the window
variances and covariance, each divided by `win*win - 1`. The result is the mean
over all windows. A size with no full window returns `1.0`.

`ssim_shifted(a, b, dx, dy, win=8)` shifts one image by `dx, dy` and scores the
overlap. It does not pad. It crops the overlap, then calls `ssim` on that crop.

Let `w = a.width - |dx|` and `h = a.height - |dy|`. A `w` or `h` below `win`
returns `0.0`. The source offsets are `ax = max(0, -dx)`, `ay = max(0, -dy)`,
`bx = max(0, dx)`, and `by = max(0, dy)`. The two overlap rasters are copied
out, and `ssim` RECOMPUTES the windows over the overlap only. The windows start
at `(0, 0)` of the overlap and step by `win`. A trailing partial block is
dropped. The overlap score is not a reuse of the full-image windows.

### Structure score

```text
structure_score(imgA, imgB, work_width=256) -> 0..1
```

1. Fix `ww = 256`. The first image's aspect ratio defines the height for both
   images: `h = max(8, round((imgA.height / imgA.width) * ww))`. Resize image A
   and image B to the same `ww` by `h` grid. Image B's own aspect ratio does
   not change `h`.
2. Blur both with radius 2.
3. Use a window `win = clamp(floor(min(ww, h) / 8), 2, 8)`.
4. Take the base SSIM, then retry with shifts on the grid
   `[-m, -m/2, 0, m/2, m]` in both axes, where `m = max(2, round(ww * 0.04))`.
5. Return the best score, clamped to 0 through 1.

## Color distance

The color space is CIELAB (the International Commission on Illumination
L\*a\*b\* space). The distance is plain Euclidean distance between the L, a, and
b coordinates. The conversion is custom. It is not a library.

### sRGB to CIELAB

The source is `crates/comp/src/metrics.rs:179-195`. First linearize each sRGB
channel `c` in 0 through 255:

```text
c = c / 255
lin = c / 12.92                    when c <= 0.04045
lin = ((c + 0.055) / 1.055)^2.4    otherwise
```

Then apply the red, green, blue to X, Y, Z matrix. Divide X and Z by the D65
white point:

```text
X = (lin_r * 0.4124 + lin_g * 0.3576 + lin_b * 0.1805) / 0.95047
Y =  lin_r * 0.2126 + lin_g * 0.7152 + lin_b * 0.0722
Z = (lin_r * 0.0193 + lin_g * 0.1192 + lin_b * 0.9505) / 1.08883
```

Apply `f(t)` to X, Y, and Z:

```text
f(t) = t^(1/3)            when t > 0.008856
f(t) = 7.787 * t + 16/116 otherwise
```

The output is:

```text
L = 116 * f(Y) - 16
a = 500 * (f(X) - f(Y))
b = 200 * (f(Y) - f(Z))
```

`deltaE` is the Euclidean distance. The source is
`crates/comp/src/metrics.rs:197-200`.

```text
deltaE(lab1, lab2) = sqrt((L1-L2)^2 + (a1-a2)^2 + (b1-b2)^2)
```

The embedded functions are in Embedded source.

### Color histogram

```text
color_histogram(img, sample_step=2) -> 4096 bins
```

- 4096 bins, 4 bits per channel: `key = (r >> 4) << 8 | (g >> 4) << 4 | (b >> 4)`.
- A pixel counts only when its alpha is at least 16.
- Pixels are sampled every `sample_step` in both axes.
- The bins normalize to a sum of 1.

`histogram_intersection(h1, h2)` is the sum of the per-bin minimums.

### Dominant colors

```text
dominant_colors(img, k=6, sample_step=3) -> [ {hex, coverage, lab} ]
```

1. Build the 4096-bin histogram with `sample_step = 3`. Each bin stores an
   `f32` weight.
2. Keep the bins with a weight above `0.0005`. The test is strictly greater.
3. Sort the kept bins by weight in descending order. This order is the
   clustering order. The sort is stable, so equal weights keep the histogram
   bin order.
4. Build a center for each bin from its 4-bit channels:
   `r = ((key >> 8) & 15) * 16 + 8`,
   `g = ((key >> 4) & 15) * 16 + 8`, and `b = (key & 15) * 16 + 8`. Convert
   that center to CIELAB.
5. Find the nearest cluster by `deltaE`. A bin joins that cluster when the
   distance is below `14.0`. Otherwise the bin starts a new cluster.
6. When a bin joins a cluster, update the mean by weight. For each channel:
   `rgb = (old_rgb * old_weight + bin_rgb * bin_weight) / (old_weight + bin_weight)`.
   Recompute the cluster CIELAB from the new RGB. The new cluster weight is
   `old_weight + bin_weight`.
7. Sort the clusters by weight in descending order and keep the top `k`.
8. Let `covered` be the sum of the weights of the kept clusters. When that sum
   is 0, use `1.0`.
9. Each color reports:
   - `hex`: `to_hex` of the cluster RGB. `to_hex` rounds each channel with
     `round`, clamps it to 0 through 255, and writes two lowercase hex digits.
   - `coverage`: `round_fixed(weight / covered, 4)`. This is the weight divided
     by the kept total and rounded to 4 decimals.
   - `lab`: the cluster CIELAB after its last mean update.

The source is `crates/comp/src/metrics.rs:239-310` and is in Embedded source.

### Palette match

```text
palette_match(comp_colors, build_colors) -> 0..1
```

For each comp color, find the nearest build color by `deltaE`. Score that color
as `coverage * max(0, 1 - best / 25.0)`. Sum the weighted scores. An empty comp
palette returns `1.0`.

### Color score

```text
color_score(imgA, imgB) -> { score, intersection, palette_match }
```

- `intersection` uses `sample_step = 2`.
- `palette_match` uses `k = 6` and `sample_step = 3`.
- `score = 0.35 * intersection + 0.65 * palette_match`.

## Detail

```text
detail_grid(img, cols=12, rows=8, work_width=512) -> { cols, rows, cells }
```

1. Fix `ww = 512`. This function uses the input image's own aspect ratio:
   `h = max(rows, round((img.height / img.width) * ww))`. Resize the image to
   `ww` by `h`.
2. Convert to gray.
3. For every interior pixel, compute the gradient magnitude:

```text
gx = |gray(x+1, y) - gray(x-1, y)|
gy = |gray(x, y+1) - gray(x, y-1)|
```

4. Map each interior pixel to a cell. The source is
   `crates/comp/src/metrics.rs:348-382` and is in Embedded source.
   - Only interior pixels take part: `x` from 1 through `width - 2`, and `y`
     from 1 through `height - 2`.
   - Column: `cx = min(cols - 1, floor((x / width) * cols))`.
   - Row: `cy = min(rows - 1, floor((y / height) * rows))`.
   - Cell index: `cy * cols + cx`.
   - Add `gx + gy` to the cell sum. Add 1 to the cell count.
5. Average each cell: `cell = sum / count` when `count != 0`. When
   `count == 0`, `cell = 0.0`. The denominator is the count of interior pixels
   that map to the cell. It is not the cell area. The sums, the counts, and the
   result store as `f32`.

### Detail score

```text
detail_score(imgA, imgB, cols=12, rows=8) -> { score, raw_score, added_fraction }
```

- `floor = 1.5`.
- For each cell, read `ca` once from the comp grid and `cb` once from the build
  grid. `ca` is a single value. It is the gate and the weight, and it also
  stands in the ratio. It is not applied twice.
- Gate: only a cell with `ca > floor` enters the sum. For that cell, add
  `min(cb/ca, ca/cb) * ca` to `s`, and add `ca` to `w`.
- `raw_score` is `s / w`. When `w == 0`, `raw_score = 1.0`.
- A cell counts as added detail when `cb > ca * 1.8` AND `cb > floor * 2.0`.
  This test runs on every cell, independent of the gate.
- `added_fraction` is the count of added cells divided by the cell count.
- `score = max(0, raw_score - 0.5 * added_fraction)`.

A cell that fails the gate still takes part in the added test. The gate and the
added test read the same `ca`, but the gate alone controls `s` and `w`.

## Diff map

```text
diff_map(imgA, imgB, work_width=384) -> Gray { width, height, data }
```

1. Fix `ww = work_width` (default 384). The first image's aspect ratio defines
   the output height for both images:
   `h = max(8, round((imgA.height / imgA.width) * ww))`. The output is `ww`
   wide and `h` high. This is the same height rule as `structure_score`, with
   `ww = 384`.
2. Resize image A and image B to the same `ww` by `h` grid with `resize`.
   Image B's own aspect ratio is ignored.
3. The color space is Red, Green, Blue (RGB), not CIELAB. For each pixel,
   subtract the stored 8-bit red, green, and blue channels. Ignore alpha. The
   raw distance is the Euclidean RGB distance:

```text
d_raw = sqrt((rA - rB)^2 + (gA - gB)^2 + (bA - bB)^2)
```

4. Store `min(1, d_raw / 200)` as a 32-bit float. Then box-blur the map with
   radius 1 and clamped edges. The heatmap renderer reads this map.

Size-mismatch rule: image A and image B do not need the same size or the same
aspect ratio. The function does not reject the pair, crop it, or pad it. It
resizes both images to the one `ww` by `h` grid. When the aspect ratios differ,
image B is stretched to image A's ratio. The map then shows resampling
distortion as well as content difference. The map always has the same width and
height for both inputs. A width below 1 cannot occur because an `Image` has at
least 1 pixel in each axis.

## Horizontal bands

```text
horizontal_bands(img, work_width=128, min_gap=0.02) -> [ {y, strength} ]
```

1. Fix `ww = work_width` (default 128). This function uses the input image's
   own aspect ratio: `h = max(16, round((img.height / img.width) * ww))`.
   Resize the image to `ww` by `h`.
2. Compute the mean red, green, and blue per row. Each mean divides by `ww`.
3. For each row `y` from 1 through `h - 1`, compare it with row `y - 1`. A row
   edge exists when the Euclidean red, green, and blue difference is strictly
   above `18.0`. Store the edge at normalized y:

```text
e.y = y / h
```

The denominator is the resized height `h`, not `h - 1`. The row index `y` is
the lower row of the pair, so `e.y` is in `(0, 1)`.
4. `e.strength = min(1, d / 120.0)`.
5. Merge edges in ascending y with this deterministic chain rule. Keep a merged
   list. Take each edge in order and compare it only with the last retained
   band:
   - When `e.y - last.y < min_gap`, the edge merges into the last band.
     - When `e.strength > last.strength`, replace the last band with `e` (new
       `y` and new `strength`).
     - Otherwise, discard `e`. The last band keeps its `y` and `strength`.
   - When `e.y - last.y >= min_gap`, append `e` as a new band.
   - The test is strict: a gap exactly equal to `min_gap` does not merge.
   - A strength tie keeps the earlier band, because the test is strict `>`.
   - The comparison is always against the last retained band. A run of edges
     can therefore collapse through that band. When a weaker edge is discarded,
     the retained y does not move, so a later edge can still be at least
     `min_gap` from it and start a new band.

### Band score

```text
band_score(a, b, tol=0.04) -> 0..1
```

Matching is many-to-one and existence based. A band counts as matched when at
least one band on the other side has `|y - y'| <= tol`. The test includes the
boundary. There is no one-to-one assignment, no greedy pairing, and no nearest
pair selection. One band can match any number of bands on the other side, and a
matched band is not removed from the pool.

- `recall = matched(a, b) / len(a)`. `matched(a, b)` is the count of bands in
  `a` that have at least one match in `b`.
- `precision = matched(b, a) / len(b)`. `matched(b, a)` is the count of bands in
  `b` that have at least one match in `a`.
- `score = 0.6 * recall + 0.4 * precision`.

Empty-side rule: an empty side uses `1.0` for its own ratio. The results are:

- Both `a` and `b` empty: the function returns `1.0` before it computes the
  ratios.
- `a` empty and `b` not empty: `recall = 1.0`, `precision = 0.0`, so
  `score = 0.6`.
- `a` not empty and `b` empty: `recall = 0.0`, `precision = 1.0`, so
  `score = 0.4`.

The two sides are not symmetric. Recall has weight 0.6 and precision has weight
0.4.

## Invariants

- Never change the two SSIM constants. They are `0.01` and `0.03` of 255.
- Never zero-pad the blur. The edge pixel replicates.
- A shifted SSIM crops the overlap. It never pads, and it recomputes its own
  windows over the overlap.
- Never change the Rec. 709 luma coefficients.
- Never change the `deltaE` color distance space. It is CIELAB, Euclidean. The
  diff map is a separate RGB distance, not CIELAB.
- Keep the CIELAB conversion custom. Keep the matrix, the `f(t)` knee at
  `0.008856`, and the linearization threshold at `0.04045`.
- Keep the clustering order, the join distance `14.0`, and the weighted mean
  update. They define the dominant colors.
- The detail cell denominator is the pixel count, not the cell area.
- Never change the color score mix. It is 0.35 histogram, 0.65 palette.
- Never invent a metric the source does not define. When a value is unknown,
  report `unknown`.

## Evidence

Record the two image paths, their sizes, and every intermediate score:
structure, color intersection, palette match, detail raw, detail added, and
bands. Keep the work widths (256, 384, 512, 128) in the inputs so a reader can
reproduce the numbers.

## Visual verification gate

Enforce this hard gate on every visual comparison against a reference image:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent SSIM difference (`SSIM >= 0.99`).
- Enforce these thresholds by default.
- Fail any capture automatically when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every visual comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

## Report shape

The `comp-diff` report uses this envelope. See `comp.md` for the full report.
The scores object alone is:

```json
{
  "overall": 0.71,
  "structure": 0.82,
  "color": 0.74,
  "colorIntersection": 0.61,
  "paletteMatch": 0.80,
  "detail": 0.66,
  "detailRaw": 0.72,
  "detailAdded": 0.12,
  "bands": 0.68
}
```

## Embedded source

The decisive comparison functions. The path and the line range name the
source. Gray images store as 32-bit floats at every stage, matching the
JavaScript `Float32Array`.

```rust
// crates/comp/src/metrics.rs:84-131 — ssim over a window grid
pub fn ssim(a: &Gray, b: &Gray, win: usize) -> f64 {
    assert!(a.width == b.width && a.height == b.height, "ssim: size mismatch");
    let c1 = (0.01 * 255.0f64).powi(2);
    let c2 = (0.03 * 255.0f64).powi(2);
    let w = a.width;
    let (mut total, mut n) = (0f64, 0f64);
    let winf = (win * win) as f64;
    let mut y = 0;
    while y + win <= a.height {
        let mut x = 0;
        while x + win <= a.width {
            let (mut ma, mut mb) = (0f64, 0f64);
            for yy in 0..win {
                for xx in 0..win {
                    let i = (y + yy) * w + x + xx;
                    ma += a.data[i] as f64;
                    mb += b.data[i] as f64;
                }
            }
            ma /= winf;
            mb /= winf;
            let (mut va, mut vb, mut cov) = (0f64, 0f64, 0f64);
            for yy in 0..win {
                for xx in 0..win {
                    let i = (y + yy) * w + x + xx;
                    let da = a.data[i] as f64 - ma;
                    let db = b.data[i] as f64 - mb;
                    va += da * da;
                    vb += db * db;
                    cov += da * db;
                }
            }
            va /= winf - 1.0;
            vb /= winf - 1.0;
            cov /= winf - 1.0;
            total += ((2.0 * ma * mb + c1) * (2.0 * cov + c2))
                / ((ma * ma + mb * mb + c1) * (va + vb + c2));
            n += 1.0;
            x += win;
        }
        y += win;
    }
    if n != 0.0 {
        total / n
    } else {
        1.0
    }
}
```

```rust
// crates/comp/src/metrics.rs:157-175 — structure_score (blur plus shift grid)
pub fn structure_score(img_a: &Image, img_b: &Image, work_width: usize) -> f64 {
    let ww = work_width as f64;
    let h = 8f64.max(round((img_a.height as f64 / img_a.width as f64) * ww));
    let a = blur_gray(&to_gray(&resize(img_a, ww, h)), 2);
    let b = blur_gray(&to_gray(&resize(img_b, ww, h)), 2);
    let win = 8f64.min(2f64.max((ww.min(h) / 8.0).floor())) as usize;
    let mut best = ssim(&a, &b, win);
    let max_shift = 2f64.max(round(ww * 0.04));
    let steps = [-max_shift, -max_shift / 2.0, 0.0, max_shift / 2.0, max_shift];
    for &dy in &steps {
        for &dx in &steps {
            if dx == 0.0 && dy == 0.0 {
                continue;
            }
            best = best.max(ssim_shifted(&a, &b, round(dx) as i64, round(dy) as i64, win));
        }
    }
    best.max(0.0).min(1.0)
}
```

```rust
// crates/comp/src/metrics.rs:36-81 — clampi and blur_gray (clamped edges)
fn clampi(v: i64, lo: i64, hi: i64) -> usize {
    v.max(lo).min(hi) as usize
}

pub fn blur_gray(gray: &Gray, r: i64) -> Gray {
    if r <= 0 {
        return gray.clone();
    }
    let width = gray.width as i64;
    let height = gray.height as i64;
    let data = &gray.data;
    let mut tmp = vec![0f32; data.len()];
    let mut out = vec![0f32; data.len()];
    let win = (2 * r + 1) as f64;
    for y in 0..height {
        let row = (y * width) as usize;
        let mut acc = 0f64;
        for x in -r..=r {
            acc += data[row + clampi(x, 0, width - 1)] as f64;
        }
        for x in 0..width {
            tmp[row + x as usize] = (acc / win) as f32;
            let out_x = x - r;
            let in_x = x + r + 1;
            acc += data[row + clampi(in_x, 0, width - 1)] as f64
                - data[row + clampi(out_x, 0, width - 1)] as f64;
        }
    }
    for x in 0..width {
        let xu = x as usize;
        let mut acc = 0f64;
        for y in -r..=r {
            acc += tmp[clampi(y, 0, height - 1) * width as usize + xu] as f64;
        }
        for y in 0..height {
            out[y as usize * width as usize + xu] = (acc / win) as f32;
            let out_y = y - r;
            let in_y = y + r + 1;
            acc += tmp[clampi(in_y, 0, height - 1) * width as usize + xu] as f64
                - tmp[clampi(out_y, 0, height - 1) * width as usize + xu] as f64;
        }
    }
    Gray { width: gray.width, height: gray.height, data: out }
}
```

```rust
// crates/comp/src/metrics.rs:133-154 — ssim_shifted (overlap crop, no padding)
pub fn ssim_shifted(a: &Gray, b: &Gray, dx: i64, dy: i64, win: usize) -> f64 {
    let w = a.width as i64 - dx.abs();
    let h = a.height as i64 - dy.abs();
    if w < win as i64 || h < win as i64 {
        return 0.0;
    }
    let (w, h) = (w as usize, h as usize);
    let mut sa = Gray { width: w, height: h, data: vec![0f32; w * h] };
    let mut sb = Gray { width: w, height: h, data: vec![0f32; w * h] };
    let ax = 0i64.max(-dx) as usize;
    let ay = 0i64.max(-dy) as usize;
    let bx = 0i64.max(dx) as usize;
    let by = 0i64.max(dy) as usize;
    for y in 0..h {
        let sao = (y + ay) * a.width + ax;
        let sbo = (y + by) * b.width + bx;
        sa.data[y * w..y * w + w].copy_from_slice(&a.data[sao..sao + w]);
        sb.data[y * w..y * w + w].copy_from_slice(&b.data[sbo..sbo + w]);
    }
    ssim(&sa, &sb, win)
}
```

```rust
// crates/comp/src/metrics.rs:179-200 — rgb_to_lab and delta_e
fn rgb_to_lab(r: f64, g: f64, b: f64) -> [f64; 3] {
    let lin = |c: f64| {
        let c = c / 255.0;
        if c <= 0.04045 {
            c / 12.92
        } else {
            ((c + 0.055) / 1.055).powf(2.4)
        }
    };
    let (rr, gg, bb) = (lin(r), lin(g), lin(b));
    let x = (rr * 0.4124 + gg * 0.3576 + bb * 0.1805) / 0.95047;
    let y = rr * 0.2126 + gg * 0.7152 + bb * 0.0722;
    let z = (rr * 0.0193 + gg * 0.1192 + bb * 0.9505) / 1.08883;
    let f = |t: f64| if t > 0.008856 { t.cbrt() } else { 7.787 * t + 16.0 / 116.0 };
    let (fx, fy, fz) = (f(x), f(y), f(z));
    [116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)]
}

pub fn delta_e(l1: [f64; 3], l2: [f64; 3]) -> f64 {
    ((l1[0] - l2[0]).powi(2) + (l1[1] - l2[1]).powi(2) + (l1[2] - l2[2]).powi(2)).sqrt()
}
```

```rust
// crates/comp/src/metrics.rs:202-228 — color_histogram (4096 bins, 4 bits/channel)
pub fn color_histogram(img: &Image, sample_step: usize) -> Vec<f32> {
    let mut bins = vec![0f32; 4096];
    let mut n = 0f64;
    let mut y = 0;
    while y < img.height {
        let mut x = 0;
        while x < img.width {
            let p = (y * img.width + x) * 4;
            if img.data[p + 3] >= 16 {
                let key = (((img.data[p] >> 4) as usize) << 8)
                    | (((img.data[p + 1] >> 4) as usize) << 4)
                    | (img.data[p + 2] >> 4) as usize;
                bins[key] = (bins[key] as f64 + 1.0) as f32;
                n += 1.0;
            }
            x += sample_step;
        }
        y += sample_step;
    }
    if n != 0.0 {
        for b in bins.iter_mut() {
            *b = (*b as f64 / n) as f32;
        }
    }
    bins
}
```

```rust
// crates/comp/src/metrics.rs:239-310 — DominantColor, Cluster, dominant_colors
#[derive(Clone)]
pub struct DominantColor {
    pub hex: String,
    pub coverage: f64,
    pub lab: [f64; 3],
}

struct Cluster {
    rgb: [f64; 3],
    lab: [f64; 3],
    w: f64,
}

pub fn dominant_colors(img: &Image, k: usize, sample_step: usize) -> Vec<DominantColor> {
    let hist = color_histogram(img, sample_step);
    let mut entries: Vec<(usize, f64)> = Vec::new();
    for (i, &v) in hist.iter().enumerate() {
        if (v as f64) > 0.0005 {
            entries.push((i, v as f64));
        }
    }
    // stable descending sort by weight
    entries.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());
    let mut clusters: Vec<Cluster> = Vec::new();
    for (key, ew) in entries {
        let r = ((key >> 8) & 15) as f64 * 16.0 + 8.0;
        let g = ((key >> 4) & 15) as f64 * 16.0 + 8.0;
        let b = (key & 15) as f64 * 16.0 + 8.0;
        let lab = rgb_to_lab(r, g, b);
        let mut best_i: Option<usize> = None;
        let mut best_d = f64::INFINITY;
        for (ci, c) in clusters.iter().enumerate() {
            let d = delta_e(c.lab, lab);
            if d < best_d {
                best_d = d;
                best_i = Some(ci);
            }
        }
        if let (Some(ci), true) = (best_i, best_d < 14.0) {
            let c = &mut clusters[ci];
            let tw = c.w + ew;
            c.rgb = [
                (c.rgb[0] * c.w + r * ew) / tw,
                (c.rgb[1] * c.w + g * ew) / tw,
                (c.rgb[2] * c.w + b * ew) / tw,
            ];
            c.lab = rgb_to_lab(c.rgb[0], c.rgb[1], c.rgb[2]);
            c.w = tw;
        } else {
            clusters.push(Cluster { rgb: [r, g, b], lab, w: ew });
        }
    }
    clusters.sort_by(|a, b| b.w.partial_cmp(&a.w).unwrap());
    let top: Vec<&Cluster> = clusters.iter().take(k).collect();
    let covered = {
        let s: f64 = top.iter().map(|c| c.w).sum();
        if s == 0.0 { 1.0 } else { s }
    };
    top.into_iter()
        .map(|c| DominantColor {
            hex: to_hex(c.rgb),
            coverage: round_fixed(c.w / covered, 4),
            lab: c.lab,
        })
        .collect()
}
```

```rust
// crates/comp/src/metrics.rs:348-382 — DetailGrid and detail_grid (pixel-to-cell mapping)
pub struct DetailGrid {
    pub cols: usize,
    pub rows: usize,
    pub cells: Vec<f32>,
}

pub fn detail_grid(img: &Image, cols: usize, rows: usize, work_width: usize) -> DetailGrid {
    let ww = work_width as f64;
    let h = (rows as f64).max(round((img.height as f64 / img.width as f64) * ww));
    let g = to_gray(&resize(img, ww, h));
    let mut grid = vec![0f32; cols * rows];
    let mut counts = vec![0f32; cols * rows];
    let gw = g.width;
    for y in 1..g.height - 1 {
        let cy = (rows - 1).min(((y as f64 / g.height as f64) * rows as f64).floor() as usize);
        for x in 1..g.width - 1 {
            let cx = (cols - 1).min(((x as f64 / g.width as f64) * cols as f64).floor() as usize);
            let i = y * gw + x;
            let gx = (g.data[i + 1] as f64 - g.data[i - 1] as f64).abs();
            let gy = (g.data[i + gw] as f64 - g.data[i - gw] as f64).abs();
            let idx = cy * cols + cx;
            grid[idx] = (grid[idx] as f64 + (gx + gy)) as f32;
            counts[idx] = (counts[idx] as f64 + 1.0) as f32;
        }
    }
    for i in 0..grid.len() {
        grid[i] = if counts[i] != 0.0 {
            (grid[i] as f64 / counts[i] as f64) as f32
        } else {
            0.0
        };
    }
    DetailGrid { cols, rows, cells: grid }
}
```

```rust
// crates/comp/src/metrics.rs:391-415 — detail_score (ca read once)
pub fn detail_score(img_a: &Image, img_b: &Image, cols: usize, rows: usize) -> DetailScore {
    let a = detail_grid(img_a, cols, rows, 512);
    let b = detail_grid(img_b, cols, rows, 512);
    let floor = 1.5f64;
    let (mut s, mut w, mut added, mut added_w) = (0f64, 0f64, 0f64, 0f64);
    for i in 0..a.cells.len() {
        let ca = a.cells[i] as f64;
        let cb = b.cells[i] as f64;
        if ca > floor {
            s += (cb / ca).min(ca / cb) * ca;
            w += ca;
        }
        if cb > ca * 1.8 && cb > floor * 2.0 {
            added += 1.0;
        }
        added_w += 1.0;
    }
    let added_fraction = if added_w != 0.0 { added / added_w } else { 0.0 };
    let raw = if w != 0.0 { s / w } else { 1.0 };
    DetailScore {
        score: 0f64.max(raw - 0.5 * added_fraction),
        raw_score: raw,
        added_fraction,
    }
}
```

```rust
// crates/comp/src/metrics.rs:313-344 — palette_match and color_score
pub fn palette_match(comp: &[DominantColor], build: &[DominantColor]) -> f64 {
    if comp.is_empty() {
        return 1.0;
    }
    let (mut s, mut wsum) = (0f64, 0f64);
    for c in comp {
        let mut best = f64::INFINITY;
        for b in build {
            best = best.min(delta_e(c.lab, b.lab));
        }
        s += c.coverage * 0f64.max(1.0 - best / 25.0);
        wsum += c.coverage;
    }
    if wsum != 0.0 {
        s / wsum
    } else {
        1.0
    }
}

pub fn color_score(img_a: &Image, img_b: &Image) -> ColorScore {
    let inter = histogram_intersection(&color_histogram(img_a, 2), &color_histogram(img_b, 2));
    let pm = palette_match(&dominant_colors(img_a, 6, 3), &dominant_colors(img_b, 6, 3));
    ColorScore { score: 0.35 * inter + 0.65 * pm, intersection: inter, palette_match: pm }
}
```

```rust
// crates/comp/src/metrics.rs:419-436 — diff_map (RGB distance, 384-wide)
pub fn diff_map(img_a: &Image, img_b: &Image, work_width: usize) -> Gray {
    let ww = work_width as f64;
    let h = 8f64.max(round((img_a.height as f64 / img_a.width as f64) * ww));
    let a = resize(img_a, ww, h);
    let b = resize(img_b, ww, h);
    let hh = h as usize;
    let mut out = vec![0f32; work_width * hh];
    let mut p = 0usize;
    for o in out.iter_mut() {
        let dr = a.data[p] as f64 - b.data[p] as f64;
        let dg = a.data[p + 1] as f64 - b.data[p + 1] as f64;
        let db = a.data[p + 2] as f64 - b.data[p + 2] as f64;
        *o = (1f64.min((dr * dr + dg * dg + db * db).sqrt() / 200.0)) as f32;
        p += 4;
    }
    blur_gray(&Gray { width: work_width, height: hh, data: out }, 1)
}
```

```rust
// crates/comp/src/metrics.rs:447-490 — horizontal_bands (y / height, chain merge)
#[derive(Clone)]
pub struct Band {
    pub y: f64,
    pub strength: f64,
}

pub fn horizontal_bands(img: &Image, work_width: usize, min_gap: f64) -> Vec<Band> {
    let ww = work_width as f64;
    let h = 16f64.max(round((img.height as f64 / img.width as f64) * ww));
    let s = resize(img, ww, h);
    let hh = h as usize;
    let mut row_mean = vec![0f32; hh * 3];
    for y in 0..hh {
        let (mut r, mut g, mut b) = (0f64, 0f64, 0f64);
        for x in 0..work_width {
            let p = (y * work_width + x) * 4;
            r += s.data[p] as f64;
            g += s.data[p + 1] as f64;
            b += s.data[p + 2] as f64;
        }
        row_mean[y * 3] = (r / ww) as f32;
        row_mean[y * 3 + 1] = (g / ww) as f32;
        row_mean[y * 3 + 2] = (b / ww) as f32;
    }
    let mut edges: Vec<Band> = Vec::new();
    for y in 1..hh {
        let dr = row_mean[y * 3] as f64 - row_mean[(y - 1) * 3] as f64;
        let dg = row_mean[y * 3 + 1] as f64 - row_mean[(y - 1) * 3 + 1] as f64;
        let db = row_mean[y * 3 + 2] as f64 - row_mean[(y - 1) * 3 + 2] as f64;
        let d = (dr * dr + dg * dg + db * db).sqrt();
        if d > 18.0 {
            edges.push(Band { y: y as f64 / h, strength: 1f64.min(d / 120.0) });
        }
    }
    let mut merged: Vec<Band> = Vec::new();
    for e in edges {
        if let Some(last) = merged.last_mut() {
            if e.y - last.y < min_gap {
                if e.strength > last.strength {
                    last.y = e.y;
                    last.strength = e.strength;
                }
                continue;
            }
        }
        merged.push(e);
    }
    merged
}
```

```rust
// crates/comp/src/metrics.rs:492-513 — band_score (many-to-one tolerance match)
pub fn band_score(a: &[Band], b: &[Band], tol: f64) -> f64 {
    if a.is_empty() && b.is_empty() {
        return 1.0;
    }
    let matched = |from: &[Band], to: &[Band]| -> usize {
        from.iter()
            .filter(|x| to.iter().any(|y| (x.y - y.y).abs() <= tol))
            .count()
    };
    let recall = if !a.is_empty() {
        matched(a, b) as f64 / a.len() as f64
    } else {
        1.0
    };
    let precision = if !b.is_empty() {
        matched(b, a) as f64 / b.len() as f64
    } else {
        1.0
    };
    0.6 * recall + 0.4 * precision
}
```

### Portable algorithm

1. Number semantics: `round(x) = floor(x + 0.5)`, so an exact half tie goes
   toward positive infinity. `round_fixed(v, n)` uses the exact decimal
   expansion, keeps `n` digits, and adds 1 to the retained magnitude when the
   first dropped digit is at least 5. An 8-bit store (`u8w`) truncates toward
   zero, then wraps modulo 256.
2. Resize: `dst = max(1, round(target))` in each axis. A target equal to the
   source size returns a clone. Set `sx = src_w / dst_w` and
   `sy = src_h / dst_h`. Area-average only when `sx >= 1` AND `sy >= 1`.
   Otherwise use bilinear sampling with
   `fx = min(src_w - 1, (x + 0.5) * sx - 0.5)`. Store each channel with
   `u8w`. The full contract is in `images/raster.md`.
3. Gray: composite over white, then apply the Rec. 709 luma
   `0.2126 * r + 0.7152 * g + 0.0722 * b`, stored as a 32-bit float.
4. Structure: fix `ww = 256`. Use the first image's aspect ratio for both:
   `h = max(8, round((imgA.height / imgA.width) * ww))`. Resize both images to
   the same `ww` by `h` grid. Blur radius 2 with clamped (replicated) edges and
   a full `2r + 1` window. Use `win = clamp(floor(min(ww, h) / 8), 2, 8)`.
   Score the base SSIM, then retry the shift grid
   `[-m, -m/2, 0, m/2, m]` with `m = max(2, round(ww * 0.04))`, and keep the
   best score clamped to 0..1. Each shifted score crops the overlap with no
   padding and recomputes the windows over that overlap.
5. Color: build the 4096-bin histogram at `sample_step = 2` for the
   intersection. Build the palette at `k = 6` and `sample_step = 3` for the
   match. To cluster: convert each bin center to CIELAB with the custom matrix,
   `f(t)`, and `deltaE`. Visit the kept bins in descending weight order. Join a
   cluster when `deltaE < 14.0`; otherwise start a cluster. Update the cluster
   mean by weight, then recompute its CIELAB. Keep the top `k` by weight.
   Score `0.35 * intersection + 0.65 * palette_match`.
6. Detail: resize to 512 wide and
   `h = max(rows, round((img.height / img.width) * 512))` for each image, then
   convert to gray. For each interior pixel, add
   `|g(x+1,y)-g(x-1,y)| + |g(x,y+1)-g(x,y-1)|` to the cell at
   `cy = min(rows-1, floor(y/height*rows))` and
   `cx = min(cols-1, floor(x/width*cols))`. Divide each cell sum by its pixel
   count. An empty cell is 0.0.
7. Diff map: fix `ww = 384`. Use the first image's aspect ratio for both:
   `h = max(8, round((imgA.height / imgA.width) * ww))`. Resize both images to
   the same `ww` by `h` grid. In RGB, compute
   `d = sqrt((dr)^2 + (dg)^2 + (db)^2)`. Store `min(1, d / 200)` as a 32-bit
   float, then blur radius 1. A different aspect ratio for image B does not
   raise an error. Image B is stretched to image A's ratio.
8. Bands: for each image, use its own aspect ratio:
   `h = max(16, round((img.height / img.width) * 128))`. Compute the red,
   green, and blue row means. An edge exists when the RGB change from the row
   above is above 18.0. Set `e.y = y / h` (not `y / (h - 1)`) and
   `e.strength = min(1, d / 120.0)`. Merge in ascending y by comparing only
   with the last retained band: merge when `e.y - last.y < min_gap`; keep the
   stronger band; discard equal or weaker edges. Match bands many-to-one by
   `|y - y'| <= tol`, with no consumption. Score
   `0.6 * recall + 0.4 * precision`. Both empty scores 1.0. One empty side
   scores 0.6 when `a` is empty, and 0.4 when `b` is empty.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/metrics.rs`.
