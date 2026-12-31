---
id: hard-offset-shadow
name: Hard offset shadow
category: quality
severity: advisory
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/hard_offset_shadow.rs
  adapters: crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/hard-offset-shadow.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: hard-offset-shadow

## 1. The law

A visible box-shadow layer with no blur, a non-negative spread, and an offset
of at least 4 px is a hard offset shadow. The check reports it as a review
prompt: it can belong to an intentional neobrutalist direction. Category:
`quality`. Severity: `advisory`.

This is not evidence of an AI author and not a command to remove the shadow.
The reviewer must decide whether the direction is intentional.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `boxShadow` | string | The computed box-shadow value. |
| `currentColor` | string | The element color, for `currentColor` shadows. |
| `opacity` | number | The effective element opacity. |
| `visibility` | string | The computed visibility. |

A malformed layer invalidates the whole declaration, so the check returns
nothing until every layer parses.

## 3. Extraction

```mermaid
flowchart LR
  A[surface] --> B[box-shadow layers and color] --> C[unblurred offset at least 4px and visible] --> D[advisory or pass]
```

### 3.1 Live server

A server read cannot prove this check: it needs the resolved shadow and the
effective opacity. A server read that only has HTTP bytes returns `unknown`.

### 3.2 Live browser

Read `boxShadow`, `color`, `opacity`, and `visibility` from
`getComputedStyle`. The browser law is `check_hard_offset_shadow` in
`crates/core/src/checks/hard_offset_shadow.rs`, shared with the static
engine. The browser form also walks the ancestors: an element with the
`hidden` attribute, `display: none`, or `visibility: hidden` reports nothing.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The static engine runs
`hard-offset-shadow` on every element and calls
`check_element_hard_offset_shadow` in `crates/html/src/adapters.rs`. It
tokenizes the shadow with `cssparser`. Limits: no layout, so a static read
cannot measure a rendered pixel. It reads the declared values only.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. SwiftUI `shadow(color:radius:x:y:)` and
Compose `Modifier.shadow` declare an offset and a blur radius. Read the
declared values. A declared value is not a rendered pixel and not a measured
softness. See `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `check_hard_offset_shadow`. For each layer:

| Gate | Condition |
|---|---|
| Visible | effective alpha = color alpha * opacity, above 0.1 |
| Not inset | layer is not `inset` |
| No blur | blur is 0 or absent |
| Non-negative spread | spread >= 0 or absent |
| Offset | `max(abs(x), abs(y)) >= 4.0` |

The short law from the source:

```rust
if blur == 0.0 && spread >= 0.0 && v[0].abs().max(v[1].abs()) >= 4.0 {
    return vec![RuleHit::new("hard-offset-shadow", format!(
        "box-shadow: {}: hard offset with no blur; check whether this belongs to the intended visual direction", text.trim()
    ))];
}
```

The 4 px floor comes from the fixture, which separates deliberate displaced
slabs from small offset accents. Pass: no layer meets the gates. Advisory:
one does. There is no hard failure. An intentional use can be waived with
`data-impeccable-ignore="hard-offset-shadow"`.

### Portable algorithm

1. Read `boxShadow`. If it is empty or `none` (case-insensitive), pass.
2. Split the value into comma-separated layers at parenthesis depth zero. If
   any layer fails to parse, the whole declaration is invalid and the check
   passes: no finding is emitted until every layer parses.
3. Parse each layer into its tokens in order. Read the length tokens first:
   x offset, y offset, blur, spread. A length in `px` resolves; a length of
   0 in any unit resolves to 0; any other non-px length is unresolved and
   the layer is dropped. The length group must hold 2 to 4 entries, and a
   blur below 0 is invalid. An `inset` word may appear before or after the
   lengths but not between them. One colour may appear (a name, hex,
   `currentcolor`, or a colour function); it may surround the length group
   but not split it.
4. Gate, per layer: not `inset`; `opacity` is finite; the effective alpha
   `colorAlpha * opacity` is above 0.1; blur is 0 or absent; spread is 0,
   absent, or positive; and `max(abs(x), abs(y)) >= 4.0`.
5. Advisory when a layer meets the gate. Report the first such layer.
   Otherwise pass. Tie-break: the first layer in source order wins.

## 5. Result JSON

```json
{
  "check": "hard-offset-shadow",
  "surface": "browser",
  "target": "src/Button.tsx",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "hard-offset-shadow",
      "severity": "advisory",
      "message": "A 4px by 4px offset shadow with no blur needs a design check.",
      "selector": ".panel",
      "file": "src/Button.tsx",
      "line": 8,
      "snippet": "box-shadow: 4px 4px 0 #333;",
      "values": { "offsetXPx": 4, "offsetYPx": 4, "blurPx": 0, "spreadPx": 0 },
      "advisory": true
    }
  ],
  "inputs": { "offsetXPx": 4, "offsetYPx": 4, "blurPx": 0 },
  "evidence": { "file": "src/Button.tsx", "line": 8 },
  "notes": ["Advisory. Waive with data-impeccable-ignore=\"hard-offset-shadow\"."]
}
```

## 6. Examples

Should flag as advisory. An unblurred 4 px offset shadow.

```html
<div class="panel" style="box-shadow: 4px 4px 0 #333;">Panel</div>
```

Should pass. A soft elevation with a 12 px blur.

```html
<div class="panel" style="box-shadow: 0 4px 12px #333;">Panel</div>
```

Fixture: `tests/fixtures/antipatterns/hard-offset-shadow.html`. The golden
file `detect-fixture-text-hard-offset-shadow-html.json` reports 4 advisory
notes.

Verified against: fixture `tests/fixtures/antipatterns/hard-offset-shadow.html`; golden `tests/oracle/golden/detect-fixture-text-hard-offset-shadow-html.json` (four advisory findings).

## 7. Source fidelity

The Rust law is `check_hard_offset_shadow` in
`crates/core/src/checks/hard_offset_shadow.rs`, shared by both engines. The
static adapter is `check_element_hard_offset_shadow` in
`crates/html/src/adapters.rs`. The JavaScript original is
`checks.mjs#checkHardOffsetShadow`. No `JS-PARITY` note exists for this
check. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, run this Python script on an HTML or CSS file. It parses every
`box-shadow` value and applies the portable algorithm, then prints the
`CheckResult`. It uses the standard library `re` only.

