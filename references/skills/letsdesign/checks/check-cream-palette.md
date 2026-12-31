---
id: cream-palette
name: Cream / beige palette
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/measures.rs
  adapters: crates/core/src/browser/page_checks.rs, crates/html/src/page.rs
  fixtures: tests/fixtures/antipatterns/cream-palette.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Cream / beige palette

## 1. The law

A warm cream or beige page background is the default Artificial Intelligence
(AI) surface. The check fails a page whose root background colour is a warm,
lightly tinted off-white in the cream band. The category is `slop`. The
severity is `warning`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `bodyBackground` | color | The computed `background-color` of the `<body>`, or of `<html>` when the body is transparent. |
| `coveringGround` | color or null | The colour that covers most of the page, browser only. |
| `bodyClass` | string | The `class` attribute of `<body>` and `<html>`, for the Tailwind form. |

The file engines have no layout, so `coveringGround` is `null` for them.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `background-color`
declaration of `<body>` and `<html>`, and their `class` attributes.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
`getComputedStyle(body).backgroundColor`. Read the class lists with
`el.getAttribute("class")`. The browser also measures `coveringGround`: the
colour that covers the largest share of the page, from the painted boxes. A
covering ground that is not cream and not near cream drops the finding unless
a cream band still shows.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared `background-color` of `<body>` and `<html>`. State
the limits: no layout, so no covering ground and no band test. A Scalable
Vector Graphics (SVG) file has no `<body>`; the check is `not-applicable` to
an SVG file on its own.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue: a declared cream background colour literal.

- SwiftUI: `Color(red: 245/255, green: 239/255, blue: 226/255)`.
- UIKit: `UIColor(red:green:blue:alpha:)`.
- Jetpack Compose: `Color(0xFFF5EFE2)`.
- Flutter: `Color(0xFFF5EFE2)`.

A source read can run the cream test on the declared value. It cannot prove
the rendered screen colour. Point to `../guidance/mobile-extraction.md`
for the shared method.

## 4. Evaluation

The cream test, `is_cream_color` in `crates/core/src/checks/measures.rs`, is
all of these:

| Condition | Value |
|---|---|
| Minimum channel | The smallest of red, green, blue is 209 or more. |
| Channel order | Red is greater than or equal to green, and green is greater than or equal to blue. |
| Warmth | `red - blue` is 6 or more and 48 or less. |

The near-cream test, `near_cream` in
`crates/core/src/browser/page_checks.rs`, uses the same first two conditions
with `red - blue` at 2 or more.

The Tailwind class form, `cream_from_class_list`, matches one of these
tokens, or an arbitrary `bg-[...]` value that passes the cream test:

| Token | Hex |
|---|---|
| `bg-amber-50` | `#fffbeb` |
| `bg-amber-100` | `#fef3c7` |
| `bg-orange-50` | `#fff7ed` |
| `bg-orange-100` | `#ffedd5` |
| `bg-yellow-50` | `#fefce8` |
| `bg-stone-50` | `#fafaf9` |
| `bg-stone-100` | `#f5f5f4` |
| `bg-stone-200` | `#e7e5e4` |

Pass: the body background is not cream and no cream class is present. Fail:
the body background is cream, or a cream class names it. The browser may drop
the finding when a covering ground is plainly not warm paper and no cream
band shows. There is no advisory condition.

Finding text:

- `cream/beige page background rgb(r, g, b)`
- `cream/beige page background (Tailwind bg-amber-50)`

### Portable algorithm

1. Read the background color of `<body>`. When it is missing or fully
   transparent, read `<html>` instead.
2. Cream test: all of these hold: the smallest of red, green, blue is 209 or
   more; red is greater than or equal to green, and green greater than or
   equal to blue; and `red - blue` is 6 or more and 48 or less.
3. Browser only, when the body is cream: find the color that covers the most
   of the page. Drop the finding when that ground is not cream and not
   near-cream, and no cream band shows. Near-cream uses the same channel tests
   with `red - blue` at 2 or more.
4. Class form: read the class of `<body>` then `<html>`. Report when a class
   matches `bg-amber-50`, `bg-amber-100`, `bg-orange-50`, `bg-orange-100`,
   `bg-yellow-50`, `bg-stone-50`, `bg-stone-100`, `bg-stone-200`, or an
   arbitrary `bg-[...]` value that passes the cream test.
5. Pass when the body is not cream and no cream class is present. Fail
   otherwise. There is no advisory condition.

## 5. Result JSON

