> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Typeset

Typeset improves typography inside the established visual world. Typography
carries information, hierarchy, and voice. It does not replace the identity
unless the user asked to.

## Use it when

- The task is to fix, tune, or complete the type system of an existing surface.
- The confirmed families and roles can be preserved and improved.

## Do not use it when

- Replacing the typography would create a new identity. Route that through
  [new-work.md](new-work.md) and update `DESIGN.md`.
- The surface is native. Follow [ios.md](ios.md) or [android.md](android.md),
  including platform scaling and accessibility behavior.

## What type means by mode

- **Persuade and Experience:** display type may carry the voice. Use decisive
  contrast and a responsive scale when the composition benefits.
- **Operate and Read:** stability, scanability, and measure come first. A single
  well-tuned family and a fixed role scale are often right.

## Procedure

### 1. Run two isolated assessments

When a sub-agent is available and permitted, run the two assessments
independently. Otherwise run them yourself in this order. Do not let the
mechanical findings anchor the design assessment.

**Typographic assessment.** Inspect representative pages and styles. Answer
every question with a file, a selector, or a computed value:

- **Authority and fit:** which faces, weights, and roles are established? Do
  they fit the product and the selected world, or are they unexamined
  defaults? Is every family necessary?
- **Hierarchy:** can heading, body, label, metadata, and data roles be told
  apart at a glance? Are adjacent sizes or weights too close to carry
  different jobs?
- **Scale and consistency:** is there a deliberate role scale, or a collection
  of arbitrary values? Do repeated roles stay identical across screens and
  states?
- **Reading:** does body copy stay within a comfortable 45 to 75 character
  measure? Are line height, paragraph rhythm, contrast, and tracking tuned to
  the actual face, width, language, and surface?
- **Stress:** what happens with long headings, localization expansion, zoom,
  narrow containers, missing weights, and font fallback?
- **Delivery:** are only used assets loaded? Do fallback metrics, loading
  strategy, and variable-font settings avoid invisible text and disruptive
  reflow?

**Mechanical scan.** Run:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The type scan is the check set in the Evidence section. Judge the type
findings from that set.

Also inspect dynamic or arbitrary font values the detector cannot interpret.
Synthesize both assessments before editing, and note what each caught alone. A
clean scan is a floor, not proof of good typography.

### 2. Set the system

Before editing, state:

- the roles the interface needs;
- the intended contrast between those roles;
- the reading measure and density;
- which existing faces and weights are authoritative;
- any performance, localization, or accessibility constraints.

Use the fewest roles and families that make the hierarchy unmistakable. Combine
size, weight, space, and tone deliberately instead of asking size alone to do
all the work. Role names and tokens should describe purpose, not values.

### 3. Apply

- Keep body copy comfortably readable and zoomable. Use 1rem (16 pixels) as the
  ordinary web body floor unless a dense role, a platform convention, or a user
  setting justifies otherwise.
- Keep prose in the 45 to 75 character range. Tune line height inversely with
  measure: wider lines generally need more leading.
- Compensate light text on dark surfaces on all three perceptual axes: slightly
  more line height, a touch more tracking, and one step more weight when the
  face needs it.
- Tune line height to the face, width, language, and contrast, not a universal
  ratio.
- Keep repeated roles consistent across screens and states.
- Use numeric, tabular, code, and label features when their content benefits.
- Load only used font assets and weights. Provide metric-compatible fallbacks
  and avoid blocking text.
- Let marketing display type respond to available space when useful. Keep dense
  product and reading surfaces spatially predictable.
- Preserve browser zoom, user font settings, Dynamic Type, and platform text
  scaling.
- Use paragraph spacing or first-line indentation as the primary paragraph
  rhythm. Combining both usually double-marks the boundary.

Do not make type decorative at the expense of comprehension. Do not introduce a
second family without a clear role that only it can perform.

### 4. Fix line breaks

These rules follow Matthew Butterick's "Practical Typography", paraphrased.
Where his numbers differ from these, these stand.

- Set `text-wrap: balance` on headings and short centered blocks, and
  `text-wrap: pretty` on body copy. Both are progressive: a browser that
  ignores them keeps its default wrap.
- `pretty` pulls a word down beside a lone last word. It does not fill the last
  line, and a two-word tail is fine.
- In a column too narrow for either to help, edit the copy or widen the column.
- Break a heading by hand only between phrases, and check the break at every
  width the heading renders at. A hard break that lands mid-line on a phone is
  worse than the default wrap.
- An uneven break can carry meaning: a headline that lands on one word for
  weight, a poster line, a pull quote. Make it deliberate with a hard break or
  a wrap set on that element, and keep it rare. The `straggler` and
  `unbalanced-heading` findings are advisory for this reason. Say which breaks
  are intended.

### 5. Verify

- Primary, secondary, body, and metadata roles are recognizable without
  reading the copy.
- Long text remains comfortable across relevant widths and languages.
- The typography belongs to the product and its established world.
- Loading does not create disruptive reflow or invisible text.
- Zoom, text scaling, focus, contrast, and reduced viewport paths remain
  usable.
- The final mechanical scan has no unexplained findings.

Answer each item with rendered or source evidence, then rerun the scan. Do not
substitute a bare "yes" for verification.

When the hierarchy holds, hand off to [polish.md](polish.md) for the final
pass.

## Evidence to collect

Run the mechanical scan above and keep the raw result. The type scan is this
check set. A reader who has no runner can implement each check from the
numbered algorithm and the embedded code below. The full per-check spec,
examples, and fallback scripts live in `../checks/`.

### The type checks

1. `flat-type-hierarchy` (warning). Group the samples by role and pick each
   role's most frequent size; an `h1` tie keeps the largest, and any other
   role whose top two sizes are a near tie (the second count within 25 percent
   of the first and the second size at least 1.25 times the first) settles no
   size. A heading role with no settled size is dropped, and its sizes are
   kept. Pass when fewer than 3 roles settle, or the `h1` is smaller than the
   body. Fail when the largest adjacent step `sizes[i] / sizes[i - 1]` of the
   settled ladder is under 1.25. Pass instead when the dropped heading roles
   hold more elements than the settled ones and adding any dropped size to the
   ladder would reach a 1.25 step. Advisory when
   `type_roles_separated_by_weight` finds that weight, not size, carries the
   hierarchy. That test keeps the samples in the same 8 to under 200 px range
   with a finite weight. It takes the most common body weight, and a tie goes
   to the lighter weight. It then needs at least 4 in 5 of the heading
   samples to sit at least 200 heavier than that body weight. The weight
   result changes only the note on the finding, which reads
   `; weight separates headings from body text`, and the reported severity,
   which becomes advisory.
