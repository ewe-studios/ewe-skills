---
id: tight-leading
name: Tight line height
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/browser/quality.rs, crates/foundation/src/rules/text.rs
  adapters: crates/html/src/quality.rs
  fixtures: tests/fixtures/antipatterns/tight-leading.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Tight line height

## 1. The law

Line height below 1.3 times the font size makes multi-line body text hard to
read.

The check computes the line-height ratio and flags body-scale text whose
ratio is under 1.3. Display type, lead text, caps labels, code, headings, and
bold titles set their own leading and are exempt.

The category is `quality`. The severity is `warning`. The check matters
because crowded lines are the reading-comfort failure a layout generator
introduces when it tightens leading to save space.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tag` | string | The element tag. |
| `textLen` | number | The rendered text length in characters. |
| `fontSize` | number, px | The computed font size. |
| `lineHeightPx` | number, px or null | The computed line height. |
| `textRectHeight` | number, px | The rendered text box height, for the wrap test. |
| `textTransform` | string | The computed `text-transform`. |
| `fontWeight` | string | The computed `font-weight`. |
| `fontFamily` | string | The computed `font-family`. |
| `whiteSpace` | string | The computed `white-space`. |

The check needs the line height and the font size. The browser engine also
needs the rendered line count for the lead-text, caps, and bold-title
exemptions.

## 3. Extraction

### 3.1 Live server

Get the HTTP response bytes and the linked CSS. Parse with `html5ever` (or the
`scraper` wrapper) and `cssparser`. Read `font-size` and `line-height` from
the cascade. A unitless line height resolves against the font size. The
static engine cannot count rendered lines, so its exemptions differ. See
section 4.

### 3.2 Live browser

Read the DOM, computed style, and layout through the browser API. The
properties are `fontSize`, `lineHeight`, `textTransform`, `fontWeight`,
`fontFamily`, and `whiteSpace`. The line count comes from `text_line_rects`.
The browser engine reads `line_pitch_px`: the block strut pitch when it is
taller than an inline run's own line height.

### 3.3 HTML or SVG file

Parse with `html5ever`. Use `scraper` and `selectors` to find each text
element and build the author cascade with `cssparser`. Read the same values.
The static engine cannot count lines, so it replaces line-count exemptions
with a text-length stand-in. See section 4.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. SwiftUI `Font` and Jetpack Compose
`TextStyle` carry a line height, and React Native `StyleSheet` carries
`lineHeight`. A source read can compute the declared ratio of line height to
font size, but it cannot prove that the text wraps to more than one line.
State that limit and point to `../guidance/mobile-extraction.md`. A
declared ratio under 1.3 is a candidate, not a proven finding.

## 4. Evaluation

The floor is a ratio of 1.3. Compute:

```
ratio = lineHeightPx / fontSize
shown = round(ratio * 100) / 100
```

The check reports when `shown < 1.3`. The rounding means a page that sets
line height 1.3 exactly never flags.

The browser engine runs the gates below.

1. The element has direct text and `textLen > 50`.
2. The element is not a heading.
3. The font size is greater than 0 and below `LEADING_DISPLAY_TYPE_PX`.
4. The text wraps: the text box height is at least the line height times
   `LEADING_MIN_LINE_BOXES`, and the items do not each fit one line.

The exemptions are:

- Lead text: font size at least `LEADING_LEAD_TEXT_PX`, ratio at least
  `LEADING_LEAD_TEXT_MIN_RATIO`, and at most `LEADING_LEAD_TEXT_MAX_LINES`
  rendered lines.
- Caps label: ratio at least `LEADING_CAPS_LABEL_MIN_RATIO`, and uppercase or
  typed caps, at most `LEADING_LEAD_TEXT_MAX_LINES` lines.
- Code run: monospace family with preformatted white space in a `pre`, `code`,
  or `samp`, or box-drawing characters.
- Non-rendered or visually hidden text.
- Heading context: an ancestor `h1` to `h6` or `[role="heading"]`.
- Bold title: weight at least `LEADING_BOLD_TITLE_WEIGHT`, and at most
  `LEADING_BOLD_TITLE_MAX_LINES` rendered lines or a line clamp.

The static engine keeps the same floor and gates but cannot count lines. It
replaces the caps exemption with a text length under `ALL_CAPS_LONG_RUN`
characters. The lead-text and bold-title line-count exemptions are
browser-only.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| ratio floor | 1.3 | Line height over font size. |
| `LEADING_DISPLAY_TYPE_PX` | 24.0 | Display size floor, in px. |
| `LEADING_LEAD_TEXT_PX` | 20.0 | Lead text size floor, in px. |
| `LEADING_LEAD_TEXT_MAX_LINES` | 3.0 | Maximum exempt lead-text lines. |
| `LEADING_LEAD_TEXT_MIN_RATIO` | 1.15 | Minimum exempt lead-text ratio. |
| `LEADING_CAPS_LABEL_MIN_RATIO` | 1.0 | Minimum exempt caps ratio. |
| `LEADING_MIN_LINE_BOXES` | 1.5 | Wrap threshold in line boxes. |
| `LEADING_BOLD_TITLE_WEIGHT` | 600.0 | Bold title weight floor. |
| `LEADING_BOLD_TITLE_MAX_LINES` | 2.0 | Maximum exempt bold-title lines. |
| `ALL_CAPS_LONG_RUN` | 80 | Static caps length stand-in, in characters. |
| text length gate | 50 | Minimum characters to judge. |

The finding message is `line-height {ratio}x (need >=1.3)`, with the ratio to
two decimal places. Severity is `warning` by default, `advisory` in fine
print.

The pipeline:

```mermaid
flowchart LR
  A["Surface: computed line height and font size"] --> B["Inputs: ratio, size, lines, case, weight"]
  B --> C["Law: ratio under 1.3 on wrapped body text, minus exemptions"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

1. Require the element to have its own text, a text length above 50
   characters, to not be a heading, and a font size above 0 and below
   `LEADING_DISPLAY_TYPE_PX` (24 px).
2. Compute `ratio = lineHeightPx / fontSize`. Round to two decimals:
   `shown = round(ratio * 100) / 100`.
3. Report only when `ratio > 0` and `shown < 1.3`. The rounding means a page
   that sets 1.3 exactly never flags.
4. Wrap test (browser only): the text box height is at least
   `lineHeightPx * LEADING_MIN_LINE_BOXES` (1.5), and the items do not each
   fit one line.
5. Exemptions, in the browser engine:
   - Lead text: `fontSize >= 20`, `shown >= 1.15`, and at most
     `LEADING_LEAD_TEXT_MAX_LINES` (3) rendered lines.
   - Caps label: `shown >= 1.0` and uppercase or typed capitals, at most 3
     rendered lines.
   - Code run: a monospace family with `white-space` that starts with `pre`
     (or `break-spaces`), inside a `pre`, `code`, or `samp`, or drawing box
     characters.
   - Non-rendered text, visually hidden text, or a heading context ancestor
     (`h1` to `h6` or `[role="heading"]`).
   - Bold title: weight at least `LEADING_BOLD_TITLE_WEIGHT` (600) and at
     most `LEADING_BOLD_TITLE_MAX_LINES` (2) rendered lines, or a line clamp.
6. The static engine keeps the same floor and gates but cannot count lines.
   Its caps exemption is `text-transform: uppercase`, `shown >= 1.0`, and a
   total text length under `ALL_CAPS_LONG_RUN` (80). The lead-text and
   bold-title line-count exemptions are browser-only.

Pass: the ratio is at or above 1.3, or an exemption applies. Fail: the ratio
is below 1.3 with no exemption. The message is
`line-height {ratio}x (need >=1.3)`, advisory in fine print.

## 5. Result JSON

```json
{
  "check": "tight-leading",
  "surface": "browser",
  "target": "https://example.com/article",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "tight-leading",
      "severity": "warning",
      "message": "line-height 1.2x (need >=1.3)",
      "selector": "p",
      "file": null,
      "line": 0,
      "snippet": null,
      "values": {
        "ratio": 1.2,
        "fontSizePx": 16,
        "lineHeightPx": 19.2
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
`tests/fixtures/antipatterns/tight-leading.html` holds 15 findings. The
source tests pin `line-height 1.14x (need >=1.3)` for a 600-weight medium
block and `line-height 1.10x (need >=1.3)` for a paragraph.

```html
<style>
  .tight { font-size: 16px; line-height: 1.14; }
</style>
<p class="tight">
  Two lines of body text set with a line height that sits well under the 1.3
  floor, so the lines crowd each other and the eye has to work to return.
</p>
```

Should pass. The same fixture holds pass cases. A bold title of two lines or
fewer keeps the heading exemption, and preformatted code keeps the code
exemption.

```html
<style>
  .ok { font-size: 16px; line-height: 1.5; }
</style>
<p class="ok">
  Body text set at a comfortable 1.5 line height.
</p>
```

Verified against: fixture `tests/fixtures/antipatterns/tight-leading.html`; golden `tests/oracle/golden/detect-fixture-json-tight-leading-html.json` (15 findings: 14 warnings and one advisory).

## 7. Source fidelity

The pure law is the tight line height block of `check_quality` in
`crates/core/src/browser/quality.rs`. The constants live in
`crates/foundation/src/rules/text.rs`. The static twin is the tight line
height block of `crates/html/src/quality.rs`. The two engines share the 1.3
floor and the rounding, and differ only where the static engine has no line
count. `JS-PARITY`: the browser bundle fixture in `crates/browser/src/lib.rs`
pins the same message shape, `line-height 1.15x (need >=1.3)`. The code is
embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
this Node script uses `playwright` to read the computed font size and line
height and applies the floor with the heading, caps, and code exemptions. It
cannot count rendered lines, so the lead-text and bold-title line-count
exemptions are not reproduced.

```javascript
// tight-leading-fallback.mjs — run: node tight-leading-fallback.mjs <url>
// Library: playwright (npm i playwright). It proves the rendered ratio. It
// cannot count rendered lines, so the lead-text and bold-title exemptions
// are not reproduced.
import { chromium } from "playwright";

const url = process.argv[2] ?? "https://example.com/";
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(url, { waitUntil: "networkidle" });

const findings = await page.evaluate(() => {
  const out = [];
  for (const el of document.querySelectorAll("body *")) {
    const cs = getComputedStyle(el);
    const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent).join("");
    if (own.trim().length <= 50) continue;
    if (el.closest("h1,h2,h3,h4,h5,h6,[role=heading]")) continue;
    const size = parseFloat(cs.fontSize) || 16;
    if (!(size > 0 && size < 24)) continue;
    const lh = parseFloat(cs.lineHeight);
    if (!Number.isFinite(lh) || lh <= 0) continue;
    const ratio = lh / size;
    const shown = Math.round(ratio * 100) / 100;
    if (!(ratio > 0 && shown < 1.3)) continue;
    if (!(el.getBoundingClientRect().height >= lh * 1.5)) continue;
    const caps = cs.textTransform === "uppercase" && shown >= 1.0;
    const mono = /mono|courier/i.test(cs.fontFamily) && cs.whiteSpace.startsWith("pre");
    if (caps || mono) continue;
    out.push({
      check: "tight-leading",
      severity: "warning",
      message: `line-height ${ratio.toFixed(2)}x (need >=1.3)`,
      selector: el.tagName.toLowerCase(),
      file: null, line: 0, snippet: null,
      values: { ratio: Number(ratio.toFixed(2)), fontSizePx: size, lineHeightPx: lh },
      advisory: false,
    });
  }
  return out;
});

