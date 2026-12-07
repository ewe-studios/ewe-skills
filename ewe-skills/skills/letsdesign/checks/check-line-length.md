---
id: line-length
name: Line length too long
category: quality
severity: warning
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs, crates/core/src/browser/painted.rs
  adapters: crates/foundation/src/browser/mod.rs, crates/foundation/src/css/measures.rs
  fixtures: tests/fixtures/antipatterns/line-length.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Line length too long

## 1. The law

Text lines wider than about 80 characters are hard to read.

The check measures the rendered lines of a block of running prose and charges
when more than one of them runs long. The eye loses its place tracking back
to the start of the next line, so one long line and a short tail is not
enough. It takes a column of long lines.

The category is `quality`. The severity is `warning`. The check matters
because a long measure is the most common reading-comfort failure in
generated layouts.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tag` | string | The element tag. |
| `textLen` | number | The rendered text length in characters. |
| `rect.width` | number, px | The rendered width of the block. |
| `lineWidths` | array of px | One rendered width per line box, top to bottom. |
| `renderedLen` | number | The rendered character count that the line widths cover. |
| `lineMax` | number | The maximum line length in characters. Default 80. |

The check is layout-only. It reads the rendered line boxes. A surface that
lays out nothing cannot supply them.

## 3. Extraction

### 3.1 Live server

The server surface cannot prove layout. It can supply the text and a declared
`max-width`, but not the rendered line widths. Return `status: "unknown"` for
this check on the server surface, with the reason in `notes`.

### 3.2 Live browser

Read the DOM and layout through the browser API. For each element, read
`getComputedStyle`, the element rectangle, and the line boxes. The browser
engine reads the line rects through `text_line_rects`, one rectangle per line
box. The line widths come from those rectangles. The rendered text length
comes from `rendered_text_len`. The config default reads
`window.__IMPECCABLE_CONFIG__.lineLengthMax || 80`.

### 3.3 HTML or SVG file

A parsed file has no layout. The static engine lays out nothing, so this
check never reports from an HTML or SVG file. Return `status: "unknown"` and
say that layout is missing.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a declared text measure is not a rendered
line count. A SwiftUI or UIKit declared width, a Jetpack Compose `Modifier`
width, or a React Native `StyleSheet` width cannot prove how many characters
rendered per line. A source read cannot prove rendered line length, so the
check cannot run from source alone. Return `status: "unknown"` for the native
surfaces and say that a rendered run is required. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The source function is the line-length block in `check_quality`, in
`crates/core/src/browser/quality.rs`. It runs the gates below.

1. The element has direct text, or it is a `p`, `li`, `dd`, or `blockquote`
   that holds only phrasing content.
2. The element is a reading block: a quality text tag (`p`, `li`, `td`, `th`,
   `dd`, `blockquote`, `figcaption`), or a prose block (a `div`, `section`,
   `article`, `aside`, or `main` with direct text, block display, not
   preformatted, only phrasing content, and not in a control or a link).
3. The rectangle width is greater than 0.
4. The rendered text length is greater than `lineMax`.
5. The line widths exist and sum to more than 0.
6. The per-line character count is estimated as
   `renderedLen * width / totalWidth`. This proportion of the rendered
   character count by width share is the authoritative estimate.
   `chars_per_line` (`width / (fontSize * 0.5)`) is the justify check's
   estimator and is not used here.
7. A line is long when its estimated count is greater than `lineMax + 5`.
8. The check charges when at least 2 lines are long.

The message prints the longest line's estimated count, the number of long
lines, the number of rendered lines, and the aim: `aim for <80`.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `lineMax` default | 80.0 | Characters per line before a line is long. |
| long-line overage | +5.0 | A line is long only past 85 characters. |
| long lines minimum | 2 | Rendered lines that must run long to charge. |
| `LEADING_DISPLAY_TYPE_PX` | 24.0 | Display size: a prose block is read only under this font size. |

The config key `lineLengthMax` in `window.__IMPECCABLE_CONFIG__` overrides
the default. The registry text names a 65ch to 75ch `max-width` as the fix.

Severity is `warning` by default. `fine_print_hit` in
`crates/core/src/browser/quality.rs` then demotes or drops it by the
element's fine-print tier (`FinePrint` in
`crates/core/src/checks/text_context.rs`). The tier is `fine_print_dom(dom,
el)` (the browser wrapper for `fine_print`): the text is set under
`FINE_PRINT_MAX_PX` (15 px) and is neither a heading nor a label, nor beside
or inside a form control. Not a heading: the element's tag is none of `h1`
to `h6` and its role is not `heading`; and, walking up the ancestor chain
until a frame-stop tag (`html`, `body`, `main`), no ancestor is a heading or
a `label`. Not a label or beside or inside a form control: no ancestor in
that walk is a `label`; no child is a control (`input`, `select`,
`textarea`, `button`); and the previous or next sibling is not a checkbox or
radio input, nor a sibling with no text of its own that wraps a checkbox or
radio within 3 levels. Within the element or up to
`FINE_PRINT_MARKER_DEPTH` (3) levels up, a `small` tag or a class or id
marker names it:

- `LEGAL_BLOCK_MARKERS` (`legal`, `fineprint`, `fine-print`, `smallprint`,
  `small-print`, `disclaimer`, `footnote`), plus `LEGAL_PLURAL_ONLY`
  (`disclosure` in the plural, `disclosures`): exempt tier.
- `FINE_PRINT_MARKERS` (`legal`, `copyright`, `fineprint`, `fine-print`,
  `smallprint`, `small-print`, `disclaimer`, `disclosure`, `footnote`,
  `terms`): advisory tier.

Seven markers — `legal`, `fineprint`, `fine-print`, `smallprint`,
`small-print`, `disclaimer`, `footnote` — sit in both lists. The legal-block
markers are tested first and win. A class or id token that matches a
legal-block marker, or the plural of `disclosure`, makes the tier Exempt; the
fine-print markers are read only when no legal-block marker matches in that
token, and an Exempt marker anywhere in reach wins over an advisory one. An
Exempt box is then demoted to advisory when the marked box is a disclosure
widget (`details`, `summary`, or a control with `aria-expanded`), or when the
element's text is a legal-page body: the outermost legal-marked box sits
under no `footer` or `role="contentinfo"`, holds at least
`LEGAL_PAGE_MIN_CHARS` (2000) visible characters, and holds at least half the
page's text. A block that opens with a footnote mark (`*`, `†`, `‡`, `§`, a
superscript digit) is advisory when no marker or `small` tag tiers it first.

`fine_print_hit(hit)` drops the finding when the tier is `Exempt`, keeps it
but demotes to advisory when the tier is `Advisory`, and keeps it unchanged
when the tier is `No`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: rendered line boxes"] --> B["Inputs: line widths, text length, lineMax"]
  B --> C["Law: two or more lines past 85 characters"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

Inputs: `tag` (string), `textLen` (number), `rect.width` (px), `lineWidths`
(array of px), `renderedLen` (number), `lineMax` (number, default 80).

1. The element counts when it has direct text, or when `tag` is `p`, `li`,
   `dd`, or `blockquote` and it holds only phrasing content.
2. The element is a reading block when `tag` is `p`, `li`, `td`, `th`, `dd`,
   `blockquote`, or `figcaption`; or when `tag` is `div`, `section`,
   `article`, `aside`, or `main` with direct text, block or `flow-root`
   display, not preformatted text, only phrasing content, font size under
   `LEADING_DISPLAY_TYPE_PX` (24 px), and not inside a control or a link.
3. `rect.width` must be above 0. `textLen` must be above `lineMax`.
4. Drop the line rects whose centre point falls inside a `ul`, `ol`, `dl`, or
   `menu` child block (a nested list is measured on its own), and subtract
   those blocks' rendered text from `renderedLen`. `lineWidths` must then
   exist and sum above 0. A block that reported no line boxes is not
   measured.
5. `totalWidth` is the sum of `lineWidths`. The characters on one line of
   width `w` are estimated as `renderedLen * w / totalWidth`.
6. A line is long when its estimated count is above `lineMax + 5` (above 85
   with the default).
7. Charge when at least 2 lines are long. One long line and a short tail is
   a sentence that wrapped once, not a column.
8. The message prints the longest line's estimated count rounded, the number
   of long lines, the number of rendered lines, and `aim for <lineMax>`.
9. `fine_print_hit` adjusts the finding by the element's fine-print tier
   (`fine_print_dom(dom, el)`): Exempt drops the finding, Advisory keeps it
   but demotes it to advisory, and No keeps it unchanged.

The config key `lineLengthMax` replaces the default 80 when it is a
non-zero value. Pass: steps 1 to 7 do not all hold, or step 9 drops the
finding. Fail: steps 1 to 7 hold and step 9 keeps the finding, severity
warning; a tier of Advisory sets `advisory: true`.

## 5. Result JSON

```json
{
  "check": "line-length",
  "surface": "browser",
  "target": "https://example.com/article",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "line-length",
      "severity": "warning",
      "message": "~103 chars on 2 of 3 rendered lines (aim for <80)",
      "selector": "p",
      "file": null,
      "line": 0,
      "snippet": null,
      "values": {
        "longestChars": 103,
        "longLines": 2,
        "renderedLines": 3,
        "lineMax": 80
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
`tests/fixtures/antipatterns/line-length.html` is browser-only, so the static
golden file is empty. A paragraph that renders three lines, two of them past
85 characters, charges. The source test at
`crates/core/src/browser/quality.rs` pins the message
`~103 chars on 2 of 3 rendered lines (aim for <80)`.

```html
<p style="width: 1180px; font-size: 16px;">
  A paragraph long enough that its lines run far past eighty characters each,
  and a second line that also runs far past eighty characters, so the column
  is too wide to read.
</p>
```

Should pass. The same test module pins these pass cases:

- one long line and a short tail,
- a centred block,
- no recorded lines,
- a third of the glyphs on a line,
- an intro block that resolves to a normal measure.

```html
<p style="width: 400px; font-size: 16px;">
  A paragraph whose lines stay near a comfortable measure.
</p>
```

Verified against: fixture `tests/fixtures/antipatterns/line-length.html`; its detect golden has no line-length finding because the rule is browser-only.

## 7. Source fidelity

The pure law is the line-length block of `check_quality` in
`crates/core/src/browser/quality.rs`. The line widths come from
`own_line_widths` in the same file, and the per-line estimate is the
width-share proportion of the rendered character count,
`rendered_len * width / total_width`, computed inline in `check_quality`.
The config default is `BrowserConfig::line_max` in
`crates/foundation/src/browser/mod.rs`, which reads
`(window.__IMPECCABLE_CONFIG__?.lineLengthMax) || 80`. The paint gates that
drop hidden text are in `crates/core/src/browser/painted.rs`
(`PAINT_GATED_TEXT_RULES` and `PAINT_GATED_COVERED_RULES`). The code is
embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
the runnable script below uses `playwright`. For each block it reads the
text, the width, and the line boxes through `Range.getClientRects()`, applies
the estimate and the two-line minimum, and prints the `CheckResult`. It drops
the line rects whose centre falls inside a nested `ul`, `ol`, `dl`, or `menu`
block and subtracts that block's text, and it reads the configured
`lineLengthMax` for both the gate and the aim. The probe cannot prove reading
comfort; it proves the rendered measure and the line count.

```javascript
#!/usr/bin/env node
// Fallback for line-length. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(250);

  const lineMax = await page.evaluate(() => {
    const cfg = window.__IMPECCABLE_CONFIG__;
    const v = cfg && cfg.lineLengthMax;
    return v && v !== 0 ? Number(v) || 80 : 80;
  });

  const blocks = await page.evaluate((lineMax) => {
    const QUALITY_TAGS = new Set(["p", "li", "td", "th", "dd", "blockquote", "figcaption"]);
    const PROSE_TAGS = new Set(["div", "section", "article", "aside", "main"]);
    const LINE_PROSE = new Set(["p", "li", "dd", "blockquote"]);
    const SKIP = "a, button, label, summary, select, textarea, [role=\"button\"], [role=\"link\"], [role=\"tab\"], [role=\"menuitem\"], [role=\"option\"], [contenteditable]";

    const directText = (el) =>
      Array.from(el.childNodes)
        .filter((n) => n.nodeType === Node.TEXT_NODE)
        .map((n) => n.textContent).join(" ").replace(/\s+/g, " ").trim();

    const renderedLen = (el) => el.innerText ? el.innerText.replace(/\s+/g, " ").trim().length : 0;

    const lineWidths = (el) => {
      const range = document.createRange();
      const textNodes = [];
      const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
      while (walk.nextNode()) textNodes.push(walk.currentNode);
      if (!textNodes.length) return { widths: [], len: renderedLen(el) };
      range.setStart(textNodes[0], 0);
      const last = textNodes[textNodes.length - 1];
      range.setEnd(last, last.length);
      const rects = Array.from(range.getClientRects()).filter((r) => r.width > 0 && r.height > 0);
      // A nested list's lines are measured on their own: drop the line rects
      // whose centre falls inside a ul/ol/dl/menu child block and subtract
      // those blocks' rendered text.
      const blocks = Array.from(el.children)
        .filter((c) => ["ul", "ol", "dl", "menu"].includes(c.tagName.toLowerCase()));
      const inside = (r) => blocks.some((b) => {
        const br = b.getBoundingClientRect();
        const x = r.left + r.width / 2, y = r.top + r.height / 2;
        return x >= br.left && x <= br.right && y >= br.top && y <= br.bottom;
      });
      const widths = rects.filter((r) => !inside(r)).map((r) => r.width);
      const theirs = blocks.reduce((a, b) => a + renderedLen(b), 0);
      return { widths, len: Math.max(0, renderedLen(el) - theirs) };
    };

    const out = [];
    for (const el of document.querySelectorAll("body *")) {
      const tag = el.tagName.toLowerCase();
      const cs = getComputedStyle(el);
      const direct = directText(el);
      const hasDirectText = direct.length > 0;
      const textLen = renderedLen(el);
      const rect = el.getBoundingClientRect();
      const proseInPhrasing = !hasDirectText && LINE_PROSE.has(tag) &&
        Array.from(el.children).every((c) => ["span", "i", "b", "em", "strong", "small", "code", "sub", "sup", "mark", "a"].includes(c.tagName.toLowerCase()));
      const proseBlock = !QUALITY_TAGS.has(tag) && PROSE_TAGS.has(tag) && hasDirectText &&
        (cs.display === "block" || cs.display === "flow-root") &&
        !cs.whiteSpace.startsWith("pre") &&
        parseFloat(cs.fontSize) < 24 &&
        Array.from(el.children).every((c) => ["span", "i", "b", "em", "strong", "small", "code", "sub", "sup", "mark", "a"].includes(c.tagName.toLowerCase())) &&
        !el.closest(SKIP);
      const readingBlock = QUALITY_TAGS.has(tag) || proseBlock;
      if (!(hasDirectText || proseInPhrasing) || !readingBlock) continue;
      if (!(rect.width > 0) || !(textLen > lineMax)) continue;
      const { widths, len: rendered } = lineWidths(el);
      const total = widths.reduce((a, b) => a + b, 0);
      if (total <= 0) continue;
      const over = lineMax + 5;
      const chars = (w) => rendered * w / total;
      const long = widths.filter((w) => chars(w) > over).length;
      if (long < 2) continue;
      const longest = Math.max(...widths);
      out.push({
        selector: tag,
        longestChars: Math.round(chars(longest)),
        longLines: long,
        renderedLines: widths.length,
      });
    }
    return out;
  }, lineMax);

  const findings = blocks.map((b) => ({
    check: "line-length",
    severity: "warning",
    message: `~${b.longestChars} chars on ${b.longLines} of ${b.renderedLines} rendered lines (aim for <${lineMax})`,
    selector: b.selector,
    file: null,
    line: 0,
    snippet: null,
    values: { longestChars: b.longestChars, longLines: b.longLines, renderedLines: b.renderedLines, lineMax },
    advisory: false,
  }));

  console.log(JSON.stringify({
    check: "line-length",
    surface: "browser",
    target: process.argv[2] || "https://example.com/",
    status: findings.length ? "fail" : "pass",
    severity: "warning",
    findings,
    inputs: {},
    evidence: {},
    notes: [],
  }, null, 2));

  await browser.close();
})();
```

## 9. Limits

- The per-line character count is an estimate from widths, not a true glyph
  count. The source names it an estimate.
- A block whose lines the capture did not record is not measured.
- Text under a fixed overlay is dropped by the paint gates, so covered text
  is not charged.
- The check needs at least two long lines. A single long line that wraps once
  is a sentence, not a column, and passes.
- Legal fine print adjusts the finding: an exempt block drops it, and an
  advisory block demotes it to advisory.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The JavaScript original `checks.mjs#checkElementQuality` is not in this
checkout; the Rust port below is the reference implementation.
`chars_per_line` in `crates/foundation/src/css/measures.rs`
(`width_px / (font_size_px * 0.5)`) is the justify check's estimator and is
not part of this check.

```rust
// crates/foundation/src/rules/text.rs:52
pub const LEADING_DISPLAY_TYPE_PX: f64 = 24.0;
```

```rust
// crates/core/src/browser/quality.rs:2212-2220 (fine_print_hit)
    let fine_print = std::cell::OnceCell::new();
    let fine_print_tier = || *fine_print.get_or_init(|| super::text_context::fine_print_dom(dom, el));
    let fine_print_hit = |hit: RuleHit| match fine_print_tier() {
        FinePrint::Exempt => None,
        tier => Some(advisory_if(hit, tier == FinePrint::Advisory)),
    };
```

```rust
// crates/core/src/checks/text_context.rs:137-140
fn is_heading(n: &impl ContextNode) -> bool {
    matches!(n.tag().as_str(), "h1" | "h2" | "h3" | "h4" | "h5" | "h6")
        || n.attr("role").is_some_and(|r| r.trim().eq_ignore_ascii_case("heading"))
}
```

```rust
// crates/core/src/checks/text_context.rs:535
const FRAME_STOP_TAGS: &[&str] = &["html", "body", "main"];
```

```rust
// crates/core/src/checks/text_context.rs:1382-1460 (fine_print: the heading,
// label and form-control exclusions, then the marker walk and demotion)
pub fn fine_print<N: ContextNode>(el: &N) -> FinePrint {
    if is_heading(el) {
        return FinePrint::No;
    }
    let size = el.font_size();
    if !(size > 0.0 && size < FINE_PRINT_MAX_PX) {
        return FinePrint::No;
    }
    let mut cur = Some(el.clone());
    while let Some(c) = cur {
        let tag = c.tag();
        if tag == "label" || is_heading(&c) {
            return FinePrint::No;
        }
        if FRAME_STOP_TAGS.contains(&tag.as_str()) {
            break;
        }
        cur = c.parent();
    }
    // A form control beside the text, or inside it, makes it the control's
    // label: a custom checkbox row keeps the input next to a span.
    let control = |k: &N| matches!(k.tag().as_str(), "input" | "select" | "textarea" | "button");
    let check = |k: &N| {
        k.tag() == "input"
            && k.attr("type").is_some_and(|t| matches!(t.trim().to_ascii_lowercase().as_str(), "checkbox" | "radio"))
    };
    fn wraps_check<N: ContextNode>(k: &N, check: &impl Fn(&N) -> bool, depth: usize) -> bool {
        check(k) || (depth > 0 && k.children().iter().any(|c| wraps_check(c, check, depth - 1)))
    }
    let check_beside = |k: &N| check(k) || (collapse(&k.text()).is_empty() && wraps_check(k, &check, 3));
    let beside = el.parent().is_some_and(|p| {
        let kids = p.children();
        kids.iter().position(|k| k.key() == el.key()).is_some_and(|i| {
            (i > 0 && check_beside(&kids[i - 1])) || kids.get(i + 1).is_some_and(|k| check_beside(k))
        })
    });
    if el.children().iter().any(control) || beside {
        return FinePrint::No;
    }
    // The walk climbs past a `small` or a weaker marker and collects every
    // legal-marked box, inner first.
    let mut found = FinePrint::No;
    let mut legal: Vec<N> = Vec::new();
    let mut cur = Some(el.clone());
    for _ in 0..=FINE_PRINT_MARKER_DEPTH {
        let Some(c) = cur else { break };
        let tag = c.tag();
        if FINE_PRINT_SKIP_TAGS.contains(&tag.as_str()) {
            break;
        }
        let marker = fine_print_marker(&c.class_list()).max(fine_print_marker(&c.id_attr()));
        if marker == FinePrint::Exempt {
            legal.push(c.clone());
        } else if tag == "small" || marker == FinePrint::Advisory {
            found = FinePrint::Advisory;
        }
        cur = c.parent();
    }
    if let Some(outer) = legal.last() {
        // An accordion panel and a policy page's body are demoted, not
        // dropped. The outermost marked box holds the most text, so it
        // alone settles the policy-page test.
        if legal.iter().any(is_disclosure_widget) || is_legal_page_body(el, outer) {
            return FinePrint::Advisory;
        }
        return FinePrint::Exempt;
    }
    if found == FinePrint::No && opens_with_footnote_mark(el) {
        found = FinePrint::Advisory;
    }
    found
}
```

```rust
// crates/core/src/checks/text_context.rs:1161, 1184-1244 (fine_print_marker
// and its constants, trimmed: legal-block markers are tested first and win)
const FINE_PRINT_SKIP_TAGS: &[&str] = &["html", "body", "main", "article", "form"];
const TYPE_SCALE_WORDS: &[&str] = &["type", "text", "typography", "font", "fs"];

fn fine_print_marker(class_or_id: &str) -> FinePrint {
    let mut found = FinePrint::No;
    for token in class_or_id.split_whitespace() {
        // Words split at `-`, `_` and a lowercase-to-uppercase step; `starts`
        // finds a whole-token marker, its last word as typed or plural.
        let words: Vec<&str> = /* spaced */ .split_whitespace().collect();
        /* let starts = |m, plural_only| -> Vec<usize> { ... } */
        let strict = LEGAL_BLOCK_MARKERS.iter().any(|m| {
            starts(m, false).into_iter().any(|i| {
                !(*m == "footnote" && i > 0 && TYPE_SCALE_WORDS.contains(&words[i - 1]))
            })
        }) || LEGAL_PLURAL_ONLY.iter().any(|m| !starts(m, true).is_empty());
        if strict {
            return FinePrint::Exempt;
        }
        if FINE_PRINT_MARKERS.iter().any(|m| !starts(m, false).is_empty()) {
            found = FinePrint::Advisory;
        }
    }
    found
}
```

```rust
// crates/core/src/checks/text_context.rs:1246-1254
fn is_disclosure_widget<N: ContextNode>(c: &N) -> bool {
    let widget = |k: &N| matches!(k.tag().as_str(), "details" | "summary") || k.attr("aria-expanded").is_some();
    widget(c) || c.children().iter().any(widget)
}
```

```rust
// crates/core/src/checks/text_context.rs:1290-1312 (is_legal_page_body,
// trimmed: `visible_text_chars` counts text without hidden subtrees)
fn is_legal_page_body<N: ContextNode>(el: &N, marked: &N) -> bool {
    let mut cur = Some(el.clone());
    let mut root = el.clone();
    while let Some(c) = cur {
        if c.tag() == "footer" || c.attr("role").is_some_and(|r| r.trim().eq_ignore_ascii_case("contentinfo")) {
            return false;
        }
        root = c.clone();
        cur = c.parent();
    }
    let own = visible_text_chars(marked, usize::MAX);
    if own < LEGAL_PAGE_MIN_CHARS {
        return false;
    }
    let page = visible_text_chars(&root, own.saturating_mul(2).saturating_add(1));
    page > 0 && own * 2 >= page
}
```

```rust
// crates/core/src/checks/text_context.rs:1140-1178, 1349-1363
pub const FINE_PRINT_MARKERS: &[&str] = &[
    "legal", "copyright", "fineprint", "fine-print", "smallprint",
    "small-print", "disclaimer", "disclosure", "footnote", "terms",
];
pub const FINE_PRINT_MAX_PX: f64 = 15.0;
pub const FINE_PRINT_MARKER_DEPTH: usize = 3;
pub const LEGAL_BLOCK_MARKERS: &[&str] = &[
    "legal", "fineprint", "fine-print", "smallprint", "small-print",
    "disclaimer", "footnote",
];
pub const LEGAL_PLURAL_ONLY: &[&str] = &["disclosure"];
pub const LEGAL_PAGE_MIN_CHARS: usize = 2000;

pub enum FinePrint {
    No,
    Advisory,
    Exempt,
}
```

```rust
// crates/core/src/browser/quality.rs:1781-1808
const LINE_PROSE_TAGS: &[&str] = &["p", "li", "dd", "blockquote"];

const PROSE_BLOCK_TAGS: &[&str] = &["div", "section", "article", "aside", "main"];

const PROSE_BLOCK_SKIP_SELECTOR: &str = "a, button, label, summary, select, textarea, [role=\"button\"], [role=\"link\"], [role=\"tab\"], [role=\"menuitem\"], [role=\"option\"], [contenteditable=\"true\"], [contenteditable=\"\"]";

fn is_prose_block(dom: &dyn Dom, el: ElId, tag: &str, has_direct_text: bool) -> bool {
    has_direct_text
        && PROSE_BLOCK_TAGS.contains(&tag)
        && !(parse_float(&dom.style(el, "fontSize")) >= LEADING_DISPLAY_TYPE_PX)
        && matches!(dom.style(el, "display").as_str(), "block" | "flow-root")
        && !dom.style(el, "whiteSpace").starts_with("pre")
        && holds_only_phrasing(dom, el)
        && closest_or_none(dom, el, PROSE_BLOCK_SKIP_SELECTOR).is_none()
}
```

```rust
// crates/core/src/browser/quality.rs:1080-1105
fn own_line_widths(dom: &dyn Dom, el: ElId) -> Option<(Vec<f64>, f64)> {
    let blocks: Vec<ElId> = super::text_geometry::block_children(dom, el)
        .into_iter()
        .filter(|&b| matches!(tag_lower(dom, b).as_str(), "ul" | "ol" | "dl" | "menu"))
        .collect();
    if blocks.is_empty() {
        return Some((rendered_line_widths(dom, el)?, rendered_text_len(dom, el) as f64));
    }
    let boxes: Vec<Rect> = blocks.iter().map(|&b| dom.rect(b)).collect();
    let inside = |r: &Rect| {
        let (x, y) = (r.left + r.width / 2.0, r.top + r.height / 2.0);
        boxes
            .iter()
            .any(|b| b.all_finite() && x >= b.left && x <= b.right && y >= b.top && y <= b.bottom)
    };
    let widths = dom
        .text_line_rects(el)?
        .into_iter()
        .filter(|r| r.width > 0.0 && r.height > 0.0 && !inside(r))
        .map(|r| r.width)
        .collect();
    let theirs: usize = blocks.iter().map(|&b| rendered_text_len(dom, b)).sum();
    Some((widths, rendered_text_len(dom, el).saturating_sub(theirs) as f64))
}
```

```rust
// crates/foundation/src/browser/mod.rs:179-199
impl BrowserConfig {
    pub fn line_max(&self) -> f64 {
        match &self.line_length_max {
            Some(serde_json::Value::Number(n)) => {
                let v = n.as_f64().unwrap_or(f64::NAN);
                if crate::js_ext_a::num_truthy(v) {
                    v
                } else {
                    80.0
                }
            }
            Some(serde_json::Value::String(s)) if !s.is_empty() => {
                let v = crate::js::string_to_number(s);
                if v.is_nan() {
                    f64::NAN
                } else {
                    v
                }
            }
            _ => 80.0,
        }
    }
}
```

```rust
// crates/core/src/browser/quality.rs:2291-2322 (line-length block)
    let prose_in_phrasing =
        !has_direct_text && LINE_PROSE_TAGS.contains(&tag) && holds_only_phrasing(dom, el);
    let prose_block = !QUALITY_TEXT_TAGS.contains(&tag)
        && (text_len as f64) > line_max
        && is_prose_block(dom, el, tag, has_direct_text);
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
                    let longest = widths.iter().copied().fold(0.0, js::math_max);
                    findings.extend(fine_print_hit(RuleHit::new(
                        "line-length",
                        format!(
                            "~{} chars on {} of {} rendered lines (aim for <{})",
                            number_to_string(math_round(chars(longest))),
                            number_to_string(long as f64),
                            number_to_string(widths.len() as f64),
                            number_to_string(line_max)
                        ),
                    )));
                }
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/core/src/browser/painted.rs`, `crates/foundation/src/browser/mod.rs`,
`crates/foundation/src/css/measures.rs`.