2. `overused-font` (warning). Fail the primary face when it is on the
   overused list and none of these pass conditions holds: it is a brand font
   on its own domain; it sets under 5 percent of the characters in boxed
   text; it is a Latin face that sets under 5 percent of the letters on a
   mostly Chinese, Japanese, or Korean page; or the capture proves the face
   is never drawn. Pass under 20 text elements, or when the top two face
   counts tie.

   - Overused list, in source order: Inter, Roboto, Open Sans, Lato,
     Montserrat, Arial, Helvetica, Fraunces, Instrument Sans, Instrument
     Serif, Geist, Geist Sans, Geist Mono, Mona Sans, Plus Jakarta Sans, Space
     Grotesk, Recoleta. Match a face after lowercase and after removing
     spaces, hyphens, and underscores, so `GeistSans` and `Geist Sans` count
     once.
   - Primary face. Take the first family in the computed `font-family` stack
     that is not a CSS generic (`serif`, `sans-serif`, `monospace`, and the
     other generic keywords). Count one text element per element that matches
     `p, h1, h2, h3, h4, h5, h6, li, td, th, dd, blockquote, figcaption, a,
     button, label, span`, holds visible direct text, and has a non-generic
     primary face. The primary face is the uniquely most-used face. A tie for
     first place passes.
   - Boxed text. A text element has a box when the element and every ancestor
     fail none of these tests: `hidden` attribute or hidden property,
     `display: none`, `visibility: hidden` or `collapse`, and
     `content-visibility: hidden`. Opacity is not read, because reveal
     animations hold real copy at 0. The character count is the sum of the
     element's own direct text nodes, each after white space collapse and
     trim. A face that sets under 5 percent of those characters stands down.
   - Own domain. Only a mapped brand face has one, and the domain is the
     face owner's site, not the site under review. Roboto, Google Sans, and
     Product Sans own `google.com`, `youtube.com`, `android.com`,
     `chromium.org`, `chrome.com`, `web.dev`, `gstatic.com`, and
     `firebase.google.com`. Geist, Geist Sans, and Geist Mono own
     `vercel.com`, `nextjs.org`, and `v0.app`. Mona Sans owns `github.com` and
     `githubnext.com`. A host matches a domain when it equals the domain or
     ends with a dot and the domain. No host name means not on its own
     domain. Any other face has no own domain.
   - Chinese, Japanese, or Korean page. Count alphabetic letters in boxed
     text and how many are Han, kana, or Hangul. The page is mostly that
     script when those letters are more than half of all letters. The face is
     exempt when its Latin letters are under 5 percent of all letters on the
     page. Digits, punctuation, and spaces count as neither.
   - Never drawn. Arial, Helvetica, and Roboto are system faces and never
     take this exemption. For another face, the capture must show that the
     page's rendered faces did not draw it and that `document.fonts` held no
     face of that family at any status except `error`. Missing measurements
     keep the finding.
3. `tiny-text` (warning). Fail body text drawn under 12 px. An uppercase run
   is a label, not body text: it stands down when `text-transform` is
   `uppercase`, or when the markup types it in capitals. A user-interface
   context stands down when the element is in `button, a, label, summary,
   pre, [role="button"], [role="link"], [role="tab"], [role="menuitem"],
   [role="option"], nav, footer, [aria-hidden="true"]`, or a class part names
   `badge, caption, chip, code, console, diff, label, meta, mock, pill,
   preview, tag, terminal, writes`. Also stand down for `sub`, `sup`, `code`,
   `kbd`, `samp`, `var`, `caption`, `figcaption`, and code runs. The full
   predicate is in [../checks/check-tiny-text.md](../checks/check-tiny-text.md).

   Verified against: `crates/core/src/browser/quality.rs::check_quality` (the
   tiny-body-text block, lines 2957-2996) and
   `crates/core/src/browser/quality.rs::typed_caps_label` (lines 1847-1853);
   the fixture `tests/fixtures/antipatterns/tiny-text-svg.html` and the
   goldens `tests/oracle/golden/detect-fixture-json-tiny-text-svg-html.json`
   and `tests/oracle/golden/detect-fixture-text-tiny-text-svg-html.json`;
   `../checks/check-tiny-text.md`.
4. `undersized-ui-text` (warning). Fail functional text under 11 px, or under
   10 px for non-interactive smallprint. Functional text is interactive or
   content-bearing interface text: links, buttons, navigation items, labels,
   table cells, meta rows, and timecodes. The 11 px floor holds in a footer.
   Non-interactive smallprint is text that is not interactive and sits in
   `small`, `footer`, or a class part that names `legal, copyright, fineprint,
   fine-print, smallprint, small-print, disclaimer, disclosure, footnote`.
   Report only when the size is 0.1 px or more under the floor, so 10.9 px
   reports against 11 and 9.9 px against 10. Stand down for code, `option`,
   `sub`, and `sup`. The full predicate is in
   [../checks/check-undersized-ui-text.md](../checks/check-undersized-ui-text.md).

   Verified against: `crates/core/src/browser/quality.rs::check_quality` (the
   undersized-functional-text block, lines 2998-3065),
   `crates/foundation/src/rules/text.rs::is_under_ui_text_floor` (lines
   163-184), the fixtures
   `tests/fixtures/antipatterns/undersized-ui-text*.html` with their goldens;
   `../checks/check-undersized-ui-text.md`.
5. `oversized-h1` (warning). Fail an `h1` whose font size is 72 px or more and
   whose text is 40 or more Unicode Transformation Format 16-bit (UTF-16)
   units. In the browser, also fail when the
   height ratio `rect.height / viewportHeight` is 0.28 or more, or the area
   ratio `(rect.width * rect.height) / (viewportWidth * viewportHeight)` is
   0.25 or more. Pass a shorter or smaller `h1`. The browser ratio path still
   requires both the 72 px size and the 40 UTF-16 units. The two ratios add a
   second gate and do not stand alone. The full predicate is in
   [../checks/check-oversized-h1.md](../checks/check-oversized-h1.md).

   Verified against: `crates/core/src/checks/measures.rs::check_oversized_h1`
   (lines 442-475, the size and length gate wraps the ratio gate),
   `crates/core/src/browser/element_checks.rs::check_element_oversized_h1_dom`
   (lines 4594-4621), and `../checks/check-oversized-h1.md`.
