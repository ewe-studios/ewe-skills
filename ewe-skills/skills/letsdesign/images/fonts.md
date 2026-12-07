# Fonts

`fonts.md` holds the lettering fingerprint, the font index, and the face
ranking. It measures the type in a comp region and ranks candidate faces by
shape distance, without naming a face from memory.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/font_fingerprint.rs`, `crates/comp/src/font_index.rs`,
`crates/comp-verbs/src/font_match.rs`.

## When to use

Use this file when a comp-led build must choose a face for a `text` region.
The `font-match` verb measures and ranks. The spec gate refuses a face that
`font-match` did not write.

Do not use it on a build with no comp. Do not use it to pick a face by name
before measuring. The metric is the only ranking.

## The pipeline

```mermaid
flowchart LR
    A[region crop] --> B[binarize: Otsu threshold]
    B --> C[find text lines]
    C --> D[line metrics: base, cap, x-height]
    D --> E[segment glyphs]
    E --> F[measure features]
    F --> G[fingerprint]
    G --> H[distance to index or rendered candidates]
    H --> I[rank and choose]
```

## Binarize

1. Convert the crop to gray. The conversion is in [metrics.md](metrics.md),
   section Gray. Let `a = alpha / 255`. For each channel `c`, composite over
   white first: `c' = c * a + 255 * (1 - a)`. Then apply the Rec. 709 luma:
   `gray = 0.2126 * r' + 0.7152 * g' + 0.0722 * b'`. Store the result as a
   32-bit float. The alpha channel does not enter the sum after the
   composite.
2. Build a 256-bin histogram. Each gray value rounds to the nearest bin, then
   clamps to 0 through 255.
3. Find the Otsu threshold: choose the bin that maximizes
   `w_b * w_f * (mean_b - mean_f)^2`. The default is `128` when no bin wins.
4. Count pixels below the threshold. When that count is 0, add 1 to the
   threshold and count again.
5. Decide ink polarity: ink is dark when the dark count is at most half the
   pixel count. `ink_is_dark = dark_count <= pixel_count / 2`.
6. Build the ink mask. For dark ink, a pixel is ink when `gray < threshold`.
   For light ink, a pixel is ink when `gray >= threshold`.
7. Compute `ink_level`, the mean gray of ink pixels. The fallback is 0 for dark
   ink and 255 for light ink. Compute `ground_level`, the mean gray of ground
   pixels. The fallback is 255 for dark ink and 0 for light ink.
8. Set `den = ground_level - ink_level`. When `den` is 0, use `1`.
9. Store per-pixel coverage as a 32-bit float:
   `coverage = clamp((ground_level - gray) / den, 0, 1)`.

Verified against: `crates/comp/src/metrics.rs:21-34`,
`crates/comp/tests/parity.rs::metrics_score_parity` (the
`gray.comp_toGray` CRC in `crates/comp/tests/golden/parity.json`), and
[metrics.md](metrics.md) section Gray.

## Lines and line metrics

`find_lines` runs these steps:

1. Count the ink in every column. A column is usable when its ink count is
   below `0.85 * height`. When no column is usable, return no lines.
2. Sum the per-row ink over the usable columns only. Set the row floor to
   `max(1, width * 0.004)`.
3. A run starts on a row whose ink is above the floor. The run extends while
   the current row is above the floor, OR the next row is above the floor. This
   merge crosses one low row. Keep a run only when its height is at least 4.
4. For each run, take `peak = max row ink`. Set `valley = peak * 0.15`. A
   valley is a continuous set of rows below `valley`. Split at a valley when
   the valley is at least 3 rows AND the piece before it is at least 4 rows.
   The tail after the last split is kept when it is at least 4 rows.
5. Sum each piece's row ink into `mass`. Let `mass_max` be the largest mass.
   A piece is real when `mass >= mass_max * 0.05`.
6. When there are at least 3 real pieces, take the median real height. For an
   even count, this median is the upper middle height, `hs[hs.len() / 2]`; it
   does not average the two middle values. A piece taller than
   `3 * median_height` is tall. Tall pieces are dropped.
7. Let `max_mass` be the largest mass among non-tall pieces. A non-tall piece
   with `mass >= max_mass * 0.3` survives. A weaker piece merges into the next
   piece when the next piece is in the same run, its mass is at least
   `max_mass * 0.3`, and this piece's height is at most `0.5 * next height`.
   The merge sets `next.y0 = this.y0`.

`line_metrics` runs these steps:

1. For each column, find the first and last ink row in the line. Adjust the top
   up by the coverage of the pixel above, and the bottom down by the coverage
   of the pixel below. A line with fewer than 8 columns fails.
2. Set `rough_h` to the 90th percentile of the column heights. Set
   `tol = max(1, round(rough_h * 0.04))`.
3. Set `base_f` to the mode of the bottom edges, using `tol`. Round it to get
   `base`.
4. Keep heights `base_f - top` for columns whose bottom is at most
   `base_f + tol * 1.5` and whose height is above 0. Fewer than 8 heights
   fails.
5. Set `h_max = 99.5th percentile` of the heights. The top cluster is every
   height `>= 0.94 * h_max`. Set `cap` (also called `R`) to the median of that
   cluster. A cap below 4 pixels fails.
6. Low heights are in the range `0.3 * cap` through `0.86 * cap`. The x-height
   exists when there are at least `max(6, 12 percent of all heights)` low
   heights AND the modal count of the low heights is at least
   `max(4, 25 percent of the low heights)`. Then `xh` is that mode.
7. Descender columns have `bottom > base_f + tol * 1.5` AND
   `top < base_f - 0.3 * cap`. When at least 4 such columns exist,
   `desc_ratio` is the 90th percentile of `(bottom - base_f) / cap`.

Verified against: `crates/comp/src/font_fingerprint.rs:386-390` (the
tall-piece median uses the upper middle) and
`crates/comp/src/font_fingerprint.rs:119-127` (the feature `med` helper
averages the two middle values). No unit test names this even-count rule.

### The mode helper

`mode_of(vals, tol) -> Mode` is custom. It finds the densest cluster of values
within a tolerance, not the most repeated exact value. It returns
`Mode { v, n }`, where `v` is the mode value and `n` is the count of the
window.

1. Copy the values and sort them in ascending order.
2. For each index `i`, move the left index `j` forward while
   `s[i] - s[j] > tol`. The range `s[j]` through `s[i]` is the window. Its
   width is at most `tol`.
3. The window count is `c = i - j + 1`. The window value is the midpoint of
   its ends, `(s[i] + s[j]) / 2`.
4. Keep the window with the largest count. The test is strict (`c > best_c`).
   The earliest window in the scan wins a tie.
5. An empty input returns `v = not a number (NaN)` and `n = -1`.

The source is `crates/comp/src/font_fingerprint.rs:152-169`.

## Segmentation

Set the band top to `max(line.y0, round(base - xh))`. When `xh` is absent, use
`0.6 * cap` in place of `xh`. The band runs from that top to `base`, end
exclusive. Count the ink in each column inside the band. A glyph run is a set
of adjacent columns whose band count is at least 1. Runs stay inside the line's
`x_l` through `x_r` range, and `x_r` is exclusive.

For each run, the conventions are:

- `x0` is the first run column and `x1` is one past the last run column.
  `w = x1 - x0`.
- `top` is the first row of the full line, `ln.y0` through `ln.y1`, that holds
  any ink in the run columns.
- `bot` is one past the last such row. Thus the bottom is exclusive, and
  `h = bot - top`.
- `area` is the sum of the coverage values over the full line rows and the run
  columns. It is not limited to the band or to the `top` through `bot` rows,
  so antialiasing above and below the glyph counts.

`measure` keeps a glyph as big when its width is at least `0.12 * cap` and
`base - top` is at least `0.3 * cap`. The glyph count is the number of big
glyphs.

Verified against: `crates/comp/tests/parity.rs::fingerprint_parity` (the
`glyphs` count and every segment-derived feature for the five fixtures) and
`crates/comp/tests/golden/parity.json`.

## The feature vector

The fingerprint emits 36 features in this fixed order:

```text
advance, advTall, advX, advCV, gap, xRatio, descRatio, stemW, contrast,
serif, roundFrac, densTall, densX, runDensity,
vprof0..vprof9, hrun25, hrun50, hrun75, hrun90,
vrun25, vrun50, vrun75, vrun90, colq25, colq75, wq25, wq75
```

| Feature | Meaning |
|---|---|
| `advance` | Median glyph advance over the cap height, all base glyphs. |
| `advTall` | Median advance of full-cap glyphs only. |
| `advX` | Median advance of x-height glyphs. |
| `advCV` | Coefficient of variation of the advance. |
| `gap` | Median gap between glyphs over the cap height. |
| `xRatio` | Median x-height over cap. |
| `descRatio` | Median descender ratio. |
| `stemW` | Median stem width over the cap height. |
| `contrast` | Stem width divided by thin width. |
| `serif` | Median foot width over mid-stem width, when at least 3 serifs exist. |
| `roundFrac` | Share of glyphs whose width is above 0.9 of their height. |
| `densTall` | Median ink density of cap glyphs. |
| `densX` | Median ink density of x-height glyphs. |
| `runDensity` | Horizontal ink runs per row, normalized. |
| `vprof0..9` | Vertical ink profile, 10 bins, normalized to a sum of 1. |
| `hrun25/50/75/90` | Percentiles of horizontal run lengths over the cap height. |
| `vrun25/50/75/90` | Percentiles of vertical run lengths over the cap height. |
| `colq25/colq75` | Column height percentiles over the cap height. |
| `wq25/wq75` | Glyph width percentiles over the cap height. |

Constants: `VBINS = 10`, the percentile set `HQ = [0.25, 0.5, 0.75, 0.9]`, and
`Z_CLIP = 3.0`. The `round` helper is the JavaScript `Math.round` rule: round
one half toward positive infinity.

### Feature definitions

All lengths divide by `cap`. A glyph is "on base" when
`|bottom - base| <= 1.5 * tol`. A glyph is "cap" when `base - top >= 0.88 *
cap`. A glyph is "x-height" when `xh` exists and
`|base - top - xh| <= max(1.5 * tol, 0.05 * cap)`.

