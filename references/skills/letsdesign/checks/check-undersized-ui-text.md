---
id: undersized-ui-text
name: Undersized functional text
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/foundation/src/rules/text.rs, crates/core/src/browser/quality.rs
  adapters: crates/html/src/quality.rs, crates/core/src/browser/painted.rs
  fixtures: tests/fixtures/antipatterns/undersized-ui-text.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: undersized-ui-text

## 1. The law

Interactive and content-bearing interface text below 11px is a legibility
failure, not a style choice. The category is `quality`. The severity is
`warning`.

Links, buttons, navigation items, labels, table cells, meta rows, and
timecodes are functional text. The 11px floor holds even inside a footer.
Only non-interactive legal smallprint gets the softer 10px floor. Being on
the DESIGN.md size ramp does not exempt a value. Exempt are superscript and
subscript, screen-reader-only text, and code and terminal contexts.
Decorative letterspaced micro-labels are still functional and stay in scope.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `fontSize` | number, px | The computed or resolved font size. |
| `ownText` | string | The element's own trimmed text. At least 2 UTF-16 (Unicode Transformation Format, 16-bit) units. |
| `tagName` | string | The element tag. Some tags are exempt. |
| `interactive` | boolean | The element is, or sits in, a control. |
| `furniture` | boolean | The element is, or sits in, page furniture. |
| `smallprint` | boolean | The element is, or sits in, legal smallprint. |

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

Read the computed `fontSize` of each text element. Read the element's own
trimmed text. Test the role of the element and its ancestors against the
selectors in section 4.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read the resolved `font-size` and
the role selectors. The static engine has no layout, so it cannot resolve a
size that needs a real layout box.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue: functional text set too small. SwiftUI uses
`Font.system(size:)` on interactive `Text`. UIKit uses
`UIFont.systemFont(ofSize:)` on a `UILabel` or a button title. Jetpack
Compose uses `TextStyle.fontSize` inside a clickable. Android Views use
`TextView.setTextSize`. The 11px floor is a web pixel and must be
re-expressed in pt or sp. A declared value is not a rendered size. See
`../guidance/mobile-extraction.md`.

## 4. Evaluation

Constants, from `crates/foundation/src/rules/text.rs`:

| Constant | Value | Meaning |
|---|---|---|
| `UI_TEXT_FLOOR_PX` | `11.0` | The floor for interactive and functional text. |
| `SMALLPRINT_TEXT_FLOOR_PX` | `10.0` | The floor for non-interactive legal smallprint. |
| `UI_TEXT_FLOOR_TOLERANCE_PX` | `0.1` | The tolerance under each floor. |

The role test, in order:

1. The font size must be above 0 and below 11px. The own text must be at
   least 2 UTF-16 units. The tag must not be `sub, sup, option`, and the
   element must not sit in a `sub` or `sup`.
2. Stand down for code: a monospace family with `white-space` that starts
   with `pre` and text that reads as code. Stand down inside
   `pre, code, kbd, samp, var, svg, [aria-hidden="true"]`, or any class part
   that names `terminal, console, code, mock, editor, syntax, diff`. Stand
   down for visually hidden text.
3. Interactive: the element is, or sits in, `a[href], button, summary, label,
   select, textarea, [role="button"], [role="link"], [role="tab"],
   [role="menuitem"], [role="menuitemcheckbox"], [role="menuitemradio"],
   [role="option"], [role="checkbox"], [role="radio"], [role="switch"],
   [role="treeitem"]`, or a box with a non-negative `tabindex` that holds at
   most 80 characters.
4. Furniture: the element is, or sits in, `nav, [role="navigation"], td, th,
   [role="gridcell"], [role="cell"], caption, figcaption, dt, dd, footer`, or
   a box whose class names furniture by part. A part names furniture when it
   starts or ends with one of `meta`, `label`, `badge`, `chip`, `pill`, `tag`,
   `kicker`, `eyebrow`, `breadcrumb`, `timestamp`, `category`, `caption`, or
   `nav`. `pillar`, `pillars`, and `navy` are not furniture.
5. Smallprint: the element is, or sits in, `small, footer`, or any class part
   that names `legal, copyright, fineprint, fine-print, smallprint,
   small-print, disclaimer, disclosure, footnote`.
6. The floor is 10px when the element is not interactive and is smallprint.
   Otherwise the floor is 11px.
7. The size is under the floor when `floor - fontSize >= 0.1`, compared in
   thousandths of a pixel. So only 10.9px or below reports against the 11px
   floor, and 9.9px or below against the 10px floor.
8. Report when the element is interactive, is furniture, is drawn as a
   button, or holds 20 or fewer characters of its own.

Pass: any stand-down applies, or the size meets the floor. Fail: the size is
under the floor and one of the report conditions in step 8 holds. A label
with no reading job, and text in a mockup, report as `advisory`.

### Portable algorithm

1. Require the font size to be above 0 and below `UI_TEXT_FLOOR_PX` (11 px),
   the element's own trimmed text to be at least 2 UTF-16 units, the tag to
   not be `sub`, `sup`, or `option`, the element to not sit in a `sub` or
   `sup`, and the text to render (`is_non_rendered_text` false: the tag is
   not one of `script, style, title, noscript, template, head, meta, link,
   base, param, source, track, datalist, col, colgroup, area`, the element
   is not in a `head`, its display is not `none`, and its visibility is not
   `hidden` or `collapse`).
2. Stand down for code. `is_monospace_family` is true when the first
   `font-family` name is a generic `monospace` or `ui-monospace`, a name with
   a `mono` word in it (`JetBrains Mono`, `Roboto Mono`), or one of the
   known code faces (`andale mono, cascadia code, consolas, courier, courier
   new, fira code, hack, inconsolata, lucida console, menlo, monaco, source
   code pro`). `reads_as_code` is true when the text holds one of
   `{ } [ ] < > = ; " ` \ _`. Stand down when the family is monospace,
   `white-space` starts with `pre`, and the text reads as code. Stand down
   inside `pre, code, kbd, samp, var, svg, [aria-hidden="true"]` or a class
   part naming `terminal, console, code, mock, editor, syntax, diff`. Stand
   down for visually hidden text: `is_visually_hidden` is true when the
   element is, or sits in, the sr-only selector, or is `absolute` or `fixed`
   with a `rect(0…)` clip, an `inset(50%|99|100%)` clip-path, or a 1x1 box
   with `overflow: hidden` or `clip`.
3. Read `interactive`: the element is, or sits in, a control selector.
4. Read `furniture`: the element is, or sits in, `nav, td, th, caption,
   figcaption, dt, dd, footer` and the role forms, or a box whose class names
   furniture by part (`meta`, `label`, `badge`, `chip`, `pill`, `tag`,
   `kicker`, `eyebrow`, `breadcrumb`, `timestamp`, `category`, `caption`,
   `nav`; not `pillar`, `pillars`, or `navy`).
5. Read `smallprint`: the element is, or sits in, `small, footer` or a class
   part naming `legal, copyright, fineprint, fine-print, smallprint,
   small-print, disclaimer, disclosure, footnote`.
6. The floor is `SMALLPRINT_TEXT_FLOOR_PX` (10) when the element is not
   interactive and is smallprint; otherwise `UI_TEXT_FLOOR_PX` (11).
7. The size is under the floor when `floor - fontSize >= 0.1`, compared in
   thousandths of a pixel. So only 10.9 px or below reports against the
   11 px floor, and 9.9 px or below against the 10 px floor.
8. Report when the element is interactive, is furniture, is drawn as a
   button, or holds 20 or fewer characters of its own text.
   `is_button_box` is true when a class token on the box, or on a wrapper up
   to 2 levels above it that holds at most 80 characters, is `btn`, or ends
   with `-btn` or `_btn`. Fine print is not a button label, so the button
   leg stands down when `is_fine_print` is true: the text is under 15 px and
   marked by a `small` tag, a legal class or id marker within 3 levels, or a
   leading asterisk or footnote mark, and is not a heading, a label, or a
   control's text. The static engine reads the same leg as `is_button_label`.
   Its token set is the same: `btn`, or a token that ends in `-btn` or
   `_btn`, compared case-insensitively as a whole token. It climbs the
   text's own box plus two wrapper levels, the same walk as `is_button_box`.
   It caps a wrapper's text at 80 characters; the element's own text is not
   capped. It differs from `is_button_box` in one way only: it applies the
   fine-print stand-down itself and returns false when `is_fine_print` is
   true, while the browser's `is_button_box` returns the class match alone
   and its caller applies `&& !is_fine_print()`. The static engine does not
   omit the stand-down; both engines stand the button leg down for fine
   print.
9. Set the advisory flag. A micro-label (`is_micro_label_dom`: a few words
   beside a heading, a unit or step marker beside a number, or a chart tick
   label, with no currency sign, no digit, no sentence end, and not under a
   control, navigation, form, table cell, definition, heading, or `time`)
   or text in a mockup (`in_mock`: a mockup by its marker, `role="img"`, or
   a framed-demo structure) reports as advisory. A control's text never
   does.

Tie-break: a micro-label and text in a mockup report as advisory; a
control's text never does. The message is
`{n}px functional text "{excerpt}" (below {floor}px floor)`.

### Named helpers

- `is_heading(el)` is true when the element's tag is `h1` through `h6`, or
  its `role` is `heading` in any case.
- `FRAME_STOP_TAGS` is `html, body, main`. The walk stops when it reaches
  one of these; a marker on them says nothing about one paragraph.
- `FINE_PRINT_SKIP_TAGS` is `html, body, main, article, form`. A class or
  id on one of these says nothing about one paragraph being fine print; the
  marker walk stops there.
- `fine_print_marker(class_or_id)` reads which fine-print marker a class or
  id carries: none, advisory, or exempt. A marker counts as a whole token
  (`legal`, `fine-print`, `footnote_2`, camelCase `legalNotice`), never a
  part of a longer word (`illegal`, `testimonials`). The exempt markers are
  `legal, fineprint, fine-print, smallprint, small-print, disclaimer,
  footnote`, plus `disclosure` in the plural only. The advisory markers are
  `copyright` and `terms`, a singular `disclosure`, and a `footnote` that
  follows a type-scale word in the same token (`text-footnote`).
- `is_disclosure_widget(c)` is true when the box is, or directly holds, a
  `details`, a `summary`, or a control with `aria-expanded`. Its text is an
  accordion panel a visitor opened, so a legal marker on it stays advisory.
- `is_legal_page_body(el, marked)` is true when the marked box is a policy
  page's own body: it sits under no `footer` and no `role="contentinfo"`,
  holds at least 2000 characters, and holds at least half the page's text.
- `opens_with_footnote_mark(el)` is true when the block's text starts with a
  footnote mark (`* † ‡ § ¹ ² ³` and the like), or a leading `sup` of up to
  3 characters that is one of those marks, and the block runs at least 60
  characters.
- `has_money(text)` is true when the text holds any of
  `$ € £ ¥ ₩ ₹ ₽ ₺ ₫ ฿`.
- `is_few_words(text, max_words, max_chars)` is true when the text is not
  empty, holds at most `max_words` words and `max_chars` characters, has no
  currency sign, and does not end with `.`, `!`, or `?` (or the fullwidth
  forms).
- `is_unit_marker(el, text)` is true when the text, lowercased and with its
  trailing periods removed, is one of the closed unit list (`%`, `d`, `day`,
  `days`, `h`, `hr`, `hrs`, `hour`, `hours`, `m`, `min`, `mins`, `minute`,
  `minutes`, `s`, `sec`, `secs`, `second`, `seconds`, `ms`, `wk`, `wks`,
  `week`, `weeks`, `mo`, `mos`, `month`, `months`, `yr`, `yrs`, `year`,
  `years`, `kb`, `mb`, `gb`, `tb`, `px`, `pt`, `hz`, `khz`, `mhz`, `ghz`,
  `fps`, `bpm`, `rpm`, `km`, `cm`, `mm`, `mi`, `ft`, `kg`, `g`, `mg`, `lb`,
  `lbs`, `oz`, `ml`, `l`, `kwh`, `kw`, `w`, `v`, `mph`, `kph`, `°c`, `°f`,
  `°`, `x`, `pts`, `일`, `시간`, `분`, `초`, `日`, `時間`, `分`, `秒`, `天`,
  `小时`, `分钟`), and a sibling beside it whose text matches the number
  pattern `^[+\-−~≈<>]?\d[\d.,:]*[kKmMbB+]?$` is set at least 1.3 times the
  label's size.
- `is_step_marker(el, text)` is true when the text matches a step pattern
  (`01`, `2.`, `3)`, `step 4`, `no. 5`, `#6`) and a sibling holds at least 2
  alphabetic characters set larger than the label.
