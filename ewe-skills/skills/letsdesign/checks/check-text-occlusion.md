---
id: text-occlusion
name: Text occluded by an overlapping element
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/page_checks.rs
  adapters: crates/core/src/browser/page_checks.rs, crates/core/src/checks/measures.rs
  fixtures: tests/fixtures/antipatterns/text-occlusion.html, tests/fixtures/antipatterns/text-occlusion-buried.html, tests/fixtures/antipatterns/text-occlusion-scaled-1px.html, tests/fixtures/antipatterns/text-occlusion-shapes.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: text-occlusion

## 1. The law

Text is painted under an opaque element or a second text run, so part of it
cannot be read.
The check fails when a probe finds a large share of a text run covered by an
opaque box or overlapping text, a headline overhangs an opaque card, or an
inline element's fill leaks past its line onto a neighbour.
Category: `quality`. Severity: `warning`.

Give overlapping layers room, or move the text out from under the layer
above it.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `textRects` | list of rects | The painted rect of each text run, clipped by its ancestors. |
| `hitStack` | list of elements | The `elementFromPoint` answer at each probe point. |
| `occluderStyle` | style | The background color and border colors of the box that answers. |
| `fontSize`, `lineHeight` | numbers, px | The victim's type metrics for the overhang and leak forms. |
| `cardStyle`, `cardRect` | style, rect | The opaque card a headline may overhang. |

## 3. Extraction

```mermaid
flowchart LR
  A[text rects and hit stack] --> B[probe grid or overhang or leak] --> C[coverage gate] --> D[pass or fail]
```

### 3.1 Live server

The check does not apply. HTTP bytes cannot prove what paints over what.
Return `not-applicable`.

### 3.2 Live browser

This is the only surface. The engine is `check_text_occlusion_dom` in
`crates/core/src/browser/page_checks.rs`. It has three shapes.

Probe shape: for each painted text run, sample a grid of points inside its
painted rect. The grid is `max(6, min(30, round(width / 12)))` columns by
`max(1, min(4, round(height / 14)))` rows, at cell centres. At each point,
call `elementFromPoint`. A box counts as an occluder when it is an opaque
decorated box: a background color with alpha above 0.6, or at least two
borders with width above 0 and color alpha above 0.3
(`is_opaque_decorated_box`). Text counts as an occluder when the answer has
its own text and the two runs are not laid out apart.

Headline shape: for each text run at font size 40 px or more, and each
opaque card (background alpha above 0.7, a border or shadow, width 100 to
0.8 of the viewport, height at least 60), report when the intersection is at
least 8 px wide and half a line high, the text centre is outside the card's
horizontal range, and the intersection is at most half the text width.

Leak shape: for each inline element with a background alpha above 0.6, top
plus bottom padding at least 24 px, height at least 2.2 line heights, and a
sibling it overlaps by more than 4 px on each axis, report the fill that
leaks past its line boxes.

### 3.3 HTML or SVG file

The check does not apply. A parsed tree has no layout and no hit test.
Return `not-applicable`.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A view that paints over a label is the same
shape in SwiftUI `ZStack` or Compose `Box`. Read the declared overlap order
and backgrounds. A declared order is not a measured occlusion. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

| Shape | Gate | Constant |
|---|---|---|
| Probe: box or border occluder | covered share at least 0.3 | 0.3 |
| Probe: text or graphic occluder | covered share at least 0.45 | 0.45 |
| Probe: text-like layered rule | victim or occluder positioned | absolute, fixed, sticky |
| Opaque box | background alpha above 0.6 | 0.6 |
| Opaque border side | border width above 0, color alpha above 0.3 | 0.3 |
| Headline | font size at least 40 px | 40.0 |
| Headline card | background alpha above 0.7 | 0.7 |
| Headline overlap | intersection width at least 8 px | 8.0 |
| Inline leak | top plus bottom padding at least 24 px | 24.0 |
| Inline leak | height at least 2.2 line heights | 2.2 |
| Blur guard | text blurred at least this much is not words | 4.0 |

Text at opacity 0.02 or less, blurred by 4 px or more, screen-reader-only,
or clipped to a sliver is not a victim. A box inside a drawn product mockup
reports as advisory.

Pass: no shape reports. Fail: one non-advisory finding. Advisory: the only
findings sit inside a drawn product mockup.

### Portable algorithm

Inputs: `textRects` (list), `hitStack` (list), `occluderStyle` (style),
`fontSize` (px), `lineHeight` (px), `cardStyle` (style), `cardRect` (rect).

The check has three shapes. A text run is a victim only when it is painted,
it holds at least 2 UTF-16 code units and shows at least 2 characters on
screen (`fewer_characters_than`), its effective opacity is above 0.02, its
text is not drawn at 1 px or less, it is not blurred by 4 px or more, not
screen-reader-only, and not clipped to a sliver. Effective opacity is the
product of the computed `opacity` on the run and every ancestor, with an
absent value read as 1; the product reads 0 at 0.02 or below. The blur
subject is the widest `blur()` radius in pixels over the run's own `filter`
and every ancestor `filter` (`em` and `rem` read at 16 px; `backdrop-filter`
is not read).

Probe shape.

The victim's curtain layer is computed here, once per victim, before the
probes: `curtain = curtain_layer(dom, victim)`, kept only when the memoized
`curtains` map (a `HashMap` of layer to bool, shared across victims) finds
the page lays an opaque fill over every probe point on the layer's text.
Step 2 reads this `curtain` for `buried_under_the_page`.

1. For each painted text run, build a grid of probe points over its probe
   rect (the run's rect cut by every scrolling or clipping ancestor,
   `occlusion_probe_rect`): `cols = clamp(round(width / 12), 6, 30)` and
   `rows = clamp(round(height / 14), 1, 4)`, at cell centres, skipping points
   outside the viewport. Keep only the points that lie on the run's own
   recorded line rects (`occlusion_points_on_lines`); under a rotation or
   skew, or when no point lands on a line, keep the whole grid. The points
   kept are the sampling denominator `total`. The full rectangle is not the
   denominator when line rects are recorded.
2. At each point ask `elementFromPoint`. Ignore the answer when it is the
   victim, its ancestor or descendant, floated, a marquee, a pinned overlay, a
   scroller arrow, painted at opacity 0.02 or less, ignoring pointer events,
   not painted at capture (`painted_at_capture`), an
   `img`/`video`/`canvas`/`picture`, buried under
   what answered (`buried_under_answer`), or buried under the page
   (`buried_under_the_page`).
3. Classify the answer. A box counts when it is opaque decorated (background
   alpha above 0.6, or at least two borders with width above 0 and colour
   alpha above 0.3) and covers the point in its rect. Text counts when the
   answer has its own text and the two runs are not laid out apart. An SVG
   graphic counts when the answer is a non-text element inside an SVG.
4. `covered = occluded / total`, where `total` is the number of kept points
   from step 1. A box or border occluder fails at
   `covered >= 0.3`. A text or graphic occluder fails at `covered >= 0.45`,
   and only when the victim or the occluder is layered (position absolute,
   fixed, or sticky), and only when the victim and the occluder do not share
   the same `<svg>` ancestor. When the nearest `<svg>` ancestor of each is
   the same non-empty element, the two runs are one drawing and no finding
   is made.

Headline shape.

5. A card is an element with background alpha above 0.7, a border or a
   shadow, width 100 px to 0.8 of the viewport, and height at least 60 px.
   An element is not a card when its `background-image` matches
   `GRADIENT_URL_RE` (a `gradient(` or `url(` value, case-insensitive) or
   when it is a pinned overlay (`is_pinned_overlay`).
6. For a text run at font size 40 px or more, compute the intersection with
   each card. Fail when the intersection is at least 8 px wide and half a line
   high, the text centre is outside the card's horizontal range, and the
   intersection is at most half the text width.

Inline leak shape.

7. For an inline element with background alpha above 0.6, top plus bottom
   padding at least 24 px, a rect at least 12 px wide and 24 px high,
   height at least 2.2 line heights, and a sibling it overlaps by more than
   4 px on each axis, report the fill that leaks past its line boxes. The
   leak is the overhang:
   `overhang = rect.height - line_count * line_height`, where `line_count`
   counts the visual rows of the recorded text line rects sorted by top,
   and a rect starts a new row when its top is at or above the previous
   row's midpoint (the first rect always starts one). Skip unless
   `overhang > 0`. The finding prints the rounded overhang in px.

Fail: any non-advisory finding. Advisory: the only findings sit inside a drawn
product mockup, as `covered_text_in_mockup_dom` reads it in "Mockup advisory".

### Named helpers

The probe shape's skip and layer-naming rules, all in
`crates/core/src/browser/page_checks.rs` (the `is_floated`, `is_marqueeish`,
and `is_pinned_overlay` closures are defined inside
`check_text_occlusion_dom`).

- `is_floated(el)`: the computed `float` (or `cssFloat`) is `left` or
  `right`.
- `is_marqueeish(el)`: the answer is a `<marquee>`, its class and id match
  `MARQUEE_IDENT_RE` (`marquee`, `ticker`, `scroller`, `carousel`, or
  `conveyor` as a whole token, case-insensitive), or its `animation-name`
  matches `MARQUEE_ANIM_RE` (`marquee|ticker|scroll`); or, walking up to
  `MARQUEE_TRACK_MAX_DEPTH` (4) ancestors before the body, an ancestor runs
  an animation and its name matches `MARQUEE_ANIM_RE` or carries a marquee
  name. A ticker moves between the capture and the probes, so what a point
  answers inside it is a neighbour that slid under the point.
- `is_pinned_overlay(el)`: the answer or an ancestor before the body is
  `position: fixed` or `sticky`.
- `is_scroller_arrow(dom, top, victim)`: the answer, or a box within 2
  levels above it, is a `button`, an `a`, or `role="button"`; it is
  `position: absolute` or `fixed`; and the victim sits inside a sideways
  scroller (`overflow-x: auto` or `scroll`) that the control is not inside,
  where the scroller has overflow (`scrollWidth > clientWidth + 1`), the
  control is no wider than a quarter of the scroller, spans its height, and
  sits at one of its ends. A paging arrow laid over the strip's next card is
  a control, not text the page hides.
- `buried_under_answer(dom, stack, victim)`: in the hit stack, between the
  element that answered (`stack[0]`) and the victim in paint order sits
  either a picture (`img`, `video`, `canvas`, `picture`) or an ancestor of
  the victim that paints an opaque fill over it (`paints_opaque_fill`). The
  victim is buried under what answered, not covered by it.
- `buried_under_the_page(dom, stack, victim, layer)`: the victim sits in a
  curtain layer (`curtain_layer`), and a box in the stack above it, outside
  that layer, paints an opaque fill (background alpha at or above
  `CURTAIN_COVER_MIN_ALPHA` 0.95) that paints its border box plainly
  (`fill_paints_its_border_box`), is composited plainly (`composited_plainly`),
  is painted at capture (`painted_at_capture`), and sits at an effective
  opacity of 0.95 or more: the page laid over a curtain footer shows the
  page, not the footer's words.
- `paints_opaque_fill(dom, el)`: the computed `background-color` parses to a
  colour whose alpha is above 0.6. Only `background-color` counts; a border,
  a gradient, or a shadow does not. The probe names an occluder `"box"`, not
  `"border"`, when this is true for it.
