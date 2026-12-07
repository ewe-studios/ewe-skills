---
id: content-hidden-at-rest
name: Content invisible at rest
category: quality
severity: error
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/measures.rs
  adapters: crates/core/src/browser/page_checks.rs, crates/browser/src/lib.rs
  fixtures: tests/fixtures/antipatterns/content-hidden-at-rest.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: content-hidden-at-rest

## 1. The law

A large share of the page text stays at opacity 0 or visibility hidden even
after every reveal handler ran.
The check fails when at least 200 characters exist, at least 150 of them are
hidden, and the hidden share is more than 30 percent.
Category: `quality`. Severity: `error`.

Make content visible by default. Let JavaScript enhance its entrance. Do not
gate its existence.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `totalChars` | number | Characters of page text after exclusions, counted in UTF-16 units. |
| `hiddenChars` | number | Characters inside an invisible subtree. |
| `hiddenSamples` | list of strings | Up to three short texts from hidden boxes, up to 40 characters each. |

## 3. Extraction

```mermaid
flowchart LR
  A[live page after reveal] --> B[measure_hidden_text_dom] --> C[total and hidden chars] --> D[threshold gate] --> E[pass or fail]
```

### 3.1 Live server

The check does not apply. HTTP bytes and linked CSS cannot run reveal
handlers or read computed opacity. Return `not-applicable`.

### 3.2 Live browser

This is the only surface. The engine measures after every reveal handler ran.
The function `measure_hidden_text_dom` in
`crates/core/src/browser/page_checks.rs` walks `body *`, counts the direct
text of each element, and classifies each subtree. The pure threshold check
is `check_content_hidden_at_rest` in `crates/core/src/checks/measures.rs`.

A subtree is invisible when its start box has computed `opacity` at or below
0.02, or `visibility: hidden` or `collapse`. A subtree is excluded, not
hidden, when a box in it has `display: none`, the `hidden` attribute,
`aria-hidden="true"`, or `content-visibility: hidden`, when it is a closed
menu, drawer, dialog, tab, or accordion panel, or when it is parked outside
its clip. These tags are excluded whole: `script`, `style`, `noscript`,
`template`, `title`, `head`, `meta`, `link`, `option`, `optgroup`, `select`,
`datalist`, `dialog`.

Text in a slider that never started is left out of both counts and reported
as a capture note. A box held at 0 by a scroll or view timeline counts as
shown, and up to `SCROLL_PROBE_MAX` (8) of the largest hidden roots are asked
`shown_when_scrolled_to`; a box that shows when scrolled to counts as shown.

### 3.3 HTML or SVG file

The check does not apply. A parsed tree has no computed style and no reveal
state. Return `not-applicable`.

### 3.4 Mobile, Kotlin, or Swift file

The check does not apply. It is a web-only, post-reveal measurement. No
native analogue measures "text hidden after reveal handlers ran". Return
`not-applicable`.

## 4. Evaluation

The gate is `content_hidden_reports` in `crates/core/src/checks/measures.rs`:

| Gate | Condition | Constant |
|---|---|---|
| Total floor | `totalChars >= 200` | 200.0 |
| Hidden floor | `hiddenChars >= 150` | 150.0 |
| Share | `hiddenChars / totalChars > 0.3` | 0.3 |

```rust
pub fn content_hidden_reports(total_chars: f64, hidden_chars: f64) -> bool {
    total_chars >= 200.0 && hidden_chars >= 150.0 && hidden_chars / total_chars > 0.3
}
```

Pass: any gate fails. Fail: all three gates hold. There is no advisory
condition.

### Portable algorithm

Inputs: `totalChars` (number), `hiddenChars` (number), `hiddenSamples` (list of
strings).

1. After every reveal handler ran, walk `body *` in document order. For each
   element, its direct text is the trimmed, whitespace-collapsed text of its
   own text nodes, in UTF-16 units. Skip an element whose direct text is 0.
