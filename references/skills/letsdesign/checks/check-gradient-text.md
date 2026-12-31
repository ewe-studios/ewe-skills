---
id: gradient-text
name: Gradient text
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/gradient-text-one-colour.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Gradient text

## 1. The law

Text painted by clipping a gradient with two or more colours to the glyphs is
a decorative Artificial Intelligence (AI) tell. The check fails an element
whose computed `background-clip` is `text` (or one `text` per layer) while its
`background-image` holds a gradient whose stops are not all one colour. The
category is `slop`. The severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `backgroundClip` | string | The computed `background-clip` value, one value per layer. |
| `backgroundImage` | string | The computed `background-image` value, with gradient functions and stops. |
| `classList` | string | The element `class` attribute, for the Tailwind form. |
| `styleText` | string | The full stylesheet text, for the file form. |

A surface that cannot read the computed clip reads the declaration text
instead. It must say so.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use the `html5ever`
parser to build the tree and `cssparser` to read the style blocks. Read the
`background-clip` and `background-image` declarations and the `class`
attributes. The file form in section 4 runs over the stylesheet text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
these computed properties with `getComputedStyle`:

- `background-clip`
- `background-image`

Read `el.className` for the Tailwind form. The browser can also sample the
painted glyphs, but the law needs only the two computed values.

### 3.3 HTML or SVG file

Use `html5ever` to parse the file and `cssparser` to resolve the author
cascade. Read the declared `background-clip` and `background-image`. State
the limits: no layout, no media evaluation, no real interaction state. A
Scalable Vector Graphics (SVG) file paints text with `fill` and `stroke`, not
with `background-clip`, so the check is `not-applicable` to SVG text. The
check still reads an SVG file that embeds a HyperText Markup Language (HTML)
style block, but it finds nothing on SVG glyphs.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a gradient fill on glyphs.

- SwiftUI: `Text("x").foregroundStyle(LinearGradient(...))`.
- Jetpack Compose: `TextStyle(brush = Brush.linearGradient(...))`.
- Flutter: `ShaderMask` over a `Text` widget.

A source read can find the declared gradient and name it. It cannot prove the
rendered colour of a glyph. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

A hit needs all of these, per engine:

| Engine | Test |
|---|---|
| Browser and static HTML, computed | `background-clip` splits on commas and every trimmed layer equals `text`. `background-image` contains `gradient`. The gradient stops are not all one colour. |
| Tailwind class | The class list holds `bg-clip-text` and `bg-gradient-to-`. |
| File and regex text | `background-clip` matches, and within 200 Unicode code units before and after it a gradient appears whose stops are not all one colour. |

The one-colour guard comes from `gradient_stops_are_one_colour` in
`crates/core/src/checks/rules.rs`. A gradient whose stops are all the same
colour is a fill, not this tell. The computed guard is
`background_clips_to_text` in the same file: the value counts only when every
layer is `text`, so `text, border-box` does not count.

Pass: no element meets the test. Fail: one or more elements meet it. There is
no advisory condition.

Finding text:

- `background-clip: text + gradient`
- `bg-clip-text + bg-gradient (Tailwind)`

### Portable algorithm

1. Read, per element or per stylesheet: the `background-clip` value, the
   `background-image` value, the class list, and the style text.
2. Computed form: split `background-clip` on commas and trim each layer. Every
   layer must equal `text`. The `background-image` must contain `gradient`,
   and its stops must not all be one colour.
3. Tailwind form: the class list holds `bg-clip-text` and `bg-gradient-to-`.
4. File and regex form: `background-clip` (or `-webkit-background-clip`)
   matches `text`, and within 200 Unicode code units before or after it a
   gradient appears whose stops are not all one colour.
5. Report the finding text `background-clip: text + gradient` for the
   computed and file forms, or `bg-clip-text + bg-gradient (Tailwind)` for the
   class form. Pass when no element or declaration meets the test. There is no
   advisory condition.

## 5. Result JSON

