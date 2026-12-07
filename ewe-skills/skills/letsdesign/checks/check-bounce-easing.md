---
id: bounce-easing
name: Bounce or elastic easing
category: slop
severity: advisory
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs
  adapters: crates/core/src/browser/element_checks.rs, crates/html/src/adapters.rs
  fixtures: tests/fixtures/antipatterns/bounce-easing-pulse.html, tests/fixtures/antipatterns/bounce-easing-unread-property.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Bounce or elastic easing

## 1. The law

An element must not animate with a bounce, elastic, wobble, jiggle, or spring
easing. The check flags an animation name that contains one of those words,
the Tailwind class `animate-bounce`, and any `cubic-bezier()` whose second or
fourth value falls outside the range -0.1 to 1.1. Category: slop. Severity:
advisory. This matters because a real object decelerates smoothly. The source
says to use exponential easing instead: `ease-out-quart`, `ease-out-quint`, or
`ease-out-expo`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `animationName` | string | The computed animation name, or a comma list of names. |
| `animationTimingFunction` | string | The computed animation timing function. |
| `transitionTimingFunction` | string | The computed transition timing function. |
| `class` attribute | string | The element class list, for the Tailwind `animate-bounce` class. |
| `tagName` | string | The element tag. Elements in `SAFE_TAGS` are skipped. |
| keyframes | list of declarations | The page keyframes for a named animation, when readable. |

The keyframes input exists only to apply the pulse exemption. A surface that
cannot read keyframes keeps the finding on a bounce-named animation.

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body and every linked Cascading
Style Sheets (CSS) file. Parse the CSS with `cssparser`. Scan the text with
three matchers from `crates/detect/src/regex_matchers.rs`:

- `ANIMATE_BOUNCE_RE`: the word-boundary token `animate-bounce`.
- `ANIMATION_BOUNCE_RE`: an `animation` or `animation-name` declaration whose
  value contains `bounce`, `elastic`, `wobble`, `jiggle`, or `spring`.
- `CUBIC_BEZIER_RE`: a `cubic-bezier(x1, y1, x2, y2)` call, which the test
  gate then filters.

Read only the declaration values. Do not read layout.

### 3.2 Live browser

Read the computed style with the browser Application Programming Interface
(API): `getComputedStyle(el).animationName`,
`getComputedStyle(el).animationTimingFunction`,
`getComputedStyle(el).transitionTimingFunction`, and the `class` attribute.
`check_element_motion_dom` in `crates/core/src/browser/element_checks.rs`
reads these and passes them to `check_motion`. For the pulse exemption it also
reads `dom.keyframes(name)` and asks `bounce_names_only_pulse` whether every
bounce-named keyframe only pulses.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Build the author cascade with `cssparser` and
`selectors`. The static pattern engine in
`crates/core/src/checks/html_patterns.rs` scans the style text with
`BOUNCE_ANIM_RE` and `BEZIER_RE` and applies the same pulse exemption through
`css_keyframes_only_pulse`. Limits: no layout, no computed values, no media
evaluation. A `cubic-bezier()` whose values sit in a `var()` is unreadable and
is skipped by `bezier_is_unread_custom_property`.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue, but Impeccable has no native detector.

- iOS / SwiftUI: `UIView.animate` with `usingSpringWithDamping` below 1.0, or
  a `CASpringAnimation`. SwiftUI `.spring(response:dampingFraction:)` with a
  damping fraction near 0.
- Jetpack Compose: `SpringSpec` with `DampingRatioLowBouncy`, or
  `animateFloatAsState` with a spring and a low damping ratio.
- Flutter: `Curves.bounceIn`, `Curves.bounceOut`, `Curves.elasticIn`,
  `Curves.elasticOut`.

A source read can name a spring or a bounce curve. It cannot prove the
rendered motion or its overshoot. Point to
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

Three sub-laws, all from `check_motion` in `crates/core/src/checks/rules.rs`:

1. Name: the animation name is not empty, is not `none`, and matches
   `BOUNCE_NAME`, which is the case-insensitive alternation
   `bounce|elastic|wobble|jiggle|spring`.
