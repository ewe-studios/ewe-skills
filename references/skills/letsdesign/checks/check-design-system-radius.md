---
id: design-system-radius
name: Radius outside DESIGN.md
category: quality
severity: advisory
engines: [regex, static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/design_system.rs
  adapters: crates/html/src/static_engine.rs, crates/core/src/browser/driver.rs, crates/detect/src/config.rs
  fixtures: null
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: design-system-radius

## 1. The law

A border radius value is outside the DESIGN.md rounded scale.
The check reports an advisory when a radius is not within tolerance of any
allowed radius.
Category: `quality`. Severity: `advisory`.

Use a documented radius token, or update the design system when the new
shape is intentional.

The DESIGN.md format is in `../tokens/design-md.md`. The shared comparison
and status rules are in `../tokens/validation.md`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `borderRadius` | string | The declared or computed `border-radius` value. |
| `allowedRadii` | list of numbers, px | Every `rounded.*` value and sidecar `roundedMeta` value, resolved to px. |
| `hasPillRadius` | boolean | True when the scale declares a pill radius. |
| `hasRadii` | boolean | True when DESIGN.md or the sidecar declares at least one radius. |

## 3. Extraction

```mermaid
flowchart LR
  A[DESIGN.md and sidecar] --> B[allowed radii in px] --> C[resolve each token] --> D[0.5 px tolerance] --> E[pass or advisory]
```

### 3.1 Live server

Read the source text and linked CSS. The engine is
`check_source_design_system` in `crates/detect/src/design_system.rs`. It
scans each line for `border-radius` declarations (`BORDER_RADIUS_RE`) and
`borderRadius` object properties (`BORDER_RADIUS_JS_RE`), and passes the
captured value to `check_radius_value`.

### 3.2 Live browser

Read the computed `borderRadius`. The engine is
`check_browser_design_system` in `crates/core/src/browser/driver.rs`. The
browser resolves `var(...)` to a computed radius, which the source scan
cannot.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. The engine is
`collect_static_design_system_findings` in `crates/html/src/static_engine.rs`.
It reads the computed `borderRadius` from the author cascade. Limits: no
resolved custom properties.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A radius outside the scale is the same shape
in SwiftUI `.cornerRadius`, Compose `Modifier.clip(RoundedCornerShape)`, and
Flutter `BorderRadius`. Read the declared radius and compare it to the scale.
A declared radius is not a rendered corner. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The allowed set is built in `normalize_design_system` from every value in
the frontmatter `rounded` object and the sidecar `roundedMeta` entries
(canonical, value, values, and aliases). Each is resolved to px with
`resolve_length_px`, called with 16 as the font size: `px` stays as the
value, and `rem`, `em`, a unitless value, and `%` all resolve against 16 —
`rem` and `em` as `value * 16`, a unitless value as `value * 16`, and `%`
as `(value / 100) * 16`.

A radius token is split by whitespace and `/`, and a `var(...)` token yields
its fallback (`extract_radius_tokens`). A function like `calc()` is dropped
whole.

| Value | Tolerance | Constant |
|---|---|---|
| Radius | at most 0.5 px absolute difference from an allowed radius | `RADIUS_TOLERANCE_PX` |
| Pill | at or above 99 px passes when the scale declares a pill | 99.0 |

These values always pass: an empty value, `0`, `none`, `initial`, `inherit`,
a value that contains `var(...)` or `%`, and a value at or below 0.5 px.

Status rules:

| Situation | Status |
|---|---|
| No DESIGN.md | `not-applicable` |
| DESIGN.md with no radii | `not-applicable` for this check |
| `var()` in a source scan | `pass` for that value |
| Radius outside the scale | `advisory` |
| Every sampled radius allowed | `pass` |

```rust
const RADIUS_TOLERANCE_PX: f64 = 0.5;
if ds.has_pill_radius && px >= 99.0 { return true; }
```

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. When there is no DESIGN.md, or `hasRadii` is false, the check is
   `not-applicable`. A check with no allowlist proves nothing.
2. Build `allowedRadii` from every value in the frontmatter `rounded` object
   and the sidecar `roundedMeta` entries (the `canonical`, `value`,
   `values`, and `aliases` keys), each resolved to px with the length
   resolver: `px` stays as the value, and `rem`, `em`, a unitless value, and
   `%` all resolve against 16 — `rem` and `em` as `value * 16`, a unitless
   value as `value * 16`, and `%` as `(value / 100) * 16`. Drop a token that
   is empty, contains `var(`, or contains `%`. `hasPillRadius` is true when a
   frontmatter `rounded` key matches `full`, `pill`, `round`, or
   `rounded-full` with a `.` prefix allowed (`PILL_NAME_RE`); when a sidecar
   `roundedMeta` dictionary name matches the same words exactly
   (`PILL_EXACT_RE`), so the `.` prefix does not apply to sidecar names; or
   when the sidecar entry's role matches `full`, `pill`, or `round`
   (`PILL_ROLE_RE`).
3. Split the `borderRadius` value into tokens: cut on whitespace and `/`
   outside parentheses. A `var(...)` token yields its fallback (the part
   after the first comma). A part that contains `(` or `)` (a function such
   as `calc()`) is dropped whole.
4. Judge each token with `is_allowed_radius_raw`:
   - Always pass: empty, `0`, `none`, `initial`, `inherit`, a value
     containing `var(` or `%`, a value the resolver cannot read, and a value
     at or below `RADIUS_TOLERANCE_PX` = 0.5 px.
   - Pill: a value at or above 99 px passes when `hasPillRadius` is true.
   - Otherwise compare against every allowed radius: pass when the absolute
     difference is at or below 0.5 px; else advisory.

Status rules: a `var()` value in a source scan passes (a blind spot); the
browser resolves the computed radius. Tie-breaks: each token is judged alone;
a function value is never judged.

## 5. Result JSON

```json
{
  "check": "design-system-radius",
  "surface": "server",
  "target": "src/theme.css",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "design-system-radius",
      "severity": "advisory",
      "message": "border-radius 18px is outside the DESIGN.md rounded scale",
      "selector": null,
      "file": "src/theme.css",
      "line": 20,
      "snippet": "border-radius: 18px;",
      "values": { "radiusPx": 18, "allowedPx": [4, 8] },
      "advisory": true
    }
  ],
  "inputs": { "radiusPx": 18, "allowedPx": [4, 8] },
  "evidence": { "file": "src/theme.css", "line": 20 },
  "notes": []
}
```

## 6. Examples

Should flag. A radius off the scale of 4 and 8 px.

```css
.card { border-radius: 18px; }
```

Should pass. A documented radius.

```css
.card { border-radius: 8px; }
```

There is no fixture directory entry for this check.

Verified against: no antipattern fixture and no detect golden; the source tests in `crates/detect/src/design_system.rs` cover the rule.

## 7. Source fidelity

The Rust law is `is_allowed_radius_raw`, `extract_radius_tokens`, and
`check_radius_value` in `crates/detect/src/design_system.rs`. The static
adapter is `collect_static_design_system_findings` in
`crates/html/src/static_engine.rs`. The browser adapter is
`check_browser_design_system` in `crates/core/src/browser/driver.rs`. The
JavaScript original is `design-system.mjs`. No `JS-PARITY` note exists.
The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small script that parses the rounded scale, resolves each
value to px, then reads each `border-radius` with `cssparser`, resolves it to
px, and compares the absolute difference against 0.5. The script cannot
resolve `var(...)` in source; the browser can.

Runnable fallback, source-scan surface:

```python
#!/usr/bin/env python3
"""design-system-radius on a source file. Pure Python.

It reads the frontmatter `rounded` object and the sidecar `DESIGN.json`
`extensions.roundedMeta`, then scans the target for `border-radius` and
`borderRadius`. It cannot resolve `var(...)` and it does not run a browser.
Usage: python design_system_radius.py DESIGN.md DESIGN.json src/theme.css
"""
import json, re, sys

TOL = 0.5


def resolve_px(value):
    v = value.strip().lower()
    if not v or v in ("normal", "auto", "inherit"):
        return None
    m = re.match(r"^([0-9.]+)\s*(px|rem|em|%)?$", v)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2)
    if unit == "px":
        return num
    if unit == "rem":
        return num * 16.0
    if unit == "em":
        return num * 16.0
    if unit == "%":
        return (num / 100.0) * 16.0
    return num * 16.0


def split_top_level(s, sep):
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif sep(ch) and depth == 0:
            parts.append(s[start:i])
            start = i + 1
    parts.append(s[start:])
    return [p.strip() for p in parts if p.strip()]


def extract_tokens(value):
    value = re.sub(r"\s*!important\s*$", "", value, flags=re.I)
    out = []
    for part in split_top_level(value, lambda c: c.isspace() or c == "/"):
        if part.lower().startswith("var(") and part.endswith(")"):
            if "," in part[4:-1]:
                out.extend(extract_tokens(part[4:-1].split(",", 1)[1]))
        elif part and "(" not in part and ")" not in part:
            out.append(part)
    return out


def load_allowed(design_path, sidecar_path):
    try:
        text = open(design_path, encoding="utf-8").read()
    except OSError:
        return [], False, False
    m = re.search(r"^---\s*\n(.*?)\n---", text, re.S)
    fm = m.group(1) if m else text
    allowed, pill = [], False
    # Only the top-level `rounded:` object, not the whole frontmatter: other
    # px or rem keys (spacing, typography sizes) are not radii.
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^rounded\s*:", line):
            for child in lines[i + 1:]:
                stripped = child.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                if not child[:1].isspace():
                    break
                entry = re.match(r"^([^:#]+)\s*:\s*(.*)$", stripped)
                if not entry:
                    continue
                key = entry.group(1).strip().strip("'\"")
                val = re.sub(r"\s+#.*$", "", entry.group(2)).strip().strip("'\"")
                if "var(" in val or "%" in val:
                    continue
                px = resolve_px(val)
                if px is not None:
                    allowed.append(px)
                if re.search(r"(^|\.)(full|pill|round|rounded-full)$", key):
                    pill = True
            break
    try:
        side = json.load(open(sidecar_path, encoding="utf-8"))
    except (OSError, ValueError):
        side = {}
    for name, meta in (side.get("extensions", {}).get("roundedMeta") or {}).items():
        vals = []
        if isinstance(meta, (str, int, float)):
            vals.append(str(meta))
        elif isinstance(meta, dict):
            for k in ("canonical", "value"):
                if isinstance(meta.get(k), (str, int, float)):
                    vals.append(str(meta[k]))
            for k in ("values", "aliases"):
                for v in (meta.get(k) or []):
                    if isinstance(v, (str, int, float)):
                        vals.append(str(v))
            role = str(meta.get("role") or "").lower()
            if re.match(r"^(full|pill|round)$", role):
                pill = True
        for v in vals:
            px = resolve_px(v)
            if px is not None:
                allowed.append(px)
        # Sidecar dictionary names match exactly (PILL_EXACT_RE): the `.`
        # prefix does not apply here.
        if re.match(r"^(full|pill|round|rounded-full)$", name):
            pill = True
    return allowed, pill, True


def run(design_path, sidecar_path, target):
    allowed, pill, has = load_allowed(design_path, sidecar_path)
    if not has:
        print(json.dumps({"check": "design-system-radius", "status": "not-applicable",
                          "findings": []}, indent=2))
        return
    if not allowed:
        print(json.dumps({"check": "design-system-radius", "status": "not-applicable",
                          "findings": [], "notes": ["no radii"]}, indent=2))
        return
    out = []
    for i, line in enumerate(open(target, encoding="utf-8"), 1):
        if re.match(r"\s*(//|/\*|\*|<!--)", line):
            continue
        for value in re.findall(r"border-radius\s*:\s*([^;}\n]+)", line, re.I):
            for token in extract_tokens(value):
                low = token.lower()
                if low in ("", "0", "none", "initial", "inherit") or \
                        "var(" in low or "%" in low:
                    continue
                px = resolve_px(token)
                if px is None or px <= TOL:
                    continue
                if pill and px >= 99.0:
                    continue
                if any(abs(a - px) <= TOL for a in allowed):
                    continue
                out.append({"check": "design-system-radius", "severity": "advisory",
                            "message": f"border-radius {token} is outside the DESIGN.md rounded scale",
                            "file": target, "line": i, "snippet": line.strip(),
                            "values": {"radiusPx": px}, "advisory": True})
        for value in re.findall(r"borderRadius\s*[:=]\s*[\"']([^\"']+)[\"']", line):
            for token in extract_tokens(value):
                low = token.lower()
                if low in ("", "0", "none", "initial", "inherit") or \
                        "var(" in low or "%" in low:
                    continue
                px = resolve_px(token)
                if px is None or px <= TOL:
                    continue
                if pill and px >= 99.0:
                    continue
                if any(abs(a - px) <= TOL for a in allowed):
                    continue
                out.append({"check": "design-system-radius", "severity": "advisory",
                            "message": f"borderRadius {token} is outside the DESIGN.md rounded scale",
                            "file": target, "line": i, "snippet": line.strip(),
                            "values": {"radiusPx": px}, "advisory": True})
    print(json.dumps({"check": "design-system-radius", "surface": "server",
                      "target": target, "status": "advisory" if out else "pass",
                      "severity": "advisory", "findings": out,
                      "inputs": {}, "evidence": {}, "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
```

## 9. Limits

- A `var(...)` or `%` value is a blind spot in a source scan and passes
  there.
- A radius at or below 0.5 px is effectively square and passes.
- A pill radius at or above 99 px passes when the scale declares a pill.
- A function value is dropped whole and never judged.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/detect/src/design_system.rs:33,127-133
const RADIUS_TOLERANCE_PX: f64 = 0.5;

re!(
    BORDER_RADIUS_RE,
    format!("{}{WS}*:{WS}*([^;}}\n]+)", ci("border-radius"))
);
re!(
    BORDER_RADIUS_JS_RE,
    format!("borderRadius{WS}*[:=]{WS}*[\"'`]([^\"'`]+)[\"'`]")
);
```

```rust
// crates/foundation/src/css/measures.rs:368-390
pub fn resolve_length_px(value: Option<&str>, font_size_px: f64) -> Option<f64> {
    let value = value?;
    if value.is_empty() || value == "normal" || value == "auto" || value == "inherit" {
        return None;
    }
    let num = parse_float(value);
    if num.is_nan() {
        return None;
    }
    if value.ends_with("px") {
        return Some(num);
    }
    if value.ends_with("rem") {
        return Some(num * 16.0);
    }
    if value.ends_with("em") {
        return Some(num * font_size_px);
    }
    if value.ends_with('%') {
        return Some((num / 100.0) * font_size_px);
    }
    Some(num * font_size_px)
}
```

```rust
// crates/detect/src/design_system.rs:929-966,1869-1885
fn split_top_level(s: &str, is_sep: impl Fn(char) -> bool) -> Vec<String> {
    let mut args = Vec::new();
    let mut depth = 0i32;
    let mut current = String::new();
    let mut quote = None;
    let mut escaped = false;
    for ch in s.chars() {
        if escaped {
            current.push(ch);
            escaped = false;
            continue;
        }
        if quote.is_some() && ch == '\\' {
            current.push(ch);
            escaped = true;
            continue;
        }
        if quote == Some(ch) {
            quote = None;
        } else if quote.is_none() && (ch == '\'' || ch == '"') {
            quote = Some(ch);
        } else if quote.is_none() && ch == '(' {
            depth += 1;
        } else if quote.is_none() && ch == ')' {
            depth -= 1;
        }
        if is_sep(ch) && depth == 0 && quote.is_none() {
            args.push(js::trim(&current).to_string());
            current.clear();
            continue;
        }
        current.push(ch);
    }
    if !js::trim(&current).is_empty() {
        args.push(js::trim(&current).to_string());
    }
    args
}

pub fn extract_radius_tokens(value: &str) -> Vec<String> {
    let mut tokens = Vec::new();
    let value = IMPORTANT_TAIL_RE.replace(value, "");
    for part in split_top_level(&value, |ch| js::is_js_whitespace(ch) || ch == '/') {
        let is_var = part
            .get(..4)
            .is_some_and(|prefix| prefix.eq_ignore_ascii_case("var("));
        if is_var && part.ends_with(')') {
            if let Some((_, fallback)) = part[4..part.len() - 1].split_once(',') {
                tokens.extend(extract_radius_tokens(fallback));
            }
        } else if !part.is_empty() && !part.contains(['(', ')']) {
            tokens.push(part);
        }
    }
    tokens
}
```

```rust
// crates/detect/src/design_system.rs:1598-1621,1887-1908
pub fn is_allowed_radius_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| d.has_radii) else {
        return true;
    };
    let text = js::to_lower_case(js::trim(raw));
    if text.is_empty() || text == "0" || text == "none" || text == "initial" || text == "inherit" {
        return true;
    }
    if text.contains("var(") || text.contains('%') {
        return true;
    }
    let Some(px) = resolve_length_px(Some(&text), 16.0) else {
        return true;
    };
    if !px.is_finite() || px <= RADIUS_TOLERANCE_PX {
        return true;
    }
    if ds.has_pill_radius && px >= 99.0 {
        return true;
    }
    ds.allowed_radii
        .iter()
        .any(|entry| (entry.px - px).abs() <= RADIUS_TOLERANCE_PX)
}

