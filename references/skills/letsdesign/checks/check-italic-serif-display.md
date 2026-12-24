---
id: italic-serif-display
name: Italic serif display headline
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs, crates/foundation/src/constants.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/italic-serif-display.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: italic-serif-display

## 1. The law

An `h1`, or an `h2` at or above 48px, set in an italic serif at or above
48px is the universal generated startup hero headline. The category is
`slop`. The severity is `warning`.

An editorial or magazine register may want this on purpose. Judge by context.
The check reports the pattern so a human can judge it.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | `h1` or `h2`. |
| `fontStyle` | string | Computed or declared `font-style`. |
| `fontFamily` | string | The font stack. |
| `fontSize` | number, px | The heading size. |
| `headingText` | string | The heading text, for the snippet. |

The static engine reads declared values. The browser engine reads computed
values.

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and the linked Cascading Style
Sheets (CSS) to the static engine.

### 3.2 Live browser

For each `h1` and `h2` in the Document Object Model (DOM), walk the element
and its text descendants. For each
node with its own non-empty text, read the computed `fontStyle`,
`fontFamily`, and `fontSize`. Attribute one finding to the heading, even when
several descendants add italic serif text. This catches an italic serif `em`
inside a roman `h1`.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read `fontStyle`, `fontFamily`, and
`fontSize`. The static engine sizes the heading with
`resolve_hero_heading_size_px`: a plain px value, a `rem` or `em` value times
16, a percent times 0.16, or the largest bound of a `clamp()`. The static
engine has no layout and cannot resolve a size that needs a real layout box.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue. A large title set in an italic serif family is
the same pattern. SwiftUI uses `Font.custom(_:size:).italic()`. UIKit uses
`UIFont(name:size:)` with a serif family and an italic trait. Jetpack Compose
uses `FontStyle.Italic` with a `FontFamily.Serif` or a custom serif. The 48px
threshold is a web pixel. The platform unit is pt or sp, so the threshold
must be re-expressed for the platform. A declared value is not a rendered
size. See `../guidance/mobile-extraction.md`.

## 4. Evaluation

The law, from `check_italic_serif` in `crates/core/src/checks/rules.rs`:

1. `fontStyle` must be `italic`.
2. The tag must be `h1`, or `h2` with a size at or above 48px.
3. The size must be at or above 48px.
4. The primary face must be a serif. `resolve_serif` returns a serif when the
   first non-generic family is in `KNOWN_SERIF_FONTS`, or when any token in
   the stack is the generic `serif`.

`KNOWN_SERIF_FONTS` holds 34 names: `fraunces, recoleta, newsreader, playfair
display, playfair, cormorant, cormorant garamond, garamond, eb garamond,
tiempos, tiempos headline, tiempos text, lora, vollkorn, spectral, source
serif pro, source serif 4, source serif, ibm plex serif, merriweather, libre
caslon, libre baskerville, baskerville, georgia, times new roman, times, dm
serif display, dm serif text, instrument serif, gt sectra, ogg, canela,
freight display, freight text`.

Pass: any of the four conditions is false. Fail: all four hold.

### Portable algorithm

Use the input names from section 2.

1. Read `fontStyle`. Require it to be exactly `italic`.
2. Read `tagName`. Require `h1`, or `h2` with `fontSize >= 48.0`.
3. Require `fontSize >= 48.0`.
4. Resolve the serif family. Split `fontFamily` on commas, lower-case each
   token, and strip one leading and one trailing quote. The primary face is
   the first token that is not empty and not a generic face
   (`serif`, `sans-serif`, `monospace`, `cursive`, `fantasy`, `inherit`,
   `initial`, `unset`, `revert`, `system-ui`, `ui-serif`, `ui-sans-serif`,
   `ui-monospace`, `ui-rounded`, `-apple-system`, `blinkmacsystemfont`,
   `segoe ui`). The family is serif when the primary face is in
   `KNOWN_SERIF_FONTS` (34 names listed in section 4), or when any token is
   the generic `serif`.
5. Fail when all four hold. Report `values.tag`, `values.primary`, and
   `values.fontSizePx`. Pass otherwise.

## 5. Result JSON