| Feature | Exact rule |
|---|---|
| `advance` | Median of `width / cap` over all on-base glyphs. |
| `advTall` | Median of `width / cap` over cap glyphs. |
| `advX` | Median of `width / cap` over x-height glyphs. |
| `advCV` | Coefficient of variation of the advance. When there are more than 3 on-base glyphs: take the population standard deviation of the per-glyph advance samples around the median `advance`. Divide the result by the same median. `advance` is a median. The deviation divides by the glyph count, not `n - 1`. The divisor is the median, not the mean. |
| `gap` | Median of the gap between adjacent big glyphs over `cap`. A gap counts only when `0 <= gap < 0.6 * cap`. With no gap, the value is `0`. |
| `xRatio` | Median of `xh / cap` per line. When at least 2 lines exist and at most half of them have an x-height, every `xh` is cleared first. |
| `descRatio` | Median of the per-line `desc_ratio`. |
| `stemW` | Median of horizontal ink run lengths below `0.5 * cap`. Let `x_top = base - xh`, or `base - 0.55 * cap` when `xh` is absent. Runs are measured on rows from `round(x_top + 0.2 * (base - x_top))` to `round(base - 0.2 * (base - x_top))`. |
| `contrast` | `stemW / thinW`. `thinW` is the median of vertical ink runs below `0.35 * cap`. |
| `serif` | Median of `foot_width / mid_width`, at column centres. A sample needs `mid_width > 0`, `mid_width < 0.5 * cap`, and `0.7 <= high_width / mid_width <= 1.3`. At least 3 samples are required. |
| `roundFrac` | Mean of `width / (base - top) > 0.9` over on-base glyphs. The flag is 1 or 0. |
| `densTall` | Median of `ink_area / (width * height)` over cap glyphs. |
| `densX` | Median of `ink_area / (width * height)` over x-height glyphs. |
| `runDensity` | Median per line of `(ink runs per row) / (row width / cap)`, over the middle band of the x-height. |
| `vprof0..vprof9` | Vertical ink profile. For each line row, `u = (base - y - 0.5) / cap`. The bin is `floor((u + 0.35) / 1.4 * 10)`. A bin outside 0 through 9 is skipped. Add the row's ink count over the line x-range. Normalize by the total, or by 1 when the total is 0. |
| `hrun25/50/75/90` | Percentiles of horizontal ink run lengths over `cap`. Runs are measured from `max(line.y0, round(base - cap))` to `base`. Each length adds the coverage of one pixel on each side (a 1-pixel halo). |
| `vrun25/50/75/90` | The same percentiles for vertical runs, over each column from `line.y0` to `line.y1`, with the same 1-pixel coverage halo. |
| `colq25/colq75` | 25th and 75th percentiles of `column_height / cap`, using the kept column heights. |
| `wq25/wq75` | 25th and 75th percentiles of `glyph_width / cap` over on-base glyphs. |

### Sampling bands for `serif`, `contrast`, and `runDensity`

These three features sample three bands on the line. The value `x_top` is
`base - xh`. When `xh` is absent, `x_top = base - 0.55 * cap`. All lengths
divide by `cap`. The run helpers `h_len` and `v_len` add the coverage of one
pixel on each side of a run. This 1-pixel halo is part of every run length.

`serif` uses three rows: `y_mid = round(base - 0.4 * cap)`,
`y_hi = round(base - 0.18 * cap)`, and
`y_foot = base - max(1, round(0.04 * cap))`. The scan is:

1. Start at each column `x` from `x_l` to `x_r - 1`.
2. Start at row `base - 1`. If that pixel is not ink, go to the next column.
3. Walk up while `yy > ln.y0` and the pixel above is ink. The stop row is
   `yy`. If `yy > y_mid`, skip the column, because its stem does not reach the
   middle row.
4. Set `x0 = x`. Move `x` forward while `x < x_r`, the pixel at `base - 1` is
   ink, and the pixel at `y_mid` is ink. The centre column is
   `xc = round((x0 + x - 1) / 2)`.
5. Read `w_mid` at `y_mid`, `w_hi` at `y_hi`, and `w_foot` at `y_foot` on
   column `xc`.
6. Keep a sample when `w_mid > 0`, `w_mid < 0.5 * cap`, and
   `0.7 <= w_hi / w_mid <= 1.3`. The sample value is `w_foot / w_mid`.
7. The feature is the median of the samples. It needs at least 3 samples,
   else it is missing.

`contrast` uses two bands:

- The `stemW` band runs from
  `band_top = round(x_top + 0.2 * (base - x_top))` to
  `band_bot = round(base - 0.2 * (base - x_top))`, end exclusive. For each
  row, each horizontal ink run shorter than `0.5 * cap` is a stem sample
  `l / cap`. `stemW` is the median of the stem samples.
- The `thinW` band runs over every column in `x_l..x_r`, over every vertical
  ink run in the line rows. A run shorter than `0.35 * cap` is a thin sample
  `l / cap`. `thinW` is the median of the thin samples.
- `contrast = stemW / thinW` when both are present and not 0. Else it is
  missing.

`runDensity` uses the same rows as the `stemW` band, `band_top` to
`band_bot`, end exclusive. For each row, count the horizontal ink runs as
`run_count` and add 1 to `run_rows`. The per-line value is:

```text
(run_count / run_rows) / ((x_r - x_l) / cap)
```

The feature is the median of the per-line values.

A percentile uses the sorted list index `floor(p * n)`, capped at `n - 1`.
The `med` helper averages the two middle values for an even count. The one
exception is the tall-piece median in `find_lines`: it uses the upper middle
value, `hs[hs.len() / 2]`, as stated in "Lines and line metrics".

Verified against: `crates/comp/src/font_fingerprint.rs:824-830` and `:851-860`
(the standard deviation is measured around the median `advance`, and the
`advCV` divisor is that same median). `crates/comp/tests/parity.rs::fingerprint_parity`
checks `advCV` in `crates/comp/tests/golden/parity.json` (for example,
`0.1558` for `text_s6`).

## Fingerprint

```text
fingerprint(img, { min_cap=24.0, min_glyphs=3, isolate=true }) -> Fingerprint
```

1. Binarize and find lines.
2. When `isolate` is set and more than one line exists, keep the dominant line
   cluster and mask out the rest. Cluster lines by cap height, from the largest
   cap down. A line joins a cluster when
   `|cap - cluster.cap| <= cluster.cap * 0.28`. Rank clusters by: multi-line
   (at least 3 lines) first, then mass descending, then cap descending. Keep
   the first cluster. Each kept line supplies its own `base` and `cap` from its
   `line_metrics`. For that line the band is `round(base - 0.75 * cap)` through
   `base`, end exclusive. A column qualifies when the band holds at least one
   ink pixel AND the column's longest vertical ink run over the line rows
   `ln.y0` through `ln.y1` is at least `0.5 * cap`. The x-range unions the
   qualifying columns of every kept line: `x0` is the smallest qualifying
   column and `x1` is one past the largest. When no column qualifies, there is
   no x-range and the isolation is skipped. Pad the x-range by
   `round(0.5 * cap_max)` and clamp it to the image: `x0` saturates at 0, and
   `x1` becomes `min(image_width, x1 + pad)`. Apply the isolation when it drops
   at least one line, or when the kept x-range is under 90 percent of the image
   width.

   Verified against: `crates/comp/tests/parity.rs::fingerprint_parity`
   (`text_multi` in `crates/comp/tests/golden/parity.json` has
   `isolatedFrom: 1`). The per-line `base` and `cap` source and the union rule
   come from `crates/comp/src/font_fingerprint.rs:947-999`; no test isolates
   that sub-step.
3. Measure. A result with fewer than `min_glyphs` glyphs is no lettering.
4. When the cap height is below `min_cap` but at least 4 pixels, upscale by
   `min(4, ceil(min_cap / cap))` and re-measure. Repeat binarize, line finding,
   and isolation at the new scale. The upscale calls
   `resize(img, width * scale, height * scale)` from [raster.md](raster.md).
   Both target axes grow, so the resampler is bilinear; the shrink path does
   not run. The target size rounds with `Math.round` and clamps to at least 1.
   For output pixel `(x, y)`, `sx = src_w / dst_w` and `sy = src_h / dst_h`;
   `fx = min(src_w - 1, (x + 0.5) * sx - 0.5)` and
   `fy = min(src_h - 1, (y + 0.5) * sy - 0.5)`; `x0 = max(0, floor(fx))`,
   `x1 = min(src_w - 1, x0 + 1)`, and `y0` and `y1` likewise;
   `wx = fx - x0` and `wy = fy - y0`. For each channel, including alpha,
   `v = (p00*(1-wx) + p10*wx)*(1-wy) + (p01*(1-wx) + p11*wx)*wy`.
   Coordinates outside the image clamp to the nearest edge pixel. Each channel
   stores with `u8w`: truncate toward zero, then wrap modulo 256. It does not
   round and it does not saturate. When the re-measure fails, keep the first
   measurement and set the scale back to 1. The reported cap height is
   `round(mean_cap / scale, 1)`. `mean_cap` is `cap_sum / cap_n`: the
   arithmetic mean of the `cap` of every measured line in the final
   measurement, where a line's `cap`
   is the median of its top cluster from `line_metrics` (the value also called
   `R`). `cap_n` counts only lines that pass `line_metrics`. A measurement with
   no measured line is no lettering, so `cap_n` is never 0.

   `upsampled` is true exactly when the final `scale > 1.0`. A failed
   re-measure sets `scale = 1.0`, so `upsampled` is false. A cap below 4
   pixels never enters the upscale path, so `upsampled` is false. The flag
   describes this run only.

   Verified against: `crates/comp/tests/parity.rs::fingerprint_parity` (the
   `capHeightPx` value for each fixture in
   `crates/comp/tests/golden/parity.json`) and
   `crates/comp/src/font_fingerprint.rs:631-646, 880-882`.

   Verified against: `crates/comp/src/raster.rs:71-132`,
   `crates/comp/src/font_fingerprint.rs:1080-1115`, and
   `crates/comp/tests/parity.rs::fingerprint_parity` (it checks `upsampled`;
   all four non-null fingerprints in `crates/comp/tests/golden/parity.json`
   have `upsampled: false`, so no fixture enters the upscale path).

### The isolation mask

`mask_outside` makes a new image of the same size. The mask value is 0 for a
masked pixel. A kept pixel holds its original ink value.

It keeps the ink and the coverage of a pixel only when both conditions hold:

- The pixel row is inside a kept line: `ln.y0 <= y < ln.y1`.
- The pixel column is inside the kept x-range: `x0 <= x < x1`.

Every other pixel gets ink 0 and coverage 0. Thus the masked pixels are all
pixels outside the kept line rows and all pixels outside the kept x-range.

The isolation runs only when at least one line is dropped, or when the kept
x-range is under 90 percent of the image width:
`(x1 - x0) < bin.w * 0.9`. The drop count is
`ms.len() - keep_idxs.len()`.

`isolatedFrom` is the drop count. It is 0 when isolation does not run. After
an upscale, it is the larger of the first and second drop counts.

`allCaps` is `all_caps_lines * 2 > cap_n`. `cap_n` is the number of measured
lines. `all_caps_lines` is the number of those lines with no x-height. Before
the count, when at least 2 lines exist and at most half of them have an
x-height, the measure clears every x-height. Thus those lines all count as
all-caps lines.

