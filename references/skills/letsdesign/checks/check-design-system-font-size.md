---
id: design-system-font-size
name: Font size outside DESIGN.md
category: quality
severity: advisory
engines: [regex]
surfaces: [server]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/design_system.rs
  adapters: crates/detect/src/config.rs
  fixtures: null
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: design-system-font-size

## 1. The law

A literal font size is off the type ramp documented in the DESIGN.md
typography.
The check reports an advisory when a literal pixel or rem size is not within
tolerance of any allowed size step.
Category: `quality`. Severity: `advisory`.

Use a documented size step, or update the design system when the new step is
intentional.

The DESIGN.md format is in `../tokens/design-md.md`. The shared comparison
and status rules are in `../tokens/validation.md`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `fontSize` | string | A literal `font-size`, `fontSize`, or Tailwind `text-[...]` value. |
| `allowedFontSizes` | list of numbers, px | Every literal `typography.*.fontSize` and `typography.scale` step, resolved to px. |
| `hasFontSizes` | boolean | True when at least one size step is not fluid. |

## 3. Extraction

```mermaid
flowchart LR
  A[DESIGN.md typography] --> B[allowed size ramp in px] --> C[resolve each literal] --> D[0.5 px tolerance] --> E[pass or advisory]
```

### 3.1 Live server

This is the only surface. Read the source text and linked CSS. The engine is
`check_source_design_system` in `crates/detect/src/design_system.rs`. It
scans each line for `font-size` declarations (`FONT_SIZE_DECL_RE`),
`fontSize` object properties (`FONT_SIZE_JS_RE`), and Tailwind `text-[...]`
classes (`TAILWIND_FONT_SIZE_RE`), and passes the captured value to
`check_font_size_value`.

### 3.2 Live browser

The check does not apply. The source notes font-size design-system checks
are source-scan-only. A computed font size after layout is not the authored
ramp step. Return `not-applicable`.

### 3.3 HTML or SVG file

The check does not apply. The static engine does not run the font-size check.
Return `not-applicable`.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue. A size off the type ramp is the same shape in
SwiftUI `Font.size`, UIKit `UIFont.pointSize`, Compose `TextStyle.fontSize`,
and Android Views `TextView.setTextSize`. Read the declared size and compare
it to the ramp. A declared size is not a rendered size. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The allowed set is built in `normalize_design_system` from
`typography.*.fontSize` and the `typography.scale` values. A literal size
matches `FONT_SIZE_LITERAL_RE`, a plain number with `px` or `rem`. Each is
resolved to px with `resolve_length_px`, which reads `rem` as
`value * 16` at the root.

| Value | Tolerance | Constant |
|---|---|---|
| Font size | at most 0.5 px absolute difference from an allowed step | `FONT_SIZE_TOLERANCE_PX` |

A fluid `clamp()` value is checked at its two endpoints
(`off_ramp_clamp_endpoints`). A map, variable, or non-literal value is not
judged. The check runs only when at least one non-fluid size exists
(`has_font_sizes`). If every size is fluid, the check has no ramp and proves
nothing.

Status rules:

| Situation | Status |
|---|---|
| No DESIGN.md | `not-applicable` |
| DESIGN.md with no sizes, or only fluid sizes | `not-applicable` for this check |
| `var()` in a source scan | `unknown` for that value |
| Size off the ramp | `advisory` |
| Every sampled size allowed | `pass` |

```rust
const FONT_SIZE_TOLERANCE_PX: f64 = 0.5;
re!(IMPORTANT_TAIL_RE, format!("{WS}*{}{WS}*$", ci("!important"))); // case-insensitive
re!(IMPORTANT_TAIL_CS_RE, format!("{WS}*!important{WS}*$"));       // case-sensitive
```

`IMPORTANT_TAIL_CS_RE` is the case-sensitive twin: it matches only the exact
lowercase tail `!important` with any surrounding whitespace, anchored to the
end. `is_allowed_font_size_raw` lowercases the value first, so the
case-sensitive form still strips every spelling. `IMPORTANT_TAIL_RE` (built
with `ci("!important")`) is used where the value is not pre-lowercased, in
`off_ramp_clamp_endpoints` and the ignore value in `check_font_size_value`.

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10. This check is source-scan only.