- `painted_at_capture(dom, el)` (in `crates/core/src/browser/painted.rs`):
  true when `unpainted_at_capture(dom, el, OwnOpacity::Counts)` is `None`.
  It is false when any of these hold on the element or an ancestor:
  `display: none` or `content-visibility: hidden`; a `visibility: hidden` or
  `checkVisibility()` false on the element; a dialog switched off with
  `inert`; an effective opacity at or near 0 (at or under
  `TRANSPARENT_FLOOR` = 0.02, counting the element's own opacity); an
  overflow-clipping ancestor that leaves no area on a clipped axis; a box
  wholly outside the scrollable document (or outside the viewport for a fixed
  layer); a visually hidden box (at most 1 px per axis with a `clip: rect()`
  or `clip-path: inset()` that removes it); a box with no width or height and
  no content past that edge; the fallback content of a `video`, `audio`,
  `canvas`, or `iframe`; a face turned away under
  `backface-visibility: hidden`; a one-shot animation that leaves opacity 0;
  or a `mask-image` gradient all but clear where the box sits (alpha under
  `MASKED_OUT_ALPHA` = 0.2). A box that cannot be measured keeps the finding,
  the same as a painted box.
- `fill_paints_its_border_box(dom, el)`: the computed `background-clip` and
  `-webkit-background-clip` are each `border-box` (or empty), or `padding-box`
  with all four border widths 0. A fill clipped away from the edge of the box
  cannot prove the box edge covers a point.
- `composited_plainly(dom, el)`: the element and every ancestor composite as
  plain paint: `mix-blend-mode` is `normal` or empty, `filter` is `none` or
  empty, and `masked_or_clipped` is false. `masked_or_clipped` (in
  `crates/core/src/browser/text_layers.rs`) is true when `mask-image` or
  `-webkit-mask-image` is non-empty and not `none`, or when `clip-path` or
  `-webkit-clip-path` is non-empty and not `none`.
- `curtain_layer(dom, el)`: the element's nearest `sticky` or `fixed`
  ancestor (or the element itself) with a numeric `z-index` of 0 or below and
  bottom-anchored (`top: auto`, `bottom` a pixel length). A footer the page
  scrolls off is a curtain; a header pinned to the top is buried for good
  and stays a collision.
- `overprints(dom, top, victim)`: the top run redraws the words the victim
  starts with at the same origin (within 1 pixel). Every property in
  `OVERPRINT_GLYPH_PROPS` (`font-family`, `font-size`, `font-weight`,
  `font-style`, `font-stretch`, `font-variant`, `font-variant-caps`,
  `font-feature-settings`, `letter-spacing`, `word-spacing`,
  `text-transform`) must be recorded on both runs and equal, and the
  victim's collapsed text must start with the top's. The top run wraps when
  its direct text rect height is greater than `one_line_px` times
  `OVERPRINT_WRAP_LINES` (1.5). `one_line_px` is the greater of the parsed
  `line-height` and 1.2 times the font size. When the font size cannot be
  read, the run counts as wrapped. Where the top run wraps, the two rects
  must have the same width within 1 pixel, the top rect must be no taller
  than the victim rect plus 1 pixel, and every property in
  `OVERPRINT_WRAP_PROPS` (`line-height`, `text-align`, `white-space`,
  `word-break`, `hyphens`) must be recorded on both runs and equal. Where
  the top run does not wrap, the top rect must be no wider than the victim
  rect plus 1 pixel. A run with no recorded text rect, or with empty text,
  does not overprint.
- `laid_out_apart(dom, a, b)`: two in-flow runs whose line bands do not
  overlap (within 0.5 px) and whose em bands overlap by at most
  `FLOW_EM_OVERLAP_MAX` (0.15) of the smaller font size are laid out apart,
  so their glyphs cannot meet. Both runs are in flow under their nearest
  common ancestor: no box between either run and that ancestor is
  positioned (other than `relative` with no offset), transformed, floated,
  or pulled by a negative margin. To build the bands, read the run's direct
  text rect `t`, which is the union of its line rects, its font size, and its
  resolved line height `lh`. A parsed `line-height` is `lh`; `normal` or an
  invalid value reads as 1.2 times the font size. Read the line pitch `p = line_pitch_px(dom, el, lh)`. Count the
  lines `n = text_line_count(t.height, p, font_size)`, which is one plus the
  rounded value of `(t.height - 1.2 * font_size) / p` when that value is
  above 0, and one otherwise. The content height is
  `c = t.height - (n - 1) * p`. The line inset is `(c - p) / 2`. The em
  inset is `(c - font_size) / 2`. The line band is
  `[t.top + line inset, t.bottom - line inset]`. The em band is
  `[t.top + em inset, t.bottom - em inset]`. A missing or non-finite text
  rect, or an unreadable font size, keeps the collision.
- `line_pitch_px(dom, el, own)`: the pitch of the run's line boxes in px.
  `own` is the run's resolved line height: a parsed `line-height` in px, or
  1.2 times the font size when the value is `normal` or does not parse. For
  a block (a run whose `display` is not `inline`), the pitch is `own`. For an
  inline run, walk from the run's parent to the first ancestor whose
  `display` is neither `inline` nor `contents` (the block that owns the
  inline's line boxes). Read that block's font size; when it does not parse
  or is not above 0, the pitch is `own`. Resolve the block's `line-height` at
  that font size; when the result is finite and greater than `own`, that
  block strut (the gap between the block's lines) is the pitch; otherwise
  the pitch is `own`. When the walk finds no block, the pitch is `own`. An
  11 px inline at `line-height: 11px` inside a 14 px block lands on 14 px
  lines; a taller own line height of 20 px sets the pitch itself.
- `glyph_ink_band(dom, el, rect)`: shrinks a text rect to the glyph ink band
  of a Latin face. The function first calls
  `draws_inside_latin_band(direct_text)`. That test is true only when every
  character is ASCII (U+0000 to U+007F), Unicode whitespace, or one of the
  four currency signs euro (U+20AC), pound (U+00A3), yen (U+00A5), or cent
  (U+00A2). An accented capital, an emoji, or a CJK glyph fails the test.
  The function returns `None` when the test fails or when the font size is
  not a finite value above 0. `text_line_rects` gives the recorded line
  rects. The first line height is the height of the rect with the smallest
  top. The last line height is the height of the rect with the largest
  bottom. When no line rects are recorded and the rect height is under two
  times the font size, both heights are the rect height. When no line rects are recorded and the
  rect height is two times the font size or more, the function returns
  `None`. The top inset is
  `max(0, first line height * 0.75 - font size * 0.8)` and the bottom inset
  is `max(0, last line height * 0.18 - font size * 0.25)`. The band height
  is `rect.height - top inset - bottom inset`. A height that is not finite
  or is 0 or less returns `None`.
- `is_painted_for_occlusion(dom, el)`: true when `checkVisibility()` is not
  false, and no element from the run to the root has `display: none`,
  `visibility: hidden` or `collapse`, `content-visibility: hidden`, or an
  own computed `opacity` of 0.05 or less. The opacity test reads each
  element's own `opacity`; it is not a product. This gate chooses the
  victim and leak-host candidates before the probes. It is separate from
  `painted_at_capture`.
- `occlusion_points_on_lines(dom, el, rect, vw, vh)`: the grid points that
  lie on the element's own recorded line rects (its direct text rect's
  lines), so the covered share is taken over points with text under them.
  These points are the sampling denominator. The full probe rectangle is
  never the denominator when line rects are recorded. Under a rotation or
  skew, and where no point lands on a line, the whole grid stands.
- `is_layered_element(dom, el)`: the element or an ancestor before the body
  is `position: absolute`, `fixed`, or `sticky`. A text-like occluder fails
  only when the victim or the occluder is layered.
- `covering_layer(dom, occ, victim, victim_rect)`: the nearest ancestor of
  the occluder (that does not hold the victim and is not the body) which
  paints an opaque fill over at least half of the victim's box. `None` when
  the occluder itself paints an opaque fill (`paints_opaque_fill`). The
  finding names the layer.
- `glyphs_may_cover(answer, victim, x, y)`: whether text answering a probe
  point may draw over the victim there. A missing or non-finite rect on
  either side keeps the answer. Otherwise the answer covers when its glyph
  band holds the point (within 1 px, `rect_holds_point`) or the two bands
  overlap on both axes. The grid is coarse, so it cannot say where two bands
  collide; an overlap anywhere keeps the answer, and only glyphs clear of the
  victim's cover nothing.
- `drawn_at_most_1px(dom, el)` (in `crates/core/src/browser/painted.rs`):
  the element's text is drawn at 1 px or less. Its computed `font-size`
  parses to 1 px or under (`at_most_1px`) and stays there at the size the
  transforms on it and its ancestors draw it (`drawn_enlargement`);
  `font-size: 1px` under `transform: scale(16)` draws 16 px letters, so it
  reads as text. A victim whose text is drawn at 1 px or less paints no
  glyphs (`occlusion_victim_without_ink`) and is dropped; an occluder's own
  text counts only when it is not drawn at 1 px or less.
- `effective_opacity_dom(dom, el)` (in
  `crates/core/src/browser/element_checks.rs`): the product of the computed
  `opacity` on the element and every ancestor, with an absent value read as
  1. The product returns 0 when it reaches 0.02 or less. This is the
  effective opacity of the victim gate.
- `ai_palette_blur_px(dom, el)` (in
  `crates/core/src/browser/element_checks.rs`): the widest `blur()` radius
  in pixels over the element's own `filter` and every ancestor `filter`,
  with `em` and `rem` read at 16 px. `backdrop-filter` is not read. The
  victim gate drops a run when this value is 4 px or more
  (`OCCLUSION_ILLEGIBLE_BLUR_PX`).
- `SVG_TEXT_TAGS`: `["text", "tspan", "textpath"]` — the SVG elements that
  print text. Every other element inside an `<svg>` draws, so an answer in
  an SVG that is not one of these tags is a graphic, not text.
- `passes_through`: the victim's computed `pointer-events` is `none`
  (`ignores_pointer_events(dom, el)`). The probe is `elementFromPoint`,
  which passes through anything that ignores pointer events. Over such text
  (a floating label laid on its input) the answer is whatever lies under it,
  so a box it names may sit below the text rather than over it and cannot be
  counted; text it names overlaps the victim whichever of the two is on top,
  and an SVG graphic only counts as text there when it is an SVG text tag.
- `border_box_covers_point(dom, el, victim, x, y)`: whether a decorated box
  that answers a probe point covers the text there. A box with an opaque
  fill, a `background-image`, a `backdrop-filter`, or a form control tag
  (`input`, `textarea`, `select`, `button`) covers its rect. Otherwise the
  box counts only through its borders: it covers the point only inside its
  border band (border width plus 1 px), and not at all when a transform
  other than a translation turns or scales it. It takes the victim as an
  argument because it walks up from the box and stops at the first ancestor
  that holds the victim: that ancestor is behind the text, not above it, so
  its fill cannot cover the point. An ancestor above the victim (one that
  does not hold it) that paints an opaque fill at the point — a card's
  bordered row on the card's white face — covers it.
- `GRADIENT_URL_RE`: the `background-image` values `gradient(` or `url(`, case-insensitive. The headline shape skips a card whose `background-image` matches it.
- `fewer_characters_than(text, n)`: true when `text` shows fewer than `n`
  characters on screen. A combining mark (U+0300-U+036F, U+1AB0-U+1AFF,
  U+1DC0-U+1DFF, U+20D0-U+20FF, U+FE00-U+FE0F, U+FE20-U+FE2F,
  U+1F3FB-U+1F3FF, U+E0020-U+E007F, U+E0100-U+E01EF) extends the character
  before it and does not count. A zero-width joiner (U+200D) joins the next
  character to the character before it, so the next character does not count
  either. A regional indicator (U+1F1E6-U+1F1FF) pairs with the next regional
  indicator into one flag, and the pair counts once. Every other character
  counts once. A victim with fewer than 2 showing characters is dropped.

The two victim detections the probe applies before sampling.

- Screen-reader-only (`sr_only`): the victim is visually hidden but
  readable, so nothing covering it hides a reading. `sr_only` feeds the
  victim's rect and client metrics (`width`, `clientWidth`, `height`,
  `clientHeight`) to `is_screen_reader_only_text_style` (in
  `crates/foundation/src/css/measures.rs`). That reads true when the box is
  a tiny (at most 2 by 2 px) `position: absolute` box whose `overflow`,
  `overflow-x` or `overflow-y` is `hidden` or `clip`, when its `clip-path`
  (or `-webkit-clip-path`) is an `inset(...)` that removes the box, or when
  its legacy `clip` is a `rect(...)` that does.
- Sliver-clipped: the victim is probed only where its text is on screen.
  The full rect is dropped under 6 px on an axis. `occlusion_probe_rect` (in
  `crates/core/src/browser/page_checks.rs`) then cuts the full rect by every
  scrolling or clipping ancestor. It walks from the element's parent up to,
  but not including, the document element. An ancestor is a scrolling or
  clipping box when its computed `overflow-x` or `overflow-y` is not
  `visible`; an empty value reads as `visible`. The ancestor rect is its
  border box. On an x clip it sets `left = max(left, ancestor.left)` and
  `right = min(right, ancestor.right)`. On a y clip it sets
  `top = max(top, ancestor.top)` and `bottom = min(bottom, ancestor.bottom)`.
  A clip that cuts the box below 1 px on an axis returns `None` and drops the
  run. Otherwise it returns the cut rect with `x` equal to left, `y` equal to
  top, `width` equal to right minus left, `height` equal to bottom minus top,
  and the four edges. A painted rect under 6 px on an axis drops it too. A
  run whose clip cuts it down to a sliver is dropped rather than sampled.

### Mockup advisory

A finding is advisory when its victim is covered in a drawn product mockup
and is not a leak host. The predicate is
`covered_text_in_mockup_dom(dom, victim)`: no ancestor of the victim matches
`CONTROL_SELECTOR`, and `box_in_mockup_dom(dom, victim)` is true.

`CONTROL_SELECTOR` matches an `a`, `button`, `label`, `summary`, `select`, or
`option`, or an element whose `role` is `button`, `link`, `tab`, `menuitem`,
`option`, `checkbox`, `radio`, or `switch`. Covered text in a control keeps
the finding's registry severity. The box that hosts an inline fill leak is
never advisory.

`box_in_mockup_dom(dom, el)` is true through either path:

- The box sits under an HTML `role="img"`. The walk climbs from the box. A
  `figcaption` on the way up ends the walk with false. A `role="img"` outside
  any `svg` returns true. A `role="img"` inside an `svg` does not count.
- The box sits in, or is itself, a framed demo by structure. Five tests
  define a framed demo.
  - Title bar with three dots. The box's first child is a title bar. The bar
    spans at least 60 percent of the box width. The bar starts within 24 px of
    the box top. The reach is 24 px, or the box's top border width plus top
    padding plus 2 px when that is larger, up to 40 px. The bar is 12 to 72 px
    tall. The floor is 8 px when the bar carries the dots. The box is at least
    twice the bar height and at least 120 px wide. Another child sits under
    the bar. The bar leads with three dots side by side. Each dot is 5 to
    16 px on each side, and the two sides differ by 1.5 px or less. The dot
    radius is at least half its shorter side minus 0.5 px. Each dot is
    painted: its background alpha is above 0.1, or it has a background image
    that is not `none`, or it has a border on all four sides (width above 0,
    colour alpha above 0.1). Each dot has no text and no element
    children. Each dot is not an `a`, `button`, `input`, `li`, `svg`, or
    `img`. The dot and the container that leads the dots carry no pagination
    part in their class list. The three dots sit on one row, in left-to-right
    order, and the last dot ends in the bar's left half. A window whose shown
    text is mostly monospace code is content, not a demo.
  - Preview caption. The caption has one to three words, and one word is
    `preview`. The comparison ignores case and punctuation. The caption sits
    inside a title bar on a box drawn as a frame. A frame box is rounded and
    has a border or a shadow.
  - Scaled or tilted device frame. The box is at least 120 px wide and 80 px
    tall. The box is tilted out of the page plane when the sine of the tilt
    is at least 0.02. Or the box is drawn as a frame and has one uniform
    scale from 0.3 to 0.85. An in-plane turn counts only together with that
    scale. The turn counts when its sine is under 0.01 or at least 0.052.
  - Measured phone frame. The box is 120 to 500 px wide. Its height divided
    by its width is 1.6 to 2.4. Its corner radius is at least 16 px. It has
    a shadow, a border, or a painted face (a fill with alpha 0.5 or more, or
    a background image). It holds an `h:mm` status clock. The clock is a text
    box that holds an `h:mm` time and nothing else. The clock top is within
    50 px of the frame top, and the clock is inside the frame across. The
    clock is the first or the last child of a row. The row is at most 36 px
    tall and spans at least 70 percent of the frame width. The row holds
    another child with no letters. The frame is narrower than 90 percent of
    the page width, and it does not hold the page
    (`landmark_holds_the_page` is false).
  - Frame-sized frame box with a sample caption. The box is at least 120 px
    wide and 80 px tall, is rounded, and has a border or a shadow. A sample
    caption sits on the box or beside it. `has_sample_caption_on` finds a
    caption in the first or the last child. It collapses up to three
    single-child wrappers, needs at least two children, and searches the
    first and the last child up to four levels and 40 nodes each.
    `has_sample_caption_beside` searches the previous sibling, the next
    sibling, and the first and the last child of the parent. The parent is
    not `html`, `body`, or `main`. The walk up stops at a `figcaption`.

The sample caption test is exact. `is_sample_caption(text)` is true as
follows. The raw text has at most `SAMPLE_CAPTION_MAX_WORDS` (16) whitespace
tokens. The label is the words up to the first sentence end (`.`, `!`, `?`,
`:`, `;`, `。`, `：`), the first separator (`·`, `•`, `|`, `—`, `–`, `-`), or
the first comma that follows an illustrative word. The label holds one to
three words. The caption is true when one word is `illustrative`; or the
first word is `fictional`, the second word, when present, is a sample noun
or `company`, and the third word, when present, is a sample noun or `only`;
or the first word is in `SAMPLE_WORDS` (`sample`, `example`, `demo`, `mock`,
`dummy`, `placeholder`), the second word is in `SAMPLE_NOUNS` (`data`,
`figures`, `numbers`, `values`), and the third word, when present, is
`only`.

`is_sample_caption_node` accepts only a `p`, `span`, `div`, `small`, `em`,
`i`, `strong`, `b`, or `figcaption` with no `role`, no element children, and
direct text that `is_sample_caption` accepts. The node is not inside, up to
three ancestors, a `code`, `pre`, `kbd`, `samp`, `a`, `button`, `label`, or
`summary`, a heading, or a control role. Its immediate parent holds no other
text.

`landmark_holds_the_page` is true when the box holds an `h1`, when the walk
visits more than 2000 nodes, or when the box's visible non-whitespace text
count times 2 is at least the page's visible text count. Script, style,
noscript, and template text is not counted. `PAGINATION_PARTS` holds
`bullet`, `bullets`, `indicator`, `indicators`, `pager`, and `pagination`. A
class token splits at `-`, `_`, `:`, `/`, and `.`, and at a lower-to-upper
case boundary, lowers its parts, and matches a part when it equals a set
word.

A mockup class or id is not read, because an `illustration` names a feature
tile's picture as often as a mockup.

A finding is advisory only when `covered_text_in_mockup_dom` is true. The box
whose fill leaks onto a neighbour keeps the finding's severity, and so does
covered text in a control.

## 5. Result JSON

```json
{
  "check": "text-occlusion",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "text-occlusion",
      "severity": "warning",
      "message": ".headline \"A headline that hides\" is 55% covered by an opaque element (.cover)",
      "selector": ".headline",
      "file": null,
      "line": 0,
      "snippet": "A headline that hides",
      "values": { "coveredPercent": 55, "kind": "box", "occluder": ".cover" },
      "advisory": false
    }
  ],
  "inputs": { "coveredPercent": 55, "kind": "box" },
  "evidence": { "url": "https://example.com/" },
  "notes": []
}
```

`values.kind` is `box`, `border`, `text`, or `graphic`.

## 6. Examples

Should flag. An opaque layer covers a headline.

```html
<style>
  .wrap { position: relative; }
  .cover { position: absolute; left: 0; top: 0; width: 200px; height: 40px; background: #000; }
</style>
<div class="wrap">
  <h1 class="headline">A headline that hides under the bar.</h1>
  <div class="cover"></div>
</div>
```

Should pass. The headline sits above the layer.

```html
<style>
  .wrap { position: relative; }
  .cover { position: absolute; left: 0; top: 60px; width: 200px; height: 40px; background: #000; }
</style>
<div class="wrap">
  <h1 class="headline">A headline with clear air below it.</h1>
  <div class="cover"></div>
</div>
```

Fixture: `tests/fixtures/antipatterns/text-occlusion.html`. The shape and
buried variants cover the other two forms.

Verified against: fixtures `tests/fixtures/antipatterns/text-occlusion.html`, `text-occlusion-buried.html`, `text-occlusion-scaled-1px.html`, and `text-occlusion-shapes.html`; the detect goldens have no text-occlusion finding because the rule is browser-only, and the browser tests `crates/browser/tests/covered_text.rs` and `crates/browser/tests/measured_boxes.rs` cover the shapes.

## 7. Source fidelity

The Rust law is `check_text_occlusion_dom` in
`crates/core/src/browser/page_checks.rs`, with `occlusion_probe_points`,
`occlusion_grid`, `is_opaque_decorated_box`, `covering_layer`, and the
inline-leak block. The same file holds `occlusion_probe_rect`,
`glyph_ink_band`, and `draws_inside_latin_band`. The opaque-box helper also
lives in `crates/core/src/checks/measures.rs`. The mockup advisory predicates
`covered_text_in_mockup_dom` and `box_in_mockup_dom` live in
`crates/core/src/browser/decorative_text.rs`. The framed-demo decisions
`in_framed_demo` and `is_demo_frame` live in
`crates/core/src/checks/text_context.rs`, and `crates/core/src/browser/text_context.rs`
adapts the `Dom` probe for them. The JavaScript original is
`checks.mjs#checkTextOcclusionDOM`. No `JS-PARITY` note exists. The code is
embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `live` or `audit` verb.
With no runner, the runnable script below uses `playwright`. It collects each
text element's rect, drops victims at effective opacity 0.02 or below or
blurred by 4 px or more, samples the grid with `document.elementFromPoint`,
compares the answer's background and border against the gates, and applies
the layered gate to text occluders. The script uses the section 4
definitions: effective opacity is the product of the element's own opacity
and every ancestor's opacity, with an absent value read as 1, and the blur
subject is the widest `blur()` radius over the element's own `filter` and
every ancestor `filter` (`em` and `rem` at 16 px, `backdrop-filter`
excluded). It implements only the probe shape; it
approximates `glyphs_may_cover` with the answer's rect, and it omits the
screen-reader-only and sliver victim filters. It cannot prove the glyph-level
overprint exemptions without text rects, and it skips the headline and
inline-leak shapes.

```javascript
#!/usr/bin/env node
// Fallback for text-occlusion, probe shape only. Node.js + playwright.
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(250);

  const findings = await page.evaluate(() => {
    const vw = window.innerWidth, vh = window.innerHeight;
    const out = [];
    const rectsOf = (el) => {
      const r = el.getBoundingClientRect();
      return { left: r.left, top: r.top, width: r.width, height: r.height };
    };
    const effectiveOpacity = (el) => {
      let o = 1;
      let cur = el;
      while (cur && cur !== document.documentElement) {
        const raw = getComputedStyle(cur).opacity;
        o *= raw === "" ? 1 : (parseFloat(raw) || 0);
        if (o <= 0.02) return 0;
        cur = cur.parentElement;
      }
      return o;
    };
    const blurPx = (el) => {
      let widest = 0;
      let cur = el;
      while (cur && cur !== document.documentElement) {
        const filter = getComputedStyle(cur).filter;
        const re = /blur\(([0-9.]+)(px|rem|em)?\)/gi;
        let m;
        while ((m = re.exec(filter))) {
          const n = parseFloat(m[1]);
          if (!isFinite(n)) continue;
          const unit = (m[2] || "px").toLowerCase();
          const px = unit === "rem" || unit === "em" ? n * 16 : n;
          if (px > widest) widest = px;
        }
        cur = cur.parentElement;
      }
      return widest;
    };
    const isLayered = (el) => {
      let cur = el;
      while (cur && cur !== document.body) {
        const p = getComputedStyle(cur).position;
        if (p === "absolute" || p === "fixed" || p === "sticky") return true;
        cur = cur.parentElement;
      }
      return false;
    };
    const opaqueDecorated = (el) => {
      const cs = getComputedStyle(el);
      const m = cs.backgroundColor.match(/rgba?\(([^)]+)\)/);
      if (m) {
        const parts = m[1].split(",");
        const a = parts.length > 3 ? parseFloat(parts[3]) : 1;
        if (a > 0.6) return true;
      }
      let sides = 0;
      for (const side of ["Top", "Right", "Bottom", "Left"]) {
        const w = parseFloat(cs[`border${side}Width`]) || 0;
        if (w <= 0) continue;
        const cm = cs[`border${side}Color`].match(/rgba?\(([^)]+)\)/);
        const a = cm && cm[1].split(",").length > 3 ? parseFloat(cm[1].split(",")[3]) : 1;
        if (a > 0.3) sides += 1;
      }
      return sides >= 2;
    };
    const isText = (el) => {
      const own = Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .map((n) => n.textContent).join(" ").trim();
      return own.length >= 2;
    };

    for (const el of document.querySelectorAll("body *")) {
      const tag = el.tagName.toLowerCase();
      if (["script", "style", "noscript", "template", "title"].includes(tag)) continue;
      const text = isText(el) ? Array.from(el.childNodes).filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent).join(" ").trim() : "";
      if (!text) continue;
      const r = rectsOf(el);
      if (effectiveOpacity(el) <= 0.02) continue;
      if (blurPx(el) >= 4) continue;
      if (r.width < 6 || r.height < 6) continue;
      const cols = Math.max(6, Math.min(30, Math.round(r.width / 12)));
      const rows = Math.max(1, Math.min(4, Math.round(r.height / 14)));
      let total = 0, occluded = 0;
      let occ = null, kind = "";
      for (let i = 0; i < cols; i++) {
        const x = r.left + r.width * ((i + 0.5) / cols);
        if (x < 1 || x > vw - 1) continue;
        for (let j = 0; j < rows; j++) {
          const y = r.top + r.height * ((j + 0.5) / rows);
          if (y < 1 || y > vh - 1) continue;
          total += 1;
          const top = document.elementFromPoint(x, y);
          if (!top || top === el || el.contains(top) || top.contains(el)) continue;
          if (parseFloat(getComputedStyle(top).opacity) <= 0.02) continue;
          if (["img", "video", "canvas", "picture"].includes(top.tagName.toLowerCase())) continue;
          const boxHere = (() => { const t = top.getBoundingClientRect(); return x >= t.left && x <= t.right && y >= t.top && y <= t.bottom; })();
          if (boxHere && opaqueDecorated(top)) {
            occluded += 1;
            if (!occ) { occ = top; kind = "box"; }
          } else if (isText(top)) {
            occluded += 1;
            if (!occ) { occ = top; kind = "text"; }
          }
        }
      }
      if (!occ || total === 0) continue;
      const frac = occluded / total;
      const floor = (kind === "text") ? 0.45 : 0.3;
      if (frac < floor) continue;
      if (kind === "text" && !isLayered(el) && !isLayered(occ)) continue;
      const name = (n) => n.tagName.toLowerCase() + (n.className && typeof n.className === "string" ? "." + n.className.trim().split(/\s+/).join(".") : "");
      out.push({
        selector: name(el),
        covered: Math.round(frac * 100),
        kind,
        occluder: name(occ),
        text: text.slice(0, 24),
      });
    }
    return out;
  });

  const result = findings.map((f) => ({
    check: "text-occlusion",
    severity: "warning",
    message: `${f.selector} "${f.text}" is ${f.covered}% covered by ${f.kind === "text" ? "overlapping text" : "an opaque element"} (${f.occluder})`,
    selector: f.selector,
    file: null,
    line: 0,
    snippet: f.text,
    values: { coveredPercent: f.covered, kind: f.kind, occluder: f.occluder },
    advisory: false,
  }));

  console.log(JSON.stringify({
    check: "text-occlusion",
    surface: "browser",
    target: process.argv[2] || "https://example.com/",
    status: result.length ? "fail" : "pass",
    severity: "warning",
    findings: result,
    inputs: {},
    evidence: {},
    notes: [],
  }, null, 2));

  await browser.close();
})();
```

## 9. Limits

- An overprint that redraws the same glyphs at the same origin is not a
  collision.
- A form control covers its rect on purpose and is judged as a box.
- Text that ignores pointer events lets the probe pass through it, so an
  answer below it is not counted.
- A carousel that moved between capture and answer describes a layout the
  capture never measured and is not counted.
- A victim that is screen-reader-only or clipped to a sliver is not sampled.
- A box that counts only through its borders covers a point only inside its
  border band, and not at all under a transform that turns or scales it.
- Two text-like runs inside the same `<svg>` element are one drawing, not
  occlusion, and are not reported. The victim and the occluder must have the
  same non-empty nearest `<svg>` ancestor for this exemption.
- The 4 px blur gate reads the widest `blur()` radius over the run's own
  `filter` and every ancestor `filter`; `em` and `rem` read at 16 px, and
  `backdrop-filter` is not read.
- Effective opacity is the product of the run's own `opacity` and every
  ancestor's `opacity`, with an absent value read as 1. A product at 0.02 or
  below is not a victim.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkTextOcclusionDOM` is not in this
checkout; the Rust port below is the reference implementation. The named
helpers `is_marqueeish`, `is_pinned_overlay`, `is_scroller_arrow`,
`buried_under_answer`, `buried_under_the_page`, `paints_opaque_fill`,
`painted_at_capture`, `fill_paints_its_border_box`, `composited_plainly`,
`curtain_layer`, `overprints`,
`laid_out_apart`, `line_pitch_px`, `glyphs_may_cover`, `glyph_ink_band`,
`occlusion_points_on_lines`, `fewer_characters_than`,
`covered_text_in_mockup_dom`, `is_layered_element`, `covering_layer`,
`effective_opacity_dom`, and `ai_palette_blur_px` are defined in section 4,
"Named helpers" and "Mockup advisory". The decisive logic follows.

```rust
// crates/core/src/browser/page_checks.rs:83
// A `background-image` that names a gradient or a picture: `gradient(` or
// `url(`, case-insensitive.
re!(GRADIENT_URL_RE, format!("({}|{})\\", js::ci("gradient"), js::ci("url")));
```

```rust
// crates/core/src/browser/page_checks.rs:3960-3975
pub fn is_layered_element(dom: &dyn Dom, el: ElId) -> bool {
    let body = dom.body();
    let mut cur = Some(el);
    while let Some(c) = cur {
        if Some(c) == body {
            break;
        }
        let pos = dom.style(c, "position");
        let pos = if pos.is_empty() { "static".to_string() } else { pos };
        if pos == "absolute" || pos == "fixed" || pos == "sticky" {
            return true;
        }
        cur = dom.parent(c);
    }
    false
}
```

```rust
// crates/core/src/browser/element_checks.rs:358-375
/// JS: checks.mjs#effectiveOpacityDOM(el)
pub fn effective_opacity_dom(dom: &dyn Dom, el: ElId) -> f64 {
    let mut o = 1.0f64;
    let mut cur = Some(el);
    while let Some(c) = cur {
        let raw = dom.style(c, "opacity");
        let v = if raw.is_empty() {
            "1".to_string()
        } else {
            raw
        };
        o *= parse_float(&v);
        if o <= 0.02 {
            return 0.0;
        }
        cur = dom.parent(c);
    }
    o
}
```

```rust
// crates/core/src/browser/element_checks.rs:3866-3903
/// The widest `blur()` radius in a filter-shaped value, in px.
pub(crate) fn blur_radius_px(value: &str) -> f64 {
    let mut widest = 0.0f64;
    for m in BLUR_FN_RE.captures_iter(value) {
        let n = parse_float(m.get(1).map(|g| g.as_str()).unwrap_or(""));
        if !n.is_finite() {
            continue;
        }
        let unit = js::to_lower_case(m.get(2).map(|g| g.as_str()).unwrap_or("px"));
        let px = if unit == "rem" || unit == "em" {
            n * 16.0
        } else {
            n
        };
        if px > widest {
            widest = px;
        }
    }
    widest
}

/// The blur that reaches this element's own paint: its `filter` plus every
/// ancestor `filter`, because a blurred wrapper blurs the whole subtree it
/// renders. `backdrop-filter` is deliberately not read here: it blurs what
/// sits behind the element, and the element's own background paints on top
/// of that, sharp.
pub(crate) fn ai_palette_blur_px(dom: &dyn Dom, el: ElId) -> f64 {
    let mut widest = 0.0f64;
    let mut cur = Some(el);
    while let Some(c) = cur {
        let px = blur_radius_px(&dom.style(c, "filter"));
        if px > widest {
            widest = px;
        }
        cur = dom.parent(c);
    }
    widest
}
```

```rust
// crates/core/src/browser/page_checks.rs:4271, 4284-4341
const FLOW_EM_OVERLAP_MAX: f64 = 0.15;

fn laid_out_apart(dom: &dyn Dom, a: ElId, b: ElId) -> bool {
    let a_chain: Vec<ElId> = ancestors_inclusive(dom, a);
    let Some(common) = ancestors_inclusive(dom, b).into_iter().find(|n| a_chain.contains(n)) else {
        return false;
    };
    if common == a || common == b {
        return false;
    }
    let in_flow = |el: ElId| {
        ancestors_inclusive(dom, el).into_iter().take_while(|n| *n != common).all(|n| {
            let position = dom.style(n, "position");
            let offset_free = ["top", "right", "bottom", "left"].iter().all(|k| {
                // An offset the capture did not record may move the box.
                let v = dom.style(n, k);
                v == "auto" || parse_float(&v) == 0.0
            });
            let placed = match position.as_str() {
                "" | "static" => true,
                "relative" => offset_free,
                _ => false,
            };
            let transform = dom.style(n, "transform");
            let float = dom.style(n, "cssFloat");
            placed
                && (transform.is_empty() || transform == "none")
                && (float.is_empty() || float == "none")
                && ["marginTop", "marginRight", "marginBottom", "marginLeft"]
                    .iter()
                    .all(|k| !(parse_float(&dom.style(n, k)) < 0.0))
        })
    };
    if !in_flow(a) || !in_flow(b) {
        return false;
    }
    // (line band, em band, font size) of an element's own text.
    let bands = |el: ElId| -> Option<(f64, f64, f64, f64, f64)> {
        let t = dom.direct_text_rect(el).filter(|r| r.all_finite() && r.height > 0.0)?;
        let font_size = parse_float(&dom.style(el, "fontSize"));
        if !(font_size.is_finite() && font_size > 0.0) {
            return None;
        }
        let own = resolve_length_px(Some(&dom.style(el, "lineHeight")), font_size)
            .filter(|lh| lh.is_finite() && *lh > 0.0)
            .unwrap_or(font_size * 1.2);
        let pitch = super::text_geometry::line_pitch_px(dom, el, own);
        let lines = super::text_geometry::text_line_count(t.height, pitch, font_size);
        let content = t.height - (lines - 1.0) * pitch;
        let line_inset = (content - pitch) / 2.0;
        let em_inset = (content - font_size) / 2.0;
        Some((t.top + line_inset, t.bottom - line_inset, t.top + em_inset, t.bottom - em_inset, font_size))
    };
    let (Some(x), Some(y)) = (bands(a), bands(b)) else {
        return false;
    };
    let lines_apart = x.1 <= y.0 + 0.5 || y.1 <= x.0 + 0.5;
    let em_overlap = js::math_min(x.3, y.3) - js::math_max(x.2, y.2);
    lines_apart && em_overlap <= js::math_min(x.4, y.4) * FLOW_EM_OVERLAP_MAX
}
```

The line pitch `laid_out_apart` passes to `text_line_count`:

```rust
// crates/core/src/browser/text_geometry.rs:191-217
/// The line-height `el`'s text is set at, for an element with its own
/// resolved `own` line-height. An inline element's line boxes belong to the
/// block around it, whose strut sets the pitch when it is taller than the
/// inline's own: an 11px link run at `line-height: 11px` inside a 14px block
/// lands on 14px lines. A block whose line-height cannot be resolved
/// (`normal`) leaves the element's own value, as before.
pub fn line_pitch_px(dom: &dyn Dom, el: ElId, own: f64) -> f64 {
    if dom.style(el, "display") != "inline" {
        return own;
    }
    let mut cur = dom.parent(el);
    while let Some(p) = cur {
        let display = dom.style(p, "display");
        if display != "inline" && display != "contents" {
            let font_size = parse_float(&dom.style(p, "fontSize"));
            if !(font_size.is_finite() && font_size > 0.0) {
                return own;
            }
            return match resolve_length_px(Some(&dom.style(p, "lineHeight")), font_size) {
                Some(block) if block.is_finite() && block > own => block,
                _ => own,
            };
        }
        cur = dom.parent(p);
    }
    own
}
```

```rust
// crates/core/src/browser/page_checks.rs:4091-4147
/// JS `paintedRect(el, rect)`: the part of an element that is actually
/// painted, after every scrolling or clipping ancestor has had its say.
/// getBoundingClientRect reports where a box would be if nothing cut it off;
/// the elementFromPoint probe must only sample coordinates the text is painted
/// at (sticky footers under scroll regions otherwise read as burying the
/// clipped-away half). Border box on purpose: it errs toward probing. `None`
/// when a clip cuts the box down to less than a pixel.
pub fn occlusion_probe_rect(dom: &dyn Dom, el: ElId, rect: &Rect) -> Option<Rect> {
    let mut left = rect.left;
    let mut top = rect.top;
    let mut right = rect.right;
    let mut bottom = rect.bottom;
    let doc_el = dom.document_element();
    let mut cur = dom.parent(el);
    while let Some(c) = cur {
        if Some(c) == doc_el {
            break;
        }
        let ov = |k: &str| {
            let v = dom.style(c, k);
            if v.is_empty() {
                "visible".to_string()
            } else {
                v
            }
        };
        let clips_x = ov("overflowX") != "visible";
        let clips_y = ov("overflowY") != "visible";
        if !clips_x && !clips_y {
            cur = dom.parent(c);
            continue;
        }
        let b = dom.rect(c);
        if clips_x {
            left = js::math_max(left, b.left);
            right = js::math_min(right, b.right);
        }
        if clips_y {
            top = js::math_max(top, b.top);
            bottom = js::math_min(bottom, b.bottom);
        }
        if right - left < 1.0 || bottom - top < 1.0 {
            return None;
        }
        cur = dom.parent(c);
    }
    Some(Rect {
        x: left,
        y: top,
        width: right - left,
        height: bottom - top,
        top,
        right,
        bottom,
        left,
    })
}
```

```rust
// crates/core/src/browser/page_checks.rs:4388-4394
/// Whether every character draws inside the ascender-to-descender band of a
/// Latin face: ASCII, common currency signs and spaces. An accented capital,
/// an emoji or a CJK glyph reaches further, and its content area stands.
fn draws_inside_latin_band(text: &str) -> bool {
    text.chars()
        .all(|c| c.is_ascii() || c.is_whitespace() || matches!(c, '€' | '£' | '¥' | '¢'))
}
```

```rust
// crates/core/src/browser/page_checks.rs:4378-4445
const INK_ASCENT_SHARE_MIN: f64 = 0.75;
const INK_ASCENT_SHARE_MAX: f64 = 0.82;
const INK_ASCENDER_EM: f64 = 0.8;
const INK_DESCENDER_EM: f64 = 0.25;

fn glyph_ink_band(dom: &dyn Dom, el: ElId, rect: &Rect) -> Option<Rect> {
    if !draws_inside_latin_band(&direct_text(dom, el)) {
        return None;
    }
    let font_size = parse_float(&dom.style(el, "fontSize"));
    if !(font_size.is_finite() && font_size > 0.0) {
        return None;
    }
    let lines = dom
        .text_line_rects(el)
        .filter(|l| !l.is_empty() && l.iter().all(|r| r.all_finite()));
    let (first_height, last_height) = match &lines {
        Some(l) => {
            let first = l.iter().fold(None::<&Rect>, |a, r| match a {
                Some(a) if a.top <= r.top => Some(a),
                _ => Some(r),
            })?;
            let last = l.iter().fold(None::<&Rect>, |a, r| match a {
                Some(a) if a.bottom >= r.bottom => Some(a),
                _ => Some(r),
            })?;
            (first.height, last.height)
        }
        None if rect.height < font_size * 2.0 => (rect.height, rect.height),
        None => return None,
    };
    let top_inset = math_max(0.0, first_height * INK_ASCENT_SHARE_MIN - font_size * INK_ASCENDER_EM);
    let bottom_inset = math_max(
        0.0,
        last_height * (1.0 - INK_ASCENT_SHARE_MAX) - font_size * INK_DESCENDER_EM,
    );
    let height = rect.height - top_inset - bottom_inset;
    if height.is_nan() || height <= 0.0 {
        return None;
    }
    Some(Rect::from_xywh(rect.left, rect.top + top_inset, rect.width, height))
}
```

```rust
// crates/core/src/browser/page_checks.rs:4540-4583
fn covering_layer(dom: &dyn Dom, occ: ElId, victim: ElId, victim_rect: &Rect) -> Option<ElId> {
    let area = victim_rect.width * victim_rect.height;
    if !(area > 0.0) || paints_opaque_fill(dom, occ) {
        return None;
    }
    let mut cur = dom.parent(occ);
    while let Some(c) = cur {
        if dom.contains(c, victim) || Some(c) == dom.body() {
            return None;
        }
        if paints_opaque_fill(dom, c) {
            let r = dom.rect(c);
            let ix = math_max(0.0, math_min(r.right, victim_rect.right) - math_max(r.left, victim_rect.left));
            let iy = math_max(0.0, math_min(r.bottom, victim_rect.bottom) - math_max(r.top, victim_rect.top));
            if ix * iy >= 0.5 * area {
                return Some(c);
            }
        }
        cur = dom.parent(c);
    }
    None
}

fn buried_under_answer(dom: &dyn Dom, stack: &[ElId], victim: ElId) -> bool {
    let Some(at) = stack.iter().position(|&e| e == victim) else {
        return false;
    };
    stack[..at].iter().skip(1).any(|&layer| {
        matches!(tag_lower(dom, layer).as_str(), "img" | "video" | "canvas" | "picture")
            || (dom.contains(layer, victim) && paints_opaque_fill(dom, layer))
    })
}
```

```rust
// crates/core/src/browser/page_checks.rs:4343-4375
pub fn rect_holds_point(rect: &Rect, x: f64, y: f64) -> bool {
    const SLACK: f64 = 1.0;
    rect.width > 0.0
        && rect.height > 0.0
        && x >= rect.left - SLACK
        && x <= rect.right + SLACK
        && y >= rect.top - SLACK
        && y <= rect.bottom + SLACK
}

/// Whether text answering a probe point may draw over the victim there. Its
/// glyphs hold the point, or they meet the victim's glyphs somewhere: the
/// grid is coarse, so an overlap anywhere keeps the answer. Only glyphs
/// clear of the victim's cover nothing. A text rect the capture did not
/// record, on either side, keeps the answer.
fn glyphs_may_cover(answer: Option<Rect>, victim: Option<&Rect>, x: f64, y: f64) -> bool {
    let Some(answer) = answer.filter(|r| r.all_finite()) else {
        return true;
    };
    let Some(victim) = victim else {
        return true;
    };
    rect_holds_point(&answer, x, y)
        || (answer.left < victim.right
            && victim.left < answer.right
            && answer.top < victim.bottom
            && victim.top < answer.bottom)
}
```

```rust
// crates/core/src/browser/page_checks.rs:4598-4646
fn curtain_layer(dom: &dyn Dom, el: ElId) -> Option<ElId> {
    let body = dom.body();
    let mut cur = Some(el);
    while let Some(c) = cur {
        if Some(c) == body {
            return None;
        }
        if matches!(dom.style(c, "position").as_str(), "sticky" | "fixed") {
            let z = js::trim(&dom.style(c, "zIndex")).to_string();
            let n = parse_float(&z);
            let numeric = !z.is_empty() && z.bytes().all(|b| b.is_ascii_digit() || b == b'-');
            let bottom_anchored = dom.style(c, "top") == "auto" && dom.style(c, "bottom").ends_with("px");
            return (numeric && n.is_finite() && n <= 0.0 && bottom_anchored).then_some(c);
        }
        cur = dom.parent(c);
    }
    None
}

const CURTAIN_COVER_MIN_ALPHA: f64 = 0.95;

fn buried_under_the_page(dom: &dyn Dom, stack: &[ElId], victim: ElId, layer: ElId) -> bool {
    let Some(at) = stack.iter().position(|&e| e == victim) else {
        return false;
    };
    stack[..at].iter().any(|&box_| {
        !dom.contains(box_, victim)
            && !dom.contains(layer, box_)
            && parse_any_color(Some(&dom.style(box_, "backgroundColor")))
                .is_some_and(|c| c.alpha_or_one() >= CURTAIN_COVER_MIN_ALPHA)
            && fill_paints_its_border_box(dom, box_)
            && composited_plainly(dom, box_)
            && painted_at_capture(dom, box_)
            && effective_opacity_dom(dom, box_) >= CURTAIN_COVER_MIN_ALPHA
    })
}
```

```rust
// crates/core/src/browser/page_checks.rs:4022-4026
/// Whether a decorated box counts through its own fill, the first of the two
/// ways `is_opaque_decorated_box` accepts it.
fn paints_opaque_fill(dom: &dyn Dom, el: ElId) -> bool {
    parse_any_color(Some(&dom.style(el, "backgroundColor"))).is_some_and(|c| c.alpha_or_one() > 0.6)
}
```

```rust
// crates/core/src/browser/page_checks.rs:4648-4675
/// Whether `el`'s background reaches the edge of its box: clipped to the
/// border box, or to the padding box of a box whose borders are all 0.
fn fill_paints_its_border_box(dom: &dyn Dom, el: ElId) -> bool {
    ["backgroundClip", "webkitBackgroundClip"].iter().all(|prop| match dom.style(el, prop).as_str() {
        "" | "border-box" => true,
        "padding-box" => ["Top", "Right", "Bottom", "Left"]
            .iter()
            .all(|s| parse_float(&dom.style(el, &format!("border{s}Width"))) == 0.0),
        _ => false,
    })
}

/// Whether `el` and every box above it composite as plain paint: no
/// `mix-blend-mode` other than `normal`, no `filter`, no mask and no
/// clip-path.
fn composited_plainly(dom: &dyn Dom, el: ElId) -> bool {
    let mut cur = Some(el);
    while let Some(c) = cur {
        if !matches!(dom.style(c, "mixBlendMode").as_str(), "normal" | "")
            || !matches!(dom.style(c, "filter").as_str(), "none" | "")
            || super::text_layers::masked_or_clipped(dom, c)
        {
            return false;
        }
        cur = dom.parent(c);
    }
    true
}
```

```rust
// crates/core/src/browser/page_checks.rs:3987-4009
/// Whether `el` can be a victim or a leak host for the probes. Closed
/// `<details>` content is hidden through `::details-content`, which no
/// element's computed style reports, so the browser's own verdict comes
/// first. The opacity test reads each element's own computed `opacity`, not
/// a product.
pub fn is_painted_for_occlusion(dom: &dyn Dom, el: ElId) -> bool {
    if dom.check_visibility(el) == Some(false) {
        return false;
    }
    let mut cur = Some(el);
    while let Some(c) = cur {
        let visibility = js::to_lower_case(&dom.style(c, "visibility"));
        if dom.style(c, "display") == "none" || visibility == "hidden" || visibility == "collapse" {
            return false;
        }
        if pf0(&dom.style(c, "opacity")) <= 0.05 {
            return false;
        }
        if js::to_lower_case(&dom.style(c, "contentVisibility")) == "hidden" {
            return false;
        }
        cur = dom.parent(c);
    }
    true
}
```

```rust
// crates/core/src/browser/painted.rs:459-462
/// Whether a visitor sees `el` painted at rest, counting its own opacity.
pub fn painted_at_capture(dom: &dyn Dom, el: ElId) -> bool {
    unpainted_at_capture(dom, el, OwnOpacity::Counts).is_none()
}
```

```rust
// crates/core/src/browser/text_layers.rs:225-234
/// Whether a mask or a `clip-path` on `node` can leave part of its box
/// unpainted, so its box covering something is no proof its paint does (a
/// photo faded out by a `mask-image` gradient).
pub(crate) fn masked_or_clipped(dom: &dyn Dom, node: ElId) -> bool {
    masked(dom, node)
        || ["clipPath", "webkitClipPath"].iter().any(|prop| {
            let value = dom.style(node, prop);
            let value = js::trim(&value);
            !value.is_empty() && value != "none"
        })
}
```

```rust
// crates/core/src/browser/page_checks.rs:4719-4805
const OVERPRINT_GLYPH_PROPS: &[&str] = &[
    "fontFamily",
    "fontSize",
    "fontWeight",
    "fontStyle",
    "fontStretch",
    "fontVariant",
    "fontVariantCaps",
    "fontFeatureSettings",
    "letterSpacing",
    "wordSpacing",
    "textTransform",
];
const OVERPRINT_WRAP_PROPS: &[&str] = &["lineHeight", "textAlign", "whiteSpace", "wordBreak", "hyphens"];
const OVERPRINT_WRAP_LINES: f64 = 1.5;

/// The height one line of `el`'s text takes: its `line-height` in pixels,
/// or 1.2 of its font size where that is `normal`. `None` where the font size
/// is not recorded.
fn one_line_px(dom: &dyn Dom, el: ElId) -> Option<f64> {
    let font = parse_float(&dom.style(el, "fontSize"));
    if !(font.is_finite() && font > 0.0) {
        return None;
    }
    let line = parse_float(&dom.style(el, "lineHeight"));
    let line = if line.is_finite() && line > 0.0 { line } else { 0.0 };
    Some(line.max(font * 1.2))
}

fn overprints(dom: &dyn Dom, top: ElId, victim: ElId) -> bool {
    // A top run on one line redraws the start of the victim's first line,
    // where it is no wider than the victim's text. A top run that wraps
    // breaks where its width runs out, and its later lines land on the
    // victim's only where the victim breaks at the same width.
    let mut wraps = true;
    let same_origin = match (dom.direct_text_rect(top), dom.direct_text_rect(victim)) {
        (Some(a), Some(b)) if a.all_finite() && b.all_finite() => {
            wraps = match one_line_px(dom, top) {
                Some(line) => a.height > line * OVERPRINT_WRAP_LINES,
                None => true,
            };
            let placed = if wraps {
                (a.width - b.width).abs() <= 1.0 && a.height <= b.height + 1.0
            } else {
                a.width <= b.width + 1.0
            };
            (a.left - b.left).abs() <= 1.0 && (a.top - b.top).abs() <= 1.0 && placed
        }
        _ => false,
    };
    let equal = |p: &&str| {
        let v = dom.style(top, p);
        !v.is_empty() && v == dom.style(victim, p)
    };
    if !same_origin
        || !OVERPRINT_GLYPH_PROPS.iter().all(equal)
        || (wraps && !OVERPRINT_WRAP_PROPS.iter().all(equal))
    {
        return false;
    }
    let top_text = collapse_ws(js::trim(&element_direct_text(dom, top)));
    let victim_text = collapse_ws(js::trim(&element_direct_text(dom, victim)));
    !top_text.is_empty() && victim_text.starts_with(top_text.as_str())
}
```

```rust
// crates/core/src/browser/page_checks.rs:4454-4507 (is_scroller_arrow, trimmed)
fn is_scroller_arrow(dom: &dyn Dom, top: ElId, victim: ElId) -> bool {
    let mut control = None;
    let mut cur = Some(top);
    for _ in 0..3 {
        let Some(c) = cur else { break };
        let tag = tag_lower(dom, c);
        if tag == "button"
            || tag == "a"
            || dom.attr(c, "role").is_some_and(|r| js::to_lower_case(js::trim(&r)) == "button")
        {
            control = Some(c);
            break;
        }
        cur = dom.parent(c);
    }
    let Some(control) = control else { return false };
    let pos = dom.style(control, "position");
    if pos != "absolute" && pos != "fixed" {
        return false;
    }
    // Walk the victim's ancestors for a sideways scroller the control is not
    // inside: it must overflow, the control be at most a quarter of its width,
    // span its height, and sit at one of its ends.
    /* ... */
}
```

```rust
// crates/core/src/browser/page_checks.rs:4818-4892 (skip closures, trimmed)
    let is_floated = |el: ElId| -> bool {
        let f = /* cssFloat, else float, else "none" */;
        let f = js::to_lower_case(&f);
        f == "left" || f == "right"
    };
    let is_marqueeish = |el: ElId| -> bool {
        if names_marquee(el) {
            return true;
        }
        // Up to MARQUEE_TRACK_MAX_DEPTH (4) ancestors before the body: an
        // ancestor running an animation whose name matches MARQUEE_ANIM_RE,
        // or that carries a marquee name, is the moving track.
        /* ... */
    };
    let is_pinned_overlay = |el: ElId| -> bool {
        // The answer or an ancestor before the body is position fixed or
        // sticky.
        /* ... */
    };
```

```rust
// crates/core/src/checks/measures.rs:1080-1102
pub fn is_opaque_decorated_box(cs: Option<&dyn StyleMap>) -> bool {
    let Some(cs) = cs else { return false };
    let bg_raw = prop_or_empty(cs, "backgroundColor");
    if let Some(bg) = color::parse_any_color(Some(&bg_raw)) {
        if bg.alpha_or_one() > 0.6 {
            return true;
        }
    }
    let mut border_sides = 0usize;
    for side in ["Top", "Right", "Bottom", "Left"] {
        let w = parse_float_or_zero(cs.prop(&format!("border{}Width", side)).as_deref());
        if w <= 0.0 {
            continue;
        }
        let bc_raw = prop_or_empty(cs, &format!("border{}Color", side));
        if let Some(bc) = color::parse_any_color(Some(&bc_raw)) {
            if bc.alpha_or_one() > 0.3 {
                border_sides += 1;
            }
        }
    }
    border_sides >= 2
}
```

```rust
// crates/core/src/browser/page_checks.rs:4150-4189
fn occlusion_grid(rect: &Rect) -> (f64, f64) {
    let cols = math_max(6.0, math_min(30.0, math_round(rect.width / 12.0)));
    let rows = math_max(1.0, math_min(4.0, math_round(rect.height / 14.0)));
    (cols, rows)
}

pub fn occlusion_grid_size(rect: &Rect) -> usize {
    let (cols, rows) = occlusion_grid(rect);
    (cols * rows) as usize
}

pub fn occlusion_probe_points(rect: &Rect, vw: f64, vh: f64) -> Vec<(f64, f64)> {
    let (cols, rows) = occlusion_grid(rect);
    let mut points = Vec::new();
    let mut i = 0.0;
    while i < cols {
        let x = rect.left + rect.width * ((i + 0.5) / cols);
        i += 1.0;
        if x < 1.0 || x > vw - 1.0 {
            continue;
        }
        let mut j = 0.0;
        while j < rows {
            let y = rect.top + rect.height * ((j + 0.5) / rows);
            j += 1.0;
            if y < 1.0 || y > vh - 1.0 {
                continue;
            }
            points.push((x, y));
        }
    }
    points
}
```

The points the denominator counts: the probe grid kept to the recorded line
rects.

```rust
// crates/core/src/browser/page_checks.rs:4677-4713
/// The points of `el`'s occlusion grid ([`occlusion_probe_points`]) that
/// lie on its own lines of text.
///
/// Where the capture recorded the lines, a point off every line (the
/// empty end of a wrapped paragraph's last line, its box past the
/// words) has no text under it to cover, and the share is taken over
/// the points on the lines. Under a rotation or skew a line's rect is
/// the bounds of a tilted line, not the line, so the grid stands.
fn occlusion_points_on_lines(dom: &dyn Dom, el: ElId, rect: &Rect, vw: f64, vh: f64) -> Vec<(f64, f64)> {
    let points = occlusion_probe_points(rect, vw, vh);
    let lines = if drawn_tilted(dom, el) {
        None
    } else {
        // The lines of the victim's own text: a child's line on a row of
        // its own is the child's text, which the probe already skips.
        let own = dom.direct_text_rect(el).filter(|r| r.all_finite());
        dom.text_line_rects(el)
            .map(|l| {
                l.into_iter()
                    .filter(|r| {
                        own.as_ref().map_or(true, |o| {
                            r.top < o.bottom && r.bottom > o.top && r.left < o.right && r.right > o.left
                        })
                    })
                    .collect::<Vec<_>>()
            })
            .filter(|l| !l.is_empty() && l.iter().all(|r| r.all_finite()))
    }
    // A grid none of whose points lands on a line (one centred line in a
    // tall box, between two grid rows) says nothing either way; the
    // whole grid stands.
    .filter(|l| points.iter().any(|&(x, y)| l.iter().any(|r| rect_holds_point(r, x, y))));
    points
        .into_iter()
        .filter(|&(x, y)| !lines.as_ref().is_some_and(|l| !l.iter().any(|r| rect_holds_point(r, x, y))))
        .collect()
}
```

```rust
// crates/core/src/browser/painted.rs:1192-1200
/// Whether `el`'s text is drawn at 1px or less: its computed font size is
/// 1px or under (`at_most_1px`) and stays there at the size the transforms
/// on it and its ancestors draw it (`drawn_enlargement`). `font-size: 1px`
/// under `scale(16)` draws 16px letters.
pub fn drawn_at_most_1px(dom: &dyn Dom, el: ElId) -> bool {
    let size = dom.style(el, "fontSize");
    at_most_1px(&size) && js::parse_float(&size) * drawn_enlargement(dom, el) <= 1.0
}
```

```rust
// crates/core/src/browser/page_checks.rs:3977-3980
/// `pointer-events: none`, computed (so inherited).
fn ignores_pointer_events(dom: &dyn Dom, el: ElId) -> bool {
    dom.style(el, "pointerEvents") == "none"
}
```

```rust
// crates/core/src/browser/page_checks.rs:4011-4015
const OCCLUSION_TEXT_SKIP_TAGS: &[&str] = &["script", "style", "noscript", "template", "title"];

/// The SVG elements that print text. Every other element inside an `<svg>`
/// draws: a `path`, a `rect`, the `svg` itself.
const SVG_TEXT_TAGS: &[&str] = &["text", "tspan", "textpath"];
```

```rust
// crates/core/src/browser/page_checks.rs:4196-4245 (border_box_covers_point,
// trimmed)
fn border_box_covers_point(dom: &dyn Dom, el: ElId, victim: ElId, x: f64, y: f64) -> bool {
    let paints = |prop: &str| {
        let v = dom.style(el, prop);
        let v = js::trim(&v);
        !v.is_empty() && v != "none"
    };
    // A gradient, a picture or a frosted backdrop fills the box as surely as
    // a colour does, and a form control covers its rect whatever it paints.
    if paints_opaque_fill(dom, el)
        || paints("backgroundImage")
        || paints("backdropFilter")
        || matches!(tag_lower(dom, el).as_str(), "input" | "textarea" | "select" | "button")
    {
        return true;
    }
    // Walk up from the box and stop at the first ancestor that holds the
    // victim: it is behind the text, not above it. An ancestor above the
    // victim that paints an opaque fill at the point covers it.
    let mut cur = dom.parent(el);
    while let Some(a) = cur {
        if dom.contains(a, victim) {
            break;
        }
        if paints_opaque_fill(dom, a) && rect_holds_point(&dom.rect(a), x, y) {
            return true;
        }
        cur = dom.parent(a);
    }
    let transform = dom.style(el, "transform");
    let transform = js::trim(&transform);
    if !transform.is_empty() && transform != "none" && !is_translation_matrix(transform) {
        return false;
    }
    let r = dom.rect(el);
    let side = |name: &str| js::math_max(style_px(dom, el, &format!("border{name}Width")), 0.0) + 1.0;
    x <= r.left + side("Left")
        || x >= r.right - side("Right")
        || y <= r.top + side("Top")
        || y >= r.bottom - side("Bottom")
}
```

```rust
// crates/core/src/browser/page_checks.rs:4913-4981 (victim collection and
// the screen-reader-only and sliver filters, trimmed)
    let mut text_els: Vec<TextEl> = Vec::new();
    for el in dom.query_all(None, "body *").unwrap_or_default() {
        let tag = tag_lower(dom, el);
        if OCCLUSION_TEXT_SKIP_TAGS.contains(&tag.as_str()) {
            continue;
        }
        let in_svg = closest_or_none(dom, el, "svg").is_some();
        if in_svg && tag != "text" {
            continue;
        }
        let text = if in_svg {
            js::trim(&dom.text_content(el)).to_string()
        } else {
            element_direct_text(dom, el)
        };
        if utf16_len(&text) < 2 || fewer_characters_than(&text, 2) {
            continue;
        }
        if !is_painted_for_occlusion(dom, el) {
            continue;
        }
        if effective_opacity_dom(dom, el) <= 0.02 || occlusion_victim_without_ink(dom, el) {
            continue;
        }
        let full = dom.rect(el);
        if full.width < 6.0 || full.height < 6.0 {
            continue;
        }
        // Probe only where the text is on screen. A run clipped down to a
        // sliver is dropped rather than sampled.
        let Some(rect) = occlusion_probe_rect(dom, el, &full) else {
            continue;
        };
        if rect.width < 6.0 || rect.height < 6.0 {
            continue;
        }
        if rect.bottom <= 0.0 || rect.top >= vh {
            continue;
        }
        if !painted(el) || super::painted::unpainted_text_box(dom, el).is_some() {
            continue;
        }
        if ai_palette_blur_px(dom, el) >= OCCLUSION_ILLEGIBLE_BLUR_PX {
            continue;
        }
        text_els.push(TextEl { el, rect, text });
    }

    let sr_only = |el: ElId, rect: &Rect| {
        is_screen_reader_only_text_style(
            Some(&ElStyle { dom, el }),
            &SrOnlyMetrics {
                width: Some(rect.width),
                client_width: Some(dom.client_width(el)),
                height: Some(rect.height),
                client_height: Some(dom.client_height(el)),
            },
        )
    };
```

The two-character victim minimum, counted by the characters a reader sees:

```rust
// crates/core/src/browser/page_checks.rs:4028-4078
/// Whether `text` shows fewer than `n` characters on screen. Combining marks,
/// variation selectors, emoji skin tones and tag characters count with the
/// character before them, so does whatever a zero-width joiner joins, and two
/// regional indicators are one flag. Everything else counts on its own, so the
/// count never falls below what a reader sees, and text with `n` characters
/// is never dropped.
fn fewer_characters_than(text: &str, n: usize) -> bool {
    let mut count = 0usize;
    let mut joined = false;
    let mut open_flag = false;
    for c in text.chars() {
        let cp = c as u32;
        if cp == 0x200D {
            joined = true;
            continue;
        }
        let extends = matches!(
            cp,
            0x0300..=0x036F
                | 0x1AB0..=0x1AFF
                | 0x1DC0..=0x1DFF
                | 0x20D0..=0x20FF
                | 0xFE00..=0xFE0F
                | 0xFE20..=0xFE2F
                | 0x1F3FB..=0x1F3FF
                | 0xE0020..=0xE007F
                | 0xE0100..=0xE01EF
        );
        if extends {
            continue;
        }
        if joined {
            joined = false;
            continue;
        }
        if (0x1F1E6..=0x1F1FF).contains(&cp) {
            if open_flag {
                open_flag = false;
                continue;
            }
            open_flag = true;
        } else {
            open_flag = false;
        }
        count += 1;
        if count >= n {
            return false;
        }
    }
    count < n
}
```

```rust
// crates/core/src/browser/page_checks.rs:4999-5025 (the victim's curtain
// layer, computed once per victim before the probes; `curtains` is declared
// at 4811 as `HashMap<ElId, bool>`)
let mut curtains: std::collections::HashMap<ElId, bool> = std::collections::HashMap::new();
// ... per victim, before its probe grid is sampled:
let curtain = curtain_layer(dom, el).filter(|&layer| {
    *curtains.entry(layer).or_insert_with(|| {
        let mut asked = 0usize;
        let in_layer = |t: &&TextEl| (t.el == layer || dom.contains(layer, t.el)) && !sr_only(t.el, &t.rect);
        for t in text_els.iter().filter(in_layer) {
            for (x, y) in occlusion_points_on_lines(dom, t.el, &t.rect, vw, vh) {
                asked += 1;
                match dom.element_from_point(x, y) {
                    Some(a)
                        if a != layer
                            && !dom.contains(layer, a)
                            && buried_under_the_page(dom, &dom.elements_from_point(x, y), t.el, layer) => {}
                    _ => return false,
                }
            }
        }
        asked > 0
    })
});
```

The same-SVG exemption for a text-like finding, applied after the covered
share passes and before the layered gate:

```rust
// crates/core/src/browser/page_checks.rs:5257-5262
        if text_like {
            let victim_svg = closest_or_none(dom, el, "svg");
            let occ_svg = closest_or_none(dom, occ, "svg");
            if victim_svg.is_some() && occ_svg.is_some() && victim_svg == occ_svg {
                continue;
            }
            if !is_layered_element(dom, el) && !is_layered_element(dom, occ) {
                continue;
            }
        }
```

```rust
// crates/core/src/browser/page_checks.rs:5028-5172 (probe shape)
        let victim_glyphs = dom
            .direct_text_rect(el)
            .filter(|r| r.all_finite())
            .map(|r| glyph_ink_band(dom, el, &r).unwrap_or(r));
        let mut total = 0usize;
        let mut occluded = 0usize;
        let mut occluder_el: Option<ElId> = None;
        let mut occluder_kind = "";
        for (x, y) in occlusion_points_on_lines(dom, el, rect, vw, vh) {
            total += 1;
            let Some(top) = dom.element_from_point(x, y) else { continue };
            if top == el || dom.contains(el, top) || dom.contains(top, el) {
                continue;
            }
            if is_floated(top) || is_marqueeish(top) || is_pinned_overlay(top) || is_scroller_arrow(dom, top, el) {
                continue;
            }
            if effective_opacity_dom(dom, top) <= 0.02 || ignores_pointer_events(dom, top) {
                continue;
            }
            if !painted(top) {
                continue;
            }
            let top_tag = tag_lower(dom, top);
            if matches!(top_tag.as_str(), "img" | "video" | "canvas" | "picture") {
                continue;
            }
            let stack = dom.elements_from_point(x, y);
            if buried_under_answer(dom, &stack, el) {
                continue;
            }
            if curtain.is_some_and(|layer| buried_under_the_page(dom, &stack, el, layer)) {
                continue;
            }
            let top_glyphs = dom
                .direct_text_rect(top)
                .map(|r| if r.all_finite() { glyph_ink_band(dom, top, &r).unwrap_or(r) } else { r });
            let top_style = ElStyle { dom, el: top };
            if !is_opaque_decorated_box(Some(&top_style)) && overprints(dom, top, el) {
                continue;
            }
            let top_own_text = !element_direct_text(dom, top).is_empty()
                && !super::painted::drawn_at_most_1px(dom, top)
                && glyphs_may_cover(top_glyphs, victim_glyphs.as_ref(), x, y);
            let top_in_svg = closest_or_none(dom, top, "svg").is_some()
                && (!passes_through || SVG_TEXT_TAGS.contains(&top_tag.as_str()));
            let top_has_text = top_own_text || top_in_svg;
            let box_here = rect_holds_point(&dom.rect(top), x, y);
            if box_here
                && !passes_through
                && is_opaque_decorated_box(Some(&top_style))
                && border_box_covers_point(dom, top, el, x, y)
            {
                occluded += 1;
                if occluder_el.is_none() {
                    occluder_el = Some(top);
                    occluder_kind = if paints_opaque_fill(dom, top) { "box" } else { "border" };
                }
            } else if top_has_text && !laid_out_apart(dom, top, el) {
                occluded += 1;
                if occluder_el.is_none() {
                    occluder_el = Some(top);
                    occluder_kind = if top_in_svg && !top_own_text && !SVG_TEXT_TAGS.contains(&top_tag.as_str()) {
                        "graphic"
                    } else {
                        "text"
                    };
                }
            }
        }
        let Some(occ) = occluder_el else { continue };
        if total == 0 {
            continue;
        }
        let text_like = occluder_kind == "text" || occluder_kind == "graphic";
        let occ_frac = occluded as f64 / total as f64;
        if occ_frac < (if text_like { 0.45 } else { 0.3 }) {
            continue;
        }

        if text_like {
            let victim_svg = closest_or_none(dom, el, "svg");
            let occ_svg = closest_or_none(dom, occ, "svg");
            if victim_svg.is_some() && occ_svg.is_some() && victim_svg == occ_svg {
                continue;
            }
            if !is_layered_element(dom, el) && !is_layered_element(dom, occ) {
                continue;
            }
        }
        seen_victims.push(el);
        let layer = covering_layer(dom, occ, el, rect)
            .map(|l| format!(" on an opaque layer ({})", class_selector(dom, l)))
            .unwrap_or_default();
        findings.push(ElFinding {
            el: Some(el),
            finding: BrowserFinding::new(
                "text-occlusion",
                format!(
                    "{} \"{}\" is {}% covered by {} ({}){}",
                    class_selector(dom, el),
                    slice_utf16_prefix(text, 24),
                    number_to_string(math_round(occ_frac * 100.0)),
                    match occluder_kind {
                        "text" => "overlapping text",
                        "graphic" => "an SVG graphic",
                        "border" => "a bordered element",
                        _ => "an opaque element",
                    },
                    class_selector(dom, occ),
                    layer
                ),
            ),
        });
```

```rust
// crates/core/src/browser/page_checks.rs:5190-5274 (headline shape)
        let bg = parse_any_color(Some(&dom.style(el, "backgroundColor")));
        let bg_img = dom.style(el, "backgroundImage");
        let Some(bg) = bg else { continue };
        if bg.alpha_or_one() <= 0.7 {
            continue;
        }
        if !bg_img.is_empty() && bg_img != "none" && GRADIENT_URL_RE.is_match(&bg_img) {
            continue;
        }
        let has_border = ["Top", "Right", "Bottom", "Left"]
            .iter()
            .any(|s| style_px(dom, el, &format!("border{s}Width")) > 0.0);
        let bs = dom.style(el, "boxShadow");
        let has_shadow = !bs.is_empty() && bs != "none";
        if !has_border && !has_shadow {
            continue;
        }
        if is_pinned_overlay(el) {
            continue;
        }
        let cr = dom.rect(el);
        if cr.width < 100.0 || cr.width > 0.8 * vw || cr.height < 60.0 {
            continue;
        }
        cards.push(Card { el, rect: cr });
    }
    for victim in &text_els {
        let el = victim.el;
        let rect = &victim.rect;
        let text = &victim.text;
        if seen_victims.contains(&el) {
            continue;
        }
        if curtain_layer(dom, el).is_some_and(|layer| curtains.get(&layer) == Some(&true)) {
            continue;
        }
        let font_size = {
            let n = parse_float(&dom.style(el, "fontSize"));
            if num_truthy(n) {
                n
            } else {
                16.0
            }
        };
        if font_size < 40.0 {
            continue;
        }
        let mut line_height = parse_float(&dom.style(el, "lineHeight"));
        if !line_height.is_finite() {
            line_height = font_size * 1.2;
        }
        let center_x = rect.left + rect.width / 2.0;
        for card in &cards {
            if card.el == el || dom.contains(el, card.el) || dom.contains(card.el, el) {
                continue;
            }
            let ix = math_max(0.0, math_min(rect.right, card.rect.right) - math_max(rect.left, card.rect.left));
            let iy = math_max(0.0, math_min(rect.bottom, card.rect.bottom) - math_max(rect.top, card.rect.top));
            if ix < 8.0 || iy < 0.5 * line_height {
                continue;
            }
            if center_x >= card.rect.left && center_x <= card.rect.right {
                continue;
            }
            if ix > 0.5 * rect.width {
                continue;
            }
            seen_victims.push(el);
            findings.push(ElFinding {
                el: Some(el),
                finding: BrowserFinding::new(
                    "text-occlusion",
                    format!(
                        "{} \"{}\" overhangs {} by {}px — the headline and the card collide",
                        class_selector(dom, el),
                        slice_utf16_prefix(text, 24),
                        class_selector(dom, card.el),
                        number_to_string(math_round(ix))
                    ),
                ),
            });
            break;
        }
    }
