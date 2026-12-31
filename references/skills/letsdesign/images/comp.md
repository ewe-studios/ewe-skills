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
and advances the build only when the gates pass. A **capture** is a rendered
screenshot of the built page. A **comp round** is the part of the build where
the user chooses the composition.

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

### The approved-comp record and its two hashes

The record path is a constant: `.impeccable/build/approved-comp.json`. The
record is written when the engine keeps a byte copy of the approved comp. The
writer reads the comp file, decodes it, computes two hashes, writes the byte
copy, and writes the record.

The record shape is:

| Field | Type | Rule |
|---|---|---|
| `comp` | String | The comp path exactly as the command received it |
| `pixelSha256` | String | SHA-256 of the dimensions plus the decoded RGBA bytes, in lowercase hexadecimal |
| `fileSha256` | String | SHA-256 of the raw file bytes, in lowercase hexadecimal |
| `copy` | String | `.impeccable/build/approved-comp.<ext>`; `<ext>` is the lowercased comp extension when it is alphanumeric, otherwise `png` |
| `at` | String | ISO (International Organization for Standardization) 8601 timestamp from `iso_now()` |

The two hashes answer different questions. `pixelSha256` is the identity the
user approved. `fileSha256` is the identity of the file on disk. A metadata-only
rewrite changes `fileSha256` and keeps `pixelSha256`.

The pixel hash input is `img.width` and `img.height` as `usize` little-endian
bytes, in that order, then `img.data` in row-major order with four bytes per
pixel: red, green, blue, and alpha. On a 64-bit build each dimension takes 8
bytes. The hash covers the decoded image, not the container.

The metadata claim has one limit. A metadata rewrite keeps `pixelSha256` only
when the decoder does not apply that metadata to the pixels. An embedded color
profile or an orientation tag can change the decoded pixels. In that case
`pixelSha256` changes too. The test covers a `tEXt` chunk, which does not change
the pixels.

A record is usable only when both `comp` and `pixelSha256` are strings. The
loader rejects any other shape. The record path is fixed. The copy path is
derived. `COPY_STEM` is `approved-comp`, and `BUILD_DIR` is `.impeccable/build`,
so the record and the copy use the same directory. The copy is a byte copy, not
a decoded and re-encoded image, so the copy keeps the same `fileSha256` as the
approved file.

In `restore-comp`, the edited file is named
`.impeccable/build/edited-comp-<first12>.<ext>`. `<first12>` is the first 12
hexadecimal characters of the current comp's pixel SHA-256, or `unreadable` when
the file cannot be decoded. The command loads the record, checks that the kept
copy still decodes to `pixelSha256`, moves the current edited file to that name,
and writes the kept copy back to the comp path. A successful restore returns
exit code 0. The command returns exit code 1 when the record is missing,
exit code 2 when the kept copy is damaged, and exit code 0 when the comp already
holds the approved pixels. The edited file is kept as evidence, not as a comp.
The engine never accepts the edited pixels.

### How the gate uses the record

The record alone enforces nothing. Every gate calls `issue` before it measures.
`issue` reads the comp named by the spec, computes its current pixel hash, and
compares that hash with the expected hash. This record guards the "edit the comp
until the build matches" path: `issue` compares the current pixel hash with the
recorded hash and refuses before it measures.

Three cases exist. With a record for this comp, the record's `pixelSha256` is the
expected value. The function also rejects a spec whose `compSha256` differs from
that record, so re-measuring an edited comp does not move the reference. Without
a record but with a spec hash, the spec's `compSha256` is the expected value.
With neither, the function returns `None`; there is no identity to check.

`build_issue` adds one more check for the build's own spec. It uses
`record_for(io, comp)` to test the spec's `comp` against the approved-comp
record. If the spec's comp has no matching record, but a record exists for
another comp, it refuses and names the approved comp. If the spec's comp has a
matching record, it proceeds to `issue`. The state's `comp` is checked by
`spec_refusal`, not by this function.

The comp comparison is a file comparison, not a pixel comparison. `same_file`
resolves both paths against the working directory. It compares the canonical
paths when both exist. If either path cannot be canonicalized, it compares the
path components. It does not compare pixels.

`spec_refusal` reads the build state. It returns `None` when the state names
another comp, so a mapping-only run is not guarded. When the state names this
comp, it checks the record or the previous spec hash before it keeps a new copy.

Verified against: `crates/comp-verbs/src/approved_comp.rs:34`, `:35`,
`:39-45`, `:52-58`, `:76-79`, `:89-107`, `:150-196`, `:214-216`, `:245-275`,
`:259-263`; `crates/comp-verbs/src/comp_spec.rs:19`.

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
- `EDGE_CONTACT_MIN = 0.35`. A raster `plate` or `image` region whose artwork
  reaches a box edge over at least 35 percent of that side, and whose box is
  not at the comp edge, is flagged `clipped`. The measure is in "Clipped
  artwork" below.
- The painted reading runs over a fixed 64 by 64 pixel window
  (`PAINTED_WINDOW = 64`). The window size on each axis is
  `min(64, dimension)` rounded down to an even number. A dimension below 2
  yields no window on that axis, so the crop has no painted reading. A crop
  smaller than a window uses one window of its even size and drops at most one
  odd row or column. Start positions on an axis run from 0 to
  `dimension - window` in steps of `max(window / 2, 2)` rounded down to even,
  and the last position `(dimension - window) & ~1` is added when the step does
  not land on it. Thus the stride is half a window, and the last window can
  overlap the one before it. Every start pair is read, and the reading with the
  highest `painted_score` wins; a tie keeps the earliest window. A window
  contributes a reading only when it keeps at least 64 samples AND
  `samples * 8 >= window_width * window_height` (at least half of the window's
  2 by 2 samples survive the `skip` filter).
- The `skip` predicate marks a crop pixel that another region owns. For the
  painted reading the measure passes a predicate that is true when the pixel's
  comp coordinate lies inside any raster region's pixel box (`plate`, `image`,
  or `texture`). The window skips a 2 by 2 sample when any of its four cells is
  skipped, and skips an 8 by 8 busy block when any of its 64 cells is skipped.
  Raster children are read by their plates, and a container is judged on the
  pixels between them.
- A window samples on a 2 by 2 box average, so comp grain averages out. It
  finds the ground tone as the most common 4-bit colour bin. It ranks the bins
  by count, descending. It finds the ink tone as the first bin in that order
  whose raw red, green, blue distance from the ground is more than 48 (strict
  `> 48`, not `>= 48`). The count `colours` is the number of distinct 4-bit
  bins more than 24 off the ground-to-ink line, with each bin holding at least
  `max(2, 0.002 * samples)`.
- The value `soft` is the share of pixels in busy 8 by 8 blocks whose luma sits
  strictly between 0.25 and 0.75 of the block range. The luma is
  `0.299 R + 0.587 G + 0.114 B`. The block range is the maximum luma minus the
  minimum luma in the block. A block is busy when its luma range is at least
  24. A busy block adds 64 pixels. With no busy block, `soft = 0`.
- A region reads painted when any clause holds: `colours >= 18` AND
  `soft >= 0.44`, or `colours >= 28` AND `soft >= 0.38`, or `colours >= 60`.
  A painted `text`, `control`, or `chrome` region is flagged, never silently
  refused.

Verified against: `crates/comp-verbs/src/comp_spec.rs:974-1015` (the ranked
ink search uses strict `> 48`, and the `soft` luma uses
`0.299 R + 0.587 G + 0.114 B`) and the `crates/comp-verbs/src/comp_spec.rs`
tests `flat_type_on_grained_ground_does_not_read_painted`,
`continuous_tone_crop_reads_painted_and_is_flagged_on_a_code_region`,
`a_painted_patch_reads_the_same_in_a_tight_box_and_a_generous_one`, and
`containers_flag_on_unmapped_painted_material_between_their_raster_children`.
No oracle golden carries a painted flag; these unit tests are the proof.

