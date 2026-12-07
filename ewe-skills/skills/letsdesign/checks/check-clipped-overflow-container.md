---
id: clipped-overflow-container
name: Positioned child clipped by overflow container
category: quality
severity: advisory
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/element_checks.rs
  adapters: crates/html/src/engine.rs, crates/html/src/adapters.rs, crates/core/src/browser/hidden_mockup.rs
  fixtures: tests/fixtures/antipatterns/clipped-overflow-container.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: clipped-overflow-container

## 1. The law

A clipping container that wraps a positioned popover layer cuts off the
tooltips, menus, and popovers that need to escape. The check reports a
container with `overflow: hidden` or `clip` whose absolutely or fixed
positioned child escapes the clip. Category: `quality`. Severity: `advisory`.

Let the overflow be visible, or move the positioned layer out of the clip.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `overflowX`, `overflowY`, `overflow` | string | The computed overflow values. |
| `position` | string | The child's `absolute` or `fixed` position. |
| `child rect` | rectangle, px | The child border box, in the browser. |
| `inset style` | string | The child's inset declarations. |
| `role` and `popover` | string | The child's popover layer marker. |
| `ident` | string | The class and id of the container and child. |

## 3. Extraction

```mermaid
flowchart LR
  A[browser or html] --> B[overflow, child position, popover marker, escape] --> C[trapped popover layer gate] --> D[advisory or pass]
```

### 3.1 Live server

A server read cannot prove this check: it needs the computed overflow and the
positioned child. A server read that only has HTTP bytes returns `unknown`.

### 3.2 Live browser

Read `overflowX`, `overflowY`, `overflow`, `position`, and the rects from
`getComputedStyle` and `getBoundingClientRect`. The browser law is
`check_clipped_overflow` in `crates/core/src/browser/element_checks.rs`.
`positioned_child_escapes_clip` measures the child against the container
rect with a 2 px threshold. When the rects are unreadable,
`positioned_style_implies_escape_axis` reads the child's inset declarations.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static engine runs
`clipped-overflow-container` on every element and calls
`check_element_clipped_overflow` in `crates/html/src/adapters.rs`. It has no
layout, so `positionedChildEscapesClip` is null and the check reads only the
inset declarations. Limits: no layout, no media evaluation.

### 3.4 Mobile, Kotlin, or Swift file

The rule has no native analogue: native overflow clipping and popover layers
follow different platform rules. It is `not-applicable`. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `check_clipped_overflow` in the browser and
`check_element_clipped_overflow` in the static engine.

| Gate | Condition |
|---|---|
| Clipping container | overflow is `hidden` or `clip`, not `auto` or `scroll` |
| Owns a finding | scanned element, not a carousel or scroller viewport, not the page shell |
| Child position | `absolute` or `fixed` |
| Popover layer | `[popover]`, `dialog[open]`, or a dialog, listbox, menu, menubar, or tooltip role |
| Not decorative | not `aria-hidden`, `role="none"`, an image, or a decorative ident |
| Escapes | child rect crosses the clip by 2 px, or the inset style implies escape |

The short law from the browser source:

```rust
if pos != "absolute" && pos != "fixed" { continue; }
if !positioned_child_is_popover_layer(dom, child) { continue; }
```

The popover layer selector is `POPOVER_LAYER_SELECTOR` in
`crates/foundation/src/rules/text.rs`. Pass: no container traps a popover
layer. Advisory: one does. There is no hard failure.

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10. The static surface has no rects, so step 8
uses the inset fallback only.

1. Read `overflowX`, `overflowY`, and `overflow`. An axis clips when its
   value is `hidden` or `clip`. The container scrolls when any value is
   `auto` or `scroll`. Stop with a pass when no axis clips or when the
   container scrolls on any axis.
2. Stop with a pass when the container generates no box: `display` is
   `contents` or `none`, or its rect has zero width or height.
3. Stop with a pass when the container may not own a finding:
   - it is `html` or `body` (static), or
   - its ident (class plus id) names an intentional viewport word or pair:
     carousel, comparison, compare, fisheye, flickity, marquee, owl, preview,
     reel, rolling, scroller, slick, slider, slideshow, splide, split, swiper,
     tempwrap, ticker, viewport, or a `demo-area` / `demo-stage` /
     `demo-viewport` pair; or its `aria-roledescription` names `carousel` or
     `slider` only; or a direct child's ident names one (the track, not the
     window) — see Defined terms, or
   - it is the page shell (browser: the box spans the viewport width and the
     page height; the exact test is `clipping_container_is_page_shell` in
     Defined terms).
4. Walk each descendant child of the container. Skip it when `position` is
   not `absolute` and not `fixed`.
5. Skip the child when it is not a popover layer: neither the child nor any
   of its descendants matches
   `[popover],dialog[open],[role="dialog"],[role="listbox"],[role="menu"],[role="menubar"],[role="tooltip"]`.
   A `:modal` child is excluded in the browser.
6. Skip the child when it is decorative: an `aria-hidden` ancestor, a role of
   `none` or `presentation`, a tag of `img`, `svg`, `canvas`, or `video`, or
   a decorative ident word (art, bg, background, badge, blob, crop, decor,
   dot, glow, grain, image, mask, ornament, overlay, photo, scrim, shadow,
   shine, texture, and the like) with no substantive content (see Defined
   terms).
7. Skip the child when its ident (class plus id) names a viewport word or
   pair (the list of step 3).
8. Decide whether the child escapes the clip:
   - Browser with readable rects: the child crosses the parent rect by more
     than 2 px on a clipped axis. Formulas: on x, `child.left < parent.left -
     2` or `child.right > parent.right + 2`; on y, `child.top < parent.top -
     2` or `child.bottom > parent.bottom + 2`.
   - Static, or rects unreadable: read the `inset style`. Escape is implied
     when an inset property on a clipped axis holds a negative offset or a
     full `100%` offset. The 11 properties and their axes: `top` (y),
     `right` (x), `bottom` (y), `left` (x), and `inset`, `insetBlock`,
     `insetInline`, `insetBlockStart`, `insetBlockEnd`, `insetInlineStart`,
     `insetInlineEnd` (both axes). A shorthand counts for both axes.
9. Defer the finding when a nearer clipping container between the child and
   the container traps the same child (the nearer clip cuts first).
10. Browser extras that defer: a scroller between that owns the child, an
    unpainted child, an unpainted container, or a fixed child the container
    cannot clip (see Defined terms).

