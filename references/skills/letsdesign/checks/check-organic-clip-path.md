---
id: organic-clip-path
name: Organic contour drawn as clip-path
category: quality
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/css_scan.rs
  adapters: crates/core/src/browser/driver.rs
  fixtures: tests/fixtures/antipatterns/organic-clip-path.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: organic-clip-path

## 1. The law

A `clip-path` `polygon()` with many arbitrary vertices, or a curved
`clip-path` `path()`, is CSS that approximates a torn edge, a blob, or a
silhouette. It reads as the cheap version of the effect. The check reports a
polygon with at least 10 off-grid points that is not rectilinear and not a
zigzag, or a path with at least 3 curve commands that is not a rounded
rectangle. Category: `quality`. Severity: `warning`.

Geometric clips such as cut corners, diagonals, and hexagons are fine. The
organic contour belongs in real material or a cut-out raster.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `clipPath` | string | The `clip-path` value. |
| `kind` | string | `polygon` or `path`. |
| `body` | string | The text between the parentheses. |
| `vertices` | number | The comma-separated polygon points. |
| `curve commands` | number | The curve commands in a path body. |

## 3. Extraction

```mermaid
flowchart LR
  A[server or html or browser] --> B[clip-path polygon or path body] --> C[vertex count, off-grid, curve, and shape gates] --> D[pass or fail]
```

### 3.1 Live server

Read the HTTP body and the linked CSS. The scan is
`scan_css_text_for_organic_clip_path` in `crates/core/src/checks/css_scan.rs`.
It runs on the CSS text, so a server read can prove the check. A server read
cannot prove the rendered element, but the finding names the declaration.

### 3.2 Live browser

Read `clipPath` from `getComputedStyle`. The browser does not recompute the
law; it reuses the stylesheet finding and anchors it to the first painted
element whose computed clip carries the declaration, through
`page_form_anchor` and `ORGANIC_VERTICES_RE` in
`crates/core/src/browser/driver.rs`.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper` and read the author cascade with
`cssparser` and `selectors`. The scan reads inline `style` blocks and `style`
attributes. Limits: no layout, no media evaluation. The polygon shape
classifiers read the coordinate text only.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a partial native analogue. SwiftUI `ClipShape` and Compose
`Modifier.clip` can clip a view to a custom shape with many points. A source
read can count the points. A declared shape is not a rendered contour. See
`../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `organic_polygon_vertices` and the path branch of
`scan_css_text_for_organic_clip_path`.

| Gate | Condition | Constant |
|---|---|---|
| Polygon points | at least 10 comma-separated points | `ORGANIC_POLYGON_MIN_VERTICES` = 10 |
| Off grid | every coordinate off a 25 percent grid on average, one per point | 25 percent |
| Not rectilinear | not every edge horizontal or vertical | exclusion |
| Not zigzag | not two to four axis values stepping evenly | exclusion |
| Path curves | at least 3 curve commands, not a rounded rectangle | 3 |

The short law from the source:

```rust
if points.len() < ORGANIC_POLYGON_MIN_VERTICES { return None; }
```

Pass: no polygon or path meets the gates. Fail: one does. There is no
advisory condition. `circle()`, `inset()`, and `ellipse()` never match.

### Portable algorithm

Run this over the CSS text, once per `clip-path` declaration. Use the input
names from section 2.

1. Read `clipPath`. If the function is not `polygon` or `path`, pass.
   `circle()`, `inset()`, and `ellipse()` always pass.
2. `polygon()`: split `body` on commas at the top level, that is, at
   parenthesis depth zero. Drop empty parts. Call the parts `points`. A
   leading `nonzero` or `evenodd` fill rule stays one point, as the source
   has always counted it.
3. If `points` has fewer than 10 parts, pass.
4. Off-grid gate. For every signed number in `body`, compute
   `distance = abs(value - round(value / 25) * 25)`. Count the number as
   off-grid when `distance > 0.5`. If the off-grid count is less than the
   point count, pass.
5. Rectilinear exclusion. Pair each point into two coordinates, ignoring a
   leading fill rule. Normalize a zero in any unit to `0`. If a point does
   not read as exactly two coordinates, the shape is not rectilinear, so go
   to step 6. If every vertex shares its first coordinate or its second
   coordinate with the next vertex (the last with the first), the shape is
   a notched rectangle and passes.