2. Class: the class list matches the word-boundary token `animate-bounce`.
3. Curve: a `cubic-bezier(x1, y1, x2, y2)` where `y1` is the second value and
   `y2` is the fourth value, and `y1 < -0.1` or `y1 > 1.1` or `y2 < -0.1` or
   `y2 > 1.1`.

The pulse exemption: a bounce-named animation does not report when the page
keyframes for every bounce-named name in the list are readable and only
pulse. `keyframes_only_pulse` in `crates/core/src/checks/css_scan.rs` defines
"only pulse": every declaration only scales between 0 and 1 or fades, nothing
moves, and nothing passes its end value. Keyframes the surface cannot read
keep the finding.

Paint gate: `PaintGate::Box` in `crates/core/src/browser/painted.rs`. An
element whose box shows nothing at rest is not scored.

- Pass: none of the three sub-laws fire, or the pulse exemption clears every
  bounce-named finding.
- Advisory: any of the three sub-laws fire and survive the exemption. The
  severity is advisory, so the finding never fails an automation gate.

### Portable algorithm

1. Read, per element: the animation name or list, the timing functions, the
   class list, and the tag. Skip the tag when it is in `SAFE_TAGS`, in order:
   `blockquote`, `nav`, `a`, `input`, `textarea`, `select`, `pre`, `code`,
   `span`, `th`, `td`, `tr`, `li`, `label`, `button`, `hr`, `html`, `head`,
   `body`, `script`, `style`, `link`, `meta`, `title`, `br`, `img`, `svg`,
   `path`, `circle`, `rect`, `line`, `polyline`, `polygon`, `g`, `defs`,
   `use`.
2. Name test: the animation name is not empty and not `none`, and it contains
   `bounce`, `elastic`, `wobble`, `jiggle`, or `spring`, case-insensitive.
3. Class test: the class list holds the word-boundary token `animate-bounce`.
4. Curve test: a `cubic-bezier(x1, y1, x2, y2)` where `y1` (the second value)
   or `y2` (the fourth value) is below -0.1 or above 1.1.
5. Pulse exemption: drop a bounce-named finding when the page keyframes for
   every bounce-named name in the list are readable and only pulse — they
   only scale between 0 and 1 or fade, nothing moves, and nothing passes its
   end value. Keyframes the surface cannot read keep the finding.
6. Report as `advisory` when any test fires and survives the exemption. Pass
   otherwise.

## 5. Result JSON

```json
{
  "check": "bounce-easing",
  "surface": "browser",
  "target": "src/Hero.tsx",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "bounce-easing",
      "severity": "advisory",
      "message": "A bounce or elastic easing animates the element.",
      "selector": ".ball",
      "file": "src/Hero.tsx",
      "line": 12,
      "snippet": "animation: bounce",
      "values": { "kind": "animation-name", "value": "bounce" },
      "advisory": true
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

The `kind` value is one of `animation-name`, `tailwind-class`, or
`cubic-bezier`.

## 6. Examples

Should flag. Fixture:
`tests/fixtures/antipatterns/bounce-easing-pulse.html`, expected 2 findings.

```css
.flag-ball { animation: fixture-bounce 1s infinite; }
@keyframes fixture-bounce { 0%, 100% { transform: translateY(-25%); } 50% { transform: none; } }
```

```css
.flag-pop { animation: fixture-bounce-in 0.6s both; }
@keyframes fixture-bounce-in { 0% { transform: scale(0); } 60% { transform: scale(1.2); } 100% { transform: scale(1); } }
```

```html
<div class="animate-bounce"></div>
```

```css
transition: transform 0.3s cubic-bezier(.2, 1.4, .4, 1);
```

Should pass. A loader dot that swells in place only.

```css
.pass-loader .dot { animation: fixture-bounceDelay 1.4s infinite ease-in-out both; }
@keyframes fixture-bounceDelay { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }
```

The golden for `bounce-easing-unread-property.html` records one finding:
`cubic-bezier(.2, 1.4, .4, 1)`.

Verified against: fixtures `tests/fixtures/antipatterns/bounce-easing-pulse.html` (golden `tests/oracle/golden/detect-fixture-json-bounce-easing-pulse-html.json`, two findings) and `bounce-easing-unread-property.html` (golden `tests/oracle/golden/detect-fixture-json-bounce-easing-unread-property-html.json`, one finding).

## 7. Source fidelity

Rust logic: `check_motion` in `crates/core/src/checks/rules.rs`
(`BOUNCE_NAME`, `TW_ANIMATE_BOUNCE`, `BEZIER_RE`). Browser adapter:
`check_element_motion_dom` in `crates/core/src/browser/element_checks.rs`.
Regex engine: `ANIMATE_BOUNCE_RE`, `ANIMATION_BOUNCE_RE`, and
`CUBIC_BEZIER_RE` in `crates/detect/src/regex_matchers.rs`. Static HTML:
`check_html_patterns` in `crates/core/src/checks/html_patterns.rs`. The source
says the Rust and JavaScript (JS) implementations must stay faithful. No
known difference is marked for this rule.

The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file, which uses the regex and the
static HTML engines, or the browser engine on a live page. When there is no
runner, the smallest script:

1. Read the style text and the `class` attributes.
2. Match `animate-bounce` with a word boundary.
3. Match `animation` and `animation-name` values against
   `bounce|elastic|wobble|jiggle|spring`.
4. Match `cubic-bezier(...)` and test the second and fourth values against
   -0.1 and 1.1.
5. If a bounce name fires, read its `@keyframes` and apply the pulse
   exemption.

The script needs `cssparser` or a regex engine. A script that cannot read the
keyframes cannot apply the pulse exemption and must say so.

A runnable script that reads style and class text and applies the three tests:

```javascript
// bounce-easing.mjs — run: node bounce-easing.mjs <file>
import { readFileSync } from "node:fs";