Tie-break: the first trapped child in document order reports. One finding per
container. Severity is advisory; there is no hard failure.

### Defined terms

- **Substantive content** (for `positioned_child_is_decorative`): the child
  has substantive content when its text content, with whitespace runs
  collapsed to one space and trimmed, is not empty; or when the child
  (browser) or a descendant of the child (static and browser) matches
  `POSITIONED_CHILD_INTERACTIVE_SELECTOR` (`a[href]`, `button`, `input`,
  `select`, `summary`, `textarea`, `[tabindex]:not([tabindex="-1"])`,
  `[role="button"]`, `[role="dialog"]`, `[role="link"]`, `[role="listbox"]`,
  `[role="menu"]`, `[role="menuitem"]`, `[role="option"]`, `[role="tooltip"]`).
  A decorative ident word only marks the child decorative when it has no
  substantive content.
- **A `VIEWPORT_IDENT_PAIRS` pair**: `ident_words` turns the class plus id
  into an ordered token list: every run of letters and digits, lowercased,
  plus the camelCase pieces of each run (`hotStuffScroller` holds
  `scroller`). A pair such as `("demo", "area")` matches two adjacent tokens
  in that order, so `demo-area`, `demoArea`, and `demo area` all name a
  viewport.
- **`clipping_container_is_intentional_viewport`**: true when the
  `aria-roledescription` holds `carousel` or `slider` as a word; when the
  container's own class plus id names a viewport word or pair; or when a
  direct child's class plus id does (a marquee or rail names the track that
  moves, not the window that clips it).
- **`clipping_container_is_page_shell`** (browser only): the box the whole
  document sits in, whose `overflow: hidden` is the sideways-scroll guard.
  True when the box has a readable rect and all of these hold:
  `viewportWidth` (`dom.inner_width()`) is above 0; `rect.left <= 1.0` and
  `rect.top <= 1.0` (the left and top edges touch the viewport's left and
  top edges within a 1.0 px epsilon, or cross past them);
  `rect.width >= viewportWidth * 0.98` (the width spans at least 98 percent
  of the viewport width). For the height, `page` = the document element's
  rect (`dom.document_element()`): `page.height > 0.0` and
  `rect.height >= page.height * 0.98`. The page height is the document
  element's rect height, which is the document scroll height. The 0.98
  factor is the width and height epsilon; the 1.0 px is the edge-touch
  epsilon.
- **`scroller_between_owns_child`** (browser only): only an absolutely
  positioned child is read; a fixed one is placed against the viewport. Walk
  the child's ancestors up to the container. An ancestor is a containing
  block when its `position` is not empty and not `static`, or its `transform`
  is not empty and not `none`. Once one ancestor between them is a containing
  block, the first such ancestor that generates a box and scrolls on either
  axis (`overflow-x` or `overflow-y` is `auto` or `scroll`) owns the child,
  and the outer container defers. Reaching the container with no such
  scroller returns false.
- **`unpainted_inside`** (browser only): the child is not painted apart from
  the container's own clip and everything above it (the document edges
  included). `unpainted_inside` runs the paint walk with the container as the
  clip root, so the container's overflow clip, the clips of the ancestors
  above it, and the document edges do not count; those are the finding or the
  container's own paint. The walk still counts, at every level of the
  subtree, each thing that hides the whole box: `display: none` or
  `content-visibility: hidden` on the element or an ancestor, `visibility:
  hidden` / `collapse` (computed, so inherited) or a false `checkVisibility()`
  on the element, a closed `inert` dialog, a visually hidden box, a face
  turned away under `backface-visibility: hidden`, an effective opacity at or
  below the transparency floor, a chain that fades out for good, a mask that
  leaves under 0.2 alpha at the element's centre, a clipping ancestor with no
  area on a clipped axis or no overlap with the child on it, and a fixed layer
  parked outside the viewport.
  - The transparency floor is `TRANSPARENT_FLOOR` = 0.02. The effective
    opacity is the product of the child's own `opacity` and every ancestor's,
    each settled at its end frame where a scroll or entrance animation holds
    it. A product at or below 0.02 is `Transparent`.
  - A visually hidden box (`is_visually_hidden_box`) is a box whose rect is
    at most 1 px on each axis (width at most 1.0 and height at most 1.0) and
    that a `clip: rect()` (for an absolute or fixed box) or a `clip-path:
    inset()` / `-webkit-clip-path` removes, or a box with positive width and
    height whose `overflow-x` and `overflow-y` are both `hidden` or `clip`.
  - A fixed layer is parked outside the viewport when its box overlaps the
    viewport band by under 1 px on either axis (`misses` / `misses_axis`). A
    box with extent overlaps when at least 1 px of it lies inside the band; a
    box with no extent overlaps when its edge lies inside the band. The same
    test then reads the layer's content band on the x axis, and a text
    measurement the viewport sides cut to under its visible share is parked
    too.
- **`unpainted_text_box`** (browser only): whether the container's own box is
  not painted. It runs the same paint walk as `unpainted_inside`, with the
  container as the element, no clip root, and a visible-share floor of
  `TEXT_MIN_VISIBLE_SHARE` = 0.25 on the x axis, then the area test. It does
  not run the text test or the font-size test: a container that holds only an
  image, or whose words sit in a descendant, still shows its edge.
  - The visible-share floor: the walk measures the text where it can be
    measured, else the box, and cuts that extent to every clipping ancestor's
    box and to the document's x range. The box is cut out when the shown width
    divided by the measured width falls below 0.25. This call floors only the
    x axis (`Visible::floored`, not `floored_text`), so it does not floor a
    single line's glyph band on y.
  - The area test (`no_area`): the box's rect is not all finite, or it has no
    width or no height (or `display: contents` generates no box), and nothing
    of its content shows past that edge. On x: width at most 0 and
    (`overflow-x` clips — `hidden`, `clip`, `auto`, or `scroll` — or the
    scroll width is at most 1 px). On y: the same with height and
    `overflow-y`. Either flat axis is `NoArea`.
  A container that paints nothing cannot cut a layer a visitor sees.
- **`fixed_box_clippable_by`** (browser only): a `position: fixed` box is
  clipped only from its containing block up, so `container` or an element
  between it and the child has to be that block. An element is one when it
  has `transform`, `translate`, `scale`, `rotate`, `perspective`, `filter`,
  or `backdrop-filter` other than `none`; a `will-change` naming one of
  those; or `contain` with `paint`, `layout`, `strict`, or `content`. An
  element whose containing-property read is empty (not recorded) counts as
  one, which keeps the finding. When the walk reaches the container and
  neither it nor any box between them is one, the container cannot clip the
  child and the answer is false.

