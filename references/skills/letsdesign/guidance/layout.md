> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Layout

Layout turns product priority into reading order, grouping, rhythm, and usable
space. Diagnose the structural problem before moving boxes.

## Use it when

- The task is to fix structure inside an established visual world: reading
  order, grouping, rhythm, density, or adaptation.

## Do not use it when

- The request replaces the visual world. Identity replacement belongs to
  [new-work.md](new-work.md).
- The surface is native. Follow [ios.md](ios.md) or [android.md](android.md)
  for navigation, insets, adaptation, and touch targets.

## What layout means by mode

- **Persuade and Experience:** composition may be asymmetric, fluid, or
  intentionally disruptive when the selected world earns it.
- **Operate and Read:** predictable structure, stable density, and navigable
  linearity are affordances.

## Procedure

### 1. Run two isolated assessments

When a sub-agent is available and permitted, run the two assessments
independently. Otherwise run them yourself in this order. Keep mechanical
evidence out of the first assessment.

**Layout assessment.** Inspect representative states and viewports. Answer
every question with rendered or source evidence:

- **Reading order:** apply the squint test. With detail blurred, can you still
  identify the primary element, the secondary element, and the major groups in
  order?
- **Grouping:** are related items close and distinct groups separated, or are
  containers compensating for weak proximity?
- **Rhythm:** do tight and generous intervals create a deliberate cadence, or is
  one spacing value repeated until everything has equal weight?
- **Structure:** does the topology match the content and the task? Are repeated
  cards, columns, or sections genuinely equivalent, or merely a framework
  default?
- **Density:** does the amount of information per region fit use frequency,
  decision complexity, and the visitor mode?
- **Adaptation:** at narrow, intermediate, wide, zoomed, and localized states,
  what reorders, collapses, wraps, scrolls, or remains fixed? Do the Document
  Object Model (DOM) order and focus order still agree with the visual order?
- **Extremes:** do long content, empty states, overlays, sticky elements, safe
  areas, and small touch targets expose structural failures?

**Mechanical scan.** Run:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The layout scan is the check set in the Evidence section. Judge the layout
findings from that set.

Also inspect arbitrary spacing, overflow, stacking, and container behavior the
detector cannot resolve. Synthesize both passes before editing. A clean scan
cannot prove hierarchy or rhythm.

### 2. Set the spatial thesis

Before editing, name:

- the primary reading or task path;
- what belongs together and what must separate;
- which element leads and which supports;
- the intended density and spacing rhythm;
- how the structure changes across containers, viewports, input modes, and
  content extremes.

Choose the simplest structural model that expresses those relationships. Use
layout primitives according to the relationships they control, and name
reusable spacing and container roles semantically.

### 3. Apply

- Group by meaning. Use proximity before adding containers or decoration.
- Create rhythm through deliberate contrast between tight and generous
  intervals.
- Use a documented spacing scale rather than one-off values. A 4-unit base
  usually provides the useful middle steps that an 8-only scale misses.
- Let hierarchy follow product priority, not framework defaults.
- Keep distinct content visually distinct without turning every group into an
  isolated component.
- Make responsive behavior structural: reorder, collapse, reflow, or reveal
  based on what remains important.
- Prefer container-aware components when the same component appears in
  different contexts.
- Use `gap` for sibling rhythm when it expresses the relationship more directly
  than child margins.
- Keep touch targets usable even when their visible marks are small.
- Use depth only when it clarifies state or hierarchy.
- Make optical corrections only after inspecting the rendered result.

Variation is not a goal by itself. Repetition should support recognition. Break
it only when content or priority changes.

### 4. Verify

- The squint test still reveals the primary, secondary, and major groups in
  order.
- The reading and task path stays clear at every supported size.
- Related content groups naturally. Unrelated content does not blur together.
- Tight and generous spacing create intentional rhythm instead of monotonous
  repetition.
- Density matches use frequency and content complexity.
- Long text, empty states, localization, zoom, and dynamic content do not break
  the structure.
- Keyboard, touch, and assistive-technology order agree with the visual order.
- The final mechanical scan has no unexplained findings.

Answer each item with rendered or source evidence, then rerun the scan. Do not
substitute a bare "yes" for verification.

When the structure holds, hand off to [polish.md](polish.md) for the final
pass.

## Evidence to collect

Run the mechanical scan above and keep the raw result. The layout scan is this
check set. A reader who has no runner can implement each check from the
numbered algorithm and the embedded code below. The full per-check spec,
examples, and fallback scripts live in `../checks/`.

### The layout checks