6. Zigzag exclusion. Read each coordinate as a number and a unit; a
   `calc()` or a variable is not a plain number, so the shape is not a
   zigzag and goes to step 7. All values on one axis must share one unit.
   Collect the distinct values per axis, treating two values as equal when
   they are within 0.01. The shape passes when one axis has 2 to 4 distinct
   values, the other axis steps evenly (the first step is above 0 and every
   following step is within 0.5 of it), and the vertices swing like teeth
   along the stepping axis: each swing is the same size within 0.5, each
   swing is the opposite way from the last, and there are at least 3 swings.
7. A polygon that survives both exclusions fails. Report
   `values.kind = "polygon"` and `values.vertices = points count`.
8. `path()`: count the curve commands `C`, `S`, `Q`, `T`, `A`, upper or
   lower case, in `body`. If there are fewer than 3, pass. Decide whether
   the path draws a rounded rectangle; when it does, pass. Otherwise fail
   with `values.kind = "path"` and `values.curveSegments = curve count`.
   The rounded-rectangle test, from `path_is_rounded_rectangle`:
   a. Read the path data. Drop a leading fill rule (`nonzero` or
      `evenodd`) that stands as a keyword before the first comma. Tokenize
      the data: a letter is a command, a number is an argument.
   b. Walk the commands in drawing order. `M` sets the current point and
      the start of the subpath, and the pairs after a moveto are implicit
      `L` commands. `L`, `H`, and `V` are straight segments. `Z` closes
      with a straight segment back to the start. `C`, `S`, `Q`, `T`, and
      `A` are curve segments. A straight segment of zero length still ends
      a run of curves.
   c. Sample 16 points along each curve (its ends excluded) and keep every
      straight-segment end. The box is spanned by all of those points, so a
      curve that bulges outside the straight sides moves the box off them.
   d. Take the straight segments. Require at least 4 of them. Each one must
      run along an edge of the box: both ends near the top edge
      (`y == min y`), the right edge (`x == max x`), the bottom edge
      (`y == max y`), or the left edge (`x == min x`), within a tolerance
      of 0.01 times the larger of the box width and height, with a floor of
      1.0. All four edges must be reached.
   e. Read each run of curves between two straight segments. A run turns a
      corner when it starts on one edge and ends on an adjacent edge: a top
      or bottom edge to a left or right edge. If a run starts and ends on
      edges of the same pair (a wave along one edge), the path is not a
      rounded rectangle.
   f. A path the reader cannot follow (an unknown command, a bad number, or
      arguments that do not pair) is not a rounded rectangle.
9. Tie-break: a declaration that repeats with the same snippet and the same
   selector reports once.

## 5. Result JSON

```json
{
  "check": "organic-clip-path",
  "surface": "browser",
  "target": "https://example.com",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "organic-clip-path",
      "severity": "warning",
      "message": "A clip-path polygon with 18 vertices approximates an organic contour.",
      "selector": ".hero",
      "file": "styles.css",
      "line": 12,
      "snippet": "clip-path: polygon(0% 20%, 6% 12%, ...);",
      "values": { "kind": "polygon", "vertices": 18 },
      "advisory": false
    }
  ],
  "inputs": { "kind": "polygon", "vertices": 18 },
  "evidence": { "file": "styles.css", "line": 12 },
  "notes": []
}
```

For a path, `values.kind` is `path` and `values.curveSegments` holds the
count.

## 6. Examples

Should flag. A polygon with many off-grid points.

```html
<style>.blob { clip-path: polygon(0% 60%, 8% 42%, 18% 30%, 33% 22%, 51% 19%, 68% 24%, 82% 36%, 91% 51%, 94% 68%, 84% 82%, 68% 90%, 49% 94%, 30% 90%, 15% 79%); }</style>
```

Should pass. A hexagon with six vertices on a geometric grid.

```html
<style>.hex { clip-path: polygon(50% 0%, 100% 25%, 100% 75%, 50% 100%, 0% 75%, 0% 25%); }</style>
```

Fixture: `tests/fixtures/antipatterns/organic-clip-path.html`. The golden
file `detect-fixture-text-organic-clip-path-html.json` reports 6
organic-clip-path findings.

Verified against: fixture `tests/fixtures/antipatterns/organic-clip-path.html`; golden `tests/oracle/golden/detect-fixture-text-organic-clip-path-html.json` (six organic-clip-path findings and four incidental low-contrast findings).

## 7. Source fidelity