## 5. Result JSON

```json
{
  "check": "clipped-overflow-container",
  "surface": "browser",
  "target": "src/Toolbar.tsx",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "clipped-overflow-container",
      "severity": "advisory",
      "message": "An overflow-hidden box clips a positioned tooltip.",
      "selector": ".box",
      "file": "src/Toolbar.tsx",
      "line": 40,
      "snippet": ".box { overflow: hidden; } .tip { position: absolute; }",
      "values": {
        "containerSelector": "div.box",
        "childSelector": "span.tip",
        "position": "absolute",
        "overflow": "hidden"
      },
      "advisory": true
    }
  ],
  "inputs": { "overflow": "hidden", "position": "absolute" },
  "evidence": { "file": "src/Toolbar.tsx", "line": 40 },
  "notes": ["Advisory. Move the layer out of the clip or let the overflow be visible."]
}
```

## 6. Examples

Should flag as advisory. An overflow-hidden box around an absolutely
positioned menu.

```html
<div class="box" style="overflow:hidden; position:relative">
  <ul role="menu" style="position:absolute; top:100%; left:0">Menu</ul>
</div>
```

Should pass. The same box is a carousel viewport, which clips on purpose.

```html
<div class="carousel" style="overflow:hidden">
  <div class="slide" style="position:absolute">Slide</div>
</div>
```

Fixture: `tests/fixtures/antipatterns/clipped-overflow-container.html`. The
golden file `detect-fixture-text-clipped-overflow-container-html.json`
reports 13 clipped-overflow-container advisory notes. It also reports one
incidental cramped-padding warning, 14 findings in all.

Verified against: fixture `tests/fixtures/antipatterns/clipped-overflow-container.html`; golden `tests/oracle/golden/detect-fixture-text-clipped-overflow-container-html.json` (13 clipped-overflow-container advisory notes, plus one incidental cramped-padding warning).

## 7. Source fidelity

The Rust browser law is `check_clipped_overflow` in
`crates/core/src/browser/element_checks.rs`. The static law is
`check_element_clipped_overflow` in `crates/html/src/adapters.rs`, wired from
`crates/html/src/engine.rs`. The JavaScript original is
`checks.mjs#checkClippedOverflow`. The static engine has no layout and reads
only the inset style: that is a documented difference, not a `JS-PARITY`
marker. The rule is in `DROP_RULES` in `crates/core/src/browser/hidden_mockup.rs`,
so a declared mockup reports nothing and a labelled screenshot reports as
advisory. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a `playwright` or `puppeteer` script that reads the overflow
and the child rects, or a static script with `scraper` that reads the inset
declarations. The static script cannot prove the child really escapes.

Runnable fallback, static HTML surface (inset-only):

```python
#!/usr/bin/env python3
"""clipped-overflow-container on an HTML file. Uses BeautifulSoup (bs4).

It reads inline `style` attributes only and has no layout, so it reports the
inset-declaration escape only. It cannot prove the child really escapes the
clip, and it cannot run the browser rect test or the browser-only defers
(scroller between, unpainted child or container, fixed child).
"""
import json, re, sys
from bs4 import BeautifulSoup

POPOVER = ("[popover],dialog[open],[role=\"dialog\"],[role=\"listbox\"],"
           "[role=\"menu\"],[role=\"menubar\"],[role=\"tooltip\"]")
INTERACTIVE = ("a[href],button,input,select,summary,textarea,"
               "[tabindex]:not([tabindex=\"-1\"]),[role=\"button\"],"
               "[role=\"dialog\"],[role=\"link\"],[role=\"listbox\"],"
               "[role=\"menu\"],[role=\"menuitem\"],[role=\"option\"],"
               "[role=\"tooltip\"]")
VIEWPORT_WORDS = {"carousel", "comparison", "compare", "fisheye", "flickity",
                  "marquee", "owl", "preview", "reel", "rolling", "scroller",
                  "slick", "slider", "slideshow", "splide", "split", "swiper",
                  "tempwrap", "ticker", "viewport"}
VIEWPORT_PAIRS = [("demo", "area"), ("demo", "stage"), ("demo", "viewport")]
DECOR_WORDS = {"art", "bg", "background", "badge", "blob", "crop", "decor",
               "dot", "glow", "grain", "image", "mask", "ornament", "overlay",
               "photo", "scrim", "shadow", "shine", "texture"}
DECOR_TAGS = {"img", "svg", "canvas", "video"}
PROPS = [("top", False, True), ("right", True, False), ("bottom", False, True),
         ("left", True, False), ("inset", True, True),
         ("inset-block", True, True), ("inset-inline", True, True),
         ("inset-block-start", True, True), ("inset-block-end", True, True),
         ("inset-inline-start", True, True), ("inset-inline-end", True, True)]
NEG_RE = re.compile(r"(?:^|[\s(])-+(?:\d|\.)")
FULL_RE = re.compile(r"(?:^|[\s(])100(?:\.0+)?%")


def ident_tokens(el):
    ident = f"{el.get('class') or ''} {el.get('id') or ''}"
    tokens = []
    for run in re.split(r"[^A-Za-z0-9]+", ident):
        if not run:
            continue
        tokens.append(run.lower())
        start = 0
        for i in range(1, len(run)):
            if run[i].isupper() and run[i - 1].islower():
                tokens.append(run[start:i].lower())
                start = i
        if start > 0:
            tokens.append(run[start:].lower())
    return tokens


def ident_names_viewport(el):
    tokens = ident_tokens(el)
    if any(t in VIEWPORT_WORDS for t in tokens):
        return True
    return any(tokens[i] == a and tokens[i + 1] == b
               for i in range(len(tokens) - 1) for a, b in VIEWPORT_PAIRS)


def container_is_intentional_viewport(el):
    role = (el.get("aria-roledescription") or "").lower()
    if re.search(r"\b(carousel|slider)\b", role):
        return True
    if ident_names_viewport(el):
        return True
    return any(ident_names_viewport(c) for c in el.find_all(True, recursive=False))


def decl(style, prop):
    for part in (style or "").split(";"):
        if ":" in part:
            k, _, val = part.partition(":")
            if k.strip().lower() == prop:
                return val.strip()
    return None


def clipped_axes(el):
    style = el.get("style") or ""
    clips = lambda v: v in ("hidden", "clip")
    scrolls = lambda v: v in ("auto", "scroll")
    ox = decl(style, "overflow-x") or ""
    oy = decl(style, "overflow-y") or ""
    ov = decl(style, "overflow") or ""
    cx = clips(ox) or clips(ov)
    cy = clips(oy) or clips(ov)
    if (not cx and not cy) or scrolls(ox) or scrolls(oy) or scrolls(ov):
        return None
    if (decl(style, "display") or "") in ("contents", "none"):
        return None
    return (cx, cy)


def implies_escape(style, cx, cy):
    for prop, on_x, on_y in PROPS:
        if not ((on_x and cx) or (on_y and cy)):
            continue
        v = decl(style, prop)
        if not v:
            continue
        v = v.strip().lower()
        if NEG_RE.search(v) or FULL_RE.search(v):
            return True
    return False


def collapsed_text(el):
    return re.sub(r"\s+", " ", el.get_text()).strip()


def has_substantive_content(el):
    if collapsed_text(el):
        return True
    return el.find(INTERACTIVE) is not None


def is_decorative(el):
    node = el
    while node is not None:
        if node.get("aria-hidden") == "true":
            return True
        node = node.parent
    role = (el.get("role") or "").lower()
    if role in ("none", "presentation"):
        return True
    if el.name in DECOR_TAGS:
        return True
    tokens = ident_tokens(el)
    if any(t in DECOR_WORDS for t in tokens) and not has_substantive_content(el):
        return True
    return False


def clip_container_can_own_finding(el):
    return el.name not in ("html", "body") and \
        not container_is_intentional_viewport(el)


def nearer_clip_traps_child(container, child):
    node = child.parent
    while node is not None:
        if node is container:
            return False
        axes = clipped_axes(node)
        if axes:
            cx, cy = axes
            if clip_container_can_own_finding(node) and \
                    implies_escape(child.get("style") or "", cx, cy):
                return True
        node = node.parent
    return False


def run(path):
    with open(path, encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    findings = []
    for el in soup.find_all(True):
        if not clip_container_can_own_finding(el):
            continue
        axes = clipped_axes(el)
        if not axes:
            continue
        cx, cy = axes
        for child in el.find_all(True):
            pos = (decl(child.get("style"), "position") or "").lower()
            if pos not in ("absolute", "fixed"):
                continue
            if not (child.matches(POPOVER) or child.find(POPOVER)):
                continue
            if is_decorative(child):
                continue
            if ident_names_viewport(child):
                continue
            if not implies_escape(child.get("style") or "", cx, cy):
                continue
            if nearer_clip_traps_child(el, child):
                continue
            findings.append({
                "check": "clipped-overflow-container",
                "severity": "advisory",
                "message": f"{el.name} clips positioned {child.name}",
                "selector": f"{el.name}.{el.get('class') or ''}".rstrip("."),
                "values": {"position": pos,
                           "overflow": decl(el.get("style"), "overflow") or ""},
                "advisory": True,
            })
            break
    result = {"check": "clipped-overflow-container", "surface": "html",
              "target": path, "status": "advisory" if findings else "pass",
              "severity": "advisory", "findings": findings,
              "inputs": {}, "evidence": {}, "notes": []}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
```