1. `nested-cards` (warning). Fail a card whose ancestor is also a card, when
   the two do not share edges or corners. Cards inside cards are depth for
   depth's sake. The authoritative predicate is `is_card_like_dom`. A box is
   card-like when it casts a shadow or is rounded, and it paints an edge on
   at least three sides or a fill that differs from the surface under it.
   - A shadow counts when a layer has alpha 0.05 or more and a non-zero
     offset, blur, or spread.
   - A box is rounded when any corner radius is above 0.
   - A painted edge is a border at least 0.5 px wide in a drawing style
     (not `none` and not `hidden`) with color alpha 0.05 or more, or an
     outer shadow layer with alpha 0.05 or more that reaches at least 1 px
     past the box on that side. Where the surface under the box is readable,
     a border counts only when its composited color moves one channel 8 or
     more from that surface.
   - A fill differs when a background image is present, or when the
     composited fill color moves one channel more than 3 from the surface
     under it. When the surface cannot be read, any fill that is not
     transparent differs.
   - A single edge is a divider, not a card.
   The inner card must also show a border or a shadow: the same shadow test,
   or a border on any side that is at least 0.5 px wide, draws, and has
   color alpha 0.05 or more. A rounded box that paints only a fill is not an
   inner card, but it can still be the card-like ancestor.
   The ancestor and inner spans count as shared when the inner run is within
   1.5 px of the ancestor's padding box (its rectangle inset by each border
   width) on at least three sides; that is a header band or footer strip, not
   a nested card. A tile that runs along two adjacent edges is also shared,
   unless a clipping box between the two cuts the corner. Skip `absolute` and
   `fixed` boxes, popovers, labels, fields, media frames, control strips,
   dialog cards, and page frames. Pass when no card has a card-like ancestor.

   - **SAFE_TAGS.** `is_card_like_dom` returns false at once for these tags,
     in source order: `blockquote`, `nav`, `a`, `input`, `textarea`,
     `select`, `pre`, `code`, `span`, `th`, `td`, `tr`, `li`, `label`,
     `button`, `hr`, `html`, `head`, `body`, `script`, `style`, `link`,
     `meta`, `title`, `br`, `img`, `svg`, `path`, `circle`, `rect`, `line`,
     `polyline`, `polygon`, `g`, `defs`, `use`. It also returns false for
     `input`, `select`, `textarea`, `img`, `video`, `canvas`, and `picture`
     as a second literal test. `BORDER_SAFE_TAGS` is this list without
     `label`, so a card-shaped clickable label stays detectable.
   - **Popovers.** Skip a box whose class matches `POPOVER_CLASS_RE`, which
     is a whole word `dropdown`, `popover`, `tooltip`, `menu`, `modal`, or
     `dialog` separated by any non-alphanumeric character, so the BEM name
     `mega-nav__dropdown-level2` matches. Also skip `role` values `menu`,
     `listbox`, `tablist`, `radiogroup`, or `toolbar`.
   - **Labels.** `is_single_line_label_box`: the corner radius is at least
     `rect.height / 2 - 0.5` (a pill), or the box shows no more than 1.5
     line heights after its vertical padding and borders (a chip, eyebrow, or
     badge). A box with no element children and one recorded text line is
     also a label, up to 3 line heights tall.
   - **Fields.** `is_field_box`: the box has no direct text; every element
     child is a text field (`textarea`, `select`, or an `input` whose type is
     not `hidden`, `checkbox`, `radio`, `submit`, `button`, `image`, or
     `reset`), a hidden or visually hidden child, or one short button row
     (a `button`, a `role="button"`, a submit-like `input`, or a box whose
     children are all buttons) holding no heading and at most 20 characters;
     and at least one text field is present.
   - **Media frames.** `is_media_frame`: an `img`, `picture`, `video`,
     `canvas`, or `iframe` inside the box covers at least 60 percent of the
     box area.
   - **Control strips.** `is_control_strip`: the box sits in a sideways
     scroller, or it has at least 3 element children that are all links,
     buttons, or `role` `link`, `button`, or `tab`; each is at most 64 px
     tall and not itself card-like; and all the children share a horizontal
     band with the first child. A strip that scrolls sideways always counts.
   - **Dialog cards.** `is_dialog_card`, tested on the outer card: the outer
     box is a `<dialog>`, `role="dialog"` or `role="alertdialog"`, or
     `aria-modal="true"`; or it sits inside such a dialog with no card-like
     box between them. A card further in, inside the dialog's own panel, is
     an ordinary card and reports.
   - **Page frames.** `is_page_frame`: the box starts at the viewport's left
     edge (left 1 px or less), spans the viewport width (within 1 px), covers
     at least 0.75 of the document height, and shows no edge of its own. A
     shown edge is a border, an outline wider than 0, a non-inset shadow
     layer whose alpha is above `FAINT_PAINT_ALPHA` (0.05), or a fill that
     differs from the surface under it.
   The full per-check spec is in
   [../checks/check-nested-cards.md](../checks/check-nested-cards.md).
2. `text-overflow` (warning). Fail content that renders wider than its
   container and does harm. The scroll path compares `scrollWidth` with
   `clientWidth` and fails when `scrollWidth - clientWidth >= 16`. The
   painted-box path fails when the text runs past the content box by 16 px or
   more and past the border box by `max(fontSize * 0.25, 2px)`. The zero-width
   path compares `rect.right` with `container.left + clientLeft +
   clientWidth`, then applies the same 16 px floor. Harm means a clipping
   ancestor cuts the spill, the text runs into another box within a quarter em
   (`0.25 * fontSize`), or the text reaches the viewport edge within a quarter
   em. A spill into free space passes. Code reports only at the viewport edge
   or into another box. The full predicate is in
   [../checks/check-text-overflow.md](../checks/check-text-overflow.md).

   Verified against: `crates/core/src/browser/element_checks.rs` constants
   `TEXT_OVERFLOW_MIN_PX` (16.0), `PAINTED_SPILL_MIN_PX` (2.0), and
   `SPILL_MEETS_EM` (0.25); `../checks/check-text-overflow.md`.
3. `clipped-overflow-container` (advisory). Fail an `overflow: hidden` or
   `clip` container that traps an absolutely or fixed positioned popover
   layer. The container must clip at least one axis and must not scroll on any
   axis (`auto` or `scroll` passes). The child must be `absolute` or `fixed`,
   and it or a descendant must match `[popover]`, `dialog[open]`, or a dialog,
   listbox, menu, menubar, or tooltip role; a decorative child passes. The
   cutoff test compares the child and container rectangles: on x, the child
   escapes when `child.left < container.left - 2` or
   `child.right > container.right + 2`; on y, when
   `child.top < container.top - 2` or
   `child.bottom > container.bottom + 2`. Without rectangles, a negative or
   full `100%` inset on a clipped axis implies escape. The full predicate is
   in
   [../checks/check-clipped-overflow-container.md](../checks/check-clipped-overflow-container.md).

   Verified against: `crates/core/src/browser/element_checks.rs::check_clipped_overflow`
   and `crates/html/src/adapters.rs::check_element_clipped_overflow`;
   `../checks/check-clipped-overflow-container.md`.