```json
{
  "check": "cream-palette",
  "surface": "html",
  "target": "tests/fixtures/antipatterns/cream-palette.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "cream-palette",
      "severity": "warning",
      "message": "The page background is a warm cream off-white.",
      "selector": "body",
      "file": "tests/fixtures/antipatterns/cream-palette.html",
      "line": 7,
      "snippet": "cream/beige page background rgb(245, 239, 226)",
      "values": {
        "r": 245,
        "g": 239,
        "b": 226,
        "warmth": 19
      },
      "advisory": false
    }
  ],
  "inputs": {
    "bodyBackground": "rgb(245, 239, 226)"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag, from the fixture
`tests/fixtures/antipatterns/cream-palette.html`:

```html
body { background: #f5efe2; color: #2a2622; }
```

The expected finding count is 1.

Should flag by class, from the fixture
`tests/fixtures/antipatterns/cream-palette-tailwind.html`:

```html
<body class="bg-amber-50 text-stone-800 font-serif">
```

Should pass:

```html
body { background: #ffffff; color: #111111; }
```

The golden case is `detect-fixture-json-cream-palette-html.json`, whose
snippet is `cream/beige page background rgb(245, 239, 226)`.

```mermaid
flowchart LR
  A[surface] --> B[read body or html background]
  B --> C{is_cream_color or cream class}
  C -->|yes| D[fail]
  C -->|no| E[pass]
```

Verified against: fixture `tests/fixtures/antipatterns/cream-palette.html`; golden `tests/oracle/golden/detect-fixture-json-cream-palette-html.json` (one finding, `cream/beige page background rgb(245, 239, 226)`).

## 7. Source fidelity

Rust: `is_cream_color` and `cream_from_class_list` live in
`crates/core/src/checks/measures.rs`. The Tailwind table lives in
`crates/foundation/src/css/measures.rs`. The browser path is
`crates/core/src/browser/page_checks.rs` and the file path is
`crates/html/src/page.rs`. The JavaScript is `isCreamColor`,
`creamFromClassList`, and `checkCreamPalette` in `checks.mjs`. The numbers
must stay the same on both sides. No `JS-PARITY` mark is needed.

The code is embedded in section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, use `puppeteer` or `playwright` for a live
page: read `getComputedStyle(document.body).backgroundColor` and test the
three conditions in section 4. For a file, use `scraper` with `html5ever` and
`cssparser`. The script cannot prove which colour covers the page, only the
declared body colour.

A runnable browser probe that applies the cream test:

```javascript
// cream-palette-probe.mjs — run: node cream-palette-probe.mjs <url>
// Needs playwright: npm i playwright.
import { chromium } from "playwright";

function isCream(r, g, b) {
  return Math.min(r, g, b) >= 209 && r >= g && g >= b && r - b >= 6 && r - b <= 48;
}
const CREAM_TOKENS = [
  "bg-amber-50", "bg-amber-100", "bg-orange-50", "bg-orange-100",
  "bg-yellow-50", "bg-stone-50", "bg-stone-100", "bg-stone-200",
];

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const result = await page.evaluate(({ isCream, CREAM_TOKENS }) => {
  function parseRgb(s) {
    const m = /rgba?\(([^)]+)\)/.exec(s);
    if (!m) return null;
    const [r, g, b, a = "1"] = m[1].split(",").map((v) => parseFloat(v));
    return { r, g, b, a };
  }
  const body = document.body;
  const html = document.documentElement;
  let bg = parseRgb(getComputedStyle(body).backgroundColor);
  if (!bg || bg.a === 0) bg = parseRgb(getComputedStyle(html).backgroundColor);
  if (bg && isCream(bg.r, bg.g, bg.b)) {
    return { status: "fail", detail: `cream/beige page background rgb(${bg.r}, ${bg.g}, ${bg.b})` };
  }
  for (const el of [body, html]) {
    const cls = el ? (el.getAttribute("class") || "") : "";
    for (const tok of CREAM_TOKENS) {
      if (new RegExp(`(^|\\s)${tok}(\\s|$)`).test(cls)) {
        return { status: "fail", detail: `cream/beige page background (Tailwind ${tok})` };
      }
    }
  }
  return { status: "pass" };
}, { isCream, CREAM_TOKENS });
console.log(JSON.stringify({ check: "cream-palette", ...result }, null, 2));
await browser.close();
```

The probe skips the covering-ground and cream-band tests, so it can report a
cream body hidden under a non-cream ground.

## 9. Limits

- The cream test is about warmth and lightness, not hue. A cool off-white
  (`#e8edf2`) is not cream.
- A full-width band that covers the body can hide the body fill. The browser
  reads the covering ground; the file engines cannot.
- A cream band over a non-cream ground still shows cream and keeps the
  finding.
- SVG and native reads can name a declared colour, not the painted page.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Cream test and class form

```rust
// crates/core/src/checks/measures.rs:392-432
/// JS: checks.mjs#isCreamColor. A warm, lightly-tinted off-white.
pub fn is_cream_color(rgb: Option<&Rgba>) -> bool {
    let Some(c) = rgb else { return false };
    let (r, g, b) = (c.r, c.g, c.b);
    if math_min3(r, g, b) < 209.0 {
        return false;
    }
    if !(r >= g && g >= b) {
        return false;
    }
    let warmth = r - b;
    warmth >= 6.0 && warmth <= 48.0
}

/// JS: checks.mjs#creamFromClassList. The Tailwind background token that
/// renders as a cream surface, or `None`.
pub fn cream_from_class_list(cls: Option<&str>) -> Option<String> {
    re!(ARB_RE, r"(?-u:\b)bg-\[([^\]]+)\]");
    let cls = cls?;
    if cls.is_empty() {
        return None;
    }
    if let Some(arb) = ARB_RE.captures(cls) {
        let inner = arb.get(1).map(|m| m.as_str()).unwrap_or("");
        let spaced = inner.replace('_', " ");
        if is_cream_color(color::parse_any_color(Some(&spaced)).as_ref()) {
            return Some(format!("bg-[{}]", inner));
        }
    }
    for (tok, hex) in TAILWIND_BG_HEX {
        let re = Regex::new(&format!(
            "(?:^|{ws}){}(?:$|{ws})",
            regex::escape(tok),
            ws = WS
        ))
        .expect("tailwind token regex");
        if re.is_match(cls) && is_cream_color(color::parse_any_color(Some(hex)).as_ref()) {
            return Some(tok.to_string());
        }
    }
    None
}
```

`TAILWIND_BG_HEX` holds the token-to-hex pairs named in section 4. The
near-cream helper is `page_checks.rs:2993-3001`:
`c.r.min(c.g).min(c.b) >= 209.0 && c.r >= c.g && c.g >= c.b && c.r - c.b >= NEAR_CREAM_MIN_WARMTH`
with `NEAR_CREAM_MIN_WARMTH = 2.0`.

### Static HTML adapter

```rust
// crates/html/src/page.rs:640-677
/// JS: checks.mjs#checkCreamPalette(doc, win)
pub fn check_cream_palette(doc: &StaticDocument) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let Some(body) = doc.body() else {
        return findings;
    };
    let html = doc.document_element();
    let mut bg = read_own_background_color(&body, body.style());
    if bg.is_none() || bg.is_some_and(|c| c.a == Some(0.0)) {
        if let Some(h) = html.as_ref() {
            bg = read_own_background_color(h, h.style());
        }
    }
    if is_cream_color(bg.as_ref()) {
        let c = bg.unwrap();
        findings.push(RuleHit::new(
            "cream-palette",
            format!(
                "cream/beige page background rgb({}, {}, {})",
                number_to_string(c.r),
                number_to_string(c.g),
                number_to_string(c.b)
            ),
        ));
        return findings;
    }
    for el in [Some(body), html] {
        let cls = el.and_then(|e| e.get_attribute("class")).unwrap_or("");
        if let Some(tok) = cream_from_class_list(Some(cls)) {
            findings.push(RuleHit::new(
                "cream-palette",
                format!("cream/beige page background (Tailwind {})", tok),
            ));
            break;
        }
    }
    findings
}
```

### Browser adapter

```rust
// crates/core/src/browser/page_checks.rs:3011-3068
/// JS: checks.mjs#checkCreamPalette(document) (browser path), plus the
/// covered-body test ([`covering_ground`], [`cream_band_shows`]).
pub fn check_cream_palette(dom: &dyn Dom) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let Some(body) = dom.body() else { return findings };
    let html = dom.document_element();

    let mut bg = super::background::read_own_background_color(dom, body);
    if bg.is_none() || bg.map_or(false, |c| c.a == Some(0.0)) {
        if let Some(h) = html {
            bg = super::background::read_own_background_color(dom, h);
        }
    }
    if is_cream_color(bg.as_ref()) {
        if covering_ground(dom, body).is_some_and(|ground| !is_cream_color(Some(&ground)) && !near_cream(&ground))
            && !cream_band_shows(dom, body)
        {
            return findings;
        }
        let c = bg.unwrap();
        findings.push(RuleHit::new(
            "cream-palette",
            format!(
                "cream/beige page background rgb({}, {}, {})",
                number_to_string(c.r),
                number_to_string(c.g),
                number_to_string(c.b)
            ),
        ));
        return findings;
    }

    for el in [Some(body), html] {
        let cls = el.and_then(|e| dom.attr(e, "class"));
        if let Some(tok) = cream_from_class_list(cls.as_deref()) {
            findings.push(RuleHit::new(
                "cream-palette",
                format!("cream/beige page background (Tailwind {})", tok),
            ));
            break;
        }
    }
    findings
}
```

`covering_ground` and `cream_band_shows` (`page_checks.rs:2940-2988`) measure
the painted boxes to find the ground that covers the most of the page and
whether a cream band still shows.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/measures.rs`,
`crates/foundation/src/css/measures.rs`,
`crates/core/src/browser/page_checks.rs`, `crates/html/src/page.rs`.