The result records:

```json
{
  "lines": 2,
  "glyphs": 34,
  "capHeightPx": 41.6,
  "inkIsDark": true,
  "upsampled": false,
  "allCaps": true,
  "isolatedFrom": 0,
  "weight": 0.42,
  "feats": { "advance": 0.63, "advTall": 0.63, "...": "..." }
}
```

`weight` is the median ink density (`densTall` when it exists, else `densX`),
rounded to 4 decimals. When both `densTall` and `densX` are absent, `weight`
is `null`. It is not `0`, and it is not omitted. Feature values round to 4
decimals. The compact form serializes only these 16 keys: `lines`, `glyphs`,
`capHeightPx`, `inkIsDark`, `allCaps`, `advance`, `advTall`, `advX`, `gap`,
`xRatio`, `stemW`, `contrast`, `serif`, `densTall`, `densX`, `weight`.

### Absent feature values

The full fingerprint keeps all 36 feature names in fingerprint order. When it
is written as the `feats` object, an absent feature value is `null`. The key is
not omitted, and the value is not `0`. A `null` means the value is missing, not
that the measure read zero. Most features are `null` when they have no samples.
Two groups are not: `gap` writes `0` when there is no gap, and `vprof0`
through `vprof9` write `0` in a bin that holds no ink. Those zeros are measured
values, not missing markers.

The compact JSON keeps all 16 keys. An absent feature value in the compact JSON
is also `null`. The token `___` belongs only to a packed font-index string. It
is never used in `feats` or in the compact JSON.

Verified against: `crates/comp/src/font_fingerprint.rs:23-44` (`FEATURES`),
`:54-69` (`FeatureVec`, where `None` is the JavaScript `null` or missing
value), `:1101-1119` (the `weight` fallback and the per-feature copy), and
`crates/comp-verbs/src/font_match.rs:310-330` (the compact writer writes
`Value::Null` for an absent feature and for an absent `weight`).
`crates/comp/tests/golden/parity.json` `fingerprint.s6` keeps every one of the
36 feature names and writes `advX`, `descRatio`, and `densX` as `null`.
`tests/oracle/golden/font-match-measure.json` shows `"contrast": null` in the
compact `type.comp`. No oracle golden nests the features under `feats`; the
parity golden records the same 36 names at the top level.

### The `lines` output count

`lines` is the first field of the fingerprint. It is the number of text lines
that the final measurement kept. It is not `cap_n`, the local count of lines
that produced line metrics. It is not always the raw detected line count.

The kept count comes from three steps:

1. `find_lines` detects the text lines.
2. When `isolate` is true and more than one line exists, `isolate_dominant` can
   keep one cluster and drop the rest.
3. When the measured cap height is below `min_cap` and at least 4 pixels, the
   image is enlarged, the lines are detected again, isolation runs again, and
   the fingerprint is measured again.

`cap_n` is a local counter in `measure`. It counts the lines that produced line
metrics, and it is used only for the cap-height average. It is not a field of the
fingerprint, and it is not serialized.

`compact_fp` copies `lines` into the spec as `region.type.comp.lines`. The
measure command prints it as "over N lines". The output contract is
`lines = lines.len()` for the final `lines` vector. When isolation is not
accepted, `lines` is the detected count. When isolation is accepted, `lines` is
`iso.lines.len()`, which counts the measured lines in the kept cluster. The
acceptance test can pass with `dropped == 0` when the kept width is under 90
percent of the binary width, so a zero drop count does not always mean the
detected count was kept.

The Rust `Fingerprint` also carries `isolated_from`, the largest `dropped`
value seen. The compact JSON writer does not serialize `isolated_from`, so the
serialized `type.comp` shows only the kept count.

The oracle golden for the measure command shows a three-line body region. The
printed line reports the same count that the written `type.comp` records:

```text
MEASURE body: capHeight 24px, width wide (advX 11.5417), weight black (densTall 0.9899), tracking 0 over 3 lines, 6 glyphs.
```

Verified against: `crates/comp/src/font_fingerprint.rs:890-1000`,
`:1053-1121`, `:631-646`, `tests/oracle/golden/font-match-measure.json`.

## Distance

The distance has two parts: a gross width and weight gap, then a weighted
z-score over the normalized features.

```text
distance(a, b, z_clip=3.0) -> number
```

### Gross gap

Pick the width measure in order `advX`, `advTall`, `advance`, and the weight
measure in order `densTall`, `densX`, `stemW`. The gap is:

```text
gap = |ln(b / a)|,   when both sides are positive
```

The gross layer adds the scaled term only to the numerator `d`. The denominator
`wsum` receives the constant `1.5` for each present gross gap. The denominator
does not scale with the gap. The width standard is `0.12`, the weight standard
is `0.12`, and the gross weight constant is `1.5`.

`gross_gap` picks the first width key that the comp has, then it reads the same
key from the candidate. It does the same for the weight key. When the candidate
lacks that same key, the gap is `None`. The code does not try the next key. The
comparison is same-key only; it does not compare `advX` with `advTall`. The gap
is `|ln(candidate / comp)|`. When the comp value and the candidate value are not
both positive, the gap is `None`, and that layer adds nothing.

The constant denominator matters. A large gross gap makes the numerator large
while the denominator grows by only `1.5`. The gross term keeps its full
numerator influence. A dramatic width or weight mismatch can therefore raise
the distance even when many fine features match.

The gross keys and the fine keys overlap. `advX`, `densTall`, and `stemW` have a
nonzero fine weight, so each is counted twice when it is the selected gross key:
once by the gross layer and once by the fine layer. `advTall`, `advance`, and
`densX` have a fine weight of 0, so they appear only in the gross layer when
they are selected.

A feature with a missing value on either side is skipped. Every standard
deviation in the table below is positive, so the code never divides by zero for
a listed feature. A key outside the table returns `None` from `stats` and is
skipped.

### Feature z-scores

For each feature with a fitted weight above 0:

```text
z = min(3.0, |a - b| / std)
d += weight * z
wsum += weight
```

The distance is `d / wsum`. No comparable features means infinite distance.

A worked example shows the arithmetic. Suppose the only feature present on both
sides is `advX`, with `10.0` in the comp and `12.0` in the candidate. The gross
width gap is `ln(12 / 10) = 0.18232`. The gross z is
`min(3, 0.18232 / 0.12) = 1.5193`. The gross layer adds
`1.5 * 1.5193 = 2.2789` to `d` and `1.5` to `wsum`. The fine `advX` term is
`|10 - 12| / 0.05144 = 38.88`, clipped to 3, so it adds `1.5 * 3 = 4.5` to `d`
and `1.5` to `wsum`. The distance is `(2.2789 + 4.5) / (1.5 + 1.5) = 2.2596`.
This example is for teaching. The `candidates_s6` distances come from the golden
file.

Verified against: `crates/comp/src/font_fingerprint.rs:17-20`, `:1130-1190`.

### The fitted statistics

The source ships a fitted `(std, weight)` table per feature. Weight 0 features
do not enter the z-score sum. The values are:

| Feature | std | weight | Feature | std | weight |
|---|---|---|---|---|---|
| `advance` | 0.07648 | 0.0 | `vprof5` | 0.01737 | 1.0 |
| `advTall` | 0.25331 | 0.0 | `vprof6` | 0.0336 | 1.0 |
| `advX` | 0.05144 | 1.5 | `vprof7` | 0.03195 | 1.0 |
| `advCV` | 0.0857 | 1.0 | `vprof8` | 0.03271 | 1.0 |
| `gap` | 0.02668 | 1.0 | `vprof9` | 0.02951 | 1.0 |
| `xRatio` | 0.02315 | 1.0 | `hrun25` | 0.01751 | 1.0 |
| `descRatio` | 0.17831 | 1.0 | `hrun50` | 0.02124 | 1.0 |
| `stemW` | 0.01922 | 1.0 | `hrun75` | 0.04503 | 1.0 |
| `contrast` | 0.05969 | 3.0 | `hrun90` | 0.06844 | 1.0 |
| `serif` | 0.31477 | 0.5 | `vrun25` | 0.01895 | 1.0 |
| `roundFrac` | 0.09341 | 1.0 | `vrun50` | 0.02405 | 1.0 |
| `densTall` | 0.05708 | 2.0 | `vrun75` | 0.06199 | 1.0 |
| `densX` | 0.07666 | 0.0 | `vrun90` | 0.09486 | 1.0 |
| `runDensity` | 0.18199 | 1.0 | `colq25` | 0.02906 | 1.0 |
| `vprof0` | 0.01178 | 1.0 | `colq75` | 0.18204 | 1.0 |
| `vprof1` | 0.01331 | 1.0 | `wq25` | 0.19862 | 1.0 |
| `vprof2` | 0.02745 | 1.0 | `wq75` | 0.09687 | 1.0 |
| `vprof3` | 0.03046 | 1.0 | | | |
| `vprof4` | 0.01933 | 1.0 | | | |

## Width and weight classes

A face falls into a class for quick description. The code picks the first
present measure. The lower bound is inclusive and the upper bound is
exclusive, so a value `v` maps to the first class whose upper threshold is
above `v`.

Width measure order: `advX`, `advTall`, `advance`. When none is present, the
class is `normal`.

| Class | `advTall` | Other width measures |
|---|---|---|
| `compressed` | `v < 0.45` | `v < 0.42` |
| `condensed` | `0.45 <= v < 0.61` | `0.42 <= v < 0.585` |
| `normal` | `0.61 <= v < 0.78` | `0.585 <= v < 0.72` |
| `wide` | `v >= 0.78` | `v >= 0.72` |

Weight measure order: `densTall`, `densX`, `stemW`, `weight`. When none is
present, the class is `regular`. The `stemW` column applies only when the
chosen measure is `stemW`. Every other measure uses the `other` column.

| Class | `stemW` | Other weight measures |
|---|---|---|
| `light` | `v < 0.105` | `v < 0.34` |
| `regular` | `0.105 <= v < 0.165` | `0.34 <= v < 0.48` |
| `medium` | `0.165 <= v < 0.195` | `0.48 <= v < 0.56` |
| `bold` | `0.195 <= v < 0.24` | `0.56 <= v < 0.66` |
| `black` | `v >= 0.24` | `v >= 0.66` |

Thus `densTall` 0.42 is `regular`, because 0.42 is at or above 0.34 and below
0.48. It is not `medium`; `medium` starts at 0.48. The report example below
uses this value.

The estimated font size is `round(cap_height_px / 0.70)`.