4. `line-length` (warning). The same rule as in [typeset.md](typeset.md): fail
   a reading block when 2 or more rendered lines exceed `lineMax + 5` (85 with
   the default 80).
5. `heading-rhythm` (warning). Fail a heading whose space above is clearly
   smaller than its space below, or even with it while the block above ends
   in running prose. Only `h2`, `h3`, and `h4` qualify, and only when the
   gap below the heading is from 6 px to `MAX_BELOW_PX` (160 px) inclusive.
   A gap below 6 px or above 160 px skips the heading.
   `CARD_EXEMPT_HEIGHT` (200 px) enters as a structural exemption. Walk from
   the heading's parent up to, but not including, `body`. If any card-like
   ancestor has a rendered height under 200 px, the heading is exempt.
   Crowded means `above < below * 0.75` and `below - above >= 12`.
   Even under prose means not crowded, `above <= below + 0.5`, and the block
   above ends in running prose. Running prose is at least 80 characters on at
   least 2 rendered lines, set no larger than 1.25 times the body text size,
   spanning at least half the heading's width, and not a heading.
   The page reports only when at least 2 headings qualify, and it reports one
   finding per qualifying heading. The body text size is the larger of two
   values. The first is the `body` element's computed font size. The second
   is the font size of the block the heading introduces: the first element in
   that block, in document order and within 60 nodes, that holds words, or
   the block itself when none does. Each value falls back to 16 px when it is
   absent or zero. Neither value is rounded. Only the reported gaps round to
   whole pixels. The full predicate is in
   [../checks/check-heading-rhythm.md](../checks/check-heading-rhythm.md).

   Verified against: `crates/core/src/browser/page_checks.rs::rhythm_font_size`
   (lines 1799-1806), `::rhythm_text_size` (lines 1828-1835), and the
   `text_size` choice in `check_heading_rhythm_dom` (lines 2602-2605); the
   tests `crates/core/tests/heading_rhythm.rs` and
   `crates/browser/tests/heading_rhythm.rs`
   (`fixture_flags_crowded_headings_and_passes_the_misread_shapes`);
   `../checks/check-heading-rhythm.md`.
6. `skipped-heading` (warning). Fail a heading level that jumps, such as `h1`
   then `h3` with no `h2`.
7. `monotonous-spacing` (warning). One sample is one declared spacing value
   from the style text or the class text: a `padding` or `margin` value in px
   (kept when above 0 and under 200), the same in rem (converted with
   `round(value * 16)`), a `gap: Npx` value (not clamped), or one Tailwind
   `p-`, `px-`, `py-`, `pt-`, `pb-`, `pl-`, `pr-`, `m-`, `mx-`, `my-`, `mt-`,
   `mb-`, `ml-`, `mr-`, or `gap-` token (converted with `value * 4`). Read
   declared values only, never computed spacing after layout; this check has
   no browser engine. Round each sample to the nearest 4 px. Pass under 10
   samples. Fail when the dominant rounded value is above 60 percent of the
   samples, the distinct positive values are at most 3, and the dominant
   value is not 0. The full predicate is in
   [../checks/check-monotonous-spacing.md](../checks/check-monotonous-spacing.md).

   Verified against: `crates/detect/src/regex_matchers.rs::analyze_monotonous_spacing`
   and `crates/core/src/checks/html_patterns.rs::check_html_patterns_picking`;
   `../checks/check-monotonous-spacing.md`.
8. `cramped-padding` (warning). Fail text too close to its container edge. The
   measured shape reads the element's own direct text, not descendant text,
   and the inside edge of its own border box. The inset on a side is the gap
   from the rendered glyph band to that inside edge, after the border width is
   removed. The declared padding comes from the computed `paddingTop`,
   `paddingRight`, `paddingBottom`, and `paddingLeft`, so every `padding`,
   `padding-block`, and `padding-inline` shorthand maps to those four sides.
   The boundary is visible when at least two border sides draw a
   non-transparent color with a width above 0, or the element draws a visible
   background. A background that spans the window does not bound a left or
   right side. The measured shape reports the vertical side pair first, and
   reports the horizontal pair only when the vertical pair passes. It reports
   one finding per element and never a single side alone. The vertical floor
   is `max(4, fontSize * 0.3)`; the horizontal floor is
   `max(8, fontSize * 0.5)`. A side pair is cramped only when both its
   declared padding and its measured inset are under the floor. The flush
   shape charges a wrapper with no direct text whose children's text lands
   flush against a visible boundary (a visible border, outline, or
   background). Its declared padding is 2 px or less. A child at least 4 px
   inside clears the side. A child more than 1 px past the box is clipped and
   does not count. The measured glyphs count as flush at 4 px times the drawn
   scale, or `min(4, fontSize * 0.25)` px in a chip under 27.5 px tall. The
   flush shape names each flush and bounded side, and it names "all sides"
   when all four qualify. The full predicate is in
   [../checks/check-cramped-padding.md](../checks/check-cramped-padding.md).

   Verified against: `crates/core/src/browser/quality.rs::check_quality` (the
   cramped-padding block, lines 2324-2435) and
   `crates/core/src/browser/quality.rs::direct_text_insets` (lines 702-763);
   the tests `cramped_padding_measures_the_space_around_the_text`,
   `cramped_padding_measures_the_glyphs_not_the_content_area`, and
   `cramped_padding_reads_the_edges_a_reader_sees`;
   `../checks/check-cramped-padding.md`.