- `is_chart_label(el, text)` is true when the text is a few words (at most 3
  words and 16 characters) and one of these holds: an ancestor within 4
  levels has a class or id part naming a chart (`axis`, `chart`, `gauge`,
  `graph`, `histogram`, `plot`, `sparkline`, `tick`); the label is drawn
  over a sibling `canvas` or `svg` at least 100 by 40 px; or the label is
  one of a run of at least 3 absolutely placed siblings of the same tag and
  class lined up along one axis.
- `beside_heading(el)` is true when the element (or the wrapper that holds
  it and nothing else) sits next to a heading or a block that opens or ends
  with one, or next to an untagged title at display size. An untagged title
  is a short run of its own text and nothing else, at most 8 words, not
  sentence copy, with no currency sign, no digit, and at least 2 alphabetic
  characters, set at `DISPLAY_TITLE_MIN_PX` (18 px) or more and at least
  `DISPLAY_TITLE_SCALE` (1.5) times the label's size. An eyebrow must open
  its group: nothing with text comes before it. A pill beside a heading
  counts on either side.
- `in_mock(el)` is true when `classify_decorative_text` returns the mockup
  shape. The mockup decision, in order: (1) an ancestor is an HTML element
  marked `role="img"` outside any `svg`, with no `figcaption` in between —
  true at once; (2) the element's text is not empty, a mockup-marker
  ancestor or a framed-demo ancestor holds, and the text is not sentence
  copy. Sentence copy is 8 words or more, or 5 words or more ending in `.`,
  `!`, `?`, `。`, `！`, or `？`. A mockup-marker ancestor is an ancestor
  outside `html, body, main, section, article, header, footer, nav, aside,
  figcaption` whose class or id names a mockup: a token part that is
  `mockup`, `mockups`, `illustration`, or `illustrations`, or a `mock` part
  beside a user-interface word part (`app, browser, chrome, dashboard,
  desktop, device, editor, frame, laptop, phone, screen, terminal, ui,
  window`), and no part naming the words about an illustration
  (`attribution, caption, captions, copyright, credit, credits, license,
  licence`). A framed-demo ancestor is `in_framed_demo`: a window with three
  title-bar dots, a frame box under a preview caption, a device frame scaled
  or tilted in 3D, or a frame box with a sample caption on it or beside it;
  a control inside the frame, a carousel slide, and the caption itself stay
  out of scope.

## 5. Result JSON

```json
{
  "check": "undersized-ui-text",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "undersized-ui-text",
      "severity": "warning",
      "message": "8px functional text \"Flag Nav Link\" (below 11px floor)",
      "selector": "nav a",
      "file": null,
      "line": 0,
      "snippet": "8px functional text \"Flag Nav Link\" (below 11px floor)",
      "values": { "fontSizePx": 8, "floorPx": 11 },
      "advisory": false
    }
  ],
  "inputs": { "fontSizePx": 8, "floorPx": 11 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: an 8px link is functional text under the 11px floor -->
<nav><a href="/docs" style="font-size: 8px">Flag Nav Link</a></nav>
```

```html
<!-- should flag: 9.9px legal smallprint reports against the 10px floor -->
<footer><p style="font-size: 9.9px">Legal copyright 2026 all rights reserved</p></footer>
```

```html
<!-- should pass: 10.5px smallprint is at or above the 10px floor -->
<footer><p style="font-size: 10.5px">Legal copyright 2026 all rights reserved</p></footer>
```

```html
<!-- should pass: superscript is exempt by convention -->
<p>Text<sup style="font-size: 8px">[1]</sup></p>
```

Fixture `tests/fixtures/antipatterns/undersized-ui-text.html` produces ten
findings, from `8px functional text "Flag Nav Link"` down to `10.5px
functional text "Flag Photo Credit"`, including one smallprint finding at
`9.9px ... (below 10px floor)`. The companion fixtures cover button classes,
class parts, focus and code, and micro-labels.

Verified against: fixture `tests/fixtures/antipatterns/undersized-ui-text.html`; golden `tests/oracle/golden/detect-fixture-json-undersized-ui-text-html.json` (ten findings).

## 7. Source fidelity

The floors live in `crates/foundation/src/rules/text.rs`. The browser law is
`check_quality` in `crates/core/src/browser/quality.rs`. The static law is
`check_quality` in `crates/html/src/quality.rs`. The JavaScript path is
`checks.mjs#checkElementQuality` and the static `detect-html.mjs`.

The static engine has no layout, so it cannot run the browser-only code-run
test that reads `white-space`. The static engine still exempts `pre` and
`code` contexts. This is a known static-engine limit, not a parity break. The
code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, this Node script uses `playwright` to read the computed
`font-size` and the role selectors. It cannot run the code-run test that
needs `white-space` plus text that reads as code, so it over-reports code.

