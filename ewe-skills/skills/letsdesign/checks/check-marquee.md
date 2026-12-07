---
id: marquee
name: Auto-scrolling marquee
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/css_scan.rs
  adapters: crates/core/src/browser/driver.rs, crates/html/src/engine.rs
  fixtures: tests/fixtures/antipatterns/marquee-ornament.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Auto-scrolling marquee

## 1. The law

Content that crawls sideways forever is an auto-scrolling marquee. The check
flags a `<marquee>` element and any infinite horizontal loop: a `@keyframes`
block that translates the element at least 20 percent of its width on the X
axis, applied through an `animation` with `infinite`, or through
`animation-name` with `animation-iteration-count: infinite`. Category: slop.
Severity: warning. This matters because the motion demands attention it has
not earned and hides half the content at any moment. The source says to
reserve motion for content that changes and to let readers move at their own
pace.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| markup | string | The HyperText Markup Language (HTML) text, for the `<marquee>` tag and the selector matches. |
| style text | string | The Cascading Style Sheets (CSS) text, for the keyframes and the rules. |
| keyframe names | list of strings | Names whose keyframes translate at least 20 percent on X. |
| `animation` / `animation-name` | string | The animation names applied to a selector. |
| `animation-iteration-count` | string | Must read `infinite`. |
| selector matches | list of elements | What a selector resolves to, for the browser content test. |

The browser adds one input the static engines cannot supply: what the loop
moves.

## 3. Extraction

### 3.1 Live server

Read the HTTP body and the linked CSS. `scan_css_text_for_marquee` in
`crates/core/src/checks/css_scan.rs` does two things. First, it matches
`MARQUEE_TAG_RE` (a `<marquee` tag start) and reports the snippet
`<marquee> element`. Second, it collects the marquee keyframes with
`collect_marquee_keyframes` and then, for each rule block, reports every
selector whose infinite animation names include a marquee keyframe. Parse the
CSS with `cssparser` if you reimplement it.

### 3.2 Live browser

The browser runs the same CSS-text scan, plus a content test.
`marquee_page_form_stands` in `crates/core/src/browser/driver.rs` drops a
loop that moves nothing a visitor reads or looks at. `marquee_carries_content`
asks whether the matched element holds text, an image, a video, a canvas, a
frame, a Scalable Vector Graphics (SVG) logo with content, a `url()`
background, or generated content. A wave drawn as one SVG path and a
highlight sweeping across a pill carry nothing. A loop on a pseudo-element
moves that pseudo-element, not its host: a contentless `.x::before { content:
"" }` sheen carries nothing, while a pseudo-element that generates ticker
words is a marquee.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Build the author cascade with `cssparser`
and `selectors`. `check_html_patterns` in
`crates/core/src/checks/html_patterns.rs` calls
`scan_css_text_for_marquee(style_text, Some(html))`. Limit: the static engine
cannot see what a selector resolves to, so it reports every loop, including
ornaments the browser would drop.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue, but Impeccable has no native detector.

- Jetpack Compose: a `Modifier` or `animateFloatAsState` that scrolls a row
  forever, or a third-party marquee composable.
- SwiftUI: a `TimelineView` or a repeating animation that slides a view.
- Flutter: a `SingleChildScrollView` driven by a repeating
  `AnimationController`.

A source read can name a repeating horizontal scroll. It cannot prove the
rendered loop. Point to `../guidance/mobile-extraction.md` for the shared
method.

## 4. Evaluation

`collect_marquee_keyframes` in `crates/foundation/src/css/scan.rs`:

1. For each `@keyframes` block, collect the `translateX` percentages (the
   first percentage inside a `translate`, `translateX`, or `translate3d`
   call, including inside `calc()`).
2. Skip a block whose only transform percentage sits beside a `scale()` or an
   `opacity:` declaration.
3. The travel is the difference between the largest and smallest percentage,
   or the absolute value of a single percentage.
4. Keep the name when the travel is at least 20.0 percent.

`infinite_animation_names` reads the names from the `animation` shorthand
when a layer contains `infinite`, and from `animation-name` when
`animation-iteration-count` reads `infinite`.

- Pass: no `<marquee>` element and no selector runs an infinite marquee
  keyframe (or, in the browser, every such loop carries nothing).
- Fail: a `<marquee>` element, or a selector runs an infinite marquee
  keyframe that carries content. Severity: warning.

### Portable algorithm

Use the input names from section 2.

1. Scan `markup` for a `<marquee` tag start. If present, fail with the
   snippet `<marquee> element` and selector `marquee`.
