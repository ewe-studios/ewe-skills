# Portability report

Date: 2026-12-07.

This report records what a fresh reader can rebuild from each file alone, and
what still needs a source fact. A fresh agent read only the assigned file, with
no access to Impeccable, no other skill file, and no web search. It rebuilt the
logic or named the exact gap.

The standard is strict. A named library with its exact calls is valid. A named
sibling file with the rule is valid. An internal helper with no body is not.

## Deterministic gate

`checks/validate-self-contained.py` reports **62 of 62 check files pass**. Each
check has embedded source with a line range, a numbered portable algorithm, a
runnable fallback, and the attribution.

## Results by directory

| Directory | Files | Last fresh test | Notes |
|---|---|---|---|
| `checks/` | 62 | Mixed; see below | The checks are the most tested. Most now reproduce. |
| `browser/` | 9 | 3/8 first pass, then fixes | `snapshot` reproduces. `live` needed a sanitizer order fix. |
| `guidance/` core | 23 | 23/27 first pass | Four files have residuals. |
| `guidance/` commands | 20 | 16/20 first pass | Four files have residuals. |
| `images/` | 9 | 10/16 first pass, then fixes | `raster` and `metrics` now reproduce. |
| `tokens/` | 6 | 10/16 first pass, then fixes | `design-md` reproduces. |
| `tools/` | 1 | Reproduced | The page probe embeds `capture`, `answer`, `visualIO`. |
| `scratchpad/` | 2 | Internal | Marked provenance, not a specification. |

## Checks that reproduce

The following checks passed a fresh re-test with no guess after their last fix:

`side-tab`, `border-accent-on-rounded`, `overused-font`,
`flat-type-hierarchy`, `bounce-easing`, `shape-assembled-illustration`,
`organic-clip-path`, `dark-glow`, `radial-halo`, `hero-eyebrow-chip`,
`numbered-section-labels`, `em-dash-overuse`, `marketing-buzzword`,
`aphoristic-cadence`, `oversized-h1`, `extreme-negative-tracking`,
`broken-image`, `script-error`, `content-hidden-at-rest`,
`first-viewport-column-overflow`, `gray-on-color`, `low-contrast`,
`line-length`, `tight-leading`, `skipped-heading`, `heading-rhythm`,
`justified-text`, `straggler`, `unbalanced-heading`, `tiny-text`,
`undersized-ui-text`, `all-caps-body`, `wide-tracking`,
`repeated-container-text`, `clipped-overflow-container`,
`design-system-radius`, `gpt-thin-border-wide-shadow`,
`repeating-stripes-gradient`, `codex-grid-background`,
`theater-slop-phrase`, `ai-color-palette`, `nested-cards`, `buried-raster`,
`radial-spotlight-glow`, `icon-tile-stack`, `kicker-above-heading`,
`text-occlusion` (fix landed, re-test pending).

Some checks were fixed after their last test and are not re-tested in this
report. They remain candidates for the next fresh pass.

## Residual gaps

### `checks/check-text-occlusion.md`

- The mockup advisory rule delegates the framed-demo structural tests to
  `check-nested-cards.md`. This file needs the title-bar, dot, frame, phone,
  and sample-caption thresholds in place. The fix has landed; a re-test is
  pending.
- `draws_inside_latin_band` needs its character set.
- `occlusion_probe_rect` needs the scrolling and clipping properties and the
  clip-rect computation.

### `browser/live.md`

- The sanitizer step order was fixed: collect the edit-marked nodes before
  removing their attributes. Re-test pending.

### `guidance/new-work.md`

- Which `status` value means an approved world.
- The unit draw can equal 1.0, which pushes `build_index` outside the
  candidate slots. The denominator or a clamp is needed.
- The re-roll exclusion and the ranking tie-break (`locale_compare`).

### `guidance/region-map.md`

- The painted-window placement and the sampling stride contradict each other:
  the prose says half-window, the code steps every 2 pixels. The outer window
  placement is not shown.

### `guidance/live-setup.md`

- Eight classification regexes are named but not defined:
  `MONOREPO_PATH`, `MONOREPO_HELPER`, `SVELTEKIT`, `NUXT_SECURITY`,
  `CONFIG_PATH`, `INLINE_HEADER`, `MIDDLEWARE_HINT`, `META_TAG_HINT`.