The Rust law is `organic_polygon_vertices`, `polygon_is_rectilinear`,
`polygon_is_zigzag`, and `scan_css_text_for_organic_clip_path` in
`crates/core/src/checks/css_scan.rs`. The browser anchor is `page_form_anchor`
and `ORGANIC_VERTICES_RE` in `crates/core/src/browser/driver.rs`. The
JavaScript original is `checks.mjs#scanCssTextForOrganicClipPath`. No
`JS-PARITY` note exists for this check. The code is embedded in section 10.

## 8. Runner and fallback

The runner returns the `CheckResult` above from the `detect` verb. With no
runner, run this Python script on an HTML or CSS file. It reads every
`clip-path` value, applies the portable algorithm, and prints the
`CheckResult`. It uses the standard library `re` only.

```python
#!/usr/bin/env python3
"""organic-clip-path fallback: scan an HTML or CSS file for clip-path
polygon()/path() declarations, apply the gates, print the CheckResult."""
import json
import re
import sys

MIN_VERTICES = 10
CLIP_RE = re.compile(r"clip-path\s*:\s*(polygon|path)\s*\(([^)]*(?:\)[^;}]*)?)", re.I)
CURVE_RE = re.compile(r"[CSQTAcsqta]")
NUM_RE = re.compile(r"-?[0-9.]+")

def split_top_level(s, sep):
    parts, depth, start = [], 0, 0
    for i, c in enumerate(s):
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth < 0:
                parts.append(s[start:i])
                return [p.strip() for p in parts if p.strip()]
        elif depth == 0 and sep(c):
            parts.append(s[start:i])
            start = i + 1
    parts.append(s[start:])
    return [p.strip() for p in parts if p.strip()]

def coord_key(tok):
    key = "".join(tok.split()).lower()
    j = next((i for i, ch in enumerate(key) if not (ch.isdigit() or ch in ".-+")), len(key))
    num = key[:j]
    try:
        if num and float(num) == 0.0:
            return "0"
    except ValueError:
        pass
    return key

def number_unit(tok):
    t = tok.strip().lower()
    j = next((i for i, ch in enumerate(t) if not (ch.isdigit() or ch in ".-+")), len(t))
    try:
        v = float(t[:j])
    except ValueError:
        return None
    unit = t[j:]
    if not all(ch.isalpha() or ch == "%" for ch in unit):
        return None
    return (v, "" if v == 0.0 else unit)

def is_rectilinear(body):
    verts = []
    for i, point in enumerate(split_top_level(body, lambda c: c == ",")):
        coords = split_top_level(point, str.isspace)
        if i == 0 and len(coords) == 1 and coords[0].lower() in ("nonzero", "evenodd"):
            continue
        if len(coords) != 2:
            return False
        verts.append((coord_key(coords[0]), coord_key(coords[1])))
    if len(verts) < 3:
        return False
    return all(verts[i][0] == verts[(i + 1) % len(verts)][0]
               or verts[i][1] == verts[(i + 1) % len(verts)][1]
               for i in range(len(verts)))

def teeth_alternate(along, step, across):
    swings, last = 0, None
    for i in range(len(along)):
        j = (i + 1) % len(along)
        if abs(abs(along[j] - along[i]) - step) > 0.5:
            last = None
            continue
        swing = across[j] - across[i]
        if abs(swing) < 0.01:
            continue
        if last is not None and ((last < 0) == (swing < 0)
                                 or abs(abs(last) - abs(swing)) > 0.5):
            return False
        last = swing
        swings += 1
    return swings >= 3

def is_zigzag(body):
    xs, ys = [], []
    for i, point in enumerate(split_top_level(body, lambda c: c == ",")):
        coords = split_top_level(point, str.isspace)
        if i == 0 and len(coords) == 1 and coords[0].lower() in ("nonzero", "evenodd"):
            continue
        if len(coords) != 2:
            return False
        x, y = number_unit(coords[0]), number_unit(coords[1])
        if x is None or y is None:
            return False
        xs.append(x)
        ys.append(y)
    one_unit = lambda v: len({u for _, u in v if u}) <= 1
    if len(xs) < 3 or not one_unit(xs) or not one_unit(ys):
        return False

    def distinct(v):
        out = []
        for n, _ in v:
            if not any(abs(x - n) < 0.01 for x in out):
                out.append(n)
        return sorted(out)

    def even_steps(d):
        step = d[1] - d[0]
        return len(d) >= 3 and step > 0.0 and all(
            abs((d[i + 1] - d[i]) - step) <= 0.5 for i in range(len(d) - 1))

    dx, dy = distinct(xs), distinct(ys)
    xv, yv = [n for n, _ in xs], [n for n, _ in ys]
    return ((2 <= len(dx) <= 4 and even_steps(dy) and teeth_alternate(yv, dy[1] - dy[0], xv))
            or (2 <= len(dy) <= 4 and even_steps(dx) and teeth_alternate(xv, dx[1] - dx[0], yv)))

def polygon_vertices(body):
    points = [p.strip() for p in body.split(",") if p.strip()]
    if len(points) < MIN_VERTICES:
        return None
    off_grid = 0
    for p in points:
        for n in NUM_RE.finditer(p):
            v = float(n.group())
            if abs(v - round(v / 25.0) * 25.0) > 0.5:
                off_grid += 1
    if off_grid < len(points) or is_rectilinear(body) or is_zigzag(body):
        return None
    return len(points)

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    findings = []
    for m in CLIP_RE.finditer(text):
        kind, body = m.group(1).lower(), m.group(2)
        if kind == "path":
            curves = len(CURVE_RE.findall(body))
            if curves >= 3:
                findings.append({"kind": "path", "curveSegments": curves,
                                 "snippet": "clip-path: path() with %d curve segments" % curves})
        else:
            n = polygon_vertices(body)
            if n is not None:
                findings.append({"kind": "polygon", "vertices": n,
                                 "snippet": "clip-path: polygon() with %d vertices approximating an organic contour" % n})
    result = {
        "check": "organic-clip-path", "surface": "html", "target": target,
        "status": "fail" if findings else "pass", "severity": "warning",
        "findings": [{"check": "organic-clip-path", "severity": "warning",
                      "message": f["snippet"], "selector": None, "file": None, "line": 0,
                      "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": False} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["The rounded-rectangle path gate and per-selector deduplication are simplified here; the embedded source is the reference."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot prove a rendered contour, and a coordinate written as
`calc()` or `var()` answers no, so the polygon passes.

## 9. Limits

- A stair-stepped pixel corner is a notched rectangle, however many vertices
  it takes, and passes.
- A coordinate with `calc()` or a variable cannot be classified and answers
  no, so the polygon passes.
- A wave divider with a straight top and sides and a curved bottom reaches
  only three edges and its curves run along one edge, so the
  rounded-rectangle exclusion does not save it and it still reports.
- The 25 percent grid test reads every coordinate; a contour with a few
  on-grid points among many off-grid points still reports.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
The regex matcher is two spans of `css_scan.rs`; between them sits
`path_is_rounded_rectangle`, the rounded-rectangle reader, embedded in full
below. Its sampling helpers are math, not rule logic: `sample_cubic` and
`sample_arc` return 16 points along a cubic and an elliptical arc, ends
excluded, and `lerp` is linear interpolation. They span the box; they do not
decide the shape.

```rust
// crates/core/src/checks/css_scan.rs:1978-2154
const ORGANIC_POLYGON_MIN_VERTICES: usize = 10;