2. From the style text, collect every `@keyframes` block. For each block,
   read the translate-X percentages: the first percentage inside a
   `translate`, `translateX`, or `translate3d` call, including inside
   `calc()`.
3. Skip a block whose only transform percentage sits beside a `scale()` or
   an `opacity:` declaration.
4. Compute the travel: with more than one percentage, the largest minus the
   smallest; with one, its absolute value.
5. Keep the keyframe name when the travel is 20.0 percent or more. Keep
   names in first-seen order, each name once.
6. Read each rule block. From `animation`, keep the names in layers that
   contain the word `infinite`. From `animation-name`, keep the names when
   `animation-iteration-count` contains `infinite`.
7. Fail for every selector whose infinite animation names include a kept
   marquee keyframe. Tie-break: deduplicate by the selector-and-name pair.
8. Browser only: drop a loop that carries nothing a visitor reads or looks
   at. A loop carries content when the matched element holds text, an image,
   a video, a canvas, a frame, an SVG logo with content, a `url()`
   background, or generated content.

## 5. Result JSON

```json
{
  "check": "marquee",
  "surface": "browser",
  "target": "src/Ticker.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "marquee",
      "severity": "warning",
      "message": "Content crawls sideways forever.",
      "selector": ".flag-words",
      "file": "src/Ticker.tsx",
      "line": 12,
      "snippet": ".flag-words: infinite horizontal loop animation \"fixture-crawl\"",
      "values": { "animation": "fixture-crawl", "travelPct": 50 },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. Fixture: `tests/fixtures/antipatterns/marquee-ornament.html`.
The static engine reports 6 findings; the browser keeps 3: the words strip,
the logos strip, and the pseudo-element ticker, and drops the wave, the
sweep, and the contentless sheen.

```css
.flag-words { animation: fixture-crawl 20s linear infinite; }
@keyframes fixture-crawl { from { transform: translateX(0); } to { transform: translateX(-50%); } }
```

```css
.flag-ticker::before { content: "Sale \2022  New arrivals \2022 "; animation: fixture-flow 20s linear infinite; }
```

Should pass, in the browser: an ornament in motion.

```css
/* A wave drawn as one SVG path. */
.pass-wave { animation: fixture-wave 12s linear infinite; }
@keyframes fixture-wave { 0% { transform: translate(0); } 100% { transform: translate(-50%); } }
```

```css
/* A contentless sheen on a pseudo-element. */
.pass-sheen::before { content: ""; animation: fixture-flow 4s linear infinite; }
```

Verified against: fixture `tests/fixtures/antipatterns/marquee-ornament.html`; golden `tests/oracle/golden/detect-fixture-json-marquee-ornament-html.json` (six findings). The browser test in `crates/browser/tests/text_forms.rs` keeps three.

## 7. Source fidelity

Rust logic: `scan_css_text_for_marquee` in
`crates/core/src/checks/css_scan.rs`. Helpers: `collect_marquee_keyframes`
and `infinite_animation_names` in `crates/foundation/src/css/scan.rs`. Regex
engine: `analyze_marquee` in `crates/detect/src/regex_matchers.rs`. Browser
content test: `marquee_page_form_stands` in
`crates/core/src/browser/driver.rs`. Static HTML call site:
`crates/html/src/engine.rs` through `check_html_patterns`. The source says the
Rust and JavaScript (JS) implementations must stay faithful. `brace_body` in
`crates/foundation/src/css/scan.rs` marks a `JS-PARITY` difference: for an
unterminated keyframes block, the code drops one UTF-16 unit, and a lone
astral final character is dropped whole. The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file (regex and static HTML engines)
or the browser engine on a live page. When there is no runner, run this
Python script on an HTML or CSS file. It applies the portable algorithm and
prints the `CheckResult`. It uses the standard library `re` only. A script
without a browser cannot run the content test and reports every loop,
including ornaments.

```python
#!/usr/bin/env python3
"""marquee fallback: find <marquee> tags and infinite horizontal loops,
print the CheckResult."""
import json
import re
import sys

KEYFRAMES = re.compile(r"@(?:-webkit-)?keyframes\s+([A-Za-z0-9_-]+)\s*\{")
BLOCK = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
TRANSLATE_X = re.compile(r"translate(?:[xX]|3[dD])?\(\s*(?:calc\(\s*)?(-?[0-9.]+)%")
SCALE_OR_OPACITY = re.compile(r"\bscale\(|\bopacity\s*:")
INFINITE = re.compile(r"\binfinite\b", re.I)
IDENT = re.compile(r"^[a-zA-Z_-][A-Za-z0-9_-]*$")
KEYWORDS = {"infinite", "linear", "ease", "ease-in", "ease-out", "ease-in-out",
            "step-start", "step-end", "normal", "none", "alternate", "forwards", "backwards", "both"}