```javascript
// undersized-ui-text-fallback.mjs — run: node undersized-ui-text-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered size and the
// role tests, the drawn-as-button leg, and the advisory forms (micro-label and
// mockup). It cannot run the code-run test, so code over-reports.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  const skipTags = new Set(["sub", "sup", "option"]);
  const EXEMPT = "pre, code, kbd, samp, var, svg, [aria-hidden=true]";
  const CONTROL = "a[href], button, summary, label, select, textarea, [role=button], [role=link], [role=tab], [role=menuitem], [role=menuitemcheckbox], [role=menuitemradio], [role=option], [role=checkbox], [role=radio], [role=switch], [role=treeitem]";
  const FURNITURE = "nav, [role=navigation], td, th, [role=gridcell], [role=cell], caption, figcaption, dt, dd, footer";
  const SMALLPRINT = "small, footer";

  // Shared helpers for the button leg and the advisory forms.
  const collapse = (s) => (s ?? "").replace(/\s+/g, " ").trim();
  const wordCount = (s) => collapse(s).split(/\s+/).filter(Boolean).length;
  const px = (s) => { const n = parseFloat(s); return Number.isFinite(n) ? n : 0; };
  const directText = (n) => [...n.childNodes].filter((x) => x.nodeType === Node.TEXT_NODE).map((x) => x.textContent).join(" ");
  const tokenParts = (token) => {
    const parts = [];
    let cur = "";
    let prevLower = false;
    for (const c of token) {
      if ("-_:/.".includes(c)) {
        if (cur) { parts.push(cur); cur = ""; }
        prevLower = false;
        continue;
      }
      if (c >= "A" && c <= "Z" && prevLower && cur) { parts.push(cur); cur = ""; }
      prevLower = c >= "a" && c <= "z";
      cur += c.toLowerCase();
    }
    if (cur) parts.push(cur);
    return parts;
  };
  const hasPart = (str, set) => (str ?? "").split(/\s+/).some((t) => tokenParts(t).some((p) => set.has(p)));
  const hasMoney = (s) => /[$€£¥₩₹₽₺₫฿]/.test(s);
  const isHeading = (n) => /^h[1-6]$/i.test(n.tagName) || (n.getAttribute("role") || "").trim().toLowerCase() === "heading";
  const isFewWords = (text, maxWords, maxChars) =>
    !!text && wordCount(text) <= maxWords && [...text].length <= maxChars && !hasMoney(text) && !/[.!?。！？]$/.test(text);
  const siblings = (n) => {
    const p = n.parentElement;
    if (!p) return { prev: null, next: null, all: [] };
    const all = [...p.children];
    const i = all.indexOf(n);
    return { prev: i > 0 ? all[i - 1] : null, next: i >= 0 && i + 1 < all.length ? all[i + 1] : null, all };
  };
  const colourAlpha = (s) => {
    const m = /rgba?\(([^)]+)\)/.exec(s ?? "");
    if (!m) return 0;
    const parts = m[1].split(",").map((x) => parseFloat(x));
    return parts.length === 4 ? parts[3] : parts.length === 3 ? 1 : 0;
  };
  const hasBorder = (n) => {
    const cs = getComputedStyle(n);
    return ["Top", "Right", "Bottom", "Left"].every((side) => {
      const w = parseFloat(cs["border" + side + "Width"]) || 0;
      return w > 0 && colourAlpha(cs["border" + side + "Color"]) > 0.1;
    });
  };
  const isRounded = (n) => {
    const first = (getComputedStyle(n).borderRadius || "").trim().split(/\s+/)[0] || "";
    if (!first) return false;
    return first.endsWith("%") ? parseFloat(first) > 0 : (parseFloat(first) || 0) > 0;
  };
  const isPill = (n) => {
    const cs = getComputedStyle(n);
    const image = cs.backgroundImage || "";
    return isRounded(n) && (colourAlpha(cs.backgroundColor) > 0.1 || (image && image !== "none") || hasBorder(n));
  };
  const isSentenceCopy = (text) => {
    const words = wordCount(text);
    const ends = /[.!?。！？]$/.test((text ?? "").trimEnd());
    return words >= 8 || (words >= 5 && ends);
  };
  const isDisplayTitle = (n, labelPx) => {
    const text = collapse(n.textContent);
    const size = px(getComputedStyle(n).fontSize);
    if (!text || collapse(directText(n)) !== text) return false;
    if (wordCount(text) > 8 || isSentenceCopy(text) || hasMoney(text)) return false;
    if (/\p{N}/u.test(text)) return false;
    if ([...text].filter((c) => /\p{L}/u.test(c)).length < 2) return false;
    return size >= 18 && size >= labelPx * 1.5;
  };
  const holdsHeading = (n, leading, depth) => {
    if (isHeading(n)) return true;
    if (depth === 0) return false;
    const kids = [...n.children];
    const pick = leading ? kids[0] : kids[kids.length - 1];
    return !!pick && holdsHeading(pick, leading, depth - 1);
  };
  const besideHeading = (el) => {
    const labelPx = px(getComputedStyle(el).fontSize);
    const pill = isPill(el);
    const beside = (n) => {
      const { prev, next, all } = siblings(n);
      const i = all.indexOf(n);
      const opens = all.slice(0, i).every((s) => collapse(s.textContent) === "");
      return (opens && !!next && (holdsHeading(next, true, 2) || isDisplayTitle(next, labelPx))) ||
        ((pill || isPill(n)) && !!prev && (holdsHeading(prev, false, 2) || isDisplayTitle(prev, labelPx)));
    };
    if (beside(el)) return true;
    const p = el.parentElement;
    return !!p && p.children.length === 1 && collapse(directText(p)) === "" && beside(p);
  };

  const UNITS = new Set(["%", "d", "day", "days", "h", "hr", "hrs", "hour", "hours", "m", "min", "mins", "minute", "minutes", "s", "sec", "secs", "second", "seconds", "ms", "wk", "wks", "week", "weeks", "mo", "mos", "month", "months", "yr", "yrs", "year", "years", "kb", "mb", "gb", "tb", "px", "pt", "hz", "khz", "mhz", "ghz", "fps", "bpm", "rpm", "km", "cm", "mm", "mi", "ft", "kg", "g", "mg", "lb", "lbs", "oz", "ml", "l", "kwh", "kw", "w", "v", "mph", "kph", "°c", "°f", "°", "x", "pts", "일", "시간", "분", "초", "日", "時間", "分", "秒", "天", "小时", "分钟"]);
  const NUMBER_RE = /^[+\-−~≈<>]?\d[\d.,:]*[kKmMbB+]?$/;
  const STEP_RE = /^(?:0\d|\d{1,2}[.)]|(?:step|no\.?|#)\s?\d{1,2})$/i;
  const isUnitMarker = (el, text) => {
    const unit = collapse(text).replace(/\.+$/, "").toLowerCase();
    if (!UNITS.has(unit)) return false;
    const labelPx = px(getComputedStyle(el).fontSize);
    const { prev, next } = siblings(el);
    return [prev, next].filter(Boolean).some((s) => NUMBER_RE.test(collapse(s.textContent)) && px(getComputedStyle(s).fontSize) >= labelPx * 1.3);
  };
  const isStepMarker = (el, text) => {
    if (!STEP_RE.test(collapse(text))) return false;
    const labelPx = px(getComputedStyle(el).fontSize);
    const { all } = siblings(el);
    return all.filter((s) => s !== el).some((s) => px(getComputedStyle(s).fontSize) > labelPx && [...collapse(s.textContent)].filter((c) => /\p{L}/u.test(c)).length >= 2);
  };
  const CHART_PARTS = new Set(["axis", "chart", "charts", "gauge", "graph", "histogram", "plot", "sparkline", "tick", "ticks", "xaxis", "yaxis"]);
  const isChartLabel = (el, text) => {
    if (!isFewWords(collapse(text), 3, 16)) return false;
    let cur = el;
    for (let d = 0; d <= 4; d++) {
      if (!cur) break;
      const tag = cur.tagName.toLowerCase();
      if (["html", "body", "main", "section", "article", "header", "footer", "nav"].includes(tag)) break;
      const cls = typeof cur.className === "string" ? cur.className : cur.getAttribute("class") || "";
      if (hasPart(cls, CHART_PARTS) || hasPart(cur.id || "", CHART_PARTS)) return true;
      cur = cur.parentElement;
    }
    const { all } = siblings(el);
    const own = el.getBoundingClientRect();
    if (all.some((s) => {
      if (!/^(canvas|svg)$/i.test(s.tagName)) return false;
      const r = s.getBoundingClientRect();
      return r.width >= 100 && r.height >= 40 && own.left + own.width / 2 >= r.left && own.left + own.width / 2 <= r.left + r.width && own.top + own.height / 2 >= r.top && own.top + own.height / 2 <= r.top + r.height;
    })) return true;
    if (getComputedStyle(el).position !== "absolute") return false;
    const tag = el.tagName, cls = el.className;
    const run = all.filter((s) => s.tagName === tag && s.className === cls && s.children.length === 0 && getComputedStyle(s).position === "absolute" && isFewWords(collapse(s.textContent), 3, 16)).map((s) => s.getBoundingClientRect());
    if (run.length < 3) return false;
    const column = run.every((r) => Math.abs(r.left - run[0].left) <= 1.5);
    const row = run.every((r) => Math.abs(r.top - run[0].top) <= 1.5);
    return column !== row;
  };
  const MICRO_LABEL_STOP_TAGS = new Set(["a", "button", "label", "summary", "select", "option", "textarea", "nav", "form", "td", "th", "dt", "dd", "legend", "figcaption", "caption", "time"]);
  const MICRO_LABEL_STOP_ROLES = new Set(["button", "link", "tab", "menuitem", "option", "checkbox", "radio", "switch", "navigation", "cell", "gridcell", "tooltip", "alert", "status"]);
  const isMicroLabel = (el) => {
    const text = collapse(el.textContent);
    if (!text || collapse(directText(el)) !== text || isHeading(el)) return false;
    let cur = el;
    while (cur) {
      const tag = cur.tagName.toLowerCase();
      const role = (cur.getAttribute("role") || "").trim().toLowerCase();
      if (MICRO_LABEL_STOP_TAGS.has(tag) || (role && MICRO_LABEL_STOP_ROLES.has(role)) || isHeading(cur)) return false;
      if (["html", "body", "main"].includes(tag)) break;
      cur = cur.parentElement;
    }
    if (hasMoney(text)) return false;
    if (isUnitMarker(el, text) || isStepMarker(el, text) || isChartLabel(el, text)) return true;
    return isFewWords(text, 4, 32) && !text.includes("%") && !/\p{N}/u.test(text) && besideHeading(el);
  };

  const MOCKUP_WORDS = new Set(["mockup", "mockups", "illustration", "illustrations"]);
  const MOCK_WORD = new Set(["mock"]);
  const MOCK_UI_PARTS = new Set(["app", "browser", "chrome", "dashboard", "desktop", "device", "editor", "frame", "laptop", "phone", "screen", "terminal", "ui", "window"]);
  const MOCKUP_COPY_PARTS = new Set(["attribution", "caption", "captions", "copyright", "credit", "credits", "license", "licence"]);
  const MOCKUP_MARKER_SKIP_TAGS = new Set(["html", "body", "main", "section", "article", "header", "footer", "nav", "aside", "figcaption"]);
  const isMockupMarker = (str) => (str ?? "").split(/\s+/).some((token) => {
    const parts = tokenParts(token);
    const has = (set) => parts.some((p) => set.has(p));
    if (has(MOCKUP_COPY_PARTS)) return false;
    return has(MOCKUP_WORDS) || (has(MOCK_WORD) && has(MOCK_UI_PARTS));
  });
  const markedMockup = (el) => {
    let inSvg = !!el.closest("svg");
    let cur = el;
    while (cur) {
      const tag = cur.tagName.toLowerCase();
      if (tag === "figcaption") return { picture: false, marked: false };
      if (!inSvg && (cur.getAttribute("role") || "").trim().toLowerCase() === "img") return { picture: true, marked: false };
      if (tag === "svg") inSvg = false;
      if (!MOCKUP_MARKER_SKIP_TAGS.has(tag)) {
        const cls = typeof cur.className === "string" ? cur.className : cur.getAttribute("class") || "";
        if (isMockupMarker(cls) || isMockupMarker(cur.id || "")) return { picture: false, marked: true };
      }
      cur = cur.parentElement;
    }
    return { picture: false, marked: false };
  };

  const FRAME_STOP_TAGS = new Set(["html", "body", "main"]);
  const FRAME_SKIP_TAGS = new Set(["section", "article", "header", "footer", "nav"]);
  const SLIDE_PARTS = new Set(["carousel", "embla", "flicking", "glide", "keen", "slick", "slide", "slider", "slides", "splide", "swiper"]);
  const PAGINATION_PARTS = new Set(["bullet", "bullets", "indicator", "indicators", "pager", "pagination"]);
  const DEMO_CONTROL_TAGS = new Set(["button", "select", "textarea", "input", "summary", "label"]);
  const DEMO_CONTROL_ROLES = new Set(["button", "link", "tab", "menuitem", "option", "checkbox", "radio", "switch"]);
  const isFrameBox = (n) => {
    const cs = getComputedStyle(n);
    return isRounded(n) && ((cs.boxShadow && cs.boxShadow !== "none") || hasBorder(n));
  };
  const isPreviewCaption = (text) => {
    const words = collapse(text).split(/\s+/).map((w) => w.replace(/[^a-z0-9]/gi, "").toLowerCase()).filter(Boolean);
    return words.length >= 1 && words.length <= 3 && words.includes("preview");
  };
  const isSampleCaption = (text) => {
    const all = collapse(text).split(/\s+/).filter(Boolean);
    if (all.length > 16) return false;
    const ENDS = [".", "!", "?", ":", ";", "。", "："];
    const COMMAS = [",", "，"];
    const SEPARATORS = ["·", "•", "|", "—", "–", "-"];
    const ILLUSTRATIVE = new Set(["illustrative", "fictional"]);
    const SAMPLE_WORDS = new Set(["sample", "example", "demo", "mock", "dummy", "placeholder"]);
    const SAMPLE_NOUNS = new Set(["data", "figures", "numbers", "values"]);
    const words = [];
    for (const raw of all) {
      if (SEPARATORS.includes(raw)) break;
      const word = raw.replace(/[^a-z0-9]/gi, "").toLowerCase();
      if (word) words.push(word);
      if (ENDS.some((e) => raw.endsWith(e)) || (COMMAS.some((c) => raw.endsWith(c)) && words.some((w) => ILLUSTRATIVE.has(w)))) break;
    }
    if (words.length < 1 || words.length > 3) return false;
    if (words.includes("illustrative")) return true;
    if (words[0] === "fictional") {
      return (words[1] === undefined || SAMPLE_NOUNS.has(words[1]) || words[1] === "company") &&
        (words[2] === undefined || SAMPLE_NOUNS.has(words[2]) || words[2] === "only");
    }
    return words.length >= 2 && SAMPLE_WORDS.has(words[0]) && SAMPLE_NOUNS.has(words[1]) && (words[2] === undefined || words[2] === "only");
  };
  const isSampleCaptionNode = (n) => {
    const SAMPLE_CAPTION_TAGS = new Set(["p", "span", "div", "small", "em", "i", "strong", "b", "figcaption"]);
    if (!SAMPLE_CAPTION_TAGS.has(n.tagName.toLowerCase()) || n.hasAttribute("role") || n.children.length > 0 || !isSampleCaption(collapse(directText(n)))) return false;
    let up = n.parentElement;
    for (let depth = 0; depth < 3; depth++) {
      if (!up) break;
      const tag = up.tagName.toLowerCase();
      const role = (up.getAttribute("role") || "").trim().toLowerCase();
      if (["code", "pre", "kbd", "samp", "a", "button", "label", "summary"].includes(tag) || isHeading(up) || (role && DEMO_CONTROL_ROLES.has(role)) || (depth === 0 && collapse(directText(up)) !== "")) return false;
      up = up.parentElement;
    }
    return true;
  };
  const hasSampleCaptionOn = (panel) => {
    let kids = [...panel.children];
    for (let i = 0; i < 3; i++) {
      if (kids.length !== 1) break;
      kids = [...kids[0].children];
    }
    if (kids.length < 2) return false;
    return [kids[0], kids[kids.length - 1]].some((edge) => {
      let level = [edge];
      let visited = 0;
      for (let d = 0; d < 4; d++) {
        const next = [];
        for (const n of level) {
          visited += 1;
          if (visited > 40) return false;
          if (isSampleCaptionNode(n)) return true;
          next.push(...n.children);
        }
        level = next;
      }
      return false;
    });
  };
  const hasSampleCaptionBeside = (c) => {
    const parent = c.parentElement;
    if (!parent || FRAME_STOP_TAGS.has(parent.tagName.toLowerCase())) return false;
    const { prev, next, all } = siblings(c);
    return [prev, next, all[0], all[all.length - 1]].filter(Boolean).some((s) => s !== c && isSampleCaptionNode(s));
  };
  const isDot = (n) => {
    const DOT_SKIP_TAGS = new Set(["a", "button", "input", "li", "svg", "img"]);
    if (DOT_SKIP_TAGS.has(n.tagName.toLowerCase()) || n.children.length > 0 || collapse(n.textContent) !== "") return false;
    const cls = typeof n.className === "string" ? n.className : n.getAttribute("class") || "";
    if (hasPart(cls, PAGINATION_PARTS)) return false;
    const r = n.getBoundingClientRect();
    if (!(r.width >= 5 && r.width <= 16 && r.height >= 5 && r.height <= 16) || Math.abs(r.width - r.height) > 1.5) return false;
    const cs = getComputedStyle(n);
    const side = Math.min(r.width, r.height);
    const first = (cs.borderRadius || "").trim().split(/\s+/)[0] || "";
    const radiusPx = first.endsWith("%") ? parseFloat(first) * side / 100 : parseFloat(first) || 0;
    if (radiusPx < side / 2 - 0.5) return false;
    const image = cs.backgroundImage || "";
    return colourAlpha(cs.backgroundColor) > 0.1 || (image && image !== "none") || hasBorder(n);
  };
  const leadsWithDotTrio = (container) => {
    const kids = [...container.children];
    if (kids.length < 3 || !kids.slice(0, 3).every(isDot) || (kids[3] && isDot(kids[3]))) return null;
    const cls = typeof container.className === "string" ? container.className : container.getAttribute("class") || "";
    if (hasPart(cls, PAGINATION_PARTS)) return null;
    const rects = kids.slice(0, 3).map((d) => d.getBoundingClientRect());
    const sameRow = rects.every((r) => Math.abs(r.top - rects[0].top) <= 1.5);
    const inOrder = rects[0].left < rects[1].left && rects[1].left < rects[2].left;
    if (!sameRow || !inOrder) return null;
    return kids.slice(0, 3);
  };
  const findDotTrio = (bar) => {
    let level = [bar];
    let visited = 0;
    for (let d = 0; d < 3; d++) {
      const next = [];
      for (const n of level) {
        visited += 1;
        if (visited > 40) return null;
        const trio = leadsWithDotTrio(n);
        if (trio) return trio;
        next.push(...n.children);
      }
      level = next;
    }
    return null;
  };
  const barHasPreviewCaption = (bar) => {
    let level = [bar];
    let visited = 0;
    for (let d = 0; d < 4; d++) {
      const next = [];
      for (const n of level) {
        visited += 1;
        if (visited > 40) return false;
        const tag = n.tagName.toLowerCase();
        if (["a", "button", "label", "select", "summary"].includes(tag) || isHeading(n) || n.hasAttribute("role")) continue;
        if (isPreviewCaption(collapse(directText(n)))) return true;
        next.push(...n.children);
      }
      level = next;
    }
    return false;
  };
  const isTextlessLayer = (n) => {
    const laidOver = (n.getAttribute("aria-hidden") || "").trim().toLowerCase() === "true" || ["absolute", "fixed"].includes(getComputedStyle(n).position);
    return laidOver && collapse(n.textContent) === "" && !findDotTrio(n);
  };
  const titleBar = (c) => {
    const all = [...c.children];
    let lead = 0;
    while (lead < all.length && isTextlessLayer(all[lead])) lead++;
    const kids = all.slice(lead);
    const bar = kids[0];
    if (!bar || kids.length < 2) return null;
    const b = bar.getBoundingClientRect();
    const w = c.getBoundingClientRect();
    const spans = b.width >= w.width * 0.6;
    const cs = getComputedStyle(c);
    const inset = (parseFloat(cs.borderTopWidth) || 0) + (parseFloat(cs.paddingTop) || 0);
    const reach = Math.min(Math.max(24, inset + 2), 40);
    const atTop = Math.abs(b.top - w.top) <= reach;
    const floor = b.height < 12 && findDotTrio(bar) ? 8 : 12;
    const isBar = b.height >= floor && b.height <= 72 && w.height >= b.height * 2;
    if (!(spans && atTop && isBar && w.width >= 120)) return null;
    return bar;
  };
  const barLeadsWithTrafficLights = (bar) => {
    const trio = findDotTrio(bar);
    if (!trio) return null;
    const d = trio[2].getBoundingClientRect();
    const b = bar.getBoundingClientRect();
    return d.left + d.width <= b.left + b.width * 0.5;
  };
  const holdsCodeSample = (c) => {
    const CODE_TAGS = new Set(["pre", "code", "kbd", "samp"]);
    const SOURCE_TEXT_TAGS = new Set(["script", "style", "noscript", "template"]);
    const MONOSPACE_FACES = new Set(["andale mono", "cascadia code", "consolas", "courier", "courier new", "fira code", "hack", "inconsolata", "lucida console", "menlo", "monaco", "source code pro"]);
    const isMonospaceFamily = (family) => {
      const first = (family || "").split(",")[0].trim().replace(/^["']|["']$/g, "").toLowerCase();
      return MONOSPACE_FACES.has(first) || first.split(/[^a-z0-9]/).some((w) => ["mono", "monospace", "monospaced", "sfmono"].includes(w));
    };
    let code = 0, all = 0;
    const stack = [[c, false]];
    let visited = 0;
    while (stack.length) {
      const [n, inCode] = stack.pop();
      visited += 1;
      if (visited > 2000) break;
      const tag = n.tagName.toLowerCase();
      if (SOURCE_TEXT_TAGS.has(tag) || getComputedStyle(n).display === "none") continue;
      const shown = !["hidden", "collapse"].includes(getComputedStyle(n).visibility);
      const here = inCode || CODE_TAGS.has(tag);
      const codeHere = here || isMonospaceFamily(getComputedStyle(n).fontFamily);
      const chars = shown ? [...directText(n)].filter((ch) => !/\s/.test(ch)).length : 0;
      all += chars;
      if (codeHere) code += chars;
      for (const k of n.children) stack.push([k, here]);
    }
    return all > 0 && code * 2 > all;
  };
  const landmarkHoldsThePage = (c) => {
    let stack = [...c.children];
    let visited = 0;
    while (stack.length) {
      const n = stack.pop();
      visited += 1;
      if (visited > 2000) return true;
      if (n.tagName.toLowerCase() === "h1") return true;
      stack.push(...n.children);
    }
    return false;
  };
  const readTransform = (cs) => {
    const t = cs.transform || "none";
    const m3 = /matrix3d\(([^)]+)\)/.exec(t);
    if (m3) {
      const n = m3[1].split(",").map(parseFloat);
      const tilt = Math.max(Math.abs(n[2]), Math.abs(n[6]), Math.abs(n[8]), Math.abs(n[9]));
      return { tilt3d: tilt >= 0.02, scale: null, turn: 0 };
    }
    const m = /matrix\(([^)]+)\)/.exec(t);
    if (m) {
      const n = m[1].split(",").map(parseFloat);
      const sx = Math.hypot(n[0], n[1]);
      const sy = Math.hypot(n[2], n[3]);
      const scale = Math.abs(sx - sy) < 0.02 ? sx : null;
      const turn = Math.atan2(n[1], n[0]);
      return { tilt3d: false, scale, turn };
    }
    const sp = /scale\(([^)]+)\)/.exec(cs.scale || "");
    if (sp) {
      const parts = sp[1].split(/\s+/).map(parseFloat);
      const scale = parts.length === 1 || Math.abs(parts[0] - parts[1]) < 0.02 ? parts[0] : null;
      return { tilt3d: false, scale, turn: 0 };
    }
    return { tilt3d: false, scale: 1, turn: 0 };
  };
  const isTransformedFrame = (c) => {
    const r = c.getBoundingClientRect();
    if (r.width < 120 || r.height < 80) return false;
    const { tilt3d, scale, turn } = readTransform(getComputedStyle(c));
    if (tilt3d) return true;
    const turned = Math.abs(Math.sin(turn || 0)) >= 0.052;
    const tiltFree = Math.abs(Math.sin(turn || 0)) < 0.01 || turned;
    return scale !== null && scale >= 0.3 && scale <= 0.85 && scale !== 1 && tiltFree && isFrameBox(c);
  };
  const isSizedFrameBox = (c) => {
    const r = c.getBoundingClientRect();
    return r.width >= 120 && r.height >= 80 && isFrameBox(c);
  };
  const isScaledWrapper = (c) => {
    const r = c.getBoundingClientRect();
    if (r.width < 120 || r.height < 80) return false;
    const { tilt3d, scale, turn } = readTransform(getComputedStyle(c));
    return !tilt3d && Math.abs(Math.sin(turn || 0)) < 0.01 && scale !== null && scale >= 0.3 && scale <= 0.85;
  };
  const CLOCK_RE = /^(?:[01]?\d|2[0-3]):[0-5]\d$/;
  const inStatusBar = (clock, frame) => {
    const row = clock.parentElement;
    if (!row) return false;
    const r = row.getBoundingClientRect();
    if (r.height > 36 || r.width < frame.width * 0.7) return false;
    const kids = [...row.children];
    const edge = kids[0] === clock || kids[kids.length - 1] === clock;
    return edge && kids.some((k) => k !== clock && !/\p{L}/u.test(k.textContent));
  };
  const holdsStatusClock = (c, frame) => {
    let level = [...c.children];
    let visited = 0;
    for (let d = 0; d < 6; d++) {
      const next = [];
      for (const n of level) {
        visited += 1;
        if (visited > 80) return false;
        const b = n.getBoundingClientRect();
        if (b.top > frame.top + 50) continue;
        if (n.children.length === 0) {
          const inBand = b.top >= frame.top - 1 && b.left >= frame.left - 1 && b.left + b.width <= frame.left + frame.width + 1;
          if (inBand && CLOCK_RE.test(directText(n).trim()) && inStatusBar(n, frame)) return true;
        }
        next.push(...n.children);
      }
      level = next;
    }
    return false;
  };
  const isPhoneFrame = (c) => {
    const r = c.getBoundingClientRect();
    if (r.width < 120 || r.width > 500) return false;
    const aspect = r.height / r.width;
    if (aspect < 1.6 || aspect > 2.4) return false;
    const cs = getComputedStyle(c);
    const first = (cs.borderRadius || "").trim().split(/\s+/)[0] || "";
    const radiusPx = first.endsWith("%") ? parseFloat(first) * r.width / 100 : parseFloat(first) || 0;
    if (radiusPx < 16) return false;
    const image = cs.backgroundImage || "";
    if (!((cs.boxShadow && cs.boxShadow !== "none") || hasBorder(c) || colourAlpha(cs.backgroundColor) >= 0.5 || (image && image !== "none"))) return false;
    if (!holdsStatusClock(c, r)) return false;
    const pageWidth = document.documentElement.getBoundingClientRect().width;
    if (!(pageWidth > 0 && r.width < pageWidth * 0.9)) return false;
    return !landmarkHoldsThePage(c);
  };
  const isDemoWindow = (c) => {
    const bar = titleBar(c);
    if (!bar) return false;
    const leads = barLeadsWithTrafficLights(bar);
    if (leads === true && !holdsCodeSample(c)) return true;
    if (leads === true) return isFrameBox(c) && barHasPreviewCaption(bar);
    if (leads === false) return false;
    return isFrameBox(c) && barHasPreviewCaption(bar);
  };
  const isTrafficLightWindow = (c) => {
    const bar = titleBar(c);
    if (!bar) return false;
    const trio = findDotTrio(bar);
    const measured = c.getBoundingClientRect().width > 0 && bar.getBoundingClientRect().width > 0 && !!trio && trio.every((d) => d.getBoundingClientRect().width > 0);
    return measured && barLeadsWithTrafficLights(bar) === true && !landmarkHoldsThePage(c) && !holdsCodeSample(c);
  };
  const framedWalk = (el, passedFrame) => {
    let cur = el;
    let depth = 0;
    let aboveFrame = 0;
    while (cur) {
      const tag = cur.tagName.toLowerCase();
      if (FRAME_STOP_TAGS.has(tag) || tag === "figcaption") return null;
      const role = (cur.getAttribute("role") || "").trim().toLowerCase();
      if ((tag === "a" && cur.hasAttribute("href")) || DEMO_CONTROL_TAGS.has(tag) || (role && DEMO_CONTROL_ROLES.has(role))) return null;
      const cls = typeof cur.className === "string" ? cur.className : cur.getAttribute("class") || "";
      if (hasPart(cls, SLIDE_PARTS)) return null;
      if (depth > 0 && !FRAME_SKIP_TAGS.has(tag) && (isTransformedFrame(cur) || isDemoWindow(cur) || (passedFrame && isScaledWrapper(cur)) || isPhoneFrame(cur))) return "chrome";
      if (depth > 0 && FRAME_SKIP_TAGS.has(tag) && isTrafficLightWindow(cur)) return "chrome";
      if (depth > 0 && !FRAME_SKIP_TAGS.has(tag) && isSizedFrameBox(cur)) {
        if (hasSampleCaptionOn(cur)) return "captioned";
        passedFrame = true;
        aboveFrame = 0;
      }
      if (passedFrame) {
        if (aboveFrame <= 4 && hasSampleCaptionBeside(cur)) return "captioned";
        aboveFrame += 1;
      }
      depth += 1;
      if (depth > 24) return null;
      cur = cur.parentElement;
    }
    return null;
  };
  const inFramedDemo = (el) => {
    const text = collapse(el.textContent);
    if (isPreviewCaption(text)) return false;
    const result = framedWalk(el, false);
    if (result === "chrome") return true;
    if (result === "captioned") return !isSampleCaption(text);
    return false;
  };
  const inMock = (el) => {
    const { picture, marked } = markedMockup(el);
    if (picture) return true;
    const text = collapse(el.textContent);
    if (!text) return false;
    if ((marked || inFramedDemo(el)) && !isSentenceCopy(text)) return true;
    return false;
  };

  const buttonTokens = (cls) => (cls || "").split(/\s+/).some((t) => { const l = t.toLowerCase(); return l === "btn" || l.endsWith("-btn") || l.endsWith("_btn"); });
  const isFinePrint = (el) => {
    // The element is under 15 px here (the loop stays under 11 px). It is fine
    // print when a small tag or a legal marker within 3 levels marks it, or a
    // leading footnote mark opens it, and it is not a heading, a label, or a
    // control's text.
    if (isHeading(el) || el.closest("label") || el.closest(CONTROL)) return false;
    const MARKERS = new Set(["legal", "fineprint", "fine-print", "smallprint", "small-print", "disclaimer", "footnote", "copyright", "terms", "disclosure"]);
    let cur = el;
    for (let d = 0; d <= 3; d++) {
      if (!cur) break;
      if (cur.tagName.toLowerCase() === "small") return true;
      const cls = typeof cur.className === "string" ? cur.className : cur.getAttribute("class") || "";
      const id = cur.id || "";
      const tokens = [...cls.split(/\s+/), ...(id ? [id] : [])];
      if (tokens.some((t) => MARKERS.has(t.toLowerCase()))) return true;
      cur = cur.parentElement;
    }
    const text = collapse(el.textContent);
    if (/^[*†‡§¹²³]/.test(text)) return true;
    const sup = el.children.length === 1 ? el.children[0] : null;
    if (sup && sup.tagName.toLowerCase() === "sup" && [...collapse(sup.textContent)].length <= 3 && /^[*†‡§¹²³]+$/.test(collapse(sup.textContent)) && [...text].length >= 60) return true;
    return false;
  };
  const isButtonLabel = (el) => {
    let cur = el;
    for (let level = 0; level < 3; level++) {
      if (!cur) return false;
      if (cur !== el && collapse(cur.textContent).length > 80) return false;
      const cls = typeof cur.className === "string" ? cur.className : cur.getAttribute("class") || "";
      if (buttonTokens(cls)) return !isFinePrint(el);
      cur = cur.parentElement;
    }
    return false;
  };

  for (const el of document.querySelectorAll("body *")) {
    const cs = getComputedStyle(el);
    const size = parseFloat(cs.fontSize) || 0;
    if (!(size > 0 && size < 11)) continue;
    const dt = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("").trim();
    if (dt.length < 2) continue;
    if (skipTags.has(el.tagName.toLowerCase())) continue;
    if (el.closest("sub, sup")) continue;
    if (el.closest(EXEMPT)) continue;
    const interactive = !!el.closest(CONTROL);
    const furniture = !!el.closest(FURNITURE);
    const smallprint = !!el.closest(SMALLPRINT);
    const floor = !interactive && smallprint ? 10 : 11;
    if (!(floor - size >= 0.1)) continue;
    const drawnAsButton = isButtonLabel(el);
    if (!(interactive || furniture || drawnAsButton || dt.length <= 20)) continue;
    const advisory = !interactive && (isMicroLabel(el) || inMock(el));
    out.push({
      check: "undersized-ui-text",
      severity: "warning",
      message: `A ${interactive ? "control" : "label"} is ${size}px, under the ${floor}px functional-text floor.`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: `${size}px functional text "${dt.slice(0, 40)}" (below ${floor}px floor)`,
      values: { fontSizePx: size, floorPx: floor },
      advisory,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "undersized-ui-text", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

The static engine cannot resolve a size that needs a real layout box, and it
cannot run the code-run test (a monospace family, `white-space` starting
with `pre`, and text that reads as code); it still exempts `pre` and `code`
contexts. The interactive test reads a `tabindex` box as a control only when
it holds at most 80 characters, so a large focusable region is content, not
a control. The static button leg is `is_button_label`. It reads the same
token set (`btn`, or a token ending in `-btn` or `_btn`), the same walk
(the text's own box plus two wrapper levels), and the same 80-character cap
on a wrapper. It applies the fine-print stand-down itself; that is parity,
not a static-engine limit. Fine print is read only under 15 px, so a small
marked label at body size is never fine print.
A micro-label holds no currency sign and no digit, and text in or under a
control never reports as advisory. A micro-label reports as advisory, and
text in a mockup reports as advisory, so the automation gate does not fail
on them. The Node fallback runs the drawn-as-button leg and the advisory
forms too; its one disclosed limit stays the code-run test.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[fontSize and own text]
  B --> C[below 11px, or below 10px smallprint]
  C --> D[interactive, furniture, button, or short text]
  D --> E[pass, fail, or advisory]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### The floors and the tolerance

```rust
// crates/foundation/src/rules/text.rs:163-184
pub const UI_TEXT_FLOOR_PX: f64 = 11.0;

