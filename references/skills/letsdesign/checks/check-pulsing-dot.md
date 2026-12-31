---
id: pulsing-dot
name: Pulsing status dot
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/css_scan.rs
  adapters: crates/core/src/browser/driver.rs, crates/html/src/engine.rs
  fixtures: tests/fixtures/antipatterns/pulsing-dot.html, tests/fixtures/antipatterns/pulsing-dot-floats-and-bars.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Pulsing status dot

## 1. The law

A tiny round element that pulses forever is a decorative liveness simulation.
The check flags an element whose width and height are both 2 to 16 pixels,
whose longest side is at most 1.5 times the shortest, whose border radius is
round, and that runs an infinite `pulse`, `blink`, or `ping` animation that
does not move the element. Category: slop. Severity: warning. A dot inside a
`header` or `nav` landmark is an error. This matters because a pulsing dot
fakes a live data feed. The source says to reserve pulse animation for
indicators tied to genuinely live, changing data.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `width` | number, px | The element width, resolved from `width` or `inline-size`. |
| `height` | number, px | The element height, resolved from `height` or `block-size`. |
| `border-radius` | string | The radius value, resolved through custom properties. |
| `animation` | string | The animation shorthand, for the infinite iteration count and the name. |
| `animation-name` | string | The longhand name list. |
| `animation-iteration-count` | string | The longhand iteration count. |
| keyframes | map name to boolean | Whether each named keyframe pulses. |
| `class` attribute | string | For the Tailwind `animate-ping` and `animate-pulse` variant. |
| markup ranges | list of byte ranges | The `header` and `nav` landmark ranges in the markup. |

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body and the linked Cascading
Style Sheets (CSS). `scan_css_text_for_pulsing_dot` in
`crates/core/src/checks/css_scan.rs` merges every rule block, resolves
`var()` custom properties, and reads the declaration values. `collect_pulse_keyframes`
in `crates/foundation/src/css/scan.rs` marks each `@keyframes` name as
pulsing or not. Parse the CSS with `cssparser` if you reimplement it.

### 3.2 Live browser

The browser runs the same CSS-text scan against the page style corpus and the
linked stylesheet text. The driver then upgrades a finding whose selector
matches an element with `page_top <= 900.0` pixels to `error`. Read
`getComputedStyle(el)` for the computed `animationName` and
`animationIterationCount`. The in-page probe (browser-bundle `15-snapshot.js`)
supplies the style text and the landmark positions.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Build the author cascade with `cssparser`
and `selectors`. `check_html_patterns` in
`crates/core/src/checks/html_patterns.rs` calls
`scan_css_text_for_pulsing_dot(style_text, Some(html))`. The landmark ranges
come from `landmark_source_ranges` in `crates/foundation/src/css/scan.rs`,
which walks the `header` and `nav` tags. Limits: no layout, no media
evaluation beyond stripping `prefers-reduced-motion: reduce` blocks, no
runtime.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue, but Impeccable has no native detector.

- SwiftUI: a small `Circle` with `opacity` animated by
  `.animation(.easeInOut.repeatForever(...))`.
- UIKit: a repeating `CABasicAnimation` on `opacity` with
  `repeatCount = .infinity`.
- Jetpack Compose: `rememberInfiniteTransition` animating the alpha of a
  small `Box` with a `CircleShape`.
- Flutter: a small `Container` with a `BoxDecoration` and a repeating
  `AnimationController` on opacity.

A source read can name a repeating opacity animation. It cannot prove the
rendered size, the radius, or the motion. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

### Portable algorithm

The algorithm in `scan_css_text_for_pulsing_dot`:

1. Keep only selectors whose animation names are infinite. An animation name
   qualifies when `infinite_animation_names` reads `infinite` from the
   `animation` shorthand or from `animation-iteration-count`.
2. Find a pulsing name: a name in `collect_pulse_keyframes` that pulses, or a
   name that matches `PULSE_NAME_RE`, which is the case-insensitive
   alternation `pulse|blink|ping`.
3. Resolve `width` and `height` (or `inline-size` and `block-size`) to
   pixels. Skip when either side is below 2.0 or above 16.0.
4. Skip when the longest side is more than `PULSE_DOT_MAX_ASPECT` (1.5) times
   the shortest side. This keeps a 3 by 6 pixel waveform bar out.
5. Skip when the radius is not round. `is_round_dot_radius` accepts a
   percentage of 40% or more, a length of 999 pixels or more, or a length of
   at least 0.4 times the shortest side.