9. `body-text-viewport-edge` (warning). Fail body text closer than the gutter
   floor to the left or right viewport edge. The check measures only those two
   horizontal edges, never the top or bottom. Body text is a `p` or `li` that
   has its own text, or only phrasing text, and holds more than 40 characters;
   or a prose block (`div`, `section`, `article`, `aside`, `main`) with direct
   text, font size under 24 px, display `block` or `flow-root`, white space
   that does not start with `pre`, only phrasing children, and no control or
   contenteditable ancestor. The element must be wider than half the viewport.
   The floor is 16 px, or 12 px on a viewport 480 px or narrower. Stand down
   inside a `nav` or a site header, in a filled element (its own background
   color is not empty or transparent), in a positioned element (computed
   `position` is `fixed` or `absolute`), or in an animating one. An animating
   element is one where the element or an ancestor up to 64 levels has a
   running animation or transition on a property that moves it sideways
   (`left`, `right`, `margin-left`, `margin-right`, `inset-inline-*`, or a
   transform or translate with a non-zero x translation). The page must trace
   the move to an end. A vertical move does not count. Stand down also when a
   scrolling ancestor cuts the text or the text rides a running track. The
   full predicate is in
   [../checks/check-body-text-viewport-edge.md](../checks/check-body-text-viewport-edge.md).

   Verified against: `crates/core/src/browser/quality.rs::body_text_edge_span`
   (lines 2033-2136),
   `crates/core/src/browser/quality.rs::body_text_gutter_floor` (lines
   1997-2001), and
   `crates/core/src/browser/painted.rs::moves_mid_animation` (lines
   2260-2288); the tests `viewport_edge_measures_the_text_not_the_box`,
   `viewport_edge_skips_text_in_a_fixed_bar`, and
   `viewport_edge_floor_is_12px_on_phones`;
   `../checks/check-body-text-viewport-edge.md`.
10. `first-viewport-column-overflow` (warning). Fail an opening row where one
    column's content runs past 1.4 times the viewport height while a sibling
    fits one viewport. The row is an element whose computed `display` is
    `grid`, `inline-grid`, `flex`, or `inline-flex`; its width is at least
    half the viewport; its top is above 0.9 viewport heights; and its bottom
    is past one viewport height, so the row crosses the fold. A column is a
    direct in-flow child with a width share from 0.25 to 0.9 of the row and
    its own rectangle at least 40 px high.
    Skip a sticky, absolute, or fixed child, a `nav`, a navigation or tablist
    role, a link-list rail, and a wrapped rail. A sibling is another column
    that does not overlap the tall column's horizontal range and starts within
    0.25 viewport heights of the tall column. Content height runs from the
    column top to the bottom of its painted descendants, cut at the nearest
    vertical clip or scroll. "Fits one viewport" means the sibling content
    height is at most one viewport height. The full predicate is in
    [../checks/check-first-viewport-column-overflow.md](../checks/check-first-viewport-column-overflow.md).

    Verified against: `crates/core/src/browser/page_checks.rs::check_first_viewport_column_overflow_dom`
    (lines 5516-5650); the fixtures under
    `tests/fixtures/antipatterns/first-viewport-column-overflow*.html`;
    `../checks/check-first-viewport-column-overflow.md`.
11. `edge-flush-cards` (warning). Fail cards inside a scroller or tab panel
    that sit flush against the container edge at rest while the other side
    keeps a gutter. A card counts when its rectangle is at least 80 by 40 px,
    its nearest scrolling owner is this scroller, it is not a table part, and
    it paints a face or an edge: a background color with alpha above 0.5, or
    at least two borders with width above 0.
    The scroller must have `overflow-x: auto` or `scroll`, overflow by more
    than 8 px (`scrollWidth > clientWidth + 8`), measure at least 120 by
    60 px, and sit no more than two viewport heights below the page top.
    At rest means `scrollLeft <= 4`; a scroller scrolled past 4 px passes.
    The content edge is `rect.left + clientLeft` on the left, and
    `contentLeft + clientWidth` on the right. The left gutter is
    `card.left - contentLeft`; the right gap is `contentRight - card.right`.
    A card is flush right when `leftGutter >= 6`, `rightGap < 8`, and
    `rightGap > -24`. It is not flush when `rightGap >= 0` and its right inset
    from the viewport edge is 12 to 48 px, because it then sits in the page's
    own gutter. The page inset is 0 when a scroller or panel edge within 2 px
    draws a fill, border, image, or shadow there. A card is flush left with
    the mirrored test. The row needs
    at least two cards side by side: `firstRight <= lastLeft + 1`. Report one
    finding per scroller, naming the worst card, which has the smallest gap.
    The full per-check spec is in
    [../checks/check-edge-flush-cards.md](../checks/check-edge-flush-cards.md).