def brace_body(text, open_brace):
    depth, i = 0, open_brace
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace + 1:i]
        i += 1
    return text[open_brace + 1:]

def collect_marquee_keyframes(text):
    names = []
    for m in KEYFRAMES.finditer(text):
        body = brace_body(text, m.end() - 1)
        pcts = [float(x.group(1)) for x in TRANSLATE_X.finditer(body)]
        if not pcts:
            continue
        if len(pcts) == 1 and SCALE_OR_OPACITY.search(body):
            continue
        travel = (max(pcts) - min(pcts)) if len(pcts) > 1 else abs(pcts[0])
        if travel >= 20.0 and m.group(1) not in names:
            names.append(m.group(1))
    return names

def split_commas(v):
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

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    if re.search(r"<marquee\b", text, re.I):
        findings.append({"selector": "marquee", "snippet": "<marquee> element"})
    names = collect_marquee_keyframes(text)
    seen = set()
    for m in BLOCK.finditer(text):
        selector, decls = m.group(1).strip(), m.group(2)
        if selector.startswith("@"):
            continue
        anims = []
        am = re.search(r"animation\s*:\s*([^;]+)", decls, re.I)
        if am:
            for layer in split_commas(am.group(1)):
                if INFINITE.search(layer):
                    for t in layer.split():
                        if IDENT.match(t) and t.lower() not in KEYWORDS:
                            anims.append(t)
        nm = re.search(r"animation-name\s*:\s*([^;]+)", decls, re.I)
        cm = re.search(r"animation-iteration-count\s*:\s*([^;]+)", decls, re.I)
        if nm and cm and INFINITE.search(cm.group(1)):
            anims += [t.strip() for t in nm.group(1).split(",")
                      if t.strip() and t.strip().lower() != "none"]
        for name in anims:
            if name not in names:
                continue
            key = "%s %s" % (selector, name)
            if key in seen:
                continue
            seen.add(key)
            findings.append({"selector": selector, "animation": name,
                             "snippet": "%s — infinite horizontal loop animation \"%s\"" % (selector, name)})
    result = {
        "check": "marquee", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "marquee", "severity": "warning",
                      "message": "Content crawls sideways forever.", "selector": f.get("selector"),
                      "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k not in ("snippet", "selector")},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["Nested rule blocks and vendor-prefixed declarations are simplified; the browser content test is not run."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script needs only `re`. A script without a browser cannot run the
content test and must say it reports every loop, including ornaments.

## 9. Limits

- The static engine reports ornaments in motion that the browser drops.
- A keyframe whose travel lives in a `var()` or an unreadable `calc()` does
  not read.
- A gap-compensated loop such as `translateX(calc(-100% - 32px))` reads only
  the first percentage as its travel.
- The check reads declared travel, not measured motion.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`CSS_RULE_BLOCK_RE`, `parse_css_decl_block`, `split_commas_outside_parens`,
`split_ws`, `KEYFRAMES_RE`, `scan_brace_block`, and `brace_body` are CSS-text
helpers; `ANIMATION_VALUE_KEYWORDS` is the list of animation value words.

The text/regex matcher:

```rust
// crates/core/src/checks/css_scan.rs:2878-2923
re!(MARQUEE_TAG_RE, format!(r"<{}{B}", ci("marquee")));

/// JS: checks.mjs#scanCssTextForMarquee. `markup` defaults to `content`.
pub fn scan_css_text_for_marquee(content: &str, markup: Option<&str>) -> Vec<PatternFinding> {
    let markup = markup.unwrap_or(content);
    let mut findings = Vec::new();
    if MARQUEE_TAG_RE.is_match(markup) {
        findings.push(PatternFinding {
            id: "marquee".to_string(),
            snippet: "<marquee> element".to_string(),
            selector: Some("marquee".to_string()),
            index: None,
            severity: None,
        });
    }
    let marquee_keyframes = collect_marquee_keyframes(content);
    if marquee_keyframes.is_empty() {
        return findings;
    }
    let mut seen: Vec<String> = Vec::new();
    for m in CSS_RULE_BLOCK_RE.captures_iter(content) {
        let selector = js::trim(&m[1]);
        let decls = parse_css_decl_block(&m[2]);
        for name in infinite_animation_names(&decls) {
            if !marquee_keyframes.contains(&name) {
                continue;
            }
            let key = format!("{} {}", selector, name);
            if seen.contains(&key) {
                continue;
            }
            seen.push(key);
            findings.push(PatternFinding {
                id: "marquee".to_string(),
                snippet: format!(
                    "{} — infinite horizontal loop animation \"{}\"",
                    selector, name
                ),
                selector: Some(selector.to_string()),
                index: None,
                severity: None,
            });
        }
    }
    findings
}
```

The keyframe collector:

```rust
// crates/foundation/src/css/scan.rs:340-395
    TRANSLATE_X_PCT_RE,
    format!(
        r"{B}{translate}(?:[xX]|3[dD])?\({WS}*(?:{calc}\({WS}*)?(-?[0-9.]+)%",
        translate = ci("translate"),
        calc = ci("calc")
    )
);

re!(
    SCALE_OR_OPACITY_RE,
    format!(
        r"{B}{scale}\(|{B}{opacity}{WS}*:",
        scale = ci("scale"),
        opacity = ci("opacity")
    )
);

/// JS: checks.mjs#collectMarqueeKeyframes (a Set, in insertion order)
pub fn collect_marquee_keyframes(content: &str) -> Vec<String> {
    let mut names: Vec<String> = Vec::new();
    let mut pos = 0usize;
    while let Some(m) = KEYFRAMES_RE.captures_at(content, pos) {
        let after = m.get(0).unwrap().end();
        let (i, closed) = scan_brace_block(content, after);
        let body = brace_body(content, after, i, closed);
        pos = i;
        let pct: Vec<f64> = TRANSLATE_X_PCT_RE
            .captures_iter(body)
            .map(|xm| parse_float(&xm[1]))
            .collect();
        if pct.is_empty() {
            continue;
        }
        if pct.len() == 1 && SCALE_OR_OPACITY_RE.is_match(body) {
            continue;
        }
        let travel_pct = if pct.len() > 1 {
            let mut mx = f64::NEG_INFINITY;
            let mut mn = f64::INFINITY;
            for &p in &pct {
                mx = math_max(mx, p);
                mn = math_min(mn, p);
            }
            mx - mn
        } else {
            pct[0].abs()
        };
        if travel_pct >= 20.0 {
            let name = m[1].to_string();
            if !names.contains(&name) {
                names.push(name);
            }
        }
    }
    names
}
```

The infinite-animation name reader:

```rust
// crates/foundation/src/css/scan.rs:760-800
    "initial",
    "unset",
];

re!(INFINITE_RE, format!(r"{B}{}{B}", ci("infinite")));

re!(IDENT_RE, r"^[a-zA-Z_-][A-Za-z0-9_-]*$".to_string());

/// JS: checks.mjs#infiniteAnimationNames
pub fn infinite_animation_names(decls: &DeclMap) -> Vec<String> {
    let mut out = Vec::new();
    if let Some(shorthand) = decls.get("animation").filter(|s| !s.is_empty()) {
        for layer in split_commas_outside_parens(shorthand) {
            if !INFINITE_RE.is_match(layer) {
                continue;
            }
            let name = split_ws(layer).into_iter().find(|t| {
                IDENT_RE.is_match(t)
                    && !ANIMATION_VALUE_KEYWORDS.contains(&js::to_lower_case(t).as_str())
            });
            if let Some(n) = name {
                out.push(n.to_string());
            }
        }
    }
    if let Some(name_decl) = decls.get("animation-name").filter(|s| !s.is_empty()) {
        let count = decls
            .get("animation-iteration-count")
            .map(|s| s.as_str())
            .unwrap_or("");
        if INFINITE_RE.is_match(count) {
            for raw in name_decl.split(',') {
                let t = js::trim(raw);
                if !t.is_empty() && js::to_lower_case(t) != "none" {
                    out.push(t.to_string());
                }
            }
        }
    }
    out
}
```

The browser content test lives in `crates/core/src/browser/page_checks.rs`
(`MARQUEE_IDENT_RE`, `MARQUEE_ANIM_RE`, and the `names_marquee` /
`is_marqueeish` closures). It drops a loop that moves nothing a visitor reads
or looks at; it is DOM traversal plus two regexes, not extra rule logic.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/css_scan.rs`,
`crates/foundation/src/css/scan.rs`, `crates/detect/src/regex_matchers.rs`,
`crates/core/src/browser/driver.rs`, `crates/core/src/checks/html_patterns.rs`.