```json
{
  "check": "italic-serif-display",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "italic-serif-display",
      "severity": "warning",
      "message": "The h1 is italic serif at 88px, the generated hero pattern.",
      "selector": "h1.hero",
      "file": null,
      "line": 0,
      "snippet": "italic serif h1 (fraunces) at 88px \"Fraunces 88px italic\"",
      "values": { "tag": "h1", "fontStyle": "italic", "primary": "fraunces", "fontSizePx": 88 },
      "advisory": false
    }
  ],
  "inputs": { "tag": "h1", "fontStyle": "italic", "fontFamily": "Fraunces, Georgia, serif", "fontSizePx": 88 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: oversized italic serif hero -->
<h1 style="font-family: 'Fraunces', Georgia, serif; font-style: italic; font-size: 88px">
  Fraunces 88px italic
</h1>
```

```html
<!-- should pass: italic serif under the 48px hero threshold is a pull quote, not a hero -->
<blockquote style="font-family: 'Fraunces', Georgia, serif; font-style: italic; font-size: 24px">
  Italic serif pull quote
</blockquote>
```

```html
<!-- should pass: serif at hero scale, but roman -->
<h1 style="font-family: 'Fraunces', Georgia, serif; font-style: normal; font-size: 88px">
  Roman serif display
</h1>
```

Fixture `tests/fixtures/antipatterns/italic-serif-display.html` produces five
italic-serif-display findings: Fraunces 88px, Recoleta 64px, Playfair Display
72px, an inline Fraunces `em` at 72px, and an unknown serif at 56px with a
generic `serif` fallback. The static engine also reports the overused fonts
Fraunces, Recoleta, and Inter.

Verified against: fixture `tests/fixtures/antipatterns/italic-serif-display.html`; golden `tests/oracle/golden/detect-fixture-json-italic-serif-display-html.json` (five italic-serif-display findings and three overused-font findings).

## 7. Source fidelity

The Rust law is `check_italic_serif` in `crates/core/src/checks/rules.rs`.
The browser adapter is `check_element_italic_serif_dom` in
`crates/core/src/browser/element_checks.rs`. The static adapter is
`check_element_italic_serif` in `crates/html/src/adapters.rs`, dispatched
from `crates/html/src/engine.rs`. The JavaScript paths are
`checks.mjs#checkItalicSerif` and `detect-html.mjs`.

The static engine sizes with `resolve_hero_heading_size_px`, so a `rem` or
`em` size reads at 16px per unit and a percent reads at 0.16 per unit. The
browser engine reads the real computed size. This is a known static-engine
limit, not a parity break. The code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, run this Python script on an HTML file. It reads the
declared `font-style`, `font-family`, and `font-size` of each `h1` and `h2`,
plus any `em` or `i` descendant with its own style, applies the four
conditions, and prints the `CheckResult`. It uses the standard library `re`
only.