12. `content-hidden-at-rest` (error). Fail when at least 30 percent of the
    page text stays at opacity 0 or hidden after every reveal handler ran.
    The gate needs at least 200 counted characters and at least 150 hidden
    characters, so a smaller page or a smaller hidden share passes. The full
    predicate is in
    [../checks/check-content-hidden-at-rest.md](../checks/check-content-hidden-at-rest.md).

    **Inputs.** `totalChars` is the number of counted characters of page text,
    in UTF-16 units. `hiddenChars` is the number of those characters inside an
    invisible subtree. `hiddenSamples` holds up to three hidden texts, 40
    UTF-16 units each, for the report.

    **Text-counting walk.** After the reveal, walk `body *` in document order.
    For each element, count only its direct text nodes: trimmed,
    whitespace-collapsed, and measured in UTF-16 units. Skip an element whose
    direct text is 0. Exclude these tags and their subtrees whole: `script`,
    `style`, `noscript`, `template`, `title`, `head`, `meta`, `link`,
    `option`, `optgroup`, `select`, `datalist`, and `dialog`. `totalChars` is
    the sum over the visible and invisible elements. `hiddenChars` is the sum
    over the invisible elements alone.

    **Hidden-state predicate.** Classify each element from the document root
    down, in this order:
    - The tag is in the excluded list, or its parent is excluded: excluded.
    - Computed `display: none`, the `hidden` attribute,
      `aria-hidden="true"`, or `content-visibility: hidden`: excluded.
    - The parent is unstarted: unstarted. The parent is invisible: invisible.
      The second step makes the opacity test effective across the tree, so a
      subtree under a box at 0.02 or less is invisible too.
    - Computed `opacity` at or below 0.02, or `visibility: hidden` or
      `collapse`: test these states in order. A closed menu, drawer, dialog,
      tab, or accordion panel is excluded. A box parked outside the clip of
      an ancestor is excluded. A box held at 0 by a scroll or view timeline is
      visible. An `opacity` animation that reaches a frame above 0.02 is
      visible. A slider that never started is unstarted. Any other match is
      invisible.
    - Otherwise: visible.

    Unstarted slider text is in neither count. When the share would report,
    up to 8 of the largest hidden roots are probed: the browser scrolls each
    into view and reads it again. A root that shows counts as visible, except
    text under a box that still holds itself at opacity 0.

    **"After every reveal handler ran" mechanically.** This check is
    browser-only. Load the page in a live browser. Scroll from the top to the
    bottom in steps of at least 200 px or 70 percent of the viewport height,
    with one animation frame and 40 ms per step, to start scroll and timer
    reveal handlers. Scroll back to the top and wait 700 ms. Take a fresh
    capture and read the computed styles from it. Then run the scroll probe
    above. The measure is a snapshot. A handler that needs a click, or an
    animation that starts after the capture, does not run. A server read, a
    parsed file, or a static string cannot run these handlers, so the check
    does not apply to them.

    Verified against: `crates/core/src/checks/measures.rs::content_hidden_reports`
    (the 200, 150, and 0.3 gates) and `::check_content_hidden_at_rest`;
    `crates/core/src/browser/page_checks.rs::measure_hidden_text_dom` (the
    state classification and counting loop, lines 3509-3720, and the scroll
    probe, lines 3660-3698); `crates/browser/src/lib.rs::reveal_sweep`
    (lines 2076-2093) and the `content-hidden-at-rest` step (lines
    1348-1398); `../checks/check-content-hidden-at-rest.md`.
13. `text-occlusion` (warning). Fail text painted under an opaque element or a
    second text run, so part of it cannot be read. This check is browser-only;
    a parsed file has no layout and no hit test. It has three shapes, and a
    fourth advisory case.

    A victim is a painted text run that holds at least 2 UTF-16 units and
    shows at least 2 characters, has an effective opacity above 0.02, is not
    drawn at 1 px or less, is not blurred by 4 px or more, is not
    screen-reader-only, is not clipped to a sliver, and is not inside a
    skipped tag. Effective opacity is the product of the run's computed
    `opacity` and every ancestor's, with an absent value read as 1.

    **Probe shape.** Sample a grid inside the victim's probe rect, which is
    the run's rect cut by every scrolling or clipping ancestor. The grid is
    `clamp(round(width / 12), 6, 30)` columns by
    `clamp(round(height / 14), 1, 4)` rows, at cell centres, outside the
    viewport removed. Keep only the points on the run's recorded line rects;
    when no point lands on a line, keep the whole grid. At each point ask
    `elementFromPoint`. Skip an answer that is the victim, its ancestor or
    descendant, floated, a marquee, a pinned overlay, a scroller arrow, at
    effective opacity 0.02 or less, ignoring pointer events, not painted at
    capture, an `img`, `video`, `canvas`, or `picture`, buried under what
    answered, or buried under the page. A box occluder is opaque and
    decorated: a background color with alpha above 0.6, or at least two
    borders with width above 0 and color alpha above 0.3. A text occluder has
    its own text and is not laid out apart from the victim. An SVG graphic
    counts when it is a non-text box inside an SVG. Fail at a covered share
    of 0.3 or more for a box or border, and 0.45 or more for text or a
    graphic. A text or graphic finding also needs the victim or the occluder
    to be layered (`absolute`, `fixed`, or `sticky`), and the two must not
    share one SVG ancestor.

    **Headline shape.** A card is an element with background alpha above 0.7,
    a border or shadow, a width from 100 px to 0.8 of the viewport, and a
    height of at least 60 px. It is not a card when its `background-image` is
    a gradient or a URL, or when it is a pinned overlay. For a text run at
    40 px or more, fail when its intersection with a card is at least 8 px
    wide and half a line high, the text centre is outside the card's
    horizontal range, and the intersection is at most half the text width.

    **Leak shape.** For an inline element with background alpha above 0.6,
    top plus bottom padding of 24 px or more, a rect at least 12 by 24 px, a
    height of 2.2 line heights or more, and a non-empty sibling it overlaps
    by more than 4 px on each axis, fail the fill that leaks past its line.
    The overhang is `rect.height - line_count * line_height`; skip unless it
    is above 0.

    **Advisory case.** A covered page text inside a drawn product mockup is
    advisory. The leak host and a control inside the mockup keep the warning
    severity.

### Embedded source

The code that turns a scope into a check set, then the decisive function per
check. The path and line range name the source.

