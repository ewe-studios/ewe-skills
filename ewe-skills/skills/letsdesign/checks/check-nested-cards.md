---
id: nested-cards
name: Nested cards
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/page_checks.rs
  adapters: crates/html/src/page.rs
  fixtures: tests/fixtures/antipatterns/nested-cards.html, tests/fixtures/antipatterns/nested-cards-composer.html, tests/fixtures/antipatterns/nested-cards-mockups.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: nested-cards

## 1. The law

A card that sits inside another card creates visual noise and depth. The
check reports an element that is card-like and whose ancestor, before any
page frame, is also card-like. Category: `slop`. Severity: `warning`.

The finding is advisory when the inner card belongs to a drawn product
mockup, because a mockup shows a picture of an interface, not cards on the
page.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | The element tag. |
| `style` | computed or declared | Borders, shadow, radius, and background. |
| `rect` | rectangle, px | The box size, in the browser only. |
| `parent chain` | elements | The ancestors up to the page frame. |
| `text length` | number | The trimmed text content length. |
| `class` | string | The class attribute. |

The browser reads a card from the computed box. The static engine reads it
from class names and declared styles. The two can disagree on pass cases.

## 3. Extraction

```mermaid
flowchart LR
  A[surface] --> B[card-like boxes and ancestor chain] --> C[inner card under a card-like ancestor] --> D[pass, fail, or advisory]
```

### 3.1 Live server

A server read cannot prove this check. Card-likeness needs the computed box
in the browser or the declared cascade in a parsed file. A server read that
only has HTTP bytes returns `unknown`.

### 3.2 Live browser

Read `getComputedStyle` and `getBoundingClientRect` for every element. The
browser law is `check_layout` in `crates/core/src/browser/page_checks.rs`.
A card-like box must be at least 50 px wide and 30 px tall, hold at least 10
characters of text, and show a border or a shadow. It must not be a label
box, a field box, an inline box, a media frame, or a control strip. Then the
walk looks for the nearest card-like ancestor that is not the page frame.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static law is
`is_card_like` in `crates/html/src/page.rs`. It reads class names
(`shadow-*`, `rounded-*`, `border`, `bg-*`) and declared styles. Limits: no
layout, so a rounded tint without a border or shadow passes in the browser
but may not in the file, and the reverse.

### 3.4 Mobile, Kotlin, or Swift file

The rule has no native analogue: native surfaces do not nest cards the way a
web page does. It is `not-applicable`. See `../guidance/mobile-extraction.md`
for the shared method.

## 4. Evaluation

The single authoritative rule is `is_card_like_dom`, the browser law. A box
is card-like when it casts a shadow or is rounded, and it paints an edge on
at least three sides or a fill that differs from the surface under it. A
shadow counts when a layer has alpha 0.05 or more and a nonzero offset, blur,
or spread. A box is rounded when any corner radius is above 0. A painted edge
is a border at least half a pixel wide in a drawing style and a visible
colour that, composited over the box's own fill, sits at least 8.0 from the
surface on some channel (a border below that paints no edge, and a border
counts as before where the surface cannot be read), or an outer shadow layer
that reaches at least a pixel past the box on that side. A fill differs when
its composited colour moves a channel more
than 3 from the surface under it, or when the surface cannot be read and the
fill is not transparent. "The surface under it" is defined in "The surface
under the box" below. A single edge is a divider, not a card. The inner
card must additionally show a border or a shadow (`shows_border_or_shadow`):
a rounded box that paints only a fill is not an inner card, though it can
still be the card-like ancestor.

The static engine has no layout, so its own `is_card_like` reads class names
and declared styles instead: a card has a shadow (`shadow-*` class, a
`box-shadow` declaration, or a declared `boxShadow`) or a four-sided border
(the `border` class or a declared border), and it is rounded (`rounded-*`
class, a declared radius above 0, or a `border-radius` declaration) or has a
background (`bg-*` class or a non-transparent background declaration). It
also skips a positioned box (`POSITIONED_CLASS_RE` matches a whole word
`absolute` or `fixed` in the class, or `POSITIONED_STYLE_RE` matches a
declared `position: absolute` or `fixed`, case-insensitive) and an overlay
box (`OVERLAY_CLASS_RE` matches a whole word `dropdown`, `popover`,
`tooltip`, `menu`, `modal`, or `dialog` in the class, case-insensitive).

| Gate | Browser value | Static value |
|---|---|---|
| Card-like (authoritative) | (casts a shadow OR any corner radius > 0) AND (painted edge on >= 3 sides OR fill differs from surface) | `is_card_like`: (shadow OR four-sided border) AND (rounded OR background) |
| Minimum box | width >= 50 px, height >= 30 px | none |
| Minimum text | 10 characters | 10 characters |
| Inner edge | border or shadow with alpha >= 0.05 | `shadow-*`, `border`, or box-shadow declaration |
| Skip | absolute or fixed position, popover or popup role, label box, field box, media frame, control strip, dialog card, page frame | positioned class or style, overlay class, dialog card, embedded-content frame |

The short law from the browser source:

```rust
if is_card_like_dom(dom, p) && !is_page_frame(dom, p) {
    // ...
    flagged.push(el);
    break;
}
```

Pass: no card has a card-like ancestor. Fail: at least one does. Advisory:
the inner card sits in a drawn mockup. `box_in_mockup_dom` sets the severity
to advisory in that case.

### The surface under the box

`painted_surface_under(dom, el)` reads the opaque colour a box paints its
fill and its borders onto. It starts at `el`'s parent and walks to the page
root:

1. Read `background-image`. A value that is not empty and is not `none`
   means the ancestor paints a picture or a gradient, so no single surface
   can be read and the function returns `None`.
2. Read `background-color`. A transparent colour is skipped. A colour with
   alpha 0.999 or more is the opaque base, and the walk stops. Any other
   colour is kept as a translucent layer.
3. When the walk ends with no opaque base, the canvas is the fallback.
   `canvas_is_light` reads the element's computed `color-scheme`: a scheme
   that does not hold `dark` uses the light canvas `CANVAS_BACKGROUND`
   (`rgb(255, 255, 255)`). A dark scheme returns `None`.
4. Composite the kept translucent layers from the bottom up
   (`layers.iter().rev()`) over the base with `composite_color_over`.

`composite_color_over(top, under)` is the source-over alpha composite. Each
channel is `top.channel * top.alpha + under.channel * (1 - top.alpha)`, and
the result is opaque.

`own_fill_over(dom, el, surface)` returns `surface` when `el`'s
`background-color` is transparent or does not parse. Otherwise it returns
that colour composited over `surface` with `composite_color_over`.

`edge_surface_under(dom, el)` returns the surface the box's borders are
judged against:

1. Read `surface = painted_surface_under(dom, el)`. Return `None` when that
   is `None`.
2. Collect up to 8 text holders in a bounded walk under `el` (at most 64
   visited nodes, document order). Skip a subtree other than `el` that
   paints nothing: `display: none`, `content-visibility: hidden`, or
   `opacity` at 0.01 or less. Keep a node whose direct text is not empty and
   whose own text paints (`visibility` is not `hidden` or `collapse`). When
   no holder is found, `el` itself is the holder.
3. For each holder, parse `color` as ink. When the colour does not parse,
   return `None`. Composite the ink over `surface` and read the contrast
   ratio. When the ratio is below 3.0, return `None`.
4. Return `surface`.

The contrast test is a sanity test on the surface, not a verdict on the box.
Text that does not read on the surface says the walk missed what paints
there, so no border is judged and each border counts as before.

`card_edge_sides` reads `edge_surface_under` once and passes it to
`border_side_shows` for all four sides. `border_side_shows` keeps the width,
style, and colour tests. When a surface is given, it composites the border
colour over `own_fill_over(dom, el, surface)` and requires the greatest
channel difference from the surface to be at least
`CARD_EDGE_MIN_CHANNEL_DELTA` = 8.0. A border below that paints no edge.
When the surface is `None`, a border that meets the width, style, and colour
tests counts as an edge. `shows_border_or_shadow` passes no surface, so an
inner card's border test stays a computed-style test.

### Portable algorithm