const text = readFileSync(process.argv[2], "utf8");
const BOUNCE = /bounce|elastic|wobble|jiggle|spring/i;
const findings = [];
for (const m of text.matchAll(/(?:^|\s)(animate-bounce)(?:\s|$)/g)) {
  findings.push(`animate-bounce (Tailwind)`);
}
for (const m of text.matchAll(/animation(?:-name)?\s*:\s*([^;{}]+)/gi)) {
  const value = m[1];
  if (BOUNCE.test(value)) {
    const token = value.split(",").map((s) => s.trim()).find((p) => BOUNCE.test(p)) || value.trim();
    findings.push(`animation: ${token}`);
  }
}
for (const m of text.matchAll(/cubic-bezier\(\s*([\d.-]+)\s*,\s*([\d.-]+)\s*,\s*([\d.-]+)\s*,\s*([\d.-]+)\s*\)/g)) {
  const y1 = parseFloat(m[2]);
  const y2 = parseFloat(m[4]);
  if (y1 < -0.1 || y1 > 1.1 || y2 < -0.1 || y2 > 1.1) {
    findings.push(`cubic-bezier(${m[1]}, ${m[2]}, ${m[3]}, ${m[4]})`);
  }
}
console.log(JSON.stringify({ check: "bounce-easing", status: findings.length ? "advisory" : "pass", severity: findings.length ? "advisory" : null, findings: [...new Set(findings)] }, null, 2));
```

The script cannot read keyframes, so it cannot apply the pulse exemption and
may report a loader dot that only swells in place.

## 9. Limits

- `BOUNCE_NAME` matches a substring. A name such as `springboard` contains
  `spring` and fires. The source documents this by matching the word inside
  the animation value, not the whole name.
- The browser cannot read keyframes from a cross-origin stylesheet. The
  finding then stands.
- A value inside `var()` cannot be read by the static engine.
- Motion over time is not provable from a static read. The check reads
  declared timing, not measured easing.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}` and `{WS}` expand to word boundary and whitespace.

### Regex matcher