```rust
// crates/foundation/src/registry.rs:812-844
pub fn rule_scopes() -> Vec<&'static str> {
    let mut out: Vec<&'static str> = Vec::new();
    for rule in all_antipatterns() {
        for scope in rule.scopes.unwrap_or(&[]) {
            if !out.contains(scope) {
                out.push(scope);
            }
        }
    }
    out
}

pub fn filter_by_scopes<F, G>(findings: Vec<F>, scopes: &[&str], antipattern_of: G) -> Vec<F>
where
    G: Fn(&F) -> &str,
{
    if scopes.is_empty() {
        return findings;
    }
    findings
        .into_iter()
        .filter(|f| {
            get_antipattern(antipattern_of(f))
                .and_then(|rule| rule.scopes)
                .unwrap_or(&[])
                .iter()
                .any(|scope| scopes.contains(scope))
        })
        .collect()
}
```

```rust
// crates/core/src/browser/quality.rs:1985-2003 (gutter floor)
pub const BODY_TEXT_PHONE_VIEWPORT_MAX_PX: f64 = 480.0;

pub const BODY_TEXT_GUTTER_PHONE_PX: f64 = 12.0;

pub const BODY_TEXT_GUTTER_PX: f64 = 16.0;

pub fn body_text_gutter_floor(viewport_width: f64) -> f64 {
    if viewport_width <= BODY_TEXT_PHONE_VIEWPORT_MAX_PX {
        BODY_TEXT_GUTTER_PHONE_PX
    } else {
        BODY_TEXT_GUTTER_PX
    }
}
```

```rust
// crates/core/src/checks/measures.rs:1049-1057 (hidden-at-rest threshold)
pub fn content_hidden_reports(total_chars: f64, hidden_chars: f64) -> bool {
    total_chars >= 200.0 && hidden_chars >= 150.0 && hidden_chars / total_chars > 0.3
}
```

```rust
// crates/core/src/browser/page_checks.rs:2314-2318 (heading-rhythm constants)
    const MIN_VIOLATIONS: usize = 2;
    const CARD_EXEMPT_HEIGHT: f64 = 200.0;
    const MAX_BELOW_PX: f64 = 160.0;
    const MIN_DEFICIT_PX: f64 = 12.0;
```

```rust
// crates/core/src/browser/page_checks.rs:2542-2557 (card exemption)
    let inside_small_card = |h: ElId| -> bool {
        let mut cur = dom.parent(h);
        while let Some(c) = cur {
            if Some(c) == body {
                break;
            }
            if is_card_like_dom(dom, c) {
                let cr = dom.rect(c);
                if cr.height < CARD_EXEMPT_HEIGHT {
                    return true;
                }
            }
            cur = dom.parent(c);
        }
        false
    };
```

```rust
// crates/core/src/browser/page_checks.rs:462-482 (card-likeness)
pub fn is_card_like_dom(dom: &dyn Dom, el: ElId) -> bool {
    let tag = tag_lower(dom, el);
    if SAFE_TAGS.contains(&tag.as_str())
        || matches!(
            tag.as_str(),
            "input" | "select" | "textarea" | "img" | "video" | "canvas" | "picture"
        )
    {
        return false;
    }
    let layers = crate::checks::measures::parse_shadow_layers(&dom.style(el, "boxShadow"));
    let casts_shadow = layers.iter().any(|l| {
        l.alpha >= crate::checks::measures::FAINT_PAINT_ALPHA
            && (l.x != 0.0 || l.y != 0.0 || l.blur > 0.0 || l.spread != 0.0)
    });
    let rounded = has_corner_radius(&dom.style(el, "borderRadius"));
    if !casts_shadow && !rounded {
        return false;
    }
    card_edge_sides(dom, el, &layers) >= 3 || fill_differs_from_surface(dom, el)
}

/// A border on any side, or a shadow layer, for the inner card.
fn shows_border_or_shadow(dom: &dyn Dom, el: ElId) -> bool {
    let layers = crate::checks::measures::parse_shadow_layers(&dom.style(el, "boxShadow"));
    let casts_shadow = layers.iter().any(|l| {
        l.alpha >= crate::checks::measures::FAINT_PAINT_ALPHA
            && (l.x != 0.0 || l.y != 0.0 || l.blur > 0.0 || l.spread != 0.0)
    });
    casts_shadow || ["Top", "Right", "Bottom", "Left"]
        .iter()
        .any(|side| border_side_shows(dom, el, side, None))
}
```

The `SAFE_TAGS` list, in source order:

```rust
// crates/foundation/src/constants.rs:4-42
pub const SAFE_TAGS: &[&str] = &[
    "blockquote", "nav", "a", "input", "textarea", "select", "pre", "code",
    "span", "th", "td", "tr", "li", "label", "button", "hr", "html", "head",
    "body", "script", "style", "link", "meta", "title", "br", "img", "svg",
    "path", "circle", "rect", "line", "polyline", "polygon", "g", "defs",
    "use",
];
```

`BORDER_SAFE_TAGS` is `SAFE_TAGS` without `label`.

The skip predicates that run after `is_card_like_dom`:

```rust
// crates/core/src/browser/page_checks.rs:1261-1334 (check_layout loop)
    if pos == "absolute" || pos == "fixed" {
        continue;
    }
    if POPOVER_CLASS_RE.is_match(&cls) || has_popup_role(dom, el) {
        continue;
    }
    if utf16_len(js::trim(&dom.text_content(el))) < 10 {
        continue;
    }
    let rect = dom.rect(el);
    if rect.width < 50.0 || rect.height < 30.0 {
        continue;
    }
    if !shows_border_or_shadow(dom, el)
        || is_single_line_label_box(dom, el, &rect)
        || is_field_box(dom, el)
        || matches!(dom.style(el, "display").as_str(), "inline" | "contents")
        || is_media_frame(dom, el, &rect)
    {
        continue;
    }
    // ... and, on a card-like ancestor:
    //     !is_control_strip(dom, el)
    //     && !is_dialog_card(dom, p)
    //     && !is_page_frame(dom, p)
```