1. When there is no DESIGN.md, or `hasFontSizes` is false (no non-fluid size
   step), the check is `not-applicable`. A ramp of only fluid sizes proves
   nothing.
2. Build `allowedFontSizes` from `typography.*.fontSize` and the values of
   the `typography.scale` object (scale is a map: keys name the step, values
   are the size to author with). A literal size matches `-?[0-9.]+(px|rem)`.
   A `clamp()` value adds its first and third arguments as fluid endpoints
   (`fluid = true`). `hasFontSizes` is true when at least one step is not
   fluid.
3. Resolve each literal to px: `rem` resolves as `value * 16` at the root.
4. Judge a `fontSize` value under test:
   - Strip a trailing `!important` with `IMPORTANT_TAIL_CS_RE` (lowercase
     only; the value is lowercased first).
   - When the value is a `clamp(a, b, c)`: read the three arguments. Judge
     the two endpoints `a` and `c` with step 5. The value is allowed when
     neither endpoint is off-ramp.
   - Otherwise judge the whole value with step 5.
5. Judge one size step:
   - Not a literal (`-?[0-9.]+(px|rem)`), unparseable, or at or below 0 px:
     unjudgeable, pass.
   - The absolute difference from any allowed step is at or below
     `FONT_SIZE_TOLERANCE_PX` = 0.5 px: on-ramp, pass.
   - Otherwise: off-ramp, advisory.

Status rules: `var()` in a source scan yields `unknown`; a map, variable, or
non-literal value is not judged. Tie-breaks: each captured value is judged
alone; a fluid value reports its off-ramp endpoints, plural when both are
off-ramp.

## 5. Result JSON

```json
{
  "check": "design-system-font-size",
  "surface": "server",
  "target": "src/theme.css",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "design-system-font-size",
      "severity": "advisory",
      "message": "font-size: 19px is off the DESIGN.md type ramp",
      "selector": null,
      "file": "src/theme.css",
      "line": 15,
      "snippet": "font-size: 19px;",
      "values": { "sizePx": 19, "rampPx": [16, 32] },
      "advisory": true
    }
  ],
  "inputs": { "sizePx": 19, "rampPx": [16, 32] },
  "evidence": { "file": "src/theme.css", "line": 15 },
  "notes": []
}
```

## 6. Examples

Should flag. A size between the 16 px and 32 px steps.

```css
.lead { font-size: 19px; }
```

Should pass. A documented step.

```css
.lead { font-size: 16px; }
```

There is no fixture directory entry for this check.

Verified against: no antipattern fixture and no detect golden; the source tests in `crates/detect/src/design_system.rs` cover the rule.

## 7. Source fidelity

The Rust law is `is_allowed_font_size_raw`, `font_size_step_status`,
`off_ramp_clamp_endpoints`, and `check_font_size_value` in
`crates/detect/src/design_system.rs`. The value-level ignore is in
`crates/detect/src/config.rs`. The JavaScript original is
`design-system.mjs`. No `JS-PARITY` note exists. The code is embedded in
section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, write a small script that parses the type ramp, resolves each step to
px, then reads each literal `font-size`, `fontSize`, and `text-[...]` with
`cssparser`, resolves it to px, and compares the absolute difference against
0.5. The script cannot resolve `var(...)` or a map.

Runnable fallback, source-scan surface:

```python
#!/usr/bin/env python3
"""design-system-font-size on a source file. Pure Python.

It reads the frontmatter typography (fontSize and scale), then scans the
target for `font-size`, `fontSize`, and Tailwind `text-[...]` classes. It
cannot resolve `var(...)` or a map, and it never runs in the browser.
Usage: python design_system_font_size.py DESIGN.md src/theme.css
"""
import json, re, sys

TOL = 0.5
LITERAL = re.compile(r"^-?[0-9.]+(?:px|rem)$")


def resolve_px(value):
    v = value.strip().lower()
    m = re.match(r"^([0-9.]+)\s*(px|rem|em)?$", v)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2)
    if unit == "px":
        return num
    if unit == "rem":
        return num * 16.0
    return num * 16.0


def add_step(ramp, raw, fluid):
    text = raw.strip().lower()
    if not LITERAL.match(text):
        return
    px = resolve_px(text)
    if px is None or px <= 0.0:
        return
    ramp.append((px, fluid))


def parse_yaml(text):
    """The mapping subset of the DESIGN.md frontmatter, as nested dicts."""
    root = {}
    stack = [(-1, root)]
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        m = re.match(r"^([^:#]+)\s*:\s*(.*)$", stripped)
        if not m:
            continue
        key = m.group(1).strip().strip("'\"")
        val = m.group(2).strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if val == "":
            child = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            val = re.sub(r"\s+#.*$", "", val).strip().strip("'\"")
            if val.startswith("[") and val.endswith("]"):
                parent[key] = [s.strip().strip("'\"")
                               for s in val[1:-1].split(",") if s.strip()]
            else:
                parent[key] = val
    return root


def add_font_size(ramp, raw):
    text = raw.strip()
    m = re.match(r"^clamp\s*\(([^)]*)\)", text, re.I)
    if m:
        args = [a.strip() for a in m.group(1).split(",")]
        if len(args) == 3:
            add_step(ramp, args[0], True)
            add_step(ramp, args[2], True)
        return
    add_step(ramp, text, False)


def load_ramp(design_path):
    try:
        text = open(design_path, encoding="utf-8").read()
    except OSError:
        return [], False
    m = re.search(r"^---\s*\n(.*?)\n---", text, re.S)
    fm = m.group(1) if m else text
    data = parse_yaml(fm)
    typo = data.get("typography")
    if not isinstance(typo, dict):
        return [], True
    ramp = []
    # `typography.scale` is an object: keys name the step, values are the
    # size to author with.
    scale = typo.get("scale")
    if isinstance(scale, dict):
        for value in scale.values():
            if isinstance(value, (str, int, float)):
                add_step(ramp, str(value), False)
    for name, role in typo.items():
        if name == "scale" or not isinstance(role, dict):
            continue
        raw = role.get("fontSize")
        if raw is None:
            continue
        add_font_size(ramp, str(raw))
    return ramp, True


def step_status(value, ramp):
    text = value.strip().lower()
    if not LITERAL.match(text):
        return "unjudgeable"
    px = resolve_px(text)
    if px is None or px <= 0.0:
        return "unjudgeable"
    if any(abs(step_px - px) <= TOL for step_px, fluid in ramp):
        return "on-ramp"
    return "off-ramp"


def allowed(value, ramp):
    text = value.strip()
    text = re.sub(r"\s*!important\s*$", "", text, flags=re.I).strip()
    m = re.match(r"^clamp\s*\(([^)]*)\)", text, re.I)
    if m:
        args = [a.strip() for a in m.group(1).split(",")]
        if len(args) != 3:
            return True, []
        off = [a for a in (args[0], args[2]) if step_status(a, ramp) == "off-ramp"]
        return len(off) == 0, off
    return step_status(text, ramp) != "off-ramp", []


def run(design_path, target):
    ramp, has = load_ramp(design_path)
    if not has:
        print(json.dumps({"check": "design-system-font-size", "status": "not-applicable",
                          "findings": []}, indent=2))
        return
    if not any(not fluid for _, fluid in ramp):
        print(json.dumps({"check": "design-system-font-size", "status": "not-applicable",
                          "findings": [], "notes": ["only fluid sizes"]}, indent=2))
        return
    out = []
    patterns = [(re.compile(r"font-size\s*:\s*([^;}\n]+)", re.I), "font-size"),
                (re.compile(r"fontSize\s*[:=]\s*[\"']([^\"']+)[\"']"), "fontSize"),
                (re.compile(r"(?<!\w)text-\[(-?[0-9.]+(?:px|rem))\]"), "text-[…] class")]
    for i, line in enumerate(open(target, encoding="utf-8"), 1):
        if re.match(r"\s*(//|/\*|\*|<!--)", line):
            continue
        for pat, kind in patterns:
            for value in pat.findall(line):
                ok, off = allowed(value, ramp)
                if ok:
                    continue
                if off:
                    plural = "s" if len(off) > 1 else ""
                    msg = (f"{kind}: {value} has fluid endpoint{plural} "
                           f"{' and '.join(off)} off the DESIGN.md type ramp")
                else:
                    msg = f"{kind}: {value} is off the DESIGN.md type ramp"
                out.append({"check": "design-system-font-size", "severity": "advisory",
                            "message": msg, "file": target, "line": i,
                            "snippet": line.strip(),
                            "values": {"sizePx": resolve_px(value.strip())},
                            "advisory": True})
    print(json.dumps({"check": "design-system-font-size", "surface": "server",
                      "target": target, "status": "advisory" if out else "pass",
                      "severity": "advisory", "findings": out,
                      "inputs": {}, "evidence": {}, "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
```