## 9. Limits

- Only a popover layer is a layer a clip can trap. A curved masthead, an icon
  in a field, or a card's image crop is the effect and passes.
- A scroller never owns a finding: it clips on purpose.
- The page shell with `overflow: hidden` on `body` is the sideways-scroll
  guard and passes.
- A nearer clip that traps the same layer defers the finding to the nearer
  container.
- A modal `showModal()` dialog sits in the top layer, above every clip, and
  passes.
- The static engine cannot measure the escape, so it may report a child the
  browser would not.
- The browser-only defers (`scroller_between_owns_child`, `unpainted_inside`,
  `unpainted_text_box`, `fixed_box_clippable_by`) need computed layout and
  paint, so the static surface cannot run them; it reads the inset escape
  and the nearer-clip defer only.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/foundation/src/rules/text.rs:250-259
pub const POSITIONED_CHILD_INTERACTIVE_SELECTOR: &str = "a[href],button,input,select,summary,textarea,[tabindex]:not([tabindex=\"-1\"]),[role=\"button\"],[role=\"dialog\"],[role=\"link\"],[role=\"listbox\"],[role=\"menu\"],[role=\"menuitem\"],[role=\"option\"],[role=\"tooltip\"]";

pub const POPOVER_LAYER_SELECTOR: &str =
    "[popover],dialog[open],[role=\"dialog\"],[role=\"listbox\"],[role=\"menu\"],[role=\"menubar\"],[role=\"tooltip\"]";
```

```rust
// crates/core/src/browser/element_checks.rs:4920-4936
re!(CAROUSEL_ROLE_RE, r"(?-u:\b)(carousel|slider)(?-u:\b)");
pub const VIEWPORT_IDENT_WORDS: &[&str] = &[
    "carousel", "comparison", "compare", "fisheye", "flickity", "marquee", "owl", "preview", "reel",
    "rolling", "scroller", "slick", "slider", "slideshow", "splide", "split", "swiper", "tempwrap",
    "ticker", "viewport",
];
pub const VIEWPORT_IDENT_PAIRS: &[(&str, &str)] =
    &[("demo", "area"), ("demo", "stage"), ("demo", "viewport")];
pub const DECOR_IDENT_WORDS: &[&str] = &[
    "art", "bg", "background", "badge", "blob", "crop", "decor", "dot", "glow", "grain", "image",
    "mask", "ornament", "overlay", "photo", "scrim", "shadow", "shine", "texture",
];
```

```rust
// crates/core/src/browser/element_checks.rs:4981-4987,5057-5095,5141-5158,5197-5258
pub fn positioned_child_is_popover_layer(dom: &dyn Dom, child: ElId) -> bool {
    if matches_or_false(dom, child, ":modal") {
        return false;
    }
    matches_or_false(dom, child, POPOVER_LAYER_SELECTOR)
        || matches!(dom.query_one(Some(child), POPOVER_LAYER_SELECTOR), Ok(Some(_)))
}

