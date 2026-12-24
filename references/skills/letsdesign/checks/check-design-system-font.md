---
id: design-system-font
name: Font outside DESIGN.md
category: quality
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/design_system.rs
  adapters: crates/html/src/static_engine.rs, crates/core/src/browser/driver.rs, crates/detect/src/config.rs
  fixtures: null
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: design-system-font

## 1. The law

A font is used that is not declared in the DESIGN.md typography.
The check fails when the primary family of a declared stack is not in the
allowed font set.
Category: `quality`. Severity: `warning`.

Use the documented type system, or update DESIGN.md when the brand addition
is intentional.

The DESIGN.md format is in `../tokens/design-md.md`. The shared comparison
and status rules are in `../tokens/validation.md`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `fontFamily` | string | The declared or computed font stack. |
| `allowedFonts` | list of strings | The normalized primary family of each `typography.*.fontFamily` stack. |
| `hasFonts` | boolean | True when DESIGN.md declares at least one font family. |

## 3. Extraction

```mermaid
flowchart LR
  A[DESIGN.md and sidecar] --> B[allowed fonts] --> C[primary family of each stack] --> D[exact compare] --> E[pass or fail]
```

### 3.1 Live server

Read the source text and linked CSS. The engine is
`check_source_design_system` in `crates/detect/src/design_system.rs`. It
scans each line for `font-family` declarations (`FONT_DECL_RE`),
`fontFamily` object properties (`FONT_JS_RE`), and Google Fonts URLs
(`GOOGLE_FONT_RE` with the `family=` parameter). It passes the captured
stack to `check_font_stack`.

### 3.2 Live browser

Read the computed `fontFamily` from `getComputedStyle` on each element with
direct text. The engine is `check_browser_design_system` in
`crates/core/src/browser/driver.rs`. It also reads `link` elements that
point at `fonts.googleapis.com/css` in `check_browser_design_system_sources`.
The browser resolves `var(...)` to a real family, which the source scan
cannot.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The engine is
`collect_static_design_system_findings` in `crates/html/src/static_engine.rs`.
For each element with direct text, it reads the computed `fontFamily` from
the author cascade. Limits: no runtime font loading, no resolved custom
properties.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A font outside the system is the same shape
in SwiftUI `Font`, UIKit `UIFont`, Compose `MaterialTheme.typography`, and
React Native `StyleSheet`. Read the declared family and compare it to the
allowed set. A declared family is not a rendered face. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The allowed set is built in `normalize_design_system`. It reads each
`typography.*.fontFamily` stack, splits it on commas, normalizes each
family, and drops generic families. The primary font is the first family in
a literal stack that is not generic (`primary_font`). A stack that is empty,
contains `var(...)`, or is not literal has no primary font.

Normalization (`normalize_font_name`): trim, strip `!important`, strip edge
quotes, replace `+` with a space, collapse whitespace, lowercase.

The comparison is exact (`is_allowed_font`): the primary family must equal
one entry in `allowed_fonts`. There is no tolerance.

| Value | Rule |
|---|---|
| Empty family | always passes |
| Generic family (`serif`, `sans-serif`, `monospace`, `system-ui`, and the other platform faces in `GENERIC_FONTS`) | always passes |
| Stack with `var(...)` | always passes |
| Target with no declared fonts | always passes |
| Family outside the set | fail |

Status rules:

| Situation | Status |
|---|---|
| No DESIGN.md | `not-applicable` |
| DESIGN.md with no `typography.*.fontFamily` | `not-applicable` for this check |
| `var()` in a source scan | `unknown` for that value |
| Family outside the set | `fail` (warning) |
| Every sampled family allowed | `pass` |

A check with no allowlist is not a pass. It proves nothing.

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. When there is no DESIGN.md, or `hasFonts` is false, the check is
   `not-applicable` and reports nothing. A check with no allowlist proves
   nothing and must not report a pass.
2. Build `allowedFonts` from every `typography.*.fontFamily` string. Split
   each stack on commas outside parentheses. Normalize each family and drop
   every generic family.