```

```rust
// crates/core/src/browser/page_checks.rs:5278-5386 (inline leak shape)
    for el in dom.query_all(None, "body *").unwrap_or_default() {
        if closest_or_none(dom, el, "svg").is_some() {
            continue;
        }
        if !is_painted_for_occlusion(dom, el) {
            continue;
        }
        if dom.style(el, "display") != "inline" {
            continue;
        }
        if !painted(el) {
            continue;
        }
        let Some(bg) = parse_any_color(Some(&dom.style(el, "backgroundColor"))) else { continue };
        if bg.alpha_or_one() <= 0.6 {
            continue;
        }
        let pad_top = style_px(dom, el, "paddingTop");
        let pad_bottom = style_px(dom, el, "paddingBottom");
        if pad_top + pad_bottom < 24.0 {
            continue;
        }
        let rect = dom.rect(el);
        if rect.width < 12.0 || rect.height < 24.0 {
            continue;
        }
        let font_size = {
            let n = parse_float(&dom.style(el, "fontSize"));
            if num_truthy(n) {
                n
            } else {
                16.0
            }
        };
        let mut line_height = parse_float(&dom.style(el, "lineHeight"));
        if !line_height.is_finite() {
            line_height = font_size * 1.4;
        }
        if rect.height < 2.2 * line_height {
            continue;
        }
        if seen_victims.contains(&el) {
            continue;
        }
        let mut overlaps: Option<ElId> = None;
        let siblings = match dom.parent(el) {
            Some(p) => dom.children(p),
            None => Vec::new(),
        };
        for other in siblings {
            if other == el || dom.contains(el, other) || dom.contains(other, el) {
                continue;
            }
            if dom.style(other, "display") == "none" {
                continue;
            }
            let o_rect = dom.rect(other);
            let ix = math_max(0.0, math_min(rect.right, o_rect.right) - math_max(rect.left, o_rect.left));
            let iy = math_max(0.0, math_min(rect.bottom, o_rect.bottom) - math_max(rect.top, o_rect.top));
            if ix > 4.0 && iy > 4.0 && !js::trim(&dom.text_content(other)).is_empty() {
                overlaps = Some(other);
                break;
            }
        }
        let Some(onto) = overlaps else { continue };
        let line_count = dom
            .text_line_rects(el)
            .map(|mut l| {
                l.retain(|r| r.all_finite());
                l.sort_by(|a, b| a.top.partial_cmp(&b.top).unwrap_or(std::cmp::Ordering::Equal));
                let mut rows = 0usize;
                let mut row_middle = f64::NEG_INFINITY;
                for r in &l {
                    if r.top >= row_middle {
                        rows += 1;
                        row_middle = r.top + r.height / 2.0;
                    }
                }
                rows
            })
            .filter(|n| *n > 0)
            .unwrap_or(1) as f64;
        let overhang = rect.height - line_count * line_height;
        if !(overhang > 0.0) {
            continue;
        }
        leak_hosts.push(el);
        seen_victims.push(el);
        findings.push(ElFinding {
            el: Some(el),
            finding: BrowserFinding::new(
                "text-occlusion",
                format!(
                    "{} is an inline element whose opaque fill leaks {}px past its line onto {}",
                    class_selector(dom, el),
                    number_to_string(math_round(overhang)),
                    class_selector(dom, onto)
                ),
            ),
        });
    }