pub const SMALLPRINT_TEXT_FLOOR_PX: f64 = 10.0;

pub const UI_TEXT_FLOOR_TOLERANCE_PX: f64 = 0.1;

pub fn is_under_ui_text_floor(font_size: f64, floor: f64) -> bool {
    let shortfall = js::math_round((floor - font_size) * 1000.0);
    shortfall >= js::math_round(UI_TEXT_FLOOR_TOLERANCE_PX * 1000.0)
}
```

### The role selectors

```rust
// crates/core/src/browser/quality.rs:74, 230, 257
const EXEMPT_CONTEXT: &str = "pre, code, kbd, samp, var, svg, [aria-hidden=\"true\"], [class*=\"terminal\" i], [class*=\"console\" i], [class*=\"code\" i], [class*=\"mock\" i], [class*=\"editor\" i], [class*=\"syntax\" i], [class*=\"diff\" i]";

const FURNITURE_ELEMENTS: &str = "nav, [role=\"navigation\"], td, th, [role=\"gridcell\"], [role=\"cell\"], caption, figcaption, dt, dd, footer";

const SMALLPRINT: &str = "small, footer, [class*=\"legal\" i], [class*=\"copyright\" i], [class*=\"fineprint\" i], [class*=\"fine-print\" i], [class*=\"smallprint\" i], [class*=\"small-print\" i], [class*=\"disclaimer\" i], [class*=\"disclosure\" i], [class*=\"footnote\" i]";
```

### The furniture class parts

`class_names_furniture` reads the class parts below.

```rust
// crates/core/src/checks/decorative_text.rs:427-433
const FURNITURE_WORDS: &[&str] = &[
    "meta", "label", "badge", "chip", "pill", "tag", "kicker", "eyebrow", "breadcrumb",
    "timestamp", "category", "caption", "nav",
];