3. Normalize a family name: trim; strip a trailing `!important`; strip one
   leading and one trailing quote; replace `+` with a space; collapse runs of
   whitespace to one space; lowercase.
4. Generic families are `serif`, `sans-serif`, `monospace`, `cursive`,
   `fantasy`, `inherit`, `initial`, `unset`, `revert`, `system-ui`,
   `ui-serif`, `ui-sans-serif`, `ui-monospace`, `ui-rounded`,
   `-apple-system`, `blinkmacsystemfont`, `segoe ui`.
5. For each `fontFamily` value under test, find the primary font: the first
   family in the split stack that is not generic. The primary is empty when
   the stack is empty, contains `var(`, or holds a non-literal marker
   (`$`, a backtick, `{`, `}`, a whitespace-surrounded `+`, or `||`).
6. Judge the primary font:
   - Empty primary, or a generic primary: pass.
   - Primary equals one entry in `allowedFonts` exactly (no tolerance): pass.
   - Otherwise: fail with a warning.

Status rules: `var()` in a source scan yields `unknown` for that value; the
browser resolves the variable and judges the resolved family. Tie-breaks:
each sampled stack is judged alone; the message shows the title-cased primary
family.

## 5. Result JSON

```json
{
  "check": "design-system-font",
  "surface": "server",
  "target": "src/theme.css",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "design-system-font",
      "severity": "warning",
      "message": "font-family: Inter is not declared in DESIGN.md typography",
      "selector": null,
      "file": "src/theme.css",
      "line": 12,
      "snippet": "font-family: \"Inter\", sans-serif;",
      "values": { "family": "inter", "allowed": ["public sans"] },
      "advisory": false
    }
  ],
  "inputs": { "family": "inter", "allowed": ["public sans"] },
  "evidence": { "file": "src/theme.css", "line": 12 },
  "notes": []
}
```

## 6. Examples

Should flag. The stack's primary family is not in DESIGN.md.

```css
body { font-family: "Inter", sans-serif; }
```

Should pass. The primary family is the declared body face.

```css
body { font-family: "Public Sans", system-ui, sans-serif; }
```

There is no fixture directory entry for this check.

Verified against: no antipattern fixture and no detect golden; the source tests in `crates/detect/src/design_system.rs` and `crates/wasm/tests/detect_exports.rs` cover the rule.

## 7. Source fidelity

The Rust law is `check_font_stack`, `primary_font`, `normalize_font_name`,
and `is_allowed_font` in `crates/detect/src/design_system.rs`. The static
adapter is `collect_static_design_system_findings` in
`crates/html/src/static_engine.rs`. The browser adapter is
`check_browser_design_system` and `check_browser_design_system_sources` in
`crates/core/src/browser/driver.rs`. The JavaScript original is
`design-system.mjs`. No `JS-PARITY` note exists. The code is embedded in
section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small script that parses the DESIGN.md frontmatter, builds
the allowed set, then reads each `font-family` and `fontFamily` from the
source with `cssparser`, and each computed `fontFamily` with `html5ever` or
`playwright`. The script cannot resolve `var(...)` in source; the browser
can.

Runnable fallback, source-scan surface:

```python
#!/usr/bin/env python3
"""design-system-font on a source file. Pure Python, no parser dependency.

It reads the DESIGN.md frontmatter for `fontFamily:` values and scans the
target for `font-family`, `fontFamily`, and Google Fonts URLs. It cannot
resolve `var(...)` and it does not run a browser, so it judges literal
stacks only.
Usage: python design_system_font.py DESIGN.md src/theme.css
"""
import json, re, sys

GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy",
           "inherit", "initial", "unset", "revert", "system-ui",
           "ui-serif", "ui-sans-serif", "ui-monospace", "ui-rounded",
           "-apple-system", "blinkmacsystemfont", "segoe ui"}


def normalize(name):
    t = name.strip()
    t = re.sub(r"\s*!important\s*$", "", t, flags=re.I)
    t = t.strip()
    t = re.sub(r"^[\"']|[\"']$", "", t)
    t = t.replace("+", " ")
    t = re.sub(r"\s+", " ", t)
    return t.lower()


def split_top_level(s, sep=","):
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append(s[start:i])
            start = i + 1
    parts.append(s[start:])
    return [p.strip() for p in parts if p.strip()]


def primary(stack):
    if not stack or "var(" in stack:
        return ""
    if re.search(r"[$`{}]|\s\+\s|\|\|", stack):
        return ""
    for f in split_top_level(stack):
        n = normalize(f)
        if n and n not in GENERIC:
            return n
    return ""


