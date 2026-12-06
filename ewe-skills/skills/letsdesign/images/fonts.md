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

1. Convert the crop to gray (see `metrics.md`).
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
6. When there are at least 3 real pieces, take the median real height. A piece
   taller than `3 * median_height` is tall. Tall pieces are dropped.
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
`0.6 * cap` in place of `xh`. The band runs from that top to `base`. Count the
ink in each column inside the band. A glyph run is a set of adjacent columns
whose band count is at least 1.

For each run, measure the top and bottom over the full line. The ink area is
the sum of coverage. `measure` keeps a glyph as big when its width is at least
`0.12 * cap` and `base - top` is at least `0.3 * cap`.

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
| `advCV` | When there are more than 3 on-base glyphs: the population standard deviation of `advance` divided by its mean. The deviation divides by the glyph count, not `n - 1`. |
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
The median averages the two middle values for an even count.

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
   the first cluster. Its x-range comes from columns with a longest vertical
   ink run of at least `0.5 * cap`, inside the band from `base - 0.75 * cap` to
   `base`. Pad the x-range by `round(0.5 * cap_max)` and clamp it to the image.
   Apply the isolation when it drops at least one line, or when the kept
   x-range is under 90 percent of the image width.
3. Measure. A result with fewer than `min_glyphs` glyphs is no lettering.
4. When the cap height is below `min_cap` but at least 4 pixels, upscale by
   `min(4, ceil(min_cap / cap))` and re-measure. Repeat binarize, line finding,
   and isolation at the new scale. When the re-measure fails, keep the first
   measurement and set the scale back to 1. The reported cap height is
   `round(mean_cap / scale, 1)`.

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

`weight` is the median ink density (`densTall`, then `densX`), rounded to 4
decimals. Feature values round to 4 decimals. The compact form serializes only
these 16 keys: `lines`, `glyphs`, `capHeightPx`, `inkIsDark`, `allCaps`,
`advance`, `advTall`, `advX`, `gap`, `xRatio`, `stemW`, `contrast`, `serif`,
`densTall`, `densX`, `weight`.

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

Each gross gap contributes `1.5 * min(3.0, gap / 0.12)` to the distance and to
the total weight. The width standard is `0.12` and the weight standard is
`0.12`. The gross weight constant is `1.5`.

### Feature z-scores

For each feature with a fitted weight above 0:

```text
z = min(3.0, |a - b| / std)
d += weight * z
wsum += weight
```

The distance is `d / wsum`. No comparable features means infinite distance.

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

A face falls into a class for quick description.

Width measure order: `advX`, `advTall`, `advance`.

| Class | Thresholds, `advTall` | Thresholds, other |
|---|---|---|
| `compressed` | below 0.45 | below 0.42 |
| `condensed` | 0.45 to 0.61 | 0.42 to 0.585 |
| `normal` | 0.61 to 0.78 | 0.585 to 0.72 |
| `wide` | above 0.78 | above 0.72 |

Weight measure order: `densTall`, `densX`, `stemW`, `weight`.

| Class | Thresholds, `stemW` | Thresholds, other |
|---|---|---|
| `light` | below 0.105 | below 0.34 |
| `regular` | 0.105 to 0.165 | 0.34 to 0.48 |
| `medium` | 0.165 to 0.195 | 0.48 to 0.56 |
| `bold` | 0.195 to 0.24 | 0.56 to 0.66 |
| `black` | above 0.24 | above 0.66 |

The estimated font size is `round(cap_height_px / 0.70)`.

## The font index

The catalog is a JSON file of packed fingerprints. The loader parses the file
with `serde_json`, version 1. The default `sizes` is `[48, 14, "48c"]`. `48c`
is the all-caps 48 bucket. `route_size` picks:

- the caps bucket when the text is all caps, the cap height is at least
  `22.0` (the route cap), and the `sizes` array has a caps bucket;
- the smallest numeric size when the cap height is below `22.0`;
- the largest numeric size otherwise.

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
array. It holds the weighted features plus the six gross features `advance`,
`advTall`, `advX`, `densTall`, `densX`, and `stemW`.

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

## Measure and rank

The `font-match` verb has two modes.

1. `--measure <id>` fingerprints the region crop and writes `type.comp`,
   `widthClass`, and `weightClass` into the spec. No lettering means the region
   sizes by its box.
2. `--rank <id>` renders each candidate at a size whose measured cap height
   matches the comp, fingerprints each specimen, and ranks by distance. When no
   browser renders specimens, the catalog order stands as the ranking.

The choice writes into the spec `type.chosen` with `family`, `weight`,
`fontSizePx`, `source`, and a `stamp`. The stamp is the first 12 hex characters
of the SHA-1 (Secure Hash Algorithm 1) of
`font-match:<region>:<family>:<weight>:<fontSizePx>:<source>`. The spec gate
refuses a `chosen` object whose stamp does not match, because a face typed by
hand is the guess the gate exists to refuse.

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
  "weightClass": "medium",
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
// crates/comp/src/font_fingerprint.rs:822-873 — the feature assignments
let stem_w = med(&stems);
let thin_w = med(&thins);
// ... advance, advTall, advX, advCV, gap, xRatio, and descRatio ...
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
    // ... x-range from columns with a longest vertical ink run >= cap * 0.5 ...
    let pad = round(cap_max * 0.5) as usize;
    Some(Iso {
        lines: keep_idxs.iter().map(|&i| ms[i].ln.clone()).collect(),
        x0: x0.saturating_sub(pad),
        x1: (x1 + pad).min(bin.w),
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