re!(
    ORGANIC_CLIP_RE,
    format!(
        r"{cp}{WS}*:{WS}*({polygon}|{path}){WS}*\(([^)]*(?:\)[^;}}]*)?)",
        cp = ci("clip-path"),
        polygon = ci("polygon"),
        path = ci("path")
    )
);
re!(CURVE_CMD_RE, "[CSQTAcsqta]".to_string());
re!(SIGNED_NUM_RE, r"-?[0-9.]+".to_string());

/// Split `s` at `sep` where it sits outside parentheses, stopping at the
/// parenthesis that closes the enclosing function. Empty parts are dropped.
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

/// One polygon coordinate as a comparable key: whitespace dropped, and a
/// zero in any unit read as `0`.
fn polygon_coordinate_key(token: &str) -> String {
    let key: String = token.chars().filter(|c| !c.is_whitespace()).collect::<String>().to_ascii_lowercase();
    let unit_start = key.find(|c: char| !(c.is_ascii_digit() || c == '.' || c == '-' || c == '+'));
    let number = &key[..unit_start.unwrap_or(key.len())];
    if !number.is_empty() && number.parse::<f64>().is_ok_and(|v| v == 0.0) {
        return "0".to_string();
    }
    key
}

/// Whether a `polygon()` body draws only horizontal and vertical edges: each
/// vertex shares its x or its y with the next, the last with the first. A
/// stair-stepped pixel corner (`4px 0%, calc(100% - 4px) 0%, calc(100% -
/// 4px) 4px, ...`) is a notched rectangle however many vertices it takes,
/// not an organic contour. A vertex that does not read as two coordinates
/// (a fill rule, a value the split cannot pair) answers no.
fn polygon_is_rectilinear(body: &str) -> bool {
    let mut vertices: Vec<(String, String)> = Vec::new();
    for (i, point) in split_top_level(body, |c| c == ',').into_iter().enumerate() {
        let coords = split_top_level(point, char::is_whitespace);
        if i == 0 && coords.len() == 1 && matches!(js::to_lower_case(coords[0]).as_str(), "nonzero" | "evenodd") {
            continue;
        }
        let [x, y] = coords.as_slice() else {
            return false;
        };
        vertices.push((polygon_coordinate_key(x), polygon_coordinate_key(y)));
    }
    if vertices.len() < 3 {
        return false;
    }
    (0..vertices.len()).all(|i| {
        let (a, b) = (&vertices[i], &vertices[(i + 1) % vertices.len()]);
        a.0 == b.0 || a.1 == b.1
    })
}