```json
{
  "check": "gradient-text",
  "surface": "browser",
  "target": "src/Hero.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "gradient-text",
      "severity": "warning",
      "message": "Text is clipped to a multi-colour gradient.",
      "selector": "#flag-ramp",
      "file": "tests/fixtures/antipatterns/gradient-text-one-colour.html",
      "line": 19,
      "snippet": "background-clip: text + gradient",
      "values": {
        "backgroundClip": "text",
        "backgroundImage": "linear-gradient(90deg, #db2777, #7c3aed)"
      },
      "advisory": false
    }
  ],
  "inputs": {
    "backgroundClip": "text",
    "backgroundImage": "linear-gradient(90deg, #db2777, #7c3aed)"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag, from the fixture `tests/fixtures/antipatterns/gradient-text-one-colour.html`:

```html
<h2 id="flag-ramp" style="background-image: linear-gradient(90deg, #db2777, #7c3aed); -webkit-background-clip: text; background-clip: text; color: transparent">Other assistants guess. We verify.</h2>
```

The fixture produces two gradient-text findings. The raw text engine matches
both the `-webkit-background-clip: text` declaration and the
`background-clip: text` declaration on the flag line, and the line names a
gradient with two colours. The pass heading produces no gradient-text
finding, because its gradient stops are all one colour. The golden reports
three findings in all: two gradient-text and one ai-color-palette.

Should pass, same fixture:

```html
<h2 id="pass-one-colour" style="background-image: linear-gradient(rgb(14, 15, 18) 0%, rgb(14, 15, 18) 53%); -webkit-background-clip: text; background-clip: text; color: transparent">One in four citations misrepresents its source.</h2>
```

The golden cases are `detect-fixture-json-gradient-text-one-colour-html.json`
and `detect-fixture-json-gradient-text-states-html.json`.

```mermaid
flowchart LR
  A[surface] --> B[read backgroundClip and backgroundImage]
  B --> C{clip is text and gradient has two colours}
  C -->|yes| D[fail]
  C -->|no| E[pass]
```

Verified against: fixture `tests/fixtures/antipatterns/gradient-text-one-colour.html`; golden `tests/oracle/golden/detect-fixture-json-gradient-text-one-colour-html.json` (two gradient-text findings and one ai-color-palette finding). The states fixture golden adds six gradient-text findings.

## 7. Source fidelity

Rust: `check_colors` in `crates/core/src/checks/rules.rs` builds both forms.
The class form matches `TW_BG_CLIP_TEXT` and `TW_BG_GRADIENT_TO`. The file
form is `check_html_patterns` in `crates/core/src/checks/html_patterns.rs`.
The text engine is the `gradient-text` matchers in
`crates/detect/src/regex_matchers.rs`. The JavaScript is `checkColors` in
`checks.mjs`. The two implementations keep the same finding strings. No
`JS-PARITY` mark is needed.

The code is embedded in section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, use `puppeteer` or `playwright` for a live
page: read `getComputedStyle(el).backgroundClip` and
`.backgroundImage`, then test the two conditions in section 4. For a file,
use `scraper` with `html5ever` and `cssparser`. The script cannot prove that
the gradient paints over the glyphs, only that the declarations say so.

A runnable probe for a live page plus a text scan for a file:

```javascript
// gradient-text-probe.mjs — run: node gradient-text-probe.mjs <url>
// Needs playwright: npm i playwright.
import { chromium } from "playwright";