- The palette samples 5 dominant colors per region and for the whole comp with
  `dominant_colors(img, 5, 3)`. The algorithm is in "The palette" below.
- Region detail energy is the arithmetic mean of the 16 cells of
  `detail_grid(crop, 4, 4, 256)`, written as `round(mean, 4)`. The formula is in
  "Region detail energy" below.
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

### The palette

`palette_of(img)` calls `m::dominant_colors(img, 5, 3)`. The steps are:

1. Space and quantization. Build a 4096-bin histogram. A pixel contributes
   only when its alpha is at least 16. The bin key is the top 4 bits of red,
   green, and blue: `(R >> 4) << 8 | (G >> 4) << 4 | (B >> 4)`. Sampling
   visits every third pixel on both axes (`sample_step = 3`). Each bin count
   divides by the total sampled count, so the weights are fractions.
2. Candidate entries. Keep the bins whose normalized weight is above `0.0005`
   (0.05 percent). Sort them by weight descending. The sort is stable, so
   equal weights keep ascending bin-key order (red, then green, then blue).
3. Cluster seeding. Read each entry in that order. Take the bin centre as
   `(nibble * 16 + 8)` per channel and convert it to the CIE L*a*b* color space
   (standard red, green, blue linearization, D65 white point, then XYZ, then
   L*a*b*). Compare it to each existing cluster with the CIE76 color distance
   `deltaE`, the Euclidean distance in L*a*b*.
4. Clustering and tie-break. When the nearest cluster is closer than `14.0`,
   merge the entry into it. The merge is a weight-weighted average of the
   cluster's red, green, and blue centre and the entry's centre, and the
   cluster L*a*b* value is recomputed from the new centre. When no cluster is within
   `14.0`, the entry starts a new cluster. The nearest-cluster search keeps the
   first cluster on an exact distance tie, because the test is strict
   (`d < best_d`).
5. Ranking. Sort the clusters by weight descending. The sort is stable, so the
   earlier cluster wins an exact weight tie. Keep the first 5.
6. Coverage. The denominator is the sum of the kept cluster weights. Each
   cluster's coverage is `weight / denominator`, rounded to 4 decimals. When
   the denominator is 0, the coverage is 1. The hex value is `#rrggbb` from the
   cluster centre, with each channel rounded by the JavaScript `Math.round`
   rule and clamped to 0 through 255.

The per-region palette uses the region crop. The comp palette uses the whole
comp. Both use 5 colors and step 3.

### The standard red, green, blue to CIELAB rule

`rgb_to_lab` is defined in [metrics.md](metrics.md), section sRGB (standard
red, green, blue) to CIELAB, and in `crates/comp/src/metrics.rs`. It
linearizes each channel `c` in 0 through 255:

```text
c = c / 255
lin = c / 12.92                    when c <= 0.04045
lin = ((c + 0.055) / 1.055)^2.4    otherwise
```

It then applies the red, green, blue to XYZ matrix and divides X and Z by the
D65 white point `(0.95047, 1.0, 1.08883)`:

```text
X = (lin_r*0.4124 + lin_g*0.3576 + lin_b*0.1805) / 0.95047
Y =  lin_r*0.2126 + lin_g*0.7152 + lin_b*0.0722
Z = (lin_r*0.0193 + lin_g*0.1192 + lin_b*0.9505) / 1.08883
```

It applies `f(t)` and then returns L, a, and b:

```text
f(t) = t^(1/3)             when t > 0.008856
f(t) = 7.787 * t + 16/116  otherwise

L = 116 * f(Y) - 16
a = 500 * (f(X) - f(Y))
b = 200 * (f(Y) - f(Z))
```

The thresholds are `0.04045` for the sRGB linearization and `0.008856` for the
XYZ to Lab transfer. The distance is CIE76, the plain Euclidean distance in
L*a*b*.

Verified against: `crates/comp/src/metrics.rs:179-200` and
[metrics.md](metrics.md) section sRGB to CIELAB for the conversion;
`crates/comp/tests/parity.rs::dominant_colors_and_bands_parity`
(`dominant_colors(img, 6, 3)` for `comp.png` and `sample.png` against
`crates/comp/tests/golden/parity.json`) for the cluster centres; and
`tests/oracle/golden/comp-spec-regions.json` for the comp and per-region
palettes at 5 colors and step 3.

### Region detail energy

`energy_of(img)` computes `detail_grid(img, 4, 4, 256)` and returns the
arithmetic mean of its 16 cells. The grid steps are:

1. Resize the crop to work width 256 and height
   `max(4, round(crop.height / crop.width * 256))`. Convert to gray by
   compositing over white (alpha blend) and applying Rec.709 luma
   `0.2126 R + 0.7152 G + 0.0722 B`, stored as a 32-bit float.
2. For each interior pixel `(x, y)` with `1 <= x < width - 1` and
   `1 <= y < height - 1`, find the cell column
   `cx = min(3, floor(x / width * 4))` and the cell row
   `cy = min(3, floor(y / height * 4))`.
3. Measure the central difference on each axis:
   `gx = |I(x + 1, y) - I(x - 1, y)|` and
   `gy = |I(x, y + 1) - I(x, y - 1)|`. Add `gx + gy` to the cell sum and 1 to
   the cell count.
4. Divide each cell sum by its count. A cell with no pixels is 0.
5. The energy is the mean of the 16 normalized cells.

Verified against: `tests/oracle/golden/comp-spec-regions.json` (the
`detail.energy` values 39.1367, 38.5615, and 32.0304 for `comp.png`) and
`crates/comp/tests/parity.rs::dominant_colors_and_bands_parity` (the
`detail_grid` cell values at 12 by 8 and work width 512 against
`crates/comp/tests/golden/parity.json`).

### Clipped artwork

`artwork_touches_edges(crop, 0.35, 2, Some(page_ground))` measures contact.
"Artwork" is an ink pixel: a pixel whose gray, `0.299 R + 0.587 G + 0.114 B`,
differs from the page ground by more than `60.0`. The page ground is
`median_gray(comp)`: the median of the comp's gray values, sampled with a
stride of `max(1, floor(pixel_count / 6000))`, so the ground is the page, never
the crop.

For each side, the measure uses a band 2 pixels wide. It marks each row (for
left and right) or column (for top and bottom) that holds at least one ink
pixel in that band. It finds the longest consecutive run of marked rows or
columns, divided by the side length. The side is in contact when that fraction
is at least `0.35`.

The comp edge is excluded after the measure. For a region with crop origin
`px_x, px_y` and size `px_w, px_h` on a comp `width` by `height`, a side is at
the comp edge when:

- left: `px_x <= 1`;
- top: `px_y <= 1`;
- right: `px_x + px_w >= width - 1`;
- bottom: `px_y + px_h >= height - 1`.

Contact on such a side is ignored, because the page cropping artwork at the
frame is not a clipped plate. The check runs only for raster kinds, skips
`texture` regions, and skips any region with `bleed: true`. The spec records
the remaining side names in `clipped`.

Verified against: no test covers this measure directly. The source is
`crates/comp-verbs/src/comp_spec.rs:26`, `:150-200`, and `:694-714`.

### The snap boxes and the raster contract

`snap_box_to_ink` converts the fraction box to whole pixels before it crops:
`px_x = round(x * width)`, `px_y = round(y * height)`,
`px_w = round(w * width)`, and `px_h = round(h * height)`, each by the
JavaScript `Math.round` rule. It rejects a crop under 8 by 8 pixels, then calls
`r::crop(comp, px_x, px_y, px_w, px_h)`.

`r::clamp_rect(img, x, y, w, h)` is the shared raster contract:

1. Round `x`, `y`, `x + w`, and `y + h` separately with `Math.round`. The
   right and bottom edges round as edges, not the width and height. A
   fractional box can therefore differ by one pixel from
   `round(x) + round(w)`.
2. Clamp `x0 = round(x)` to `[0, image_width]` and `y0 = round(y)` to
   `[0, image_height]`.
3. Clamp `x1 = round(x + w)` to `[0, image_width]`, then raise it to at least
   `x0`. Clamp `y1 = round(y + h)` to `[0, image_height]`, then raise it to at
   least `y0`.
4. Return the whole-pixel rectangle `{ x: x0, y: y0, w: x1 - x0, h: y1 - y0 }`.
   The width and height are never negative.
5. `r::crop` applies `clamp_rect`, then allocates an image of
   `max(rect.w, 1)` by `max(rect.h, 1)` pixels and copies the `rect.w` by
   `rect.h` pixels. A zero-area rectangle therefore makes a 1 by 1 image that
   holds zeros, not an empty one.

`snap_preserving_ink` uses `clamp_rect` on the supplied fractions and on the
snapped fractions, without the earlier per-field rounds. The supplied box can
therefore differ by up to one pixel from the crop `snap_box_to_ink` used,
because `clamp_rect` rounds the right edge while `snap_box_to_ink` rounds the
width. The function counts the ink pixels inside `original`, and counts as lost
each one outside `keep`. The snap stands when `lost * 100 <= total * 5`; a
`total` of 0 passes. Otherwise the supplied span stands and step 11 rejects
the snap.

Verified against:
`crates/comp-verbs/src/comp_spec.rs::automatic_snap_preserves_separated_navigation_and_multiline_copy`
(a separated two-label crop rejects the snap, and a single label accepts it)
and `crates/comp/tests/parity.rs::raster_op_parity` (the exact `crop` pixel
CRC in `crates/comp/tests/golden/parity.json`). `clamp_rect` has no direct
unit test; `crop` exercises it through that cyclic redundancy check (CRC).

### Horizontal bands

`comp-spec` calls `m::horizontal_bands(comp, 128, 0.02)`. It keeps only the
bands whose `strength` is more than `0.2`. It writes each kept band as
`{"y": r4(b.y), "strength": r4(b.strength)}`.

`horizontal_bands` resizes the image to work width 128. It sets the work
height to `max(16, round((img.height / img.width) * 128))`. It computes the
mean colour of each work row. For each row after the first, it measures `d`,
the Euclidean distance in raw red, green, blue between this row mean and the
previous row mean. A row is an edge when `d > 18.0`. Its `y` is the work row
index divided by the work height. Thus `y` is a fraction of the work image,
not a comp pixel row. Its `strength` is `min(1.0, d / 120.0)`. Adjacent edges
closer than `min_gap = 0.02` merge. The stronger edge replaces the earlier
edge in the list. Each band is an edge between rows, not a band height.

`comp-diff` uses the same function with the same parameters:
`horizontal_bands(img, 128, 0.02)` on the comp and on the build. The diff
does not keep the `strength > 0.2` filter. It calls
`band_score(comp_bands, build_bands, 0.04)`.

Verified against: `crates/comp-verbs/src/comp_spec.rs:793-797` (the spec call
and the field mapping), `crates/comp/src/metrics.rs:448-490` (the edge,
strength, and merge rules), `crates/comp-verbs/src/comp_diff.rs:65-86` (the
diff call), and `tests/oracle/golden/comp-spec-regions.json` (the `bands`
array; `y` `0.0588` is work row 5 of 85 for a 768 by 512 comp).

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

### Aspect, orientation, and the plate path

A region's `aspect` is `r4(px.w / px.h)`. It divides the whole-pixel region
width by the whole-pixel region height. `r4` rounds to 4 decimals. The
top-level `aspect` is `r4(comp.width / comp.height)`.

`orientation` is `"landscape"` when `comp.width >= comp.height`. Otherwise it
is `"portrait"`. There is no square value. An equal width and height is
landscape.

The `plate` field is a string on each raster region (`plate`, `image`,
`texture`). It is `null` on every other region. The default path is
`assets/plates/<id>.png`. The measure makes it by joining `PLATES_DIR`
(`assets/plates`) with `<id>.png`. A region in the regions file can supply its
own `plate` string to override the default. The default path is
project-relative and uses forward slashes. A supplied `plate` string is used
as written.

The plate saves at that path. A non-texture plate must be at least
`min(1536, region_px_w * 1.5)` pixels wide. The plates gate refuses a smaller
file. A texture is exempt from the width rule. A comp crop is never the plate.
The crop is only the reference. The plate is generated from the crop at asset
resolution, with the UI text removed.

Verified against: `crates/comp-verbs/src/comp_spec.rs:741, 806-807` (region
and top-level `aspect`; `orientation`),
`crates/comp-verbs/src/comp_spec.rs:753-763` (the `plate` field, the default
path, and `null` for non-raster), and
`crates/comp-verbs/src/build_phase.rs:651-668` (the plate width rule and the
comp-crop refusal). `tests/oracle/golden/comp-spec-regions.json` shows
`"plate": "assets/plates/art.png"`, `"plate": null` on semantic regions,
`"aspect": 1.5`, and `"orientation": "landscape"`.

### The optional region fields

The measure writes these fields only when they apply. An absent field is not an
empty default.

| Field | Shape | When written |
|---|---|---|
| `flags` | Array of `{ "id": string, "message": string }` | Omitted when empty. |
| `surface` | `{ "flat": boolean, "rules": boolean }` | Only on `text`, `control`, and `chrome` regions. |
| `type` | Object, shape below | Only after `font-match` writes it. Absent by default. |

`flags` has two current ids. `painted-pixels` is written on a `text`,
`control`, or `chrome` region when its crop reads painted. `baked-composite`
is written on a raster region whose note describes a frame and view that are
one image. A flag is an observation for the plan review; it never refuses the
region.

`surface` describes the pixels a code region owns. The measure sets aside two
groups of pixels first:

- Every pixel inside a raster region's pixel box (`plate`, `image`, or
  `texture`).
- Every pixel inside another non-band region's pixel box when that box area
  is strictly less than this region's pixel box area. The test is
  `other.w * other.h < this.w * this.h`. The region does not set aside itself.

The measure skips every pixel in a set-aside box and keeps the remaining
pixels. `flat` is true when fewer than 2 percent of the kept pixels lie more
than 32 from the main tone. The test is
`count < 0.02 * kept`. The colour distance is the Euclidean distance in raw
red, green, blue, each channel 0 through 255. It is not the CIE76 distance.
The main tone is the arithmetic mean colour of the pixels in the most common
4-bit bin. It is not the bin centre.

`rules` is true when either clause holds:

- The box is at most 6 pixels on its short side: `min(width, height) <= 6`.
- The region has at least one ink pixel, and at least 80 percent of its ink
  pixels are on a straight run.

The ink predicate is the same raw red, green, blue distance: a pixel is ink
when its distance from the main tone is more than 32. A pixel is on a
straight run when its horizontal contiguous ink run is at least 12 pixels AND
its vertical contiguous ink run is at most 6 pixels, OR its vertical run is
at least 12 pixels AND its horizontal run is at most 6 pixels. The runs cover
the whole crop.

When no pixel is kept, `flat` is true and `rules` is the short-side clause. A
raster region and a `band` have no `surface` field.

Verified against: `crates/comp-verbs/src/comp_spec.rs:527-555` (`surface_of`,
including the raw red, green, blue distance and the run test) and
`crates/comp-verbs/src/comp_spec.rs:561-574` (the set-aside predicate; raster
boxes and smaller boxes). The test
`surface_separates_grounds_and_rules_from_marks` pins a hairline rule, a panel
with a smaller text child, a curved mark, and a box under 6 pixels.

`type` is absent until `font-match --measure` writes it. The shapes are:

| State | `type` object |
|---|---|
| No lettering | `{ "comp": null, "measuredAt": "<ISO 8601 timestamp>", "note": "no separable lettering in the crop; size by the region box" }` |
| Measured lettering | `{ "comp": <compact fingerprint>, "widthClass": <string>, "weightClass": <string> }` |
| Ranked face | The measured object plus `"chosen": { "family": <string>, "weight": <number>, "fontSizePx": <integer>, "source": <string>, "stamp": <12 hex characters> }` |

The compact fingerprint has exactly 16 keys: `lines`, `glyphs`,
`capHeightPx`, `inkIsDark`, `allCaps`, `advance`, `advTall`, `advX`, `gap`,
`xRatio`, `stemW`, `contrast`, `serif`, `densTall`, `densX`, and `weight`.
`source` is `index`, `shortlist`, or `catalog`. The rendered rank path adds
`chosen.fp`, the compact fingerprint of the winning specimen. The no-browser
catalog path adds `"estimatedSize": true`.

`compSha256` is a top-level string field in the spec, next to `comp`. It is not
inside a region. `comp-spec` writes it after measurement. The value is the
SHA-256 (Secure Hash Algorithm 256) of the width as little-endian bytes, then
the height as little-endian bytes, then the RGBA bytes. The spec path is
`.impeccable/build/spec.json`.

Verified against: `crates/comp-verbs/src/comp_spec.rs:527-583` (`surface` and
`flags`), `crates/comp-verbs/src/comp_spec.rs:1362-1363` (`compSha256`),
`crates/comp-verbs/src/font_match.rs:311-330` (compact keys),
`crates/comp-verbs/src/font_match.rs:466-490` (measure shapes), and
`crates/comp-verbs/src/font_match.rs:568-580, 700-710` (`chosen` shapes). The
region tests in `crates/comp-verbs/src/comp_spec.rs` pin the `surface` and
`flags` shapes.

## The `regionsSource` record and its digest

`comp-spec --regions <file>` produces the measured spec. It also records the
regions input as `spec["regionsSource"]`. The record has two fields: `path` and
`sha256`.

The producer reads the file as text, parses it as JSON, and computes the digest
over the exact bytes that it read. The spec receives the record after the comp
hash is set.

The rules are:

| Field | Rule |
|---|---|
| `path` | The exact string passed to `--regions`; it is not canonicalized and not resolved to an absolute path |
| `sha256` | Lowercase hexadecimal SHA-256 of the exact bytes read from that file, before JSON parsing |

The digest covers the file bytes, not the parsed JSON. A whitespace change or a
key-order change produces a different digest even when the parsed value is the
same. A changed string value also changes the digest. A change to the file after
the spec is written does not change the recorded digest by itself. The record
says what the spec measured, not what the file contains now.

The file is read with `read_to_string`, so it must be valid UTF-8. A non-UTF-8
file fails before the spec is written. The path is resolved against the working
directory for the read, but the record stores the argument text. A relative
argument therefore records a path that is relative to the working directory at
the time of the read.

The build-phase gates verify the record. `region_source_issue` reads the file at
`regionsSource.path`, hashes the current bytes, and compares the hash with
`regionsSource.sha256`. The `spec` and `plates` gates call this check. A changed
or missing regions file fails the gate. This is how the record closes the reuse
path. It guards the "reuse a spec from another regions file" path.

The default spec path is `.impeccable/build/spec.json`, and the build directory
is `.impeccable/build`.

Verified against: `crates/comp-verbs/src/comp_spec.rs:19-20`, `:1111-1120`,
`:1313-1319`, `:1362-1363`, `crates/comp-verbs/src/build_phase.rs:434`, `:615`.

## The build state at `.impeccable/build/state.json`

The build state is the phase machine's runtime record. Its path is derived from
the build directory: `.impeccable/build/state.json`.

A new state has this shape:

| Field | Type | Meaning |
|---|---|---|
| `tool` | String | Always `build-phase` |
| `version` | Integer | State format version, currently `2` |
| `startedAt` | String | ISO 8601 timestamp |
| `comp` | String or null | Path to the approved comp, when the build has one |
| `direction` | String or null | Seed reference or `none` |
| `breakpoint` | String or null | Viewport size such as `1440x900`; from the comp dimensions when `--comp` is given |
| `artifact` | String or null | The entry file to capture, when given |
| `phase` | String | The current phase |
| `phases` | Object | One entry for each of the eight phases |
| `finish` | Null or object | The finish record, when the build finishes |

`direction` is a seed reference: `seed:<16 lowercase hexadecimal characters>` or
`none`. The raw seed key is never stored. `breakpoint` is the string
`<width>x<height>`. When `--comp` is given and no breakpoint is given, the start
command loads the comp raster and builds the string from its width and height.

Each phase entry has seven fields. A new state writes them in this order:

| Field | Type | Initial value |
|---|---|---|
| `status` | String | `open` for the first phase, else `pending`; `skipped` for `comps` when the build starts with an approved comp |
| `openedAt` | String or null | ISO 8601 timestamp for the first phase, else `null` |
| `closedAt` | String or null | `null` |
| `attempts` | Integer | `0` |
| `notes` | Array | `[]`; each later note is `{ "at": <ISO 8601 string>, "text": <string> }` |
| `gate` | Object or null | `null`; after an advance, the gate record below |
| `forced` | Object or null | `null`; after a forced advance, the force record below |

The `phases` object has eight keys, in this order: `comps`, `spec`, `plates`,
`hero`, `sections`, `motion`, `responsive`, and `review`. The `phase` field
names the current one. A new state opens `comps` when no comp is given, and
opens `spec` when a comp is given.

The phase status is one of `pending`, `open`, `skipped`, or `closed`. The
`skipped` status is used for the `comps` phase when the build starts with an
already approved comp. The state adds a note: "started with an approved comp;
the comp round happened before this state (surface round or manual)".

The `gate` record is the gate result with the per-plate rows removed. It is an
object with these keys. `ok`, `reasons`, and `at` are always present. The other
keys appear only when the gate sets them:

| Key | Type | Rule |
|---|---|---|
| `ok` | Boolean | Whether the gate passed |
| `reasons` | Array of strings | Empty when the gate passed |
| `regionReasons` | Object | Region id to an array of reason strings; omitted when empty |
| `summary` | String | The one-line result; omitted when absent |
| `score` | Number | The overall score; omitted when absent |
| `verdict` | String | `match`, `drift`, `contradicted`, or `missing`; omitted when absent |
| `report` | String | Path to `<out_dir>/report.json`; omitted when absent |
| `sideBySide` | String | Path to the side-by-side image; omitted when absent |
| `worst` | Array of strings | Lowest-scoring regions, as text; omitted when empty |
| `worstIds` | Array of strings | Their ids; omitted when empty |
| `worstCrops` | Array of objects | Each is `{ "id": string, "verdict": string, "score": object, "file": string }`; omitted when empty |
| `advisories` | Array of strings | Omitted when empty |
| `regionVerdicts` | Object | Region id to verdict; omitted when empty |
| `approved` | String | The approved comp path; omitted when absent |
| `error` | Boolean | `true`; omitted otherwise |
| `at` | String | ISO 8601 timestamp of the recording |

The `forced` record appears only after `advance --force` closes a failed gate.
It has three keys: `at` (ISO 8601 string), `reason` (the reason string, or
`null` when the command gave none), and `reasons` (the array of gate reasons
that the force waived). A force needs a reason that quotes the user, so a
normal forced record carries a string.

Verified against: `crates/comp-verbs/src/build_phase.rs:178-210` (the new
state and the initial phase entry), `:266-310` (`Gate::record_json`),
`:2839-2943` (advance, the forced record, and the close), `:3595-3596` (the
note shape), and `tests/oracle/golden/build-phase-start-status.json` (every
phase entry with `attempts: 0`, `notes: []`, `gate: null`, and
`forced: null`).