/// One polygon coordinate as a number and its unit, when it is a plain
/// length or percentage (`96%`, `4px`, `0`). A `calc()` or a variable is not.
fn polygon_coordinate_number(token: &str) -> Option<(f64, String)> {
    let t = js::trim(token).to_ascii_lowercase();
    let unit_start = t.find(|c: char| !(c.is_ascii_digit() || c == '.' || c == '-' || c == '+')).unwrap_or(t.len());
    let value: f64 = t[..unit_start].parse().ok()?;
    let unit = &t[unit_start..];
    if !unit.chars().all(|c| c.is_ascii_alphabetic() || c == '%') {
        return None;
    }
    // A zero is a zero in any unit.
    Some((value, if value == 0.0 { String::new() } else { unit.to_string() }))
}

/// Whether a `polygon()` body is a zigzag edge: its vertices take two to
/// four distinct values on one axis and step evenly along the other.
/// presswhisper.com's tape ribbon (`100% 20%, 96% 40%, 100% 60%, 96% 80%,
/// ...`) notches both ends that way; a hand-drawn contour wanders on both
/// axes. A coordinate that is not a plain number answers no.
fn polygon_is_zigzag(body: &str) -> bool {
    let mut xs: Vec<(f64, String)> = Vec::new();
    let mut ys: Vec<(f64, String)> = Vec::new();
    for (i, point) in split_top_level(body, |c| c == ',').into_iter().enumerate() {
        let coords = split_top_level(point, char::is_whitespace);
        if i == 0 && coords.len() == 1 && matches!(js::to_lower_case(coords[0]).as_str(), "nonzero" | "evenodd") {
            continue;
        }
        let [x, y] = coords.as_slice() else {
            return false;
        };
        let (Some(x), Some(y)) = (polygon_coordinate_number(x), polygon_coordinate_number(y)) else {
            return false;
        };
        xs.push(x);
        ys.push(y);
    }
    // One unit per axis, so the values compare.
    let one_unit = |v: &[(f64, String)]| {
        let mut units = v.iter().map(|(_, u)| u.as_str()).filter(|u| !u.is_empty());
        let first = units.next();
        units.all(|u| Some(u) == first)
    };
    if xs.len() < 3 || !one_unit(&xs) || !one_unit(&ys) {
        return false;
    }
    let distinct = |v: &[(f64, String)]| {
        let mut d: Vec<f64> = Vec::new();
        for (n, _) in v {
            if !d.iter().any(|x| (x - n).abs() < 0.01) {
                d.push(*n);
            }
        }
        d.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
        d
    };
    let even_steps = |d: &[f64]| {
        d.len() >= 3 && {
            let step = d[1] - d[0];
            step > 0.0 && d.windows(2).all(|w| ((w[1] - w[0]) - step).abs() <= 0.5)
        }
    };
    let (dx, dy) = (distinct(&xs), distinct(&ys));
    let xv: Vec<f64> = xs.iter().map(|(n, _)| *n).collect();
    let yv: Vec<f64> = ys.iter().map(|(n, _)| *n).collect();
    ((2..=4).contains(&dx.len()) && even_steps(&dy) && teeth_alternate(&yv, dy[1] - dy[0], &xv))
        || ((2..=4).contains(&dy.len()) && even_steps(&dx) && teeth_alternate(&xv, dx[1] - dx[0], &yv))
}