fn check_radius_value(
    value: &str,
    file_path: &str,
    line: f64,
    ds: &DesignSystem,
    context: &str,
) -> Vec<Finding> {
    let mut findings = Vec::new();
    for token in extract_radius_tokens(value) {
        if is_allowed_radius_raw(&token, Some(ds)) {
            continue;
        }
        findings.push(make_design_finding(
            "design-system-radius",
            file_path,
            &format!("{context}: {token} is outside the DESIGN.md rounded scale"),
            line,
            &token,
        ));
    }
    findings
}
```

```rust
// crates/detect/src/design_system.rs:999-1038,1040-1077
re!(PILL_NAME_RE, "(^|\\.)(full|pill|round|rounded-full)$");
re!(PILL_EXACT_RE, "^(full|pill|round|rounded-full)$");
re!(
    PILL_ROLE_RE,
    format!("^({}|{}|{})$", ci("full"), ci("pill"), ci("round"))
);

fn add_rounded_scale(out: &mut DesignSystem, rounded: Option<&Value>) {
    let Some(Value::Object(rounded)) = rounded else {
        return;
    };
    for (raw_name, value) in rounded {
        let name = js::to_lower_case(unquote_yaml_key(raw_name));
        add_rounded_token(out, &name, value);
    }
}

fn add_rounded_token(out: &mut DesignSystem, name: &str, value: &Value) {
    if !is_string_or_number(value) {
        return;
    }
    let raw = js::trim(&js_string(value)).to_string();
    if raw.is_empty() || VAR_RE.is_match(&raw) || raw.contains('%') {
        return;
    }
    let Some(px) = resolve_length_px(Some(&raw), 16.0) else {
        return;
    };
    if !px.is_finite() {
        return;
    }
    out.allowed_radii.push(AllowedRadius {
        name: name.to_string(),
        value: raw,
        px,
    });
    if PILL_NAME_RE.is_match(name) {
        out.has_pill_radius = true;
    }
}

