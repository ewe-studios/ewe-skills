# Images

This directory holds the image techniques: decode, resize, crop, compare,
fingerprint fonts, measure a comp, and produce a plate. It is extracted and
adapted from Impeccable, https://github.com/pbakaus/impeccable, Apache-2.0,
copyright Paul Bakaus. The source is `crates/comp`, `crates/comp-verbs`, and
the comp section of `skill/reference`.

## The files

| File | Use |
|---|---|
| `raster.md` | Decode, crop, resize, fit, blit, fill, stroke, and label an image. |
| `metrics.md` | Structural similarity, color distance, palette, detail energy, and bands. |
| `fonts.md` | Fingerprint lettering, build a font index, and rank faces. |
| `comp.md` | Measure a comp, diff a build, and gate the phases. |
| `production.md` | Produce a plate, crop a reference, and score the result. |
| `hero.md` | The hero checks: ink box, ink color, chrome strip, invented ink, plate clipping. |
| `source-pixels.md` | Detect a comp crop reused as a plate. |
| `screenshots.md` | Browser screenshots: viewport, clip, full page, stitched, and element shots. |

## When to use

- **A comp-led build:** read `comp.md`, then `production.md`, then `hero.md`.
- **A font choice:** read `fonts.md`.
- **A screenshot comparison:** read `metrics.md` and `raster.md`.
- **A produced asset:** read `production.md` and `source-pixels.md`.

## The result shape

Every image check returns the common envelope from `../checks/README.md` plus
an `images` object:

```json
{
  "check": "comp-diff",
  "surface": "image",
  "target": "build/hero.png",
  "status": "fail",
  "severity": "warning",
  "findings": [],
  "inputs": {
    "comp": "comps/approved.png",
    "build": "build/hero.png",
    "width": 1440,
    "height": 900
  },
  "evidence": {
    "sideBySide": "review/side-by-side.png",
    "heatmap": "review/heatmap.png",
    "regions": "review/regions/"
  },
  "images": {
    "overall": 0.71,
    "structure": 0.82,
    "color": 0.74,
    "detail": 0.61,
    "bands": 0.68
  },
  "notes": []
}
```

## Non-negotiables

- Decode from the file's own bytes. Do not use a stale conversion.
- Preserve the alpha channel. Composite only when the check says so.
- Resize with area averaging when shrinking and bilinear when growing, unless
  the source says otherwise.
- A check that cannot decode an image returns `unknown`, not `pass`.
- Keep the source dimensions and the output dimensions in the result.
- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`) on every visual comparison against a reference image.
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Fail any capture automatically by default when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp`, `crates/comp-verbs`.
