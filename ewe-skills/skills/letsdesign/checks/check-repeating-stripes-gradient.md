---
id: repeating-stripes-gradient
name: Repeating-gradient stripes
category: slop
severity: advisory
engines: [static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/html_patterns.rs
  adapters: crates/core/src/browser/driver.rs, crates/core/src/checks/html_patterns.rs
  fixtures: tests/fixtures/antipatterns/gpt-tells.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Repeating-gradient stripes

## 1. The law

A repeating gradient used as surface decoration is a recurring generated
user interface signature. The check advises on a `repeating-linear-gradient`,
`repeating-radial-gradient`, or `repeating-conic-gradient` that actually
tiles, rather than a ramp that draws once. The category is `slop`. The
severity is `advisory`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `backgroundImage` | string | The computed `background-image` value, for the browser form. |
| `maskImage` | string | The computed `mask-image` value, for the browser form. |
| `styleText` | string | The stylesheet text, for the file form. |

A surface that cannot read computed style reads the declarations instead.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `background-image`,
`background`, and `mask-image` declarations. The file form in section 4 runs
over the stylesheet text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
`getComputedStyle(el).backgroundImage`, `.maskImage`, and `.webkitMaskImage`.
The browser checks that the value still holds `repeating-`; a pseudo-element
that paints nothing is dropped.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared values. State the limits: no layout, no media
evaluation, no real interaction state. Scalable Vector Graphics (SVG) paints
stripes with an `svg:pattern` or a repeated gradient fill, not a CSS
repeating-gradient background, so the check is `not-applicable` to that SVG
form.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a weak native analogue: stripes drawn by hand.

- Jetpack Compose: `Canvas` with `drawLine` in a loop.
- Flutter: a `CustomPainter`.

There is no single declared property that names a repeating gradient, so a
source read cannot prove the tell. Treat the native surfaces as
`not-applicable`. Point to `../guidance/mobile-extraction.md` for the
shared method.

## 4. Evaluation

The matcher `REPEATING_GRADIENT_RE` in
`crates/core/src/checks/html_patterns.rs` finds a token of the form
`repeating-linear-gradient(`, `repeating-radial-gradient(`, or
`repeating-conic-gradient(`.

The tiling test, `repeating_gradient_repeats` in the same file, then decides
whether the ramp actually repeats:

| Ramp | Verdict |
|---|---|
| Starts at 0 and ends at the full length, written as `100%`, `360deg`, `400grad`, `1turn`, or bare | Draws once. Pass. |
| Any other stop span | Tiles. Advise. |
| Radial with any ending shape other than the default `farthest-corner` | Tiles. Advise. |
| A stop list the engine cannot read, or a `var()` in it | Tiles. Advise. |

The browser form reads `backgroundImage`, `maskImage`, and `webkitMaskImage`
and reports the finding when the browser `stands` gate accepts. For the host
arm it accepts when all three computed values are empty (the capture did not
record them) or when any one of them still holds `repeating-`. For a
`::before` / `::after` arm, the pseudo paints nothing when its `content` is
`none` or `normal`, which drops it; otherwise that arm accepts when
`maskImage` is empty or holds `repeating-`, or when `backgroundImage` holds
`repeating-`. An empty value is an unrecorded value and answers yes.

Pass: no matching token, or every matching token draws once. Advisory: a
matching token tiles. Because the severity is `advisory`, the finding never
fails a gate.

Finding text:

```text
repeating-gradient decorative stripes
```

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. Scan `styleText` for the token `repeating-linear-gradient(`,
   `repeating-radial-gradient(`, or `repeating-conic-gradient(` (the matcher
   `repeating-(linear|radial|conic)-gradient\s*\(`, case-insensitive).
2. For each match, read the text after the `(` and decide whether the ramp
   tiles:
   - Split the argument list into stops on commas outside parentheses. Split
     each stop into tokens on whitespace outside parentheses; lowercase every
     token.
   - Choose the first stop index: 0 when the first token is `transparent` or
     `currentcolor`, or when `parse_any_color` reads it as a color. That
     parser accepts `#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa`, `rgb()` /
     `rgba()`, `hsl()` / `hsla()`, `hwb()`, `oklch()`, `oklab()`, `lch()`,
     `lab()`, `color(<space> c1 c2 c3)` for the `srgb`, `srgb-linear`, and
     `display-p3` spaces, `color-mix()`, and CSS named colors. Otherwise 1
     (the first argument is a direction or a shape). A first token
     containing `var(` tiles at once.
   - Fewer than `firstIndex + 2` stops: tiles.
   - Radial with a direction/shape prelude (`firstIndex == 1`): walk the
     prelude tokens. `at` skips to the next `in`; `in` skips 2 tokens, and 2
     more when the token after the landed one is `hue`; `circle`, `ellipse`,
     `farthest-corner` advance by 1; any other token means the ending shape
     is sized, which tiles.
   - Read the first stop's position and the last stop's position. A position
     resolves to a fraction: any zero value (`0`, `0%`, `0px`, and so on,
     whatever unit) is 0; `100%`, `360deg`, `400grad`, or `1turn` (bare or
     inside `calc()`) is 1; any other non-zero value with a different unit,
     or a `var()`, is unknown.
   - `startsAtZero` is true when the first stop has no position or its
     position is 0. `endsAtFull` is true when the last stop is a single token
     (no position) or its position is 1.
   - The ramp draws once (does not tile) only when `startsAtZero AND
     endsAtFull`. Any other stop span tiles. A stop list the engine cannot
     read, or a lone stop that may be a `var()` holding a color and a
     position, tiles.
3. A tiling token is a candidate with the message `repeating-gradient
   decorative stripes`. The browser form reads the computed
   `backgroundImage`, `maskImage`, and `webkitMaskImage` and stands when all
   three are empty (unrecorded) or when any still holds `repeating-`; a
   pseudo-element whose `content` is `none` or `normal` paints nothing and is
   dropped, and otherwise its arm stands when `maskImage` is empty or holds
   `repeating-`, or when `backgroundImage` holds `repeating-`.

Tie-break: the rule reports at most one finding, the first candidate that
the `stands` gate accepts. It offers the gate at most `PICK_MAX_CANDIDATES`
= 16 tiling candidates in source order; when none stands it reports
nothing. In the browser, `stands` is `pattern_finding_stands`: the
candidate's enclosing CSS selector must be non-empty and resolve to at least
one live element that is not waived and is painted at capture, and on at
least one such element the computed-paint test of step 3 must pass, where an
empty computed value is an unrecorded value that answers yes. In a file
engine, `stands` accepts every candidate, so the first tiling candidate
reports. Severity is advisory; the finding never fails a gate.

## 5. Result JSON

```json
{
  "check": "repeating-stripes-gradient",
  "surface": "server",
  "target": "src/index.css",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "repeating-stripes-gradient",
      "severity": "advisory",
      "message": "A repeating gradient tiles as surface decoration.",
      "selector": ".stripes",
      "file": "src/index.css",
      "line": 0,
      "snippet": "repeating-gradient decorative stripes",
      "values": {
        "gradient": "repeating-linear-gradient(45deg, #000 0 10px, #fff 10px 20px)"
      },
      "advisory": true
    }
  ],
  "inputs": {
    "backgroundImage": "repeating-linear-gradient(45deg, #000 0 10px, #fff 10px 20px)"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should advise:

```css
.stripes { background-image: repeating-linear-gradient(45deg, #000 0 10px, #fff 10px 20px); }
```

Should pass, a repeating token that draws once across the box:

```css
.facet { background-image: repeating-linear-gradient(#fff 0%, #ddd 100%); }
```

```mermaid
flowchart LR
  A[surface] --> B[read gradient declarations]
  B --> C{repeating gradient tiles}
  C -->|yes| D[advisory]
  C -->|no| E[pass]
```

Fixture: `tests/fixtures/antipatterns/gpt-tells.html`. The golden file
`detect-fixture-json-gpt-tells-html.json` reports one advisory finding,
`repeating-gradient decorative stripes`.

Verified against: fixture `tests/fixtures/antipatterns/gpt-tells.html`; golden `tests/oracle/golden/detect-fixture-json-gpt-tells-html.json` (one advisory finding, `repeating-gradient decorative stripes`).

## 7. Source fidelity

Rust: `REPEATING_GRADIENT_RE` and `repeating_gradient_repeats` in
`crates/core/src/checks/html_patterns.rs`. The browser computed form is in
`crates/core/src/browser/driver.rs`. The JavaScript is `checkHtmlPatterns`
and the computed-paint gate in `checks.mjs`. The tiling rule must stay the
same on both sides. No `JS-PARITY` mark is needed. The code is embedded in
section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, use `puppeteer` or `playwright` for a live
page: read the values in 3.2 and test section 4. For a file, use `scraper`
with `html5ever` and `cssparser` and scan the declarations. The script cannot
prove the stripes are visible, only that the declaration names them.

Runnable fallback, file surface (stylesheet text):

```python
#!/usr/bin/env python3
"""repeating-stripes-gradient on a stylesheet. Pure Python.

It scans the stylesheet text for repeating-*-gradient tokens and applies the
tiling test. It cannot prove the stripes are visible, only that a declaration
names a repeating gradient that tiles. It reports at most one finding: the
first tiling candidate the `stands` gate accepts, after offering at most
PICK_MAX_CANDIDATES candidates. A stylesheet-only scan has no DOM, so its
`stands` gate accepts every candidate (the file engine's behavior).
Usage: python repeating_stripes.py src/index.css
"""
import json, re, sys

PICK_MAX_CANDIDATES = 16

TOKEN = re.compile(r"repeating-(?:linear|radial|conic)-gradient\s*\(", re.I)
COLOR = re.compile(
    r"^#[0-9a-f]{3,8}$|^(?:rgb|hsl|hwb|oklch|oklab|lab|lch|color-mix|color)\(",
    re.I)
NAMED_COLORS = {
    "black", "white", "gray", "grey", "silver", "dimgray", "darkgray",
    "lightgray", "gainsboro", "whitesmoke", "red", "crimson", "tomato",
    "coral", "salmon", "orange", "gold", "yellow", "olive", "lime", "green",
    "teal", "turquoise", "cyan", "aqua", "skyblue", "dodgerblue", "blue",
    "navy", "indigo", "rebeccapurple", "purple", "violet", "orchid",
    "magenta", "fuchsia", "hotpink", "pink", "maroon",
}


def parse_color(tok):
    return (COLOR.match(tok) is not None or tok in NAMED_COLORS
            or tok in ("transparent", "currentcolor"))


def split_top_level(s, is_sep):
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                parts.append(s[start:i])
                return [p.strip() for p in parts if p.strip()]
        elif is_sep(ch) and depth == 0:
            parts.append(s[start:i])
            start = i + 1
    parts.append(s[start:])
    return [p.strip() for p in parts if p.strip()]


def tokens(stop):
    return [t.lower() for t in split_top_level(stop, str.isspace)]


def gradient_position(token):
    t = re.sub(r"\s+", "", token)
    while t.startswith("calc(") and t.endswith(")"):
        t = t[5:-1]
    m = re.match(r"^(-?[0-9.]+)", t)
    if not m:
        return None
    n = float(m.group(1))
    if n == 0.0:
        # Any zero value is 0, whatever unit follows (0, 0%, 0px, 0deg...).
        return 0.0
    full = {"%": 100.0, "deg": 360.0, "grad": 400.0, "turn": 1.0}.get(t[m.end():])
    if full is None:
        return None
    return n / full


def repeats(args, radial):
    stops = split_top_level(args, lambda c: c == ",")
    first_tok = tokens(stops[0])[0] if stops and tokens(stops[0]) else ""
    if parse_color(first_tok) or first_tok in ("transparent", "currentcolor"):
        first_index = 0
    elif "var(" in first_tok:
        return True
    else:
        first_index = 1
    if len(stops) < first_index + 2:
        return True
    if radial and first_index == 1:
        prelude = tokens(stops[0])
        i = 0
        while i < len(prelude):
            tok = prelude[i]
            if tok == "at":
                i += 1
                while i < len(prelude) and prelude[i] != "in":
                    i += 1
            elif tok == "in":
                i += 2
                if i + 1 < len(prelude) and prelude[i + 1] == "hue":
                    i += 2
            elif tok in ("circle", "ellipse", "farthest-corner"):
                i += 1
            else:
                return True
    first = tokens(stops[first_index])
    last = tokens(stops[-1])
    if len(last) == 1 and "var(" in last[0]:
        return True
    starts_at_zero = gradient_position(first[1]) == 0.0 if len(first) > 1 else True
    ends_at_full = len(last) == 1 or (last and gradient_position(last[-1]) == 1.0)
    return not (starts_at_zero and ends_at_full)


def stands(finding):
    # A stylesheet-only scan has no DOM to resolve a selector against, so it
    # matches the file engine: every candidate stands.
    return True


def run(path):
    text = open(path, encoding="utf-8").read()
    out = []
    offered = 0
    for m in TOKEN.finditer(text):
        radial = "radial" in m.group(0).lower()
        # Take the text after the '(' to the matching ')'.
        depth, end = 1, m.end()
        while end < len(text) and depth:
            if text[end] == "(":
                depth += 1
            elif text[end] == ")":
                depth -= 1
            end += 1
        args = text[m.end():end - 1]
        if not repeats(args, radial):
            continue
        offered += 1
        if offered > PICK_MAX_CANDIDATES:
            break
        finding = {"check": "repeating-stripes-gradient", "severity": "advisory",
                   "message": "A repeating gradient tiles as surface decoration.",
                   "file": path, "line": text[:m.start()].count("\n") + 1,
                   "snippet": "repeating-gradient decorative stripes",
                   "values": {"gradient": m.group(0) + "…"},
                   "advisory": True}
        if stands(finding):
            out.append(finding)
            break
    print(json.dumps({"check": "repeating-stripes-gradient", "surface": "server",
                      "target": path, "status": "advisory" if out else "pass",
                      "severity": "advisory", "findings": out,
                      "inputs": {}, "evidence": {}, "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
```

## 9. Limits

- A ramp that starts at 0 and ends at the full length is a faceted fill, not
  stripes.
- A stop list with a `var()` counts as repeating even though the engine
  cannot read it.
- SVG pattern stripes and hand-drawn native stripes are not read.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/core/src/checks/html_patterns.rs:463-473
re!(
    REPEATING_GRADIENT_RE,
    format!(
        r"{repeating}-(?:{linear}|{radial}|{conic})-{gradient}{WS}*\(",
        repeating = ci("repeating"),
        linear = ci("linear"),
        radial = ci("radial"),
        conic = ci("conic"),
        gradient = ci("gradient")
    )
);
```

```rust
// crates/core/src/checks/css_scan.rs:1994-2017
pub(crate) fn split_top_level(s: &str, is_sep: impl Fn(char) -> bool) -> Vec<&str> {
    let mut parts = Vec::new();
    let mut depth = 0i32;
    let mut start = 0usize;
    for (i, c) in s.char_indices() {
        match c {
            '(' => depth += 1,
            ')' => {
                depth -= 1;
                if depth < 0 {
                    parts.push(&s[start..i]);
                    return parts.into_iter().map(js::trim).filter(|p| !p.is_empty()).collect();
                }
            }
            _ if depth == 0 && is_sep(c) => {
                parts.push(&s[start..i]);
                start = i + c.len_utf8();
            }
            _ => {}
        }
    }
    parts.push(&s[start..]);
    parts.into_iter().map(js::trim).filter(|p| !p.is_empty()).collect()
}
```

```rust
// crates/core/src/checks/html_patterns.rs:504-589
fn repeating_gradient_repeats(args: &str, radial: bool) -> bool {
    use crate::checks::css_scan::split_top_level;
    let stops = split_top_level(args, |c| c == ',');
    let tokens = |stop: &str| -> Vec<String> {
        split_top_level(stop, char::is_whitespace).into_iter().map(js::to_lower_case).collect()
    };
    // The first argument is a direction or a shape unless it opens with a colour.
    let first_index = match tokens(stops.first().copied().unwrap_or("")).first() {
        Some(t)
            if crate::color::parse_any_color(Some(t)).is_some()
                || matches!(t.as_str(), "transparent" | "currentcolor") =>
        {
            0
        }
        Some(t) if t.contains("var(") => return true,
        _ => 1,
    };
    if stops.len() < first_index + 2 {
        return true;
    }
    if radial && first_index == 1 {
        let prelude = tokens(stops[0]);
        let mut sized = false;
        let mut i = 0;
        while i < prelude.len() {
            match prelude[i].as_str() {
                "at" => {
                    i += 1;
                    while i < prelude.len() && prelude[i] != "in" {
                        i += 1;
                    }
                }
                "in" => {
                    i += 2;
                    if prelude.get(i + 1).is_some_and(|t| t == "hue") {
                        i += 2;
                    }
                }
                "circle" | "ellipse" | "farthest-corner" => i += 1,
                _ => {
                    sized = true;
                    break;
                }
            }
        }
        if sized {
            return true;
        }
    }
    let first = tokens(stops[first_index]);
    let last = tokens(stops[stops.len() - 1]);
    if last.len() == 1 && last[0].contains("var(") {
        return true;
    }
    let starts_at_zero = first.get(1).map_or(true, |p| gradient_position(p) == Some(0.0));
    let ends_at_full = last.len() == 1 || last.last().is_some_and(|p| gradient_position(p) == Some(1.0));
    !(starts_at_zero && ends_at_full)
}

fn gradient_position(token: &str) -> Option<f64> {
    let mut t: String = token.chars().filter(|c| !c.is_whitespace()).collect();
    while let Some(inner) = t.strip_prefix("calc(").and_then(|r| r.strip_suffix(')')) {
        t = inner.to_string();
    }
    let split = t
        .find(|c: char| !(c.is_ascii_digit() || c == '.' || c == '-' || c == '+'))
        .unwrap_or(t.len());
    let n: f64 = if split == 0 { return None } else { t[..split].parse().ok()? };
    if n == 0.0 {
        return Some(0.0);
    }
    let full = match &t[split..] {
        "%" => 100.0,
        "deg" => 360.0,
        "grad" => 400.0,
        "turn" => 1.0,
        _ => return None,
    };
    Some(n / full)
}
```

```rust
// crates/core/src/checks/html_patterns.rs:646-648
/// How many candidates a one-candidate rule offers the `stands` gate of
/// [`check_html_patterns_picking`] before it reports none.
pub const PICK_MAX_CANDIDATES: usize = 16;
```

```rust
// crates/core/src/checks/html_patterns.rs:925-942
findings.extend(
    REPEATING_GRADIENT_RE
        .find_iter(style_text)
        .filter(|m| {
            let radial = js::to_lower_case(m.as_str()).contains("radial");
            repeating_gradient_repeats(&style_text[m.end()..], radial)
        })
        .map(|sm| {
            pf(
                "repeating-stripes-gradient",
                "repeating-gradient decorative stripes".to_string(),
                enclosing_css_selector(style_text, sm.start()),
            )
        })
        .take(PICK_MAX_CANDIDATES)
        .find(|f| stands(f)),
);
```

```rust
// crates/core/src/checks/html_patterns.rs:691-708
/// [`check_html_patterns_with`] where a rule that reports only its first
/// candidate (bounce-easing, dark-glow, radial-halo,
/// repeating-stripes-gradient, codex-grid-background) reports the first one
/// `stands` accepts. A rendering engine passes its selector and paint gates,
/// so a candidate whose rule matches nothing it shows (a rule inside an
/// `@media` block that does not apply) does not hide a later one that
/// does. The file engines accept every candidate, which is the first. Each
/// rule offers `stands` at most [`PICK_MAX_CANDIDATES`] candidates: every
/// offer resolves a selector over the style text before it and the engine
/// then queries the page for it, so an unbounded walk over a large
/// stylesheet whose candidates all sit in rules nothing matches is
/// quadratic in the stylesheet.
pub fn check_html_patterns_picking(
    html: &str,
    corpora: Option<&HtmlPatternCorpora>,
    context: &PatternContext,
    stands: &dyn Fn(&PatternFinding) -> bool,
) -> Vec<PatternFinding> {
```

```rust
// crates/core/src/browser/driver.rs:1248-1302
fn computed_paint_applies(dom: &dyn Dom, el: ElId, selector: &str, rule: &str, snippet: &str) -> bool {
    let has = |v: &str, needle: &str| v.to_ascii_lowercase().contains(needle);
    let drawn = |v: &str| v != "none" && v != "initial";
    let shadow_props: &[&str] = if snippet.contains("text-shadow") {
        &["textShadow"]
    } else {
        &["boxShadow"]
    };
    let applies = |read: &dyn Fn(&str) -> String, pseudo: bool| match rule {
        "repeating-stripes-gradient" if pseudo => {
            let mask = read("maskImage");
            mask.is_empty() || has(&mask, "repeating-") || has(&read("backgroundImage"), "repeating-")
        }
        "repeating-stripes-gradient" => {
            let values = [read("backgroundImage"), read("maskImage"), read("webkitMaskImage")];
            values.iter().all(|v| v.is_empty()) || values.iter().any(|v| has(v, "repeating-"))
        }
        "radial-halo" => {
            let image = read("backgroundImage");
            image.is_empty() || has(&image, "radial-gradient")
        }
        "codex-grid-background" => {
            let image = read("backgroundImage");
            image.is_empty() || has(&image, "gradient")
        }
        "dark-glow" => shadow_props.iter().any(|p| {
            let v = read(p);
            v.is_empty() || drawn(&v)
        }),
        _ => true,
    };
    if !matches!(rule, "repeating-stripes-gradient" | "radial-halo" | "codex-grid-background" | "dark-glow") {
        return true;
    }
    let host = || applies(&|prop: &str| dom.style(el, prop), false);
    let pseudo = |name: &str| {
        if rule != "repeating-stripes-gradient" {
            return true;
        }
        let content = dom.pseudo_style(el, name, "content").unwrap_or_default();
        if content == "none" || content == "normal" {
            return false;
        }
        applies(&|prop: &str| dom.pseudo_style(el, name, prop).unwrap_or_default(), true)
    };
    selector_list_pseudos(selector).into_iter().any(|part| match part {
        Some(name) => pseudo(name),
        None => host(),
    })
}
```

```rust
// crates/core/src/browser/driver.rs:1188-1236
/// Whether a pattern finding stands on the live page: `None` when its
/// selector resolves to nothing, only to waived elements, only to elements
/// nobody sees, or (for a style-text stripe) to no card rounded away from
/// it; otherwise the elements its selector resolves to (`None` inside when
/// it names no selector).
fn pattern_finding_stands(
    dom: &dyn Dom,
    f: &crate::checks::css_scan::PatternFinding,
) -> Option<Option<Vec<ElId>>> {
    let Some(selector) = f.selector.as_deref().filter(|s| !s.is_empty()) else {
        return Some(None);
    };
    let matches = selector_nodes_for_live_dom(dom, selector)?;
    if matches.is_empty() {
        return None;
    }
    if !matches.iter().any(|el| !scoped_ignore_active(dom, *el, &f.id)) {
        return None;
    }
    // A motion, glow or dot declared for elements a visitor never
    // sees (a loader at `display: none`, a progress bar inside a
    // transparent wrapper, the rail of a stepper not drawn at this
    // width) is not on the page.
    if !super::painted::page_form_painted(dom, &f.id, &matches) {
        return None;
    }
    // A stripe, glow, halo or grid rule inside an `@media` or `@supports`
    // block that does not apply, or one a later rule overrides, paints
    // nothing on the element it names: the element's computed style must
    // carry what the rule declares ([`computed_paint_applies`]).
    if !matches.iter().any(|&el| computed_paint_applies(dom, el, selector, &f.id, &f.snippet)) {
        return None;
    }
    // A stripe on any edge from the style-text scans reports only
    // on a card rounded away from it, read off the elements it paints.
    if let Some(side) = crate::checks::css_scan::side_stripe_index(f) {
        let rounded = matches.iter().any(|&el| {
            let corners = crate::checks::measures::parse_radius_corners(
                Some(&dom.style(el, "borderRadius")),
                dom.rect(el).width,
            );
            crate::checks::rules::is_rounded_away_from_side(corners.as_ref(), side)
        });
        if !rounded {
            return None;
        }
    }
    Some(Some(matches))
}
```

`selector_list_pseudos` splits a selector list on commas outside quotes,
brackets, and parentheses and returns the `::before` / `::after` each part
names. The browser `stands` gate is `pattern_finding_stands`, embedded above:
it resolves the candidate's enclosing selector to live elements, drops the
candidate when nothing matches or every match is waived or unpainted, and
then asks `computed_paint_applies` whether at least one match still carries
what the rule declares. For a stripe, `computed_paint_applies` accepts the
host when all three computed values are empty (unrecorded) or any one holds
`repeating-`, and accepts a pseudo when its `content` is drawn and its
`maskImage` is empty or holds `repeating-`, or its `backgroundImage` holds
`repeating-`. The file engine passes a `stands` that accepts every
candidate.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/html_patterns.rs`,
`crates/core/src/browser/driver.rs`.
