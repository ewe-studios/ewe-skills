# Production

`production.md` holds plate production: crop the reference, write the prompt,
exclude foreground pixels, and score the produced plate against the comp.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp-verbs/src/comp_spec.rs`,
`crates/comp-verbs/src/build_phase.rs`.

## When to use

Use this file when a raster region must ship a plate. A plate is a clean
production asset generated from the comp crop as reference. It is never the
crop itself.

Do not use it to draw a text, control, or chrome region in code. Code draws
those. Do not use it to copy comp pixels. `source-pixels.md` detects that and
the plates gate refuses it.

## The pipeline

```mermaid
flowchart LR
    A[spec region] --> B[crop the reference]
    B --> C[exclude foreground code pixels]
    C --> D[write the plate prompt]
    D --> E[generate the plate]
    E --> F[score against the reference]
    F --> G[provenance check]
```

## The reference crop

`comp-spec --crop <id>` writes the reference crop of a region. The crop is
reference evidence only, never a shipping asset. For a raster region, the
reference first excludes the pixels other regions own:

1. Crop the region's `px` box from the comp.
2. For every overlapping non-raster, non-band region that is not a container,
   fill its rectangle with the region's sampled ground color and mark those
   pixels excluded.
3. A container region is recorded but its pixels are not excluded. Its child
   regions stay excluded independently.

The exclusion audit reports `excludedPixels`, `totalPixels`,
`remainingPixels`, and `excludedFraction`. A reference with no visible pixels
left refuses with the list of the regions that excluded them.

## The plate prompt

`comp-spec --plate-prompt <id>` writes the regeneration prompt. The prompt
always says:

1. Use the crop as the approved visual reference and recreate it as a clean
   production asset at the target aspect ratio.
2. The kind line: a seamless tileable texture for `texture`; the same subject,
   framing, and lighting for `image`; the same drawing, style, line weight, and
   shading for `plate`.
3. Preserve silhouette, composition, perspective, palette, lighting, material,
   and texture exactly.
4. Remove every piece of user interface text, label, caption, button, and
   interface chrome that is not part of the artwork.
5. A background rule: for a transparent cutout, remove borders and layout
   backgrounds and keep only genuine alpha and soft shadows; for an opaque
   full-frame asset, fill the frame edge to edge at the same scale with no
   margins.
6. The region note.

Pass the crop as the reference image and the prompt file to the image tool.
The `--background transparent|opaque|auto` flag sets the background rule. A
transparent cutout keeps native Portable Network Graphics (PNG) alpha, white
paint, and clear gaps. Inspect the alpha on light and dark grounds.

Generation context is part of the asset. Embed the exact prompt into the file:

```bash
"$LETS_DESIGN_RUNNER" embed-prompt <image> --prompt "<prompt>"
```

`--read` recovers it and `--scan <dir>` lists rasters still missing one. The
embedded prompt plus the region's row in the spec is the raster's provenance.
A sourced, stock, or pre-existing raster embeds its origin instead.

## Score the plate

The plates gate scores each produced plate against the reference.

1. Align the plate to the reference with `cover` and re-apply the same excluded
   rectangles on both sides.
2. Composite a transparent plate over the region's sampled ground color before
   scoring, so alpha does not read as a missing plate.
3. Score with `score_pair` using the region kind (see `comp.md`).

### Plate verdicts

For a `texture`, the effective score is
`0.5 * color + 0.5 * min(detail / 0.6)`. Below the plate minimum `0.4` it
fails.

For a `plate` or `image`:

- A calm comp region (`detail.energy < 12`) with `detailAdded > 0.45` fails for
  invented grain or texture.
- `structure < 0.4` fails for a different composition.
- `overall < 0.4` fails overall.

### Size and copy refusal

- A shipping plate must be at least `min(1536, px_w * 1.5)` pixels wide. A
  plate narrower than that fails.
- A plate that still records `impeccable:crop-of` is a comp crop, not a plate.
- A plate fails when `structure_score >= 0.95` against the raw region or when
  `is_transformed_copy` matches the raw region or the reference. See
  `source-pixels.md`.

## Invariants

- A crop of the comp is a reference. It never ships.
- A plate is generated from the crop, never the crop resampled.
- A transparent cutout keeps real alpha. No chroma background, no baked
  checkerboard, no matte.
- Every shipping raster carries its embedded prompt or origin.

## Evidence

Keep the reference crop path, the exclusion audit, the prompt file, the
generated plate path, its size, and its score against the reference. Keep the
provenance read of the embedded prompt.

When no runner implements the crop, prompt, or plates verbs, reproduce the
reference crop with the methods above and check the page against
`../checks/check-buried-raster.md` for an image-native region drawn in code and
`../checks/check-organic-clip-path.md` for a many-vertex clip where a plate
belongs.

## Report shape

The plates gate returns one row per raster region:

```json
{
  "id": "hero-plate",
  "file": "assets/plates/hero-plate.png",
  "status": "ok",
  "assetHash": "9f2a...",
  "regionHash": "c1d3...",
  "referenceHash": "7b9e...",
  "compHash": "4a2c...",
  "size": "2048x1365",
  "score": 0.83
}
```

A failed row says why: missing, unreadable, undersized, a comp crop, or a score
below the plate minimum.

## Tokens

When a plate or a comp crop's sampled colors become a design-system decision,
record them through `../tokens/establish.md`. The plate itself is a consumer,
not a token.

## Embedded source

The decisive plate functions. The path and the line range name the source.
`PLATE_MIN = 0.4` and `PLATE_STRUCTURE_MIN = 0.4`.

```rust
// crates/comp-verbs/src/build_phase.rs:541-581 — plate_verdict
fn plate_verdict(region: &Value, score: &Score) -> (bool, Vec<String>) {
    let id = region.get("id").and_then(Value::as_str).unwrap_or("");
    let is_texture = region.get("kind").and_then(Value::as_str) == Some("texture");
    let mut reasons = Vec::new();
    if is_texture {
        let effective = 0.5 * score.color + 0.5 * 1f64.min(score.detail / 0.6);
        if effective < PLATE_MIN {
            reasons.push(format!(
                "scores {}% as the material of region {id} (color {}%, detail {}%); crop a clean patch of the comp region (comp-spec.mjs --crop {id} --raw) and mirror-tile it, generate only when no clean patch exists",
                to_fixed(effective * 100.0, 0),
                to_fixed(score.color * 100.0, 0),
                to_fixed(score.detail * 100.0, 0)
            ));
        }
        return (reasons.is_empty(), reasons);
    }
    let comp_calm = region.pointer("/detail/energy").and_then(Value::as_f64).map(|e| e < 12.0).unwrap_or(true);
    if comp_calm && score.detail_added > 0.45 {
        reasons.push(format!(
            "carries detail the comp region {id} does not have (added-detail {}% of cells): noise, grain, or a busier subject where the comp is calm; regenerate from the crop reference without adding texture",
            to_fixed(score.detail_added * 100.0, 0)
        ));
    }
    if score.structure < PLATE_STRUCTURE_MIN {
        reasons.push(format!(
            "structure {}% against the comp region {id}: the composition of the plate is not the region's (different subject, orientation, or crop); regenerate with comp-spec.mjs --crop {id} as the reference image",
            to_fixed(score.structure * 100.0, 0)
        ));
    }
    if score.overall < PLATE_MIN {
        reasons.push(format!(
            "scores {}% against the comp region {id} (structure {}%, color {}%, detail {}%); regenerate with the crop as --ref and the comp-spec plate prompt",
            to_fixed(score.overall * 100.0, 0),
            to_fixed(score.structure * 100.0, 0),
            to_fixed(score.color * 100.0, 0),
            to_fixed(score.detail * 100.0, 0)
        ));
    }
    (reasons.is_empty(), reasons)
}
```

```rust
// crates/comp-verbs/src/comp_spec.rs:883-935 — prepare_plate_reference
pub fn prepare_plate_reference(comp: &Image, spec: &Value, region: &Value) -> PlateReference {
    let px = |k: &str| region.pointer(&format!("/px/{k}")).and_then(Value::as_f64).unwrap_or(0.0);
    let (rx, ry, rw, rh) = (px("x"), px("y"), px("w"), px("h"));
    let mut c = r::crop(comp, rx, ry, rw, rh);
    let total_pixels = c.width * c.height;
    let mut excluded = vec![false; total_pixels];
    let mut excluded_regions = Vec::new();
    let mut ignored_containers = Vec::new();
    let ground = region
        .get("palette")
        .and_then(Value::as_array)
        .and_then(|a| a.first())
        .and_then(|p| p.get("hex"))
        .and_then(Value::as_str)
        .and_then(hex_to_rgb)
        .unwrap_or([255, 255, 255]);
    let region_id = region.get("id").and_then(Value::as_str).unwrap_or("");
    if let Some(others) = spec.get("regions").and_then(Value::as_array) {
        for other in others {
            let oid = other.get("id").and_then(Value::as_str).unwrap_or("");
            let okind = other.get("kind").and_then(Value::as_str).unwrap_or("");
            if oid == region_id || is_raster_kind(okind) || okind == "band" {
                continue;
            }
            let opx = |k: &str| other.pointer(&format!("/px/{k}")).and_then(Value::as_f64).unwrap_or(0.0);
            let (ox_, oy_, ow_, oh_) = (opx("x"), opx("y"), opx("w"), opx("h"));
            let ox = 0f64.max(ox_ - rx);
            let oy = 0f64.max(oy_ - ry);
            let ox2 = rw.min(ox_ + ow_ - rx);
            let oy2 = rh.min(oy_ + oh_ - ry);
            if ox2 <= ox || oy2 <= oy {
                continue;
            }
            if other.get("container").and_then(Value::as_bool) == Some(true) {
                ignored_containers.push(oid.to_string());
                continue;
            }
            let rect = r::clamp_rect(&c, ox, oy, ox2-ox, oy2-oy);
            if rect.w == 0 || rect.h == 0 { continue; }
            for y in rect.y..rect.y+rect.h {
                for x in rect.x..rect.x+rect.w { excluded[y*c.width+x] = true; }
            }
            excluded_regions.push(json!({"id":oid,"kind":okind,
                "cropPx":{"x":rect.x,"y":rect.y,"w":rect.w,"h":rect.h},
                "pixels":rect.w*rect.h}));
            r::fill_rect(&mut c, ox, oy, ox2 - ox, oy2 - oy, [ground[0] as f64, ground[1] as f64, ground[2] as f64, 255.0]);
        }
    }
    PlateReference { image:c, excluded_pixels:excluded.iter().filter(|v|**v).count(),
        total_pixels, excluded_regions, ignored_containers }
}
```

### Portable algorithm

1. Crop the region's `px` box from the comp.
2. For every overlapping region that is not raster, not a band, not the region
   itself, and not a container, clamp its rectangle to the crop, mark its
   pixels excluded, and fill them with the region's sampled ground color. A
   container is recorded but its pixels are not excluded.
3. Score the plate against the reference: align `cover`, re-apply the same
   exclusions, composite transparent plates over the ground, then `score_pair`
   with the region kind.
4. Verdict: a texture uses `0.5 * color + 0.5 * min(detail / 0.6)` against
   `0.4`. A plate or image fails when a calm comp (`energy < 12`) gains
   `detailAdded > 0.45`, when `structure < 0.4`, or when `overall < 0.4`.
5. Copy refusal: a shipping plate is at least `min(1536, px_w * 1.5)` pixels
   wide. A plate that records `impeccable:crop-of`, matches
   `is_transformed_copy`, or scores `structure_score >= 0.95` against the raw
   region is the comp crop and fails.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp-verbs/src/comp_spec.rs`,
`crates/comp-verbs/src/build_phase.rs`.