```

The mockup advisory, applied after every shape reports:

```rust
// crates/core/src/browser/decorative_text.rs:18
const CONTROL_SELECTOR: &str = "a, button, label, summary, select, option, [role=\"button\"], [role=\"link\"], [role=\"tab\"], [role=\"menuitem\"], [role=\"option\"], [role=\"checkbox\"], [role=\"radio\"], [role=\"switch\"]";
```

```rust
// crates/core/src/browser/decorative_text.rs:102-144
/// Whether a box sits in a drawn product mockup: under an HTML `role="img"`
/// outside any `svg`, or in or itself a framed demo by its structure (r5-p26's
/// three title-bar dots, preview caption, or scaled or tilted device frame,
/// and r8-t1's frame box with a sample caption on it or beside it).
/// `nested-cards` reports an inner box here as advisory (decision
/// r6-t3-nested-cards-mockups); `text-occlusion` asks
/// [`covered_text_in_mockup_dom`]. A mockup class or id is not read: an
/// `illustration` names a feature tile's picture as often as a mockup, and
/// r4-p17 keeps such a tile failing.
pub fn box_in_mockup_dom(dom: &dyn Dom, el: ElId) -> bool {
    under_html_picture(dom, el)
        || super::text_context::in_framed_demo_dom(dom, el)
        || super::text_context::is_demo_frame_dom(dom, el)
}

