> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Browser screenshots

This file covers the image side of a browser scan: the shot kinds, the
formats, the quality, the clipping, the stitching, the per-element shots, and
the evidence paths.

## Use it when

- A check needs a viewport, clip, full-page, stitched, or per-element
  screenshot of a live page.
- You judge or store screenshot evidence from the runner.
- You reimplement the image side of the browser route.

## Do not use it when

- The image work is a comp, a plate, a crop, or a font fingerprint. Use the
  other files in this directory.
- You need the CDP driver procedure. Read
  [../guidance/cdp.md](../guidance/cdp.md).
- You need the page snapshot probe. Read
  [../tools/inbrowser_extraction.md](../tools/inbrowser_extraction.md).
- You capture an element inside the live variant loop. That uses
  `modern-screenshot` in-page, not these CDP shots.

## 1. The five shot kinds

| Kind | Format | Coverage |
|---|---|---|
| Viewport | Portable Network Graphics (PNG) | What is visible now. No clip, nothing past the viewport. |
| Clip | PNG | One rectangle, `captureBeyondViewport` on an owned page. |
| Full page | Joint Photographic Experts Group (JPEG) | The document past the viewport, cut at the width and height caps. |
| Stitched | JPEG | Viewport tiles pasted into one image for a scroller or a virtualized page. |
| Element | JPEG | A flagged element scrolled into view, one viewport shot. |

The runner `detect` and `audit` verbs return the full-page shot and the
element shots inside the evidence envelope. The viewport and clip shots are
working images: tiles for stitching and the pair for the pixel contrast
fallback.

```mermaid
flowchart LR
    G[Geometry] -->|wide or scroller| S[Stitched JPEG]
    G -->|normal| B[Beyond-viewport JPEG]
    B -->|blank band over two viewports| S
    E[Flagged elements past the cut] --> V[Element viewport JPEGs]
    T[Viewport PNG tiles] --> S
```

## 2. Formats and quality

**PNG.** Use PNG when the pixels must be exact:

- viewport tiles for stitching, decoded and pasted row by row;
- the two clipped shots of the pixel contrast pair, diffed per pixel.

`optimizeForSpeed` is `true` for tiles and `false` for a viewport or clip shot
that must not trade quality for speed.

**JPEG.** Use JPEG for the large evidence images:

- the full-page shot;
- each element shot.

The quality is a number from 0 to 100, clamped at 100. The default is **82**.
The full-page JPEG and the element JPEGs are encoded once from the final
pixels, so the stored image is the image that was judged.

## 3. Clipping

A clip names a rectangle in CSS pixels: `x`, `y`, `width`, `height`, and
`scale: 1`. The device scale factor is 1, so one CSS pixel is one image pixel.

Rules:

- A negative width flips the rectangle: the x moves left and the width becomes
  positive. A negative height does the same on the y axis.
- The values are rounded before the capture.
- The contrast clip is sanitized further: x and y are floored at 0, width is
  rounded up and capped at the viewport width, and height is rounded up and
  capped at **320 pixels**.
- On an owned page, `captureBeyondViewport: true` lays the page out at the
  clip size for the shot. On an attached page it is `false`, so the clip reads
  what is on screen and never resizes the window.

For a right-to-left page wider than the viewport, the overflow lies at
negative document x. The capture starts at the left edge of that overflow. The
`origin_x` value records the document x of the image's left edge. An element's
image x is its document x minus `origin_x`. Its y needs no shift.

## 4. The full-page shot

The full-page shot is one JPEG of the document. The capture geometry is:

- **Width:** the document's scroll width, at least the viewport and at most
  **4096 CSS pixels** (`MAX_SCREENSHOT_WIDTH`).
- **Height:** the document height, cut at the cap (default **12000 CSS
  pixels**).
- **Origin:** `origin_x`, 0 for most pages and negative for a right-to-left
  overflow.

The one-shot capture is right for most pages and wrong for four kinds, which
the driver detects and recaptures by stitching:

1. The page scrolls inside an element, so the document is one viewport tall.
2. Content renders only when scrolled to, such as a virtualized feed.
3. Content is wider than the viewport, so a cut at the viewport width drops
   the overflow.
4. The page's script answers the capture's resize, so the image shows a
   layout the rectangles were not measured in.

A blank tail in the one-shot image also triggers a recapture: a uniform band
taller than two viewports is found row by row, and the stitched image is kept
when it holds more.

Every screenshot record keeps these facts with the image:

| Field | Meaning |
|---|---|
| `jpeg_base64` | The image bytes. |
| `width`, `height` | The image size in CSS pixels. |
| `document_height` | The page height with an inner scroller unrolled. Larger than `height` when the capture was cut. |
| `method` | `beyond-viewport` or `stitched`. |
| `origin_x` | The document x of the image's left edge. |

## 5. The stitched shot

The stitched shot scrolls the page in viewport steps and pastes each tile into
one canvas. The reason for each step:

1. **Measure the geometry.** Find the viewport, the content size, and any
   inner scroller. An inner scroller exists when the document scrolls less
   than a quarter viewport and one element scrolls further.
2. **Plan the tiles.** Tile positions run along the width and the height in
   viewport steps. The row positions step on from where the last scroll
   actually landed, so a scroll the page snaps short leaves no gap.