6. The Tailwind variant: a `class` attribute that matches `animate-ping` or
   `animate-pulse` (`TW_ANIMATE_RE`), plus `rounded-full`, plus a tiny size
   class `w-1` through `w-4` or `h-1` through `h-4` (or `size-`). When both
   `w-` and `h-` are named, the dot gates of steps 3 and 4 apply.

A keyframe "pulses" when it declares `opacity`, `box-shadow`, or a `transform`
scale that is not on one axis only, and it does not move or resize the box
(`keyframes_move_or_resize` in `crates/foundation/src/css/scan.rs`, travel
below `PULSE_TRAVEL_MIN_PX` of 4.0 pixels).

Severity: a finding inside a `header` or `nav` landmark is `error`
(`landmark_source_ranges`). In the browser, a finding whose matched element
has `page_top <= 900.0` pixels is also `error`. Every other finding is
`warning`.

- Pass: no selector meets all the gates.
- Fail: at least one finding. An in-landmark or first-viewport finding is an
  `error`; the rest are `warning`.

## 5. Result JSON

```json
{
  "check": "pulsing-dot",
  "surface": "browser",
  "target": "src/Status.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "pulsing-dot",
      "severity": "error",
      "message": "A tiny round dot pulses forever inside a header landmark.",
      "selector": ".rec-mark",
      "file": "src/Status.tsx",
      "line": 12,
      "snippet": ".rec-mark: 10x10px dot with infinite \"pulse\" animation in header/nav",
      "values": { "widthPx": 10, "heightPx": 10, "animation": "pulse", "inLandmark": true },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. Fixture: `tests/fixtures/antipatterns/pulsing-dot.html`, expected
5 findings: 4 warnings plus 1 error for the in-header dot.

```css
.live-dot {
  width: 7px; height: 7px;
  border-radius: 50%;
  background: #22c55e;
  animation: pulse 2.4s ease-out infinite;
}
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
```

```html
<span class="animate-ping w-2 h-2 rounded-full bg-emerald-500"></span>
```

Should pass.

```css
/* Rotation only, not a pulse. */
.spinner { width: 14px; height: 14px; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
```

```css
/* Large breathing card: not a dot. */
.breathing-card { width: 240px; height: 120px; border-radius: 16px; animation: pulse 3s ease-in-out infinite; }
```

```css
/* Finite, not infinite. */
.nudge { width: 8px; height: 8px; border-radius: 50%; animation: pulse 0.6s ease-out 3; }
```

Verified against: fixture `tests/fixtures/antipatterns/pulsing-dot.html`; golden `tests/oracle/golden/detect-fixture-json-pulsing-dot-html.json` (five findings: four warnings and one error). The floats-and-bars fixture golden adds ten warnings.

## 7. Source fidelity

Rust logic: `scan_css_text_for_pulsing_dot` in
`crates/core/src/checks/css_scan.rs`. Helpers: `collect_pulse_keyframes`,
`infinite_animation_names`, `landmark_source_ranges`,
`strip_reduced_motion_blocks` in `crates/foundation/src/css/scan.rs`. Browser
severity upgrade: `crates/core/src/browser/driver.rs`. Static HTML call site:
`crates/html/src/engine.rs` through `check_html_patterns`. The source says the
Rust and JavaScript (JS) implementations must stay faithful. No known
difference is marked for this rule.

The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file (static HTML engine) or the
browser engine on a live page. When there is no runner, the smallest script:

1. Read the style text and the markup.
2. Resolve `width`, `height`, and `border-radius` through `var()`.
3. Collect the `@keyframes` and mark the names that pulse.
4. For each rule block, find the infinite animation names and apply the size,
   aspect, and radius gates.
5. Find the `header` and `nav` ranges in the markup and set the severity.

The script needs `cssparser` and `selectors`. A script that cannot resolve
`var()` must mark the value unreadable, not assume it.

A runnable script that reads the style text and markup and applies the gates:

```javascript
// pulsing-dot.mjs — run: node pulsing-dot.mjs <file>
import { readFileSync } from "node:fs";

const text = readFileSync(process.argv[2], "utf8");
const PULSE = /pulse|blink|ping/i;
const findings = [];
const rule = /([^{}]+)\{([^}]*)\}/g;
for (const m of text.matchAll(rule)) {
  const selector = m[1].trim();
  const decls = Object.fromEntries([...m[2].matchAll(/([\w-]+)\s*:\s*([^;]+);?/g)].map((d) => [d[1].toLowerCase(), d[2].trim()]));
  const anim = decls.animation || "";
  const count = decls["animation-iteration-count"] || "";
  const infinite = /infinite/.test(count) || (/\binfinite\b/.test(anim) && !/^\d/.test(count));
  if (!infinite) continue;
  const names = (decls["animation-name"] || (anim ? anim.split(" ")[0] : ""));
  if (!PULSE.test(names)) continue;
  const w = parseFloat(decls.width) || 0;
  const h = parseFloat(decls.height) || 0;
  if (w < 2 || h < 2 || w > 16 || h > 16) continue;
  if (Math.max(w, h) > 1.5 * Math.min(w, h)) continue;
  const radius = decls["border-radius"] || "";
  const pct = /^([0-9.]+)%$/.exec(radius);
  const round = pct ? parseFloat(pct[1]) >= 40 : (parseFloat(radius) || 0) >= 0.4 * Math.min(w, h);
  if (!round) continue;
  findings.push(`${selector}: ${w}x${h}px dot with infinite "${names.trim()}" animation`);
}
for (const m of text.matchAll(/class\s*=\s*"([^"]*)"/g)) {
  const cls = m[1];
  if (/(?:^|\s)animate-(?:ping|pulse)(?:\s|$)/.test(cls) && /(?:^|\s)rounded-full(?:\s|$)/.test(cls) && /(?:^|\s)(?:w|h|size)-(?:1|1\.5|2|2\.5|3|3\.5|4)(?:\s|$)/.test(cls)) {
    findings.push(`Tailwind animate on tiny rounded-full element: ${cls}`);
  }
}
console.log(JSON.stringify({ check: "pulsing-dot", status: findings.length ? "fail" : "pass", findings: [...new Set(findings)] }, null, 2));
```

The script cannot resolve `var(...)` values and cannot read keyframes, so it
misses dots whose size comes from a custom property and over-reads names that
do not pulse.

## 9. Limits

- A `var()` the script cannot resolve stops that declaration from reading.
- The static engine cannot see which element a selector resolves to, so it
  reports the declaration even when no element matches.
- The browser can resolve the selector but cannot read cross-origin
  stylesheet keyframes.
- A dot that is a real live indicator is still flagged. The check is about
  decoration, not the truth of the data. Open question: the source does not
  attempt to detect a real data binding.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}` and `{WS}` expand to word boundary and whitespace.