6. `line-length` (warning). Fail a reading block whose measured lines run
   long. A line is long when its estimated count is above `lineMax + 5` (85
   with the default 80). Charge only when 2 or more lines run long. Estimate
   a line's characters as `renderedLen * w / totalWidth`. A reading block is
   a quality text tag (`p`, `li`, `td`, `th`, `dd`, `blockquote`,
   `figcaption`) or a prose block. `has_direct_text` is true when a direct
   text node holds more than 10 UTF-16 units after trim. `prose_in_phrasing`
   is true when `has_direct_text` is false, the tag is `p`, `li`, `dd`, or
   `blockquote`, and every child holds only phrasing. `prose_block` is true
   when the tag is `div`, `section`, `article`, `aside`, or `main`, with
   direct text, text longer than `lineMax`, font size under 24 px, `block` or
   `flow-root` display, white
   space that does not start with `pre`, only phrasing children, and no
   control or link ancestor. `own_line_widths` drops the line boxes whose
   centre falls inside a child `ul`, `ol`, `dl`, or `menu`, and then
   subtracts that block's rendered text. The full predicate is in
   [../checks/check-line-length.md](../checks/check-line-length.md).

   Verified against: `crates/foundation/src/rules/text.rs::QUALITY_TEXT_TAGS`
   (line 43), `crates/core/src/browser/quality.rs::quality_input` (lines
   3169-3192, the `has_direct_text` gate at line 3171),
   `crates/core/src/browser/quality.rs::is_prose_block` (lines 1800-1808),
   `crates/core/src/browser/quality.rs::own_line_widths` (lines 1080-1105),
   `crates/core/src/browser/text_geometry.rs::holds_only_phrasing` (line 71),
   the line-length block at `crates/core/src/browser/quality.rs` (lines
   2291-2322), the tests `line_length_reads_the_rendered_line_not_the_box`
   and `line_length_leaves_a_nested_list_to_its_own_items`, and
   `../checks/check-line-length.md`.
7. `tight-leading` (warning). Fail body text whose ratio
   `linePitchPx / fontSize`, rounded to two decimals, is under 1.3. Require
   all of these base gates: the element has visible direct text; its own text
   is over 50 UTF-16 units; it is not a heading; its font size is above 0 and
   under 24 px; its computed line height exists; and its text rectangle is at
   least 1.5 line boxes tall. The line pitch is the block's
   line height, or the taller of the run's line height and the block strut
   around an inline run.

   Any one exemption passes the element. Fail only when every exemption is
   false.
   - Lead text. Font size is 20 px or more, the shown ratio is 1.15 or more,
     and the text renders on 3 lines or fewer. Clipped lines do not render.
   - Caps label. The shown ratio is 1.0 or more, and either the computed
     `text-transform` is `uppercase` with 3 rendered lines or fewer, or the
     text is typed in capitals: under 80 UTF-16 units after white space
     collapse and trim, a capitalized run, and every alphabetic character is
     uppercase. The static engine cannot count lines and uses the 80-unit
     limit for the declared uppercase branch too.
   - Code run. The family is monospace, white space starts with `pre` and is
     not `pre-line`, or white space is `break-spaces`; and the run sits in a
     `pre`, `code`, or `samp`, or its direct text holds a box-drawing
     character in `U+2500` to `U+257F`.
   - Bold title. Font weight is 600 or more, and either a line clamp holds
     the text or the rendered lines are 2 or fewer. A box that only clips
     with `overflow: hidden` does not clamp.
   - Heading. The element is a heading or has `role="heading"`, or it sits
     under one with no reading block (`p`, `li`, `td`, `th`, `dd`,
     `blockquote`, `figcaption`) between them.

   The monospace family predicate reads only the first family in the computed
   stack. It trims and unquotes that name and lowercases it. It passes when
   the name is one of `andale mono`, `cascadia code`, `consolas`, `courier`,
   `courier new`, `fira code`, `hack`, `inconsolata`, `lucida console`,
   `menlo`, `monaco`, or `source code pro`, or when an alphanumeric word in
   the name is `mono`, `monospace`, `monospaced`, or `sfmono`. The full check
   is in [../checks/check-tight-leading.md](../checks/check-tight-leading.md).

   Verified against: `crates/core/src/checks/text_rules.rs::is_monospace_family`
   (lines 461-475) and `MONOSPACE_FACES` (lines 416-429); the test
   `monospace_faces_advance_six_tenths_of_an_em` (lines 761-777);
   `../checks/check-tight-leading.md`.
8. `all-caps-body` (warning). Fail an element whose computed
   `text-transform` is `uppercase` and whose own text, trimmed and collapsed,
   is 80 or more UTF-16 units. A short uppercase kicker, button, or eyebrow
   stays silent.
9. `wide-tracking` (warning). Fail body text whose
   `letterSpacing / fontSize` is above 0.05 em. Stand down for caps labels
   under 80 characters, control labels, and Chinese, Japanese, or Korean text.
   A control label is an element or ancestor that matches
   `a[href], button, [role="button"], [role="link"], [role="tab"]`, whose
   trimmed text holds at most 40 letters, and whose text box stays on one
   line (height at most 1.5 line heights; an unmeasured box counts as one
   line). The browser engine applies this stand-down. The static file engine
   does not. The full check is in
   [../checks/check-wide-tracking.md](../checks/check-wide-tracking.md).

   Verified against: `crates/core/src/browser/quality.rs::TRACKED_CONTROL_LABEL`
   (line 1822) and `::short_one_line_label` (lines 1833-1839);
   `crates/core/src/checks/measures.rs::text_wraps_to_multiple_lines` (lines
   1130-1135) and `TRACKED_LABEL_MAX_CHARS` (line 1109); the browser block at
   lines 3085-3134; `../checks/check-wide-tracking.md`.
10. `extreme-negative-tracking` (warning). Fail crushed negative tracking:
    `letterSpacing / fontSize` under -0.09 when the font size is 40 px or
    more, or under -0.07 otherwise. Pass Chinese, Japanese, or Korean text.