pub fn positioned_child_escapes_clip(
    dom: &dyn Dom,
    el: ElId,
    child: ElId,
    clip_x: bool,
    clip_y: bool,
) -> Option<bool> {
    let parent_rect = element_rect(dom, el)?;
    let child_rect = element_rect(dom, child)?;
    let threshold = 2.0;
    Some(
        (clip_x
            && (child_rect.left < parent_rect.left - threshold
                || child_rect.right > parent_rect.right + threshold))
            || (clip_y
                && (child_rect.top < parent_rect.top - threshold
                    || child_rect.bottom > parent_rect.bottom + threshold)),
    )
}

fn clipped_axes(dom: &dyn Dom, el: ElId) -> Option<(bool, bool)> {
    let clips = |v: &str| v == "hidden" || v == "clip";
    let scrolls = |v: &str| v == "auto" || v == "scroll";
    let ox = dom.style(el, "overflowX");
    let oy = dom.style(el, "overflowY");
    let ov = dom.style(el, "overflow");
    let clip_x = clips(&ox) || clips(&ov);
    let clip_y = clips(&oy) || clips(&ov);
    if (!clip_x && !clip_y) || scrolls(&ox) || scrolls(&oy) || scrolls(&ov) {
        return None;
    }
    if clipping_container_generates_no_box(dom, el) {
        return None;
    }
    Some((clip_x, clip_y))
}

fn clip_traps_child(dom: &dyn Dom, el: ElId, child: ElId, clip_x: bool, clip_y: bool) -> bool {
    if dom.style(child, "position") == "fixed"
        && !crate::browser::painted::fixed_box_clippable_by(dom, child, el)
    {
        return false;
    }
    match positioned_child_escapes_clip(dom, el, child, clip_x, clip_y) {
        Some(escapes) => escapes,
        None => measures::positioned_style_implies_escape_axis(
            &ElStyle { dom, el: child },
            clip_x,
            clip_y,
        ),
    }
}

pub fn check_clipped_overflow(dom: &dyn Dom, el: ElId) -> Vec<RuleHit> {
    let Some((clip_x, clip_y)) = clipped_axes(dom, el) else {
        return Vec::new();
    };
    if !clip_container_can_own_finding(dom, el) {
        return Vec::new();
    }
    for child in dom.query_all(Some(el), "*").unwrap_or_default() {
        let pos = dom.style(child, "position");
        if pos != "absolute" && pos != "fixed" {
            continue;
        }
        if !positioned_child_is_popover_layer(dom, child) {
            continue;
        }
        if positioned_child_is_decorative(dom, child) {
            continue;
        }
        if ident_names_viewport(dom, child) {
            continue;
        }
        if !clip_traps_child(dom, el, child, clip_x, clip_y) {
            continue;
        }
        if nearer_clip_traps_child(dom, el, child) {
            continue;
        }
        if scroller_between_owns_child(dom, el, child) {
            continue;
        }
        if crate::browser::painted::unpainted_inside(dom, child, el).is_some() {
            continue;
        }
        if crate::browser::painted::unpainted_text_box(dom, el).is_some() {
            return Vec::new();
        }
        return vec![RuleHit::new(
            "clipped-overflow-container",
            format!(
                "{} clips positioned {}",
                class_selector(dom, el),
                class_selector(dom, child)
            ),
        )];
    }
    Vec::new()
}
```

```rust
// crates/core/src/checks/measures.rs:1000-1044
pub fn positioned_style_implies_escape_axis(
    style: &dyn StyleMap,
    clip_x: bool,
    clip_y: bool,
) -> bool {
    re!(
        NEG_RE,
        format!(r"(?:^|[{ws}(])-+(?:{d}|\.)", ws = WS_CHARS, d = D)
    );
    re!(
        FULL_RE,
        format!(r"(?:^|[{ws}(])100(?:\.0+)?%", ws = WS_CHARS)
    );
    /// Each inset property with the axes it can push along.
    const PROPS: [(&str, bool, bool); 11] = [
        ("top", false, true),
        ("right", true, false),
        ("bottom", false, true),
        ("left", true, false),
        ("inset", true, true),
        ("insetBlock", true, true),
        ("insetInline", true, true),
        ("insetBlockStart", true, true),
        ("insetBlockEnd", true, true),
        ("insetInlineStart", true, true),
        ("insetInlineEnd", true, true),
    ];
    for (prop, on_x, on_y) in PROPS {
        if !((on_x && clip_x) || (on_y && clip_y)) {
            continue;
        }
        let Some(v) = style.prop(prop) else { continue };
        if v.is_empty() {
            continue;
        }
        let value = js::to_lower_case(js::trim(&v));
        if NEG_RE.is_match(&value) {
            return true;
        }
        if FULL_RE.is_match(&value) {
            return true;
        }
    }
    false
}
```

```rust
// crates/html/src/adapters.rs:1779-1790,1815-1841,1847-1863,1866-1910
fn positioned_child_is_popover_layer(child: &StaticElement<'_>) -> bool {
    element_matches(child, POPOVER_LAYER_SELECTOR)
        || child.query_selector(POPOVER_LAYER_SELECTOR).is_some()
}

fn clipped_axes(style: &StyleValues) -> Option<(bool, bool)> {
    let clips = |v: &str| v == "hidden" || v == "clip";
    let scrolls = |v: &str| v == "auto" || v == "scroll";
    let ox = sv(style, "overflowX");
    let oy = sv(style, "overflowY");
    let ov = sv(style, "overflow");
    let clip_x = clips(ox) || clips(ov);
    let clip_y = clips(oy) || clips(ov);
    if (!clip_x && !clip_y) || scrolls(ox) || scrolls(oy) || scrolls(ov) {
        return None;
    }
    let display = sv(style, "display");
    if display == "contents" || display == "none" {
        return None;
    }
    Some((clip_x, clip_y))
}

fn clip_container_can_own_finding(el: &StaticElement<'_>) -> bool {
    let tag = el.tag_lower();
    tag != "html" && tag != "body" && !clipping_container_is_intentional_viewport(el)
}

fn nearer_clip_traps_child(el: &StaticElement<'_>, child: &StaticElement<'_>) -> bool {
    let mut current = child.parent_element();
    while let Some(inner) = current {
        if inner.id() == el.id() {
            return false;
        }
        if let Some((clip_x, clip_y)) = clipped_axes(inner.style()) {
            if clip_container_can_own_finding(&inner)
                && positioned_style_implies_escape_axis(&StyleRef(child.style()), clip_x, clip_y)
            {
                return true;
            }
        }
        current = inner.parent_element();
    }
    false
}