### Constants and radius gate

```rust
// crates/core/src/checks/css_scan.rs:2925-2963
re!(PCT_VALUE_RE, r"^([0-9.]+)%$".to_string());

/// JS: checks.mjs#isRoundDotRadius
pub fn is_round_dot_radius(radius_value: &str, w: f64, h: f64) -> bool {
    if radius_value.is_empty() {
        return false;
    }
    let trimmed = js::trim(radius_value);
    let first = split_ws(trimmed)[0];
    if let Some(pm) = PCT_VALUE_RE.captures(first) {
        return parse_float(&pm[1]) >= 40.0;
    }
    match css_length_to_px(first) {
        None => false,
        Some(px) => px >= 999.0 || px >= 0.4 * math_min(w, h),
    }
}

re!(
    PULSE_NAME_RE,
    format!("{}|{}|{}", ci("pulse"), ci("blink"), ci("ping"))
);
re!(
    CLASS_ATTR_RE,
    format!(
        r#"{cls}{WS}*={WS}*(?:"([^"]*)"|'([^']*)')"#,
        cls = ci("class")
    )
);
re!(TW_ANIMATE_RE, format!(r"{B}animate-(ping|pulse){B}"));
re!(TW_ROUNDED_FULL_RE, format!(r"{B}rounded-full{B}"));
re!(
    TW_TINY_SIZE_RE,
    format!(r"{B}(?:w|h|size)-(?:1|1\.5|2|2\.5|3|3\.5|4){B}")
);

/// The longest side of a pulsing dot over its shortest.
const PULSE_DOT_MAX_ASPECT: f64 = 1.5;
```

### Core law