11. `italic-serif-display` (warning). Fail an oversized italic serif display
    headline. Judge the editorial register in context. All four conditions
    must hold. The computed `font-style` is exactly `italic`. The role is
    `h1` or `h2`; the engine selector is `h1,h2`, and the static engine reads
    no other tag. The font size is 48 px or more. The family resolves as
    serif: its first non-generic face is on `KNOWN_SERIF_FONTS`, or the
    declared stack contains the `serif` generic. The full list is:
    `fraunces`, `recoleta`, `newsreader`, `playfair display`, `playfair`,
    `cormorant`, `cormorant garamond`, `garamond`, `eb garamond`, `tiempos`,
    `tiempos headline`, `tiempos text`, `lora`, `vollkorn`, `spectral`,
    `source serif pro`, `source serif 4`, `source serif`, `ibm plex serif`,
    `merriweather`, `libre caslon`, `libre baskerville`, `baskerville`,
    `georgia`, `times new roman`, `times`, `dm serif display`,
    `dm serif text`, `instrument serif`, `gt sectra`, `ogg`, `canela`,
    `freight display`, and `freight text`. A 24 px italic serif heading
    passes. So does a `clamp()` whose
    computed size lands under 48 px. The browser reads the typography of the
    element that owns the direct text, so `h1` with an italic child `em` is
    checked on the `em`, and one finding is attributed to the heading. Roman
    text inside an italic heading passes.

    Verified against: `crates/foundation/src/constants.rs::KNOWN_SERIF_FONTS`
    (lines 210-246); `crates/html/tests/italic_heading.rs`.
12. `straggler` (advisory). Fail a paragraph whose last line holds one word.
    Keep it when the break is intended.
13. `unbalanced-heading` (advisory). Fail a heading of two or three lines
    whose last line is under 35 percent (ratio 0.35) as wide as the line
    above, when it has at least three words. Keep it when the break carries
    weight.
14. `justified-text` (warning). Fail justification without hyphenation in a
    narrow column. The column is narrow when its estimated characters per
    line is 45 or fewer: `width / (fontSize * 0.5) <= 45`, so the width is at
    most 22.5 times the font size. Require `text-align: justify`, a hyphen
    value other than `auto`, a positive block width, and two or more rendered
    lines. For an inline run, measure the block around it, and use that block
    only when it has no direct text of its own to report. Chinese, Japanese,
    Korean, Thai, and Arabic scripts pass when more than half of the
    alphabetic letters in the first 400 characters belong to one of them.
15. `skipped-heading` (warning). Fail a heading level that jumps, such as `h1`
    then `h3` with no `h2`.
16. `heading-rhythm` (warning). Fail an `h2`, `h3`, or `h4` whose space above
    is clearly smaller than its space below, or even with it while the block
    above ends in running prose. Measure above from the bottom of the nearest
    laid-out block above to the heading cluster top. Measure below from the
    heading bottom to the nearest laid-out block below. Step past empty
    spacers. The gap below must be at least 6 px and at most 160 px
    (`MAX_BELOW_PX`). A gap below 6 px or above 160 px skips the heading.
    Skip a heading inside a card shorter than 200 px (`CARD_EXEMPT_HEIGHT`).
    Crowded means `above < below * 0.75` and `below - above >= 12`
    (`MIN_DEFICIT_PX`). Even under prose means not crowded,
    `above <= below + 0.5` (`RHYTHM_EVEN_SLACK_PX`), and the block above ends
    in running prose: at least 80 characters on at least 2 rendered lines,
    set no larger than 1.25 times the body text size, spanning at least half
    the heading width, and not a heading. Report only when at least 2 headings
    qualify, and report one finding per qualifying heading. The full predicate
    is in
    [../checks/check-heading-rhythm.md](../checks/check-heading-rhythm.md).

    Verified against: `crates/core/src/browser/page_checks.rs::check_heading_rhythm_dom`
    (lines 2314-2318 and the matching test); `../checks/check-heading-rhythm.md`.
17. `em-dash-overuse` (advisory). Fail body copy with at least 8 em dashes
    when its white-space-collapsed length is at most 500 UTF-16 units per
    dash: `length <= count * 500`. A long article with a few dashes passes.
    Count each `—` character. A run of exactly two `—` characters is the
    Chinese paired dash and counts once; any other run counts each character.
    A run of exactly 2 hyphens counts once when no white space follows. A run
    of exactly 3 hyphens counts once when it sits between alphanumeric
    characters. A longer hyphen run is a rule and counts zero.

    The browser engine subtracts separator dashes before it applies the
    floor. A dash is a separator when it follows a short leading term in a
    list item and introduces that term's description, as a colon would. The
    separator count is `list_separator_dashes`. Read up to 2000 `<li>`
    elements that have a measured rectangle and no nested `<li>`. Take the
    item's collapsed text after leading non-alphanumeric marks (a bullet or a
    check glyph). Split at the first `—`. The leading term must be non-empty,
    at most 60 characters and 6 words, with no sentence end (`.`, `!`, `?`,
    `。`, `！`, `？`), and the rest must be non-empty. The dash separates only
    when the rest opens with an alphabetic character that is not lowercase,
    or the term is an element of its own (a descendant within 3 levels, at
    most 32 nodes, whose collapsed text equals the term). The item must be
    painted at capture, and the rendered text must contain `term —` or
    `term—`. Group the accepted items by the list's own parent (the item's
    grandparent). Keep only a group with at least 3 items, and sum the items
    in the kept groups. That sum is the separator count. The static file
    engine has no list structure and counts every em dash.
18. `design-system-font` (warning). Fail a font family that is not declared
    in `DESIGN.md` typography. The `typography` object holds one named role
    per entry (`display`, `body`, and so on), and each role holds a
    `fontFamily` stack. Build the allowed set from the primary family of each
    stack: split the stack on commas outside parentheses, normalize each name
    (trim it, strip `!important`, strip edge quotes, replace `+` with a
    space, collapse whitespace, and lowercase it), drop generic families, and
    take the first remaining name. The comparison is exact, with no
    tolerance. An empty stack, a generic family, a `var(...)` stack, and a
    target with no declared fonts pass. The rule is in
    [../tokens/design-md.md](../tokens/design-md.md). The full check is in
    [../checks/check-design-system-font.md](../checks/check-design-system-font.md).

    Verified against: `crates/detect/src/design_system.rs::normalize_design_system`,
    `check_font_stack`, and `is_allowed_font`;
    `../checks/check-design-system-font.md`.