```python
#!/usr/bin/env python3
"""hard-offset-shadow fallback: parse box-shadow layers, apply the gate,
print the CheckResult."""
import json
import re
import sys

def split_layers(v):
    out, depth, cur = [], 0, ""
    for c in v:
        depth += (c == "(") - (c == ")")
        if c == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    out.append(cur)
    return [s.strip() for s in out if s.strip()]

def color_alpha(paint):
    p = paint.strip()
    if p.lower() == "transparent":
        return 0.0
    if re.match(r"^#[0-9a-fA-F]{3,8}$", p):
        h = p[1:]
        if len(h) in (3, 4):
            h = "".join(c + c for c in h)
        if len(h) == 8:
            return int(h[6:], 16) / 255.0
        return 1.0
    m = re.search(r"[/,]\s*([0-9.]+%?)\s*\)\s*$", p)
    if m:
        t = m.group(1)
        return (float(t.rstrip("%")) / 100.0) if t.endswith("%") else float(t)
    if re.match(r"^[a-zA-Z]+$", p):
        return 1.0
    return None

def parse_layer(layer):
    tokens = re.findall(
        r"#[0-9a-fA-F]{3,8}|[a-zA-Z][\w-]*\([^)]*\)"
        r"|-?\d*\.?\d+(?:px|em|rem|ex|ch|vw|vh|vmin|vmax|cm|mm|q|in|pt|pc)?|[a-zA-Z]+",
        layer)
    lengths, color, inset, closed = [], None, False, False
    for t in tokens:
        if t.lower() == "inset":
            if inset:
                return None
            inset = True
            closed |= bool(lengths)
            continue
        m = re.match(r"^(-?\d*\.?\d+)(.*)$", t)
        if m:
            num, unit = m.group(1), m.group(2).lower()
            if unit == "" or unit == "px" or float(num) == 0.0:
                if closed:
                    return None
                lengths.append(float(num))
                continue
            return None
        a = color_alpha(t)
        if a is None:
            return None
        closed |= bool(lengths)
        if color is not None:
            return None
        color = a
    if not (2 <= len(lengths) <= 4) or (len(lengths) >= 3 and lengths[2] < 0):
        return None
    return {"lengths": lengths, "alpha": color if color is not None else 1.0, "inset": inset}

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    for m in re.finditer(r"box-shadow\s*:\s*([^;}]+)", text, re.I):
        layers = split_layers(m.group(1))
        if any(parse_layer(l) is None for l in layers):
            continue
        for l in layers:
            layer = parse_layer(l)
            if layer["inset"]:
                continue
            v = layer["lengths"]
            blur = v[2] if len(v) >= 3 else 0.0
            spread = v[3] if len(v) >= 4 else 0.0
            if blur == 0.0 and spread >= 0.0 and max(abs(v[0]), abs(v[1])) >= 4.0:
                if layer["alpha"] > 0.1:
                    findings.append({"offsetXPx": v[0], "offsetYPx": v[1],
                                     "blurPx": blur, "spreadPx": spread,
                                     "snippet": "box-shadow: %s: hard offset with no blur" % l})
                    break
    result = {
        "check": "hard-offset-shadow", "surface": "html", "target": target,
        "status": "advisory" if findings else "pass", "severity": "advisory",
        "findings": [{"check": "hard-offset-shadow", "severity": "advisory",
                      "message": "A hard offset shadow needs a design check.", "selector": None,
                      "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": True} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["Element opacity and currentColor resolution are simplified; the embedded source is the reference."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove the author intent; that is the reviewer's job. It
also simplifies element opacity and `currentColor`, which the embedded source
resolves.

## 9. Limits

- Non-pixel lengths other than 0 are unresolved and pass. A zero in any unit
  is read as 0.
- A negative spread stays outside the rule.
- A malformed layer rejects the whole list, so a valid layer after an invalid
  one reports nothing.
- An inset shadow is not the review shape and passes.
- A 3.99 px offset passes; the floor is exactly 4.0 px.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The core law is shared by the browser and the static engine.

```rust
// crates/core/src/checks/hard_offset_shadow.rs:6-155
/// Four CSS pixels separates the fixture's deliberate displaced slabs from
/// its small offset accents. This is a review threshold, not a design standard.
/// Negative spread and unresolved lengths/colors stay outside this first rule.
pub fn check_hard_offset_shadow(shadow: &str, current_color: &str, opacity: f64) -> Vec<RuleHit> {
    if !has_shadow(shadow) {
        return Vec::new();
    }
    let mut input = ParserInput::new(shadow);
    let mut parser = Parser::new(&mut input);
    // A malformed layer invalidates the entire CSS declaration, including a
    // matching layer before it. Do not emit findings until every layer parses.
    // Unresolved values likewise cannot establish a visible shadow here.
    let layers: Result<_, cssparser::ParseError<'_, ()>> = parser.parse_comma_separated(|parser| {
        let start = parser.position();
        let layer = parse_layer(parser, current_color).ok_or_else(|| parser.new_custom_error(()))?;
        Ok((parser.slice_from(start), layer))
    });
    let Ok(layers) = layers else {
        return Vec::new();
    };
    for (text, layer) in layers {
        let v = &layer.lengths;
        if layer.inset || !opacity.is_finite() || layer.color.alpha_or_one() * opacity <= 0.1 {
            continue;
        }
        let blur = v.get(2).copied().unwrap_or(0.0);
        let spread = v.get(3).copied().unwrap_or(0.0);
        if blur == 0.0 && spread >= 0.0 && v[0].abs().max(v[1].abs()) >= 4.0 {
            return vec![RuleHit::new("hard-offset-shadow", format!(
                "box-shadow: {}: hard offset with no blur; check whether this belongs to the intended visual direction", text.trim()
            ))];
        }
    }
    Vec::new()
}