const FURNITURE_FALSE_FRIENDS: &[&str] = &["pillar", "pillars", "navy"];
```

### Helper predicates

The code-run test:

```rust
// crates/core/src/checks/text_rules.rs:416-427, 451-473
const MONOSPACE_FACES: &[&str] = &[
    "andale mono",
    "cascadia code",
    "consolas",
    "courier",
    "courier new",
    "fira code",
    "hack",
    "inconsolata",
    "lucida console",
    "menlo",
    "monaco",
    "source code pro",
];

pub fn reads_as_code(text: &str) -> bool {
    text.chars()
        .any(|c| matches!(c, '{' | '}' | '[' | ']' | '<' | '>' | '=' | ';' | '"' | '`' | '\\' | '_'))
}

pub fn is_monospace_family(font_family: &str) -> bool {
    let first = font_family
        .split(',')
        .next()
        .unwrap_or("")
        .trim()
        .trim_matches(|c| c == '"' || c == '\'')
        .to_ascii_lowercase();
    MONOSPACE_FACES.contains(&first.as_str())
        || first
            .split(|c: char| !c.is_ascii_alphanumeric())
            .any(|w| matches!(w, "mono" | "monospace" | "monospaced" | "sfmono"))
}
```

The button-box test:

```rust
// crates/core/src/browser/quality.rs:200-231
fn class_names_button(class: &str) -> bool {
    class.split_ascii_whitespace().any(|token| {
        let t = js::to_lower_case(token);
        t == "btn" || t.ends_with("-btn") || t.ends_with("_btn")
    })
}