The `comp` field is the build's reference. `build-phase start --comp <file>`
sets it to the argument string. When the command starts a comp round with
`--direction` and no `--comp`, the field is `null`. This field guards the
"measure a different file that looks like the comp" path. `spec_refusal`
requires the re-measured comp to be the state's comp, and `build_issue`
requires the spec to name the approved record's comp. The spec that the build
measures has these core fields:

| Field | Type | Meaning |
|---|---|---|
| `comp` | String | The comp path the spec measured |
| `compSha256` | String | The pixel hash of the decoded comp; the same value as `pixel_sha256` |
| `regionsSource` | Object | The `path` and `sha256` of the regions input |
| `regions` | Array | The measured regions, each with `id`, `kind`, `box`, and `px` |

The start command can add optional fields: `decisionComp` (the comp-round
decision reference), `capturePolicy` (the capture mode), and `sessionId` (the
session identity). These fields do not change the comp identity. When
`IMPECCABLE_NATIVE_CAPTURE` is `1`, `capturePolicy` is `native-html-v1`.

The state directory is runtime output. The writer keeps a `.gitignore` that
names `state.json` and leaves the rest of `.impeccable/build/` to the project.

Verified against: `crates/comp-verbs/src/build_phase.rs:38-40`, `:156`,
`:178-210`, `:192-196`, `:3479-3557`, `crates/comp-verbs/src/approved_comp.rs:214-216`.

## The `choice_stamped` rule

`choice_stamped` answers one question: does this `chosen` object carry the tag
that `font-match` writes? It does not prove who wrote the object. The check is a
SHA-1 (Secure Hash Algorithm 1) tag. The tag has 12 lowercase hexadecimal
characters.

The input is one string with this exact form:

```text
font-match:<region>:<family>:<weight>:<fontSizePx>:<source>
```

The hash runs over the UTF-8 (Unicode Transformation Format, 8-bit) bytes of
that string. The function takes no separator beyond the colons and adds no
trailing newline. The tag is the first 12 characters of the lowercase
hexadecimal digest. The template has no escaping. A family or source that
contains a colon makes the input ambiguous. The catalog family names and the
three source tags do not contain colons.

The comparison reads the stored `chosen` object, rebuilds the string, and
compares the tag with string equality. `font-match` writes this object at
`region.type.chosen` in the spec, and `build-phase` reads the lead region at
`/type/chosen`.

The fields are read as follows:

| Field | Rule |
|---|---|
| `region` | The region id argument; the lead text region id in the build gate |
| `family` | The `family` string; an absent value is `""` |
| `weight` | The JSON value as text; a number uses its JSON text, a string is unchanged, `true` and `false` become `true` and `false`, and null or absent becomes `undefined` |
| `fontSizePx` | The JSON value as text; the same rule as `weight` |
| `source` | The `source` string; an absent value is `""` |
| `stamp` | The stored tag; the function returns false when it is absent or not a string |

The build gate chooses the lead text region as the first text region with a
measured `type.comp`. If no text region is measured, the lead is the first text
region. The `source` tag has three values. `catalog` means there was no browser
and the catalog's nearest face was recorded. `index` means the catalog index
drove the ranking. `shortlist` means the built-in per-width list stood in. These
tags are the values that `font-match` writes into `chosen.source`.

An integral weight is stored as a JSON integer, so `700` is the text `700`, not
`700.0`. The writer turns an integral float into a JSON integer, and then
`fmt_num` returns that number text. The `fontSizePx` value is an `i64`, so it is
also integer text. The sentinel `undefined` can collide with a real string
`undefined`; the writer stores numbers for these two fields, so normal output
does not contain that string.

The build's spec gate uses the check when the lead has a measured `type.comp`
and a `chosen` object. A stamp that does not match fails the gate. If
`type.comp` is absent, a different reason fires first. The refusal message says:
the lead text region carries a "chosen" face that font-match did not write; a
face typed into spec.json is the guess this gate exists to refuse.

The tag is an identity check, not a security signature. The stamp guards the
"type a face into the spec" path. It proves that the fields hash to the stored
tag. It does not prove who wrote them, because anyone who can write the spec can
compute the tag. The gate closes accidental hand-editing and stale evidence. It
does not defend against a hostile writer.

Verified against: `crates/comp-verbs/src/font_match.rs:275-306`, `:567-574`,
`:702-715`, `crates/comp-verbs/src/util.rs:63-77`,
`crates/comp-verbs/src/build_phase.rs:498-520`.

## Diff a build

`comp-diff --comp <png> --build <png>` scores a build screenshot against the
comp and writes a report plus artifacts.

### Alignment

`align_build(comp, build, align)`:

- `stretch` resizes the build to the exact comp size.
- `cover` sets
  `s = max(comp.width / build.width, comp.height / build.height)`, resizes the
  build by `s`, then center-crops to the comp size. The crop origin is
  `((scaled.width - comp.width) / 2, (scaled.height - comp.height) / 2)`.
- `top` (default) scales to the comp width. When the width already matches, it
  keeps the build unchanged. Otherwise it resizes to
  `(comp.width, round(build.height / build.width * comp.width))`. When the
  scaled height is greater than the comp height, it crops from `(0, 0)` to the
  comp size. It therefore keeps the top and drops the bottom. When the scaled
  height equals the comp height, it returns the scaled image. When the scaled
  height is shorter, it makes a white comp-size image and blits the build at
  `(0, 0)`, so the pad is below.

### Resize, gray, and rounding

Every alignment and score resize calls `resize`. The function is defined in
[raster.md](raster.md) and restated in [metrics.md](metrics.md). The rules are:

- The target width and height round first, then clamp to at least 1:
  `dst_w = max(1, round(width))` and `dst_h = max(1, round(height))`. A target
  equal to the source size returns a clone.
- The scales are `sx = src_w / dst_w` and `sy = src_h / dst_h`.
- Area-average shrink applies only when `sx >= 1` AND `sy >= 1`. For output
  pixel `(x, y)`, the source box is `x0 = floor(x * sx)`,
  `x1 = min(src_w, max(x0 + 1, floor((x + 1) * sx)))`, `y0 = floor(y * sy)`,
  and `y1 = min(src_h, max(y0 + 1, floor((y + 1) * sy)))`. Each channel,
  including alpha, is the mean over that integer box divided by the pixel
  count.
- Every other case uses bilinear sampling. For output `(x, y)`,
  `fx = min(src_w - 1, (x + 0.5) * sx - 0.5)` and
  `fy = min(src_h - 1, (y + 0.5) * sy - 0.5)`. Then
  `x0 = max(0, floor(fx))`, `x1 = min(src_w - 1, x0 + 1)`, and `y0` and `y1`
  likewise. Set `wx = fx - x0` and `wy = fy - y0`. For each channel:
  `v = (p00*(1-wx) + p10*wx)*(1-wy) + (p01*(1-wx) + p11*wx)*wy`.
- Every stored channel uses `u8w`: truncate toward zero, then wrap modulo 256.
  It does not round and it does not saturate.

The gray conversion `to_gray` composites over white, then applies the
Rec. 709 luma. Let `a = alpha / 255`. For each channel `c`, compute
`c' = c * a + 255 * (1 - a)`. Then compute
`gray = 0.2126 * r' + 0.7152 * g' + 0.0722 * b'`, and store it as a 32-bit
float. The alpha channel does not enter the luma sum after the composite.

Verified against: `crates/comp/src/raster.rs:71-132`,
`crates/comp/src/metrics.rs:21-34`, `crates/comp/tests/parity.rs::raster_op_parity`
(the `resize_down` and `resize_up` CRCs in
`crates/comp/tests/golden/parity.json`), `crates/comp/tests/parity.rs::metrics_score_parity`
(the `gray.comp_toGray` CRC), and [metrics.md](metrics.md) sections Resize and
Gray.