```rust
// crates/detect/src/regex_matchers.rs:1724-1753
re!(ANIMATE_BOUNCE_RE, format!("{B}animate-bounce{B}"));
re!(
    ANIMATION_BOUNCE_RE,
    format!(
        "{anim}(?:{name})?{WS}*:{WS}*([^;{{}}]*(?:{b}|{e}|{w}|{j}|{s})[^;{{}}]*)",
        anim = ci("animation"),
        name = ci("-name"),
        b = ci("bounce"),
        e = ci("elastic"),
        w = ci("wobble"),
        j = ci("jiggle"),
        s = ci("spring")
    )
);
re!(
    MOTION_TOKEN_RE,
    format!(
        "{}|{}|{}|{}|{}",
        ci("bounce"),
        ci("elastic"),
        ci("wobble"),
        ci("jiggle"),
        ci("spring")
    )
);
re!(COMMA_WS_SPLIT_RE, format!("[,{WS_CHARS}]+"));
re!(
    CUBIC_BEZIER_RE,
    format!("cubic-bezier\\({WS}*([0-9.-]+){WS}*,{WS}*([0-9.-]+){WS}*,{WS}*([0-9.-]+){WS}*,{WS}*([0-9.-]+){WS}*\\)")
);
```

```rust
// crates/detect/src/regex_matchers.rs:2641-2678
Matcher {
    id: "bounce-easing",
    find_all: |l| all(&ANIMATE_BOUNCE_RE, l),
    test: |_, _| true,
    fmt: |_, _| "animate-bounce (Tailwind)".to_string(),
},
Matcher {
    id: "bounce-easing",
    find_all: |l| all(&ANIMATION_BOUNCE_RE, l),
    test: |_, _| true,
    fmt: |m, _| {
        let token = COMMA_WS_SPLIT_RE
            .split(m.g(1))
            .find(|part| MOTION_TOKEN_RE.is_match(part));
        match token {
            Some(t) => format!("animation: {t}"),
            None => format!("animation: {}", js::trim(m.g(1))),
        }
    },
},
Matcher {
    id: "bounce-easing",
    find_all: |l| all(&CUBIC_BEZIER_RE, l),
    test: |m, _| {
        let y1 = parse_float(m.g(2));
        let y2 = parse_float(m.g(4));
        y1 < -0.1 || y1 > 1.1 || y2 < -0.1 || y2 > 1.1
    },
    fmt: |m, _| {
        format!(
            "cubic-bezier({}, {}, {}, {})",
            m.g(1),
            m.g(2),
            m.g(3),
            m.g(4)
        )
    },
},
```

### Safe tags

```rust
// crates/foundation/src/constants.rs:4-42
/// JS `SAFE_TAGS`. Sets keep the JS insertion order as slices so anything
/// that iterates them matches.
pub const SAFE_TAGS: &[&str] = &[
    "blockquote",
    "nav",
    "a",
    "input",
    "textarea",
    "select",
    "pre",
    "code",
    "span",
    "th",
    "td",
    "tr",
    "li",
    "label",
    "button",
    "hr",
    "html",
    "head",
    "body",
    "script",
    "style",
    "link",
    "meta",
    "title",
    "br",
    "img",
    "svg",
    "path",
    "circle",
    "rect",
    "line",
    "polyline",
    "polygon",
    "g",
    "defs",
    "use",
];
```

### Core law

```rust
// crates/core/src/checks/rules.rs:2046-2101
re!(
    BOUNCE_NAME,
    format!(
        "{}|{}|{}|{}|{}",
        ci("bounce"),
        ci("elastic"),
        ci("wobble"),
        ci("jiggle"),
        ci("spring")
    )
);
re!(TW_ANIMATE_BOUNCE, format!(r"{B}animate-bounce{B}"));
pub(crate) static BEZIER_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"cubic-bezier\({WS}*([0-9.-]+){WS}*,{WS}*([0-9.-]+){WS}*,{WS}*([0-9.-]+){WS}*,{WS}*([0-9.-]+){WS}*\)"
    ))
    .expect("BEZIER_RE")
});

/// JS: checks.mjs#checkMotion
pub fn check_motion(opts: &MotionOpts) -> Vec<RuleHit> {
    if set_has(SAFE_TAGS, &opts.tag) {
        return Vec::new();
    }
    let mut findings = Vec::new();
    if let Some(name) = opts.animation_name.as_deref() {
        if !name.is_empty() && name != "none" && BOUNCE_NAME.is_match(name) {
            findings.push(RuleHit::new("bounce-easing", format!("animation: {name}")));
        }
    }
    if let Some(cls) = opts.class_list.as_deref() {
        if !cls.is_empty() && TW_ANIMATE_BOUNCE.is_match(cls) {
            findings.push(RuleHit::new(
                "bounce-easing",
                "animate-bounce (Tailwind)".to_string(),
            ));
        }
    }
    if let Some(tf) = opts.timing_functions.as_deref() {
        if !tf.is_empty() {
            for m in BEZIER_RE.captures_iter(tf) {
                let y1 = parse_float(&m[2]);
                let y2 = parse_float(&m[4]);
                if y1 < -0.1 || y1 > 1.1 || y2 < -0.1 || y2 > 1.1 {
                    findings.push(RuleHit::new(
                        "bounce-easing",
                        format!("cubic-bezier({}, {}, {}, {})", &m[1], &m[2], &m[3], &m[4]),
                    ));
                    break;
                }
            }
        }
    }
    findings
}
```