```rust
// crates/core/src/browser/page_checks.rs:58-72,1254-1262 (popover names and roles)
re!(
    POPOVER_CLASS_RE,
    format!(
        "(?:^|[^A-Za-z0-9])(?:{})(?:[^A-Za-z0-9]|$)",
        ["dropdown", "popover", "tooltip", "menu", "modal", "dialog"]
            .iter()
            .map(|w| js::ci(w))
            .collect::<Vec<_>>()
            .join("|")
    )
);

fn has_popup_role(dom: &dyn Dom, el: ElId) -> bool {
    dom.attr(el, "role").is_some_and(|role| {
        role.split_ascii_whitespace().any(|token| {
            matches!(
                js::to_lower_case(token).as_str(),
                "menu" | "listbox" | "tablist" | "radiogroup" | "toolbar"
            )
        })
    })
}
```

The dialog and page-frame gates:

```rust
// crates/core/src/browser/page_checks.rs:1218-1247,1359-1372
fn is_dialog_el(dom: &dyn Dom, el: ElId) -> bool {
    tag_lower(dom, el) == "dialog"
        || dom.attr(el, "role").is_some_and(|role| {
            role.split_ascii_whitespace()
                .any(|token| matches!(js::to_lower_case(token).as_str(), "dialog" | "alertdialog"))
        })
        || dom.attr(el, "aria-modal").is_some_and(|v| js::to_lower_case(js::trim(&v)) == "true")
}

fn is_dialog_card(dom: &dyn Dom, outer: ElId) -> bool {
    if is_dialog_el(dom, outer) {
        return true;
    }
    let mut cur = dom.parent(outer);
    while let Some(a) = cur {
        if is_dialog_el(dom, a) {
            return true;
        }
        if is_card_like_dom(dom, a) {
            return false;
        }
        cur = dom.parent(a);
    }
    false
}

const PAGE_FRAME_MIN_HEIGHT_SHARE: f64 = 0.75;

fn is_page_frame(dom: &dyn Dom, el: ElId) -> bool {
    let Some(root) = dom.document_element() else { return false };
    let client = dom.client_width(root);
    let vw = if client.is_finite() && client > 0.0 { client } else { dom.inner_width() };
    let scrolled = dom.scroll_height(root);
    let doc_height = if scrolled.is_finite() { math_max(dom.rect(root).height, scrolled) } else { dom.rect(root).height };
    if !(vw.is_finite() && vw > 0.0 && doc_height.is_finite() && doc_height > 0.0) {
        return false;
    }
    let r = dom.rect(el);
    r.all_finite()
        && r.left <= 1.0
        && r.width >= vw - 1.0
        && r.height >= doc_height * PAGE_FRAME_MIN_HEIGHT_SHARE
        && !shows_page_frame_edge(dom, el)
}
```

`is_single_line_label_box` is at lines 663-704, `is_field_box` at 736-804
(`FIELD_BUTTON_ROW_MAX_CHARS` is 20), `is_media_frame` at 707-722 (60 percent
of the box), and `is_control_strip` at 902-932
(`CONTROL_STRIP_MAX_HEIGHT_PX` is 64).

Verified against: `crates/foundation/src/constants.rs::border_safe_tags_is_safe_tags_minus_label`;
the fixtures and goldens `tests/fixtures/antipatterns/nested-cards.html` and
`tests/oracle/golden/detect-fixture-json-nested-cards-html.json`,
`nested-cards-controls.html`, `nested-cards-composer.html`, and
`nested-cards-page-frame.html`; and the browser tests
`crates/browser/tests/card_heuristics.rs`,
`crates/browser/tests/right_box.rs`, and
`crates/browser/tests/labels_and_code.rs`.

```rust
// crates/core/src/browser/page_checks.rs:814-864 (edge and corner sharing)
fn shares_card_edges(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let b = dom.rect(outer);
    if a.width <= 0.0 || b.width <= 0.0 {
        return false;
    }
    let border = |side: &str| {
        let v = parse_float(&dom.style(outer, &format!("border{side}Width")));
        if v.is_finite() { v } else { 0.0 }
    };
    let near = |x: f64, y: f64| (x - y).abs() <= 1.5;
    [
        near(a.top, b.top + border("Top")),
        near(a.right, b.right - border("Right")),
        near(a.bottom, b.bottom - border("Bottom")),
        near(a.left, b.left + border("Left")),
    ]
    .iter()
    .filter(|s| **s)
    .count() >= 3
}

fn shares_card_corner(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let b = dom.rect(outer);
    if a.width <= 0.0 || b.width <= 0.0 {
        return false;
    }
    let border = |side: &str| {
        let v = parse_float(&dom.style(outer, &format!("border{side}Width")));
        if v.is_finite() { v } else { 0.0 }
    };
    let near = |x: f64, y: f64| (x - y).abs() <= 1.5;
    let top = near(a.top, b.top + border("Top"));
    let right = near(a.right, b.right - border("Right"));
    let bottom = near(a.bottom, b.bottom - border("Bottom"));
    let left = near(a.left, b.left + border("Left"));
    (top || bottom) && (left || right)
}
```