const BUTTON_BOX_LEVELS: usize = 3;

fn is_button_box(dom: &dyn Dom, el: ElId) -> bool {
    let mut cur = Some(el);
    for _ in 0..BUTTON_BOX_LEVELS {
        let Some(c) = cur else { return false };
        if c != el && utf16_len(js::trim(&collapse_ws(&dom.text_content(c)))) > FOCUSABLE_CONTROL_MAX_CHARS {
            return false;
        }
        if dom.attr(c, "class").is_some_and(|cls| class_names_button(&cls)) {
            return true;
        }
        cur = dom.parent(c);
    }
    false
}
```

`FOCUSABLE_CONTROL_MAX_CHARS` is 80.

The render and visibility gates:

```rust
// crates/foundation/src/rules/text.rs:218, 223-227
pub const SR_ONLY_SELECTOR: &str = ".sr-only, .visually-hidden, .visuallyhidden, .screen-reader, .screen-reader-only, .screenreader, .a11y-hidden, .hidden-visually, [class*=\"sr-only\" i], [class*=\"visually-hidden\" i], [class*=\"visuallyhidden\" i], [class*=\"screen-reader\" i], [class*=\"screenreader\" i]";

pub const NON_RENDERED_TAGS: &[&str] = &[
    "script", "style", "title", "noscript", "template", "head", "meta", "link", "base", "param",
    "source", "track", "datalist", "col", "colgroup", "area",
];
```

```rust
// crates/core/src/browser/quality.rs:47-50, 1643-1671
re!(CLIP_RECT_RE, format!(r"rect\({}*0", js::WS));
re!(
    CLIP_INSET_RE,
    format!(r"inset\({}*(?:50%|99|100%)", js::WS)
);

pub fn is_visually_hidden(dom: &dyn Dom, el: ElId) -> bool {
    if matches_or_closest(dom, el, SR_ONLY_SELECTOR) {
        return true;
    }
    let pos = dom.style(el, "position");
    if pos == "absolute" || pos == "fixed" {
        let clip = dom.style(el, "clip");
        let clip_path = {
            let a = dom.style(el, "clipPath");
            if !a.is_empty() {
                a
            } else {
                let b = dom.style(el, "webkitClipPath");
                if !b.is_empty() {
                    b
                } else {
                    dom.style(el, "clip-path")
                }
            }
        };
        if CLIP_RECT_RE.is_match(&clip) || CLIP_INSET_RE.is_match(&clip_path) {
            return true;
        }
        let w = parse_float(&dom.style(el, "width"));
        let h = parse_float(&dom.style(el, "height"));
        let overflow = dom.style(el, "overflow");
        if (w == 1.0 || h == 1.0) && (overflow == "hidden" || overflow == "clip") {
            return true;
        }
    }
    false
}
```

```rust
// crates/core/src/browser/quality.rs:1867-1885
pub fn is_non_rendered_text(dom: &dyn Dom, el: ElId, tag: &str) -> bool {
    let t = js::to_lower_case(tag);
    if NON_RENDERED_TAGS.contains(&t.as_str()) {
        return true;
    }
    if closest_or_none(dom, el, "head").is_some() {
        return true;
    }
    if dom.style(el, "display") == "none" {
        return true;
    }
    let vis = dom.style(el, "visibility");
    if vis == "hidden" || vis == "collapse" {
        return true;
    }
    false
}
```

The fine-print and mock closures the browser block calls:

```rust
// crates/core/src/browser/quality.rs:2216-2223
let fine_print_tier = || *fine_print.get_or_init(|| super::text_context::fine_print_dom(dom, el));
let is_fine_print = || fine_print_tier() != FinePrint::No;
let in_mock = || *mock.get_or_init(|| super::text_context::in_mock_context_dom(dom, el));
```

```rust
// crates/core/src/checks/text_context.rs:1376-1396 (the fine-print gate)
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
    // label, not fine print. Then the walk reads `small` or a legal marker
    // up to FINE_PRINT_MARKER_DEPTH levels; a legal-block marker makes it
    // Exempt, a `small` or advisory marker makes it Advisory, and a leading
    // footnote mark alone stays Advisory.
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

`FINE_PRINT_MAX_PX` is 15.0 and `FINE_PRINT_MARKER_DEPTH` is 3. A marker
counts as a whole token (`legal`, `fine-print`, `footnote_2`), never as a
part of a longer word. The strict block markers are `legal, fineprint,
fine-print, smallprint, small-print, disclaimer, footnote`; `disclosure` is
strict only in the plural.

The advisory-form predicates:

```rust
// crates/core/src/browser/text_context.rs:89-107
pub fn in_mock_context_dom(dom: &dyn Dom, el: ElId) -> bool {
    classify_decorative_text(&super::decorative_text::decorative_text_facts_dom(dom, el))
        == Some(DecorativeShape::Mockup)
}

pub fn is_micro_label_dom(dom: &dyn Dom, el: ElId) -> bool {
    text_context::is_micro_label(&DomNode::new(dom, el))
}
```

```rust
// crates/core/src/checks/text_context.rs:1692-1716
pub fn is_micro_label<N: ContextNode>(el: &N) -> bool {
    let text = collapse(&el.text());
    if text.is_empty() || collapse(&el.direct_text()) != text || is_heading(el) {
        return false;
    }
    let mut cur = Some(el.clone());
    while let Some(c) = cur {
        let tag = c.tag();
        if MICRO_LABEL_STOP_TAGS.contains(&tag.as_str())
            || c.attr("role").is_some_and(|r| MICRO_LABEL_STOP_ROLES.contains(&r.trim().to_lowercase().as_str()))
            || is_heading(&c)
        {
            return false;
        }
        if FRAME_STOP_TAGS.contains(&tag.as_str()) {
            break;
        }
        cur = c.parent();
    }
    if has_money(&text) {
        return false;
    }
    if is_unit_marker(el, &text) || is_step_marker(el, &text) || is_chart_label(el, &text) {
        return true;
    }
    is_few_words(&text, MICRO_LABEL_MAX_WORDS, MICRO_LABEL_MAX_CHARS)
        && !text.contains('%')
        && !text.chars().any(|c| c.is_numeric())
        && beside_heading(el)
}
```