2. Classify each element with its subtree, walking from the document root down:
   - The tag is in this list: `script`, `style`, `noscript`, `template`,
     `title`, `head`, `meta`, `link`, `option`, `optgroup`, `select`,
     `datalist`, `dialog`. Excluded.
   - The parent is Excluded: Excluded.
   - Computed `display: none`, the `hidden` attribute, `aria-hidden="true"`,
     or `content-visibility: hidden`: Excluded.
   - The parent is a slider that never started: Unstarted.
   - The parent is Invisible: Invisible.
   - Computed `opacity` at or below 0.02, or `visibility: hidden` or
     `collapse`:
     - It is a closed menu, drawer, dialog, tab, or accordion panel:
       Excluded.
     - It is parked outside the clip of an ancestor: Excluded.
     - It is invisible by opacity, not by `visibility: hidden` or
       `collapse`, and a scroll or view timeline holds it at 0, or a timed
       animation shows it: Visible.
     - It is a slider that never started: Unstarted.
     - Otherwise: Invisible.
   - Otherwise: Visible.
3. `totalChars` is the sum of the direct text of every Visible and Invisible
   element. `hiddenChars` is the sum for the Invisible elements alone.
   Unstarted slider text is in neither sum.
4. When the share would report, take up to 8 of the largest hidden roots and
   ask whether each shows when the page is scrolled to it. A shown root moves
   its text from hidden to shown, except text under a box of its own still
   held at opacity 0.
5. `hiddenSamples` holds up to 3 short texts, 40 UTF-16 units each, from the
   hidden elements that stayed hidden.
6. Report when all three hold: `totalChars >= 200`, `hiddenChars >= 150`, and
   `hiddenChars / totalChars > 0.3`. Otherwise pass.

Fail: severity error. There is no advisory condition.

### State detections

The named detections. All live in `crates/core/src/browser/page_checks.rs`
except where noted.