Verified against: `crates/comp-verbs/src/font_match.rs:104-154` is the
authority. `tests/oracle/golden/font-match-measure.json` (case
`font-match-measure` in `tests/oracle/cases/comp.mjs`) verifies the measure
path: `advX` 11.5417 gives `wide`, and `densTall` 0.9899 gives `black`. No
test pins an exact boundary value; the endpoint rule is read from the source.

## The font index

The catalog is a JSON file of packed fingerprints. The loader parses the file
with `serde_json`, version 1. The default `sizes` is `[48, 14, "48c"]`. `48c`
is the all-caps 48 bucket. `route_size` picks:

- the caps bucket when the text is all caps, the cap height is at least
  `22.0` (the route cap), and the `sizes` array has a caps bucket;
- the smallest numeric size when the cap height is below `22.0`;
- the largest numeric size otherwise.

`candidates_from_index` does not try every bucket. It chooses one bucket from
the comp fingerprint with `route_size`, then it reads only that bucket from each
catalog entry.

The numeric buckets are sorted first. The code does not assume the index order.
When the index has only one numeric size, both numeric cases return that size.
`SizeKey` is the enum `Num(f64)` or `Caps`. `SizeKey::key()` turns a numeric key
into its fixed integer text, such as `48` or `14`, and turns `Caps` into the
string `48c`. The name `48c` is the map key for the all-caps bucket. It is not a
limit on the cap height.

The default index always has at least one numeric bucket. A custom index with no
numeric bucket calls `numeric[0]` on an empty vector and panics. The loader does
not reject that index, so an index must keep at least one numeric size.

The routing contract is:

| Condition | Routed bucket |
|---|---|
| `allCaps` is true, `capHeightPx >= 22.0`, and the index has an all-caps bucket | `48c` |
| `capHeightPx < 22.0` | The smallest numeric bucket (14 by default) |
| `capHeightPx >= 22.0` and the first rule does not apply | The largest numeric bucket (48 by default) |

The default index stores three separate buckets, not one catalog with
interpolation. A custom index can have a different set. Every scored face comes
from the same routed bucket, so their distances are comparable. The comp
fingerprint is measured from the comp crop, not from the bucket. The
size-invariant features make the comparison meaningful across sizes.

### The missing-bucket rule skips the entry

An entry can have no fingerprint for the routed bucket. The rule is: skip that
entry. Do not substitute another bucket.

The loader fills the entry's `fp` map for every size in the index. An empty
packed string, or a missing packed field, stores `None`. `candidates_from_index`
reads `entry.fp[bucket]`. A `None` value runs `continue`. The entry is not
scored. There is no fallback to the 48-pixel bucket, to the 14-pixel bucket, or
to a computed fingerprint. The candidate count can therefore be smaller than
the number of entries.

Two filters run before the bucket read. The category filter removes entries
whose category is not in the requested list. The non-text family filter removes
barcode, dingbat, and effect faces unless `include_non_text` is true. The filter
is a regular-expression match on the family name, not a category or a flag.
After the bucket read, the code computes the distance and removes an entry when
the distance is not finite. The category and non-text filters skip before the
bucket read. The bucket rule skips before the distance. The infinity rule skips
after the distance.

Verified against: `crates/comp/src/font_index.rs:13`, `:19-25`, `:184-191`,
`:199-212`, `:237-269`, and `crates/comp/tests/parity.rs:270-275`.

### Catalog shape

```json
{
  "schema": 2,
  "text": "The quick brown fox jumps over the lazy dog 0123456789 HAMBURGEVONS",
  "textCaps": "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG 0123456789 HAMBURGEVONS",
  "sizes": [48, 14, "48c"],
  "features": ["advance", "advTall", "..."],
  "categories": ["sans", "serif", "display", "handwriting", "mono"],
  "entries": [
    ["ABeeZee", 400, 0, 0, "<48 fingerprint>", "<14 fingerprint>", "<48c fingerprint>"]
  ]
}
```

| Field | Rule |
|---|---|
| `schema` | Integer. Default 0. |
| `text` | String. Default empty. |
| `textCaps` | String. The loader ignores it. |
| `sizes` | Array. A number is a numeric cap height. Any other value is the all-caps bucket. Default `[48, 14, "48c"]`. |
| `features` | Array of feature names. Default `INDEX_FEATURES`. |
| `categories` | Array of category names. Default the five names above. |
| `entries` | Array of entry arrays. |

An entry array has these positions:

| Index | Field |
|---|---|
| 0 | Family name. Default empty. |
| 1 | Weight number. Default 0. |
| 2 | Category index into `categories`. Default 0. An index outside the array becomes its own string. |
| 3 | Variable flag. A number that is not 0 is true. A boolean is used as is. Default false. |
| 4 + i | Packed fingerprint for `sizes[i]`. An empty or missing string means no fingerprint. |

The fingerprint map key is the size key. A numeric size uses its integer
decimal form, for example `48` or `14`. The all-caps bucket uses `48c`.

The variable-font flag does not change the distance. The ranker reads it only
when it prints weight advice. When the best face is too heavy or too light and
the face is variable, the ranker suggests a weight change of 200 within 100
through 900. A missing category index defaults to 0, so the first category name
applies. An out-of-range index falls back to the number text. Neither case
removes the entry.

### Packing and unpacking

Each feature packs into 3 base-36 characters:

```text
q = clamp(round(v * 1000), 0, 46655)   # 46655 = 36^3 - 1
```

The code writes `q` in base 36 with three digits and pads the left with `0`.
A missing feature, or a non-finite value, stores as the token `___`.

`unpack_vector` reads each feature from 3 bytes at offset `3 * i`:

- The token `___`, or a token shorter than 3 bytes, is missing.
- Any other token is a base-36 integer, divided by 1000.
- An invalid base-36 token is also missing.

`INDEX_FEATURES` is the default feature list when the file has no `features`
array. It scans `FEATURES` in fingerprint order and keeps a name when its
fitted weight is above 0 OR it is one of the six gross features `advance`,
`advTall`, `advX`, `densTall`, `densX`, and `stemW`. Every one of the 36
names passes one of those tests. The list is therefore the whole fingerprint
order:

```text
advance, advTall, advX, advCV, gap, xRatio, descRatio, stemW, contrast,
serif, roundFrac, densTall, densX, runDensity,
vprof0, vprof1, vprof2, vprof3, vprof4,
vprof5, vprof6, vprof7, vprof8, vprof9,
hrun25, hrun50, hrun75, hrun90,
vrun25, vrun50, vrun75, vrun90,
colq25, colq75, wq25, wq75
```

The builder does not remove duplicates. The list has no duplicates because
`FEATURES` has unique names.

Verified against: `crates/comp/tests/parity.rs::font_index_parity` compares
the exact list against `index.features` in
`crates/comp/tests/golden/parity.json`, and
`crates/comp/tests/record.mjs:150` records that value from the JavaScript
implementation.

### The non-text filter

The regular expression `NON_TEXT_FAMILY` is a `regex::Regex` from the `regex`
crate, version 1. It is stored in a `once_cell::sync::Lazy`, version 1. It is
case-insensitive. It matches barcode faces, `redacted`
faces, `flow` effect faces, dingbat families such as `dings` and `symbols`, the
`bungee` and `rubik` effect faces, and a fixed list of effect families. The
exact pattern is embedded below.
`candidates_from_index` skips a matching family unless `include_non_text` is
true. A stated candidate list never overrides the filter.

### Candidates

```text
candidates_from_index(fp, index, { n=25, per_family=2 })
```

Sort the index faces by distance to the comp fingerprint, keep at most
`per_family` per family, and stop at `n`. Ranking below a cap height of
`10.0` (the minimum rank cap) is refused, because a face fingerprint means
nothing at that size.

Equal distances keep the font-index entry order. The sort uses the distance
alone and is stable, so there is no second key. At the `per_family` cutoff,
the first `per_family` entries of a family in that order survive. A later
entry of the same family is skipped, even when its distance equals a kept
entry. At the `n` cutoff, the scan stops after the `n`th surviving entry. A
later entry with an equal distance is dropped. The earlier row in `entries`
wins every tie.

Verified against: `crates/comp/src/font_index.rs:271-285` (the stable sort,
the `per_family` counter, and the `n` break) and
`crates/comp/tests/parity.rs::font_index_parity` (the `candidates_s6` order in
`crates/comp/tests/golden/parity.json`).

## Candidate sources and the shortlist

Two inputs can supply candidate families: the `--candidates` flag and the
catalog index. The `--candidates` flag is additive. It always adds its families
to the list. The catalog index and the built-in fallback list are alternatives.
The ranker uses the index when it resolves. It uses the built-in list only when
the index does not resolve. A `RankCandidate` is one family name and one weight.

### The `--candidates` flag

The flag takes one comma-separated string. Each item has the form `Family` or
`Family:WWW`. `WWW` must be exactly three decimal digits. The parser splits at
the last colon. When the suffix is exactly three digits, the prefix is the
family and the suffix is the weight. In every other case, the whole item is the
family and the weight is `400`.

| Part | Rule |
|---|---|
| Separator | A comma (`,`) |
| Item | `Family` or `Family:WWW` |
| Weight suffix | Exactly three decimal digits, for example `700` |
| Default weight | `400` when the suffix is absent or not three digits |
| Whitespace | Trimmed around each item and around the family |
| Empty items | Dropped |

The parser does not check the weight range. `Family:000` and `Family:999` are
accepted. A colon whose suffix is not exactly three digits stays in the family
name, so `Family:70` becomes a family named `Family:70` with weight `400`.

Example: `--candidates "Inter:700, Source Sans 3:400,Archivo"`.

These candidates are added before the catalog or fallback candidates. The
combined list is de-duplicated by `family:weight`, where the weight is formatted
with `fmt_num`. `fmt_num` uses the JSON number form: an integral float becomes
an integer, so `700.0` and `700` both form `700`. The flag does not add weight
variants.

### The font-index catalog location

The catalog file is named `font-index.json`. The resolver tries two locations in
this order:

1. `IMPECCABLE_CATALOG_DIR/font-index.json` when the variable is set and the
   file exists.
2. `IMPECCABLE_SKILL_DIR/scripts/data/font-index.json` when the variable is set
   and the file exists.

If neither file exists, the resolver returns `None`, and the built-in fallback
shortlist is used. Each variable value is treated as a directory. The code joins
`font-index.json` to it. The code does not accept a path to the file itself. The
loader records `schema` but does not reject an unknown value; the parity test
compares it with the golden value when the golden has one.

### The built-in fallback shortlist

When no catalog index is resolvable, the source is the string `shortlist`. The
code picks a static list from the comp width class. `width_measure` returns the
first value present in the order `advX`, `advTall`, `advance`. If none is
present, `width_class` returns `normal`. The class is `compressed`, `condensed`,
`wide`, or `normal`. The thresholds are in "Width and weight classes" above.
The weight class uses a similar rule but does not select the shortlist.