fn add_sidecar_radii(out: &mut DesignSystem, sidecar: Option<&Value>) {
    let Some(rounded_meta) = sidecar
        .and_then(|s| s.get("extensions"))
        .and_then(|e| e.get("roundedMeta"))
        .and_then(|c| c.as_object())
    else {
        return;
    };
    for (raw_name, meta) in rounded_meta {
        let name = js::to_lower_case(unquote_yaml_key(raw_name));
        if is_string_or_number(meta) {
            add_rounded_token(out, &format!("sidecar.{name}"), meta);
            continue;
        }
        let Some(meta) = meta.as_object() else {
            continue;
        };
        for key in ["canonical", "value"] {
            if let Some(v) = meta.get(key) {
                if is_string_or_number(v) {
                    add_rounded_token(out, &format!("sidecar.{name}.{key}"), v);
                }
            }
        }
        for key in ["values", "aliases"] {
            let Some(Value::Array(list)) = meta.get(key) else {
                continue;
            };
            for (index, value) in list.iter().enumerate() {
                add_rounded_token(out, &format!("sidecar.{name}.{key}[{index}]"), value);
            }
        }
        let role = value_to_string_nullish(meta.get("role"));
        if PILL_EXACT_RE.is_match(&name) || PILL_ROLE_RE.is_match(&role) {
            out.has_pill_radius = true;
        }
    }
}
```

```rust
// crates/detect/src/design_system.rs:2020-2039
if ds.has_radii {
    for m in BORDER_RADIUS_RE.captures_iter(line) {
        findings.extend(check_radius_value(
            &m[1],
            file_path,
            line_num,
            ds,
            "border-radius",
        ));
    }
    for m in BORDER_RADIUS_JS_RE.captures_iter(line) {
        findings.extend(check_radius_value(
            &m[1],
            file_path,
            line_num,
            ds,
            "borderRadius",
        ));
    }
}
```

```rust
// crates/html/src/static_engine.rs:286-310
if ds.has_radii {
    let raw_radius = js::trim(sv(style, "borderRadius"));
    if raw_radius.is_empty() {
        continue;
    }
    for token in extract_radius_tokens(raw_radius) {
        if is_allowed_radius_raw(&token, Some(ds)) {
            continue;
        }
        if seen_radii.contains(&token) {
            continue;
        }
        seen_radii.push(token.clone());
        findings.push(make_design_finding(
            "design-system-radius",
            file_path,
            &format!(
                "border-radius {token} on {tag}{} is outside the DESIGN.md rounded scale",
                sample_text(&el)
            ),
            0.0,
            &token,
        ));
    }
}
```

```rust
// crates/core/src/browser/driver.rs:474-494
if ds.has_radii {
    for token in browser_radius_tokens(&dom.style(el, "borderRadius")) {
        if is_browser_design_radius_allowed(&token, Some(ds)) {
            continue;
        }
        if seen.radii.contains(&token) {
            continue;
        }
        seen.radii.push(token.clone());
        findings.push(ignore(
            "design-system-radius",
            format!(
                "border-radius {} on {}{} is outside the DESIGN.md rounded scale",
                token,
                tag,
                browser_sample_text(dom, el)
            ),
            token,
        ));
    }
}
```

The browser helper `browser_radius_tokens` replaces `/` with a space and
splits on whitespace; `is_browser_design_radius_allowed` is the browser twin
of `is_allowed_radius_raw` with the same 0.5 px tolerance and 99 px pill
floor.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/design_system.rs`,
`crates/html/src/static_engine.rs`, `crates/core/src/browser/driver.rs`,
`crates/detect/src/config.rs`.