19. `design-system-font-size` (advisory). Fail a literal `font-size`,
    `fontSize`, or Tailwind `text-[...]` size that is off the `DESIGN.md` type
    ramp. Build the ramp from every literal `typography.*.fontSize` value and
    every `typography.scale` step, and resolve `rem` as 16 px at the root. A
    size matches when its absolute difference from an allowed step is 0.5 px
    or less (`FONT_SIZE_TOLERANCE_PX`). Judge both endpoints of a `clamp()`.
    A value that is not a literal passes. This check is source-scan only and
    does not run in a browser or static engine. The rule is in
    [../tokens/design-md.md](../tokens/design-md.md). The full check is in
    [../checks/check-design-system-font-size.md](../checks/check-design-system-font-size.md).

    Verified against: `crates/detect/src/design_system.rs::check_font_size_value`
    and `off_ramp_clamp_endpoints`;
    `../checks/check-design-system-font-size.md`.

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
// crates/core/src/checks/rules.rs:2347-2368
pub const TYPE_HIERARCHY_SELECTOR: &str = "h1,h2,h3,h4,h5,h6,p,li,td,th,dd,blockquote,figcaption";
pub const TYPE_HIERARCHY_MIN_ROLES: usize = 3;
pub const TYPE_HIERARCHY_MIN_STEP_RATIO: f64 = 1.25;

// One `{ role, size }` entry the samples hold, plus the computed font weight
// (NaN when it does not read as a weight).
pub struct TypeSample {
    pub role: String,
    pub size: f64,
    pub weight: f64,
}

pub const TYPE_HIERARCHY_WEIGHT_STEP: f64 = 200.0;
pub const TYPE_HIERARCHY_WEIGHT_SHARE: f64 = 0.8;
```

```rust
// crates/core/src/checks/rules.rs:2444-2452,2510 (role and near-tie gate)
pub fn type_hierarchy_role(tag: &str) -> String {
    let tag = js::to_lower_case(tag);
    let b = tag.as_bytes();
    if b.len() == 2 && b[0] == b'h' && (b'1'..=b'6').contains(&b[1]) {
        tag
    } else {
        "body".to_string()
    }
}

// How close in count, as a share of the most frequent size, a larger second
// size has to come before a heading role has no settled size.
const TYPE_ROLE_NEAR_TIE: f64 = 0.25;
```

```rust
// crates/core/src/checks/rules.rs:2455-2506 (dominant size per role)
fn dominant_type_role_size(role: &str, samples: &[f64]) -> Option<f64> {
    // `new Map()` keeps insertion order; the JS sorts by count desc then size asc.
    let mut counts: Vec<(f64, f64)> = Vec::new();
    for size in samples {
        match counts
            .iter_mut()
            .find(|(k, _)| crate::js_ext_b::same_value_zero(*k, *size))
        {
            Some(slot) => slot.1 += 1.0,
            None => counts.push((*size, 1.0)),
        }
    }
    let mut ranked = counts;
    ranked.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.partial_cmp(&b.0).unwrap_or(std::cmp::Ordering::Equal))
    });
    if ranked.len() > 1 && ranked[0].1 == ranked[1].1 {
        // A page whose h1 is set at two sizes equally often still has a top of
        // its ladder, at the larger size. Every other role with no dominant
        // size stays out.
        if role != "h1" {
            return None;
        }
        let top = ranked[0].1;
        return ranked
            .iter()
            .take_while(|(_, count)| *count == top)
            .map(|(size, _)| *size)
            .reduce(math_max);
    }
    // A near tie with the larger size second settles nothing either for a
    // heading level under the h1. The h1 and the body keep their most frequent
    // size. Two sizes a full step apart straddle the ladder and stay flat at
    // either size, so the most frequent stands.
    if role != "h1"
        && role != "body"
        && ranked.len() > 1
        && ranked[1].1 >= ranked[0].1 * (1.0 - TYPE_ROLE_NEAR_TIE)
        && ranked[1].0 >= ranked[0].0 * TYPE_HIERARCHY_MIN_STEP_RATIO
    {
        return None;
    }
    ranked.first().map(|(size, _)| *size)
}
```

```rust
// crates/core/src/checks/rules.rs:2513-2623 (flat-type-hierarchy decision)
pub fn check_flat_type_hierarchy_samples(samples: &[TypeSample]) -> Vec<RuleHit> {
    // `new Map()` keyed by role, in first-seen order.
    let mut by_role: Vec<(String, Vec<f64>)> = Vec::new();
    for sample in samples {
        let size = math_round(sample.size * 10.0) / 10.0;
        if sample.role.is_empty() || !size.is_finite() || size < 8.0 || size >= 200.0 {
            continue;
        }
        match by_role.iter_mut().find(|(r, _)| *r == sample.role) {
            Some(slot) => slot.1.push(size),
            None => by_role.push((sample.role.clone(), vec![size])),
        }
    }

    // The ladder is read from the roles whose size the samples settle. A
    // heading level with no dominant size drops out, and which of its sizes
    // stands for it is not something the samples say.
    let (mut settled_headings, mut dropped_headings) = (0usize, 0usize);
    let mut dropped_sizes: Vec<f64> = Vec::new();
    let mut roles: Vec<(String, f64)> = Vec::new();
    for (role, sizes) in by_role {
        let heading = role != "body";
        match dominant_type_role_size(&role, &sizes) {
            Some(size) => {
                if heading {
                    settled_headings += sizes.len();
                }
                roles.push((role, size));
            }
            None if heading => {
                dropped_headings += sizes.len();
                dropped_sizes.extend(sizes);
            }
            None => {}
        }
    }

    if roles.len() < TYPE_HIERARCHY_MIN_ROLES {
        return Vec::new();
    }

    // An h1 set smaller than the body text is not the page's title but a
    // label wearing the tag; the page's real headline sits in some other
    // element, and a ladder topped by the label measures nothing a reader sees.
    let size_of = |name: &str| roles.iter().find(|(r, _)| r == name).map(|(_, size)| *size);
    if let (Some(h1), Some(body)) = (size_of("h1"), size_of("body")) {
        if h1 < body {
            return Vec::new();
        }
    }

    roles.sort_by(|a, b| {
        a.1.partial_cmp(&b.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| a.0.cmp(&b.0))
    });
    let largest_step_of = |sizes: &[f64]| -> f64 {
        let mut step = 1.0f64;
        for i in 1..sizes.len() {
            step = math_max(step, sizes[i] / sizes[i - 1]);
        }
        step
    };
    let ladder: Vec<f64> = roles.iter().map(|(_, size)| *size).collect();
    let largest_step = largest_step_of(&ladder);
    if largest_step >= TYPE_HIERARCHY_MIN_STEP_RATIO {
        return Vec::new();
    }

    // When the dropped heading levels hold most of the page's headings, the
    // ladder leaves out the headings a reader sees, and the verdict rests on
    // what they would add. When no dropped size would break the flatness, the
    // ramp is flat whichever size stands for them, and it reports as before.
    if dropped_headings > settled_headings
        && dropped_sizes.iter().any(|&extra| {
            let mut with = ladder.clone();
            with.push(extra);
            with.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
            largest_step_of(&with) >= TYPE_HIERARCHY_MIN_STEP_RATIO
        })
    {
        return Vec::new();
    }

    let role_sizes: Vec<String> = roles
        .iter()
        .map(|(role, size)| format!("{} {}px", role, number_to_string(*size)))
        .collect();
    let weight_note = if type_roles_separated_by_weight(samples) {
        "; weight separates headings from body text"
    } else {
        ""
    };
    vec![RuleHit::new(
        "flat-type-hierarchy",
        format!(
            "Role sizes: {} (largest adjacent step {}:1; target {}:1{weight_note})",
            role_sizes.join(", "),
            to_fixed(largest_step, 2),
            number_to_string(TYPE_HIERARCHY_MIN_STEP_RATIO)
        ),
    )]
}
```

```rust
// crates/core/src/browser/quality.rs:2291-2322 (line-length decision)
        if (has_direct_text || prose_in_phrasing)
            && (QUALITY_TEXT_TAGS.contains(&tag) || prose_block)
            && rect.width > 0.0
            && (text_len as f64) > line_max
        {
            if let Some((widths, rendered_len)) = own_line_widths(dom, el) {
                let total: f64 = widths.iter().sum();
                if total > 0.0 {
                    let over = line_max + 5.0;
                    let chars = |w: f64| rendered_len * w / total;
                    let long = widths.iter().filter(|w| chars(**w) > over).count();
                    if long >= 2 {
                        findings.extend(fine_print_hit(RuleHit::new(
                            "line-length",
                            format!("~{} chars on {} of {} rendered lines (aim for <{})",
                                number_to_string(math_round(chars(longest))),
                                number_to_string(long as f64),
                                number_to_string(widths.len() as f64),
                                number_to_string(line_max)),
                        )));
                    }
                }
            }
        }