```rust
// crates/core/src/checks/css_scan.rs:2977-3124
/// JS: checks.mjs#scanCssTextForPulsingDot. `markup` defaults to `content`.
pub fn scan_css_text_for_pulsing_dot(content: &str, markup: Option<&str>) -> Vec<PatternFinding> {
    let markup = markup.unwrap_or(content);
    let custom_props = collect_css_custom_props(content);
    let keyframes = collect_pulse_keyframes(content);
    let hero_ranges = landmark_source_ranges(markup);
    let mut findings = Vec::new();
    let mut seen: Vec<String> = Vec::new();

    let stripped = strip_reduced_motion_blocks(content);
    let scan_text = COMMENT_RE.replace_all(&stripped, " ").into_owned();
    let mut merged: JsMap<DeclMap> = JsMap::new();
    for m in CSS_RULE_BLOCK_RE.captures_iter(&scan_text) {
        let decls = parse_css_decl_block(&m[2]);
        if decls.is_empty() {
            continue;
        }
        for raw_selector in m[1].split(',') {
            let selector = js::trim(raw_selector);
            if selector.is_empty() || selector.starts_with('@') {
                continue;
            }
            if !merged.has(selector) {
                merged.set(selector, JsMap::new());
            }
            let acc = merged.get_mut(selector).unwrap();
            for (prop, value) in decls.iter() {
                acc.set(prop, value.clone());
            }
        }
    }

    for (selector, decls) in merged.iter() {
        let names = infinite_animation_names(decls);
        if names.is_empty() {
            continue;
        }
        let pulse_name = names.iter().find(|n| match keyframes.get(n) {
            Some(known) => *known,
            None => PULSE_NAME_RE.is_match(n),
        });
        let pulse_name = match pulse_name {
            Some(p) => p,
            None => continue,
        };
        let w = css_length_to_px(&resolve_var_refs(
            get_or(decls, "width", "inline-size"),
            &custom_props,
        ));
        let h = css_length_to_px(&resolve_var_refs(
            get_or(decls, "height", "block-size"),
            &custom_props,
        ));
        let (w, h) = match (w, h) {
            (Some(w), Some(h)) => (w, h),
            _ => continue,
        };
        if w < 2.0 || h < 2.0 || w > 16.0 || h > 16.0 {
            continue;
        }
        if math_max(w, h) > PULSE_DOT_MAX_ASPECT * math_min(w, h) {
            continue;
        }
        let radius = resolve_var_refs(
            decls.get("border-radius").map(|s| s.as_str()).unwrap_or(""),
            &custom_props,
        );
        if !is_round_dot_radius(&radius, w, h) {
            continue;
        }
        if seen.iter().any(|s| s == selector) {
            continue;
        }
        seen.push(selector.clone());
        let in_landmark = selector_hits_landmark(markup, selector, &hero_ranges);
        findings.push(PatternFinding {
            id: "pulsing-dot".to_string(),
            snippet: format!(
                "{} — {}x{}px dot with infinite \"{}\" animation{}",
                selector,
                number_to_string(w),
                number_to_string(h),
                pulse_name,
                if in_landmark { " in header/nav" } else { "" }
            ),
            selector: Some(selector.clone()),
            index: None,
            severity: if in_landmark {
                Some("error".to_string())
            } else {
                None
            },
        });
    }

    for cm in CLASS_ATTR_RE.captures_iter(markup) {
        let cls = cm
            .get(1)
            .or_else(|| cm.get(2))
            .map(|m| m.as_str())
            .filter(|s| !s.is_empty())
            .unwrap_or("");
        let anim = match TW_ANIMATE_RE.captures(cls) {
            Some(a) => a[1].to_string(),
            None => continue,
        };
        if !TW_ROUNDED_FULL_RE.is_match(cls) {
            continue;
        }
        if !TW_TINY_SIZE_RE.is_match(cls) {
            continue;
        }
        if let (Some(w), Some(h)) = (tw_side_px(cls, "w"), tw_side_px(cls, "h")) {
            if w < 2.0 || h < 2.0 || w > 16.0 || h > 16.0 {
                continue;
            }
            if math_max(w, h) > PULSE_DOT_MAX_ASPECT * math_min(w, h) {
                continue;
            }
        }
        let key = format!("tw:{}", cls);
        if seen.contains(&key) {
            continue;
        }
        seen.push(key);
        let in_landmark = index_in_source_ranges(cm.get(0).unwrap().start(), &hero_ranges);
        findings.push(PatternFinding {
            id: "pulsing-dot".to_string(),
            snippet: format!(
                "animate-{} on tiny rounded-full element{}",
                anim,
                if in_landmark { " in header/nav" } else { "" }
            ),
            selector: None,
            index: None,
            severity: if in_landmark {
                Some("error".to_string())
            } else {
                None
            },
        });
    }

    findings
}
```

`tw_side_px` (`css_scan.rs:2967-2974`) converts an unprefixed Tailwind size
class at Tailwind's 4 px step. `collect_pulse_keyframes`,
`infinite_animation_names`, `landmark_source_ranges`, and
`strip_reduced_motion_blocks` live in `crates/foundation/src/css/scan.rs`: the
first marks each `@keyframes` name as pulsing, the second reads the infinite
iteration count, the third finds the `header` and `nav` ranges, and the fourth
strips `prefers-reduced-motion: reduce` blocks. In the browser the driver
upgrades a finding whose matched element has `page_top <= 900.0` to `error`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/css_scan.rs`,
`crates/foundation/src/css/scan.rs`, `crates/core/src/browser/driver.rs`,
`crates/core/src/checks/html_patterns.rs`.