### Best shift

`best_shift(comp, build, work_width=256)` resizes both to 256 wide, blurs with
radius 2, and searches the shift grid `[-m, -m/2, 0, m/2, m]` with
`m = max(2, round(ww * 0.04))`. It keeps the shift that beats the base score by
more than `0.01` and scales it back to comp pixels.

### The blur and shifted Structural Similarity Index Measure

`m::blur_gray(gray, r)` is a separable box blur. It uses radius `r` and a
window of `2 * r + 1`. Radius 0 or less returns a clone. It runs a horizontal
pass, then a vertical pass. Edge samples clamp (replicate): a tap outside the
image takes the nearest edge pixel on that axis. Every output divides by the
full window, so the replicated taps count and the window never shrinks. Each
pass stores a 32-bit float.

`m::ssim_shifted(a, b, dx, dy, win=8)` shifts image `a` against image `b` by
`(dx, dy)` and scores the overlap. It does not pad. Let
`w = a.width - |dx|` and `h = a.height - |dy|`. A `w` or `h` below `win`
returns `0.0`. The source offsets are `ax = max(0, -dx)`, `ay = max(0, -dy)`,
`bx = max(0, dx)`, and `by = max(0, dy)`. The function copies the overlap and
calls `ssim` on it. The `ssim` windows are non-overlapping `win` by `win`
blocks that start at the overlap origin and step by `win`. A trailing partial
block is dropped. `ssim` uses `c1 = (0.01 * 255)^2` and
`c2 = (0.03 * 255)^2`. It divides the window variance and covariance by
`win * win - 1`, takes the mean over all full windows, and returns `1.0` when
no full window exists.

Verified against: `crates/comp/src/metrics.rs:42-81` (blur),
`crates/comp/src/metrics.rs:84-154` (ssim and ssim_shifted),
`crates/comp/tests/parity.rs::metrics_score_parity` (the blur CRC and
structure scores), and [metrics.md](metrics.md) sections Gray and Structural
similarity.

### Score weights

`score_pair(a, b, kind)` mixes structure, color, detail, and bands.

| Kind | structure | color | detail | bands |
|---|---|---|---|---|
| `plate`, `image` | 0.25 | 0.2 | 0.5 | 0.05 |
| `texture` | 0.15 | 0.35 | 0.5 | 0.0 |
| `text` | 0.5 | 0.25 | 0.15 | 0.1 |
| `control` | 0.45 | 0.35 | 0.2 | 0.0 |
| other | 0.35 | 0.25 | 0.25 | 0.15 |

`comp.md` does not restate the score measures. They are defined in
[metrics.md](metrics.md) and in `crates/comp/src/metrics.rs`. `score_pair`
calls them with these fixed parameters:

- `structure_score(a, b, 256)`: resizes both images to 256 wide with
  `h = max(8, round((a.height / a.width) * 256))`, converts to gray, blurs
  with radius 2, and uses the SSIM window
  `win = clamp(floor(min(256, h) / 8), 2, 8)`. The shift search is
  `m = max(2, round(256 * 0.04)) = 10`, over `[-m, -m/2, 0, m/2, m]` on both
  axes. It returns the best score, clamped to 0 through 1.
- `color_score(a, b)`: `0.35 * histogram_intersection + 0.65 * palette_match`.
  The histogram has 4096 bins at 4 bits per channel and samples every second
  pixel (`sample_step = 2`). The palette match uses
  `dominant_colors(img, 6, 3)` and the CIE76 distance with a `25.0` falloff.
- `detail_score(a, b, 12, 8)`: both detail grids use work width 512 and a
  `12` by `8` cell grid. The cell floor is `1.5`. A cell is counted as added
  when `build > comp * 1.8` AND `build > 3.0`. The score is
  `max(0, raw - 0.5 * added_fraction)`.
- `horizontal_bands(img, 128, 0.02)` on each image, then
  `band_score(comp, build, 0.04)`: `0.6 * recall + 0.4 * precision`. A band
  matches when `|y_a - y_b| <= 0.04`.

The overall score is the weighted sum from the table, rounded to 4 decimals.

Verified against: `crates/comp-verbs/src/comp_diff.rs:65-86`,
`crates/comp/tests/parity.rs::metrics_score_parity`,
`crates/comp/tests/parity.rs::dominant_colors_and_bands_parity`, and
[metrics.md](metrics.md) sections Structure score, Color score, Detail score,
and Band score.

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

The report path is `<out_dir>/report.json`. The artifact names are fixed:

| Artifact | Path |
|---|---|
| Side by side | `<out_dir>/side-by-side.png` |
| Heatmap | `<out_dir>/heatmap.png` |
| Region pair | `<out_dir>/regions/<id>.png` |

The side-by-side and the heatmap use the aligned build, not the shifted build.
The global shift changes only the region crops.

#### The per-region object

Each entry of `regions` has this shape:

```json
{
  "id": "masthead",
  "x": 0.0,
  "y": 0.0,
  "w": 1.0,
  "h": 0.06,
  "kind": "chrome",
  "score": {
    "overall": 0.8167, "structure": 0.9826, "color": 0.7489,
    "colorIntersection": 0.7389, "paletteMatch": 0.7544,
    "detail": 0.5422, "detailRaw": 0.5422, "detailAdded": 0,
    "bands": 1
  },
  "verdict": "match",
  "inkBox": {
    "comp": { "x": 0, "y": 0, "w": 768, "h": 102 },
    "build": { "x": 0, "y": 0, "w": 768, "h": 102 }
  },
  "offset": { "dx": 0, "dy": 0 }
}
```

`x`, `y`, `w`, and `h` are the region box as fractions of the comp, 0 through
1. `kind` is the region kind string, or `null`. `score` is the score object.
In the base comp-diff report, `verdict` is `match`, `drift`, `contradicted`, or
`missing`. A responsive gate report can also write `displaced`.

After gate interpretation, a region can also gain `blocking` (Boolean or
`null`), `blockingReasons` (array of strings), and `rawVerdict` (the pre-gate
verdict). A responsive report can also add `verdictReason` (string) and
`displacement`
(`{ "dx": number, "dy": number, "visible": number, "inferred": boolean,
"unit": "capture px" }`). The displacement `dx` and `dy` are in capture pixels.

`inkBox` holds the ink bounds of the comp crop and of the build crop. Each side
is `{ "x", "y", "w", "h" }` in whole crop pixels, or `null`. The measure makes
a gray copy with the Rec. 709 luma. It samples the ground as the median gray
with a stride of `max(1, pixel_count / 4000)`, and a median of 0 becomes 255.
A pixel is ink when its gray differs from the ground by more than 48.0. The box
starts at the smallest ink column and row and ends at the largest. `w` and `h`
are inclusive counts: `w = x1 - x0 + 1` and `h = y1 - y0 + 1`. When no pixel is
ink, the side is `null`. The coordinates are crop-local, not comp pixels. The
build crop is the crop the engine read at the recorded `offset`.

`offset` is the shift that the build crop was read at. It is not an independent
per-region search. Every region starts with the global `best_shift` from the
whole aligned build. `best_shift` resizes both images to 256 wide, blurs with
radius 2, and searches the grid `[-m, -m/2, 0, m/2, m]` on both axes with
`m = max(2, round(256 * 0.04)) = 10`. It accepts a shift only when its
Structural Similarity Index Measure (SSIM) score beats the unshifted score by
more than 0.01, and it scales the accepted shift back to comp pixels. When the
global shift is nonzero, the engine also scores the region crop without the
shift. A region records `{ "dx": 0, "dy": 0 }` and uses the unshifted crop when
that crop has a higher overall score AND its verdict is `match`. Every other
region records the global shift. Thus `offset` is either the global
`best_shift` or `(0, 0)`. It is never a third value.