/// Whether covered text sits in a drawn product mockup and is not a
/// control's: `text-occlusion` reports it as advisory (decision
/// r8-t2-occlusion-stacked-mockup). The framed-demo walk ends at a control
/// on its own; the `role="img"` path does not, so the control is asked here.
pub fn covered_text_in_mockup_dom(dom: &dyn Dom, el: ElId) -> bool {
    closest_or_none(dom, el, CONTROL_SELECTOR).is_none() && box_in_mockup_dom(dom, el)
}

/// `el` or an ancestor is an HTML element marked `role="img"`, outside any
/// `svg`; a `figcaption` on the way up ends the walk, as in [`marked_mockup`].
fn under_html_picture(dom: &dyn Dom, el: ElId) -> bool {
    let mut in_svg = closest_or_none(dom, el, "svg").is_some();
    let mut cur = Some(el);
    while let Some(c) = cur {
        let tag = tag_lower(dom, c);
        if tag == "figcaption" {
            return false;
        }
        if !in_svg && dom.attr(c, "role").is_some_and(|r| js::trim(&r).eq_ignore_ascii_case("img")) {
            return true;
        }
        if tag == "svg" {
            in_svg = false;
        }
        cur = dom.parent(c);
    }
    false
}
```

The framed-demo structural tests read these constants, in
`crates/core/src/checks/text_context.rs`:

```rust
// crates/core/src/checks/text_context.rs:171-186
pub const TILT_MIN_SIN: f64 = 0.02;
pub const FRAME_SCALE_MAX: f64 = 0.85;
pub const ROTATION_MIN_SIN: f64 = 0.052;
pub const FRAME_SCALE_MIN: f64 = 0.3;
pub const FRAME_MIN_WIDTH_PX: f64 = 120.0;
pub const FRAME_MIN_HEIGHT_PX: f64 = 80.0;
```

```rust
// crates/core/src/checks/text_context.rs:545-554, 658-663, 819-831, 906-909
const DOT_SKIP_TAGS: &[&str] = &["a", "button", "input", "li", "svg", "img"];
const DOT_MIN_PX: f64 = 5.0;
const DOT_MAX_PX: f64 = 16.0;
const TITLE_BAR_MIN_PX: f64 = 12.0;
const TITLE_BAR_MIN_DOTS_PX: f64 = 8.0;
const TITLE_BAR_MAX_PX: f64 = 72.0;
const TITLE_BAR_TOP_PX: f64 = 24.0;
const TITLE_BAR_TOP_MAX_PX: f64 = 40.0;
const PHONE_MIN_WIDTH_PX: f64 = 120.0;
const PHONE_MAX_WIDTH_PX: f64 = 500.0;
const PHONE_MIN_ASPECT: f64 = 1.6;
const PHONE_MAX_ASPECT: f64 = 2.4;
const PHONE_MIN_RADIUS_PX: f64 = 16.0;
const PHONE_CLOCK_TOP_PX: f64 = 50.0;
const PHONE_MAX_PAGE_SHARE: f64 = 0.9;
const STATUS_BAR_MAX_PX: f64 = 36.0;
const STATUS_BAR_MIN_SHARE: f64 = 0.7;
```

```rust
// crates/core/src/checks/text_context.rs:370-376
const SAMPLE_WORDS: &[&str] = &["sample", "example", "demo", "mock", "dummy", "placeholder"];
const SAMPLE_NOUNS: &[&str] = &["data", "figures", "numbers", "values"];
const SAMPLE_CAPTION_MAX_WORDS: usize = 16;
```

```rust
// crates/core/src/browser/page_checks.rs:5388-5400 (advisory severity)
    // Text covered inside a drawn product mockup is covered on purpose:
    // suitemigration.com fans five app screens into a deck, and nobody is
    // meant to read the card behind. Advisory there (decision
    // r8-t2-occlusion-stacked-mockup). Covered page text, a control in the
    // mockup, and the box whose fill leaks onto a neighbour keep the
    // registry's severity.
    for f in &mut findings {
        if f.el.is_some_and(|el| {
            !leak_hosts.contains(&el) && super::decorative_text::covered_text_in_mockup_dom(dom, el)
        }) {
            f.finding.severity = Some(crate::checks::rules::ADVISORY_SEVERITY.to_string());
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/page_checks.rs`,
`crates/core/src/checks/measures.rs`,
`crates/core/src/browser/decorative_text.rs`,
`crates/core/src/browser/text_context.rs`, and
`crates/core/src/checks/text_context.rs`.
