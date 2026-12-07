---
id: straggler
name: Straggler
category: quality
severity: advisory
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/line_breaks.rs
  adapters: crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/straggler.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Straggler

## 1. The law

The last line of a paragraph holds one word alone, which leaves a hole under
the block.

The check finds a multi-line prose block whose last rendered line carries a
single word. The fix is `text-wrap: pretty`, or editing the last sentence, or
binding the last two words with a no-break space.

The category is `quality`. The severity is `advisory`. An uneven break can be
the design, so this check is advice, not a failure.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tag` | string | The element tag. One of `p`, `li`, `dd`, `blockquote`, `figcaption`. |
| `lineWidths` | array of px | One rendered width per line box, top to bottom. |
| `words` | array of string | The words of the text, in order. |
| `lastWordRects` | two rectangles | The rects of the last two words. |
| `textWrapStyle` | string | The computed `text-wrap-style` or `text-wrap`. |

The check is layout-only. It reads rendered line widths and word rects. A
surface that lays out nothing cannot supply them.

## 3. Extraction

### 3.1 Live server

The server surface cannot prove layout. Return `status: "unknown"` for this
check on the server surface, with the reason in `notes`.

### 3.2 Live browser

Read the DOM and layout through the browser API. For each `p`, `li`, `dd`,
`blockquote`, and `figcaption`, read the line boxes through `text_line_rects`,
one width per line. Read the rects of the last two words through
`last_word_rects`. Read the computed `text-wrap-style`, falling back to
`text-wrap`.

### 3.3 HTML or SVG file

A parsed file has no layout. The static engine lays out nothing, so this
check never reports from an HTML or SVG file. Return `status: "unknown"` and
say that layout is missing.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a weak native analogue: a declared `text-wrap` has no native
match, and no source read can prove where a line breaks. A source read cannot
run this check. Return `status: "unknown"` for the native surfaces and say
that a rendered run is required.

## 4. Evaluation

The source function is `check_straggler` in
`crates/core/src/browser/line_breaks.rs`. It runs the gates below.

1. The block does not use `text-wrap: pretty`.
2. The block does not use authored breaks (`<br>` or preformatted text).
3. There are at least 2 rendered lines.
4. If the block uses `text-wrap: balance` and has at most `BALANCE_MAX_LINES`
   lines, stand down. A longer block set to `balance` falls back to default
   wrap, so it is still read.
5. The last line width is at most `STRAGGLER_MAX_FILL` times the widest line.
6. The block has at least `MIN_WORDS` words.
7. The text is not CJK.
8. The text uses one face.
9. The text is painted.
10. The widest line holds at least `STRAGGLER_MIN_COLUMN_CHARS` characters.
11. The last word does not share a row with the word before it.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| `STRAGGLER_MAX_FILL` | 0.3 | Last line share of the widest line. |
| `STRAGGLER_MIN_COLUMN_CHARS` | 30.0 | Minimum column characters per line. |
| `BALANCE_MAX_LINES` | 6 | Maximum lines Chromium balances. |
| `MIN_WORDS` | 3 | Minimum words before the wrap can change. |

The finding message is
`"{word}" alone on the last of {n} lines ({pct}% of the measure)`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: rendered line boxes and word rects"] --> B["Inputs: line widths, words, wrap"]
  B --> C["Law: one word alone on the last line of a multi-line paragraph"]
  C --> D["Result: advisory or pass"]
```

### Portable algorithm

1. Require the tag to be one of `p`, `li`, `dd`, `blockquote`, `figcaption`.
2. Stand down when the computed `text-wrap` (or `text-wrap-style`) holds
   `pretty`, or when the breaks are authored (`<br>` or preformatted text).
3. Read the rendered line widths, top to bottom. Require two or more lines.
   Stand down when `balance` applies and the block has at most
   `BALANCE_MAX_LINES` (6) lines.
4. Compute `widest` as the largest width and `last` as the last width. Stand
   down when `last > widest * STRAGGLER_MAX_FILL` (0.3).
5. Require at least `MIN_WORDS` (3) words, a text that is not CJK, one face,
   and painted text.
6. Compute `charsPerPx = rendered text length / sum of line widths`. Stand
   down when `widest * charsPerPx < STRAGGLER_MIN_COLUMN_CHARS` (30).