- **Closed container** (`closed_container`): a box that is itself at opacity
  0.02 or less or `visibility: hidden` or `collapse` is excluded, not hidden,
  when any of these holds: the box or an ancestor is a `nav`, or carries a
  role in `navigation`, `menu`, `menubar` (`CLOSED_NAV_ROLES`); the box or
  an ancestor is `inert`; the box or an ancestor's `id` is in the
  closed-controlled set (next); the box itself carries a role in `dialog`,
  `alertdialog`, `tabpanel` (`CLOSED_PANEL_ROLES`); the box itself carries a
  class token that names a closed container (`offcanvas`, `drawer`,
  `megamenu`, `submenu`, `dropdown`, `flyout`, `modal`, `tabpanel`,
  `tabpane`, the adjacent word pairs `off canvas`, `mega menu`, `sub menu`,
  or `content`, `panel`, `pane`, or `body` beside `tab`, `tabs`, or
  `accordion`); the box itself follows its trigger (the previous element
  sibling, or its first child where that wrapper is a heading or holds only
  the trigger, says `aria-expanded="false"`); the box itself is
  `position: fixed` and wholly left or right of the viewport (a parked
  drawer); the box itself is `position: fixed`, `visibility: hidden`, and
  covers the whole viewport (an overlay waiting to open), unless it holds
  the page (a `main`, an `h1`, or at least half the page's text); or the box
  or an ancestor is a drawer slid off the page (`slid_off_drawer`:
  `position: absolute` or `fixed`, a non-identity `transform` it declares a
  transition on, and wholly left or right of the viewport). A tab panel
  (role `tabpanel` or a tab class) that its own tab marks selected
  (`aria-controls` naming its id, or `aria-labelledby` naming the tab, with
  `aria-selected="true"` or `aria-expanded="true"`) is not closed by its own
  role or class; the other tests still apply.
- **Closed controlled ids** (`closed_controlled_ids`): the ids where every
  `[aria-controls]` trigger naming the id says `aria-expanded="false"` or
  `aria-selected="false"` and none says `true`.
- **Parked outside clip** (`parked_outside_clip` in
  `crates/core/src/browser/painted.rs`): the box is `position: absolute`,
  its rect is finite and at least 1 by 1 px, the capture reads it as clipped
  out (`unpainted_at_capture(dom, el, OwnOpacity::Toggled)` is `ClippedOut`),
  and walking up to 512 ancestors (stopping at the body and the document
  element) no clipping ancestor (a display that clips its overflow) has a
  zero extent on a clipped axis.
- **Opacity held by a scroll timeline** (`opacity_held_by_scroll_timeline`
  in `painted.rs`): an animation running on the box sets `opacity`, and one
  `animation-name` whose keyframes set `opacity` is paired, by position,
  with an `animation-timeline` entry that is `scroll(`, `view(`, or a named
  timeline (`--name`). When the computed `animation-timeline` is empty, a
  declaration in the page's style text whose enclosing selector matches the
  box and whose value is one of those timelines counts. The caller applies
  it only when the box is invisible by opacity — its `visibility` is not
  `hidden` or `collapse`.
- **Opacity animation shows** (`opacity_animation_shows` in `painted.rs`):
  an animation running on the box sets `opacity`; exactly one animation
  entry sets it; it runs on the document or auto timeline and is not paused;
  and a loop (`infinite`) has some keyframe opacity above 0.02, or a
  one-shot run ends above 0.02 and holds that frame (`fill: forwards` or
  `both`, a whole iteration count, delay plus duration at most 60 seconds,
  composition `replace`). The caller applies it only when the box is
  invisible by opacity — its `visibility` is not `hidden` or `collapse`.
- **Unstarted slider** (`unstarted_slider`): the box or one of its nearest
  6 ancestors carries a slider class (`slider`, `carousel`, `swiper`,
  `slick`, `splide`, `glide`, `flickity`, `slideshow`, `revslider`) and
  nothing in that slider shows text or a picture: no element in it has
  direct text that paints, and no `img`, `picture`, `video`, `canvas`, or
  `svg` (or element with a `background-image` url) at least 1 by 1 px and at
  least half the slider's width paints. Its text leaves both counts and is
  reported as a capture note.
- **Scroll probe** (`shown_when_scrolled_to`, `SCROLL_PROBE_MAX` is 8): when
  the share would report, the hidden roots holding the most text (at most 8)
  are asked whether they show once the page is scrolled to them. The browser
  scrolls each box's centre to the viewport's centre (through the scroll
  range of a `position: sticky` stage in half-viewport steps, when one holds
  it), waits a few frames, and reads whether the box is still at opacity
  0.02 or less or `visibility: hidden` or `collapse`. The whole probe stops
  after `SCROLL_PROBE_BUDGET_MS` (5000 ms), the page is scrolled back to the
  top, and a box not reached or not answered stays hidden. A shown root's
  text counts as shown, except text under a box inside it that still holds
  itself at opacity 0, which is asked on its own.

## 5. Result JSON

```json
{
  "check": "content-hidden-at-rest",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "error",
  "findings": [
    {
      "check": "content-hidden-at-rest",
      "severity": "error",
      "message": "60% of page text (180 of 300 chars) stays at opacity 0 / visibility hidden after reveal handlers ran (e.g. \"Sign up now and start reading\")",
      "selector": null,
      "file": null,
      "line": 0,
      "snippet": "Sign up now and start reading",
      "values": { "hiddenChars": 180, "totalChars": 300, "percent": 60 },
      "advisory": false
    }
  ],
  "inputs": { "hiddenChars": 180, "totalChars": 300 },
  "evidence": { "url": "https://example.com/" },
  "notes": []
}
```

## 6. Examples

Should flag. A long paragraph held at opacity 0 beside a short visible line.

```html
<style>.reveal { opacity: 0; }</style>
<p>Keep the whole first section hidden so the animation can fade it in
later, with more than two hundred characters of text that never shows at
rest, because the reveal script only runs after a click that a reader
might never make, and the page still ships all of it in the markup.</p>
<p>One short visible line.</p>
```

Should pass. The same text is visible by default and enhanced by script.

```html
<style>.reveal { opacity: 1; }</style>
<p>Keep the whole first section visible so a reader sees it at rest.</p>
```

Fixture: `tests/fixtures/antipatterns/content-hidden-at-rest.html`. The
detect golden reports no findings, because this check is browser-only.

Verified against: fixture `tests/fixtures/antipatterns/content-hidden-at-rest.html`; golden `tests/oracle/golden/detect-fixture-json-content-hidden-at-rest-html.json` (no finding, because the rule is browser-only).

## 7. Source fidelity

The Rust threshold is `content_hidden_reports` and
`check_content_hidden_at_rest` in `crates/core/src/checks/measures.rs`. The
measurement is `measure_hidden_text_dom` in
`crates/core/src/browser/page_checks.rs`. The runner entry is the
`content-hidden-at-rest` step in `crates/browser/src/lib.rs`. The JavaScript
original is `checks.mjs#checkContentHiddenAtRest` and
`checks.mjs#measureHiddenTextDOM`. No `JS-PARITY` note exists. The code is
embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `live` or `audit` verb.
With no runner, the runnable script below uses `playwright`. It loads the
page, waits for the reveal handlers, sums the direct text whose computed
`opacity` is at or below 0.02 or whose computed `visibility` is `hidden` or
`collapse`, and prints the `CheckResult`. It applies only the basic
exclusions: the excluded tags, an excluded ancestor, `display: none`, the
`hidden` attribute, `aria-hidden="true"`, and `content-visibility: hidden`.
It omits the named state detections — `closed_container`,
`parked_outside_clip`, `opacity_held_by_scroll_timeline`,
`opacity_animation_shows`, and `unstarted_slider` — and the scroll probe, so
a box those would exclude or show is judged by the plain opacity and
visibility rule. It therefore counts a closed menu or an unstarted slider as
hidden, and a scroll-linked or animation-driven reveal as hidden.

```javascript
#!/usr/bin/env node
// Fallback for content-hidden-at-rest. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

const EXCLUDE_TAGS = new Set([
  "script", "style", "noscript", "template", "title", "head", "meta",
  "link", "option", "optgroup", "select", "datalist", "dialog",
]);

// Only the basic exclusions. The named state detections (closed_container,
// parked_outside_clip, opacity_held_by_scroll_timeline,
// opacity_animation_shows, unstarted_slider) and the scroll probe are
// omitted, so such boxes are judged by the plain opacity/visibility rule.

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(1200);

  const measure = await page.evaluate((exclude) => {
    const state = new Map();
    const classify = (el) => {
      if (el === document.documentElement) return "visible";
      if (state.has(el)) return state.get(el);
      const tag = el.tagName.toLowerCase();
      const cs = getComputedStyle(el);
      let s;
      if (exclude.includes(tag)) {
        s = "excluded";
      } else if (classify(el.parentElement) === "excluded") {
        s = "excluded";
      } else if (cs.display === "none" || el.hidden ||
                 el.getAttribute("aria-hidden") === "true" ||
                 cs.contentVisibility === "hidden") {
        s = "excluded";
      } else if (classify(el.parentElement) === "invisible") {
        s = "invisible";
      } else if (parseFloat(cs.opacity) <= 0.02 ||
                 cs.visibility === "hidden" || cs.visibility === "collapse") {
        s = "invisible";
      } else {
        s = "visible";
      }
      state.set(el, s);
      return s;
    };

    let total = 0, hidden = 0;
    const hiddenTexts = [];
    for (const el of document.querySelectorAll("body *")) {
      const direct = Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .map((n) => n.textContent)
        .join(" ")
        .replace(/\s+/g, " ")
        .trim();
      if (!direct) continue;
      const s = classify(el);
      if (s === "excluded") continue;
      const len = direct.length;
      total += len;
      if (s === "invisible") {
        hidden += len;
        if (hiddenTexts.length < 3) hiddenTexts.push(direct.slice(0, 40));
      }
    }
    return { total, hidden, hiddenTexts };
  }, [...EXCLUDE_TAGS]);

  const { total, hidden, hiddenTexts } = measure;
  const fails = total >= 200 && hidden >= 150 && hidden / total > 0.3;
  const percent = total > 0 ? Math.round((hidden / total) * 100) : 0;
  const findings = fails ? [{
    check: "content-hidden-at-rest",
    severity: "error",
    message: `${percent}% of page text (${hidden} of ${total} chars) stays at opacity 0 / visibility hidden after reveal handlers ran${hiddenTexts[0] ? ` (e.g. "${hiddenTexts[0]}")` : ""}`,
    selector: null,
    file: null,
    line: 0,
    snippet: hiddenTexts[0] || null,
    values: { hiddenChars: hidden, totalChars: total, percent },
    advisory: false,
  }] : [];

  console.log(JSON.stringify({
    check: "content-hidden-at-rest",
    surface: "browser",
    target: process.argv[2] || "https://example.com/",
    status: fails ? "fail" : "pass",
    severity: "error",
    findings,
    inputs: { hiddenChars: hidden, totalChars: total },
    evidence: {},
    notes: [],
  }, null, 2));

  await browser.close();
})();
```

## 9. Limits

- A closed menu or accordion is expected to hide and is excluded, not a
  failure.
- A scroll-linked or timed opacity reveal counts as shown only for a box
  that is invisible by opacity, never for one at `visibility: hidden` or
  `collapse`.
- The measure is a snapshot after the reveal handlers; a later animation is
  not measured.
- A server or static read can never supply this input.
- The fallback omits the named state detections and the scroll probe; closed
  containers, parked drawers, animation-driven reveals, and unstarted
  sliders are judged by plain opacity and visibility.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkContentHiddenAtRest` and
`checks.mjs#measureHiddenTextDOM` are not in this checkout; the Rust port below
is the reference implementation. The scroll-probe block of
`measure_hidden_text_dom` (`crates/core/src/browser/page_checks.rs:3660-3698`)
asks up to 8 largest hidden roots whether they show when scrolled to, and
moves a shown root's text out of the hidden count.

```rust
// crates/core/src/browser/page_checks.rs:3191-3246
pub const SCROLL_PROBE_MAX: usize = 8;

const CLOSED_NAV_ROLES: &[&str] = &["navigation", "menu", "menubar"];

const CLOSED_PANEL_ROLES: &[&str] = &["dialog", "alertdialog", "tabpanel"];

fn class_words(token: &str) -> Vec<String> {
    // Split a class token at anything not a letter or digit and at each
    // lower-to-upper step, lowercased.
    /* ... */
}

fn closed_container_class(token: &str) -> bool {
    let words = class_words(token);
    let has = |w: &str| words.iter().any(|x| x == w);
    let pair = |a: &str, b: &str| words.windows(2).any(|p| p[0] == a && p[1] == b);
    if ["offcanvas", "drawer", "megamenu", "submenu", "dropdown", "flyout", "modal", "tabpanel", "tabpane"]
        .iter()
        .any(|w| has(w))
        || pair("off", "canvas")
        || pair("mega", "menu")
        || pair("sub", "menu")
    {
        return true;
    }
    let panel = ["content", "panel", "pane", "body"].iter().any(|w| has(w));
    panel && (has("tab") || has("tabs") || has("accordion"))
}
```

```rust
// crates/core/src/browser/painted.rs:2178-2194
pub(crate) fn opacity_animation_shows(dom: &dyn Dom, el: ElId) -> bool {
    if !opacity_in_motion(dom, el) {
        return false;
    }
    let Some(entry) = sole_opacity_entry(dom, el) else {
        return false;
    };
    if !(entry.timeline.is_empty() || entry.timeline == "auto") || entry.play_state == "paused" {
        return false;
    }
    if entry.iterations == "infinite" {
        return dom
            .keyframes(&entry.name)
            .is_some_and(|frames| frames.iter().filter_map(frame_opacity).any(|o| o > TRANSPARENT_FLOOR));
    }
    held_end_opacity(dom, &entry).is_some_and(|o| o > TRANSPARENT_FLOOR)
}
```

```rust
// crates/core/src/browser/painted.rs:2572-2600 (opacity_held_by_scroll_timeline,
// the computed animation-timeline path)
pub fn opacity_held_by_scroll_timeline(dom: &dyn Dom, el: ElId, style_text: &str) -> bool {
    if !opacity_in_motion(dom, el) {
        return false;
    }
    let fades = |name: &str| {
        dom.keyframes(name)
            .is_some_and(|frames| frames.iter().any(|f| f.decls.iter().any(|(p, _)| p == "opacity")))
    };
    let scroll_driven = |timeline: &str| {
        let timeline = js::to_lower_case(js::trim(timeline));
        timeline.starts_with("scroll(") || timeline.starts_with("view(") || timeline.starts_with("--")
    };
    let timelines = dom.style(el, "animationTimeline");
    if !js::trim(&timelines).is_empty() {
        let timelines: Vec<&str> = timelines.split(',').collect();
        return dom
            .style(el, "animationName")
            .split(',')
            .enumerate()
            .any(|(i, name)| {
                let name = js::trim(name);
                name != "none" && fades(name) && scroll_driven(timelines[i % timelines.len()])
            });
    }
    // Fallback: a declaration in `style_text` whose selector matches the box.
    /* ... */
}
```

```rust
// crates/core/src/browser/painted.rs:2748-2776
pub fn parked_outside_clip(dom: &dyn Dom, el: ElId) -> bool {
    if Placement::of(dom, el) != Placement::Absolute {
        return false;
    }
    let rect = dom.rect(el);
    if !rect.all_finite() || rect.width < 1.0 || rect.height < 1.0 {
        return false;
    }
    if unpainted_at_capture(dom, el, OwnOpacity::Toggled) != Some(Unpainted::ClippedOut) {
        return false;
    }
    const MAX_ANCESTORS: usize = 512;
    let mut cur = dom.parent(el);
    for _ in 0..MAX_ANCESTORS {
        let Some(p) = cur else { break };
        if Some(p) == dom.body() || Some(p) == dom.document_element() {
            break;
        }
        if clips_contents(&dom.style(p, "display")) {
            let (ox, oy) = overflow_axes(dom, p);
            let cr = dom.rect(p);
            if !cr.all_finite() || (clips(&ox) && cr.width < 1.0) || (clips(&oy) && cr.height < 1.0) {
                return false;
            }
        }
        cur = dom.parent(p);
    }
    true
}
```

```rust
// crates/core/src/browser/page_checks.rs:3156-3187 (unstarted_slider, trimmed)
fn unstarted_slider(dom: &dyn Dom, el: ElId, verdicts: &mut std::collections::HashMap<ElId, bool>) -> bool {
    let Some(slider) = ancestors_inclusive(dom, el).into_iter().take(SLIDER_MAX_DEPTH + 1).find(|a| slider_class(dom, *a))
    else {
        return false;
    };
    if let Some(v) = verdicts.get(&slider) {
        return *v;
    }
    let slider_width = dom.rect(slider).width;
    let shows = |e: ElId| {
        let pictured = || {
            let r = dom.rect(e);
            e != slider
                && r.width >= 1.0
                && r.height >= 1.0
                && (!(slider_width.is_finite() && slider_width > 0.0) || r.width >= 0.5 * slider_width)
                && (SLIDER_MEDIA_TAGS.contains(&tag_lower(dom, e).as_str())
                    || js::to_lower_case(&dom.style(e, "backgroundImage")).contains("url("))
        };
        (dom.direct_text_nodes(e).iter().any(|t| !js::trim(&collapse_ws(t)).is_empty()) && text_shows_within(dom, e, slider))
            || (pictured() && picture_shows_within(dom, e, slider))
    };
    let started =
        shows(slider) || dom.query_all(Some(slider), "*").unwrap_or_default().into_iter().any(shows);
    verdicts.insert(slider, !started);
    !started
}
```

```rust
// crates/browser/src/snapshot_engine.rs:82-147 (scroll probe, trimmed)
pub fn probe_shown_on_scroll(page: &mut Page<'_>, ids: &[ElId]) -> CdpResult<Vec<ScrollShown>> {
    // Scrolls each box's centre to the viewport's centre (through a sticky
    // stage's scroll range in half-viewport steps), waits a few frames, and
    // reads whether it is still at opacity 0.02 or less or
    // `visibility: hidden | collapse`; the page is scrolled back to the top.
    // The whole probe stops after SCROLL_PROBE_BUDGET_MS (5000 ms).
    /* ... */
}

pub const SCROLL_PROBE_BUDGET_MS: u64 = 5000;
```

```rust
// crates/core/src/checks/measures.rs:1049-1074
pub fn content_hidden_reports(total_chars: f64, hidden_chars: f64) -> bool {
    total_chars >= 200.0 && hidden_chars >= 150.0 && hidden_chars / total_chars > 0.3
}

pub fn check_content_hidden_at_rest(input: &ContentHiddenInput) -> Vec<Finding> {
    if !content_hidden_reports(input.total_chars, input.hidden_chars) {
        return vec![];
    }
    let share = input.hidden_chars / input.total_chars;
    let sample = match input.hidden_samples.first() {
        Some(s) => format!(" (e.g. \"{}\")", s),
        None => String::new(),
    };
    vec![Finding::new(
        "content-hidden-at-rest",
        format!(
            "{}% of page text ({} of {} chars) stays at opacity 0 / visibility hidden after reveal handlers ran{}",
            number_to_string(math_round(share * 100.0)),
            number_to_string(input.hidden_chars),
            number_to_string(input.total_chars),
            sample
        ),
    )]
}
```

```rust
// crates/core/src/browser/page_checks.rs:3070-3083
const HIDDEN_TEXT_EXCLUDE_TAGS: &[&str] = &[
    "script", "style", "noscript", "template", "title", "head", "meta", "link", "option",
    "optgroup", "select", "datalist", "dialog",
];

#[derive(Clone, Copy, PartialEq)]
enum HiddenState {
    Visible,
    Invisible,
    Excluded,
    Unstarted,
}
```

```rust
// crates/core/src/browser/page_checks.rs:3527-3658 (measure_hidden_text_dom,
// the state classification and the counting loop)
    fn state_of(
        dom: &dyn Dom,
        root: Option<ElId>,
        cache: &mut std::collections::HashMap<ElId, HiddenState>,
        closed_ids: &std::cell::OnceCell<std::collections::HashSet<String>>,
        style_text: &std::cell::OnceCell<String>,
        sliders: &mut std::collections::HashMap<ElId, bool>,
        el: Option<ElId>,
    ) -> HiddenState {
        let Some(el) = el else { return HiddenState::Visible };
        if Some(el) == root {
            return HiddenState::Visible;
        }
        if let Some(s) = cache.get(&el) {
            return *s;
        }
        let tag = tag_lower(dom, el);
        let state = if HIDDEN_TEXT_EXCLUDE_TAGS.contains(&tag.as_str()) {
            HiddenState::Excluded
        } else {
            let parent_state = state_of(dom, root, cache, closed_ids, style_text, sliders, dom.parent(el));
            if parent_state == HiddenState::Excluded {
                HiddenState::Excluded
            } else {
                let display = dom.style(el, "display");
                let cv = js::to_lower_case(&dom.style(el, "contentVisibility"));
                if display == "none"
                    || dom.hidden_prop(el)
                    || dom.attr(el, "aria-hidden").as_deref() == Some("true")
                    || cv == "hidden"
                {
                    HiddenState::Excluded
                } else if parent_state == HiddenState::Unstarted {
                    HiddenState::Unstarted
                } else if parent_state == HiddenState::Invisible {
                    HiddenState::Invisible
                } else if pf0(&dom.style(el, "opacity")) <= 0.02
                    || HIDDEN_VIS_RE.is_match(&dom.style(el, "visibility"))
                {
                    let by_visibility = HIDDEN_VIS_RE.is_match(&dom.style(el, "visibility"));
                    if closed_container(dom, el, closed_ids.get_or_init(|| closed_controlled_ids(dom))) {
                        HiddenState::Excluded
                    } else if super::painted::parked_outside_clip(dom, el) {
                        HiddenState::Excluded
                    } else if !by_visibility
                        && dom.running_animation_properties(el).is_some_and(|p| !p.is_empty())
                        && super::painted::opacity_held_by_scroll_timeline(
                            dom,
                            el,
                            style_text.get_or_init(|| page_style_text(dom)),
                        )
                    {
                        HiddenState::Visible
                    } else if !by_visibility && super::painted::opacity_animation_shows(dom, el) {
                        HiddenState::Visible
                    } else if unstarted_slider(dom, el, sliders) {
                        HiddenState::Unstarted
                    } else {
                        HiddenState::Invisible
                    }
                } else {
                    HiddenState::Visible
                }
            }
        };
        cache.insert(el, state);
        state
    }

    let mut total_chars = 0.0f64;
    let mut hidden_chars = 0.0f64;
    let mut unstarted_slider_chars = 0.0f64;
    let mut unstarted_slider_samples: Vec<String> = Vec::new();
    let mut hidden_els: Vec<(ElId, ElId, f64)> = Vec::new();
    let mut hidden_roots: Vec<(ElId, f64)> = Vec::new();
    for el in dom.query_all(None, "body *").unwrap_or_default() {
        let mut len = 0usize;
        for t in dom.direct_text_nodes(el) {
            len += utf16_len(js::trim(&collapse_ws(&t)));
        }
        if len == 0 {
            continue;
        }
        let state = state_of(dom, root, &mut cache, &closed_ids, &style_text, &mut sliders, Some(el));
        match state {
            HiddenState::Excluded => continue,
            HiddenState::Unstarted => {
                unstarted_slider_chars += len as f64;
                if unstarted_slider_samples.len() < 3 {
                    let text = slice_utf16_prefix(js::trim(&collapse_ws(&dom.text_content(el))), 40);
                    if !text.is_empty() {
                        unstarted_slider_samples.push(text);
                    }
                }
                continue;
            }
            _ => {}
        }
        total_chars += len as f64;
        if state == HiddenState::Invisible {
            hidden_chars += len as f64;
            let mut start = el;
            while let Some(p) = dom.parent(start) {
                if cache.get(&p) != Some(&HiddenState::Invisible) {
                    break;
                }
                start = p;
            }
            hidden_els.push((el, start, len as f64));
            match hidden_roots.iter_mut().find(|(r, _)| *r == start) {
                Some((_, chars)) => *chars += len as f64,
                None => hidden_roots.push((start, len as f64)),
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/measures.rs`,
`crates/core/src/browser/page_checks.rs`, `crates/browser/src/lib.rs`.