`interpretation` is not a per-region field. It is a top-level string that names
the gate that wrote the report: `"hero-gate"` or `"responsive-gate"`. When
measurements ran, the same top-level object also has `rawReport`, the path to
`<out_dir>/raw-report.json`. It always has `measurementsAvailable`, true for a
gate report and false when the measurements could not run, and `gate`
`{ "ok", "reasons", "advisories", "unscopedReasons" }`. The raw report is the
untouched comp-diff report, written before the gate changes a verdict.

Verified against: `crates/comp-verbs/src/comp_diff.rs:296-301` and `:436-449`
(the per-region writer), `crates/comp/src/hero.rs:23-77` (`InkBox` and
`ink_box`), `crates/comp-verbs/src/comp_diff.rs:175-201` (`best_shift`),
`:343-385` (the global shift and the unshifted fallback),
`crates/comp-verbs/src/build_phase.rs:2310-2329` and `:2354-2377`
(`interpretation`, `rawReport`, and `measurementsAvailable`), and
`tests/oracle/golden/comp-diff-json.json` (the three region objects with
`inkBox` and `offset`). The tests
`crates/comp-verbs/src/comp_diff.rs::unmoved_header_is_not_dragged_by_the_body_shift`
and `::displaced_region_keeps_the_shifted_reading` pin the two offset cases.

#### Artifact layout and labels

All labels use the built-in 5 by 7 bitmap font from `crates/comp/src/raster.rs`.
A glyph is `7 * scale` pixels high. An unknown character draws as `?`. A label
pads its text by `pad` pixels on each side and fills its background first.

| Artifact | Text | Position | `scale` | `pad` | Foreground | Background |
|---|---|---|---|---|---|---|
| Heatmap | `DIFF: RED = DIFFERS FROM COMP` | `(12, 12)` | 2.0 | 4.0 | white, alpha 255 | black, alpha 220 |
| Side by side | `COMP` | `(48, 44)` | 2.0 | 4.0 | white, alpha 255 | black, alpha 220 |
| Side by side | `BUILD <LABEL>` | `(48 + a.width + 24, 44)` | 2.0 | 4.0 | white, alpha 255 | black, alpha 220 |
| Side by side | `OVERALL n%  STRUCT n%  COLOR n%  DETAIL n%  BANDS n%` | `(48, out.height - 40)` | 2.0 | 4.0 | white, alpha 255 | verdict colour |
| Region pair | `<ID>  COMP` | `(12, 12)` | 2.0 | 4.0 | white, alpha 255 | black, alpha 220 |
| Region pair | `BUILD  <VERDICT> <pct>%<gate label>` | `(12 + a.width + 16, 12)` | 2.0 | 4.0 | white, alpha 255 | verdict colour |

The position is the top-left corner of the label background. The text starts
`pad` pixels inside that corner. The verdict colour is `[40, 160, 80, 255]` for
`match`, `[220, 160, 30, 255]` for `drift`, and `[200, 40, 40, 255]` for every
other verdict. `<ID>` is
uppercased. `<LABEL>` is uppercased. `<pct>` is the overall score times 100,
rounded to 0 decimals. The gate label is ` / BLOCKING` when the gate marks the
region `blocking: true`, ` / NONBLOCKING` when it marks it `false`, and
` / CHECK GATE` when the gate row has no `blocking` key. It is empty when no
gate row is passed.

The side-by-side layout constants are: gap 24, pad 48, and target width
`min(comp.width, 1400)`. The comp is fitted to that width with no upscale, and
the build resizes to the fitted comp width and height. The canvas is
`a.width * 2 + gap + pad * 2` wide and `a.height + pad * 2 + 24` high. Its
background is `[24, 24, 28, 255]`. The two images blit at `(pad, pad + 24)` and
`(pad + a.width + gap, pad + 24)`. The 24-pixel top band holds the labels.

The region-pair layout constants are: gap 16, pad 12, and maximum size 700. The
comp crop is fitted inside 700 by 700 with upscale allowed, and the build crop
resizes to the fitted width and height. The canvas is
`a.width * 2 + gap + pad * 2` wide and `a.height + pad * 2 + 30` high. Its
background is `[24, 24, 28, 255]`. The two images blit at `(pad, pad + 30)` and
`(pad + a.width + gap, pad + 30)`. The 30-pixel top band holds the labels.

The heatmap label is drawn after the heatmap resizes to the comp size, so its
position is in comp pixels. The heatmap itself is the build image at the map
size, then resized to the comp size.

Verified against: `crates/comp-verbs/src/comp_diff.rs:453-548` (the label
colours and every render function), `:558-585` (the artifact paths and the
region files), `crates/comp/src/raster.rs:135-141` (`fit`), `:247-262`
(`draw_label`), and `:265-266` (the 5 by 7 bitmap font with the `?` fallback).
No oracle golden carries the artifact pixels; the render functions are the
authority.

## The `diff_map` at 384 wide

`diff_map` makes a grayscale difference image from two images. At its call sites
in `comp-diff` and in the parity test, the work width is 384. The first argument
supplies the aspect ratio, and both images resize to it. The comp-diff call
passes the comp as the first argument and the build as the second, so the map
follows the comp aspect ratio. The height is at least 8.

The input image is an RGBA8 raster with four bytes per pixel in row-major order.
The source type has `width`, `height`, and `data` fields; `width` and `height`
are `usize`, and `data` is `Vec<u8>`.

The definition at 384 wide is:

| Step | Rule |
|---|---|
| Width | `work_width = 384` samples |
| Height | `max(8, round((img_a.height / img_a.width) * 384))` samples |
| Resize | Both images resize to the same width and height; area averaging when shrinking, bilinear when growing |
| Pixel value | `min(1.0, sqrt(dr^2 + dg^2 + db^2) / 200.0)` as a 32-bit float, where `dr`, `dg`, and `db` are the red, green, and blue channel differences in the range 0 through 255 |
| Alpha | Ignored |
| Blur | One box-blur pass with radius 1 |
| Output | `Gray { width: 384, height: h, data: Vec<f32> }` |

The resize function uses area averaging when both axes shrink. Otherwise it uses
bilinear interpolation. Both images use the same target size, so the comparison
is per sample. The divisor `200.0` is a fixed normalization. A channel distance
of 200 or more maps to 1.0. The largest possible RGB distance is
`sqrt(3 * 255^2) = 441.7`, so the quotient can exceed 1.0 and the
`min(1.0, ...)` clips it.

The heatmap draws over the build, not the comp. It resizes the build to the map
size, dims a pixel when `d < 0.12`, and blends a pixel toward red when
`d >= 0.12`. The values `0.12` and `0.5` are fixed display constants. The code
gives no further derivation for them. At `d < 0.12`, the pixel is dimmed:
red = `r * 0.55 + 255 * 0.45 * 0.2`, green = `g * 0.55`,
blue = `b * 0.55`, where `r`, `g`, and `b` are the current build pixel channels,
and each result is truncated to `u8`. At `d >= 0.12`,
`alpha = min(1, (d - 0.12) / 0.5)`, and each channel blends to the target
`(235, 40, 40)`: red = `r * (1 - alpha) + 235 * alpha`,
green = `g * (1 - alpha) + 40 * alpha`, and
blue = `b * (1 - alpha) + 40 * alpha`. After the blend, the heatmap resizes the
result to the comp size and adds the label.

The parity test treats the CRC-32 (Cyclic Redundancy Check, 32-bit) of the
`f32` data as the contract. The CRC must equal the pair's golden `diffMapCrc`.
A CRC is not a direct bit comparison, but a mismatch is a parity failure. The
test is exact in the CRC sense: a change to the resize path, the channel
arithmetic, the divisor 200, or the blur radius breaks the golden CRC.

The diff map is a separate measurement layer. It does not feed the approved-comp
record, the build state, the regions-source record, or the choice stamp. It
compares the comp and the build, and the parity test pins its output. The comp
is always the fixed reference.