/// Whether the vertices that advance one step at a time along `along` swing
/// back and forth on `across` like teeth: every swing the same size, each
/// one the other way from the last, at least three of them. A torn edge
/// with levels in no order (96%, 97%, 99%, 100%) swings by uneven amounts.
fn teeth_alternate(along: &[f64], step: f64, across: &[f64]) -> bool {
    let n = along.len();
    let mut swings = 0usize;
    let mut last: Option<f64> = None;
    for i in 0..n {
        let j = (i + 1) % n;
        if ((along[j] - along[i]).abs() - step).abs() > 0.5 {
            // A side that is not one tooth step ends the run.
            last = None;
            continue;
        }
        let swing = across[j] - across[i];
        if swing.abs() < 0.01 {
            continue;
        }
        if let Some(prev) = last {
            if prev.signum() == swing.signum() || (prev.abs() - swing.abs()).abs() > 0.5 {
                return false;
            }
        }
        last = Some(swing);
        swings += 1;
    }
    swings >= 3
}
```

```rust
// crates/core/src/checks/css_scan.rs:2156-2343
re!(PATH_TOKEN_RE, r"[A-Za-z]|[-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?".to_string());

/// Whether a `path()` body draws a rounded rectangle: every straight
/// segment (`L`, `H`, `V`, a closing `Z`) runs along an edge of the box the
/// path's points span, the straight segments reach all four of its edges,
/// and each run of curves between them joins two adjacent edges, turning a
/// corner. sinter.systems' smooth-corner buttons are squircles drawn that
/// way. A blob has no straight side, or one; a wave divider (straight top
/// and sides, a curved bottom) has three, and its curves run along one
/// edge. The box is spanned by points sampled along every curve as well as
/// the segment ends, so a curve that bulges outside the straight sides
/// moves the box off them. Path data the reader cannot follow answers no.
fn path_is_rounded_rectangle(body: &str) -> bool {
    // Path data holds no parentheses: the body ends at the first one. An
    // inline style escapes the quotes, and a fill rule may lead.
    let data = body.split(')').next().unwrap_or("").replace("&quot;", "\"");
    // The fill rule, where one leads, is a keyword before the first comma;
    // the path data after it holds commas of its own.
    let data = match data.find(',') {
        Some(i) if matches!(data[..i].trim().to_ascii_lowercase().as_str(), "nonzero" | "evenodd") => {
            data[i + 1..].to_string()
        }
        _ => data,
    };
    let data = data.trim_matches(|c: char| c == '"' || c == '\'' || c.is_whitespace());
    let tokens: Vec<&str> = PATH_TOKEN_RE.find_iter(data).map(|m| m.as_str()).collect();
    let mut points: Vec<(f64, f64)> = Vec::new();
    // Every segment in drawing order: start, end, and whether it is straight.
    let mut segments: Vec<((f64, f64), (f64, f64), bool)> = Vec::new();
    let (mut cur, mut start) = ((0.0f64, 0.0f64), (0.0f64, 0.0f64));
    // The last cubic or quadratic control point, for `S` and `T` to reflect.
    let mut last_cubic: Option<(f64, f64)> = None;
    let mut last_quad: Option<(f64, f64)> = None;
    let mut i = 0usize;
    let mut cmd: Option<char> = None;
    while i < tokens.len() {
        let tok = tokens[i];
        let c = tok.chars().next().unwrap_or(' ');
        if c.is_ascii_alphabetic() {
            cmd = Some(c);
            i += 1;
            if c == 'Z' || c == 'z' {
                last_cubic = None;
                last_quad = None;
                if cur != start {
                    segments.push((cur, start, true));
                }
                cur = start;
                points.push(cur);
                cmd = None;
            }
            continue;
        }
        let Some(command) = cmd else { return false };
        let arity = match command.to_ascii_uppercase() {
            'M' | 'L' | 'T' => 2,
            'H' | 'V' => 1,
            'C' => 6,
            'S' | 'Q' => 4,
            'A' => 7,
            _ => return false,
        };
        if i + arity > tokens.len() {
            return false;
        }
        let mut args = Vec::with_capacity(arity);
        for t in &tokens[i..i + arity] {
            match t.parse::<f64>() {
                Ok(v) if v.is_finite() => args.push(v),
                _ => return false,
            }
        }
        i += arity;
        let rel = command.is_ascii_lowercase();
        let base = if rel { cur } else { (0.0, 0.0) };
        let end = match command.to_ascii_uppercase() {
            'H' => (if rel { cur.0 + args[0] } else { args[0] }, cur.1),
            'V' => (cur.0, if rel { cur.1 + args[0] } else { args[0] }),
            _ => (base.0 + args[arity - 2], base.1 + args[arity - 1]),
        };
        let at = |k: usize| (base.0 + args[k], base.1 + args[k + 1]);
        let reflect = |c: Option<(f64, f64)>| c.map_or(cur, |c| (2.0 * cur.0 - c.0, 2.0 * cur.1 - c.1));
        let (mut cubic, mut quad) = (None, None);
        match command.to_ascii_uppercase() {
            'C' => {
                let (c1, c2) = (at(0), at(2));
                points.extend(sample_cubic(cur, c1, c2, end));
                cubic = Some(c2);
            }
            'S' => {
                let (c1, c2) = (reflect(last_cubic), at(0));
                points.extend(sample_cubic(cur, c1, c2, end));
                cubic = Some(c2);
            }
            'Q' => {
                let c = at(0);
                points.extend(sample_cubic(cur, lerp(cur, c, 2.0 / 3.0), lerp(end, c, 2.0 / 3.0), end));
                quad = Some(c);
            }
            'T' => {
                let c = reflect(last_quad);
                points.extend(sample_cubic(cur, lerp(cur, c, 2.0 / 3.0), lerp(end, c, 2.0 / 3.0), end));
                quad = Some(c);
            }
            'A' => points.extend(sample_arc(cur, args[0], args[1], args[2], args[3] != 0.0, args[4] != 0.0, end)),
            _ => {}
        }
        last_cubic = cubic;
        last_quad = quad;
        match command.to_ascii_uppercase() {
            'M' => {
                start = end;
                // Pairs after a moveto are implicit linetos.
                cmd = Some(if rel { 'l' } else { 'L' });
            }
            // A straight command of zero length still ends a run of curves:
            // a squircle written as `c ... L 146.016 20` where the curve
            // already reached (146.016, 20) is two corners, not one curve.
            'L' | 'H' | 'V' => segments.push((cur, end, true)),
            _ => segments.push((cur, end, false)),
        }
        cur = end;
        points.push(cur);
    }
    // A zero-length side still marks the edge it sits on.
    let lines: Vec<_> = segments.iter().filter(|s| s.2).map(|s| (s.0, s.1)).collect();
    if lines.len() < 4 || points.is_empty() {
        return false;
    }
    let (mut min_x, mut max_x, mut min_y, mut max_y) = (f64::MAX, f64::MIN, f64::MAX, f64::MIN);
    for (x, y) in &points {
        min_x = min_x.min(*x);
        max_x = max_x.max(*x);
        min_y = min_y.min(*y);
        max_y = max_y.max(*y);
    }
    let tol = 0.01 * (max_x - min_x).max(max_y - min_y).max(1.0);
    let near = |a: f64, b: f64| (a - b).abs() <= tol;
    let mut edges = [false; 4];
    for (a, b) in &lines {
        let side = if near(a.1, min_y) && near(b.1, min_y) {
            0
        } else if near(a.0, max_x) && near(b.0, max_x) {
            1
        } else if near(a.1, max_y) && near(b.1, max_y) {
            2
        } else if near(a.0, min_x) && near(b.0, min_x) {
            3
        } else {
            return false;
        };
        edges[side] = true;
    }
    if !edges.iter().all(|e| *e) {
        return false;
    }
    // Each run of curves between two straight sides turns a corner: it
    // starts on one edge and ends on an edge next to it (top or bottom to
    // left or right). A wave along an edge starts and ends on the same one.
    let on_edges = |p: (f64, f64)| -> Vec<usize> {
        let mut e = Vec::new();
        if near(p.1, min_y) { e.push(0) }
        if near(p.0, max_x) { e.push(1) }
        if near(p.1, max_y) { e.push(2) }
        if near(p.0, min_x) { e.push(3) }
        e
    };
    let Some(first_line) = segments.iter().position(|s| s.2) else { return false };
    let n = segments.len();
    let mut run: Option<((f64, f64), (f64, f64))> = None;
    for k in 1..=n {
        let seg = segments[(first_line + k) % n];
        if seg.2 {
            if let Some((a, b)) = run.take() {
                let (ea, eb) = (on_edges(a), on_edges(b));
                if !ea.iter().any(|x| eb.iter().any(|y| x % 2 != y % 2)) {
                    return false;
                }
            }
        } else {
            run = Some(match run {
                Some((a, _)) => (a, seg.1),
                None => (seg.0, seg.1),
            });
        }
    }
    true
}
```

```rust
// crates/core/src/checks/css_scan.rs:2416-2498
/// The vertex count of a `polygon()` body (the text between its
/// parentheses) that approximates an organic contour, the shape the
/// organic-clip-path rule reports: at least [`ORGANIC_POLYGON_MIN_VERTICES`]
/// comma-separated points (a leading fill rule counts as one, as the rule
/// has always counted it), every coordinate off a 25% grid on average, and
/// neither rectilinear nor a zigzag. `None` otherwise.
pub(crate) fn organic_polygon_vertices(body: &str) -> Option<usize> {
    let points: Vec<&str> = body
        .split(',')
        .map(js::trim)
        .filter(|p| !p.is_empty())
        .collect();
    if points.len() < ORGANIC_POLYGON_MIN_VERTICES {
        return None;
    }
    // Vertices sitting on a coarse grid (multiples of 25%) are geometric;
    // a contour has arbitrary values.
    let mut off_grid = 0usize;
    for p in &points {
        for n in SIGNED_NUM_RE.find_iter(p) {
            let v = parse_float(n.as_str());
            if (v - js::math_round(v / 25.0) * 25.0).abs() > 0.5 {
                off_grid += 1;
            }
        }
    }
    if off_grid < points.len() {
        return None;
    }
    if polygon_is_rectilinear(body) || polygon_is_zigzag(body) {
        return None;
    }
    Some(points.len())
}