function oneColour(image) {
  const stops = [...image.matchAll(/(?:#[0-9a-f]{3,8}|rgba?\([^)]*\)|hsla?\([^)]*\))/gi)].map((m) => m[0].toLowerCase());
  return stops.length >= 2 && new Set(stops).size === 1;
}
function clipsToText(value) {
  const layers = value.split(",").map((s) => s.trim());
  return layers.length > 0 && layers.every((l) => l === "text");
}

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const findings = await page.evaluate(({ clipsToText, oneColour }) => {
  const out = [];
  for (const el of document.querySelectorAll("*")) {
    const cs = getComputedStyle(el);
    const clip = cs.backgroundClip;
    const image = cs.backgroundImage;
    if (clipsToText(clip) && image.includes("gradient") && !oneColour(image)) {
      out.push("background-clip: text + gradient");
    }
    const cls = el.className || "";
    if (typeof cls === "string" && /(^|\s)bg-clip-text(\s|$)/.test(cls) && /bg-gradient-to-/.test(cls)) {
      out.push("bg-clip-text + bg-gradient (Tailwind)");
    }
  }
  return out;
}, { clipsToText, oneColour });
console.log(JSON.stringify({ check: "gradient-text", status: findings.length ? "fail" : "pass", findings }, null, 2));
await browser.close();
```

For a file, scan the style text with the same three tests: `background-clip`
matching `text` near a multi-colour `gradient`, and a class list holding both
Tailwind tokens. The probe cannot prove the gradient paints over the glyphs,
only that the declarations say so.

## 9. Limits

- A static read cannot prove the gradient is visible. The browser path can.
- A gradient with an unreadable stop list is not scored.
- A gradient clipped to text that paints one colour is a pass, not a finding.
- The Tailwind class form reads class names only. A custom scale that spells a
  gradient differently is missed.
- SVG text is `not-applicable`: it has no `background-clip`.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}` and `{WS}` expand to word boundary and whitespace.

### Regex matcher

```rust
// crates/detect/src/regex_matchers.rs:1687-1698
re!(
    GRADIENT_TEXT_RE,
    format!(
        "{bc}{WS}*:{WS}*{text}|{wbc}{WS}*:{WS}*{text}",
        bc = ci("background-clip"),
        wbc = ci("-webkit-background-clip"),
        text = ci("text")
    )
);
re!(GRADIENT_WORD_RE, ci("gradient"));
re!(BG_CLIP_TEXT_RE, format!("{B}bg-clip-text{B}"));
re!(BG_GRADIENT_TO_RE, format!("{B}{}", ci("bg-gradient-to-")));
```

```rust
// crates/detect/src/regex_matchers.rs:2599-2610
Matcher {
    id: "gradient-text",
    find_all: |l| all(&GRADIENT_TEXT_RE, l),
    test: |_, line| GRADIENT_WORD_RE.is_match(line),
    fmt: |_, _| "background-clip: text + gradient".to_string(),
},
Matcher {
    id: "gradient-text",
    find_all: |l| all(&BG_CLIP_TEXT_RE, l),
    test: |_, line| BG_GRADIENT_TO_RE.is_match(line),
    fmt: |_, _| "bg-clip-text + bg-gradient".to_string(),
},
```

### Shared law (static and browser)

```rust
// crates/core/src/checks/rules.rs:1011-1020
    // A gradient whose stops are all one colour is a fill: the type is solid.
    if bg_clip == "text"
        && !bg_image.is_empty()
        && bg_image.contains("gradient")
        && !gradient_stops_are_one_colour(bg_image)
    {
        findings.push(RuleHit::new(
            "gradient-text",
            "background-clip: text + gradient".to_string(),
        ));
    }
```

```rust
// crates/core/src/checks/rules.rs:1044-1049
        if TW_BG_CLIP_TEXT.is_match(class_str) && TW_BG_GRADIENT_TO.is_match(class_str) {
            findings.push(RuleHit::new(
                "gradient-text",
                "bg-clip-text + bg-gradient (Tailwind)".to_string(),
            ));
        }
```

```rust
// crates/core/src/checks/rules.rs:1393-1396
pub fn background_clips_to_text(value: &str) -> bool {
    let mut layers = value.split(',').map(js::trim).peekable();
    layers.peek().is_some() && layers.all(|layer| layer == "text")
}
```

The one-colour guard `gradient_stops_are_one_colour`
(`crates/core/src/checks/rules.rs:1271`) parses the gradient's stops and
returns true when they all name one colour. `TW_BG_CLIP_TEXT`
(`rules.rs:470`) and `TW_BG_GRADIENT_TO` (`rules.rs:540`) are the Tailwind
token regexes. The browser element adapter reads the computed `background-clip`
and `background-image` and calls `check_colors`
(`crates/core/src/browser/element_checks.rs`); its findings pass through
`PaintGate::Text` (`crates/core/src/browser/painted.rs:298-316`).

### Static file scan

```rust
// crates/core/src/checks/html_patterns.rs:733-752
    for gm in BG_CLIP_TEXT_RE.find_iter(style_text) {
        let start = retreat_utf16(style_text, gm.start(), 200);
        let end = advance_utf16(style_text, gm.end(), 200);
        let context = &style_text[start..end];
        if GRADIENT_CI_RE.is_match(context) && !context_gradients_are_one_colour(context) {
            findings.push(pf(
                "gradient-text",
                "background-clip: text + gradient".to_string(),
                enclosing_css_selector(style_text, gm.start()),
            ));
            break;
        }
    }
    if TW_BG_CLIP_TEXT_RE.is_match(class_text) && TW_BG_GRADIENT_TO_RE.is_match(class_text) {
        findings.push(pf(
            "gradient-text",
            "bg-clip-text + bg-gradient (Tailwind)".to_string(),
            None,
        ));
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/checks/html_patterns.rs`,
`crates/detect/src/regex_matchers.rs`,
`crates/core/src/browser/element_checks.rs`,
`crates/core/src/browser/driver.rs`.