```python
#!/usr/bin/env python3
"""italic-serif-display fallback: read h1/h2 headings and their em/i
descendants, apply the four conditions, print the CheckResult."""
import json
import re
import sys

KNOWN_SERIF = set(
    "fraunces recoleta newsreader playfair display playfair cormorant cormorant garamond "
    "garamond eb garamond tiempos tiempos headline tiempos text lora vollkorn spectral "
    "source serif pro source serif 4 source serif ibm plex serif merriweather libre caslon "
    "libre baskerville baskerville georgia times new roman times dm serif display "
    "dm serif text instrument serif gt sectra ogg canela freight display freight text".split())
GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "inherit", "initial",
           "unset", "revert", "system-ui", "ui-serif", "ui-sans-serif", "ui-monospace",
           "ui-rounded", "-apple-system", "blinkmacsystemfont", "segoe ui"}

def strip_quotes(f):
    f = f.strip()
    if len(f) >= 2 and f[0] in "\"'" and f[-1] == f[0]:
        return f[1:-1]
    return f

def resolve_serif(ff):
    if not ff:
        return None, False
    tokens = [strip_quotes(t).lower() for t in ff.split(",")]
    primary = next((t for t in tokens if t and t not in GENERIC), None)
    if primary is None:
        return None, False
    if primary in KNOWN_SERIF or any(t == "serif" for t in tokens):
        return primary, True
    return primary, False

def size_px(v):
    v = v.strip().lower()
    m = re.match(r"^(-?\d*\.?\d+)(px|rem|em|%)?$", v)
    if not m:
        return None
    n = float(m.group(1))
    u = m.group(2) or ""
    if u in ("rem", "em"):
        return n * 16.0
    if u == "%":
        return n * 0.16
    return n

def props(attrs):
    m = re.search(r'style="([^"]*)"', attrs, re.I)
    out = {}
    if m:
        for d in re.finditer(r"([a-z-]+)\s*:\s*([^;]+)", m.group(1), re.I):
            out[d.group(1).strip().lower()] = d.group(2).strip()
    return out

def check(tag, st, fam, size, text):
    if st != "italic":
        return None
    if tag != "h1" and not (tag == "h2" and size >= 48.0):
        return None
    if size < 48.0:
        return None
    primary, is_serif = resolve_serif(fam)
    if not is_serif:
        return None
    primary = primary or "serif"
    snippet = "italic serif %s (%s) at %dpx \"%s\"" % (tag, primary, round(size), text[:60])
    return {"tag": tag, "primary": primary, "fontSizePx": round(size), "snippet": snippet}

HEADING = re.compile(r"<(h[12])\b([^>]*)>(.*?)</\1>", re.I | re.S)
EM = re.compile(r"<(em|i)\b([^>]*)>(.*?)</\1>", re.I | re.S)

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    for m in HEADING.finditer(text):
        tag, attrs, inner = m.group(1).lower(), m.group(2), m.group(3)
        p = props(attrs)
        size = size_px(p.get("font-size", ""))
        if size is None:
            continue
        text_only = re.sub(r"<[^>]+>", "", inner)
        f = check(tag, p.get("font-style", "normal").lower(), p.get("font-family", ""), size, text_only)
        if f:
            findings.append(f)
            continue
        for em in EM.finditer(inner):
            ep = props(em.group(2))
            esize = size_px(ep.get("font-size", ""))
            if esize is None:
                esize = size
            f = check(tag, ep.get("font-style", "normal").lower(), ep.get("font-family", ""), esize,
                      re.sub(r"<[^>]+>", "", em.group(3)))
            if f:
                findings.append(f)
                break
    result = {
        "check": "italic-serif-display", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "italic-serif-display", "severity": "warning",
                      "message": "The %s is italic serif at %dpx, the generated hero pattern." % (
                          f["tag"], f["fontSizePx"]),
                      "selector": f["tag"], "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["Declared values only; the author cascade and computed sizes are not resolved. The editorial-intent judgment stays with a human."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

It cannot read the author intent, so an editorial page still reports and
needs a human judgment.

## 9. Limits

The check cannot read context. A magazine or editorial page that means the
italic serif hero reports the same as a generated page. The static engine
cannot resolve a size that needs a real layout box. A serif face that the
detector does not know reports only when the stack ends in the generic
`serif`.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[fontStyle, fontFamily, fontSize]
  B --> C[italic and serif and at least 48px]
  C --> D[h1, or h2 at least 48px]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The static engine sizes the heading with `resolve_hero_heading_size_px`
(`crates/core/src/checks/rules.rs:1907-1946`): a plain px value, a `rem` or
`em` value times 16, a percent times 0.16, or the largest bound of a
`clamp()`.

```rust
// crates/core/src/checks/rules.rs:1759-1844
/// JS `f.trim().replace(/^['"]|['"]$/g, '')`.
fn strip_font_quotes(f: &str) -> &str {
    let t = js::trim(f);
    let is_quote = |b: u8| b == b'\'' || b == b'"';
    let bytes = t.as_bytes();
    let start = if !bytes.is_empty() && is_quote(bytes[0]) {
        1
    } else {
        0
    };
    let end = if bytes.len() > start && is_quote(bytes[bytes.len() - 1]) {
        bytes.len() - 1
    } else {
        bytes.len()
    };
    &t[start..end]
}

/// JS: checks.mjs#resolveSerif
pub fn resolve_serif(font_family: Option<&str>) -> SerifResolution {
    let none = SerifResolution {
        primary: None,
        is_serif: false,
    };
    let ff = match font_family {
        None | Some("") => return none,
        Some(s) => s,
    };
    let tokens: Vec<String> = ff
        .split(',')
        .map(|f| js::to_lower_case(strip_font_quotes(f)))
        .collect();
    let primary = tokens
        .iter()
        .find(|f| !f.is_empty() && !set_has(GENERIC_FONTS, f))
        .cloned();
    let primary = match primary {
        None => return none,
        Some(p) => p,
    };
    if set_has(KNOWN_SERIF_FONTS, &primary) {
        return SerifResolution {
            primary: Some(primary),
            is_serif: true,
        };
    }
    if tokens.iter().any(|t| t == "serif") {
        return SerifResolution {
            primary: Some(primary),
            is_serif: true,
        };
    }
    SerifResolution {
        primary: Some(primary),
        is_serif: false,
    }
}