/// The rule runs on every element in both engines, so an absent shadow
/// returns before the tokenizer or an ancestor walk runs.
pub fn has_shadow(shadow: &str) -> bool {
    let shadow = shadow.trim();
    !shadow.is_empty() && !shadow.eq_ignore_ascii_case("none")
}

const LENGTH_UNITS: &[&str] = &[
    "px", "em", "rem", "ex", "rex", "ch", "rch", "cap", "rcap", "ic", "ric", "lh", "rlh", "vw", "vh",
    "vi", "vb", "vmin", "vmax", "svw", "svh", "lvw", "lvh", "dvw", "dvh", "cqw", "cqh", "cqi", "cqb",
    "cqmin", "cqmax", "cm", "mm", "q", "in", "pt", "pc",
];

fn is_length_unit(unit: &str) -> bool {
    LENGTH_UNITS.iter().any(|u| unit.eq_ignore_ascii_case(u))
}

struct ShadowLayer {
    lengths: Vec<f64>,
    color: Rgba,
    inset: bool,
}

fn shadow_color(paint: &str) -> Option<Rgba> {
    if paint.eq_ignore_ascii_case("transparent") {
        Some(Rgba::new(0.0, 0.0, 0.0, 0.0))
    } else {
        parse_any_color(Some(paint))
    }
}