console.log(JSON.stringify({
  check: "tight-leading", surface: "browser", target: url,
  status: findings.length ? "fail" : "pass", severity: "warning",
  findings, inputs: {}, evidence: { url }, notes: [],
}, null, 2));
await browser.close();
```

## 9. Limits

- A page that sets line height exactly 1.3 never flags because of the
  rounding.
- The static engine cannot count lines, so its lead-text and bold-title
  exemptions are weaker than the browser engine's.
- Text shorter than 50 characters is not judged.
- The 24px display floor means type at 24px or more is never judged by this
  check.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Browser engine

```rust
// crates/core/src/browser/quality.rs:2783-2878
    if has_direct_text
        && text_len > 50
        && !is_heading
        && font_size > 0.0
        && font_size < LEADING_DISPLAY_TYPE_PX
    {
        if let Some(own_lh) = q.line_height_px {
            let lh = line_pitch_px(dom, el, own_lh);
            let ratio = lh / font_size;
            let shown = js::math_round(ratio * 100.0) / 100.0;
            if ratio > 0.0 && shown < 1.3 {
                let text_rect = dom.direct_text_rect(el).unwrap_or(*rect);
                let wraps = text_rect.height >= lh * LEADING_MIN_LINE_BOXES
                    && !items_each_fit_one_line(dom, el, font_size);
                let bold_title = || {
                    let weight = font_weight_number(&st("fontWeight"));
                    if weight < LEADING_BOLD_TITLE_WEIGHT {
                        return false;
                    }
                    let (clamped, bottom) = rendered_lines(dom, el, &text_rect);
                    let lines = text_line_count(bottom - text_rect.top, lh, font_size);
                    is_bold_title_leading(weight, Some(lines), clamped)
                };
                let is_code_run = || {
                    let ws = st("whiteSpace");
                    crate::checks::text_rules::is_monospace_family(&st("fontFamily"))
                        && ((ws.starts_with("pre") && ws != "pre-line") || ws == "break-spaces")
                        && (closest_or_none(dom, el, "pre, code, samp").is_some()
                            || direct_text(dom, el).chars().any(|c| ('\u{2500}'..='\u{257F}').contains(&c)))
                };
                let lead_text = || {
                    if font_size < LEADING_LEAD_TEXT_PX || shown < LEADING_LEAD_TEXT_MIN_RATIO {
                        return false;
                    }
                    shown_line_count(dom, el, &text_rect, lh, font_size) <= LEADING_LEAD_TEXT_MAX_LINES
                };
                let caps = || {
                    shown >= LEADING_CAPS_LABEL_MIN_RATIO
                        && ((st("textTransform") == "uppercase" && {
                            shown_line_count(dom, el, &text_rect, lh, font_size) <= LEADING_LEAD_TEXT_MAX_LINES
                        }) || typed_caps_text(dom, el))
                };
                if wraps
                    && !lead_text()
                    && !caps()
                    && !is_code_run()
                    && !is_non_rendered_text(dom, el, tag)
                    && !is_visually_hidden(dom, el)
                    && !is_heading_text(dom, el)
                    && !bold_title()
                {
                    findings.push(fine_print_advisory(RuleHit::new(
                        "tight-leading",
                        format!("line-height {}x (need >=1.3)", to_fixed(ratio, 2)),
                    )));
                }
            }
        }
    }