pub fn check_element_clipped_overflow(el: &StaticElement<'_>, style: &StyleValues) -> Vec<RuleHit> {
    let Some((clip_x, clip_y)) = clipped_axes(style) else {
        return Vec::new();
    };
    if !clip_container_can_own_finding(el) {
        return Vec::new();
    }
    for child in el.query_selector_all("*") {
        let child_style = child.style();
        let pos = sv(child_style, "position");
        if pos != "absolute" && pos != "fixed" {
            continue;
        }
        if !positioned_child_is_popover_layer(&child) {
            continue;
        }
        if positioned_child_is_decorative(&child) {
            continue;
        }
        if ident_names_viewport(&child) {
            continue;
        }
        // No layout statically: `positionedChildEscapesClip` is null, and
        // so is the transform offset of a masked reveal.
        if !positioned_style_implies_escape_axis(&StyleRef(child_style), clip_x, clip_y) {
            continue;
        }
        if nearer_clip_traps_child(el, &child) {
            continue;
        }
        return vec![RuleHit::new(
            "clipped-overflow-container",
            format!(
                "{} clips positioned {}",
                class_selector(el),
                class_selector(&child)
            ),
        )];
    }
    Vec::new()
}
```

```rust
// crates/core/src/browser/element_checks.rs:5029-5042
pub fn clipping_container_is_page_shell(dom: &dyn Dom, el: ElId) -> bool {
    let Some(rect) = element_rect(dom, el) else {
        return false;
    };
    let viewport_width = dom.inner_width();
    if viewport_width <= 0.0 || rect.left > 1.0 || rect.width < viewport_width * 0.98 {
        return false;
    }
    let Some(root) = dom.document_element() else {
        return false;
    };
    let page = dom.rect(root);
    page.height > 0.0 && rect.top <= 1.0 && rect.height >= page.height * 0.98
}
```

```rust
// crates/core/src/browser/painted.rs:318-332
/// The opacity at or below which an element reads as not painted, the same
/// floor [`effective_opacity_dom`] collapses to zero.
const TRANSPARENT_FLOOR: f64 = 0.02;

/// The own-opacity ceiling of `buried-raster`'s opacity form.
const STATE_LAYER_OPACITY: f64 = 0.15;

/// The share of a text measurement's width that has to show inside its
/// clipping ancestors and the document for a text rule to score it. A date on
/// a Swiper slide parked at x -66 with 4 of its 70px on the page, or a slick
/// clone 79% past its track, is a copy nobody reads; the copies on screen are
/// the ones a reader meets. Only the x axis is floored: a line-clamped
/// standfirst or a collapsed "read more" box shows its first lines, and the
/// text rects of the lines it hides run past its bottom edge.
pub const TEXT_MIN_VISIBLE_SHARE: f64 = 0.25;
```

```rust
// crates/core/src/browser/painted.rs:439-448
/// Why the box of `el`, a container of text, is not painted for a rule about
/// that box (the border path of `side-tab`, the clip of
/// `clipped-overflow-container`), or `None` when it is: the Text gate's walk,
/// with its visible-share floor, and its area test, but not its test for
/// text, since a card that holds only an image, or whose words sit in a
/// descendant a later element carries, still shows its edge.
pub fn unpainted_text_box(dom: &dyn Dom, el: ElId) -> Option<Unpainted> {
    unpainted_walk(dom, el, OwnOpacity::Counts, None, &mut Visible::floored(TEXT_MIN_VISIBLE_SHARE))
        .or_else(|| no_area(dom, el))
}
```

```rust
// crates/core/src/browser/painted.rs:499-509
/// Why `el` is not painted at capture apart from the clipping of `container`
/// and of everything above it (the document's edges included), or `None` when
/// nothing else hides it. A rule that reports what `container`'s clip does to
/// `el` (`clipped-overflow-container`) asks this: that clip is the finding,
/// and what the ancestors above do to the container is the container's own
/// paint. Everything that hides the whole subtree (`display: none`,
/// transparency, a visually hidden box) still counts at every level, and so
/// does a fixed layer parked outside the viewport.
pub fn unpainted_inside(dom: &dyn Dom, el: ElId, container: ElId) -> Option<Unpainted> {
    unpainted_walk(dom, el, OwnOpacity::Counts, Some(container), &mut Visible::floored(0.0))
}
```

```rust
// crates/core/src/browser/painted.rs:535-552
    fn floored(min_share: f64) -> Visible {
        Visible {
            min_share,
            track: false,
            measured: false,
            extent: (0.0, 0.0),
            shown: (0.0, 0.0),
            floor_y: false,
            extent_y: None,
            shown_y: (0.0, 0.0),
        }
    }

    /// The Text gate's floor: [`TEXT_MIN_VISIBLE_SHARE`] on x, and on y for
    /// a single line ([`TEXT_MIN_VISIBLE_SHARE_Y`]).
    fn floored_text() -> Visible {
        Visible { floor_y: true, ..Visible::floored(TEXT_MIN_VISIBLE_SHARE) }
    }
```

```rust
// crates/core/src/browser/painted.rs:642-648
    fn under_floor(&self) -> bool {
        let width = self.extent.1 - self.extent.0;
        self.min_share > 0.0
            && self.measured
            && width > 0.0
            && js::math_max(0.0, self.shown.1 - self.shown.0) / width < self.min_share
    }