```

```rust
// crates/foundation/src/rules/text.rs:52-64 (leading floor constants)
pub const LEADING_DISPLAY_TYPE_PX: f64 = 24.0;
pub const LEADING_LEAD_TEXT_PX: f64 = 20.0;
pub const LEADING_LEAD_TEXT_MAX_LINES: f64 = 3.0;
pub const LEADING_LEAD_TEXT_MIN_RATIO: f64 = 1.15;
pub const LEADING_CAPS_LABEL_MIN_RATIO: f64 = 1.0;
pub const LEADING_MIN_LINE_BOXES: f64 = 1.5;
pub const LEADING_BOLD_TITLE_WEIGHT: f64 = 600.0;
pub const LEADING_BOLD_TITLE_MAX_LINES: f64 = 2.0;
```

```rust
// crates/foundation/src/rules/text.rs:154-161 (bold-title gate)
pub fn is_bold_title_leading(weight: f64, lines: Option<f64>, line_clamped: bool) -> bool {
    weight >= LEADING_BOLD_TITLE_WEIGHT
        && (line_clamped || lines.is_some_and(|l| l <= LEADING_BOLD_TITLE_MAX_LINES))
}
```

```rust
// crates/core/src/browser/quality.rs:2843-2869 (the other three exemptions)
let lead_text = || {
    font_size >= LEADING_LEAD_TEXT_PX
        && shown >= LEADING_LEAD_TEXT_MIN_RATIO
        && shown_line_count(dom, el, &text_rect, lh, font_size)
            <= LEADING_LEAD_TEXT_MAX_LINES
};
let caps = || {
    shown >= LEADING_CAPS_LABEL_MIN_RATIO
        && ((st("textTransform") == "uppercase"
            && shown_line_count(dom, el, &text_rect, lh, font_size)
                <= LEADING_LEAD_TEXT_MAX_LINES)
            || typed_caps_text(dom, el))
};
let is_code_run = || {
    is_monospace_family(&st("fontFamily"))
        && ((st("whiteSpace").starts_with("pre") && st("whiteSpace") != "pre-line")
            || st("whiteSpace") == "break-spaces")
        && (closest_or_none(dom, el, "pre, code, samp").is_some()
            || direct_text(dom, el)
                .chars()
                .any(|c| ('\u{2500}'..='\u{257F}').contains(&c)))
};
```

`is_capitalized_run` is true when the text has at least one uppercase letter
and no lowercase letter. Characters with no case, such as digits and
punctuation, do not change the result.

`typed_caps_text` is under 80 UTF-16 units, a capitalized run, and every
alphabetic character uppercase:

```rust
// crates/core/src/browser/quality.rs:1859-1864
fn typed_caps_text(dom: &dyn Dom, el: ElId) -> bool {
    let text = collapse_ws(js::trim(&dom.text_content(el)));
    utf16_len(&text) < ALL_CAPS_LONG_RUN
        && is_capitalized_run(&text)
        && text.chars().filter(|c| c.is_alphabetic()).all(|c| c.is_uppercase())
}
```

Verified against: `crates/core/src/checks/measures.rs::is_capitalized_run`
(lines 1111-1125) and `crates/core/src/browser/quality.rs::typed_caps_text`
(lines 1859-1864); the `uppercase label` case in the leading test at
`crates/core/src/browser/quality.rs` (around line 5891).

```rust
// crates/foundation/src/constants.rs:136-162 (own domain)
pub const BRAND_FONT_DOMAINS: &[(&str, &[&str])] = &[
    ("roboto", GOOGLE_DOMAINS),
    ("google sans", GOOGLE_DOMAINS),
    ("product sans", GOOGLE_DOMAINS),
    ("geist", VERCEL_DOMAINS),
    ("geist sans", VERCEL_DOMAINS),
    ("geist mono", VERCEL_DOMAINS),
    ("mona sans", GITHUB_DOMAINS),
];