```rust
// crates/core/src/browser/page_checks.rs:567,610-658 (edge and fill thresholds)
const CARD_EDGE_MIN_CHANNEL_DELTA: f64 = 8.0;

pub(crate) fn fill_differs_from_surface(dom: &dyn Dom, el: ElId) -> bool {
    let image = dom.style(el, "backgroundImage");
    if !image.is_empty() && image != "none" {
        return true;
    }
    let raw = dom.style(el, "backgroundColor");
    if crate::checks::measures::css_color_is_transparent(Some(&raw)) {
        return false;
    }
    let Some(surface) = super::element_checks::painted_surface_under(dom, el) else {
        return true;
    };
    let fill = super::element_checks::own_fill_over(dom, el, &surface);
    math_max(
        math_max((fill.r - surface.r).abs(), (fill.g - surface.g).abs()),
        (fill.b - surface.b).abs(),
    ) > 3.0
}
```

```rust
// crates/core/src/browser/page_checks.rs edge-flush gates (constants and shape)
let flush_right = left_gutter >= 6.0 && right_gap < 8.0 && right_gap > -24.0
    && !(right_gap >= 0.0 && in_page_gutter(right_inset));
// Flush left mirrors it on right_gap, left_gutter, and left_inset.
// At rest: scroll_left <= 4.0. Row: first_right <= last_left + 1.0.
// Page gutter: an inset from 12.0 to 48.0 px.
```

```rust
// crates/core/src/browser/element_checks.rs:5277, 5731 (text-overflow floors)
const TEXT_OVERFLOW_MIN_PX: f64 = 16.0;

const SPILL_MEETS_EM: f64 = 0.25;
```

The decisive `text-occlusion` thresholds and classification:

```rust
// crates/core/src/browser/page_checks.rs:4707-4736,4808-5213 (text occlusion)
const MARQUEE_TRACK_MAX_DEPTH: usize = 4;
const OVERPRINT_WRAP_LINES: f64 = 1.5;

// A victim per painted run.
if utf16_len(&text) < 2 || fewer_characters_than(&text, 2) { continue; }
if !is_painted_for_occlusion(dom, el) { continue; }
if effective_opacity_dom(dom, el) <= 0.02 || occlusion_victim_without_ink(dom, el) { continue; }
let full = dom.rect(el);
if full.width < 6.0 || full.height < 6.0 { continue; }
let Some(rect) = occlusion_probe_rect(dom, el, &full) else { continue; };
if rect.width < 6.0 || rect.height < 6.0 { continue; }
if rect.bottom <= 0.0 || rect.top >= vh { continue; }
if !painted(el) || super::painted::unpainted_text_box(dom, el).is_some() { continue; }
if ai_palette_blur_px(dom, el) >= OCCLUSION_ILLEGIBLE_BLUR_PX { continue; }
// ... then probe every kept point:
for (x, y) in occlusion_points_on_lines(dom, el, rect, vw, vh) {
    total += 1;
    let Some(top) = dom.element_from_point(x, y) else { continue };
    // skip victim/ancestor/descendant, floated, marquee, pinned overlay,
    // scroller arrow, opacity <= 0.02, pointer-events: none, not painted,
    // img/video/canvas/picture, buried_under_answer, buried_under_the_page
    if box_here && is_opaque_decorated_box(Some(&top_style)) && border_box_covers_point(...) {
        occluded += 1;
        occluder_kind = if paints_opaque_fill(dom, top) { "box" } else { "border" };
    } else if top_has_text && !laid_out_apart(dom, top, el) {
        occluded += 1;
        occluder_kind = if top_in_svg && !top_own_text { "graphic" } else { "text" };
    }
}
let Some(occ) = occluder_el else { continue };
if total == 0 { continue; }
let text_like = occluder_kind == "text" || occluder_kind == "graphic";
let occ_frac = occluded as f64 / total as f64;
if occ_frac < (if text_like { 0.45 } else { 0.3 }) { continue; }
if text_like
    && (!is_layered_element(dom, el) && !is_layered_element(dom, occ))
{ continue; }
// (ii) headline overhang and (iii) inline leak follow the gates in item 13.
```

`OCCLUSION_ILLEGIBLE_BLUR_PX` is 4. The full probe grid, line-rect filter,
`glyph_ink_band`, `overprints`, `laid_out_apart`, and the curtain and burial
helpers are in
[../checks/check-text-occlusion.md](../checks/check-text-occlusion.md),
with source ranges.

Verified against: the fixtures and goldens
`tests/fixtures/antipatterns/text-occlusion.html` and
`tests/oracle/golden/detect-fixture-json-text-occlusion-html.json`,
`text-occlusion-buried.html`, `text-occlusion-shapes.html`, and
`text-occlusion-scaled-1px.html`; and the browser tests
`crates/browser/tests/covered_text.rs`,
`crates/browser/tests/measured_boxes.rs`,
`crates/browser/tests/painted_gate_coverage.rs`,
`crates/browser/tests/not_visible_at_capture.rs`,
`crates/browser/tests/never_painted.rs`, and
`crates/browser/tests/advisory_contexts.rs` (the mockup advisory).

Limits. `nested-cards` and `heading-rhythm` need rendered rectangles. A parsed
file cannot prove either. `edge-flush-cards` is browser-only: a file has no
clip edge, no gap, and no rest position. The static card read uses class names
and declared styles as a proxy for `is_card_like_dom`, so it is weaker than
the computed-style read.

Judge each finding in context.

## Live-mode parameters

Every variant declares a coarse `density` parameter and authors spacing against
`var(--p-density, 1)`.

```json
{"id":"density","kind":"range","min":0.6,"max":1.4,"step":0.05,"default":1,"label":"Density"}
```

Add one structural parameter only when the topology genuinely branches. Follow
the parameter contract in [live.md](live.md).

## Report

Return, in order:

1. the layout assessment, one answer per question with rendered or source
   evidence;
2. the mechanical scan result, with each finding judged in context;
3. the spatial thesis you set;
4. the changes you made;
5. the verification answers, including the squint test;
6. the rerun scan result.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/layout.md`.