## 9. Limits

- This is a source-scan-only check. It never runs in the browser.
- A map, variable, or non-literal value is not judged.
- A fluid `clamp()` value is judged at its two endpoints only.
- With only fluid sizes declared, the check has no ramp and proves nothing.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/detect/src/design_system.rs:34,93-96,135-145,900-903
const FONT_SIZE_TOLERANCE_PX: f64 = 0.5;

re!(
    FONT_SIZE_LITERAL_RE,
    format!("^-?[{D}.]+(?:px|rem)$", D = "0-9")
);
re!(
    FONT_SIZE_DECL_RE,
    format!("{}{WS}*:{WS}*([^;}}\n]+)", ci("font-size"))
);
re!(
    FONT_SIZE_JS_RE,
    format!("fontSize{WS}*[:=]{WS}*[\"'`]([^\"'`]+)[\"'`]")
);
re!(
    TAILWIND_FONT_SIZE_RE,
    format!("(?-u:\\b)text-\\[(-?[0-9.]+(?:px|rem))\\]")
);
re!(
    CLAMP_RE,
    format!("^{}\\({WS}*({ANY}+){WS}*\\)$", ci("clamp"))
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
// crates/detect/src/design_system.rs:882-922,972-997
fn add_font_size_step(out: &mut DesignSystem, raw: &str, fluid: bool) {
    let text = js::to_lower_case(js::trim(raw));
    if !FONT_SIZE_LITERAL_RE.is_match(&text) {
        return;
    }
    let Some(px) = resolve_length_px(Some(&text), 16.0) else {
        return;
    };
    if !px.is_finite() || px <= 0.0 {
        return;
    }
    out.allowed_font_sizes.push(AllowedFontSize {
        value: text,
        px,
        fluid,
    });
}

fn parse_clamp_args(raw: &str) -> Option<Vec<String>> {
    let m = CLAMP_RE.captures(js::trim(raw))?;
    let args = split_top_level_args(&m[1]);
    if args.len() == 3 {
        Some(args)
    } else {
        None
    }
}

fn add_clamp_endpoints(out: &mut DesignSystem, raw: &str) -> bool {
    let Some(args) = parse_clamp_args(raw) else {
        return false;
    };
    add_font_size_step(out, &args[0], true);
    add_font_size_step(out, &args[2], true);
    true
}

fn add_typography_sizes(out: &mut DesignSystem, typography: Option<&Value>) {
    let Some(Value::Object(typography)) = typography else {
        return;
    };
    if let Some(Value::Object(scale)) = typography.get("scale") {
        for value in scale.values() {
            if !is_string_or_number(value) {
                continue;
            }
            add_font_size_step(out, &js_string(value), false);
        }
    }
    for (name, role) in typography {
        if name == "scale" {
            continue;
        }
        let Some(role) = role.as_object() else {
            continue;
        };
        let raw = js::to_lower_case(js::trim(&value_to_string_nullish(role.get("fontSize"))));
        if add_clamp_endpoints(out, &raw) {
            continue;
        }
        add_font_size_step(out, &raw, false);
    }
}
```

```rust
// crates/detect/src/design_system.rs:1623-1677,1910-1943
#[derive(Debug, Clone, Copy, PartialEq)]
enum StepStatus {
    Unjudgeable,
    OnRamp,
    OffRamp,
}

fn font_size_step_status(raw: &str, ds: &DesignSystem) -> StepStatus {
    let text = js::to_lower_case(js::trim(raw));
    if !FONT_SIZE_LITERAL_RE.is_match(&text) {
        return StepStatus::Unjudgeable;
    }
    let Some(px) = resolve_length_px(Some(&text), 16.0) else {
        return StepStatus::Unjudgeable;
    };
    if !px.is_finite() || px <= 0.0 {
        return StepStatus::Unjudgeable;
    }
    if ds
        .allowed_font_sizes
        .iter()
        .any(|entry| (entry.px - px).abs() <= FONT_SIZE_TOLERANCE_PX)
    {
        StepStatus::OnRamp
    } else {
        StepStatus::OffRamp
    }
}

pub fn off_ramp_clamp_endpoints(raw: &str, ds: Option<&DesignSystem>) -> Option<Vec<String>> {
    let ds = ds.filter(|d| d.has_font_sizes)?;
    let cleaned = IMPORTANT_TAIL_RE.replace(js::trim(raw), "");
    let args = parse_clamp_args(&cleaned)?;
    Some(
        [args[0].clone(), args[2].clone()]
            .into_iter()
            .filter(|endpoint| font_size_step_status(endpoint, ds) == StepStatus::OffRamp)
            .collect(),
    )
}

pub fn is_allowed_font_size_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| d.has_font_sizes) else {
        return true;
    };
    let text = js::to_lower_case(js::trim(raw));
    let text = IMPORTANT_TAIL_CS_RE.replace(&text, "");
    if let Some(off) = off_ramp_clamp_endpoints(&text, Some(ds)) {
        return off.is_empty();
    }
    font_size_step_status(&text, ds) != StepStatus::OffRamp
}