pub fn is_brand_font_on_own_domain(font: &str, hostname: Option<&str>) -> bool {
    let Some(hostname) = hostname else {
        return false;
    };
    let Some((_, allowed)) = BRAND_FONT_DOMAINS.iter().find(|(name, _)| *name == font) else {
        return false;
    };
    let host = crate::js::to_lower_case(hostname);
    allowed
        .iter()
        .any(|suffix| host == *suffix || host.ends_with(&format!(".{}", suffix)))
}
```

The canonical key that merges spellings. `overused_font_name` lowercases both
the face and each list entry, then removes spaces, hyphens, and underscores.
The key is looked up in the overused list, and the list entry with spaces is
the canonical name used for counting and for the own-domain lookup. Thus
`geist-mono` and `Geist Mono` both yield the key `geistmono`, `GeistSans` and
`Geist Sans` both yield the key `geistsans`, and the matching canonical entry
is `geist sans`, which matches the `vercel.com` domain list. A key with extra
words, such as `geistsans fallback`, matches nothing.

```rust
// crates/foundation/src/constants.rs:107-118, with lowercasing inside squash
pub fn overused_font_name(face: &str) -> Option<&'static str> {
    let squash = |s: &str| -> String {
        s.to_lowercase()
            .chars()
            .filter(|c| !matches!(c, ' ' | '-' | '_'))
            .collect()
    };
    let key = squash(face);
    if key.is_empty() {
        return None;
    }
    OVERUSED_FONTS.iter().copied().find(|f| squash(f) == key)
}
```

Verified against: `crates/foundation/src/constants.rs::overused_font_name_merges_spellings`
(`geistsans`, `geist sans`, `geist-mono`, `space_grotesk`, and
`plusjakartasans`, plus the `intertight` and `geistsans fallback` rejects);
and the fixture plus golden
`tests/fixtures/antipatterns/overused-font-spellings.html` and
`tests/oracle/golden/detect-fixture-text-overused-font-spellings-html.json`.

```rust
// crates/core/src/browser/page_checks.rs:103-176 (boxed text and the CJK gate)
pub const OVERUSED_FONT_MIN_CHAR_SHARE: f64 = 0.05;

fn sets_next_to_none_of_the_text(font: &str, chars: &[(String, f64)], total: f64) -> bool {
    if !(total > 0.0) {
        return false;
    }
    let own = chars.iter().find(|(k, _)| k == font).map_or(0.0, |(_, c)| *c);
    own / total < OVERUSED_FONT_MIN_CHAR_SHARE
}

fn latin_face_on_a_cjk_page(font: &str, tally: &LetterTally) -> bool {
    if !(tally.letters > 0.0) || tally.cjk * 2.0 <= tally.letters {
        return false;
    }
    let latin = tally.latin_by_face.iter().find(|(k, _)| k == font).map_or(0.0, |(_, c)| *c);
    latin / tally.letters < OVERUSED_FONT_MIN_CHAR_SHARE
}
```

The `italic-serif-display` gate. `resolve_serif` reads the first non-generic
face and the `serif` generic in the declared stack:

```rust
// crates/core/src/checks/rules.rs:1778-1840 (serif resolution and the gate)
pub fn check_italic_serif(opts: &ItalicSerifOpts) -> Vec<RuleHit> {
    if opts.font_style.as_deref() != Some("italic") {
        return Vec::new();
    }
    let tag = opts.tag.as_str();
    if tag != "h1" && !(tag == "h2" && opts.font_size >= 48.0) {
        return Vec::new();
    }
    if opts.font_size < 48.0 {
        return Vec::new();
    }
    let res = resolve_serif(opts.font_family.as_deref());
    if !res.is_serif {
        return Vec::new();
    }
    let text = slice_utf16_start(js::trim(opts.heading_text.as_deref().unwrap_or("")), 60);
    vec![RuleHit::new(
        "italic-serif-display",
        format!(
            "italic serif {} ({}) at {}px \"{}\"",
            tag,
            res.primary.as_deref().unwrap_or("serif"),
            number_to_string(math_round(opts.font_size)),
            text
        ),
    )]
}
```

`resolve_serif` lowercases and strips the edge quotes from each comma token.
It takes the first token that is not a CSS generic. That face is serif when it
is in `KNOWN_SERIF_FONTS`, or when any token is exactly `serif`.

Verified against: `crates/html/tests/italic_heading.rs` (72 px `Georgia,
serif` reports once per heading; 24 px, `Arial, sans-serif`, roman, hidden,
and `display: none` pass; `clamp(58px,5.55vw,88px)` reports and
`clamp(20px,2vw,36px)` passes);
`crates/core/src/browser/element_checks.rs::italic_serif_checks_visible_heading_text_including_inline_children`
(inline `em` children, and the hidden and 24 px exemptions); and the vectors
`tests/oracle/vectors/calls/rules.checks/checkItalicSerif.jsonl` and
`resolveSerif.jsonl`.

The `type_roles_separated_by_weight` helper:

```rust
// crates/core/src/checks/rules.rs:2399-2434
pub fn type_roles_separated_by_weight(samples: &[TypeSample]) -> bool {
    let mut body_weights: Vec<(f64, usize)> = Vec::new();
    let mut heading_weights: Vec<f64> = Vec::new();
    for sample in samples.iter().filter(|s| type_sample_in_range(s)) {
        if !sample.weight.is_finite() {
            continue;
        }
        if sample.role == "body" {
            match body_weights.iter_mut().find(|(w, _)| *w == sample.weight) {
                Some(slot) => slot.1 += 1,
                None => body_weights.push((sample.weight, 1)),
            }
        } else {
            heading_weights.push(sample.weight);
        }
    }
    // The most common body weight; a tie goes to the lighter one.
    let Some(body) = body_weights
        .iter()
        .max_by(|a, b| a.1.cmp(&b.1).then(b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal)))
        .map(|(w, _)| *w)
    else {
        return false;
    };
    if heading_weights.is_empty() {
        return false;
    }
    let heavier = heading_weights.iter().filter(|w| **w >= body + TYPE_HIERARCHY_WEIGHT_STEP).count();
    heavier as f64 >= TYPE_HIERARCHY_WEIGHT_SHARE * heading_weights.len() as f64
}
```

`TYPE_HIERARCHY_WEIGHT_STEP` is 200 and `TYPE_HIERARCHY_WEIGHT_SHARE` is 0.8.
`type_sample_in_range` keeps a non-empty role with a finite size from 8 to
under 200.

Verified against: `crates/core/src/checks/rules.rs::flat_type_hierarchy_is_advisory_when_weight_separates_the_roles`
(otto.de's bold headings report advisory with the weight note; co-trip.jp's
500 and 400 headings do not).

The em-dash separator count and its constants:

```rust
// crates/core/src/browser/text_collectors.rs:645-665,684-693,696-761
const SEPARATOR_TERM_MAX_WORDS: usize = 6;
const SEPARATOR_TERM_MAX_CHARS: usize = 60;
const SEPARATOR_MIN_ITEMS: usize = 3;
const SEPARATOR_MAX_ITEMS: usize = 2000;

