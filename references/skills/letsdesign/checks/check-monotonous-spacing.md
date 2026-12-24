---
id: monotonous-spacing
name: Monotonous spacing
category: slop
severity: warning
engines: [regex, static-html]
surfaces: [server, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/html_patterns.rs
  adapters: crates/detect/src/regex_matchers.rs
  fixtures: tests/fixtures/antipatterns/monotonous-spacing-resets.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: monotonous-spacing

## 1. The law

One spacing value is used everywhere, with no rhythm and no variation.
The check fails when more than 60 percent of the page's spacing samples round
to one value and no more than three distinct positive values exist.
Category: `slop`. Severity: `warning`.

Give related items a tight grouping. Give sections a generous separation.
The description says: use tight groupings for related items and generous
separations between sections.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `spacingValues` | list of numbers, px | Every padding, margin, gap, and Tailwind spacing sample. |
| `roundedSpacing` | list of numbers, px | Each sample rounded to the nearest 4 px. |
| `dominantPct` | number | The share of the most common rounded value. |
| `uniqueValues` | list of numbers | The distinct positive rounded values. |

The check reads only values it can name. A value in a custom property or a
calculated expression is not read.

## 3. Extraction

```mermaid
flowchart LR
  A[server CSS or html class list] --> B[spacing values] --> C[round to 4 px] --> D[dominant share and unique count] --> E[pass or fail]
```

### 3.1 Live server

Read the HTTP body and the linked Cascading Style Sheets (CSS). The engine is
`analyze_monotonous_spacing` in `crates/detect/src/regex_matchers.rs`. It
scans the raw text with four regular expressions:

- `SPACING_PX_RE`: `padding` or `margin`, with an optional side, then `Npx`.
- `SPACING_REM_RE`: the same properties with a decimal `Nrem`.
- `GAP_RE`: `gap: Npx`.
- `TW_SPACING_RE`: a Tailwind class token `p-`, `px-`, `py-`, `pt-`, `pb-`,
  `pl-`, `pr-`, `m-`, `mx-`, `my-`, `mt-`, `mb-`, `ml-`, `mr-`, or `gap-`
  followed by digits.

### 3.2 Live browser

There is no browser engine for this check. Computed spacing after layout is
not the authored rhythm this law measures. Use the server or the static
HyperText Markup Language (HTML) surface.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The engine is the layout block
of `check_html_patterns_picking` in `crates/core/src/checks/html_patterns.rs`.
It reads the same four expressions from the page's style text and class text.
The two Rust functions use the same thresholds. Limits: no media evaluation,
no resolved custom properties, no runtime state.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A design that repeats one padding value is
the same shape in SwiftUI `padding`, Jetpack Compose `Modifier.padding`,
React Native `StyleSheet`, or Flutter `EdgeInsets`. Read the declared
constants. A declared value is not a rendered gap. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

| Gate | Condition | Constant |
|---|---|---|
| Sample floor | at least 10 spacing samples | 10 |
| Pixel range | a padding or margin sample kept when 0 < v < 200 | 200 |
| Rounding | each sample rounds to the nearest 4 px | 4 |
| Dominance | dominant share > 0.6 | 0.6 |
| Variety | no more than 3 distinct positive values | 3 |
| Reset guard | the dominant value is not `0` | exclusion |

A rem sample becomes pixels with `round(value * 16)`. A Tailwind class token
becomes pixels with `value * 4`. A `gap: Npx` sample is not clamped.

Pass: fewer than 10 samples, a dominant share at or below 0.6, more than 3
distinct positive values, or a dominant value of 0. Fail: all gates hold.
There is no advisory condition.

The law in the source:

```rust
if dominant_pct > 0.6 && unique.len() <= 3 {
    if dominant != "0" {
        findings.push(pf("monotonous-spacing", ...));
    }
}
```

### Portable algorithm

1. Collect spacing samples from the style text and the class text:
   - a `padding` or `margin` value in px, kept when 0 < v < 200;
   - the same in rem, converted to px with `round(value * 16)`;
   - a `gap: Npx` value, not clamped;
   - a Tailwind spacing class, converted with `value * 4`.
2. Round each sample to the nearest 4 px.
3. Pass when there are fewer than 10 samples.
4. Count each rounded value. Let `dominant_pct` be the largest count divided
   by the total. Count the distinct positive rounded values.
5. Fail when `dominant_pct > 0.6` and the distinct positive values are at
   most 3 and the dominant value is not `0`. Pass otherwise. There is no
   advisory condition.

## 5. Result JSON

```json
{
  "check": "monotonous-spacing",
  "surface": "html",
  "target": "src/page.css",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "monotonous-spacing",
      "severity": "warning",
      "message": "~16px used 10/10 times (100%)",
      "selector": null,
      "file": "src/page.css",
      "line": 0,
      "snippet": "padding: 16px;",
      "values": { "dominantPx": 16, "count": 10, "total": 10, "percent": 100 },
      "advisory": false
    }
  ],
  "inputs": { "roundedSpacing": [16, 16, 16, 16, 16, 16, 16, 16, 16, 16] },
  "evidence": { "file": "src/page.css" },
  "notes": []
}
```

## 6. Examples

Should flag. Ten samples all round to 16 px.

```html
<style>
  .a { padding: 16px; margin: 16px; }
  .b { padding: 16px; margin: 16px; }
  .c { padding: 16px; margin: 16px; }
  .d { padding: 16px; margin: 16px; }
  .e { padding: 16px; margin: 16px; }
</style>
```

Should pass. The most common value is zero, which is a reset, not a rhythm.

```html
<div class="p-0 md:p-0 pr-0"><span class="p-0">Row</span></div>
```

Fixture: `tests/fixtures/antipatterns/monotonous-spacing-resets.html`. It is
the pass case. The golden file
`detect-fixture-json-monotonous-spacing-resets-html.json` reports no findings.

Verified against: fixture `tests/fixtures/antipatterns/monotonous-spacing-resets.html`; golden `tests/oracle/golden/detect-fixture-json-monotonous-spacing-resets-html.json` (no finding, because this fixture is the pass case). The source test `monotonous_spacing_ignores_zero_resets` in `crates/core/src/checks/html_patterns.rs` covers the flag case.

## 7. Source fidelity

The Rust law is the layout block of `check_html_patterns_picking` in
`crates/core/src/checks/html_patterns.rs` and `analyze_monotonous_spacing`
in `crates/detect/src/regex_matchers.rs`. Both read the same four
expressions and the same thresholds. The JavaScript original is
`checks.mjs`. JavaScript object keys order integer keys first; the Rust
port copies that order, but the comment notes the maximum is unique when
the share is above 0.6, so the order never decides. No `JS-PARITY` note
exists.

The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small script that collects the four expression matches from
the style text and class list, rounds each to 4 px, and applies the three
gates. Name the libraries `cssparser` and `html5ever`. The script cannot
prove what a browser computes after media queries and custom properties.

A runnable script that reads style and class text and applies the gates:

```javascript
// monotonous-spacing.mjs — run: node monotonous-spacing.mjs <file>
// Read the file bytes and scan the four spacing expressions.
import { readFileSync } from "node:fs";

const text = readFileSync(process.argv[2], "utf8");
const vals = [];
const px = /(?:padding|margin)(?:-(?:top|right|bottom|left))?\s*:\s*(\d+)px/gi;
const rem = /(?:padding|margin)(?:-(?:top|right|bottom|left))?\s*:\s*([0-9.]+)rem/gi;
const gap = /gap\s*:\s*(\d+)px/gi;
const tw = /(?:^|\s)(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap)-(\d+)(?:\s|$)/g;

for (const m of text.matchAll(px)) { const v = parseFloat(m[1]); if (v > 0 && v < 200) vals.push(v); }
for (const m of text.matchAll(rem)) { const v = Math.round(parseFloat(m[1]) * 16); if (v > 0 && v < 200) vals.push(v); }
for (const m of text.matchAll(gap)) vals.push(parseFloat(m[1]));
for (const m of text.matchAll(tw)) vals.push(parseFloat(m[1]) * 4);

const rounded = vals.map((v) => Math.round(v / 4) * 4);
if (rounded.length < 10) {
  console.log(JSON.stringify({ check: "monotonous-spacing", status: "pass", note: "fewer than 10 samples" }, null, 2));
  process.exit(0);
}
const counts = new Map();
for (const v of rounded) counts.set(v, (counts.get(v) || 0) + 1);
const maxCount = Math.max(...counts.values());
const dominantPct = maxCount / rounded.length;
const unique = [...new Set(rounded)].filter((v) => v > 0);
const dominant = [...counts.entries()].find(([, c]) => c === maxCount)[0];
const fail = dominantPct > 0.6 && unique.length <= 3 && dominant !== 0;
console.log(JSON.stringify({
  check: "monotonous-spacing",
  status: fail ? "fail" : "pass",
  findings: fail ? [`~${dominant}px used ${maxCount}/${rounded.length} times (${Math.round(dominantPct * 100)}%)`] : [],
}, null, 2));
```

The script does not resolve `var(...)` or `calc(...)` values, so it misses
spacing a browser would compute from custom properties.

## 9. Limits

- A page that resets spacing with many zero values passes, on purpose.
- A value in `var(...)` or `calc(...)` is not read and does not count.
- The check measures authored rhythm, not rendered gaps.
- A Tailwind class with an arbitrary value is not a plain digit token and is
  not read.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}`, `{D}`, and `{WS}` expand to word boundary, digit, and whitespace.

### Regex analyzer

```rust
// crates/detect/src/regex_matchers.rs:2731-2764
re!(
    SPACING_PX_RE,
    format!(
        "(?:{p}|{m})(?:-(?:{top}|{right}|{bottom}|{left}))?{WS}*:{WS}*({D}+){px}",
        p = ci("padding"),
        m = ci("margin"),
        top = ci("top"),
        right = ci("right"),
        bottom = ci("bottom"),
        left = ci("left"),
        px = ci("px")
    )
);
re!(
    SPACING_REM_RE,
    format!(
        "(?:{p}|{m})(?:-(?:{top}|{right}|{bottom}|{left}))?{WS}*:{WS}*([0-9.]+){rem}",
        p = ci("padding"),
        m = ci("margin"),
        top = ci("top"),
        right = ci("right"),
        bottom = ci("bottom"),
        left = ci("left"),
        rem = ci("rem")
    )
);
re!(
    GAP_RE,
    format!("{}{WS}*:{WS}*({D}+){}", ci("gap"), ci("px"))
);
re!(
    TW_SPACING_RE,
    format!("{B}(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap)-({D}+){B}")
);
```

```rust
// crates/detect/src/regex_matchers.rs:2777-2861
fn analyze_monotonous_spacing(content: &str, file_path: &str) -> Vec<Finding> {
    let mut vals: Vec<f64> = Vec::new();
    for m in SPACING_PX_RE.captures_iter(content) {
        let v = num(&m[1]);
        if v > 0.0 && v < 200.0 {
            vals.push(v);
        }
    }
    for m in SPACING_REM_RE.captures_iter(content) {
        let v = math_round(parse_float(&m[1]) * 16.0);
        if v > 0.0 && v < 200.0 {
            vals.push(v);
        }
    }
    for m in GAP_RE.captures_iter(content) {
        vals.push(num(&m[1]));
    }
    for m in TW_SPACING_RE.captures_iter(content) {
        vals.push(num(&m[1]) * 4.0);
    }
    let rounded: Vec<f64> = vals.iter().map(|v| math_round(v / 4.0) * 4.0).collect();
    if rounded.len() < 10 {
        return vec![];
    }
    let mut counts: Vec<(String, f64)> = Vec::new();
    for v in &rounded {
        let key = number_to_string(*v);
        if let Some(slot) = counts.iter_mut().find(|(k, _)| *k == key) {
            slot.1 += 1.0;
        } else {
            counts.push((key, 1.0));
        }
    }
    let max_count = counts
        .iter()
        .map(|(_, c)| *c)
        .fold(f64::NEG_INFINITY, f64::max);
    let pct = max_count / rounded.len() as f64;
    let mut unique: Vec<f64> = Vec::new();
    for v in &rounded {
        set_add(&mut unique, *v);
    }
    let unique: Vec<f64> = unique.into_iter().filter(|v| *v > 0.0).collect();
    if pct <= 0.6 || unique.len() > 3 {
        return vec![];
    }
    let mut ordered: Vec<(String, f64)> = Vec::new();
    let mut ints: Vec<(String, f64)> = counts
        .iter()
        .filter(|(k, _)| is_array_index_key(k))
        .cloned()
        .collect();
    ints.sort_by(|a, b| {
        a.0.parse::<u64>()
            .unwrap()
            .cmp(&b.0.parse::<u64>().unwrap())
    });
    ordered.extend(ints);
    ordered.extend(
        counts
            .iter()
            .filter(|(k, _)| !is_array_index_key(k))
            .cloned(),
    );
    ordered.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
    let dominant = ordered[0].0.clone();
    // A most common value of zero is resetting spacing, not repeating one gap.
    if dominant == "0" {
        return vec![];
    }
    vec![finding(
        "monotonous-spacing",
        file_path,
        &format!(
            "~{dominant}px used {}/{} times ({}%)",
            number_to_string(max_count),
            rounded.len(),
            number_to_string(math_round(pct * 100.0))
        ),
        0.0,
    )]
}
```

`is_array_index_key` (`regex_matchers.rs:2766-2775`) reproduces the JavaScript
object key ordering; because the dominant share is above 0.6, the maximum is
unique and the ordering never decides.

### Static HTML pattern

```rust
// crates/core/src/checks/html_patterns.rs:759-825
    // --- Layout ---
    let mut spacing_values: Vec<f64> = Vec::new();
    for sm in SPACING_PX_RE.captures_iter(style_text) {
        let v = parse_int(&sm[1], 10);
        if v > 0.0 && v < 200.0 {
            spacing_values.push(v);
        }
    }
    for sm in GAP_PX_RE.captures_iter(style_text) {
        spacing_values.push(parse_int(&sm[1], 10));
    }
    for sm in TW_SPACE_RE.captures_iter(class_text) {
        spacing_values.push(parse_int(&sm[1], 10) * 4.0);
    }
    for sm in SPACING_REM_RE.captures_iter(style_text) {
        let v = math_round(parse_float(&sm[1]) * 16.0);
        if v > 0.0 && v < 200.0 {
            spacing_values.push(v);
        }
    }
    let rounded_spacing: Vec<f64> = spacing_values
        .iter()
        .map(|v| math_round(v / 4.0) * 4.0)
        .collect();
    if rounded_spacing.len() >= 10 {
        let mut counts: Vec<(String, f64, usize)> = Vec::new();
        for &v in &rounded_spacing {
            let key = number_to_string(v);
            if let Some(slot) = counts.iter_mut().find(|(k, _, _)| *k == key) {
                slot.2 += 1;
            } else {
                counts.push((key, v, 1));
            }
        }
        let max_count = counts.iter().map(|c| c.2).max().unwrap_or(0);
        let dominant_pct = max_count as f64 / rounded_spacing.len() as f64;
        let mut unique: Vec<f64> = Vec::new();
        for &v in &rounded_spacing {
            if !unique.iter().any(|u| (u.is_nan() && v.is_nan()) || *u == v) {
                unique.push(v);
            }
        }
        let unique: Vec<f64> = unique.into_iter().filter(|v| *v > 0.0).collect();
        if dominant_pct > 0.6 && unique.len() <= 3 {
            let dominant = &counts.iter().find(|c| c.2 == max_count).unwrap().0;
            if dominant != "0" {
                findings.push(pf(
                    "monotonous-spacing",
                    format!(
                        "~{}px used {}/{} times ({}%)",
                        dominant,
                        max_count,
                        rounded_spacing.len(),
                        number_to_string(math_round(dominant_pct * 100.0))
                    ),
                    None,
                ));
            }
        }
    }
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/html_patterns.rs`,
`crates/detect/src/regex_matchers.rs`.