### Pulse exemption and static scan

```rust
// crates/core/src/checks/css_scan.rs:2863-2876
pub fn bounce_names_only_pulse(names: &str, only_pulses: impl Fn(&str) -> Option<bool>) -> bool {
    const BOUNCE_WORDS: [&str; 5] = ["bounce", "elastic", "wobble", "jiggle", "spring"];
    let mut any = false;
    for name in names.split(',').map(js::trim).filter(|n| {
        let lower = js::to_lower_case(n);
        BOUNCE_WORDS.iter().any(|w| lower.contains(w))
    }) {
        if only_pulses(name) != Some(true) {
            return false;
        }
        any = true;
    }
    any
}
```

```rust
// crates/core/src/checks/html_patterns.rs:835-892
    let mut offered = 0usize;
    for bm in BOUNCE_ANIM_RE.captures_iter(style_text) {
        if offered == PICK_MAX_CANDIDATES {
            break;
        }
        let list = &bm[1];
        let mut labels: Vec<String> = COMMA_WS_SPLIT_RE
            .split(list)
            .filter(|part| !part.is_empty() && BOUNCE_WORD_RE.is_match(part))
            .map(str::to_string)
            .collect();
        if labels.is_empty() {
            labels.push(js::trim(list).to_string());
        }
        let Some(label) = labels
            .into_iter()
            .find(|label| crate::checks::css_scan::css_keyframes_only_pulse(style_text, label) != Some(true))
        else {
            continue;
        };
        let finding = pf(
            "bounce-easing",
            format!("animation: {}", label),
            enclosing_css_selector(style_text, bm.get(0).unwrap().start()),
        );
        offered += 1;
        if stands(&finding) {
            findings.push(finding);
            break;
        }
    }

    let mut offered = 0usize;
    for bm in BEZIER_RE.captures_iter(style_text) {
        if offered == PICK_MAX_CANDIDATES {
            break;
        }
        let y1 = parse_float(&bm[2]);
        let y2 = parse_float(&bm[4]);
        if y1 < -0.1 || y1 > 1.1 || y2 < -0.1 || y2 > 1.1 {
            if bezier_is_unread_custom_property(style_text, bm.get(0).unwrap().start()) {
                continue;
            }
            let finding = pf(
                "bounce-easing",
                format!(
                    "cubic-bezier({}, {}, {}, {})",
                    &bm[1], &bm[2], &bm[3], &bm[4]
                ),
                enclosing_css_selector(style_text, bm.get(0).unwrap().start()),
            );
            offered += 1;
            if stands(&finding) {
                findings.push(finding);
                break;
            }
        }
    }
```

`css_keyframes_only_pulse` (`css_scan.rs:2820`) reads a name's keyframes and
answers whether they only pulse; the browser adapter
`check_element_motion_dom` (`element_checks.rs`) reads the computed
`animationName`, timing functions, and class list into `check_motion`, and
its findings pass `PaintGate::Box` (`painted.rs:352-353`).

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/browser/element_checks.rs`,
`crates/core/src/checks/html_patterns.rs`,
`crates/core/src/checks/css_scan.rs`, `crates/detect/src/regex_matchers.rs`.