`MICRO_LABEL_MAX_WORDS` is 4 and `MICRO_LABEL_MAX_CHARS` is 32.
`MICRO_LABEL_STOP_TAGS` covers `a, button, label, summary, select, option,
textarea, nav, form, td, th, dt, dd, legend, figcaption, caption, time`, and
`MICRO_LABEL_STOP_ROLES` covers `button, link, tab, menuitem, option,
checkbox, radio, switch, navigation, cell, gridcell, tooltip, alert,
status`. `in_mock` is true when `classify_decorative_text` returns the
mockup shape. The element is a mockup when an ancestor is an HTML element
marked `role="img"` outside any `svg`; or when an ancestor's class or id
names an illustration mockup (`mockup`, `illustration`, or `mock` beside a
user-interface word, with no credit or caption part, and not on `html, body,
main, section, article, header, footer, nav, aside, figcaption`) or is a
framed demo (a window with traffic-light dots, a device frame scaled or
tilted, or a frame box under a sample caption), and the text is not a full
sentence.

### The mockup shape

`in_mock` is the mockup shape of `classify_decorative_text`. The decision
and its closed token sets follow.

```rust
// crates/core/src/checks/decorative_text.rs:173-238
pub enum DecorativeShape {
    AvatarInitials,
    VersionStamp,
    Signature,
    Mockup,
    Wordmark,
    GhostWord,
}

pub fn classify_decorative_text(f: &DecorativeTextFacts) -> Option<DecorativeShape> {
    if f.picture_ancestor {
        return Some(DecorativeShape::Mockup);
    }
    if f.text.is_empty() {
        return None;
    }
    if (f.mockup_ancestor || f.framed_demo) && !is_sentence_copy(&f.text) {
        return Some(DecorativeShape::Mockup);
    }
    if !f.in_control
        && !f.control_label
        && is_wordmark_size(f.font_size_px, f.largest_h1_px)
        && f.shown_opacity <= WORDMARK_MAX_OPACITY
        && names_the_site(&f.text, &f.site_names)
    {
        return Some(DecorativeShape::Wordmark);
    }
    if !f.in_control
        && !f.control_label
        && f.font_size_px.is_finite()
        && f.font_size_px >= WORDMARK_MIN_PX
        && f.ghost_marked
        && !f.names_page_heading
        && (f.shown_opacity <= WORDMARK_MAX_OPACITY || f.faint_ground)
    {
        return Some(DecorativeShape::GhostWord);
    }
    if f.avatar_box
        && !f.control_label
        && !f.in_kbd
        && is_initials(&f.text)
        && !is_icon_letter(&f.text)
    {
        return Some(DecorativeShape::AvatarInitials);
    }
    if !f.in_heading && !f.control_label {
        if is_version_stamp(&f.text) {
            return Some(DecorativeShape::VersionStamp);
        }
        let by_marker = f.signature_marked && is_name_like(&f.text, false);
        let by_face = is_handwriting_face(&f.font_family) && is_name_like(&f.text, true);
        if by_marker || by_face {
            return Some(DecorativeShape::Signature);
        }
    }
    None
}
```

Sentence copy:

```rust
// crates/core/src/checks/decorative_text.rs:291-295
pub fn is_sentence_copy(text: &str) -> bool {
    let words = text.split_whitespace().count();
    let ends = text.trim_end().ends_with(['.', '!', '?', '。', '！', '？']);
    words >= 8 || (words >= 5 && ends)
}
```

The marker read:

```rust
// crates/core/src/checks/decorative_text.rs:415-424, 466-511
const MOCK_UI_PARTS: &[&str] = &[
    "app", "browser", "chrome", "dashboard", "desktop", "device", "editor", "frame", "laptop",
    "phone", "screen", "terminal", "ui", "window",
];
const MOCKUP_COPY_PARTS: &[&str] = &[
    "attribution", "caption", "captions", "copyright", "credit", "credits", "license",
    "licence",
];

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

pub fn is_mockup_marker(class_or_id: &str) -> bool {
    class_or_id.split_whitespace().any(|token| {
        let parts = token_parts(token);
        let has = |set: &[&str]| parts.iter().any(|p| set.contains(&p.as_str()));
        if has(MOCKUP_COPY_PARTS) {
            return false;
        }
        has(&["mockup", "mockups", "illustration", "illustrations"])
            || (has(&["mock"]) && has(MOCK_UI_PARTS))
    })
}

pub const MOCKUP_MARKER_SKIP_TAGS: &[&str] = &[
    "html", "body", "main", "section", "article", "header", "footer", "nav", "aside",
    "figcaption",
];
```

The picture and mockup-marker facts the browser reads:

```rust
// crates/core/src/browser/decorative_text.rs:74-100
fn marked_mockup(dom: &dyn Dom, el: ElId) -> (bool, bool) {
    let mut in_svg = closest_or_none(dom, el, "svg").is_some();
    let mut cur = Some(el);
    while let Some(c) = cur {
        let tag = tag_lower(dom, c);
        if tag == "figcaption" {
            return (false, false);
        }
        if !in_svg && dom.attr(c, "role").is_some_and(|r| js::trim(&r).eq_ignore_ascii_case("img")) {
            return (true, false);
        }
        if tag == "svg" {
            in_svg = false;
        }
        if !MOCKUP_MARKER_SKIP_TAGS.contains(&tag.as_str())
            && (is_mockup_marker(&class_attr(dom, c))
                || is_mockup_marker(&dom.attr(c, "id").unwrap_or_default()))
        {
            return (false, true);
        }
        cur = dom.parent(c);
    }
    (false, false)
}
```

The framed-demo fact is `in_framed_demo`:

```rust
// crates/core/src/checks/text_context.rs:1029-1050, 1055-1134
pub fn in_framed_demo<N: ContextNode>(el: &N) -> bool {
    let text = collapse(&el.text());
    if is_preview_caption(&text) {
        return false;
    }
    match framed_walk(el, false) {
        Some(Frame::Chrome) => true,
        Some(Frame::Captioned) => !is_sample_caption(&text),
        None => false,
    }
}

enum Frame {
    Chrome,
    Captioned,
}

fn framed_walk<N: ContextNode>(el: &N, mut passed_frame: bool) -> Option<Frame> {
    let mut cur = Some(el.clone());
    let mut depth = 0usize;
    let mut above_frame = 0usize;
    while let Some(c) = cur {
        let tag = c.tag();
        if FRAME_STOP_TAGS.contains(&tag.as_str()) || tag == "figcaption" {
            return None;
        }
        if (tag == "a" && c.attr("href").is_some())
            || DEMO_CONTROL_TAGS.contains(&tag.as_str())
            || c.attr("role").is_some_and(|r| DEMO_CONTROL_ROLES.contains(&r.trim().to_lowercase().as_str()))
        {
            return None;
        }
        if has_part(&c.class_list(), SLIDE_PARTS) {
            return None;
        }
        if depth > 0
            && !FRAME_SKIP_TAGS.contains(&tag.as_str())
            && (is_transformed_frame(&c)
                || is_demo_window(&c)
                || (passed_frame && is_scaled_wrapper(&c))
                || is_phone_frame(&c))
        {
            return Some(Frame::Chrome);
        }
        if depth > 0 && FRAME_SKIP_TAGS.contains(&tag.as_str()) && is_traffic_light_window(&c) {
            return Some(Frame::Chrome);
        }
        if depth > 0 && !FRAME_SKIP_TAGS.contains(&tag.as_str()) && is_sized_frame_box(&c) {
            if has_sample_caption_on(&c) {
                return Some(Frame::Captioned);
            }
            passed_frame = true;
            above_frame = 0;
        }
        if passed_frame {
            if above_frame <= SAMPLE_CAPTION_BESIDE_LEVELS && has_sample_caption_beside(&c) {
                return Some(Frame::Captioned);
            }
            above_frame += 1;
        }
        depth += 1;
        if depth > 24 {
            return None;
        }
        cur = c.parent();
    }
    None
}

pub fn is_demo_frame<N: ContextNode>(el: &N) -> bool {
    if FRAME_SKIP_TAGS.contains(&el.tag().as_str()) {
        return !has_part(&el.class_list(), SLIDE_PARTS) && is_traffic_light_window(el);
    }
    !has_part(&el.class_list(), SLIDE_PARTS)
        && (is_transformed_frame(el)
            || is_demo_window(el)
            || is_phone_frame(el)
            || (is_sized_frame_box(el) && (has_sample_caption_on(el) || framed_walk(el, true).is_some())))
}
```

The captions the walk reads:

```rust
// crates/core/src/checks/text_context.rs:355-362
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
// crates/core/src/checks/text_context.rs:370-445
const SAMPLE_WORDS: &[&str] = &["sample", "example", "demo", "mock", "dummy", "placeholder"];
const SAMPLE_NOUNS: &[&str] = &["data", "figures", "numbers", "values"];
const SAMPLE_CAPTION_MAX_WORDS: usize = 16;
const SAMPLE_CAPTION_TAGS: &[&str] =
    &["p", "span", "div", "small", "em", "i", "strong", "b", "figcaption"];
const ILLUSTRATIVE_WORDS: &[&str] = &["illustrative", "fictional"];
const SAMPLE_CAPTION_BESIDE_LEVELS: usize = 4;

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
// crates/core/src/checks/text_context.rs:450-523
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

The geometric predicates the walk calls, with their constants: `FRAME_STOP_TAGS`
is `html, body, main`. `FRAME_SKIP_TAGS` is `section, article, header,
footer, nav`. `DEMO_CONTROL_TAGS` is `button, select, textarea, input,
summary, label`; `DEMO_CONTROL_ROLES` is `button, link, tab, menuitem,
option, checkbox, radio, switch`. `SLIDE_PARTS` names carousel slides
(`carousel, embla, flicking, glide, keen, slick, slide, slider, slides,
splide, swiper`). `is_frame_box` is rounded corners plus a border on all
four sides or a shadow. `is_sized_frame_box` is a known size of at least
`FRAME_MIN_WIDTH_PX` (120) by `FRAME_MIN_HEIGHT_PX` (80) and a frame box.
`is_transformed_frame` is frame-sized and either tilted in 3D (a tilt sine
of at least `TILT_MIN_SIN` 0.02, about 1.15 degrees) or scaled uniformly
between `FRAME_SCALE_MIN` 0.3 and `FRAME_SCALE_MAX` 0.85 with no turn, or
with a turn of at least `ROTATION_MIN_SIN` 0.052 (3 degrees), and a frame
box. `is_scaled_wrapper` is a box of at least 120 by 80 scaled 0.3 to 0.85
with no tilt and no turn. `is_demo_window` is a first-child title bar that
spans 0.6 of the width, sits within 40 px of the top, is 8 to 72 px tall
under a box at least twice as tall and 120 px wide, and carries three
traffic-light dots at its leading edge, or a frame box whose bar holds a
preview caption. `is_traffic_light_window` is the measured title bar and its
leading dot trio, not a landmark that holds the page's `h1` or half its
text, and not a code sample. `is_phone_frame` is 120 to 500 px wide, 1.6 to
2.4 times as tall as wide, corners rounded at least 16 px, painted or
bordered or shadowed, an `h:mm` status clock in its top 50 px, narrower than
0.9 of the page, and not a landmark that holds the page. A title-bar dot is
5 to 16 px, near square, rounded, and painted.

### The micro-label markers

The closed unit list, the number and step patterns, and the display-title
thresholds:

```rust
// crates/core/src/checks/text_context.rs:1466-1525
pub const MICRO_LABEL_MAX_WORDS: usize = 4;
pub const MICRO_LABEL_MAX_CHARS: usize = 32;
pub const CHART_LABEL_MAX_WORDS: usize = 3;
pub const CHART_LABEL_MAX_CHARS: usize = 16;
pub const UNIT_NUMBER_SCALE: f64 = 1.3;
pub const DISPLAY_TITLE_SCALE: f64 = 1.5;
pub const DISPLAY_TITLE_MIN_PX: f64 = 18.0;
pub const PLOT_MIN_WIDTH_PX: f64 = 100.0;
pub const PLOT_MIN_HEIGHT_PX: f64 = 40.0;