7. Read the rects of the last two words. Stand down when they share a row
   (their vertical overlap exceeds half the shorter rect's height), because
   the last word then is not alone.
8. Report, at advisory severity:
   `"{word}" alone on the last of {n} lines ({pct}% of the measure)`, where
   `pct = round(last / widest * 100)`.

Pass: any stand-down applies. Advisory: the last word is alone on the last
line of a multi-line paragraph.

## 5. Result JSON

```json
{
  "check": "straggler",
  "surface": "browser",
  "target": "https://example.com/article",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "straggler",
      "severity": "advisory",
      "message": "\"text.\" alone on the last of 3 lines (12% of the measure)",
      "selector": "p",
      "file": null,
      "line": 0,
      "snippet": "text.",
      "values": {
        "lastLineShare": 0.12,
        "lines": 3,
        "word": "text."
      },
      "advisory": true
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/straggler.html` is browser-only, so the static
golden file is empty. It sets each column in a monospace face on a width in
`ch`, so the breaks are known.

```html
<style>
  .copy { font: 16px/24px ui-monospace, monospace; }
</style>
<p class="copy" style="width: 39.5ch">
  Line breaks decide how a block of text sits on the page, and one word alone
  on the last line leaves a hole under the text.
</p>
```

The last word sits alone on the last line at well under 30 percent of the
widest line. It flags.

Should pass. The same fixture holds pass cases. A paragraph whose last line
carries more than one word, or one set with `text-wrap: pretty`, does not
flag.

```html
<p class="copy" style="width: 39.5ch; text-wrap: pretty">
  Line breaks decide how a block of text sits on the page, and one word alone
  on the last line leaves a hole under the text.
</p>
```

`text-wrap: pretty` stands the check down.

Verified against: fixture `tests/fixtures/antipatterns/straggler.html`; its detect golden has no straggler finding because the rule is browser-only.

## 7. Source fidelity

The pure law is `check_straggler` in
`crates/core/src/browser/line_breaks.rs`. The dispatch is
`check_element_line_breaks_dom_with` in the same file, which sends headings
to `check_unbalanced_heading` and prose tags to `check_straggler`. The paint
gates are in `crates/core/src/browser/painted.rs`
(`PAINT_GATED_TEXT_RULES` and `PAINT_GATED_COVERED_RULES`). The source has no
static twin: the rule is layout-only. The code is embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
this Node script uses `playwright` to read the line boxes and the last two
word rects, and applies the gates. It assumes the block's text is one text
node, and it does not reproduce the one-face or authored-break gates exactly.

```javascript
// straggler-fallback.mjs — run: node straggler-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered breaks. It
// assumes one text node per block and skips the one-face and authored-break
// gates.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const TAGS = ["p", "li", "dd", "blockquote", "figcaption"];
  const lineRects = (el) => {
    const r = document.createRange();
    r.selectNodeContents(el);
    return [...r.getClientRects()].filter((x) => x.width > 0 && x.height > 0)
      .map((x) => ({ width: x.width, top: x.top, bottom: x.bottom }));
  };
  for (const el of document.querySelectorAll(TAGS.join(","))) {
    const cs = getComputedStyle(el);
    const wrap = cs.textWrapStyle || cs.textWrap;
    if (wrap.split(/\s+/).includes("pretty")) continue;
    const lines = lineRects(el);
    if (lines.length < 2) continue;
    if (lines.length <= 6 && wrap.split(/\s+/).includes("balance")) continue;
    const widths = lines.map((l) => l.width);
    const widest = Math.max(...widths);
    const last = widths[widths.length - 1];
    if (last > widest * 0.3) continue;
    const text = el.textContent.trim();
    const words = text.split(/\s+/).filter(Boolean);
    if (words.length < 3) continue;
    if (/[⺀-鿿぀-ヿ가-힯]/.test(text)) continue;
    if (el.firstChild && el.firstChild.nodeType !== Node.TEXT_NODE) continue;
    const lastWord = words[words.length - 1];
    const before = words[words.length - 2];
    const idxLast = text.lastIndexOf(lastWord);
    const idxBefore = text.lastIndexOf(before, idxLast - 1);
    if (idxLast < 0 || idxBefore < 0) continue;
    const rLast = document.createRange();
    rLast.setStart(el.firstChild, idxLast);
    rLast.setEnd(el.firstChild, idxLast + lastWord.length);
    const rBefore = document.createRange();
    rBefore.setStart(el.firstChild, idxBefore);
    rBefore.setEnd(el.firstChild, idxBefore + before.length);
    const lastRect = rLast.getBoundingClientRect();
    const beforeRect = rBefore.getBoundingClientRect();
    const overlap = Math.min(lastRect.bottom, beforeRect.bottom) - Math.max(lastRect.top, beforeRect.top);
    const shorter = Math.min(lastRect.height, beforeRect.height);
    if (shorter > 0 && overlap > shorter / 2) continue;
    out.push({
      check: "straggler",
      severity: "advisory",
      message: `"${lastWord}" alone on the last of ${lines.length} lines (${Math.round(last / widest * 100)}% of the measure)`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: lastWord,
      values: { lastLineShare: Number((last / widest).toFixed(2)), lines: lines.length, word: lastWord },
      advisory: true,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "straggler", surface: "browser", target: url,
  status: findings.length ? "advisory" : "pass", severity: "advisory",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- The check needs the rendered line boxes and word rects. A capture without
  them cannot run it.
- `text-wrap: pretty` stands the check down entirely, including when the
  browser dropped it at parse time only if the page flag reports it.
- A block with fewer than 3 words is not read.
- A column narrower than 30 characters a line is not read, because such a
  column sets one-word lines whatever the wrap does.
- The check is advisory. An intended lone last word is allowed by design.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The rule

```rust
// crates/core/src/browser/line_breaks.rs:352-394
fn check_straggler(dom: &dyn Dom, el: ElId, rules: &TextWrapRules) -> Option<RuleHit> {
    if wraps_with(dom, el, "pretty") || breaks_are_authored(dom, el) {
        return None;
    }
    let widths = line_widths(dom, el)?;
    if widths.len() < 2 || (widths.len() <= BALANCE_MAX_LINES && wraps_with(dom, el, "balance")) {
        return None;
    }
    let widest = widths.iter().copied().fold(0.0, js::math_max);
    let last = *widths.last()?;
    if last > widest * STRAGGLER_MAX_FILL {
        return None;
    }
    let words = words(dom, el);
    if words.len() < MIN_WORDS
        || is_cjk_text(&words.join(" "))
        || !sets_one_face(dom, el)
        || sets_unpainted_text(dom, el)
    {
        return None;
    }
    let chars_per_px = chars_per_px(dom, el, &widths)?;
    if widest * chars_per_px < STRAGGLER_MIN_COLUMN_CHARS {
        return None;
    }
    let [before, last_word] = dom.last_word_rects(el)?;
    if share_a_row(before, last_word) {
        return None;
    }
    if pretty_wrap_dropped(dom, el, rules) {
        return None;
    }
    let word = &words[words.len() - 1];
    Some(RuleHit::new(
        "straggler",
        format!(
            "\"{}\" alone on the last of {} lines ({}% of the measure)",
            word.replace('"', "'"),
            widths.len(),
            number_to_string(math_round(last / widest * 100.0))
        ),
    ))
}
```

### The constants and the dispatch

```rust
// crates/core/src/browser/line_breaks.rs:29-58
const STRAGGLER_TAGS: &[&str] = &["p", "li", "dd", "blockquote", "figcaption"];

const STRAGGLER_MAX_FILL: f64 = 0.3;

const STRAGGLER_MIN_COLUMN_CHARS: f64 = 30.0;

const BALANCE_MAX_LINES: usize = 6;

const MIN_WORDS: usize = 3;
```

```rust
// crates/core/src/browser/line_breaks.rs:436-446
pub fn check_element_line_breaks_dom_with(dom: &dyn Dom, el: ElId, rules: &TextWrapRules) -> Vec<RuleHit> {
    let tag = tag_lower(dom, el);
    let hit = if is_heading_tag(&tag) {
        check_unbalanced_heading(dom, el)
    } else if STRAGGLER_TAGS.contains(&tag.as_str()) {
        check_straggler(dom, el, rules)
    } else {
        None
    };
    hit.into_iter().collect()
}
```

`line_widths` returns one width per stacked line box, or `None` when the
lines do not stack in one column. `share_a_row` joins two rects that overlap
by more than half the shorter one's height.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/line_breaks.rs`,
`crates/core/src/browser/painted.rs`.