- The directory walk order and symlink policy are unstated.

### `guidance/cdp.md`

- The natives prelude and the clock proxy source are named but not carried.
- Attached-page selection has no selector or matching rule.
- `GlyphPixel` fields, `percentile`, and the text-colour field are undefined.
- React invariant decoding has no table or rule.
- The stitch settle, halo width, resize sample count, and inner-scroller probe
  thresholds are missing.

### `guidance/colorize.md`

- `cream_band_shows`: the geometry and colour test for a visible cream band.
- `SPOTLIGHT_COLOR_TOKEN_RE`: the accepted colour-token grammar.
- The opacity source for `blur * alpha * opacity`.

### `guidance/typeset.md`

- `italic-serif-display`: the size and role threshold for "oversized".
- `check_em_dash_overuse_less`: what counts as a separator and its count.
- Brand-font key normalization: `geistsans` versus `"geist sans"`.
- `type_roles_separated_by_weight` is undefined. It changes only the note.

### `guidance/layout.md`

- `text-occlusion`: no algorithm in this file.
- `is_card_like_dom` uses `SAFE_TAGS`, which is undefined here, and the skip
  predicates for popovers, labels, fields, media frames, control strips,
  dialog cards, and page frames are not stated.

### `guidance/live.md`

- The wrap fallback has no flag for the opening-tag prefix.
- The accept acknowledgment field and its not-ok values are unstated.
- The param-values comment syntax is unstated.

### `images/fonts.md`

- Width and weight class boundaries: the example says `medium` at `densTall`
  0.42, while the table puts 0.42 in `regular`. The endpoint rule is missing.
- The isolation x-range code is elided: which line supplies `base` and `cap`,
  and whether columns are unioned across lines.
- `segment`: glyph bottom and area conventions. `mean_cap` is undefined.

### `images/comp.md`

- The `painted_window` `skip` predicate is undefined; the outer window
  placement and partial-window handling are not shown.
- The palette algorithm (space, quantization, clustering, tie-break,
  coverage) is missing.
- The 4x4 region detail energy formula is missing.
- The `EDGE_CONTACT_MIN` artwork and contact measure are undefined.
- `snap_preserving_ink` uses `r::crop` and `r::clamp_rect` without a defined
  rounding and clamping contract.

### `tokens/validation.md`

- Color conversion math is missing for `oklch()`, `oklab()`, `lch()`, `lab()`,
  `color(space ...)`, `hsl()`, `hwb()`, and `color-mix()`, plus the accepted
  spaces, interpolation, and gamut handling. The fix has landed; a re-test is
  pending.
- `ANY` in `CLAMP_RE` is undefined.
- The DESIGN.md discovery order conflicts with `tokens/design-md.md`.
- Shadow colour extraction from a shadow declaration is unstated.

## Library contracts

These are valid contracts and do not need reimplementation:

| Area | Library and version |
|---|---|
| PNG | `png` 0.18.1: `Decoder`, `EXPAND | STRIP_16`, `next_frame`, `Encoder` |
| JPEG, GIF, WebP | `image` 0.25.10 with the `jpeg`, `gif`, and `webp` features |
| SHA-256 | `sha2` 0.10 |
| JSON | `serde_json` 1, `preserve_order`, `float_roundtrip` |
| Regex | `regex` 1 |
| Lazy static | `once_cell` 1 |

The YAML frontmatter parser is a custom subset, not `serde_yaml`. The sRGB to
Lab conversion, dominant-colour clustering, font fingerprint, snap-to-ink, and
comp hash byte width are custom code.

## Next work queue

1. Finish the text-occlusion framed-demo and probe-rect facts.
2. Finish the validation colour conversion and `ANY` rule.
3. Fix the guidance-core residuals, starting with `new-work` and `cdp`.
4. Fix the command residuals in `colorize`, `typeset`, `layout`, and `live`.
5. Fix the image residuals in `fonts` and `comp`.
6. Re-run the fresh portability test on every changed file.

## Attribution

This report covers a skill extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
