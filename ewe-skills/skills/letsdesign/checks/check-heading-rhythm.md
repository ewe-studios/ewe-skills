---
id: heading-rhythm
name: Heading crowded against the previous block
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/page_checks.rs
  adapters: crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/heading-rhythm.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Heading crowded against the previous block

## 1. The law

A heading binds to the content it introduces, so the rendered space above it
should exceed the space below it.

The check flags a heading when the space above it is clearly smaller than the
space below it, or when the two gaps are even but the block above ends in
running prose. In both cases the heading reads as if it captions the previous
block.

The category is `quality`. The severity is `warning`. The check matters
because generated pages often use one uniform margin, which glues every
section to the one before it.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `headingTag` | string | The heading tag. Only `h2`, `h3`, `h4` qualify. |
| `headingText` | string | The heading text, trimmed. |
| `rect` | rectangle, px | The heading's rendered box. |
| `above` | number, px | The gap from the block above to the heading top. |
| `below` | number, px | The gap from the heading bottom to the block below. |
| `aboveBlock` | element | The block whose bottom edge sets the `above` gap. |
| `textSize` | number, px | The page body text size the heading sits against. |

The check is layout-only. It reads rendered boxes and gaps. A surface that
lays out nothing cannot supply them.

## 3. Extraction

### 3.1 Live server

The server surface cannot prove layout. It can supply the document and the
declared margins, but not the rendered gaps. Return `status: "unknown"` for
this check on the server surface, with the reason in `notes`.

### 3.2 Live browser

Read the DOM and layout through the browser API. For each `h2`, `h3`, `h4`,
read its rectangle. Measure the gap to the nearest laid-out block above and
below. The browser engine uses `edge_above` and `edge_below`, which step past
spacers. It folds an eyebrow into the heading's own cluster through
`cluster_top`. It reads `rhythm_ends_in_prose` on the block above for the
even-gap test.

### 3.3 HTML or SVG file

A parsed file has no layout. The static engine lays out nothing, so this
check never reports from an HTML or SVG file. Return `status: "unknown"` and
say that layout is missing.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: declared padding above and below a heading.
SwiftUI `padding`, UIKit constraints, Jetpack Compose `Modifier.padding`, and
React Native `StyleSheet` margins can show the declared gaps. A declared gap
is not a rendered gap, and the native source cannot prove which block the
heading binds to. A source read can raise a candidate, not a finding. Point
to `../guidance/mobile-extraction.md`.

## 4. Evaluation

The source function is `check_heading_rhythm_dom` in
`crates/core/src/browser/page_checks.rs`. It runs the gates below.

1. The heading tag is `h2`, `h3`, or `h4`.
2. The heading is visible in flow, not inside a `blockquote` or `q`, not a
   run-in heading, and painted at capture.
3. The heading text is at least 3 UTF-16 code units.
4. The heading does not draw its own top boundary.
5. The gap below is at least 6px and at most `MAX_BELOW_PX`.
6. The heading is not inside a card shorter than `CARD_EXEMPT_HEIGHT`.

Then the check classifies the heading.

Crowded:

```
above < below * 0.75 and (below - above) >= MIN_DEFICIT_PX
```

Even under prose:

```
not crowded
and above <= below + RHYTHM_EVEN_SLACK_PX
and the block above ends in running prose
```

Running prose means the text that closes the block above has at least 80
characters on at least 2 rendered lines, is set no larger than 1.25 times the
body text size, and spans at least half the heading's width.

A block above that separates the heading (a rule, a frame, a media box, or
another heading) keeps the heading from the test. The page rule reports only
when at least `MIN_VIOLATIONS` headings qualify.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `MIN_VIOLATIONS` | 2 | Minimum crowded headings to report. |
| `MAX_BELOW_PX` | 160.0 | Maximum gap below, in px. |
| `MIN_DEFICIT_PX` | 12.0 | Minimum deficit, in px. |
| crowded ratio | 0.75 | Above must be under this share of below. |
| `RHYTHM_EVEN_SLACK_PX` | 0.5 | Even-gap slack, in px. |
| below floor | 6.0 | Minimum gap below, in px. |
| `CARD_EXEMPT_HEIGHT` | 200.0 | Card height under which a heading is exempt, in px. |
| prose minimum | 80 chars, 2 lines | Running-prose definition. |
| prose size ratio | 1.25 | Maximum prose size over body text. |
| prose width share | 0.5 | Minimum prose width over heading width. |