1. For each element, test card-likeness (`is_card_like_dom`). First exclude
   the element when its tag is in `SAFE_TAGS`, or when its tag is `input`,
   `select`, `textarea`, `img`, `video`, `canvas`, or `picture`. `SAFE_TAGS`,
   in order: `blockquote`, `nav`, `a`, `input`, `textarea`, `select`, `pre`,
   `code`, `span`, `th`, `td`, `tr`, `li`, `label`, `button`, `hr`, `html`,
   `head`, `body`, `script`, `style`, `link`, `meta`, `title`, `br`, `img`,
   `svg`, `path`, `circle`, `rect`, `line`, `polyline`, `polygon`, `g`,
   `defs`, `use`. The single
   rule: the box casts a shadow or is rounded (any corner radius above 0),
   and it paints an edge on at least three sides or a fill that differs from
   the surface under it. A shadow counts when a layer has alpha 0.05 or more
   and a nonzero offset, blur, or spread; a painted edge is a border at least
   0.5 px wide in a drawing style and a visible colour, tested against the
   surface under the box as described above, or an outer shadow layer
   reaching at least 1 px past the box. The border test reads
   `edge_surface_under` once. When that returns a surface, composite the
   border colour over `own_fill_over(dom, el, surface)` and require
   the greatest channel difference from the surface to be at least
   `CARD_EDGE_MIN_CHANNEL_DELTA` = 8.0; a border below that shows no edge.
   When `edge_surface_under` returns `None` (the surface cannot be read, or
   the box's text does not read on it at 3:1), a border that meets the
   width, style, and colour tests counts as an edge. `shows_border_or_shadow`
   passes no surface, so an inner card's border gate stays a computed-style
   test. A fill differs from the surface
   when the computed `background-image` is not empty and is not `none`. This
   branch returns true immediately, before any channel comparison. Otherwise,
   a fill differs when it moves a channel more than 3 from the surface under
   it, or when the surface cannot be read and the fill is not transparent.
   Then skip the element before the size and text gates when its computed
   `position` is `absolute` or `fixed`,
   or when its class matches `POPOVER_CLASS_RE` — a whole word `dropdown`,
   `popover`, `tooltip`, `menu`, `modal`, or `dialog`, case-insensitive,
   bounded by a non-letter-or-digit or the string edge — or when its `role`
   holds a popup token (`menu`, `listbox`, `tablist`, `radiogroup`, or
   `toolbar`). The inner card must also show a
   border or a shadow (`shows_border_or_shadow`), be at least 50 px wide and
   30 px tall, and hold at least 10 characters of text.
2. Skip a box that is a label (`is_single_line_label_box`: a pill, or a
   single line of text), a field (`is_field_box`: all children are form
   controls), an inline box (`display: inline` or `contents`), a media frame
   (`is_media_frame`), a control strip (`is_control_strip`), a figure box
   (`is_figure_box`), a media player (`is_media_player`), or an output block
   (`is_output_block`).
3. Walk the ancestors to the nearest card-like ancestor. Flag the element
   only when all of these hold: the element paints at capture
   (`painted_at_capture`); the ancestor is not the page frame
   (`is_page_frame`); the element does not run along three edges of the
   ancestor (`shares_card_edges`); it is not a tile in the ancestor's corner
   cut by a clipping box (`shares_card_corner` and `clips_between`); the
   ancestor is not a dialog card (`is_dialog_card`); and the element is not a
   control strip, a figure box, a media player, or an output block.
4. Report the findings per surface. The browser emits one finding per
   top-level flagged inner card — a flagged card that holds no other flagged
   card — with the fixed message `Card inside card` and no grouping or count.
   The static engine groups per outer panel: one finding per outer panel, the
   first inner card naming its tag and counting the rest.
5. Pass when no card has a card-like ancestor. Fail when one does. Set the
   finding to advisory when `box_in_mockup_dom` is true for the inner card:
   the box sits under an HTML `role="img"` outside any `svg`, or it sits in
   or is itself a framed demo by structure (a title bar with three dots, a
   preview caption, a scaled or tilted device frame, a measured phone frame,
   or a frame-sized frame box with a sample caption on it or beside it, each
   defined after this step). A mockup class or id is not read, because an
   `illustration` names a feature tile's picture as often as a mockup.

The structural detectors read a framed demo from shape, not from words or
class names:

- A title bar with three dots: the box's first child is a title bar. The bar
  spans at least 60 percent of the box width, starts within 24 px of the box
  top (up to 40 px when the box's own border and padding push it down), is 12
  to 72 px tall (8 px is the floor when it carries the dots), the box is at
  least twice the bar's height and at least 120 px wide, and another child
  sits under the bar. The bar leads with three dots side by side: each dot is
  5 to 16 px per side, within 1.5 px of square, rounded to at least half the
  shorter side minus 0.5 px, painted (a background alpha above 0.1, a
  background image, or a border), empty of text and children, and not a
  link, button, input, list item, or SVG. A dot also cannot carry a
  pagination part in its class list. The three dots sit on one row, in
  left-to-right order, and the last dot ends in the bar's left half. The
  bar's own class list must hold no pagination part either, or its leading
  row is slider pagination and not window chrome. `PAGINATION_PARTS` holds
  `bullet`, `bullets`, `indicator`, `indicators`, `pager`, and `pagination`.
  A code window with dots and a mostly monospace body is content, not a
  demo.
- A preview caption: at most three words, one of them `preview`
  (case-insensitive, punctuation removed), such as `Simulated preview` or
  `Preview`. It must sit inside a title bar on a box drawn as a frame (rounded,
  with a border or a shadow).
- A scaled or tilted device frame: a box at least 120 px wide and 80 px tall
  that is tilted out of the page plane by more than about one degree (the
  sine of the tilt above `TILT_MIN_SIN` = 0.02), or that is drawn as a frame
  and scaled uniformly between `FRAME_SCALE_MIN` = 0.3 and `FRAME_SCALE_MAX`
  = 0.85, an in-plane turn counting only when it is also scaled and is under
  one degree (sine under 0.01) or at least three degrees (sine at least
  `ROTATION_MIN_SIN` = 0.052).
- A measured phone frame: `is_phone_frame` is true. The box is 120 to 500 px
  wide, its height over width is 1.6 to 2.4, its corner radius is at least
  16 px, and it has a shadow, a border, or a painted face. It holds an
  `h:mm` status clock near its top. It is narrower than 90 percent of the
  page width, and it does not hold the page (`landmark_holds_the_page` is
  false). The predicate is defined in the advisory path below.
- A frame-sized frame box with a sample caption: `is_sized_frame_box` is
  true. The box is at least 120 px wide and 80 px tall, rounded, and has a
  border or a shadow. `has_sample_caption_on` finds a sample caption on the
  box, or `has_sample_caption_beside` finds one beside it.
  `has_sample_caption_on` collapses up to three single-child wrappers, needs
  at least two children, then searches the first and last child up to four
  levels and 40 nodes each. `has_sample_caption_beside` searches the
  previous sibling, the next sibling, and the first and last child of the
  parent. The parent is not `html`, `body`, or `main`. The walk up ends at a
  `figcaption`. The caption test is `is_sample_caption_node`, defined in the
  advisory path below.

`painted_at_capture` is true when none of these hold on the element or an
ancestor: `display: none` or `content-visibility: hidden`; a `visibility:
hidden` or `checkVisibility()` false on the element; a dialog switched off
with `inert`; an effective opacity at or near 0 (at or under
`TRANSPARENT_FLOOR` = 0.02, counting the element's own opacity); an
overflow-clipping ancestor that leaves no area on a clipped axis; a box
wholly outside the scrollable document (or outside the viewport for a fixed
layer); a visually hidden box (at most 1 px per axis with a `clip: rect()`
or `clip-path: inset()` that removes it); a box with no width or height and
no content past that edge; the fallback content of a `video`, `audio`,
`canvas`, or `iframe`; a face turned away under `backface-visibility:
hidden`; a one-shot animation that leaves opacity 0; or a `mask-image`
gradient all but clear where the box sits (alpha under `MASKED_OUT_ALPHA` =
0.2). A box that cannot be measured keeps the finding, the same as a painted
box.

The advisory path names these predicates. Each one is defined in
`crates/core/src/checks/text_context.rs`.

- `is_sample_caption(text)`: the raw text has at most 16 whitespace tokens.
  The label is the words up to the first sentence end (`.`, `!`, `?`, `:`,
  `;`, `。`, `：`), separator (`·`, `•`, `|`, `—`, `–`, `-`), or a comma once
  an illustrative word appears. The label holds 1 to 3 words. The caption is
  true when one word is `illustrative`; or the first word is `fictional` and
  the next words are a sample noun or `company`, then a sample noun or
  `only`; or the first word is in `SAMPLE_WORDS` (`sample`, `example`,
  `demo`, `mock`, `dummy`, `placeholder`), the second word is in
  `SAMPLE_NOUNS` (`data`, `figures`, `numbers`, `values`), and an optional
  third word is `only`.
- `is_sample_caption_node(n)`: a `p`, `span`, `div`, `small`, `em`, `i`,
  `strong`, `b`, or `figcaption`; no `role`; no element children; and a
  `direct_text` that `is_sample_caption` accepts. It is not inside, up to
  three ancestors, a `code`, `pre`, `kbd`, `samp`, `a`, `button`, `label`,
  or `summary`, a heading, or a control role. Its immediate parent must not
  hold text beside it.
- `has_sample_caption_on(panel)`: collapse up to three single-child
  wrappers, require at least two children, then search the first and last
  child, up to four levels and 40 nodes each, for an
  `is_sample_caption_node`.
- `is_phone_frame(c)`: a measured box with width 120 to 500 px, height over
  width 1.6 to 2.4, corner radius at least 16 px, and a shadow, a border, or
  a painted face (a fill at alpha 0.5 or more, or a background image). It
  holds an `h:mm` status clock whose top is within 50 px of the frame top and
  inside it across. The clock is the first or last child of a short row (at
  most 36 px tall, at least 70 percent of the frame width) that holds another
  child with no letters. The frame is narrower than 90 percent of the page
  width, and `landmark_holds_the_page` is false.
- `landmark_holds_the_page(c)`: true when the box holds an `h1`, when the
  walk visits more than 2000 nodes, or when the box's visible
  non-whitespace text count times 2 is at least the page's visible text
  count. Script, style, noscript, and template text is not counted.
- `SLIDE_PARTS`: `carousel`, `embla`, `flicking`, `glide`, `keen`, `slick`,
  `slide`, `slider`, `slides`, `splide`, `swiper`. A class or id token that
  holds one of these parts stops a box from reading as a demo frame.
- `PAGINATION_PARTS`: `bullet`, `bullets`, `indicator`, `indicators`,
  `pager`, `pagination`. A class or id token that holds one of these parts
  stops a box from reading as a title-bar dot or a dot trio.

`has_part` splits each whitespace token of the class or id string at `-`,
`_`, `:`, `/`, and `.`, and at a lower-to-upper case boundary, lowercases
each part, and matches when a part equals a set word.

## 5. Result JSON

```json
{
  "check": "nested-cards",
  "surface": "browser",
  "target": "src/Dashboard.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "nested-cards",
      "severity": "warning",
      "message": "Card inside card",
      "selector": ".inner",
      "file": "src/Dashboard.tsx",
      "line": 64,
      "snippet": "<div class=\"inner border rounded-xl\">",
      "values": { "innerTag": "div", "advisory": false },
      "advisory": false
    }
  ],
  "inputs": { "innerTag": "div" },
  "evidence": { "file": "src/Dashboard.tsx", "line": 64 },
  "notes": []
}
```

## 6. Examples

Should flag. A rounded bordered box inside a rounded bordered box.

```html
<div class="card" style="border:1px solid #e4e4e7; border-radius:16px">
  <div class="inner" style="border:1px solid #e4e4e7; border-radius:12px">Inner</div>
</div>
```

Should pass. A rounded tint without a border or shadow is a chat bubble, not
a second card.

```html
<div class="card" style="border:1px solid #e4e4e7; border-radius:16px">
  <div class="tint" style="background:#f4f4f5; border-radius:12px">Note</div>
</div>
```

Fixture: `tests/fixtures/antipatterns/nested-cards.html`. The golden file
`detect-fixture-text-nested-cards-html.json` reports 16 failures and 1
advisory.

Verified against: fixture `tests/fixtures/antipatterns/nested-cards.html`; golden `tests/oracle/golden/detect-fixture-text-nested-cards-html.json` (16 warning failures and one advisory finding, 17 in all). The mockups fixture golden reports 15 nested-cards findings.

## 7. Source fidelity

The Rust law is `check_layout` in `crates/core/src/browser/page_checks.rs`
and `is_card_like_dom` beside it. The static law is `check_nested_cards` and
`is_card_like` in `crates/html/src/page.rs`. The JavaScript original is
`checks.mjs#checkLayout`. The static engine has no layout, so the source says
it reports some pass cases. That difference is documented in the fixture
header, not as a `JS-PARITY` marker.

The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a `playwright` or `puppeteer` script that walks every element,
reads the computed border, shadow, radius, background, and rect, and applies
the card-likeness gate plus the ancestor walk. The script cannot prove a
mockup without the mockup detector.

A runnable browser probe that applies the portable algorithm:

```javascript
// nested-cards-probe.mjs — run: node nested-cards-probe.mjs <url>
// Needs playwright: npm i playwright.
import { chromium } from "playwright";

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const findings = await page.evaluate(() => {
  function cardLike(el) {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (r.width < 50 || r.height < 30) return false;
    if ((el.textContent || "").trim().length < 10) return false;
    const border = ["Top", "Right", "Bottom", "Left"].some((s) => {
      const w = parseFloat(cs[`border${s}Width`]) || 0;
      const st = cs[`border${s}Style`];
      return w > 0 && st !== "none" && st !== "hidden";
    });
    const shadow = cs.boxShadow && cs.boxShadow !== "none";
    if (!border && !shadow) return false;
    const radius = parseFloat(cs.borderRadius) || 0;
    const bg = cs.backgroundColor;
    const transparent = !bg || bg === "rgba(0, 0, 0, 0)" || bg === "transparent";
    return radius > 0 || !transparent;
  }
  const flagged = [];
  for (const el of document.querySelectorAll("body *")) {
    if (!cardLike(el)) continue;
    let p = el.parentElement;
    while (p && p !== document.body) {
      if (cardLike(p)) {
        flagged.push(el);
        break;
      }
      p = p.parentElement;
    }
  }
  return flagged.map((el) => `Card inside card (${el.tagName.toLowerCase()})`);
});
console.log(JSON.stringify({ check: "nested-cards", status: findings.length ? "fail" : "pass", findings }, null, 2));
await browser.close();
```

The probe cannot skip dialogs, page frames, control strips, media frames, or
mockups, so it over-reports those cases. It also does not apply the mockup
advisory path: `is_sample_caption`, `is_phone_frame`,
`landmark_holds_the_page`, and the `SLIDE_PARTS` and `PAGINATION_PARTS`
token sets are omitted.

## 9. Limits

- A rounded tint without a border or shadow is not an inner card. The single
  card-likeness rule is the browser `is_card_like_dom`: (casts a shadow OR
  is rounded) AND (painted edge on at least three sides OR a fill that
  differs from the surface). A fill-only rounded box can be the outer
  card-like ancestor but never the inner card.
- A box that frames embedded content is not an inner card.
- A dialog's panels are the dialog's content, not nested cards.
- An inner card in a drawn product mockup is advisory, not a failure, when
  `box_in_mockup_dom` sees an HTML `role="img"` ancestor outside any `svg`,
  or a framed demo by structure. A mockup class or id is not read.
- A title-bar dot or a dot trio with a class or id part in `PAGINATION_PARTS`
  (`bullet`, `bullets`, `indicator`, `indicators`, `pager`, `pagination`) is
  slider pagination, not window chrome, and does not make a mockup. A class
  or id part in `SLIDE_PARTS` stops a box from reading as a demo frame.
- The conditional helpers named in section 4 have exact definitions there and
  in section 10. `has_sample_caption_on` reads the first and last child of
  the panel; `is_phone_frame` needs a measured box; `landmark_holds_the_page`
  keeps a page-spanning landmark from reading as a window.
- The static engine cannot prove layout, so it reports some pass cases. The
  browser engine is the authority for the rendered page.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Browser adapter

```rust
// crates/core/src/browser/page_checks.rs:1265-1347
/// JS: checks.mjs#checkLayout() — `{ type, detail, el }`.
pub fn check_layout(dom: &dyn Dom) -> Vec<ElFinding> {
    let mut findings = Vec::new();
    let mut flagged: Vec<ElId> = Vec::new();

    for el in dom.query_all(None, "*").unwrap_or_default() {
        if !is_card_like_dom(dom, el) || flagged.contains(&el) {
            continue;
        }
        let cls = class_attr(dom, el);
        let pos = dom.style(el, "position");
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
        let mut parent = dom.parent(el);
        while let Some(p) = parent {
            if is_card_like_dom(dom, p) && !is_page_frame(dom, p) {
                if super::painted::painted_at_capture(dom, el)
                    && !shares_card_edges(dom, el, p)
                    && !(shares_card_corner(dom, el, p) && clips_between(dom, el, p))
                    && !is_control_strip(dom, el)
                    && !is_dialog_card(dom, p)
                    && !is_figure_box(dom, el, &rect)
                    && !is_media_player(dom, el, &rect)
                    && !is_output_block(dom, el, p)
                {
                    flagged.push(el);
                }
                break;
            }
            parent = dom.parent(p);
        }
    }

    for &el in &flagged {
        let is_ancestor = flagged
            .iter()
            .any(|&other| other != el && dom.contains(el, other));
        if !is_ancestor {
            let mut finding = BrowserFinding::new("nested-cards", "Card inside card");
            if super::decorative_text::box_in_mockup_dom(dom, el) {
                finding.severity = Some(crate::checks::rules::ADVISORY_SEVERITY.to_string());
            }
            findings.push(ElFinding { el: Some(el), finding });
        }
    }
    findings
}
```

```rust
// crates/core/src/browser/page_checks.rs:58-68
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
```

```rust
// crates/core/src/browser/page_checks.rs:1254-1263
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

`POPOVER_CLASS_RE` matches a class token `dropdown`, `popover`, `tooltip`,
`menu`, `modal`, or `dialog` (case-insensitive) bounded by a
non-letter-or-digit or the string edge, so a BEM name such as
`mega-nav__dropdown-level2` matches. `has_popup_role` reads the `role`
attribute's tokens.

`is_page_frame` (`page_checks.rs:1359-1374`) drops a box that starts at the
left edge, spans the viewport width and at least 75 percent of the document
height, and shows no edge of its own.

### Card-likeness law

The single authoritative rule, read from the computed box. It first excludes
`SAFE_TAGS` plus `input`, `select`, `textarea`, `img`, `video`, `canvas`, and
`picture`:

```rust
// crates/foundation/src/constants.rs:4-42
/// JS `SAFE_TAGS`.
pub const SAFE_TAGS: &[&str] = &[
    "blockquote",
    "nav",
    "a",
    "input",
    "textarea",
    "select",
    "pre",
    "code",
    "span",
    "th",
    "td",
    "tr",
    "li",
    "label",
    "button",
    "hr",
    "html",
    "head",
    "body",
    "script",
    "style",
    "link",
    "meta",
    "title",
    "br",
    "img",
    "svg",
    "path",
    "circle",
    "rect",
    "line",
    "polyline",
    "polygon",
    "g",
    "defs",
    "use",
];
```

```rust
// crates/core/src/browser/page_checks.rs:462-482
/// Whether `el` is drawn as a card, read from its computed box rather than
/// its class names. A card has an outline, a painted edge on at least three
/// sides (borders, or shadows that reach past the box there) or a fill that
/// differs from the surface under it, and it is rounded or casts a shadow. A
/// `border-t` section, a footer rule and a `border-b-[4px]` band paint one
/// edge, which is a divider, not a card.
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
```

```rust
// crates/core/src/browser/page_checks.rs:490-497
/// Whether `el` shows a border on any side (half a pixel wide or more, in a
/// style that draws and a colour that is not transparent) or casts a shadow.
/// A nested card needs one of the two: a rounded box that paints only a fill
/// is not counted as an inner card. The outer card still counts a fill.
fn shows_border_or_shadow(dom: &dyn Dom, el: ElId) -> bool {
    let layers = crate::checks::measures::parse_shadow_layers(&dom.style(el, "boxShadow"));
    let casts_shadow = layers.iter().any(|l| {
        l.alpha >= crate::checks::measures::FAINT_PAINT_ALPHA
            && (l.x != 0.0 || l.y != 0.0 || l.blur > 0.0 || l.spread != 0.0)
    });
    casts_shadow || ["Top", "Right", "Bottom", "Left"].iter().any(|side| border_side_shows(dom, el, side, None))
}
```

```rust
// crates/core/src/browser/page_checks.rs:580-658
/// Whether one side shows a painted border. `surface` is the painted surface
/// under the element, so a hairline that matches the ground it sits on does
/// not count; where the surface cannot be read the border counts as before.
fn border_side_shows(dom: &dyn Dom, el: ElId, side: &str, surface: Option<&Rgba>) -> bool {
    let width = parse_float(&dom.style(el, &format!("border{side}Width")));
    let style = dom.style(el, &format!("border{side}Style"));
    let color = dom.style(el, &format!("border{side}Color"));
    if !(width >= 0.5
        && style != "none"
        && style != "hidden"
        && crate::checks::measures::css_color_alpha(Some(&color))
            >= crate::checks::measures::FAINT_PAINT_ALPHA)
    {
        return false;
    }
    let (Some(surface), Some(edge)) = (surface, parse_any_color(Some(&color))) else {
        return true;
    };
    let under = super::element_checks::own_fill_over(dom, el, surface);
    let shown = composite_color_over(&edge, &under);
    math_max(
        math_max((shown.r - surface.r).abs(), (shown.g - surface.g).abs()),
        (shown.b - surface.b).abs(),
    ) >= CARD_EDGE_MIN_CHANNEL_DELTA
}

/// Any corner of a computed `border-radius` above zero.
fn has_corner_radius(value: &str) -> bool {
    value
        .split(|c: char| c.is_ascii_whitespace() || c == '/')
        .any(|part| parse_float(part) > 0.0)
}

/// How many sides of `el` show a painted edge: a border at least half a pixel
/// wide in a style that draws and a colour that is not transparent, or an
/// outer shadow layer that reaches at least a pixel past the box on that side
/// (a ring, `0 0 0 1px`, reaches all four).
fn card_edge_sides(
    dom: &dyn Dom,
    el: ElId,
    layers: &[crate::checks::measures::ShadowLayer],
) -> usize {
    let mut sides = [false; 4];
    let surface = edge_surface_under(dom, el);
    for (i, side) in ["Top", "Right", "Bottom", "Left"].iter().enumerate() {
        sides[i] = border_side_shows(dom, el, side, surface.as_ref());
    }
    for layer in layers {
        if layer.inset || layer.alpha < crate::checks::measures::FAINT_PAINT_ALPHA {
            continue;
        }
        for (i, reach) in layer.outer_reach().iter().enumerate() {
            if *reach >= 1.0 {
                sides[i] = true;
            }
        }
    }
    sides.iter().filter(|s| **s).count()
}

/// Whether `el` paints a fill a reader can tell from the surface it sits on:
/// an image or a gradient, or a colour that, composited over that surface,
/// moves a channel by more than 3. Where the surface cannot be read, any
/// colour that is not transparent counts. A non-empty, non-`none`
/// `background-image` returns true immediately, before the channel
/// comparison.
pub(crate) fn fill_differs_from_surface(dom: &dyn Dom, el: ElId) -> bool {
    // An image or a gradient paints a fill whatever its colour.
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

`FAINT_PAINT_ALPHA` is `0.05` and `CARD_EDGE_MIN_CHANNEL_DELTA` is `8.0`.
`outer_reach` is a shadow layer's reach past each box side in px;
`composite_color_over` and `own_fill_over` composite a colour over the surface
under it.

### Surface helpers

The surface a box's fill and borders are judged against, read once and
composited down to the canvas:

```rust
// crates/core/src/browser/element_checks.rs:4710-4746
/// The opaque colour a box is painted onto: the nearest ancestor background,
/// composited down through translucent fills, or the light canvas when
/// nothing above paints. `None` when that cannot be read: an ancestor paints
/// an image or a gradient, a colour does not parse, or the page asks for a
/// dark scheme with nothing painted.
pub(crate) fn painted_surface_under(dom: &dyn Dom, el: ElId) -> Option<Rgba> {
    let mut layers: Vec<Rgba> = Vec::new();
    let mut current = dom.parent(el);
    let mut base: Option<Rgba> = None;
    while let Some(p) = current {
        let image = dom.style(p, "backgroundImage");
        if !image.is_empty() && image != "none" {
            return None;
        }
        let raw = dom.style(p, "backgroundColor");
        if !measures::css_color_is_transparent(Some(&raw)) {
            let color = parse_any_color(Some(&raw))?;
            if color.alpha_or_one() >= 0.999 {
                base = Some(color);
                break;
            }
            layers.push(color);
        }
        current = dom.parent(p);
    }
    let mut surface = match base {
        Some(b) => b,
        None if super::quality::canvas_is_light(&dom.style(el, "colorScheme")) => {
            parse_any_color(Some(super::quality::CANVAS_BACKGROUND))?
        }
        None => return None,
    };
    for layer in layers.iter().rev() {
        surface = composite_color_over(layer, &surface);
    }
    Some(surface)
}
```

```rust
// crates/core/src/browser/element_checks.rs:4805-4816
/// `el`'s own background colour composited over `surface`, or `surface` when
/// it paints none (or none that parses).
pub(crate) fn own_fill_over(dom: &dyn Dom, el: ElId, surface: &Rgba) -> Rgba {
    let raw = dom.style(el, "backgroundColor");
    if measures::css_color_is_transparent(Some(&raw)) {
        return *surface;
    }
    match parse_any_color(Some(&raw)) {
        Some(fill) => composite_color_over(&fill, surface),
        None => *surface,
    }
}
```

```rust
// crates/core/src/browser/page_checks.rs:499-546
/// The surface under `el` its borders are judged against: the painted
/// ancestor fill ([`super::element_checks::painted_surface_under`]), when
/// the text the box holds reads on it at 3:1 or better (the box's own ink
/// and the first few elements with text of their own, found in a bounded
/// walk; the box's own ink alone when it holds none). Text that does not
/// read on the surface says the climb missed what paints there:
/// arbiproseller's feature cards hold white copy on a dark layer the climb
/// does not see, over a white `body`. Then no border is judged, and each
/// counts as before.
///
/// The inks are read against the surface under the box, not the box's own
/// fill or a nested one, so this is a sanity test on the surface, not a
/// contrast verdict: where the text sits on a fill of its own and fails
/// here, the border simply counts, the same as base behaviour.
fn edge_surface_under(dom: &dyn Dom, el: ElId) -> Option<Rgba> {
    const MAX_INKS: usize = 8;
    const MAX_VISITED: usize = 64;
    let surface = super::element_checks::painted_surface_under(dom, el)?;
    let mut holders: Vec<ElId> = Vec::new();
    let mut stack = vec![el];
    let mut visited = 0usize;
    while let Some(n) = stack.pop() {
        visited += 1;
        if visited > MAX_VISITED || holders.len() >= MAX_INKS {
            break;
        }
        // A subtree that paints nothing says nothing about the surface.
        if n != el && paints_no_subtree(dom, n) {
            continue;
        }
        if !js::trim(&direct_text(dom, n)).is_empty() && paints_own_text(dom, n) {
            holders.push(n);
        }
        // Children pushed in reverse so the walk reads in document order.
        stack.extend(dom.children(n).into_iter().rev());
    }
    if holders.is_empty() {
        holders.push(el);
    }
    for n in holders {
        let ink = parse_any_color(Some(&dom.style(n, "color")))?;
        let ink = composite_color_over(&ink, &surface);
        if crate::color::contrast_ratio(&ink, &surface) < 3.0 {
            return None;
        }
    }
    Some(surface)
}
```

```rust
// crates/core/src/browser/page_checks.rs:548-563
/// Whether nothing under `n` paints: `display: none`, `content-visibility:
/// hidden`, or an opacity at zero. Read off `n` alone; the walk that asks
/// starts under a box already gated as painted.
fn paints_no_subtree(dom: &dyn Dom, n: ElId) -> bool {
    dom.style(n, "display") == "none"
        || js::to_lower_case(&dom.style(n, "contentVisibility")) == "hidden"
        || parse_float(&dom.style(n, "opacity")) <= 0.01
}

/// Whether `n`'s own text paints: not `visibility: hidden` or `collapse`.
/// Visibility inherits but a child can turn it back on, so a hidden node's
/// subtree is still walked.
fn paints_own_text(dom: &dyn Dom, n: ElId) -> bool {
    let visibility = js::to_lower_case(&dom.style(n, "visibility"));
    visibility != "hidden" && visibility != "collapse"
}
```

```rust
// crates/core/src/browser/quality.rs:266-277
/// The colour a browser paints behind a page that sets no background of its
/// own, under the light colour scheme: a white box on an unpainted light page
/// draws no edge.
pub const CANVAS_BACKGROUND: &str = "rgb(255, 255, 255)";

/// Whether the canvas under an unpainted chain is the light one
/// [`CANVAS_BACKGROUND`] names. A page that asks for a dark scheme gets a dark
/// canvas from the browser, and any value that mentions `dark` may resolve
/// that way, so only a plainly light scheme lets the comparison run.
pub fn canvas_is_light(scheme: &str) -> bool {
    !js::to_lower_case(scheme).contains("dark")
}
```

The border test that reads the surface (`border_side_shows`, above) keeps its
width, style, and colour gates and adds the channel test. `card_edge_sides`
reads the surface once for all four sides. `shows_border_or_shadow` passes no
surface, so it keeps the computed-style border test.

### Predicates

The browser law's predicates, each in `page_checks.rs`:

- `is_card_like_dom` (462): the single authoritative rule, embedded in full
  above.
- `shows_border_or_shadow` (490): the inner-card gate, embedded in full above.
- `is_single_line_label_box` (663): a pill whose radius is at least half its
  height (minus 0.5 px), or a box with no element children whose one text
  line fits in at most three line-heights, or whose content, after its
  vertical padding and border, is at most 1.5 line-heights tall.
- `is_field_box` (736): the box has no direct text; every element child is a
  text field, a hidden input, a visually hidden box, or one row of buttons
  (at most one row, each label at most 20 characters and holding no heading);
  and at least one text field is present.
- `is_media_frame` (707): an `img`, `picture`, `video`, `canvas`, or `iframe`
  inside covers at least 60 percent of the box area.
- `is_control_strip` (902): its parent scrolls sideways, or its element
  children are three or more links, buttons, or `link`/`button`/`tab` roles,
  each at most 64 px tall and not card-like, sharing one horizontal band.
- `is_figure_box` (986): an `svg` or `canvas` inside covers at least 40
  percent of the box, the text outside it is a caption (at most 140
  characters), and no control sits outside the figure.
- `is_media_player` (1146): an `audio` or `video` with `controls`, or one
  covering at least 40 percent of the box, or a play or pause button beside a
  seek control or `progress`; every control is the player's own, and text
  outside the controls is caption-length.
- `is_output_block` (1031): one element holds at least 60 percent of the
  box's text, at least 90 percent of that text is monospace, and it is one
  run of text; and the box holds no control but its own chrome.
- `is_dialog_card` (1233): the outer card is a dialog (`<dialog>`,
  `role="dialog"` or `role="alertdialog"`, or `aria-modal="true"`), or the
  first card-like box inside one.
- `is_page_frame` (1359): the box starts at the left edge (left 1 px or
  less), spans the viewport width (width at least viewport width minus 1 px)
  and at least 75 percent of the document height, and shows no edge of its
  own (border, outline, shadow above alpha 0.05, or differing fill).
- `painted_at_capture` (`painted.rs`): the element paints something at
  capture.
- `box_in_mockup_dom` (`decorative_text.rs`): the inner card sits in a drawn
  product mockup; it sets the advisory severity. Defined in the mockup
  subsection below.

### Mockup

The advisory branch, made implementable:

```rust
// crates/core/src/browser/decorative_text.rs:102-115
/// Whether a box sits in a drawn product mockup: under an HTML `role="img"`
/// outside any `svg`, or in or itself a framed demo by its structure (three
/// title-bar dots, preview caption, or scaled or tilted device frame).
/// `nested-cards` reports an inner box here as advisory. A mockup class or id
/// is not read: an `illustration` names a feature tile's picture as often as
/// a mockup.
pub fn box_in_mockup_dom(dom: &dyn Dom, el: ElId) -> bool {
    under_html_picture(dom, el)
        || super::text_context::in_framed_demo_dom(dom, el)
        || super::text_context::is_demo_frame_dom(dom, el)
}
```

```rust
// crates/core/src/browser/decorative_text.rs:127-144
/// `el` or an ancestor is an HTML element marked `role="img"`, outside any
/// `svg`; a `figcaption` on the way up ends the walk.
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

The DOM wrappers and their shared law:

```rust
// crates/core/src/browser/text_context.rs:77-85
/// Whether the element's text sits in a framed HTML demo, by structure.
pub fn in_framed_demo_dom(dom: &dyn Dom, el: ElId) -> bool {
    text_context::in_framed_demo(&DomNode::new(dom, el))
}

/// Whether the element is itself a framed HTML demo, by structure.
pub fn is_demo_frame_dom(dom: &dyn Dom, el: ElId) -> bool {
    text_context::is_demo_frame(&DomNode::new(dom, el))
}
```

The shared law and the three structural detectors, in
`crates/core/src/checks/text_context.rs`:

```rust
// crates/core/src/checks/text_context.rs:353-362
/// A caption that says the box under it is a preview: at most three words,
/// one of them `preview` ("Simulated preview", "Live preview", "Preview").
pub fn is_preview_caption(text: &str) -> bool {
    let words: Vec<String> = text
        .split_whitespace()
        .map(|w| w.trim_matches(|c: char| !c.is_alphanumeric()).to_lowercase())
        .filter(|w| !w.is_empty())
        .collect();
    (1..=3).contains(&words.len()) && words.iter().any(|w| w == "preview")
}
```

```rust
// crates/core/src/checks/text_context.rs:171-186
/// The sine of a tilt that counts: about 1.15 degrees. outreign.io's demo
/// window is tilted 2 degrees, vestris.ai's 3.7.
pub const TILT_MIN_SIN: f64 = 0.02;
/// The largest scale that reads as a shrunken device frame. Tailwind's
/// `scale-90` and `scale-95` on a resting card are layout, not a picture;
/// coachcall.ai's demo cards sit at 0.7 and 0.75.
pub const FRAME_SCALE_MAX: f64 = 0.85;
/// The sine of an in-plane rotation that turns a scaled frame into a
/// picture of one: 3 degrees. suitemigration.com's hero deck turns its
/// `app-screen` cards 12 degrees at a scale of 0.78.
pub const ROTATION_MIN_SIN: f64 = 0.052;
/// Below this the box is mid-reveal or hidden, not a frame.
pub const FRAME_SCALE_MIN: f64 = 0.3;
/// The smallest rendered box, in px, that can be a demo frame.
pub const FRAME_MIN_WIDTH_PX: f64 = 120.0;
pub const FRAME_MIN_HEIGHT_PX: f64 = 80.0;
```

```rust
// crates/core/src/checks/text_context.rs:954-978
/// A device frame that is tilted in 3D, or drawn as a frame and scaled down.
fn is_transformed_frame(c: &impl ContextNode) -> bool {
    if c.transform_running() {
        return false;
    }
    // A known size has to be frame-sized. An unknown size (the static
    // adapter's, for a box without px dimensions) is no evidence, so a tilt
    // then also needs the box drawn as a frame, and a scale, which an
    // ordinary card takes too, does not count at all.
    let size = c.size();
    if size.is_some_and(|(w, h)| w < FRAME_MIN_WIDTH_PX || h < FRAME_MIN_HEIGHT_PX) {
        return false;
    }
    let t = read_transform(&c.style("transform"));
    if t.tilt_3d {
        return size.is_some() || is_frame_box(c);
    }
    // A frame turned in the page plane counts only when it is also scaled
    // down: a card fanned at full size (a polaroid testimonial stack) is
    // content. A turn of under 3 degrees reads the scale as before.
    let turn = turn_sin(c, &t).abs();
    let turned = turn >= ROTATION_MIN_SIN;
    let tilt_free = turn < 0.01 || turned;
    size.is_some() && tilt_free && frame_scale(c, &t).is_some() && is_frame_box(c)
}
```

```rust
// crates/core/src/checks/text_context.rs:980-987
/// The box's own uniform scale, from `transform` or the `scale` property,
/// when it is in the range a shrunken device frame takes.
fn frame_scale(c: &impl ContextNode, t: &TransformRead) -> Option<f64> {
    t.uniform_scale
        .filter(|s| (*s - 1.0).abs() > 0.001)
        .or_else(|| scale_property(&c.style("scale")))
        .filter(|s| (FRAME_SCALE_MIN..=FRAME_SCALE_MAX).contains(s))
}
```

```rust
// crates/core/src/checks/text_context.rs:989-1003
/// A wrapper that scales a frame drawn on a box under it: maritime.sh's
/// demo windows sit in a `scale: 0.85` wrapper with no border of its own,
/// ascenix.co's `.app` dashboard in a `pop__frame` at `matrix(0.5947, ...)`.
/// Asked only after the walk up has passed a frame-sized frame box.
fn is_scaled_wrapper(c: &impl ContextNode) -> bool {
    if c.transform_running() {
        return false;
    }
    let Some((w, h)) = c.size() else { return false };
    if w < FRAME_MIN_WIDTH_PX || h < FRAME_MIN_HEIGHT_PX {
        return false;
    }
    let t = read_transform(&c.style("transform"));
    !t.tilt_3d && turn_sin(c, &t).abs() < 0.01 && frame_scale(c, &t).is_some()
}
```

```rust
// crates/core/src/checks/text_context.rs:1005-1008
/// A frame-sized box drawn as a frame, its size known.
fn is_sized_frame_box(c: &impl ContextNode) -> bool {
    c.size().is_some_and(|(w, h)| w >= FRAME_MIN_WIDTH_PX && h >= FRAME_MIN_HEIGHT_PX) && is_frame_box(c)
}
```

```rust
// crates/core/src/checks/text_context.rs:545-554
const DOT_SKIP_TAGS: &[&str] = &["a", "button", "input", "li", "svg", "img"];
/// A title-bar dot's side, in px.
const DOT_MIN_PX: f64 = 5.0;
const DOT_MAX_PX: f64 = 16.0;
/// The shortest first child that reads as a title bar, in px, and the
/// shortest one that does when it carries a trio of dots.
const TITLE_BAR_MIN_PX: f64 = 12.0;
const TITLE_BAR_MIN_DOTS_PX: f64 = 8.0;
/// The tallest first child that still reads as a title bar, in px.
const TITLE_BAR_MAX_PX: f64 = 72.0;
```

```rust
// crates/core/src/checks/text_context.rs:556-577
fn is_dot(n: &impl ContextNode) -> bool {
    if DOT_SKIP_TAGS.contains(&n.tag().as_str())
        || !n.children().is_empty()
        || !n.text().trim().is_empty()
        || has_part(&n.class_list(), PAGINATION_PARTS)
    {
        return false;
    }
    let Some((w, h)) = n.size() else { return false };
    if !((DOT_MIN_PX..=DOT_MAX_PX).contains(&w) && (DOT_MIN_PX..=DOT_MAX_PX).contains(&h))
        || (w - h).abs() > 1.5
    {
        return false;
    }
    if radius_px(&n.style("borderRadius"), w.min(h)) < w.min(h) / 2.0 - 0.5 {
        return false;
    }
    let image = n.style("backgroundImage");
    colour_alpha(&n.style("backgroundColor")) > 0.1
        || (!image.is_empty() && image != "none")
        || has_border(n)
}
```

```rust
// crates/core/src/checks/text_context.rs:579-598
/// Exactly three dots lead this container's children, side by side.
fn leads_with_dot_trio<N: ContextNode>(container: &N) -> Option<[N; 3]> {
    let kids = container.children();
    if kids.len() < 3 || !kids[..3].iter().all(is_dot) || kids.get(3).is_some_and(is_dot) {
        return None;
    }
    if has_part(&container.class_list(), PAGINATION_PARTS) {
        return None;
    }
    let trio = [kids[0].clone(), kids[1].clone(), kids[2].clone()];
    let rects: Vec<_> = trio.iter().filter_map(|d| d.rect()).collect();
    if rects.len() == 3 {
        let same_row = rects.iter().all(|r| (r.1 - rects[0].1).abs() <= 1.5);
        let in_order = rects[0].0 < rects[1].0 && rects[1].0 < rects[2].0;
        if !same_row || !in_order {
            return None;
        }
    }
    Some(trio)
}
```

```rust
// crates/core/src/checks/text_context.rs:600-618
fn find_dot_trio<N: ContextNode>(bar: &N) -> Option<[N; 3]> {
    let mut level = vec![bar.clone()];
    let mut visited = 0usize;
    for _ in 0..3 {
        let mut next = Vec::new();
        for n in &level {
            visited += 1;
            if visited > 40 {
                return None;
            }
            if let Some(trio) = leads_with_dot_trio(n) {
                return Some(trio);
            }
            next.extend(n.children());
        }
        level = next;
    }
    None
}
```

```rust
// crates/core/src/checks/text_context.rs:620-645
fn bar_has_preview_caption<N: ContextNode>(bar: &N) -> bool {
    let mut level = vec![bar.clone()];
    let mut visited = 0usize;
    for _ in 0..4 {
        let mut next = Vec::new();
        for n in &level {
            visited += 1;
            if visited > 40 {
                return false;
            }
            let tag = n.tag();
            if matches!(tag.as_str(), "a" | "button" | "label" | "select" | "summary")
                || is_heading(n)
                || n.attr("role").is_some()
            {
                continue;
            }
            if is_preview_caption(&collapse(&n.direct_text())) {
                return true;
            }
            next.extend(n.children());
        }
        level = next;
    }
    false
}
```

```rust
// crates/core/src/checks/text_context.rs:647-656
/// A child laid over the box rather than in its flow, holding no text: an
/// `aria-hidden` or absolutely placed glow, sheen or backdrop.
/// cursorhelper.vercel.app's `.hero-window` opens with an `aria-hidden`
/// absolute glow, and its 45px dotted bar comes second. A child that carries
/// the traffic lights is the bar itself, `aria-hidden` or not.
fn is_textless_layer<N: ContextNode>(n: &N) -> bool {
    let laid_over = n.attr("aria-hidden").is_some_and(|v| v.trim().eq_ignore_ascii_case("true"))
        || matches!(n.style("position").trim(), "absolute" | "fixed");
    laid_over && n.text().trim().is_empty() && find_dot_trio(n).is_none()
}
```

```rust
// crates/core/src/checks/text_context.rs:658-663
/// How far below the box's top edge a title bar may start, in px: within
/// [`TITLE_BAR_TOP_PX`] of the edge, or at the box's own padding edge
/// (mymanagment.net's bar sits 25px down, under a 1px border and 24px of
/// padding) up to [`TITLE_BAR_TOP_MAX_PX`].
const TITLE_BAR_TOP_PX: f64 = 24.0;
const TITLE_BAR_TOP_MAX_PX: f64 = 40.0;
```

```rust
// crates/core/src/checks/text_context.rs:665-695
/// The box's first child when it reads as a title bar: it spans the box at
/// its top, and the box is at least twice its height. Text-less layers laid
/// over the box ([`is_textless_layer`]) are passed over to find it.
fn title_bar<N: ContextNode>(c: &N) -> Option<N> {
    let all = c.children();
    let lead = all.iter().take_while(|k| is_textless_layer(*k)).count();
    let kids = &all[lead..];
    let bar = kids.first()?.clone();
    if kids.len() < 2 {
        return None;
    }
    if let (Some(b), Some(w)) = (bar.rect(), c.rect()) {
        let spans = b.2 >= w.2 * 0.6;
        let inset = px(&c.style("borderTopWidth")).unwrap_or(0.0) + px(&c.style("paddingTop")).unwrap_or(0.0);
        let reach = TITLE_BAR_TOP_PX.max(inset + 2.0).min(TITLE_BAR_TOP_MAX_PX);
        let at_top = (b.1 - w.1).abs() <= reach;
        // A bar that carries traffic lights needs only to hold them: a phone
        // layout shrinks smartbi.ca's 21px bar to 11px around 8px dots. A
        // bar read by its caption needs room for a line of text.
        let floor = if b.3 < TITLE_BAR_MIN_PX && find_dot_trio(&bar).is_some() {
            TITLE_BAR_MIN_DOTS_PX
        } else {
            TITLE_BAR_MIN_PX
        };
        let is_bar = (floor..=TITLE_BAR_MAX_PX).contains(&b.3) && w.3 >= b.3 * 2.0;
        if !(spans && at_top && is_bar && w.2 >= FRAME_MIN_WIDTH_PX) {
            return None;
        }
    }
    Some(bar)
}
```

```rust
// crates/core/src/checks/text_context.rs:697-707
/// Three dots at the title bar's leading edge: `Some(true)` when the bar
/// carries them there, `Some(false)` when its dots sit elsewhere, `None`
/// when it has no dot trio.
fn bar_leads_with_traffic_lights<N: ContextNode>(bar: &N) -> Option<bool> {
    let trio = find_dot_trio(bar)?;
    // Traffic lights sit at the bar's leading edge.
    Some(match (trio[2].rect(), bar.rect()) {
        (Some(d), Some(b)) => d.0 + d.2 <= b.0 + b.2 * 0.5,
        _ => true,
    })
}
```

```rust
// crates/core/src/checks/text_context.rs:709-725
/// A box whose first child is a title bar carrying three dots at its left,
/// or a preview caption (then the box must be drawn as a frame).
fn is_demo_window<N: ContextNode>(c: &N) -> bool {
    let Some(bar) = title_bar(c) else { return false };
    if let Some(leads) = bar_leads_with_traffic_lights(&bar) {
        if leads && !holds_code_sample(c) {
            return true;
        }
        // Dots on a code window are no cue (r14-t7); a preview caption in
        // the bar still is.
        if leads {
            return is_frame_box(c) && bar_has_preview_caption(&bar);
        }
        return false;
    }
    is_frame_box(c) && bar_has_preview_caption(&bar)
}
```

```rust
// crates/core/src/checks/text_context.rs:727-745
/// A window drawn by its traffic lights alone: a title bar with three dots
/// at its leading edge. The one demo-window test a landmark is asked
/// ([`FRAME_SKIP_TAGS`]): glowcase.app draws its product tour on an
/// `<article>` with a 44px title bar and three dots, and a page's own
/// article, section or header does not open with a row of traffic lights.
/// The preview-caption form stays off landmarks, where a section's first
/// child is often a heading band. A landmark is held to the measured test:
/// its box, its bar and the dots all have rects, so the bar's size and
/// place and the dots' leading edge are read, not assumed.
fn is_traffic_light_window<N: ContextNode>(c: &N) -> bool {
    let Some(bar) = title_bar(c) else { return false };
    let measured = c.rect().is_some()
        && bar.rect().is_some()
        && find_dot_trio(&bar).is_some_and(|trio| trio.iter().all(|d| d.rect().is_some()));
    measured
        && bar_leads_with_traffic_lights(&bar) == Some(true)
        && !landmark_holds_the_page(c)
        && !holds_code_sample(c)
}
```

```rust
// crates/core/src/checks/text_context.rs:1010-1040
/// Whether an element's text sits inside a framed HTML demo, read from
/// structure alone: an ancestor that is a window with three title-bar dots,
/// a framed box under a preview caption, or a device frame that is scaled
/// (and maybe turned 3 degrees or more in the page plane) or tilted in 3D.
/// The scale may sit on a wrapper above the frame: once the walk has passed
/// a frame-sized frame box, an ancestor scaled into the frame range counts
/// without a border of its own.
///
/// A frame-sized frame box with no title bar, scale or tilt counts when a
/// sample caption says what it is (decision r8-t1-mockups-by-caption,
/// "narrow": "A panel with a sample or illustrative caption on it or beside
/// it is mock context"): [`is_sample_caption`] on the panel's first or last
/// child, or beside the panel or a wrapper up to four levels above it.
///
/// Kept at its own severity: the preview or sample caption itself (it speaks
/// to the visitor), text in a control (a link that goes somewhere, a `button`, a
/// `label`, a control role), text under a `figcaption`, and anything in a
/// carousel slide. Sentence-length copy is left to
/// [`crate::checks::decorative_text::classify_decorative_text`].
pub fn in_framed_demo<N: ContextNode>(el: &N) -> bool {
    let text = collapse(&el.text());
    if is_preview_caption(&text) {
        return false;
    }
    match framed_walk(el, false) {
        Some(Frame::Chrome) => true,
        // The caption that names the panel speaks to the visitor.
        Some(Frame::Captioned) => !is_sample_caption(&text),
        None => false,
    }
}
```

```rust
// crates/core/src/checks/text_context.rs:1115-1134
/// Whether the box itself is a framed HTML demo by the structure
/// [`in_framed_demo`] reads off an ancestor: a window with three title-bar
/// dots, a framed box under a preview caption, or a device frame scaled or
/// tilted in 3D, or a frame box under a wrapper scaled into the frame
/// range, or a frame box with a sample caption on it or beside it. `nested-cards` asks it of an inner card, which can be the
/// window itself (stroq.dev's editor window inside a card), as well as
/// asking [`in_framed_demo`] (decision r6-t3-nested-cards-mockups). A
/// landmark counts only as a window with traffic lights.
pub fn is_demo_frame<N: ContextNode>(el: &N) -> bool {
    if FRAME_SKIP_TAGS.contains(&el.tag().as_str()) {
        return !has_part(&el.class_list(), SLIDE_PARTS) && is_traffic_light_window(el);
    }
    !has_part(&el.class_list(), SLIDE_PARTS)
        && (is_transformed_frame(el)
            || is_demo_window(el)
            || is_phone_frame(el)
            // maritime.sh's window is the frame box; the scale sits on a
            // wrapper above it.
            || (is_sized_frame_box(el) && (has_sample_caption_on(el) || framed_walk(el, true).is_some())))
}
```

`framed_walk` (behind `in_framed_demo`) climbs from the element, stops at
`html`, `body`, or `main`, or at a `figcaption`, and stops on a control (an
`a` with an `href`, a `button`, `select`, `textarea`, `input`, `summary`, or
`label`, or a control role), on a carousel-slide class part, and past 24
levels. Past the element itself it recognises a transformed frame, a demo
window, a phone frame, a scaled wrapper above an already-passed frame box, or
a traffic-light window on a landmark; a frame-sized frame box then also
counts when a sample caption sits on or beside it (`Frame::Captioned`), the
r8-t1 path. `read_transform` reads the computed `matrix` or `matrix3d`, or
the declared functions, into `TransformRead`: `tilt_3d` is a `rotateX` or
`rotateY` by more than about one degree, `uniform_scale` one factor on both
axes, and `turn_sin` the sine of the in-plane turn from `transform` plus the
`rotate` property. `is_frame_box` is a box drawn as a frame: rounded corners,
and a border on all four sides (each over 0 px wide with colour alpha over
0.1) or a shadow. `is_phone_frame` is a phone-sized, phone-ratio box with
rounded corners, a border or a face of its own, and a status-bar clock near
its top, narrower than the page and not a page-holding landmark.
`holds_code_sample` is true when more than half the shown characters sit in a
`pre`, `code`, `kbd`, or `samp`, or in a monospace box. `landmark_holds_the_page`
keeps a page-spanning landmark from reading as a window. `FRAME_SKIP_TAGS`
are `section`, `article`, `header`, `footer`, and `nav`; `FRAME_STOP_TAGS`
are `html`, `body`, and `main`; `SLIDE_PARTS` and `PAGINATION_PARTS` are
class-token sets that stop a slide or a dot from counting. The static adapter
calls the static mirror `box_in_mockup`, the same reading over the parsed
tree.

### Mockup helper definitions

These are the exact definitions the advisory path names.

```rust
// crates/core/src/checks/text_context.rs:369-444
const SAMPLE_WORDS: &[&str] = &["sample", "example", "demo", "mock", "dummy", "placeholder"];
const SAMPLE_NOUNS: &[&str] = &["data", "figures", "numbers", "values"];
const SAMPLE_CAPTION_MAX_WORDS: usize = 16;
const SAMPLE_CAPTION_TAGS: &[&str] =
    &["p", "span", "div", "small", "em", "i", "strong", "b", "figcaption"];
const ILLUSTRATIVE_WORDS: &[&str] = &["illustrative", "fictional"];

pub fn is_sample_caption(text: &str) -> bool {
    let all: Vec<&str> = text.split_whitespace().collect();
    if all.len() > SAMPLE_CAPTION_MAX_WORDS {
        return false;
    }
    const ENDS: &[char] = &['.', '!', '?', ':', ';', '。', '：'];
    const COMMAS: &[char] = &[',', '，'];
    const SEPARATORS: &[&str] = &["·", "•", "|", "—", "–", "-"];
    let mut words: Vec<String> = Vec::new();
    for raw in all {
        if SEPARATORS.contains(&raw) {
            break;
        }
        let word = raw.trim_matches(|c: char| !c.is_alphanumeric()).to_lowercase();
        if !word.is_empty() {
            words.push(word);
        }
        if raw.ends_with(ENDS)
            || (raw.ends_with(COMMAS) && words.iter().any(|w| ILLUSTRATIVE_WORDS.contains(&w.as_str())))
        {
            break;
        }
    }
    if !(1..=3).contains(&words.len()) {
        return false;
    }
    if words.iter().any(|w| w == "illustrative") {
        return true;
    }
    // `fictional` alone, or said of data or a company.
    if words[0] == "fictional" {
        return words.get(1).is_none_or(|w| SAMPLE_NOUNS.contains(&w.as_str()) || w == "company")
            && words.get(2).is_none_or(|w| SAMPLE_NOUNS.contains(&w.as_str()) || w == "only");
    }
    words.len() >= 2
        && SAMPLE_WORDS.contains(&words[0].as_str())
        && SAMPLE_NOUNS.contains(&words[1].as_str())
        && words.get(2).is_none_or(|w| w == "only")
}
```

```rust
// crates/core/src/checks/text_context.rs:450-519
fn is_sample_caption_node<N: ContextNode>(n: &N) -> bool {
    if !SAMPLE_CAPTION_TAGS.contains(&n.tag().as_str())
        || n.attr("role").is_some()
        || !n.children().is_empty()
        || !is_sample_caption(&collapse(&n.direct_text()))
    {
        return false;
    }
    let mut up = n.parent();
    for depth in 0..3 {
        let Some(p) = up else { break };
        let tag = p.tag();
        if matches!(tag.as_str(), "code" | "pre" | "kbd" | "samp" | "a" | "button" | "label" | "summary")
            || is_heading(&p)
            || p.attr("role").is_some_and(|r| DEMO_CONTROL_ROLES.contains(&r.trim().to_lowercase().as_str()))
            || (depth == 0 && !collapse(&p.direct_text()).is_empty())
        {
            return false;
        }
        up = p.parent();
    }
    true
}

fn has_sample_caption_on<N: ContextNode>(panel: &N) -> bool {
    // A panel that holds one wrapper has its header and footer inside it.
    let mut kids = panel.children();
    for _ in 0..3 {
        if kids.len() != 1 {
            break;
        }
        kids = kids[0].children();
    }
    if kids.len() < 2 {
        return false;
    }
    [kids[0].clone(), kids[kids.len() - 1].clone()].into_iter().any(|edge| {
        let mut level = vec![edge];
        let mut visited = 0usize;
        for _ in 0..4 {
            let mut next = Vec::new();
            for n in &level {
                visited += 1;
                if visited > 40 {
                    return false;
                }
                if is_sample_caption_node(n) {
                    return true;
                }
                next.extend(n.children());
            }
            level = next;
        }
        false
    })
}

fn has_sample_caption_beside<N: ContextNode>(c: &N) -> bool {
    let Some(parent) = c.parent() else { return false };
    if FRAME_STOP_TAGS.contains(&parent.tag().as_str()) {
        return false;
    }
    let (prev, next, all) = siblings(c);
    [prev, next, all.first().cloned(), all.last().cloned()]
        .into_iter()
        .flatten()
        .any(|s| s.key() != c.key() && is_sample_caption_node(&s))
}
```

```rust
// crates/core/src/checks/text_context.rs:525-541
const SLIDE_PARTS: &[&str] = &[
    "carousel", "embla", "flicking", "glide", "keen", "slick", "slide", "slider", "slides",
    "splide", "swiper",
];
const PAGINATION_PARTS: &[&str] =
    &["bullet", "bullets", "indicator", "indicators", "pager", "pagination"];

fn has_part(class_or_id: &str, set: &[&str]) -> bool {
    class_or_id
        .split_whitespace()
        .any(|token| token_parts(token).iter().any(|p| set.contains(&p.as_str())))
}
```

```rust
// crates/core/src/checks/decorative_text.rs:466-486
pub fn token_parts(token: &str) -> Vec<String> {
    let mut parts = Vec::new();
    let mut cur = String::new();
    let mut prev_lower = false;
    for c in token.chars() {
        if matches!(c, '-' | '_' | ':' | '/' | '.') {
            if !cur.is_empty() {
                parts.push(std::mem::take(&mut cur));
            }
            prev_lower = false;
            continue;
        }
        if c.is_uppercase() && prev_lower && !cur.is_empty() {
            parts.push(std::mem::take(&mut cur));
        }
        prev_lower = c.is_lowercase();
        cur.extend(c.to_lowercase());
    }
    if !cur.is_empty() {
        parts.push(cur);
    }
    parts
}
```

```rust
// crates/core/src/checks/text_context.rs:792-818
fn landmark_holds_the_page<N: ContextNode>(c: &N) -> bool {
    const MAX_VISITED: usize = 2000;
    let mut stack = c.children();
    let mut visited = 0usize;
    while let Some(n) = stack.pop() {
        visited += 1;
        if visited > MAX_VISITED {
            // Too large to be a drawing.
            return true;
        }
        if n.tag() == "h1" {
            return true;
        }
        stack.extend(n.children());
    }
    let mut root = c.clone();
    while let Some(p) = root.parent() {
        root = p;
    }
    let own = rendered_text_chars(c, usize::MAX);
    let page = rendered_text_chars(&root, own.saturating_mul(2).saturating_add(1));
    page > 0 && own * 2 >= page
}
```

```rust
// crates/core/src/checks/text_context.rs:820-952
const PHONE_MIN_WIDTH_PX: f64 = 120.0;
const PHONE_MAX_WIDTH_PX: f64 = 500.0;
const PHONE_MIN_ASPECT: f64 = 1.6;
const PHONE_MAX_ASPECT: f64 = 2.4;
const PHONE_MIN_RADIUS_PX: f64 = 16.0;
const PHONE_CLOCK_TOP_PX: f64 = 50.0;
const PHONE_MAX_PAGE_SHARE: f64 = 0.9;

static CLOCK_RE: Lazy<Regex> = Lazy::new(|| Regex::new(r"^(?:[01]?\d|2[0-3]):[0-5]\d$").unwrap());

fn is_phone_frame<N: ContextNode>(c: &N) -> bool {
    let Some(r) = c.rect() else { return false };
    let (w, h) = (r.2, r.3);
    if !(PHONE_MIN_WIDTH_PX..=PHONE_MAX_WIDTH_PX).contains(&w)
        || !(PHONE_MIN_ASPECT..=PHONE_MAX_ASPECT).contains(&(h / w))
        || radius_px(&c.style("borderRadius"), w) < PHONE_MIN_RADIUS_PX
        || !(has_shadow(c) || has_border(c) || paints_a_face(c))
    {
        return false;
    }
    if !holds_status_clock(c, r) {
        return false;
    }
    let mut root = c.clone();
    for _ in 0..256 {
        let Some(p) = root.parent() else { break };
        root = p;
    }
    let page_width = root.rect().map_or(0.0, |p| p.2);
    if !(page_width > 0.0 && w < page_width * PHONE_MAX_PAGE_SHARE) {
        return false;
    }
    !landmark_holds_the_page(c)
}

fn paints_a_face(c: &impl ContextNode) -> bool {
    let image = c.style("backgroundImage");
    colour_alpha(&c.style("backgroundColor")) >= 0.5 || (!image.is_empty() && image != "none")
}

fn holds_status_clock<N: ContextNode>(c: &N, frame: (f64, f64, f64, f64)) -> bool {
    let mut level = c.children();
    let mut visited = 0usize;
    for _ in 0..6 {
        let mut next = Vec::new();
        for n in &level {
            visited += 1;
            if visited > 80 {
                return false;
            }
            let Some(b) = n.rect() else { continue };
            if b.1 > frame.1 + PHONE_CLOCK_TOP_PX {
                continue;
            }
            let kids = n.children();
            if kids.is_empty() {
                let in_band = b.1 >= frame.1 - 1.0 && b.0 >= frame.0 - 1.0 && b.0 + b.2 <= frame.0 + frame.2 + 1.0;
                if in_band && CLOCK_RE.is_match(n.direct_text().trim()) && in_status_bar(n, frame) {
                    return true;
                }
            }
            next.extend(kids);
        }
        level = next;
    }
    false
}

const STATUS_BAR_MAX_PX: f64 = 36.0;
const STATUS_BAR_MIN_SHARE: f64 = 0.7;

fn in_status_bar<N: ContextNode>(clock: &N, frame: (f64, f64, f64, f64)) -> bool {
    let Some(row) = clock.parent() else { return false };
    let Some(r) = row.rect() else { return false };
    if r.3 > STATUS_BAR_MAX_PX || r.2 < frame.2 * STATUS_BAR_MIN_SHARE {
        return false;
    }
    let kids = row.children();
    let edge = kids.first().is_some_and(|k| k.key() == clock.key())
        || kids.last().is_some_and(|k| k.key() == clock.key());
    edge && kids
        .iter()
        .any(|k| k.key() != clock.key() && !k.text().chars().any(char::is_alphabetic))
}
```

```rust
// crates/core/src/checks/text_context.rs:934-952
const SOURCE_TEXT_TAGS: &[&str] = &["script", "style", "noscript", "template"];

fn rendered_text_chars<N: ContextNode>(n: &N, cap: usize) -> usize {
    let mut count = 0usize;
    let mut stack = vec![n.clone()];
    while let Some(e) = stack.pop() {
        if count > cap {
            break;
        }
        if SOURCE_TEXT_TAGS.contains(&e.tag().as_str()) {
            continue;
        }
        count += e.direct_text().chars().filter(|ch| !ch.is_whitespace()).count();
        stack.extend(e.children());
    }
    count
}
```

The edge, corner, and clip predicates:

```rust
// crates/core/src/browser/page_checks.rs:811-892
/// Whether `inner` runs along at least three edges of `outer`'s padding box.
fn shares_card_edges(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let b = dom.rect(outer);
    if a.width <= 0.0 || b.width <= 0.0 {
        return false;
    }
    let border = |side: &str| {
        let v = parse_float(&dom.style(outer, &format!("border{side}Width")));
        if v.is_finite() {
            v
        } else {
            0.0
        }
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
    .count()
        >= 3
}

/// Whether `inner` runs along two adjacent edges of `outer`'s padding box.
fn shares_card_corner(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let b = dom.rect(outer);
    if a.width <= 0.0 || b.width <= 0.0 {
        return false;
    }
    let border = |side: &str| {
        let v = parse_float(&dom.style(outer, &format!("border{side}Width")));
        if v.is_finite() {
            v
        } else {
            0.0
        }
    };
    let near = |x: f64, y: f64| (x - y).abs() <= 1.5;
    let top = near(a.top, b.top + border("Top"));
    let right = near(a.right, b.right - border("Right"));
    let bottom = near(a.bottom, b.bottom - border("Bottom"));
    let left = near(a.left, b.left + border("Left"));
    (top || bottom) && (left || right)
}

/// Whether `outer`, or a box between it and `inner`, clips its overflow and
/// `inner` spans that box's full width or height.
fn clips_between(dom: &dyn Dom, inner: ElId, outer: ElId) -> bool {
    let a = dom.rect(inner);
    let mut cur = dom.parent(inner);
    while let Some(c) = cur {
        let clips = ["overflow", "overflowX", "overflowY"]
            .iter()
            .any(|k| matches!(dom.style(c, k).split_ascii_whitespace().next().unwrap_or(""), "hidden" | "clip" | "auto" | "scroll"));
        let r = dom.rect(c);
        let spans_width = (a.width - r.width).abs() <= 1.5 && r.height - a.height > 1.5;
        let spans_height = (a.height - r.height).abs() <= 1.5 && r.width - a.width > 1.5;
        if clips && (spans_width || spans_height) {
            return true;
        }
        if c == outer {
            break;
        }
        cur = dom.parent(c);
    }
    false
}
```

### Static HTML adapter

```rust
// crates/html/src/page.rs:436-504
pub fn check_page_layout(doc: &StaticDocument) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let all = doc.query_selector_all("*");
    let mut flagged: Vec<StaticElement<'_>> = Vec::new();
    let mut outers: Vec<StaticElement<'_>> = Vec::new();
    for el in &all {
        if !is_card_like(el) {
            continue;
        }
        if flagged.contains(el) {
            continue;
        }
        let tag = el.tag_lower();
        let cls = el.get_attribute("class").unwrap_or("");
        let raw_style = el.get_attribute("style").unwrap_or("");
        if tag == "pre" || tag == "code" {
            continue;
        }
        if POSITIONED_CLASS_RE.is_match(cls) || POSITIONED_STYLE_RE.is_match(raw_style) {
            continue;
        }
        if utf16_len(js::trim(&el.text_content())) < 10 {
            continue;
        }
        if OVERLAY_CLASS_RE.is_match(cls) {
            continue;
        }
        let mut parent = el.parent_element();
        while let Some(p) = parent {
            if is_card_like(&p) {
                if !is_dialog_card(&p) && !frames_embedded_content(el, &p) {
                    flagged.push(*el);
                    outers.push(p);
                }
                break;
            }
            parent = p.parent_element();
        }
    }
    let mut panels: Vec<(StaticElement<'_>, Option<String>, String, usize)> = Vec::new();
    for (el, outer) in flagged.iter().zip(&outers) {
        let is_ancestor_of_flagged = flagged
            .iter()
            .any(|other| other != el && el.contains(other));
        if !is_ancestor_of_flagged {
            let severity = crate::decorative_text::box_in_mockup(el)
                .then(|| impeccable_core::checks::rules::ADVISORY_SEVERITY.to_string());
            match panels.iter_mut().find(|(o, s, _, _)| o == outer && *s == severity) {
                Some(panel) => panel.3 += 1,
                None => panels.push((*outer, severity, el.tag_lower(), 0)),
            }
        }
    }
    for (_, severity, tag, more) in panels {
        let mut hit = RuleHit::new(
            "nested-cards",
            impeccable_core::checks::rules::with_more_count(&format!("Card inside card ({tag})"), more),
        );
        hit.severity = severity;
        findings.push(hit);
    }
    findings
}
```

```rust
// crates/html/src/page.rs:178-190
static POSITIONED_CLASS_RE: Lazy<Regex> =
    Lazy::new(|| Regex::new(r"(?-u:\b)(?:absolute|fixed)(?-u:\b)").expect("POSITIONED_CLASS_RE"));
static POSITIONED_STYLE_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"(?i)position{ws}*:{ws}*(?:absolute|fixed)",
        ws = js::WS
    ))
    .expect("POSITIONED_STYLE_RE")
});
static OVERLAY_CLASS_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(r"(?i)(?-u:\b)(?:dropdown|popover|tooltip|menu|modal|dialog)(?-u:\b)")
        .expect("OVERLAY_CLASS_RE")
});
```

`is_card_like` (`page.rs:212`) reads class names (`shadow-*`, `rounded-*`,
`border`, `bg-*`) and declared styles: a card has a shadow (`shadow-*` class,
a `box-shadow` declaration, or a declared `boxShadow`) or a four-sided border
(the `border` class or a declared border), and it is rounded (`rounded-*`
class, a declared radius above 0, or a `border-radius` declaration) or has a
background (`bg-*` class or a non-transparent background declaration).
`frames_embedded_content` (`page.rs:276`) drops a box that frames a media
player, a figure, or a monospace output block as its main child;
`is_dialog_card` (`page.rs:418`) drops the dialog itself and the first
card-like box inside one, the same reading as the browser.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/page_checks.rs`,
`crates/html/src/page.rs`, `crates/core/src/browser/decorative_text.rs`.