def load_allowed(design_path):
    try:
        text = open(design_path, encoding="utf-8").read()
    except OSError:
        return [], False
    m = re.search(r"^---\s*\n(.*?)\n---", text, re.S)
    fm = m.group(1) if m else text
    allowed = []
    for stack in re.findall(r"fontFamily\s*:\s*['\"]?([^'\n\"]+)['\"]?", fm):
        for f in split_top_level(stack):
            n = normalize(f)
            if n and n not in GENERIC and n not in allowed:
                allowed.append(n)
    return allowed, True


def scan(target, allowed):
    findings = []
    for i, line in enumerate(open(target, encoding="utf-8"), 1):
        if re.match(r"\s*(//|/\*|\*|<!--)", line):
            continue
        for stack in re.findall(r"font-family\s*:\s*([^;}\n]+)", line, re.I):
            p = primary(stack)
            if p and p not in allowed:
                findings.append((i, f"font-family: {stack.strip()}", p))
        for stack in re.findall(r"fontFamily\s*[:=]\s*[\"']([^\"']+)[\"']", line):
            p = primary(stack)
            if p and p not in allowed:
                findings.append((i, f"fontFamily: '{stack}'", p))
        for url in re.findall(r"fonts\.googleapis\.com/css2?\?[^\"')\s<>]*", line):
            for fam in re.findall(r"[?&]family=([^&]+)", url):
                p = primary(fam.split(":")[0].replace("+", " "))
                if p and p not in allowed:
                    findings.append((i, url, p))
    return findings