```

```rust
// crates/core/src/browser/painted.rs:655-856
fn unpainted_walk(
    dom: &dyn Dom,
    el: ElId,
    own: OwnOpacity,
    clip_root: Option<ElId>,
    vis: &mut Visible,
) -> Option<Unpainted> {
    if Some(el) == dom.body() || Some(el) == dom.document_element() {
        return None;
    }
    // An element caught in the off phase of its own toggle carries a
    // `visibility: hidden` its parent does not, and `checkVisibility()`, which
    // the capture asks with `checkVisibilityCSS`, answers false for it. For a
    // rule about the toggle neither hides it; the walk below still reads the
    // ancestors' `display` and `content-visibility`. A parent whose visibility
    // was not recorded cannot share it, so the element is kept.
    let toggled_off = own == OwnOpacity::Toggled
        && hides_by_visibility(dom, el)
        && !dom.parent(el).is_some_and(|p| hides_by_visibility(dom, p));
    if !toggled_off && dom.check_visibility(el) == Some(false) {
        return Some(Unpainted::NotRendered);
    }
    // `visibility` inherits, so the element's computed value covers its
    // ancestors; `display: none` and `content-visibility: hidden` do not, and
    // the walk below reads them.
    if (!toggled_off && hides_by_visibility(dom, el)) || dom.style(el, "display") == "none" {
        return Some(Unpainted::NotRendered);
    }
    if is_visually_hidden_box(dom, el) {
        return Some(Unpainted::VisuallyHidden);
    }
    if turned_away(dom, el) {
        return Some(Unpainted::TurnedAway);
    }
    if closed_inert_dialog(dom, el) {
        return Some(Unpainted::NotRendered);
    }

    match own {
        OwnOpacity::Toggled => {
            if let Some(p) = dom.parent(el) {
                if effective_opacity_dom(dom, p) <= TRANSPARENT_FLOOR {
                    return Some(Unpainted::Transparent);
                }
            }
        }
        OwnOpacity::Counts => {
            // A box a scroll timeline holds at 0 at the top of the page is
            // read at the opacity a visitor who scrolls to it meets.
            if effective_opacity_scrolled(dom, el) <= TRANSPARENT_FLOOR {
                return Some(Unpainted::Transparent);
            }
        }
        OwnOpacity::Measured => {
            if let Some(p) = dom.parent(el) {
                if effective_opacity_dom(dom, p) <= TRANSPARENT_FLOOR {
                    return Some(Unpainted::Transparent);
                }
            }
            let op = js::parse_float(&dom.style(el, "opacity"));
            if op.is_finite() && op < STATE_LAYER_OPACITY && is_state_layer(dom, el) {
                return Some(Unpainted::StateLayer);
            }
        }
    }
    // Only the element's own fade counts where its own opacity does; the
    // others ask its ancestors alone, as the opacity tests above do.
    if fades_out_in_chain(dom, el, own == OwnOpacity::Counts) {
        return Some(Unpainted::FadesOut);
    }

    let rect = dom.rect(el);
    if !rect.all_finite() {
        return None;
    }
    vis.measure(dom, el, &rect);
    // Where a mask on the element or an ancestor is read: the middle of the
    // text, or of the box.
    let centre = {
        let t = phrasing_text_extent(dom, el).filter(|t| t.all_finite() && t.width > 0.0 && t.height > 0.0).unwrap_or(rect);
        (t.left + t.width / 2.0, t.top + t.height / 2.0)
    };
    let mut mask_alpha = 1.0;
    let mut masked_out = |node: ElId| {
        if let Some(a) = mask_alpha_at(dom, node, centre.0, centre.1) {
            mask_alpha *= a.clamp(0.0, 1.0);
        }
        mask_alpha < MASKED_OUT_ALPHA
    };
    if masked_out(el) {
        return Some(Unpainted::MaskedOut);
    }
    let viewport_w = finite_or(dom.inner_width(), 0.0);
    let viewport_h = finite_or(dom.inner_height(), 0.0);

    let body = dom.body();
    let root = dom.document_element();
    let mut placement = Placement::of(dom, el);
    // The outermost fixed box on the containing chain, once one is found.
    let mut fixed_rect = if placement == Placement::Fixed { Some(rect) } else { None };
    // Whether an ancestor above the current fixed box left its containing
    // block undecided, so the box may not be a viewport layer at all.
    let mut fixed_undecided = false;
    // Where the element can be shown, as the next clipping ancestor sees it:
    // its own box until the walk passes a scroll container, whose box it
    // takes on the axis that scrolls. Scrolling brings anything in the
    // scroller's range into the scroller's box, so an ancestor above the
    // scroller hides the element only where it hides the scroller.
    let mut band = rect;
    // Whether the walk still tests overflow clips; it stops at `clip_root`.
    let mut clip_tests = true;
    let mut cur = dom.parent(el);
    while let Some(p) = cur {
        let display = dom.style(p, "display");
        if display == "none" || js::to_lower_case(&dom.style(p, "contentVisibility")) == "hidden" {
            return Some(Unpainted::NotRendered);
        }
        if FALLBACK_HOST_TAGS.contains(&tag_lower(dom, p).as_str()) {
            return Some(Unpainted::FallbackContent);
        }
        if turned_away(dom, p) {
            return Some(Unpainted::TurnedAway);
        }
        if closed_inert_dialog(dom, p) {
            return Some(Unpainted::NotRendered);
        }
        if masked_out(p) {
            return Some(Unpainted::MaskedOut);
        }
        if Some(p) == clip_root {
            clip_tests = false;
        }
        let containment = if placement == Placement::InFlow {
            Containment::DoesNot
        } else {
            contains_fixed(dom, p)
        };
        if placement == Placement::Fixed && containment == Containment::Undecided {
            fixed_undecided = true;
        }
        if placement.clipped_by(dom, p, containment) {
            // A 1px box whose clip removes it shows none of its content, even
            // where that content overlaps the pixel it keeps.
            if is_visually_hidden_box(dom, p) {
                return Some(Unpainted::VisuallyHidden);
            }
            // The page's own overflow propagates to the viewport, whose
            // scrolling is what brings content into view; the document test
            // below covers what it can never reach.
            let is_page = Some(p) == body || Some(p) == root;
            if clip_tests && !is_page && clips_contents(&display) {
                match clip_outcome(dom, el, p, &band, vis, viewport_w, viewport_h) {
                    Ok(next) => band = next,
                    Err(reason) => return Some(reason),
                }
            }
            placement = Placement::of(dom, p);
            if placement == Placement::Fixed {
                fixed_rect = Some(dom.rect(p));
                fixed_undecided = false;
            }
        }
        cur = dom.parent(p);
    }

    if placement == Placement::Fixed {
        // A fixed layer no containing ancestor holds is viewport-relative and
        // never scrolled to: when the layer's own box lies outside the
        // viewport (a parked drawer), nothing in it is painted. Content that
        // runs past the edge of a layer on screen is left to the clip tests,
        // which is how a smooth-scroll viewport keeps its page. A layer that
        // an ancestor may contain is positioned against that ancestor, not
        // the viewport, and is kept.
        if fixed_undecided {
            return None;
        }
        if let Some(fr) = fixed_rect.filter(Rect::all_finite) {
            if viewport_w > 0.0 && viewport_h > 0.0 && misses(&fr, 0.0, viewport_w, 0.0, viewport_h) {
                return Some(Unpainted::OutsideDocument);
            }
        }
        // Nor can a page scroll sideways to what a viewport layer holds past
        // its left or right edge: a drawer parked at x 540 inside a fixed
        // header on a 390px phone. Only the x axis: a smooth-scroll layer
        // keeps its page below the fold and moves it into view.
        if viewport_w > 0.0 && misses_axis(band.left, band.right, band.width, 0.0, viewport_w) {
            return Some(Unpainted::OutsideDocument);
        }
        // Nor is a text measurement shown when the viewport's sides leave
        // under its visible share of it (momoshop.com.tw's fixed side tab,
        // 6 of its label's 40px on screen): no scroll brings the rest in.
        if viewport_w > 0.0 && vis.cut(0.0, viewport_w, || true) {
            return Some(Unpainted::OutsideDocument);
        }
        return None;
    }
    // The document's edges are the outermost clip, above any container.
    if clip_root.is_some() {
        return None;
    }
    outside_document(dom, &band, vis, viewport_w)
}
```

```rust
// crates/core/src/browser/painted.rs:1120-1144
/// pixel the box keeps, but none of it is seen. korea.kr's play icons carry
/// a 1x1 `<i>` at `overflow: hidden` and no clip, holding "영상" at 20px
/// (observations-1006 row 16). A box with no area that cuts its overflow is
/// left to the clip and area tests, as before. The rect is read first, so
/// the common case costs one read.
pub(crate) fn is_visually_hidden_box(dom: &dyn Dom, el: ElId) -> bool {
    let r = dom.rect(el);
    if !r.all_finite() || r.width > 1.0 || r.height > 1.0 {
        return false;
    }
    let clip_applies = matches!(dom.style(el, "position").as_str(), "absolute" | "fixed");
    (clip_applies && clipped_by_rect(Some(&dom.style(el, "clip"))))
        || clipped_by_inset(Some(&dom.style(el, "clipPath")))
        || clipped_by_inset(Some(&dom.style(el, "webkitClipPath")))
        || (r.width > 0.0
            && r.height > 0.0
            && hides_overflow(&dom.style(el, "overflowX"))
            && hides_overflow(&dom.style(el, "overflowY")))
}