const UNITS: &[&str] = &[
    "%", "d", "day", "days", "h", "hr", "hrs", "hour", "hours", "m", "min", "mins", "minute",
    "minutes", "s", "sec", "secs", "second", "seconds", "ms", "wk", "wks", "week", "weeks", "mo",
    "mos", "month", "months", "yr", "yrs", "year", "years", "kb", "mb", "gb", "tb", "px", "pt",
    "hz", "khz", "mhz", "ghz", "fps", "bpm", "rpm", "km", "cm", "mm", "mi", "ft", "kg", "g",
    "mg", "lb", "lbs", "oz", "ml", "l", "kwh", "kw", "w", "v", "mph", "kph", "°c", "°f", "°",
    "x", "pts", "일", "시간", "분", "초", "日", "時間", "分", "秒", "天", "小时", "分钟",
];

static NUMBER_RE: Lazy<Regex> =
    Lazy::new(|| Regex::new(r"^[+\-−~≈<>]?\d[\d.,:]*[kKmMbB+]?$").expect("NUMBER_RE"));
static STEP_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(r"(?i)^(?:0\d|\d{1,2}[.)]|(?:step|no\.?|#)\s?\d{1,2})$").expect("STEP_RE")
});

fn has_money(text: &str) -> bool {
    text.chars().any(|c| matches!(c, '$' | '€' | '£' | '¥' | '₩' | '₹' | '₽' | '₺' | '₫' | '฿'))
}

fn is_few_words(text: &str, max_words: usize, max_chars: usize) -> bool {
    !text.is_empty()
        && word_count(text) <= max_words
        && text.chars().count() <= max_chars
        && !has_money(text)
        && !text.ends_with(['.', '!', '?', '。', '！', '？'])
}
```

```rust
// crates/core/src/checks/text_context.rs:1543-1624
fn is_display_title(n: &impl ContextNode, label_px: f64) -> bool {
    let text = collapse(&n.text());
    let size = n.font_size();
    !text.is_empty()
        && collapse(&n.direct_text()) == text
        && word_count(&text) <= 8
        && !is_sentence_copy(&text)
        && !has_money(&text)
        && !text.chars().any(|c| c.is_numeric())
        && text.chars().filter(|c| c.is_alphabetic()).count() >= 2
        && size >= DISPLAY_TITLE_MIN_PX
        && size >= label_px * DISPLAY_TITLE_SCALE
}

fn is_unit_marker<N: ContextNode>(el: &N, text: &str) -> bool {
    let unit = text.trim_end_matches('.').to_lowercase();
    if !UNITS.contains(&unit.as_str()) {
        return false;
    }
    let label_px = el.font_size();
    let (prev, next, _) = siblings(el);
    [prev, next].into_iter().flatten().any(|s| {
        NUMBER_RE.is_match(&collapse(&s.text())) && s.font_size() >= label_px * UNIT_NUMBER_SCALE
    })
}

fn is_step_marker<N: ContextNode>(el: &N, text: &str) -> bool {
    if !STEP_RE.is_match(text) {
        return false;
    }
    let label_px = el.font_size();
    let (_, _, all) = siblings(el);
    all.iter().filter(|s| s.key() != el.key()).any(|s| {
        s.font_size() > label_px
            && collapse(&s.text()).chars().filter(|c| c.is_alphabetic()).count() >= 2
    })
}
```

### Browser engine

`is_in_control` reads the control selector, `is_furniture` the furniture
selector, `reads_as_code` the code-run test, and `is_micro_label_dom` the
advisory form.

```rust
// crates/core/src/browser/quality.rs:2999-3065
    {
        let dt = js::trim(&collapse_ws(&direct_text(dom, el))).to_string();
        let dt_len = utf16_len(&dt);
        let ui_skip_tags = ["sub", "sup", "option"];
        if font_size > 0.0
            && font_size < UI_TEXT_FLOOR_PX
            && dt_len >= 2
            && !ui_skip_tags.contains(&tag)
            && closest_or_none(dom, el, "sub, sup").is_none()
            && !is_non_rendered_text(dom, el, tag)
        {
            let is_code_run = crate::checks::text_rules::is_monospace_family(&st("fontFamily"))
                && st("whiteSpace").starts_with("pre")
                && crate::checks::text_rules::reads_as_code(&dt);
            let is_exempt_context = is_code_run || matches_or_closest(dom, el, EXEMPT_CONTEXT);
            if !is_exempt_context && !is_visually_hidden(dom, el) {
                let is_interactive = is_in_control(dom, el);
                let is_furniture = is_furniture(dom, el);
                let is_smallprint = matches_or_closest(dom, el, SMALLPRINT);
                let floor = if !is_interactive && is_smallprint {
                    SMALLPRINT_TEXT_FLOOR_PX
                } else {
                    UI_TEXT_FLOOR_PX
                };
                let drawn_as_button = is_button_box(dom, el) && !is_fine_print();
                if is_under_ui_text_floor(font_size, floor)
                    && (is_interactive || is_furniture || drawn_as_button || dt_len <= 20)
                {
                    let excerpt = slice_utf16_prefix(&dt, 40);
                    let advisory = !is_interactive
                        && (super::text_context::is_micro_label_dom(dom, el) || in_mock());
                    findings.push(advisory_if(
                        RuleHit::new(
                            "undersized-ui-text",
                            format!(
                                "{}px functional text \"{}\" (below {}px floor)",
                                number_to_string(font_size),
                                excerpt,
                                number_to_string(floor)
                            ),
                        ),
                        advisory,
                    ));
                }
            }
        }
    }
```

### Static HTML adapter

`is_button_label` is the static engine's button leg. It folds the
fine-print stand-down into the walk, so a class match returns
`!is_fine_print(el)`:

```rust
// crates/html/src/quality.rs:371-392
fn is_button_label(el: &StaticElement<'_>) -> bool {
    let names_button = |cls: &str| {
        cls.split_ascii_whitespace().any(|token| {
            let t = js::to_lower_case(token);
            t == "btn" || t.ends_with("-btn") || t.ends_with("_btn")
        })
    };
    let mut cur = Some(*el);
    for _ in 0..3 {
        let Some(c) = cur else { return false };
        if !(c.contains(el) && el.contains(&c))
            && utf16_len(js::trim(&collapse_ws(&c.text_content()))) > FOCUSABLE_CONTROL_MAX_CHARS
        {
            return false;
        }
        if c.get_attribute("class").is_some_and(|cls| names_button(cls)) {
            return !crate::text_context::is_fine_print(el);
        }
        cur = c.parent_element();
    }
    false
}
```

`FOCUSABLE_CONTROL_MAX_CHARS` is 80. The `!(c.contains(el) && el.contains(&c))`
guard is the static form of the browser's `c != el` guard: the 80-character
cap applies to a wrapper, not to the text's own box. The walk covers the
text's own box plus two wrapper levels, the same three boxes as the browser's
`BUTTON_BOX_LEVELS`.

The check block then calls `is_button_label(el)` directly:

```rust
// crates/html/src/quality.rs:1030-1088
    {
        let direct_text = js::trim(&collapse_ws(&el.direct_text())).to_string();
        let dt_len = utf16_len(&direct_text);
        let ui_skip_tags = ["sub", "sup", "option"];
        if let Some(font_size) = font_size.filter(|fs| {
            *fs > 0.0
                && *fs < UI_TEXT_FLOOR_PX
                && dt_len >= 2
                && !ui_skip_tags.contains(&tag)
                && el.closest("sub, sup").is_none()
                && !is_non_rendered_text(el, tag, Some(style))
        }) {
            let is_exempt_context = el.closest(EXEMPT_CONTEXT).is_some();
            if !is_exempt_context && !is_visually_hidden(el, style) {
                let is_interactive = is_in_control(el);
                let is_furniture = el.closest(FURNITURE_ELEMENTS).is_some()
                    || has_furniture_class(*el);
                let is_smallprint = el.closest(SMALLPRINT).is_some();
                let floor = if !is_interactive && is_smallprint {
                    SMALLPRINT_TEXT_FLOOR_PX
                } else {
                    UI_TEXT_FLOOR_PX
                };
                let drawn_as_button = is_button_label(el);
                if is_under_ui_text_floor(font_size, floor)
                    && (is_interactive || is_furniture || drawn_as_button || dt_len <= 20)
                {
                    let excerpt = slice_utf16_prefix(&direct_text, 40);
                    let advisory = !is_interactive
                        && (crate::text_context::is_micro_label(el)
                            || crate::text_context::in_mock_context(el));
                    findings.push(advisory_if(
                        RuleHit::new(
                            "undersized-ui-text",
                            format!(
                                "{}px functional text \"{}\" (below {}px floor)",
                                number_to_string(font_size),
                                excerpt,
                                number_to_string(floor)
                            ),
                        ),
                        advisory,
                    ));
                }
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/foundation/src/rules/text.rs`,
`crates/core/src/browser/quality.rs`, `crates/html/src/quality.rs`.
