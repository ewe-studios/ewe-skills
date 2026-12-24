---
id: codex-grid-background
name: Decorative grid-line background
category: slop
severity: advisory
engines: [regex, static-html, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/css_scan.rs
  adapters: crates/core/src/browser/driver.rs, crates/core/src/checks/html_patterns.rs
  fixtures: tests/fixtures/antipatterns/gpt-tells.html, tests/fixtures/antipatterns/codex-grid-1d-pass.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Decorative grid-line background

## 1. The law

A decorative grid or line field drawn with hairline linear-gradient layers
tiled by a fixed pixel cell is a recurring generated user interface
signature. The check advises on a two-axis grid-line background, not on a
single hairline. The category is `slop`. The severity is `advisory`.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `backgroundImage` | string | The computed `background-image` value, for the browser form. |
| `styleText` | string | The stylesheet text, the `style` attribute text, and the inline `style=` values, for the file form. |

A surface that cannot read computed style reads the declarations instead.

## 3. Extraction

### 3.1 Live server

Fetch the HyperText Transfer Protocol (HTTP) bytes with the runner `detect`
verb. Read linked Cascading Style Sheets (CSS) files. Use `html5ever` for the
tree and `cssparser` for the style blocks. Read the `background`,
`background-image`, and `background-size` declarations and the inline
`style` attributes. The file form in section 4 runs over that text.

### 3.2 Live browser

Read the Document Object Model (DOM) with `puppeteer` or `playwright`. Read
`getComputedStyle(el).backgroundImage`. The browser checks that the value
still holds a gradient; a rule nothing paints is dropped.

### 3.3 HTML or SVG file

Use `html5ever` and `cssparser` to parse the file and resolve the author
cascade. Read the declared values. State the limits: no layout, so the cell
size is read from the declarations, not measured. Scalable Vector Graphics
(SVG) draws a grid with an `svg:pattern`, not a CSS repeating-gradient
background, so the check is `not-applicable` to that SVG form.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a weak native analogue: a grid drawn by hand.

- Jetpack Compose: `Canvas` with `drawLine` for each axis.
- Flutter: a `CustomPainter`.

There is no single declared property that names the grid, so a source read
cannot prove the tell. Treat the native surfaces as `not-applicable`. Point
to `../guidance/mobile-extraction.md` for the shared method.

## 4. Evaluation

The law is `grid_background_hits` in `crates/core/src/checks/css_scan.rs`.
For each CSS block, `style` attribute, or `style=` value, it counts the
hairline layers in every `background` or `background-image` declaration. A
hairline matches one of two shapes:

| Shape | Pattern |
|---|---|
| Pixel pair | A number of 1 to 3 digits in `px`, a comma, `transparent`, whitespace, then a number of 1 to 3 digits in `px`. |
| Inverted | `transparent` then `calc(100% - <1 to 3 digits>px)`. |

The finding needs both of these:

| Condition | Value |
|---|---|
| Hairlines | Two or more hairline layers in the block. |
| Pixel cell | A `background-size` declaration with a 1 to 3 digit `px` value, or a shorthand `/ <1 to 3 digits>px` after the image. |

A single hairline is a line, a divider, or a rail, not a grid, so it is a
pass even when a pixel cell tiles it.

Pass: no block meets both conditions. Advisory: one block meets both. Because
the severity is `advisory`, the finding never fails a gate.

Finding text:

```text
two-axis grid-line gradient background
```

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. Split the text into blocks: each `{ ... }` rule body, each
   `style="..."` attribute value, and each `style='...'` attribute value.
2. In each block, find every `background` or `background-image` declaration
   value (the part after the colon, up to `;`, `{`, `}`, `"`, or `'`). Keep
   the joined text of all such values.
3. Count hairline layers in those values. A hairline matches one of two
   shapes:
   - Pixel pair: a 1-to-3 digit number in `px`, a comma, `transparent`,
     whitespace, then a 1-to-3 digit number in `px`.
   - Inverted: `transparent`, whitespace, then `calc(100% - <1-to-3 digit
     number>px)`.
4. Stop with a pass for this block when the hairline count is 0.
5. Read the pixel cell: a `background-size` declaration that contains a
   1-to-3 digit `px` value, or a shorthand `/ <1-to-3 digit number>px`
   written right after the image value.
6. Report a finding when the hairline count is 2 or more AND a pixel cell is
   present. A single hairline is a line, a divider, or a rail, so it passes
   even when a pixel cell tiles it.

Tie-break: blocks are read in source order; the first block that meets both
conditions reports. Severity is advisory; the finding never fails a gate.

## 5. Result JSON

```json
{
  "check": "codex-grid-background",
  "surface": "server",
  "target": "src/index.css",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "codex-grid-background",
      "severity": "advisory",
      "message": "A two-axis hairline grid tiles as background decoration.",
      "selector": ".grid-bg",
      "file": "src/index.css",
      "line": 0,
      "snippet": "two-axis grid-line gradient background",
      "values": {
        "hairlines": 2,
        "cellPx": 40
      },
      "advisory": true
    }
  ],
  "inputs": {
    "backgroundImage": "linear-gradient(#eee 1px, transparent 1px), linear-gradient(90deg, #eee 1px, transparent 1px)",
    "backgroundSize": "40px 40px"
  },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should advise:

```css
.grid-bg {
  background-image: linear-gradient(#eee 1px, transparent 1px), linear-gradient(90deg, #eee 1px, transparent 1px);
  background-size: 40px 40px;
}
```

Should pass, a single hairline, from the fixture
`tests/fixtures/antipatterns/codex-grid-1d-pass.html`:

```css
.dot-rule { background-image: linear-gradient(90deg, rgba(255,255,255,.75) 5px, transparent 5px); background-size: 10px 5px; }
```

The golden case is `detect-fixture-json-codex-grid-1d-pass-html.json`, which
has no finding. Fixture `tests/fixtures/antipatterns/gpt-tells.html` is the
flag case: its golden `detect-fixture-json-gpt-tells-html.json` reports one
advisory finding, `two-axis grid-line gradient background`.

```mermaid
flowchart LR
  A[surface] --> B[read background declarations]
  B --> C{two hairlines and a pixel cell}
  C -->|yes| D[advisory]
  C -->|no| E[pass]
```

Verified against: fixtures `tests/fixtures/antipatterns/gpt-tells.html` (golden one advisory finding) and `codex-grid-1d-pass.html` (golden no finding).

## 7. Source fidelity

Rust: `grid_background_hits` and its regex constants in
`crates/core/src/checks/css_scan.rs`. The file pattern pass calls it from
`crates/core/src/checks/html_patterns.rs`. The text engine calls
`scan_css_text_for_grid_background` from `crates/detect/src/detect_text.rs`.
The browser form is in `crates/core/src/browser/driver.rs`. The JavaScript is
`scanCssTextForGridBackground` in `checks.mjs`. The counts must stay the same
on both sides. No `JS-PARITY` mark is needed. The code is embedded in
section 10.

## 8. Runner and fallback

The runner `detect` returns this check for `server`, `browser`, and `html`
targets. When there is no runner, use `puppeteer` or `playwright` for a live
page: read `getComputedStyle(el).backgroundImage` and test section 4. For a
file, use `scraper` with `html5ever` and `cssparser` and scan the
declarations. The script cannot prove the grid is visible, only that the
declaration names it.

Runnable fallback, file surface (stylesheet and markup text):

```python
#!/usr/bin/env python3
"""codex-grid-background on stylesheet or markup text. Pure Python.

It scans `{...}` blocks and `style=` attribute values, counts hairline layers
in every background/background-image declaration, and checks for a pixel
cell. It cannot prove the grid is visible, only that a block declares it.
Usage: python codex_grid.py src/index.css
"""
import json, re, sys

HAIRLINE = re.compile(r"\b[0-9]{1,3}px\s*,\s*transparent\s+[0-9]{1,3}px", re.I)
INVERTED = re.compile(r"transparent\s+calc\(\s*100%\s*-\s*[0-9]{1,3}px\s*\)", re.I)
SIZE_PX = re.compile(r"\bbackground-size\s*:[^;{}\"']*\b[0-9]{1,3}px\b", re.I)
SHORTHAND_PX = re.compile(r"/\s*[0-9]{1,3}px\b")
BG_DECL = re.compile(r"\bbackground(?:-image)?\s*:\s*([^;{}\"']*)", re.I)
BLOCK = re.compile(r"\{([^{}]*)\}|style\s*=\s*\"([^\"]*)\"|style\s*=\s*'([^']*)'", re.I)


def run(path):
    text = open(path, encoding="utf-8").read()
    out = []
    for blk in BLOCK.finditer(text):
        block = blk.group(1) or blk.group(2) or blk.group(3) or ""
        if not block:
            continue
        hairline_count = 0
        bg_joined = ""
        for bm in BG_DECL.finditer(block):
            v = bm.group(1)
            hairline_count += len(HAIRLINE.findall(v)) + len(INVERTED.findall(v))
            bg_joined += v + ";"
        if hairline_count == 0:
            continue
        has_px_cell = SIZE_PX.search(block) is not None or SHORTHAND_PX.search(bg_joined) is not None
        if hairline_count >= 2 and has_px_cell:
            out.append({"check": "codex-grid-background", "severity": "advisory",
                        "message": "A two-axis hairline grid tiles as background decoration.",
                        "file": path, "line": text[:blk.start()].count("\n") + 1,
                        "snippet": "two-axis grid-line gradient background",
                        "values": {"hairlines": hairline_count},
                        "advisory": True})
    print(json.dumps({"check": "codex-grid-background", "surface": "server",
                      "target": path, "status": "advisory" if out else "pass",
                      "severity": "advisory", "findings": out,
                      "inputs": {}, "evidence": {}, "notes": []}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
```

## 9. Limits

- A single hairline tiled by a pixel cell is a divider or a rail, not a grid.
- A grid without a pixel cell is not read.
- SVG pattern grids and hand-drawn native grids are not read.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/core/src/checks/css_scan.rs:230-267
re!(
    HAIRLINE_RE,
    format!(
        r"{B}{D}{{1,3}}px{WS}*,{WS}*{transparent}{WS}+{D}{{1,3}}px",
        transparent = ci("transparent")
    )
);
re!(
    INVERTED_HAIRLINE_RE,
    format!(
        r"{transparent}{WS}+{calc}\(100%{WS}*-{WS}*{D}{{1,3}}px\)",
        transparent = ci("transparent"),
        calc = ci("calc")
    )
);
re!(
    SIZE_DECL_PX_RE,
    format!(
        r#"{bs}{WS}*:[^;{{}}"']*{B}{D}{{1,3}}px{B}"#,
        bs = ci("background-size")
    )
);
re!(SHORTHAND_PX_ANY_RE, format!(r"/{WS}*{D}{{1,3}}px{B}"));
re!(
    GRID_BG_DECL_RE,
    format!(
        r#"{B}{bg}(?:-{image})?{WS}*:{WS}*([^;{{}}"']*)"#,
        bg = ci("background"),
        image = ci("image")
    )
);
re!(
    GRID_BLOCK_RE,
    format!(
        r#"\{{([^{{}}]*)\}}|{style}{WS}*={WS}*"([^"]*)"|{style}{WS}*={WS}*'([^']*)'"#,
        style = ci("style")
    )
);
```

```rust
// crates/core/src/checks/css_scan.rs:269-310
pub fn scan_css_text_for_grid_background(content: &str) -> Vec<IndexedHit> {
    grid_background_hits(content).take(1).collect()
}

pub fn grid_background_hits(content: &str) -> impl Iterator<Item = IndexedHit> + '_ {
    GRID_BLOCK_RE.captures_iter(content).filter_map(|blk| {
        let block = blk
            .get(1)
            .or_else(|| blk.get(2))
            .or_else(|| blk.get(3))
            .map(|m| m.as_str())
            .filter(|s| !s.is_empty())
            .unwrap_or("");
        let mut hairline_count = 0usize;
        let mut bg_joined = String::new();
        for bm in GRID_BG_DECL_RE.captures_iter(block) {
            let v = &bm[1];
            hairline_count += HAIRLINE_RE.find_iter(v).count();
            hairline_count += INVERTED_HAIRLINE_RE.find_iter(v).count();
            bg_joined.push_str(v);
            bg_joined.push(';');
        }
        if hairline_count == 0 {
            return None;
        }
        let has_px_cell =
            SIZE_DECL_PX_RE.is_match(block) || SHORTHAND_PX_ANY_RE.is_match(&bg_joined);
        (hairline_count >= 2 && has_px_cell).then(|| IndexedHit {
            index: blk.get(0).unwrap().start(),
            snippet: "two-axis grid-line gradient background".to_string(),
        })
    })
}
```

```rust
// crates/core/src/checks/html_patterns.rs:944-950
findings.extend(
    crate::checks::css_scan::grid_background_hits(style_text)
        .map(|h| pf("codex-grid-background", h.snippet.clone(), enclosing_css_selector(style_text, h.index)))
        .take(PICK_MAX_CANDIDATES)
        .find(|f| stands(f)),
);
```

```rust
// crates/detect/src/detect_text.rs:2193-2216
let grid_meta = ProfileMeta {
    engine: "regex",
    phase: "source",
    rule_id: "codex-grid-background",
    target: file_path,
};
findings.extend(profile_findings(
    profile,
    grid_meta,
    |f: &Finding| f.antipattern.as_str(),
    || {
        scan_css_text_for_grid_background(&source)
            .into_iter()
            .map(|hit| {
                finding(
                    "codex-grid-background",
                    file_path,
                    &hit.snippet,
                    line_of_offset(&source, hit.index) as f64,
                )
            })
            .collect()
    },
));
```

```rust
// crates/core/src/browser/driver.rs:1270-1273
"codex-grid-background" => {
    let image = read("backgroundImage");
    image.is_empty() || has(&image, "gradient")
}
```

The browser arm sits inside `computed_paint_applies`: when the rule names a
codex grid on `el`, the computed `backgroundImage` must still hold a gradient
(a rule nothing paints is dropped); an unrecorded value answers yes.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/css_scan.rs`,
`crates/core/src/checks/html_patterns.rs`,
`crates/detect/src/detect_text.rs`, `crates/core/src/browser/driver.rs`.