The finding message is
`{tag} "{text}" has {above}px above vs {below}px below - it reads as bound to
the block above ({n} headings on page)`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: rendered boxes of h2-h4"] --> B["Inputs: above gap, below gap, prose above"]
  B --> C["Law: two or more headings crowded against the block above"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

1. Collect every `h2`, `h3`, and `h4` that is visible in flow. Skip a heading
   inside a `blockquote` or `q`, a run-in heading, an unpainted heading, a
   heading with text under 3 UTF-16 code units, a heading that draws its own
   top rule or band, and a heading inside a card shorter than
   `CARD_EXEMPT_HEIGHT` (200 px).
2. Measure the gap below: from the heading's bottom to the nearest laid-out
   block below, stepping past spacers. Skip when `below < 6` or
   `below > MAX_BELOW_PX` (160).
3. Fold the eyebrow cluster: a line above that touches the heading (a gap of
   2 px or less) at no larger a size is the heading's subtitle; an eyebrow
   within 28 px folds in, and one up to 64 px folds in when it opens the
   group and sits closer to the heading than the heading sits to its own
   content. The cluster top is the top of the folded line.
4. Measure the gap above: from the bottom of the nearest block above to the
   cluster top. Empty spacers count as gap.
5. Read `textSize` as the larger of the body font size and the size of the
   text the heading introduces.
6. Classify the heading.
   - Crowded: `above < below * 0.75` and `below - above >= MIN_DEFICIT_PX`
     (12).
   - Even under prose: not crowded, `above <= below + RHYTHM_EVEN_SLACK_PX`
     (0.5), and the block above ends in running prose (at least 80
     characters on at least 2 rendered lines, set no larger than 1.25 times
     the body text, spanning at least half the heading's width, and not a
     heading).
7. A candidate qualifies when it is crowded, or even under prose, and the
   block above does not separate the heading (a rule, a frame, a media box,
   or another heading).
8. Report only when at least `MIN_VIOLATIONS` (2) candidates qualify. Each
   qualifying heading reports one finding. Tie-break: a single crowded
   heading never reports.

The message is
`{tag} "{text}" has {above}px above vs {below}px below - it reads as bound to
the block above ({n} headings on page)`.

## 5. Result JSON

```json
{
  "check": "heading-rhythm",
  "surface": "browser",
  "target": "https://example.com/docs",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "heading-rhythm",
      "severity": "warning",
      "message": "h2 \"Pricing\" has 8px above vs 40px below - it reads as bound to the block above (2 headings on page)",
      "selector": "h2",
      "file": null,
      "line": 0,
      "snippet": "Pricing",
      "values": {
        "abovePx": 8,
        "belowPx": 40,
        "headingsOnPage": 2
      },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/heading-rhythm.html` is browser-only, so the
static golden file has no heading-rhythm finding. Its only entry is one
incidental cramped-padding finding. Two headings that each sit much closer to
the block above than to their own content charge the page.

```html
<style>
  h2 { margin: 8px 0 40px; }
</style>
<p>An earlier paragraph of running text.</p>
<h2>Pricing</h2>
<p>The pricing details.</p>
<h2>Teams</h2>
```

Each heading has 8px above and 40px below. The deficit is 32px, at least
12px, and the above gap is under 75 percent of the below gap. With two
crowded headings the page rule reports.

Should pass. The same fixture holds pass cases: a heading with more space
above than below, and a heading inside a short card.

```html
<style>
  h2 { margin: 48px 0 16px; }
</style>
<p>An earlier paragraph.</p>
<h2>Pricing</h2>
<p>The pricing details.</p>
```

The space above exceeds the space below. It passes.

Verified against: fixture `tests/fixtures/antipatterns/heading-rhythm.html`; its detect golden has no heading-rhythm finding because the rule is browser-only, and it reports one incidental cramped-padding finding.

## 7. Source fidelity

The pure law is `check_heading_rhythm_dom` in
`crates/core/src/browser/page_checks.rs`. Its helpers `edge_below`,
`edge_above`, `cluster_top`, `rhythm_ends_in_prose`,
`rhythm_block_separates`, and `inside_small_card` live in the same file. The
paint gate that drops hidden headings is in `crates/core/src/browser/painted.rs`.
The source has no static twin: the rule is layout-only. The code is embedded
in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
this Node script uses `playwright` to measure the gap to the nearest block
above and below each heading and applies the crowded test and the page
minimum. It does not reproduce the eyebrow fold, the spacer walk, or the
running-prose test, so the even-gap form is not reproduced.

```javascript
// heading-rhythm-fallback.mjs — run: node heading-rhythm-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered gaps for the
// crowded form only. It does not reproduce the eyebrow fold, the spacer walk,
// or the running-prose test behind the even-gap form.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const box = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === "none") return null;
    const r = el.getBoundingClientRect();
    return r.width >= 1 && r.height >= 1 ? r : null;
  };
  const prevBox = (el) => {
    let s = el.previousElementSibling;
    while (s) { const r = box(s); if (r) return r; s = s.previousElementSibling; }
    return null;
  };
  const nextBox = (el) => {
    let s = el.nextElementSibling;
    while (s) { const r = box(s); if (r) return r; s = s.nextElementSibling; }
    return null;
  };
  const candidates = [];
  for (const h of document.querySelectorAll("h2, h3, h4")) {
    if (!box(h)) continue;
    const text = h.textContent.trim();
    if (text.length < 3) continue;
    const rect = h.getBoundingClientRect();
    const next = nextBox(h);
    if (!next) continue;
    const below = Math.max(0, next.top - rect.bottom);
    if (below < 6 || below > 160) continue;
    const prev = prevBox(h);
    if (!prev) continue;
    const above = Math.max(0, rect.top - prev.bottom);
    const crowded = above < below * 0.75 && (below - above) >= 12;
    if (crowded) candidates.push({ tag: h.tagName.toLowerCase(), text: text.slice(0, 60), above, below });
  }
  if (candidates.length < 2) return [];
  return candidates.map((c) => ({
    check: "heading-rhythm",
    severity: "warning",
    message: `${c.tag} "${c.text}" has ${Math.round(c.above)}px above vs ${Math.round(c.below)}px below — it reads as bound to the block above (${candidates.length} headings on page)`,
    selector: c.tag,
    file: null, line: 0, snippet: c.text,
    values: { abovePx: Math.round(c.above), belowPx: Math.round(c.below), headingsOnPage: candidates.length },
    advisory: false,
  }));
});

console.log(JSON.stringify({
  check: "heading-rhythm", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- The check needs at least two qualifying headings. A single crowded heading
  does not report.
- The eyebrow fold is capped at 64px. A label farther off is read as a
  separate block.
- A heading inside a card shorter than 200px is exempt.
- A heading with a drawn top rule or band is exempt.
- The even-gap test needs the block above to end in running prose; a short
  closing line keeps the heading out of that test.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

The geometry helpers in `crates/core/src/browser/page_checks.rs` measure the
gaps: `edge_below` finds the nearest laid-out block below (stepping past
spacers), `cluster_top` folds an eyebrow into the heading's cluster,
`edge_above` finds the block above and its content bottom,
`rhythm_ends_in_prose` decides the running-prose test, and
`rhythm_block_separates` decides whether the block above separates the
heading. The decisive classification and the page gate follow.

```rust
// crates/core/src/browser/page_checks.rs:2314-2318 (constants), 2559-2657 (classification)
    const MIN_VIOLATIONS: usize = 2;
    const CARD_EXEMPT_HEIGHT: f64 = 200.0;
    const MAX_BELOW_PX: f64 = 160.0;
    const MIN_DEFICIT_PX: f64 = 12.0;
    let body = dom.body();

    // … the helper closures is_visible_flow, previous_box, cluster_top,
    // edge_above, edge_below and inside_small_card are defined here (see the
    // note above the block) …

    struct Cand {
        el: ElId,
        tag: String,
        text: String,
        above: f64,
        below: f64,
    }
    let mut candidates: Vec<Cand> = Vec::new();
    for h in dom.query_all(None, "h2, h3, h4").unwrap_or_default() {
        if !is_visible_flow(h) {
            continue;
        }
        if closest_or_none(dom, h, "blockquote, q").is_some() {
            continue;
        }
        if heading_runs_in(dom, h) {
            continue;
        }
        if super::painted::unpainted_for(dom, h, super::painted::PaintGate::Text).is_some() {
            continue;
        }
        let text = collapse_ws(js::trim(&dom.text_content(h)));
        if utf16_len(&text) < 3 {
            continue;
        }
        let rect = dom.rect(h);
        if has_own_top_boundary(h) {
            continue;
        }
        let Some((below_top, below_el)) = edge_below(h, &rect) else { continue };
        let text_size = math_max(
            body.map_or(16.0, |b| rhythm_font_size(dom, b)),
            rhythm_text_size(dom, below_el),
        );
        let (top_el, top) = cluster_top(h, &rect, text_size, below_top - rect.bottom);
        let Some((above_bottom, above_el)) = edge_above(h, top_el, top, &rect) else { continue };
        if inside_small_card(h) {
            continue;
        }
        let above = math_max(0.0, top - above_bottom);
        let below = math_max(0.0, below_top - rect.bottom);
        if below < 6.0 || below > MAX_BELOW_PX {
            continue;
        }
        let crowded = above < below * 0.75 && below - above >= MIN_DEFICIT_PX;
        let even_under_prose = !crowded
            && above <= below + RHYTHM_EVEN_SLACK_PX
            && rhythm_ends_in_prose(dom, above_el, h, text_size);
        if (crowded || even_under_prose) && !rhythm_block_separates(dom, above_el) {
            candidates.push(Cand {
                el: h,
                tag: tag_lower(dom, h),
                text: slice_utf16_prefix(&text, 60),
                above,
                below,
            });
        }
    }

    if candidates.len() < MIN_VIOLATIONS {
        return Vec::new();
    }
    let n = candidates.len();
    candidates
        .into_iter()
        .map(|c| ElFinding {
            el: Some(c.el),
            finding: BrowserFinding::new(
                "heading-rhythm",
                format!(
                    "{} \"{}\" has {}px above vs {}px below — it reads as bound to the block above ({} headings on page)",
                    c.tag,
                    c.text,
                    number_to_string(math_round(c.above)),
                    number_to_string(math_round(c.below)),
                    n
                ),
            ),
        })
        .collect()
```

The three module-level constants the classification reads:

```rust
// crates/core/src/browser/page_checks.rs:2187, 2261, 2264
const RHYTHM_EVEN_SLACK_PX: f64 = 0.5;
const RHYTHM_EYEBROW_FOLD_MAX_PX: f64 = 64.0;
const RHYTHM_TOUCH_GAP_PX: f64 = 2.0;
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/page_checks.rs`,
`crates/core/src/browser/painted.rs`.