The static list has this format:

| Width class | Families and weights |
|---|---|
| `compressed` | League Gothic:400, Bebas Neue:400, Anton:400, Six Caps:400, Big Shoulders Display:900, Antonio:700, Saira Extra Condensed:800, Oswald:700 |
| `condensed` | League Gothic:400, Fjalla One:400, Anton:400, Bebas Neue:400, Oswald:600, Barlow Condensed:700, Roboto Condensed:800, Archivo Narrow:700, Pathway Gothic One:400, Big Shoulders Display:800, Teko:600, Sofia Sans Condensed:800 |
| `wide` | Archivo Black:400, Syne:800, Space Grotesk:700, Unbounded:700, Bricolage Grotesque:800, Sora:800, Outfit:800, Lexend:800 |
| `normal` | Inter:700, Work Sans:700, IBM Plex Sans:700, Archivo:800, Public Sans:700, Source Sans 3:700, Roboto:900, Barlow:800, Manrope:800, Rubik:800 |

Each fallback item is expanded with two weight variants. The code adds
`weight - 200` and `weight + 200` when the result is in the range 100 through
900. It keeps the original first and removes duplicates. The step is a fixed
200, and the range 100 through 900 is the standard font-weight range.

The `source` tag for this list is `shortlist`. The three tags are `catalog` for
the no-browser catalog path, `index` for the catalog-driven ranking, and
`shortlist` for this built-in list. The built-in list is compiled into the
binary. It is not a file. The fallback is used only when the catalog index is
`None`.

Verified against: `crates/comp-verbs/src/font_match.rs:89-118`, `:103-118`,
`:157-197`, `:215-221`, `:387-401`.

## The `candidates_s6` order is a fixed contract

The parity test fixes the candidate order for the `text_s6.png` fixture. `s6` is
the `Fingerprint` that `fingerprint` measures from that image with
`FpOpts::default()`. The call uses `CandOpts { n: 10, ..Default::default() }`.
The defaults are `per_family = 2`, no category filter, and
`include_non_text = false`.

The selection order is fixed. `candidates_from_index` sorts all scored entries
by distance, nearest first. It then walks the sorted list. It keeps at most
`per_family` entries for each family and stops when it reaches `n`. This is why
Martian Mono 400 and Martian Mono 300 both appear: the limit is per family, and
the two faces are different weights. All ten results route to the 48-pixel
bucket.

| Rank | Family | Weight | Category | Distance | Size |
|---|---|---|---|---|---|
| 1 | Phudu | 400 | display | 0.58365384 | 48 |
| 2 | Graduate | 400 | serif | 0.73985839 | 48 |
| 3 | Victor Mono | 700 | mono | 0.74850832 | 48 |
| 4 | Barrio | 400 | display | 0.76109383 | 48 |
| 5 | Delius Unicase | 400 | handwriting | 0.80374254 | 48 |
| 6 | Martian Mono | 400 | mono | 0.81274438 | 48 |
| 7 | Geist Mono | 400 | mono | 0.82140268 | 48 |
| 8 | Geist | 400 | sans | 0.82981721 | 48 |
| 9 | Blinker | 400 | sans | 0.84228352 | 48 |
| 10 | Martian Mono | 300 | mono | 0.87154057 | 48 |

The contract is: for this fingerprint and these options, the output is exactly
these ten candidates, in this order, with these families, weights, categories,
and distances. A change in any of those fields is a parity failure. A change in
the row order is a parity failure. The test compares the distance with a
tolerance of `1e-6` and the weight with a tolerance of `1e-9`. The golden also
records `size: 48` for every row; the test does not compare `size`.

Verified against: `crates/comp/tests/parity.rs:251-305`,
`crates/comp/tests/golden/parity.json:768-839`.

## Measure and rank

The `font-match` verb has two modes.

1. `--measure <id>` fingerprints the region crop and writes `type.comp`,
   `widthClass`, and `weightClass` into the spec. No lettering means the region
   sizes by its box.
2. `--rank <id>` renders each candidate and ranks the specimens by distance.
   When no browser renders specimens, the catalog order stands as the ranking.
   The browser solver starts every face at
   `size0 = max(12, round(target_cap_px * 1.4))`. It renders the specimen,
   takes a screenshot, and fingerprints it. When the fingerprint is absent, it
   stops. Otherwise it makes one correction and renders again:
   `size = max(8, round(size * (target_cap_px / cap)))`. The second capture is
   final; the loop stops at `pass == 1`. There is no numeric tolerance. The
   stored `fontSizePx` is the integer `size as i64`.

`target_cap_px` is the comp region's reported cap height. The source is
`fp.capHeightPx` from the region fingerprint, which is
`round(mean_cap / scale, 1)`. `mean_cap` is the arithmetic mean of the
measured line caps. `scale` is the upscale factor from the upscale step.
Thus the value is the cap height before upscale, reported in original comp
pixels. It is not the cap height of the upscaled image. The size solver uses
this value as its target.

Verified against: `crates/comp-verbs/src/font_match.rs:554` (the call passes
`fp.cap_height_px`), `crates/comp/src/font_fingerprint.rs:1113` (the reported
value is `round_fixed(cap_height_px / scale, 1)`), and
`crates/cli/src/font_render.rs:120, 166` (the size solver).

The choice writes into the spec `type.chosen` with `family`, `weight`,
`fontSizePx`, `source`, and a `stamp`. The stamp is the first 12 lowercase hex
characters of the SHA-1 (Secure Hash Algorithm 1) of
`font-match:<region>:<family>:<weight>:<fontSizePx>:<source>`. `<region>` is
the text region identifier passed to `--measure` or `--rank`, which is the
region `id` in the spec. It is never the crop path. `<weight>` and
`<fontSizePx>` are the decimal text of their JSON numbers. `<source>` is
`index` when the catalog index supplies the candidates, `shortlist` when no
index exists, and `catalog` in the no-browser fallback. The spec gate refuses
a `chosen` object whose stamp does not match, because a face typed by hand is
the guess the gate exists to refuse. In the rendered path, the `chosen` object
also carries a compact fingerprint at `chosen.fp`.

Verified against: `crates/comp-verbs/src/font_match.rs:277-284` (stamp),
`crates/cli/src/font_render.rs:120, 131-167, 172` (size solver), and
`crates/comp-verbs/src/font_match.rs:238-272` (source values). The rank path
is browser-dependent and has no oracle golden; the measure path is pinned by
`tests/oracle/golden/font-match-measure.json`.

## Invariants

- Never pick a face by name. Measure first, then rank.
- Never change the feature order or the fitted statistics.
- Never change the line split, merge, or cluster thresholds. The usable column
  limit is 0.85, the row floor is 0.004 of the width, and the cluster tolerance
  is 0.28.
- Never rank below the 10 pixel cap height floor.
- A chosen face is always stamped by `font-match`. A hand-typed choice is
  refused.

## Evidence

Keep the region crop path, the comp fingerprint, the candidate list, and the
distance per candidate. Record the measured cap height and the width and weight
class. The proof sheet, when a browser rendered one, is the visual evidence.

## Report shape

The spec's `type` object is the result:

```json
{
  "comp": {
    "lines": 2,
    "glyphs": 34,
    "capHeightPx": 41.6,
    "inkIsDark": true,
    "allCaps": true,
    "advance": 0.63,
    "gap": 0.05,
    "stemW": 0.12,
    "contrast": 2.1,
    "densTall": 0.42
  },
  "widthClass": "normal",
  "weightClass": "regular",
  "chosen": {
    "family": "Inter",
    "weight": 500,
    "fontSizePx": 59,
    "source": "index",
    "stamp": "3f2a9c1d0e4b"
  }
}
```

## Tokens

A chosen face and its size become a design-system font decision. Record the
family and weight through `../tokens/establish.md` and let
`../tokens/validation.md` hold the value against drift.

## Embedded source

The decisive measurement and ranking functions. The path and the line range
name the source. `VBINS = 10`, `HQ = [0.25, 0.5, 0.75, 0.9]`,
`GROSS_W = 1.5`, `GROSS_STD_WIDTH = 0.12`, `GROSS_STD_WEIGHT = 0.12`, and
`Z_CLIP = 3.0`. `stats(k)` returns the fitted `(std, weight)` table stated
above.

```rust
// crates/comp/src/font_fingerprint.rs:147-169 — mode_of
struct Mode {
    v: f64,
    n: i64,
}

fn mode_of(vals: &[f64], tol: f64) -> Mode {
    let mut s = vals.to_vec();
    s.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let mut best = f64::NAN;
    let mut best_c: i64 = -1;
    let mut j = 0usize;
    for i in 0..s.len() {
        while s[i] - s[j] > tol {
            j += 1;
        }
        let c = (i - j + 1) as i64;
        if c > best_c {
            best_c = c;
            best = (s[i] + s[j]) / 2.0;
        }
    }
    Mode { v: best, n: best_c }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:119-145 — med, pct, mean
fn med(a: &[f64]) -> Option<f64> {
    if a.is_empty() {
        return None;
    }
    let mut s = a.to_vec();
    s.sort_by(|p, q| p.partial_cmp(q).unwrap());
    let m = s.len() >> 1;
    Some(if s.len() % 2 == 1 { s[m] } else { (s[m - 1] + s[m]) / 2.0 })
}

fn pct(a: &[f64], p: f64) -> Option<f64> {
    if a.is_empty() {
        return None;
    }
    let mut s = a.to_vec();
    s.sort_by(|x, y| x.partial_cmp(y).unwrap());
    let idx = ((p * s.len() as f64).floor() as usize).min(s.len() - 1);
    Some(s[idx])
}

fn mean(a: &[f64]) -> Option<f64> {
    if a.is_empty() {
        None
    } else {
        Some(a.iter().sum::<f64>() / a.len() as f64)
    }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:600-617 — h_len and v_len (1-pixel halo)
let h_len = |o: usize, x0: usize, x1: usize| -> f64 {
    let mut s = 0f64;
    let lo = x0.saturating_sub(1);
    let hi = (x1 + 1).min(w);
    for x in lo..hi {
        s += cov_a[o + x] as f64;
    }
    s
};
let v_len = |x: usize, y0: usize, y1: usize| -> f64 {
    let mut s = 0f64;
    let lo = y0.saturating_sub(1);
    let hi = (y1 + 1).min(h);
    for y in lo..hi {
        s += cov_a[y * w + x] as f64;
    }
    s
};
```