// The static CSS serializer can omit whitespace between tokens (0#333 or
// rgb(0,0,0)4px). Tokenize CSS rather than splitting on spaces, keeping nested
// color functions whole and rejecting unresolved lengths and unknown paint.
fn parse_layer(parser: &mut Parser<'_, '_>, current_color: &str) -> Option<ShadowLayer> {
    let mut lengths = Vec::new();
    let mut color = None;
    let mut inset = false;
    let mut lengths_closed = false;
    while !parser.is_exhausted() {
        parser.skip_whitespace();
        let start = parser.position();
        let token = parser.next().ok()?.clone();
        let paint = match token {
            Token::Dimension { value, unit, .. }
                if unit.eq_ignore_ascii_case("px") && value.is_finite() =>
            {
                // Keep the f64 threshold precision used by this check; the
                // tokenizer stores numeric values as f32.
                let raw = parser.slice_from(start);
                let value = raw[..raw.len() - unit.len()].parse::<f64>().ok()?;
                if !value.is_finite() || lengths_closed {
                    return None;
                }
                lengths.push(value);
                continue;
            }
            // A zero length is zero in every unit (`0em` blur paints the same
            // hard edge as `0px`); other non-px lengths stay unresolved.
            Token::Dimension { value, ref unit, .. } if value == 0.0 && is_length_unit(unit) => {
                if lengths_closed {
                    return None;
                }
                lengths.push(0.0);
                continue;
            }
            Token::Number { .. } if parser.slice_from(start).parse::<f64>().ok()? == 0.0 => {
                if lengths_closed {
                    return None;
                }
                lengths.push(0.0);
                continue;
            }
            Token::Ident(ref name) if name.eq_ignore_ascii_case("inset") => {
                if inset {
                    return None;
                }
                inset = true;
                lengths_closed |= !lengths.is_empty();
                continue;
            }
            Token::Ident(ref name) if name.eq_ignore_ascii_case("currentcolor") => current_color,
            Token::Ident(_) | Token::Hash(_) | Token::IDHash(_) => parser.slice_from(start),
            Token::Function(ref name)
                if COLOR_FUNCTION_NAMES
                    .iter()
                    .any(|f| name.eq_ignore_ascii_case(f)) =>
            {
                parser
                    .parse_nested_block(|nested| {
                        while nested.next_including_whitespace_and_comments().is_ok() {}
                        Ok::<_, cssparser::ParseError<'_, ()>>(())
                    })
                    .ok()?;
                parser.slice_from(start)
            }
            _ => return None,
        };
        // Color and inset may surround the length group, but cannot split it.
        lengths_closed |= !lengths.is_empty();
        let parsed = shadow_color(paint)?;
        if color.replace(parsed).is_some() {
            return None;
        }
    }
    if !(2..=4).contains(&lengths.len()) || lengths.get(2).is_some_and(|blur| *blur < 0.0) {
        return None;
    }
    Some(ShadowLayer {
        lengths,
        color: color.or_else(|| shadow_color(current_color))?,
        inset,
    })
}
```

The static adapter resolves the element's visibility and effective opacity,
then calls the shared law.

```rust
// crates/html/src/adapters.rs:1912-1930
/// Only resolved, visible box shadows participate; reference assets and class
/// names do not establish whether a neobrutalist treatment is intentional.
pub fn check_element_hard_offset_shadow(el: &StaticElement<'_>) -> Vec<RuleHit> {
    let box_shadow = sv(el.style(), "boxShadow");
    if !impeccable_core::checks::hard_offset_shadow::has_shadow(box_shadow) {
        return Vec::new();
    }
    let mut current = Some(*el);
    while let Some(node) = current {
        if node.get_attribute("hidden").is_some() || sv(node.style(), "display") == "none" {
            return Vec::new();
        }
        current = node.parent_element();
    }
    if matches!(sv(el.style(), "visibility"), "hidden" | "collapse") { return Vec::new(); }
    impeccable_core::checks::hard_offset_shadow::check_hard_offset_shadow(
        box_shadow, sv(el.style(), "color"), static_effective_opacity(el),
    )
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/hard_offset_shadow.rs`,
`crates/html/src/adapters.rs`.