pub fn check_em_dash_overuse_dom(dom: &dyn Dom) -> Vec<RuleHit> {
    // The rendered text the count reads, then the separator dashes to leave out.
    hits(check_em_dash_overuse_less(Some(&text), list_separator_dashes(dom, &rendered)))
}

fn list_separator_dashes(dom: &dyn Dom, rendered: &str) -> usize {
    let mut groups: Vec<(Option<ElId>, usize)> = Vec::new();
    for li in dom.query_all(None, "li").unwrap_or_default().into_iter().take(SEPARATOR_MAX_ITEMS) {
        let r = dom.rect(li);
        if !(r.width >= 1.0 && r.height >= 1.0) {
            continue;
        }
        if !dom.query_all(Some(li), "li").unwrap_or_default().is_empty() {
            continue;
        }
        let text = collapsed_text_content(dom, li);
        let text = text.trim_start_matches(|c: char| !c.is_alphanumeric());
        let Some((term, rest)) = text.split_once('—') else { continue };
        let (term, rest) = (term.trim(), rest.trim());
        if term.is_empty()
            || term.chars().count() > SEPARATOR_TERM_MAX_CHARS
            || term.split_whitespace().count() > SEPARATOR_TERM_MAX_WORDS
            || term.contains(['.', '!', '?', '。', '！', '？'])
            || rest.is_empty()
        {
            continue;
        }
        let opens_description = rest.chars().next().is_some_and(|c| c.is_alphabetic() && !c.is_lowercase());
        if !opens_description && !term_is_own_element(dom, li, term) {
            continue;
        }
        if super::painted::unpainted_at_capture(dom, li, super::painted::OwnOpacity::Counts).is_some()
            || !{
                let term = term.to_lowercase();
                rendered.contains(&format!("{term} —")) || rendered.contains(&format!("{term}—"))
            }
        {
            continue;
        }
        let key = dom.parent(li).and_then(|list| dom.parent(list));
        match groups.iter_mut().find(|(k, _)| *k == key) {
            Some((_, n)) => *n += 1,
            None => groups.push((key, 1)),
        }
    }
    groups.iter().filter(|(_, n)| *n >= SEPARATOR_MIN_ITEMS).map(|(_, n)| n).sum()
}
```

`term_is_own_element` searches the item's descendants within 3 levels, at most
32 nodes, for a collapsed text equal to the term. The count is subtracted with
`saturating_sub`, so it never goes below zero.

Verified against: `crates/core/src/browser/text_collectors.rs::em_dash_skips_list_separators`
(a widget list and a docs index of one-item lists pass; the same lines as
paragraphs report; prose items whose dash falls after a clause report; text
that never reached the rendered text takes nothing off); the fixtures and
goldens `tests/fixtures/antipatterns/em-dash-list-separators.html` and
`tests/oracle/golden/detect-fixture-text-em-dash-list-separators-html.json`,
plus `em-dash-prose-list.html`; and the vector
`tests/oracle/vectors/calls/rules.checks/checkEmDashOveruse.jsonl`.

```rust
// crates/foundation/src/rules/text.rs:263-267, crates/foundation/src/css/measures.rs:395-397
pub const JUSTIFY_NARROW_CHARS_PER_LINE: f64 = 45.0;

pub fn chars_per_line(width_px: f64, font_size_px: f64) -> f64 {
    width_px / (font_size_px * 0.5)
}
```

```rust
// crates/foundation/src/constants.rs:205-208, crates/core/src/checks/text_rules.rs:532-549
pub const EM_DASH_FLOOR: usize = 8;
pub const EM_DASH_CHARS_PER_DASH: usize = 500;

pub fn check_em_dash_overuse_less(text: Option<&str>, separators: usize) -> Vec<Finding> {
    re!(WS_RE, format!("{}+", WS));
    let body: String = match text {
        Some(t) => WS_RE.replace_all(t, " ").into_owned(),
        None => String::new(),
    };
    let count = count_em_dashes(&body).saturating_sub(separators);
    if count < EM_DASH_FLOOR {
        return vec![];
    }
    if utf16_len(&body) > count * EM_DASH_CHARS_PER_DASH {
        return vec![];
    }
    vec![Finding::new(
        "em-dash-overuse",
        format!("{} em-dashes in body text", count),
    )]
}
```

Limits. `overused-font` needs a browser capture for the element count, the
boxed-text characters, the rendered faces, and the host name. A file read
proves declarations only. `tight-leading` and `justified-text` need rendered
line boxes. A single-line block has no leading to crowd and passes. A font
face that is not drawn is not a typographic decision.

Judge each finding in context. A `straggler` or `unbalanced-heading` finding is
advisory when the break is intended. Say which breaks are intended.

## Live-mode parameters

Every variant declares a coarse `scale` parameter and authors its type ramp
against `var(--p-scale, 1)`.

```json
{"id":"scale","kind":"range","min":0.85,"max":1.3,"step":0.05,"default":1,"label":"Scale"}
```

Add at most one pairing or weight parameter when it represents a real system
choice. Follow the parameter contract in [live.md](live.md).

## Report

Return, in order:

1. the typographic assessment, one answer per question with a file, selector,
   or computed value;
2. the mechanical scan result, with each finding judged in context;
3. the system you set (roles, contrast, measure, authoritative faces,
   constraints);
4. the changes you made;
5. the verification answers with rendered or source evidence;
6. the rerun scan result.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/typeset.md`.