3. **Scroll and shoot.** Scroll with an instant scroll, wait two animation
   frames plus a short settle, and take a viewport PNG tile.
4. **Paste.** Paste only the rows the tile contributes, at the document
   position it shows. The first and last tiles of a scroller also carry the
   rows above and below the scroller's box.
5. **Hide fixed chrome.** After the first tile, fixed boxes that repeat on
   every tile are set to `opacity: 0` with importance. A child can override a
   hidden parent's `visibility`, so opacity is the correct hide. Sticky boxes
   stuck at their offset are hidden the same way.
6. **Stop.** Stop at the page's foot or the capture height. A scroller at its
   foot may still leave rows below it; the document is scrolled that little
   further and those rows are pasted.
7. **Restore.** The page and its scroller go back to the top.

The safeguards:

- **`MAX_TILES` 240.** More tiles than that and the stitch gives up, and the
  one-shot capture is kept.
- A page that does not scroll to the next tile would paste one tile over and
  over. The stitch detects it and gives up.
- A tile that does not match the viewport size is an error.

The pixels of the stitched image are the same geometry as the one-shot image,
so a stitched capture can replace a beyond-viewport capture directly.

## 6. Element shots

A flagged element past the cut or past the right edge gets a viewport shot of
its own. The rules:

- Scroll the element into view. Ancestors through slots and shadow roots are
  scrolled too.
- Elements that show together in one viewport share one capture. The capture
  count is bounded by **`MAX_ELEMENT_SHOTS` 40**.
- An element that stays clipped away gets no shot. A failed shot skips that
  element. The findings stand without the picture.
- Fixed chrome painted over the element, such as a support appeal over the
  lower part of a phone viewport, is hidden for the shot and restored after
  it.
- The shot is a viewport JPEG at the default quality.

Each element shot record keeps:

| Field | Meaning |
|---|---|
| `selector` | The flagged selector. |
| `jpeg_base64` | The image bytes. |
| `width`, `height` | The viewport in CSS pixels. |
| `rect` | The element's `[x, y, width, height]` inside this image. |
| `hidden_covers` | Short selectors of the fixed layers hidden for this shot. Empty when the image shows the page as a visitor sees it. |

## 7. The pixel contrast pair

Text over a photo or a gradient has no single background colour. The pass
takes two clipped PNGs of the text's region:

1. **Before.** The text painted as the page paints it.
2. **After.** The same clip with the text hidden by a style element. The hide
   sets `color`, `-webkit-text-fill-color`, and
   `-webkit-text-stroke-color` to `transparent !important`, and `text-shadow`
   to `none !important`. Scalable Vector Graphics (SVG) text gets a
   transparent `fill` and `stroke`.

The two images are diffed per pixel. A pixel whose summed red, green, blue,
and alpha delta is at least **10** is a glyph pixel. A pixel under 10 is the
surface beside the glyphs, which is what the surface under them should look
like. The ratio uses the Web Content Accessibility Guidelines (WCAG)
relative-luminance formula. The clip is capped at the viewport width and
**320 pixels** of height. A clip past the document's content box is scrolled
into view first, and the scroll is put back.

## 8. Evidence paths

The runner stores the images with their facts, not as bare files. Keep this
shape:

```json
{
  "check": "detect",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "findings": [],
  "evidence": {
    "screenshot": {
      "path": "evidence/full-page.jpeg",
      "method": "stitched",
      "width": 1440,
      "height": 5400,
      "document_height": 5400,
      "origin_x": 0,
      "quality": 82
    },
    "elementShots": [
      {
        "selector": "section#pricing",
        "path": "evidence/element-section-pricing.jpeg",
        "width": 1440,
        "height": 900,
        "rect": [120, 210, 800, 300],
        "hiddenCovers": ["aside#appeal"]
      }
    ],
    "contrast": [
      {
        "selector": "p.card",
        "before": "evidence/contrast-p-card-before.png",
        "after": "evidence/contrast-p-card-after.png",
        "ratio": 2.4,
        "threshold": 4.5
      }
    ]
  },
  "notes": []
}
```

Rules for the paths:

- Name the full-page image by the target and the method.
- Name an element shot by its selector, sanitized to a file name.
- Keep `method`, `origin_x`, width, height, and `document_height` beside the
  full-page image. They are what makes the image's pixels line up with the
  element rectangles.
- Keep the contrast pair as two PNGs with the same clip. Never store only the
  diff.
- Decode from the file's own bytes when a later check reads the image. Do not
  reuse a stale conversion.
- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`) against a reference image.
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Fail any capture automatically by default when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

## 9. Limits

A screenshot is a still picture of one painted region at one instant. It
cannot prove a transition curve, which element is on top at a point, an image
or canvas pixel value, a closed shadow root, a cross-origin frame, or
cross-origin stylesheet text. The full list is in
[../guidance/cdp.md](../guidance/cdp.md).

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/browser/src/cdp.rs`, `crates/browser/src/fullpage.rs`,
`crates/browser/src/screenshot_contrast.rs`, `crates/browser/src/lib.rs`,
`crates/browser/src/overlays.rs`.