fn check_font_size_value(
    value: &str,
    file_path: &str,
    line: f64,
    ds: &DesignSystem,
    context: &str,
) -> Vec<Finding> {
    let token = js::trim(value).to_string();
    if is_allowed_font_size_raw(&token, Some(ds)) {
        return vec![];
    }
    let off = off_ramp_clamp_endpoints(&token, Some(ds)).unwrap_or_default();
    if !off.is_empty() {
        let plural = if off.len() > 1 { "s" } else { "" };
        return vec![make_design_finding(
            "design-system-font-size",
            file_path,
            &format!(
                "{context}: {token} has fluid endpoint{plural} {} off the DESIGN.md type ramp",
                off.join(" and ")
            ),
            line,
            &off[0],
        )];
    }
    let ignore_value = js::trim(&IMPORTANT_TAIL_RE.replace(&token, "")).to_string();
    vec![make_design_finding(
        "design-system-font-size",
        file_path,
        &format!("{context}: {token} is off the DESIGN.md type ramp"),
        line,
        &ignore_value,
    )]
}
```

```rust
// crates/detect/src/design_system.rs:2040-2064
if ds.has_font_sizes {
    for m in FONT_SIZE_DECL_RE.captures_iter(line) {
        findings.extend(check_font_size_value(
            &m[1],
            file_path,
            line_num,
            ds,
            "font-size",
        ));
    }
    for m in FONT_SIZE_JS_RE.captures_iter(line) {
        findings.extend(check_font_size_value(
            &m[1], file_path, line_num, ds, "fontSize",
        ));
    }
    for m in TAILWIND_FONT_SIZE_RE.captures_iter(line) {
        findings.extend(check_font_size_value(
            &m[1],
            file_path,
            line_num,
            ds,
            "text-[…] class",
        ));
    }
}
```

This check is source-scan only: no static engine branch and no browser branch
run it.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/design_system.rs`,
`crates/detect/src/config.rs`.