/// JS: checks.mjs#checkItalicSerif
pub fn check_italic_serif(opts: &ItalicSerifOpts) -> Vec<RuleHit> {
    if opts.font_style.as_deref() != Some("italic") {
        return Vec::new();
    }
    let tag = opts.tag.as_str();
    if tag != "h1" && !(tag == "h2" && opts.font_size >= 48.0) {
        return Vec::new();
    }
    if opts.font_size < 48.0 {
        return Vec::new();
    }
    let res = resolve_serif(opts.font_family.as_deref());
    if !res.is_serif {
        return Vec::new();
    }
    let text = slice_utf16_start(js::trim(opts.heading_text.as_deref().unwrap_or("")), 60);
    vec![RuleHit::new(
        "italic-serif-display",
        format!(
            "italic serif {} ({}) at {}px \"{}\"",
            tag,
            res.primary.as_deref().unwrap_or("serif"),
            number_to_string(math_round(opts.font_size)),
            text
        ),
    )]
}
```

```rust
// crates/foundation/src/constants.rs:178-198, 210-246
/// JS `GENERIC_FONTS`. Includes the CSS generics plus platform faces for
/// design-system/serif resolution.
pub const GENERIC_FONTS: &[&str] = &[
    "serif",
    "sans-serif",
    "monospace",
    "cursive",
    "fantasy",
    "inherit",
    "initial",
    "unset",
    "revert",
    "system-ui",
    "ui-serif",
    "ui-sans-serif",
    "ui-monospace",
    "ui-rounded",
    "-apple-system",
    "blinkmacsystemfont",
    "segoe ui",
];

/// JS `KNOWN_SERIF_FONTS`.
pub const KNOWN_SERIF_FONTS: &[&str] = &[
    "fraunces",
    "recoleta",
    "newsreader",
    "playfair display",
    "playfair",
    "cormorant",
    "cormorant garamond",
    "garamond",
    "eb garamond",
    "tiempos",
    "tiempos headline",
    "tiempos text",
    "lora",
    "vollkorn",
    "spectral",
    "source serif pro",
    "source serif 4",
    "source serif",
    "ibm plex serif",
    "merriweather",
    "libre caslon",
    "libre baskerville",
    "baskerville",
    "georgia",
    "times new roman",
    "times",
    "dm serif display",
    "dm serif text",
    "instrument serif",
    "gt sectra",
    "ogg",
    "canela",
    "freight display",
    "freight text",
];
```

```rust
// crates/html/src/adapters.rs:1385-1431
/// JS: checks.mjs#checkElementItalicSerif(el, style, tag)
pub fn check_element_italic_serif(
    el: &StaticElement<'_>,
    style: &StyleValues,
    tag: &str,
) -> Vec<RuleHit> {
    if tag != "h1" && tag != "h2" {
        return Vec::new();
    }
    let mut pending = vec![*el];
    while let Some(node) = pending.pop() {
        let mut ancestor = Some(node);
        let mut hidden = false;
        while let Some(parent) = ancestor {
            let s = parent.style();
            if sv(s, "display") == "none"
                || matches!(sv(s, "visibility"), "hidden" | "collapse")
                || sv(s, "contentVisibility") == "hidden"
                || sv_opt(s, "opacity").is_some_and(|v| parse_float(v) <= 0.01)
                || parent.get_attribute("aria-hidden").as_deref() == Some("true")
                || parent.get_attribute("hidden").is_some()
            {
                hidden = true;
                break;
            }
            ancestor = parent.parent_element();
        }
        if hidden {
            continue;
        }
        if !js::trim(&node.direct_text()).is_empty() {
            let s = if node == *el { style } else { node.style() };
            let hits = check_italic_serif(&ItalicSerifOpts {
                tag: tag.to_string(),
                font_style: Some(sv(s, "fontStyle").to_string()),
                font_family: Some(sv(s, "fontFamily").to_string()),
                font_size: resolve_hero_heading_size_px(sv_opt(s, "fontSize")),
                heading_text: Some(el.text_content()),
            });
            if !hits.is_empty() {
                return hits;
            }
        }
        pending.extend(node.children().into_iter().rev());
    }
    Vec::new()
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/foundation/src/constants.rs`,
`crates/core/src/browser/element_checks.rs`, `crates/html/src/adapters.rs`,
`crates/html/src/engine.rs`.