/// JS: checks.mjs#scanCssTextForOrganicClipPath
///
/// The same declaration repeated (one inline style per button) reports once
/// per selector.
pub fn scan_css_text_for_organic_clip_path(style_text: &str) -> Vec<PatternFinding> {
    let mut findings: Vec<PatternFinding> = Vec::new();
    let push = |findings: &mut Vec<PatternFinding>, f: PatternFinding| {
        if !findings.iter().any(|g| g.snippet == f.snippet && g.selector == f.selector) {
            findings.push(f);
        }
    };
    for m in ORGANIC_CLIP_RE.captures_iter(style_text) {
        let kind = js::to_lower_case(&m[1]);
        let body = m.get(2).map(|g| g.as_str()).unwrap_or("");
        let index = m.get(0).unwrap().start();
        if kind == "path" {
            // curves (C, S, Q, T, A, absolute or relative) drawing a contour,
            // not a rectilinear M/L/Z outline; letters in path data are only
            // commands
            let curves = CURVE_CMD_RE.find_iter(body).count();
            if curves < 3 || path_is_rounded_rectangle(body) {
                continue;
            }
            push(&mut findings, PatternFinding {
                id: "organic-clip-path".to_string(),
                snippet: format!("clip-path: path() with {curves} curve segments"),
                selector: enclosing_css_selector(style_text, index),
                index: None,
                severity: None,
            });
            continue;
        }
        let Some(vertices) = organic_polygon_vertices(body) else {
            continue;
        };
        push(&mut findings, PatternFinding {
            id: "organic-clip-path".to_string(),
            snippet: format!(
                "clip-path: polygon() with {} vertices approximating an organic contour",
                vertices
            ),
            selector: enclosing_css_selector(style_text, index),
            index: None,
            severity: None,
        });
    }
    findings
}
```

The browser adapter reuses the stylesheet finding and anchors it to the
first painted element whose computed clip carries the declaration.

```rust
// crates/core/src/browser/driver.rs:1958-1961
        "organic-clip-path" => ORGANIC_VERTICES_RE
            .captures(detail)
            .and_then(|m| m[1].parse::<usize>().ok())
            .map(|n| elements_clipped_to_polygon(dom, n))?,
```

```rust
// crates/core/src/browser/driver.rs:1988-1991
static ORGANIC_VERTICES_RE: once_cell::sync::Lazy<regex::Regex> = once_cell::sync::Lazy::new(|| {
    regex::Regex::new(r"polygon\(\) with (\d+) vertices").expect("ORGANIC_VERTICES_RE")
});
```

`elements_clipped_to_polygon(dom, n)` walks the DOM for the elements whose
computed `clip-path` is a polygon with `n` vertices. It is DOM traversal, not
rule logic.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/css_scan.rs`,
`crates/core/src/browser/driver.rs`.