```rust
// crates/comp/src/font_fingerprint.rs:517-585 — segment (bottom and area)
struct Glyph {
    x0: usize,
    x1: usize,
    w: usize,
    top: i64,
    bot: i64,
    h: i64,
    area: f64,
}

fn segment(bin: &Bin, ln: &Line, m: &LMetrics) -> Vec<Glyph> {
    let (w, ink) = (bin.w, &bin.ink);
    let band_top = (ln.y0 as f64)
        .max(round(m.base - m.xh.unwrap_or(m.cap * 0.6))) as usize;
    let base_u = m.base as usize;
    let mut col_band = vec![0u32; w];
    for yy in band_top..base_u {
        let o = yy * w;
        for x in m.x_l..m.x_r {
            col_band[x] += ink[o + x] as u32;
        }
    }
    let mut runs: Vec<(usize, usize)> = Vec::new();
    let mut x = m.x_l;
    while x < m.x_r {
        if col_band[x] >= 1 {
            let x0 = x;
            while x < m.x_r && col_band[x] >= 1 {
                x += 1;
            }
            runs.push((x0, x));
        } else {
            x += 1;
        }
    }
    let mut out = Vec::new();
    for (rx0, rx1) in runs {
        let (mut top, mut bot, mut area) = (-1i64, -1i64, 0f64);
        for yy in ln.y0..ln.y1 {
            let mut c = 0u32;
            let mut cv = 0f64;
            let o = yy * w;
            for xx in rx0..rx1 {
                c += ink[o + xx] as u32;
                cv += bin.cov_a[o + xx] as f64;
            }
            if c > 0 {
                if top < 0 {
                    top = yy as i64;
                }
                bot = yy as i64 + 1;
            }
            area += cv;
        }
        if top >= 0 {
            out.push(Glyph {
                x0: rx0,
                x1: rx1,
                w: rx1 - rx0,
                top,
                bot,
                h: bot - top,
                area,
            });
        }
    }
    out
}
```

```rust
// crates/comp/src/font_fingerprint.rs:631-646, 880-882 — mean_cap
let (mut cap_sum, mut cap_n) = (0f64, 0i64);
// ... inside the per-line loop, after `line_metrics` succeeds:
cap_sum += cap;
cap_n += 1;
// ... when the measurement is assembled:
cap_height_px: cap_sum / cap_n as f64,
```

```rust
// crates/comp/src/font_fingerprint.rs:687-704 — vertical runs and thinW
for x in x_l..x_r {
    let mut yy = ln.y0;
    while yy < ln.y1 {
        if ink[yy * w + x] == 1 {
            let y0 = yy;
            while yy < ln.y1 && ink[yy * w + x] == 1 {
                yy += 1;
            }
            let l = v_len(x, y0, yy);
            vruns.push(l / cap);
            if l < cap * 0.35 {
                thins.push(l / cap);
            }
        } else {
            yy += 1;
        }
    }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:742-817 — runDensity, stems, and serif
let x_top = base - xh.unwrap_or(cap * 0.55);
let band_top = round(x_top + (base - x_top) * 0.2);
let band_bot = round(base - (base - x_top) * 0.2);
let (mut run_count, mut run_rows) = (0f64, 0f64);
let mut yy = band_top as i64;
while yy < band_bot as i64 {
    let o = yy as usize * w;
    let mut x = x_l;
    run_rows += 1.0;
    while x < x_r {
        if ink[o + x] == 1 {
            let x0 = x;
            while x < x_r && ink[o + x] == 1 {
                x += 1;
            }
            let l = h_len(o, x0, x);
            run_count += 1.0;
            if l < cap * 0.5 {
                stems.push(l / cap);
            }
        } else {
            x += 1;
        }
    }
    yy += 1;
}
if run_rows > 0.0 {
    per_run_density.push((run_count / run_rows) / ((x_r - x_l) as f64 / cap));
}
// serif
let run_at = |yy: usize, x: usize| -> f64 {
    let o = yy * w;
    if ink[o + x] == 0 {
        return 0.0;
    }
    let mut a = x;
    let mut b = x;
    while a > x_l && ink[o + a - 1] == 1 {
        a -= 1;
    }
    while b + 1 < x_r && ink[o + b + 1] == 1 {
        b += 1;
    }
    h_len(o, a, b + 1)
};
let y_mid = round(base - cap * 0.4) as usize;
let y_hi = round(base - cap * 0.18) as usize;
let y_foot = (base - 1f64.max(round(cap * 0.04))) as usize;
let base_i = base as usize;
let mut x = x_l;
while x < x_r {
    let mut yy = base_i - 1;
    if ink[yy * w + x] == 0 {
        x += 1;
        continue;
    }
    while yy > ln.y0 && ink[(yy - 1) * w + x] == 1 {
        yy -= 1;
    }
    if yy > y_mid {
        x += 1;
        continue;
    }
    let x0 = x;
    x += 1;
    while x < x_r && ink[(base_i - 1) * w + x] == 1 && ink[y_mid * w + x] == 1 {
        x += 1;
    }
    let xc = round((x0 + x - 1) as f64 / 2.0) as usize;
    let w_mid = run_at(y_mid, xc);
    let w_hi = run_at(y_hi, xc);
    let w_foot = run_at(y_foot, xc);
    if w_mid > 0.0 && w_mid < cap * 0.5 && w_hi <= w_mid * 1.3 && w_hi >= w_mid * 0.7 {
        serif_r.push(w_foot / w_mid);
    }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:822-860 — the feature assignments
let stem_w = med(&stems);
let thin_w = med(&thins);
let adv_m = med(&adv_all);
let adv_sd = if adv_all.len() > 3 {
    let am = adv_m.unwrap();
    Some((adv_all.iter().map(|v| (v - am).powi(2)).sum::<f64>() / adv_all.len() as f64).sqrt())
} else {
    None
};
// ... advTall, advX, gap, xRatio, descRatio, vprof, hruns, and vruns ...
feats.set("advance", adv_m);
feats.set(
    "advCV",
    match (adv_sd, adv_m) {
        (Some(sd), Some(am)) if am != 0.0 => Some(sd / am),
        _ => None,
    },
);
feats.set("runDensity", med(&per_run_density));
feats.set("stemW", stem_w);
feats.set(
    "contrast",
    match (stem_w, thin_w) {
        (Some(s), Some(t)) if s != 0.0 && t != 0.0 => Some(s / t),
        _ => None,
    },
);
feats.set("serif", if serif_r.len() >= 3 { med(&serif_r) } else { None });
```

```rust
// crates/comp/src/font_fingerprint.rs:633-651 — x-height clearing and allCaps count
let mut metrics: Vec<LMetrics> = lines.iter().filter_map(|ln| line_metrics(bin, ln)).collect();
if metrics.len() >= 2 {
    let with_x = metrics.iter().filter(|m| m.xh.is_some()).count();
    if with_x * 2 <= metrics.len() {
        for m in metrics.iter_mut() {
            m.xh = None;
        }
    }
}
let mut all_caps_lines = 0i64;
// ... inside the per-line loop:
if let Some(xhv) = xh {
    per_xh.push(xhv / cap);
} else {
    all_caps_lines += 1;
}
```

```rust
// crates/comp/src/font_fingerprint.rs:1002-1023 — mask_outside
fn mask_outside(bin: &Bin, x0: usize, x1: usize, lines: &[Line]) -> Bin {
    let (w, h) = (bin.w, bin.h);
    let mut keep_row = vec![0u8; h];
    for ln in lines {
        for y in ln.y0..ln.y1 {
            keep_row[y] = 1;
        }
    }
    let mut ink2 = vec![0u8; bin.ink.len()];
    let mut cov2 = vec![0f32; bin.cov_a.len()];
    for y in 0..h {
        if keep_row[y] == 0 {
            continue;
        }
        for x in x0..x1 {
            let i = y * w + x;
            ink2[i] = bin.ink[i];
            cov2[i] = bin.cov_a[i];
        }
    }
    Bin { w, h, ink: ink2, ink_is_dark: bin.ink_is_dark, cov_a: cov2 }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:1066-1075 and 883 — the isolation gate and allCaps
let mut isolated = 0i64;
if opts.isolate && lines.len() > 1 {
    if let Some(iso) = isolate_dominant(&bin, &lines, 0.28) {
        if iso.dropped > 0 || (iso.x1 - iso.x0) < ((bin.w as f64) * 0.9) as usize {
            bin = mask_outside(&bin, iso.x0, iso.x1, &iso.lines);
            lines = iso.lines;
            isolated = iso.dropped;
        }
    }
}
// ... in the Measured result:
all_caps: all_caps_lines * 2 > cap_n,
```

```rust
// crates/comp/src/font_index.rs:19-45 — tokens, maximum, and NON_TEXT_FAMILY
const NULL_TOKEN: &str = "___";
const MAX_Q: i64 = 36 * 36 * 36 - 1; // 46655

pub static NON_TEXT_FAMILY: Lazy<Regex> = Lazy::new(|| {
    Regex::new(
        r"(?i)barcode|^redacted|^flow (block|circular|rounded)|dings|symbols|^bungee (hairline|outline|shade|spice)|^rubik (80s|beastly|broken|bubbles|burned|dirt|distressed|doodle|gemstones|glitch|iso|lines|marker|maze|microbe|moonrocks|pixels|puddles|scribble|spray|storm|vinyl|wet)|^(nabla|honk|kablammo|sixtyfour|workbench|codystar|rock 3d|zen dots|ballet|butcherman|creepster|eater|faster one|frijole|nosifer|metal mania|miltonian)",
    )
    .unwrap()
});
```

```rust
// crates/comp/src/font_index.rs:64-116 — pack and unpack
fn to_base36_padded(mut n: i64) -> String {
    const DIGITS: &[u8] = b"0123456789abcdefghijklmnopqrstuvwxyz";
    if n == 0 {
        return "000".to_string();
    }
    let mut buf = Vec::new();
    while n > 0 {
        buf.push(DIGITS[(n % 36) as usize]);
        n /= 36;
    }
    buf.reverse();
    let mut s = String::from_utf8(buf).unwrap();
    while s.len() < 3 {
        s.insert(0, '0');
    }
    s
}

pub fn pack_vector(get: &dyn Fn(&str) -> Option<f64>, features: &[String]) -> String {
    let mut out = String::new();
    for k in features {
        match get(k) {
            Some(v) if v.is_finite() => {
                let q = (round(v * 1000.0) as i64).clamp(0, MAX_Q);
                out.push_str(&to_base36_padded(q));
            }
            _ => out.push_str(NULL_TOKEN),
        }
    }
    out
}

pub fn unpack_vector(s: &str, features: &[String]) -> FeatureVec {
    let mut fv = FeatureVec::empty();
    let bytes = s.as_bytes();
    for (i, k) in features.iter().enumerate() {
        let start = i * 3;
        let t = if start + 3 <= bytes.len() {
            &s[start..start + 3]
        } else {
            ""
        };
        let v = if t == NULL_TOKEN || t.len() < 3 {
            None
        } else {
            i64::from_str_radix(t, 36).ok().map(|n| n as f64 / 1000.0)
        };
        fv.set(k, v);
    }
    fv
}
```