```

### The constants the floor reads

```rust
// crates/foundation/src/rules/text.rs:52-161
pub const LEADING_DISPLAY_TYPE_PX: f64 = 24.0;

pub const LEADING_LEAD_TEXT_PX: f64 = 20.0;

pub const LEADING_LEAD_TEXT_MAX_LINES: f64 = 3.0;

pub const LEADING_LEAD_TEXT_MIN_RATIO: f64 = 1.15;

pub const LEADING_CAPS_LABEL_MIN_RATIO: f64 = 1.0;

pub const LEADING_MIN_LINE_BOXES: f64 = 1.5;

pub const LEADING_BOLD_TITLE_WEIGHT: f64 = 600.0;

pub const LEADING_BOLD_TITLE_MAX_LINES: f64 = 2.0;

pub fn is_bold_title_leading(weight: f64, lines: Option<f64>, line_clamped: bool) -> bool {
    weight >= LEADING_BOLD_TITLE_WEIGHT
        && (line_clamped || lines.is_some_and(|l| l <= LEADING_BOLD_TITLE_MAX_LINES))
}
```

### Static HTML adapter

```rust
// crates/html/src/quality.rs:912-963
    if q.has_direct_text && text_len > 50 && !is_heading {
        if let (Some(lh), Some(font_size)) = (q.line_height_px, font_size) {
            if font_size > 0.0 && font_size < LEADING_DISPLAY_TYPE_PX {
                let ratio = lh / font_size;
                let shown = js::math_round(ratio * 100.0) / 100.0;
                let family = sv(style, "fontFamily");
                let is_code_run = el.closest("pre").is_some()
                    && (family.is_empty() || impeccable_core::checks::text_rules::is_monospace_family(family));
                let caps = sv(style, "textTransform") == "uppercase"
                    && shown >= LEADING_CAPS_LABEL_MIN_RATIO
                    && utf16_len(&collapse_ws(js::trim(&el.text_content()))) < ALL_CAPS_LONG_RUN;
                if ratio > 0.0
                    && shown < 1.3
                    && !caps
                    && !is_code_run
                    && !is_non_rendered_text(el, tag, Some(style))
                    && !is_visually_hidden(el, style)
                    && !is_heading_text(el)
                    && !is_bold_title_leading(
                        font_weight_number(sv(style, "fontWeight")),
                        None,
                        is_line_clamp(sv(style, "display"), sv(style, "webkitLineClamp")),
                    )
                {
                    findings.push(advisory_if(
                        RuleHit::new(
                            "tight-leading",
                            format!("line-height {}x (need >=1.3)", to_fixed(ratio, 2)),
                        ),
                        crate::text_context::is_fine_print(el),
                    ));
                }
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/quality.rs`,
`crates/foundation/src/rules/text.rs`, `crates/html/src/quality.rs`,
`crates/browser/src/lib.rs`.