Verified against: `crates/comp/src/raster.rs:11-16`, `:71-132`,
`crates/comp/src/metrics.rs:419-436`, `crates/comp-verbs/src/comp_diff.rs:493-514`,
`crates/comp/tests/parity.rs:99-100`, `crates/comp/tests/golden/parity.json`
(`diffMapCrc`).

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

### Visual comparison acceptance gate

Enforce this hard gate on every visual comparison against a reference image:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent SSIM difference (`SSIM >= 0.99`).
- Enforce these thresholds by default so any capture with `DiffPct >= 1.0%` or `SSIM < 0.99` fails automatically.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap alongside the comparison report.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

### The spec gate refusals

`gate_spec` checks in this order. It returns on the first failing group.

1. No spec at `.impeccable/build/spec.json`.
2. An approved-comp issue: the spec names a comp with no kept record while
   another comp is approved; the comp pixels differ from the kept record; the
   spec `compSha256` differs from the approved pixel hash; or, with no kept
   record, the comp pixels differ from the spec `compSha256`.
3. `draft: true`.
4. Invalid region source evidence: `regionsSource.path` is missing, or the file
   at that path changed or is missing against `regionsSource.sha256`.
5. `regions` is empty.
6. Malformed regions. The gate collects every failure in region order:
   - the kind is missing or is not one of `plate`, `image`, `texture`, `text`,
     `control`, `chrome`, `band`;
   - a `band` has no note, or its trimmed note is under 8 characters;
   - `px.w` or `px.h` is under 1 comp pixel.
7. Every region is a `band`.
8. The spec `comp` path differs from the build state `comp` path.
9. A raster region has a non-empty `clipped` list. The gate collects one
   reason per region.
10. Text measurement. When at least one `text` region exists:
    - when no text region has a non-null `type`, the gate refuses;
    - the gate sorts the text regions by descending cap height. The cap is
      `type.comp.capHeightPx`, or `px.h * 0.4` when no measurement exists. The
      lead is the first region with a non-null `type.comp`; when none exists,
      the lead is the first text region;
    - the lead has no `type`: refuse;
    - else the lead has `type.comp` but no `type.chosen`: refuse;
    - else the lead has both but `choice_stamped` fails: refuse;
    - when no reason exists yet, any other text region with a null `type`:
      refuse.
11. Otherwise the gate passes.

Verified against: `crates/comp-verbs/src/build_phase.rs:424-527` and
`crates/comp-verbs/src/font_match.rs:286-295` (`choice_stamped`).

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

The gate evidence is `<out_dir>/report.json`. It always has `interpretation`
and `measurementsAvailable`. `interpretation` is `"hero-gate"` or
`"responsive-gate"`; it names the gate and is not a per-region field. When
measurements ran, the report is the comp-diff report plus `rawReport` and
`gate`. `rawReport` is `<out_dir>/raw-report.json`, the untouched comp-diff
report written before the gate changes a verdict. `measurementsAvailable` is
`true` in a gate report and `false` when the measurements could not run.
`gate` is `{ "ok": boolean, "reasons": string[], "advisories": string[],
"unscopedReasons": string[] }`.

The per-region objects and their `inkBox` and `offset` rules are in
"Artifacts" above. The compact summary is:

```text
COMP-DIFF [hero] overall 71% (drift) structure 82% color 74% detail 55% bands 68%
PALETTE comp #f7e8e8(62%) ...
REGION masthead drift 78% ...
WORST title (contradicted, 41%); ...
OPEN the side-by-side and the worst region pairs before deciding anything.
```

Verified against: `crates/comp-verbs/src/build_phase.rs:2310-2329` (the
`{phase}-gate` value, `rawReport`, and the report write),
`:2354-2377` (`measurementsAvailable` and the `gate` object), `:1639-1642`
(the unavailable report with `measurementsAvailable: false`), and
`crates/comp-verbs/src/build_phase/integrity_tests.rs:603, 619` (the
`responsive-gate` value).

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
// crates/comp/src/metrics.rs:254-310 — dominant_colors (palette)
pub fn dominant_colors(img: &Image, k: usize, sample_step: usize) -> Vec<DominantColor> {
    let hist = color_histogram(img, sample_step);
    let mut entries: Vec<(usize, f64)> = Vec::new();
    for (i, &v) in hist.iter().enumerate() {
        if (v as f64) > 0.0005 {
            entries.push((i, v as f64));
        }
    }
    entries.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap()); // stable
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
            if d < best_d { best_d = d; best_i = Some(ci); }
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
    clusters.sort_by(|a, b| b.w.partial_cmp(&a.w).unwrap()); // stable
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

// crates/comp/src/metrics.rs:203-228 — color_histogram (4 bits/channel)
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
        for b in bins.iter_mut() { *b = (*b as f64 / n) as f32; }
    }
    bins
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:144-149 — energyOf
fn energy_of(img: &Image) -> f64 {
    let g = m::detail_grid(img, 4, 4, 256);
    let s: f64 = g.cells.iter().map(|&v| v as f64).sum();
    s / g.cells.len() as f64
}
```

```rust
// crates/comp/src/metrics.rs:355-382 — detail_grid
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
// crates/comp-verbs/src/comp_spec.rs:431-516 — painted reading
pub struct PaintedPixels { pub colours: usize, pub soft: f64 }

pub const PAINTED_CLAUSES: [(usize, f64); 3] = [(18, 0.44), (28, 0.38), (60, 0.)];

pub const PAINTED_WINDOW: usize = 64;

pub fn painted_pixels(img: &Image, skip: &dyn Fn(usize, usize) -> bool) -> Option<PaintedPixels> {
    painted_pixels_window(img, skip, PAINTED_WINDOW)
}

pub fn painted_pixels_window(img: &Image, skip: &dyn Fn(usize, usize) -> bool, win: usize) -> Option<PaintedPixels> {
    let starts = |n: usize| -> Vec<usize> {
        let w = win.min(n) & !1;
        if w == 0 { return vec![]; }
        let mut v: Vec<usize> = (0..=(n - w)).step_by((w / 2).max(2) & !1).collect();
        if *v.last().unwrap() != (n - w) & !1 { v.push((n - w) & !1); }
        v
    };
    let (ww, wh) = (win.min(img.width) & !1, win.min(img.height) & !1);
    let score = painted_score;
    let mut best: Option<PaintedPixels> = None;
    for &y in &starts(img.height) { for &x in &starts(img.width) {
        let Some(p) = painted_window(img, skip, x, y, ww, wh) else { continue; };
        if best.as_ref().map_or(true, |b| score(&p) > score(b)) { best = Some(p); }
    }}
    best
}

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
// crates/comp/src/raster.rs:47-68 — clamp_rect and crop
pub fn clamp_rect(img: &Image, x: f64, y: f64, w: f64, h: f64) -> Rect {
    let iw = img.width as f64;
    let ih = img.height as f64;
    let x0 = 0f64.max(iw.min(round(x)));
    let y0 = 0f64.max(ih.min(round(y)));
    let x1 = x0.max(iw.min(round(x + w)));
    let y1 = y0.max(ih.min(round(y + h)));
    Rect { x: x0 as usize, y: y0 as usize, w: (x1 - x0) as usize, h: (y1 - y0) as usize }
}

pub fn crop(img: &Image, x: f64, y: f64, w: f64, h: f64) -> Image {
    let r = clamp_rect(img, x, y, w, h);
    let mut out = Image::new(r.w.max(1), r.h.max(1));
    for yy in 0..r.h {
        let src = ((r.y + yy) * img.width + r.x) * 4;
        let dst = yy * out.width * 4;
        out.data[dst..dst + r.w * 4].copy_from_slice(&img.data[src..src + r.w * 4]);
    }
    out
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