```rust
// crates/comp/src/font_index.rs:167-194 — entry decode
let mut entries = Vec::new();
if let Some(arr) = v.get("entries").and_then(|e| e.as_array()) {
    for e in arr {
        let e = match e.as_array() {
            Some(a) => a,
            None => continue,
        };
        let family = e.first().and_then(|x| x.as_str()).unwrap_or("").to_string();
        let weight = e.get(1).and_then(|x| x.as_f64()).unwrap_or(0.0);
        let cat_idx = e.get(2).and_then(|x| x.as_i64()).unwrap_or(0);
        let category = cats
            .get(cat_idx as usize)
            .cloned()
            .unwrap_or_else(|| cat_idx.to_string());
        let variable = e.get(3).and_then(|x| x.as_i64()).map(|n| n != 0).unwrap_or(false)
            || e.get(3).and_then(|x| x.as_bool()).unwrap_or(false);
        let mut fp: HashMap<String, Option<FeatureVec>> = HashMap::new();
        for (i, sz) in sizes.iter().enumerate() {
            let packed = e.get(4 + i).and_then(|x| x.as_str());
            let val = match packed {
                Some(s) if !s.is_empty() => Some(unpack_vector(s, &features)),
                _ => None,
            };
            fp.insert(sz.key(), val);
        }
        entries.push(Entry { family, weight, category, variable, fp });
    }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:188-279 — otsu and binarize
fn otsu(gray: &crate::metrics::Gray) -> i64 {
    let mut hist = [0f64; 256];
    for &v in &gray.data {
        let idx = (round(v as f64) as i64).clamp(0, 255) as usize;
        hist[idx] += 1.0;
    }
    let total = gray.data.len() as f64;
    let mut sum = 0f64;
    for (i, &h) in hist.iter().enumerate() {
        sum += i as f64 * h;
    }
    let (mut sum_b, mut w_b, mut best, mut thr) = (0f64, 0f64, 0f64, 128i64);
    for t in 0..256 {
        w_b += hist[t];
        if w_b == 0.0 { continue; }
        let w_f = total - w_b;
        if w_f == 0.0 { break; }
        sum_b += t as f64 * hist[t];
        let m_b = sum_b / w_b;
        let m_f = (sum - sum_b) / w_f;
        let between = w_b * w_f * (m_b - m_f).powi(2);
        if between > best { best = between; thr = t as i64; }
    }
    thr
}

fn binarize(img: &Image) -> Bin {
    let g = to_gray(img);
    let mut thr = otsu(&g) as f64;
    let mut dark = 0usize;
    for &v in &g.data { if (v as f64) < thr { dark += 1; } }
    if dark == 0 {
        thr += 1.0;
        for &v in &g.data { if (v as f64) < thr { dark += 1; } }
    }
    let ink_is_dark = dark <= g.data.len() / 2;
    let mut ink = vec![0u8; g.data.len()];
    let (mut s_i, mut n_i, mut s_g, mut n_g) = (0f64, 0usize, 0f64, 0usize);
    for i in 0..g.data.len() {
        let gv = g.data[i] as f64;
        let on = if ink_is_dark { gv < thr } else { gv >= thr };
        ink[i] = on as u8;
        if on { s_i += gv; n_i += 1; } else { s_g += gv; n_g += 1; }
    }
    let ink_level = if n_i > 0 { s_i / n_i as f64 } else if ink_is_dark { 0.0 } else { 255.0 };
    let ground_level = if n_g > 0 { s_g / n_g as f64 } else if ink_is_dark { 255.0 } else { 0.0 };
    let den = { let d = ground_level - ink_level; if d == 0.0 { 1.0 } else { d } };
    let mut cov_a = vec![0f32; g.data.len()];
    for i in 0..g.data.len() {
        cov_a[i] = (0f64.max(1f64.min((ground_level - g.data[i] as f64) / den))) as f32;
    }
    Bin { w: g.width, h: g.height, ink, ink_is_dark, cov_a }
}
```

```rust
// crates/comp/src/font_fingerprint.rs:299-418 — find_lines
fn find_lines(bin: &Bin) -> Vec<Line> {
    let (w, h, ink) = (bin.w, bin.h, &bin.ink);
    let mut col_ink = vec![0u32; w];
    for y in 0..h {
        let o = y * w;
        for x in 0..w { col_ink[x] += ink[o + x] as u32; }
    }
    let mut col_ok = vec![0u8; w];
    let mut ok_count = 0usize;
    for x in 0..w {
        if (col_ink[x] as f64) < h as f64 * 0.85 { col_ok[x] = 1; ok_count += 1; }
    }
    if ok_count == 0 { return Vec::new(); }
    let mut row_ink = vec![0u32; h];
    for y in 0..h {
        let mut c = 0u32;
        let o = y * w;
        for x in 0..w { if col_ok[x] == 1 { c += ink[o + x] as u32; } }
        row_ink[y] = c;
    }
    let floor = 1f64.max(w as f64 * 0.004);
    let mut runs: Vec<(usize, usize)> = Vec::new();
    let mut y = 0usize;
    while y < h {
        if row_ink[y] as f64 > floor {
            let y0 = y;
            while y < h
                && (row_ink[y] as f64 > floor
                    || (y + 1 < h && row_ink[y + 1] as f64 > floor))
            { y += 1; }
            if y - y0 >= 4 { runs.push((y0, y)); }
        } else { y += 1; }
    }
    let mut lines: Vec<WorkLine> = Vec::new();
    for (ri, &(ry0, ry1)) in runs.iter().enumerate() {
        let mut peak = 0u32;
        for yy in ry0..ry1 { peak = peak.max(row_ink[yy]); }
        let valley = peak as f64 * 0.15;
        let mut start = ry0;
        let mut in_valley = false;
        let mut valley_start = 0usize;
        for yy in ry0..ry1 {
            let low = (row_ink[yy] as f64) < valley;
            if low && !in_valley { in_valley = true; valley_start = yy; }
            if !low && in_valley {
                in_valley = false;
                if yy - valley_start >= 3 && valley_start.wrapping_sub(start) >= 4 && valley_start >= start {
                    lines.push(WorkLine { y0: start, y1: valley_start, run: ri, mass: 0.0, tall: false });
                    start = yy;
                }
            }
        }
        if ry1 - start >= 4 { lines.push(WorkLine { y0: start, y1: ry1, run: ri, mass: 0.0, tall: false }); }
    }
    for ln in lines.iter_mut() {
        let mut m = 0f64;
        for yy in ln.y0..ln.y1 { m += row_ink[yy] as f64; }
        ln.mass = m;
    }
    let mass_max = lines.iter().fold(1f64, |acc, l| acc.max(l.mass));
    let real: Vec<&WorkLine> = lines.iter().filter(|l| l.mass >= mass_max * 0.05).collect();
    if real.len() >= 3 {
        let mut hs: Vec<usize> = real.iter().map(|l| l.y1 - l.y0).collect();
        hs.sort_unstable();
        let med_h = hs[hs.len() / 2] as f64;
        for ln in lines.iter_mut() {
            if (ln.y1 - ln.y0) as f64 > med_h * 3.0 { ln.tall = true; }
        }
    }
    let max_mass = lines.iter().filter(|l| !l.tall).fold(0f64, |acc, l| acc.max(l.mass));
    let mut merged: Vec<Line> = Vec::new();
    for i in 0..lines.len() {
        if lines[i].tall { continue; }
        if lines[i].mass >= max_mass * 0.3 {
            merged.push(Line { y0: lines[i].y0, y1: lines[i].y1, mass: lines[i].mass });
            continue;
        }
        if i + 1 < lines.len() {
            let (li_y0, li_y1, li_run) = (lines[i].y0, lines[i].y1, lines[i].run);
            let next = &lines[i + 1];
            if next.run == li_run
                && next.mass >= max_mass * 0.3
                && (li_y1 - li_y0) as f64 <= (next.y1 - next.y0) as f64 * 0.5
            { lines[i + 1].y0 = li_y0; }
        }
    }
    merged
}
```

```rust
// crates/comp/src/font_fingerprint.rs:436-513 — line_metrics
fn line_metrics(bin: &Bin, ln: &Line) -> Option<LMetrics> {
    let (w, ink) = (bin.w, &bin.ink);
    let mut cols: Vec<(usize, f64, f64)> = Vec::new();
    for x in 0..w {
        let mut top: i64 = -1;
        let mut bot: i64 = -1;
        for yy in ln.y0..ln.y1 {
            if ink[yy * w + x] == 1 {
                if top < 0 { top = yy as i64; }
                bot = yy as i64 + 1;
            }
        }
        if top < 0 { continue; }
        let t = if top > 0 { top as f64 - bin.cov((top as usize - 1) * w + x) } else { top as f64 };
        let b = if (bot as usize) < bin.h { bot as f64 + bin.cov(bot as usize * w + x) } else { bot as f64 };
        cols.push((x, t, b));
    }
    if cols.len() < 8 { return None; }
    let rough_h = pct(&cols.iter().map(|c| c.2 - c.1).collect::<Vec<_>>(), 0.9)?;
    let tol = 1f64.max(round(rough_h * 0.04));
    let base_f = mode_of(&cols.iter().map(|c| c.2).collect::<Vec<_>>(), tol).v;
    let base = round(base_f);
    let hs: Vec<f64> = cols.iter()
        .filter(|c| c.2 <= base_f + tol * 1.5)
        .map(|c| base_f - c.1)
        .filter(|&h| h > 0.0)
        .collect();
    if hs.len() < 8 { return None; }
    let h_max_abs = pct(&hs, 0.995)?;
    let top_cluster: Vec<f64> = hs.iter().cloned().filter(|&h| h >= h_max_abs * 0.94).collect();
    let r = med(&top_cluster)?;
    if r < 4.0 { return None; }
    let low_hs: Vec<f64> = hs.iter().cloned().filter(|&h| h >= r * 0.3 && h <= r * 0.86).collect();
    let mut xh: Option<f64> = None;
    if low_hs.len() as f64 >= 6f64.max(hs.len() as f64 * 0.12) {
        let m = mode_of(&low_hs, tol);
        if m.n as f64 >= 4f64.max(low_hs.len() as f64 * 0.25) { xh = Some(m.v); }
    }
    let dsc: Vec<f64> = cols.iter()
        .filter(|c| c.2 > base_f + tol * 1.5 && c.1 < base_f - r * 0.3)
        .map(|c| (c.2 - base_f) / r)
        .collect();
    let desc_ratio = if dsc.len() >= 4 { pct(&dsc, 0.9) } else { None };
    Some(LMetrics {
        base, r, cap: r, xh, desc_ratio, tol,
        x_l: cols[0].0,
        x_r: cols[cols.len() - 1].0 + 1,
        hs,
        ln: ln.clone(),
    })
}
```