/// An `overflow` value that cuts content at the box's edge without letting
/// it scroll into view: `hidden` or `clip`. An unrecorded value is not one.
fn hides_overflow(value: &str) -> bool {
    matches!(js::to_lower_case(js::trim(value)).as_str(), "hidden" | "clip")
}
```

```rust
// crates/core/src/browser/painted.rs:1455-1474
/// A box with no width or no height shows nothing when its content cannot
/// show past that edge either: the element clips that axis, or its scroll
/// extent there is at most 1px (an inline box, which grows with its glyphs,
/// reports 0). Text that runs past a zero-width box with visible overflow
/// shows in its scroll extent and is kept, as is a metric the capture did not
/// record, and `display: contents`, which generates no box for its content to
/// sit in. The Text gate asks the same test: a 0x0 anchor whose nowrap label
/// overflows it (a map pin, a chart label) shows that label, and a 0x0 box
/// with nothing past its edges is flat on both axes.
fn no_area(dom: &dyn Dom, el: ElId) -> Option<Unpainted> {
    let r = dom.rect(el);
    if !r.all_finite() || (r.width > 0.0 && r.height > 0.0) || dom.style(el, "display") == "contents" {
        return None;
    }
    let (ox, oy) = overflow_axes(dom, el);
    let at_most_1px = |v: f64| v.is_finite() && v <= 1.0;
    let flat_x = r.width <= 0.0 && (clips(&ox) || at_most_1px(dom.scroll_width(el)));
    let flat_y = r.height <= 0.0 && (clips(&oy) || at_most_1px(dom.scroll_height(el)));
    (flat_x || flat_y).then_some(Unpainted::NoArea)
}
```

```rust
// crates/core/src/browser/painted.rs:1501-1515
/// Whether `rect` has no overlap with the band `[lo, hi]` on each axis.
fn misses(rect: &Rect, left: f64, right: f64, top: f64, bottom: f64) -> bool {
    misses_axis(rect.left, rect.right, rect.width, left, right)
        || misses_axis(rect.top, rect.bottom, rect.height, top, bottom)
}

/// A box with extent overlaps when at least 1px of it lies inside the band; a
/// box with none overlaps when its edge lies inside it.
fn misses_axis(start: f64, end: f64, extent: f64, lo: f64, hi: f64) -> bool {
    if extent > 0.0 {
        js::math_min(end, hi) - js::math_max(start, lo) < 1.0
    } else {
        start < lo || start > hi
    }
}
```

```rust
// crates/core/src/browser/painted.rs:2685-2704
pub fn effective_opacity_scrolled(dom: &dyn Dom, el: ElId) -> f64 {
    let mut o = 1.0f64;
    let mut cur = Some(el);
    while let Some(c) = cur {
        let raw = dom.style(c, "opacity");
        let v = scroll_held_end_opacity(dom, c).or_else(|| entrance_end_opacity(dom, c)).unwrap_or_else(|| {
            if raw.is_empty() {
                1.0
            } else {
                js::parse_float(&raw)
            }
        });
        o *= v;
        if o <= TRANSPARENT_FLOOR {
            return 0.0;
        }
        cur = dom.parent(c);
    }
    o
}
```

The browser helpers summarized (`clipping_container_is_page_shell` and the
paint helpers are embedded above; the other full definitions are in section
4, Defined terms):
`clip_container_can_own_finding` = the element is
scanned and is not an intentional viewport or the page shell;
`clipping_container_is_intentional_viewport` = a viewport role description,
a viewport ident, or a direct child with one; `nearer_clip_traps_child` walks
up and defers to any nearer clipping container that traps the same child;
`scroller_between_owns_child` defers to a scroll container that holds an
absolutely positioned child as its own content; `ident_names_viewport`
matches the ident words and pairs above; `positioned_child_is_decorative`
passes `aria-hidden`, `role="none"` / `"presentation"`,
`img`/`svg`/`canvas`/`video`, or a decorative ident word with no substantive
content; `clipping_container_generates_no_box` passes `display: contents` /
`none` and zero-area rects; `unpainted_inside` and `unpainted_text_box` drop
a child or a container that paints nothing (embedded above, with the paint
walk, the transparency floor, the visually hidden box test, the
parked-viewport test, the visible-share floor, and the area test);
`fixed_box_clippable_by` drops a
fixed child whose containing block is not the container or a box between
them.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/element_checks.rs`,
`crates/html/src/adapters.rs`, `crates/html/src/engine.rs`,
`crates/core/src/browser/hidden_mockup.rs`.