def run(design_path, target):
    allowed, has = load_allowed(design_path)
    if not has:
        print(json.dumps({"check": "design-system-font", "status": "not-applicable",
                          "findings": [], "notes": ["no DESIGN.md"]}, indent=2))
        return
    if not allowed:
        print(json.dumps({"check": "design-system-font", "status": "not-applicable",
                          "findings": [], "notes": ["no typography fonts"]}, indent=2))
        return
    out = []
    for line, snippet, family in scan(target, allowed):
        out.append({"check": "design-system-font", "severity": "warning",
                    "message": f"font-family: {family} is not declared in DESIGN.md typography",
                    "file": target, "line": line, "snippet": snippet,
                    "values": {"family": family, "allowed": allowed},
                    "advisory": False})
    print(json.dumps({"check": "design-system-font", "surface": "server",
                      "target": target, "status": "fail" if out else "pass",
                      "severity": "warning", "findings": out,
                      "inputs": {"allowed": allowed}, "evidence": {},
                      "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
```

## 9. Limits

- A `var(...)` stack is a blind spot in a source scan and passes there.
- The browser resolves `var(...)` and judges the resolved family.
- A generic family is never a violation.
- With no declared font family in DESIGN.md, the check has no allowlist and
  must not report a pass.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/foundation/src/constants.rs:180-198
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
```

```rust
// crates/detect/src/design_system.rs:147-154,616-620
re!(
    IMPORTANT_TAIL_RE,
    format!("{WS}*{}{WS}*$", ci("!important"))
);
re!(EDGE_QUOTE_RE, r#"^["']|["']$"#);
re!(WS_RUN_RE, format!("{WS}+"));
re!(VAR_RE, format!("{}\\(", ci("var")));

re!(NON_LITERAL_STACK_RE, format!("[$`{{}}]|{WS}\\+{WS}|\\|\\|"));

fn is_literal_font_stack(stack: &str) -> bool {
    !NON_LITERAL_STACK_RE.is_match(stack)
}
```

```rust
// crates/detect/src/design_system.rs:569-587,612-631,1545-1553,1845-1864
pub fn normalize_font_name(value: &str) -> String {
    let t = js::trim(value);
    let t = IMPORTANT_TAIL_RE.replace(t, "");
    let t = js::trim(&t);
    let t = EDGE_QUOTE_RE.replace_all(t, "");
    let t = t.replace('+', " ");
    let t = WS_RUN_RE.replace_all(&t, " ");
    js::to_lower_case(&t)
}

pub fn split_font_stack(stack: &str) -> Vec<String> {
    let t = IMPORTANT_TAIL_RE.replace(stack, "");
    split_top_level_args(&t)
        .into_iter()
        .map(|font| normalize_font_name(&font))
        .filter(|f| !f.is_empty())
        .collect()
}

fn is_generic_font(font: &str) -> bool {
    GENERIC_FONTS.contains(&font)
}

pub fn primary_font(stack: &str) -> String {
    if stack.is_empty() || VAR_RE.is_match(stack) || !is_literal_font_stack(stack) {
        return String::new();
    }
    split_font_stack(stack)
        .into_iter()
        .find(|f| !is_generic_font(f))
        .unwrap_or_default()
}

pub fn is_allowed_font(font: &str, ds: Option<&DesignSystem>) -> bool {
    if font.is_empty() || is_generic_font(font) {
        return true;
    }
    match ds {
        Some(ds) if ds.has_fonts => ds.allowed_fonts.iter().any(|f| f == font),
        _ => true,
    }
}

fn check_font_stack(
    stack: &str,
    file_path: &str,
    line: f64,
    ds: &DesignSystem,
    context: &str,
) -> Vec<Finding> {
    let primary = primary_font(stack);
    if primary.is_empty() || is_allowed_font(&primary, Some(ds)) {
        return vec![];
    }
    let display = title_case_ascii_words(&primary);
    vec![make_design_finding(
        "design-system-font",
        file_path,
        &format!("{context}: {display} is not declared in DESIGN.md typography"),
        line,
        &display,
    )]
}
```

```rust
// crates/detect/src/design_system.rs:589-610,856-873
fn split_declared_font_stack(stack: &str) -> Vec<String> {
    let t = IMPORTANT_TAIL_RE.replace(stack, "");
    let mut fonts = Vec::new();
    for part in split_top_level_args(&t) {
        let trimmed = js::trim(&part);
        let is_var = trimmed
            .get(..4)
            .is_some_and(|prefix| prefix.eq_ignore_ascii_case("var("));
        if is_var && trimmed.ends_with(')') {
            let args = split_top_level_args(&trimmed[4..trimmed.len() - 1]);
            if args.len() > 1 {
                fonts.extend(split_declared_font_stack(&args[1..].join(",")));
            }
            continue;
        }
        let font = normalize_font_name(trimmed);
        if !font.is_empty() {
            fonts.push(font);
        }
    }
    fonts
}

fn add_typography_fonts(out: &mut DesignSystem, typography: Option<&Value>) {
    let Some(Value::Object(typography)) = typography else {
        return;
    };
    for role in typography.values() {
        let Some(role) = role.as_object() else {
            continue;
        };
        let Some(Value::String(ff)) = role.get("fontFamily") else {
            continue;
        };
        for font in split_declared_font_stack(ff) {
            if !is_generic_font(&font) && !out.allowed_fonts.contains(&font) {
                out.allowed_fonts.push(font);
            }
        }
    }
}
```

```rust
// crates/detect/src/design_system.rs:107-125,146,1960-1996
re!(
    FONT_DECL_RE,
    format!("{}{WS}*:{WS}*([^;}}\n]+)", ci("font-family"))
);
re!(
    FONT_JS_RE,
    format!("fontFamily{WS}*[:=]{WS}*[\"'`]([^\"'`]+)[\"'`]")
);
re!(
    GOOGLE_FONT_RE,
    format!(
        "{}\\.{}\\.{}/{}2?\\?[^\"'{}){}<>]*",
        ci("fonts"),
        ci("googleapis"),
        ci("com"),
        ci("css"),
        impeccable_core::js::WS_CHARS,
        ""
    )
);
re!(GOOGLE_FAMILY_PARAM_RE, "[?&]family=([^&]+)");

// from check_source_design_system (one line per source line)
if ds.has_fonts {
    for m in FONT_DECL_RE.captures_iter(line) {
        findings.extend(check_font_stack(
            &m[1],
            file_path,
            line_num,
            ds,
            "font-family",
        ));
    }
    for m in FONT_JS_RE.captures_iter(line) {
        findings.extend(check_font_stack(
            &m[1],
            file_path,
            line_num,
            ds,
            "fontFamily",
        ));
    }
    for m in GOOGLE_FONT_RE.find_iter(line) {
        let url = m.as_str();
        for fm in GOOGLE_FAMILY_PARAM_RE.captures_iter(url) {
            let font = normalize_font_name(&decode_google_family(&fm[1]));
            if font.is_empty() || is_allowed_font(&font, Some(ds)) {
                continue;
            }
            let display = decode_google_family(&fm[1]);
            findings.push(make_design_finding(
                "design-system-font",
                file_path,
                &format!("Google Fonts: {display} is not declared in DESIGN.md typography"),
                line_num,
                &display,
            ));
        }
    }
}
```

```rust
// crates/html/src/static_engine.rs:225-241
if ds.has_fonts && has_direct_text(&el) {
    let font = primary_font(sv(style, "fontFamily"));
    if !font.is_empty() && !seen_fonts.contains(&font) && !is_allowed_font(&font, Some(ds))
    {
        seen_fonts.push(font.clone());
        findings.push(make_design_finding(
            "design-system-font",
            file_path,
            &format!(
                "{tag}{} uses {font}; not declared in DESIGN.md typography",
                sample_text(&el)
            ),
            0.0,
            &font,
        ));
    }
}
```

```rust
// crates/core/src/browser/driver.rs:413-428
if ds.has_fonts && browser_has_direct_text(dom, el) {
    let font = browser_primary_font(&dom.style(el, "fontFamily"));
    if !font.is_empty() && !ds.allowed_fonts.contains(&font) && !seen.fonts.contains(&font) {
        seen.fonts.push(font.clone());
        findings.push(ignore(
            "design-system-font",
            format!(
                "{}{} uses {}; not declared in DESIGN.md typography",
                tag,
                browser_sample_text(dom, el),
                font
            ),
            font,
        ));
    }
}
```

```rust
// crates/core/src/browser/driver.rs:533-567
pub fn check_browser_design_system_sources(
    dom: &dyn Dom,
    ds: Option<&DesignSystemConfig>,
    seen: &mut DesignSeen,
) -> Vec<BrowserFinding> {
    let Some(ds) = ds else { return Vec::new() };
    if !ds.has_fonts {
        return Vec::new();
    }
    let mut findings = Vec::new();
    for link in dom
        .query_all(None, "link[href*=\"fonts.googleapis.com/css\"]")
        .unwrap_or_default()
    {
        let href = dom.attr(link, "href").unwrap_or_default();
        for m in GOOGLE_FAMILY_RE.captures_iter(&href) {
            let display = decode_browser_google_family(&m[1]);
            let font = normalize_browser_font_name(&display);
            if font.is_empty() || ds.allowed_fonts.contains(&font) || seen.fonts.contains(&font) {
                continue;
            }
            seen.fonts.push(font);
            findings.push(BrowserFinding {
                type_: "design-system-font".to_string(),
                detail: format!(
                    "Google Fonts: {} is not declared in DESIGN.md typography",
                    display
                ),
                severity: None,
                ignore_value: Some(display),
            });
        }
    }
    findings
}
```

The browser helpers `browser_primary_font` and `normalize_browser_font_name`
are the browser-side twins of `primary_font` and `normalize_font_name`; they
split on commas outside quotes and skip the same `GENERIC_FONTS` set.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/design_system.rs`,
`crates/html/src/static_engine.rs`, `crates/core/src/browser/driver.rs`,
`crates/detect/src/config.rs`.