```rust
// crates/comp/src/font_fingerprint.rs:899-1000 — isolate_dominant clustering
fn isolate_dominant(bin: &Bin, lines: &[Line], tol: f64) -> Option<Iso> {
    // ... build `ms` from line_metrics ...
    let mut order: Vec<usize> = (0..ms.len()).collect();
    order.sort_by(|&a, &b| ms[b].cap.partial_cmp(&ms[a].cap).unwrap());
    let mut clusters: Vec<Clu> = Vec::new();
    for &i in &order {
        let cap = ms[i].cap;
        let found = clusters.iter_mut().find(|cl| (cl.cap - cap).abs() <= cl.cap * tol);
        if let Some(c) = found { c.idxs.push(i); c.mass += ms[i].ln.mass; }
        else { clusters.push(Clu { cap, idxs: vec![i], mass: ms[i].ln.mass }); }
    }
    clusters.sort_by(|a, b| {
        let a_multi = a.idxs.len() >= 3;
        let b_multi = b.idxs.len() >= 3;
        if a_multi != b_multi { return if a_multi { std::cmp::Ordering::Less } else { std::cmp::Ordering::Greater }; }
        b.mass.partial_cmp(&a.mass).unwrap().then(b.cap.partial_cmp(&a.cap).unwrap())
    });
    let keep_idxs = &clusters[0].idxs;
    let cap_max = keep_idxs.iter().map(|&i| ms[i].cap).fold(f64::NEG_INFINITY, f64::max);
    let (w, ink) = (bin.w, &bin.ink);
    let mut x0 = w;
    let mut x1 = 0usize;
    for &ii in keep_idxs {
        let it = &ms[ii];
        // Each kept line supplies its own base and cap.
        let top = round(it.base - it.cap * 0.75) as usize;
        let base_u = it.base as usize;
        for x in it.x_l..it.x_r {
            let mut tall = false;
            let mut y = top;
            while y < base_u && !tall {
                if ink[y * w + x] == 1 {
                    tall = true;
                }
                y += 1;
            }
            if !tall {
                continue;
            }
            let mut run = 0f64;
            let mut best = 0f64;
            for yy in it.ln.y0..it.ln.y1 {
                if ink[yy * w + x] == 1 {
                    run += 1.0;
                    if run > best {
                        best = run;
                    }
                } else {
                    run = 0.0;
                }
            }
            if best >= it.cap * 0.5 {
                // Union across all kept lines: min start, max exclusive end.
                if x < x0 {
                    x0 = x;
                }
                if x + 1 > x1 {
                    x1 = x + 1;
                }
            }
        }
    }
    if x1 <= x0 {
        return None;
    }
    let pad = round(cap_max * 0.5) as usize;
    Some(Iso {
        lines: keep_idxs.iter().map(|&i| ms[i].ln.clone()).collect(),
        x0: x0.saturating_sub(pad),
        x1: (x1 + pad).min(w),
        dropped: (ms.len() - keep_idxs.len()) as i64,
    })
}
```

```rust
// crates/comp/src/font_fingerprint.rs:705-878 — feature assembly in measure
// big glyphs, on-base set, cap and x-height sets
let gl = segment(bin, ln, m);
let big: Vec<&Glyph> = gl.iter()
    .filter(|g| g.w as f64 >= cap * 0.12 && (base - g.top as f64) >= cap * 0.3)
    .collect();
let on_base: Vec<&&Glyph> = big.iter().filter(|g| (g.bot as f64 - base).abs() <= tol * 1.5).collect();
let cap_g: Vec<&&&Glyph> = on_base.iter().filter(|g| base - g.top as f64 >= cap * 0.88).collect();
let xs: Vec<&&&Glyph> = if let Some(xhv) = xh {
    on_base.iter().filter(|g| (base - g.top as f64 - xhv).abs() <= (tol * 1.5).max(cap * 0.05)).collect()
} else { vec![] };
for g in &cap_g { adv_tall.push(g.w as f64 / cap); dens_tall.push(g.area / (g.w as f64 * g.h as f64)); }
for g in &xs { dens_x.push(g.area / (g.w as f64 * g.h as f64)); adv_x.push(g.w as f64 / cap); }
for g in &on_base {
    adv_all.push(g.w as f64 / cap);
    widths.push(g.w as f64 / cap);
    round_flags.push(if g.w as f64 / (base - g.top as f64) > 0.9 { 1.0 } else { 0.0 });
}
for i in 0..big.len().saturating_sub(1) {
    let gap = big[i + 1].x0 as f64 - big[i].x1 as f64;
    if gap >= 0.0 && gap < cap * 0.6 { gaps.push(gap / cap); }
}
// vprof, hruns, vruns, stems, runDensity, serif, colq, wq, advCV, contrast ...
let adv_m = med(&adv_all);
let adv_sd = if adv_all.len() > 3 {
    let am = adv_m.unwrap();
    Some((adv_all.iter().map(|v| (v - am).powi(2)).sum::<f64>() / adv_all.len() as f64).sqrt())
} else { None };
feats.set("advance", adv_m);
feats.set("advTall", if adv_tall.is_empty() { None } else { med(&adv_tall) });
feats.set("advX", if adv_x.is_empty() { None } else { med(&adv_x) });
feats.set("advCV", match (adv_sd, adv_m) {
    (Some(sd), Some(am)) if am != 0.0 => Some(sd / am), _ => None,
});
feats.set("gap", Some(if gaps.is_empty() { 0.0 } else { med(&gaps).unwrap() }));
feats.set("xRatio", if per_xh.is_empty() { None } else { med(&per_xh) });
feats.set("descRatio", if per_desc.is_empty() { None } else { med(&per_desc) });
feats.set("runDensity", med(&per_run_density));
feats.set("stemW", stem_w);
feats.set("contrast", match (stem_w, thin_w) {
    (Some(s), Some(t)) if s != 0.0 && t != 0.0 => Some(s / t), _ => None,
});
feats.set("serif", if serif_r.len() >= 3 { med(&serif_r) } else { None });
feats.set("roundFrac", if round_flags.is_empty() { None } else { mean(&round_flags) });
let dt = if dens_tall.is_empty() { None } else { med(&dens_tall) };
let dx = if dens_x.is_empty() { None } else { med(&dens_x) };
feats.set("densTall", dt);
feats.set("densX", dx);
```

```rust
// crates/comp/src/font_fingerprint.rs:1131-1190 — gross_gap and distance
pub fn gross_gap(a: &dyn Fn(&str) -> Option<f64>, b: &dyn Fn(&str) -> Option<f64>) -> GrossGap {
    let pick = |f: &dyn Fn(&str) -> Option<f64>, keys: &[&str]| -> Option<(&'static str, f64)> {
        for &k in keys {
            if let Some(v) = f(k) {
                let ks: &'static str = match k {
                    "advX" => "advX",
                    "advTall" => "advTall",
                    "advance" => "advance",
                    "densTall" => "densTall",
                    "densX" => "densX",
                    "stemW" => "stemW",
                    _ => continue,
                };
                return Some((ks, v));
            }
        }
        None
    };
    let wa = pick(a, &["advX", "advTall", "advance"]);
    let wb = wa.and_then(|(k, _)| b(k).map(|v| (k, v)));
    let ha = pick(a, &["densTall", "densX", "stemW"]);
    let hb = ha.and_then(|(k, _)| b(k).map(|v| (k, v)));
    let gap = |x: Option<(&str, f64)>, y: Option<(&str, f64)>| -> Option<f64> {
        match (x, y) {
            (Some((_, xv)), Some((_, yv))) if xv > 0.0 && yv > 0.0 => Some((yv / xv).ln().abs()),
            _ => None,
        }
    };
    GrossGap { width: gap(wa, wb), weight: gap(ha, hb) }
}

pub fn distance(a: &dyn Fn(&str) -> Option<f64>, b: &dyn Fn(&str) -> Option<f64>) -> f64 {
    let (mut d, mut wsum) = (0f64, 0f64);
    let g = gross_gap(a, b);
    for (val, std) in [(g.width, GROSS_STD_WIDTH), (g.weight, GROSS_STD_WEIGHT)] {
        if let Some(gv) = val {
            let z = Z_CLIP.min(gv / std);
            d += GROSS_W * z;
            wsum += GROSS_W;
        }
    }
    for k in FEATURES.iter() {
        let s = match stats(k) {
            Some((std, w)) if w != 0.0 => (std, w),
            _ => continue,
        };
        let (av, bv) = (a(k), b(k));
        if let (Some(av), Some(bv)) = (av, bv) {
            let z = Z_CLIP.min((av - bv).abs() / s.0);
            d += s.1 * z;
            wsum += s.1;
        }
    }
    if wsum == 0.0 {
        return f64::INFINITY;
    }
    d / wsum
}
```

```rust
// crates/comp/src/font_index.rs:199-212 — route_size (the size bucket)
pub fn route_size(cap_height_px: f64, sizes: &[SizeKey], all_caps: bool) -> SizeKey {
    let mut numeric: Vec<f64> =
        sizes.iter().filter_map(|s| if let SizeKey::Num(n) = s { Some(*n) } else { None }).collect();
    numeric.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let has_caps = sizes.iter().any(|s| matches!(s, SizeKey::Caps));
    if all_caps && cap_height_px >= ROUTE_CAP_PX && has_caps {
        return SizeKey::Caps;
    }
    if cap_height_px < ROUTE_CAP_PX {
        SizeKey::Num(numeric[0])
    } else {
        SizeKey::Num(numeric[numeric.len() - 1])
    }
}
```

### Portable algorithm

1. Build the width measure in order `advX`, `advTall`, `advance` and the
   weight measure in order `densTall`, `densX`, `stemW`. Each side must hold a
   positive value for the same key.
2. Gross gap: `gap = |ln(b / a)|`. Add `1.5 * min(3.0, gap / 0.12)` for each
   of the width and weight gaps.
3. Feature scores: for each feature with a fitted weight above 0, add
   `weight * min(3.0, |a - b| / std)`.
4. Return `d / wsum`. No comparable features means infinite distance.
5. Route the size bucket: caps bucket when all caps and the cap height is at
   least `22.0`; the smallest numeric size below `22.0`; the largest numeric
   size otherwise.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/font_fingerprint.rs`, `crates/comp/src/font_index.rs`,
`crates/comp-verbs/src/font_match.rs`.
