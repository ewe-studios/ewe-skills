# Source pixels

`source-pixels.md` holds the transformed-copy test. It detects when a plate is
really the comp crop resampled, not a clean production asset.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/source_pixels.rs`.

## When to use

Use this test in the plates gate to refuse a crop of the comp masquerading as a
plate. It is a conservative copy signal.

Do not use it as provenance proof for arbitrary transforms. It answers one
question: do near-identical registered pixels match after resampling and a
small translation? Flat fields are not sufficient evidence of common origin.

## The test

```text
is_transformed_copy(reference, candidate) -> bool
```

1. Refuse when either image is under 16 by 16 pixels.
2. Refuse when the aspect ratios differ by more than 3 percent:

```text
|(ref_w / ref_h) / (cand_w / cand_h) - 1| > 0.03
```

3. Reduce both to a working size of `w = 32` wide and
   `h = clamp(round(32 / ratio), 16, 64)` tall with area averaging. A source
   smaller than the working size resizes with the standard bilinear resize
   instead.
4. Smooth both with a small low-pass filter: a 3 by 3 kernel with weights
   `[1, 2, 1]` per axis, divided by 16. This removes phase differences at hard
   edges.
5. Search a bounded fractional shift. For `sy` and `sx` from -8 through 8, in
   steps of 1 eighth of a pixel, sample the candidate at
   `(x + sx/8, y + sy/8)` with bilinear interpolation. The search spans plus or
   minus one full pixel.
6. Over the interior pixels (2 through `w-2` and 2 through `h-2`), accumulate
   per red, green, and blue channel: the sums, the sums of squares, the cross
   product, and the squared error.
7. Skip a shift when either variance is too low:

```text
va / n < 324.0  or  vb / n < 324.0
```

The value `324` is 18 squared. A flat field under this variance cannot prove
common origin.

8. Compute the correlation and the root mean square error:

```text
correlation = covariance / sqrt(va * vb)
rms_error   = sqrt(error / n)
```

9. Return true only when `correlation >= 0.995` and `rms_error <= 7.0`.

The residual allowance is 7 out of 255 per channel after registration. That is
the conservative copy signal. A recolor that shifts one channel by 25 fails, as
does a stretched image, independent pixels, and two identical flat fields.

## Why these steps

- Area averaging removes aliasing before comparing different sizes. Bilinear
  resize alone samples high-frequency edges differently after a roll.
- The small low-pass filter removes residual phase differences at hard edges.
- The comparison skips the untouched outer margin.
- The correlation floor 0.995 and the 7 unit residual are the source's
  constants. Do not change them.

## In the plates gate

The plates gate runs two refusals for a non-texture plate:

1. `is_transformed_copy(raw_region, plate)` or
   `is_transformed_copy(reference, plate)` matches. The plate is the comp crop
   and fails.
2. `structure_score(raw_region, resized_plate) >= 0.95` also fails: a resample
   of the same pixels reads as a copy even when the transform test does not
   trigger.

A crop of the comp is never a plate. Regenerate the plate from the crop as
reference, never from the crop as the asset.

## Invariants

- The correlation floor is 0.995.
- The residual allowance is 7 per channel out of 255.
- The variance floor is 324.
- The aspect ratio gate is 3 percent.
- A crop of the comp is never a shipping plate.

## Evidence

Record the two image paths, their sizes, the aspect ratio, the best shift
found, and the correlation and residual that decided the result.

## Report shape

The finding is one sentence in the plates gate:

```text
plate assets/plates/hero-plate.png is the comp crop of region hero-plate
(registered RGB pixels match after resampling and a small translation):
a crop of the comp is never a plate.
```

## Embedded source

The whole decisive function. The path and the line range name the source.
`area_reduce` (the working-size reduction) and `smooth` (the 3 by 3 low-pass
filter) are summarized under "The test" above.

```rust
// crates/comp/src/source_pixels.rs:10-72 — is_transformed_copy
pub fn is_transformed_copy(reference: &Image, candidate: &Image) -> bool {
    if reference.width < 16
        || reference.height < 16
        || candidate.width < 16
        || candidate.height < 16
    {
        return false;
    }
    let ratio = reference.width as f64 / reference.height as f64;
    let other = candidate.width as f64 / candidate.height as f64;
    if (ratio / other - 1.0).abs() > 0.03 {
        return false;
    }
    let w = 32usize;
    let h = ((32.0 / ratio).round() as usize).clamp(16, 64);
    let a = smooth(&area_reduce(reference, w, h));
    let b = smooth(&area_reduce(candidate, w, h));
    let sample = |x: f64, y: f64, c: usize| {
        let ix = x.floor() as usize;
        let iy = y.floor() as usize;
        let fx = x - ix as f64;
        let fy = y - iy as f64;
        let p = |xx, yy| b.data[(yy * w + xx) * 4 + c] as f64;
        p(ix, iy) * (1.0 - fx) * (1.0 - fy)
            + p(ix + 1, iy) * fx * (1.0 - fy)
            + p(ix, iy + 1) * (1.0 - fx) * fy
            + p(ix + 1, iy + 1) * fx * fy
    };
    for sy in -8..=8 {
        for sx in -8..=8 {
            let (dx, dy) = (sx as f64 / 8.0, sy as f64 / 8.0);
            let (mut n, mut sa, mut sb, mut aa, mut bb, mut ab, mut error) =
                (0.0, [0.0; 3], [0.0; 3], 0.0, 0.0, 0.0, 0.0);
            for y in 2..h - 2 {
                for x in 2..w - 2 {
                    for c in 0..3 {
                        let av = a.data[(y * w + x) * 4 + c] as f64;
                        let bv = sample(x as f64 + dx, y as f64 + dy, c);
                        n += 1.0;
                        sa[c] += av;
                        sb[c] += bv;
                        aa += av * av;
                        bb += bv * bv;
                        ab += av * bv;
                        error += (av - bv) * (av - bv);
                    }
                }
            }
            let pixels = n / 3.0;
            let va = aa - sa.iter().map(|v| v * v / pixels).sum::<f64>();
            let vb = bb - sb.iter().map(|v| v * v / pixels).sum::<f64>();
            if va / n < 324.0 || vb / n < 324.0 {
                continue;
            }
            let covariance = ab - (0..3).map(|c| sa[c] * sb[c] / pixels).sum::<f64>();
            let correlation = covariance / (va * vb).sqrt();
            if correlation >= 0.995 && (error / n).sqrt() <= 7.0 {
                return true;
            }
        }
    }
    false
}
```

### Portable algorithm

1. Refuse when either image is under 16 by 16 pixels, or when the aspect
   ratios differ by more than 3 percent.
2. Reduce both to 32 wide and `h = clamp(round(32 / ratio), 16, 64)` tall.
3. Smooth both with the 3 by 3 low-pass filter `[1, 2, 1]` per axis, divided
   by 16.
4. Search shifts `sy` and `sx` from -8 through 8 in eighths of a pixel.
5. Over the interior pixels, accumulate per red, green, and blue channel the
   sums, the sums of squares, the cross product, and the squared error.
6. Skip a shift when `va / n < 324.0` or `vb / n < 324.0`.
7. Compute `correlation = covariance / sqrt(va * vb)` and
   `rms_error = sqrt(error / n)`.
8. Return true only when `correlation >= 0.995` and `rms_error <= 7.0`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/source_pixels.rs`.
