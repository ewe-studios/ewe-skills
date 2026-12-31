# Checks

A check is a falsifiable observation. It is not a promise and not a summary.
One check file states one thing the interface must do, the inputs that prove
it, and the result shape.

This directory is extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Each check file names the source path it came from.

## The files

| File | Use |
|---|---|
| `index.md` | Every check, grouped by category. Start here. |
| `_template.md` | The shape of one check file. |
| `check-<id>.md` | One source catalog check. |
| [Interaction and performance report](../guidance/interaction-and-performance.md) | Report evidence for project acceptance and performance checks. |

## The common `CheckResult`

Every check returns the same envelope:

```json
{
  "check": "side-tab",
  "surface": "browser",
  "target": "src/Card.tsx",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "side-tab",
      "severity": "warning",
      "message": "A 4px colored left border sits on a 12px rounded card.",
      "selector": ".card",
      "file": "src/Card.tsx",
      "line": 42,
      "snippet": "border-left: 4px solid #c00;",
      "values": {
        "widthPx": 4,
        "radiusPx": 12
      },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

### Top-level fields

| Field | Type | Meaning |
|---|---|---|
| `check` | string | The rule id. |
| `surface` | string | `server`, `browser`, `html`, `svg`, `ios`, `android`, `kotlin`, `swift`, `react-native`, or `flutter`. |
| `target` | string | The file, URL, or screen that was checked. |
| `status` | string | `pass`, `fail`, `advisory`, `unknown`, or `not-applicable`. |
| `severity` | string | `error`, `warning`, or `advisory`. |
| `findings` | array | One entry per violation. Empty on a pass. |
| `inputs` | object | The values that were read, so a reader can audit the result. |
| `evidence` | object | Paths, screenshots, selectors, or command output. |
| `notes` | array | Limits, skipped checks, or open questions. |

### Finding fields

| Field | Type | Meaning |
|---|---|---|
| `check` | string | The rule id. |
| `severity` | string | The effective severity. |
| `message` | string | One sentence that names the problem. |
| `selector` | string or null | The CSS selector, or the platform element id. |
| `file` | string or null | The source path. |
| `line` | number | The line, or `0` when unknown. |
| `snippet` | string or null | The exact source or rendered text. |
| `values` | object | The check-specific values. |
| `advisory` | boolean | True when the finding is advice, not a failure. |

## Status and severity

- `pass`: the check ran and found nothing.
- `fail`: the check found at least one non-advisory finding.
- `advisory`: the check found only advisory findings.
- `unknown`: the check could not get its inputs. This is not a pass.
- `not-applicable`: the surface or platform does not carry this check. Say why
  in `notes`.

Severity comes from the check file. A `warning` is a normal finding. An
`error` is a blocking defect. An `advisory` is advice and never changes the
exit code of an automation gate.

## Surfaces

A check is only as good as the evidence its surface can supply.

| Surface | Can prove | Cannot prove |
|---|---|---|
| `server` | HTTP bytes, linked CSS, source text | Rendered layout, computed style, pixels |
| `browser` | DOM, computed style, rectangles, hit tests, pixels | Source intent, state behind a login, motion over time |
| `html`, `svg` | Parsed tree, author cascade, text, structure | Layout, real fonts, interaction state |
| `ios`, `android`, `kotlin`, `swift` | Declared styles, modifiers, accessibility labels | Rendered pixels, real tap size, runtime layout |
| `react-native`, `flutter` | Declared styles and components | Rendered pixels, gestures, platform rendering |

## How to select a check

1. Read `index.md`.
2. Pick the checks whose surface matches the target.
3. Read each check file before you run it.
4. Run the checks in a stable order: structure, layout, color, type, motion,
   content.
5. Keep the raw result. A later reader must be able to audit it.

## The runner

A checks runner is a binary or command that implements the common result. Set
it once:

```bash
export LETS_DESIGN_RUNNER="/path/to/your/checks-runner"
```

The runner must implement `context`, `tokens`, `detect`, `audit`, `critique`,
`live`, and `comp`. See `../guidance/README.md` for the verb contract.

### If there is no runner

1. Read the check file.
2. Write the smallest local script or query that gets the inputs. Use the
   library the file names. For a native screen, use the method in
   `../guidance/mobile-extraction.md`.
3. Run it and keep the command and output.
4. If the input is unavailable, return `status: "unknown"` and say what is
   missing. Do not invent a value.

The check file is a specification. It is not a copy of the Impeccable engine.
Do not copy an HTML parser or a browser runtime into the skill. Name the
library and the values to read.

## The self-contained contract

A reader who has never opened Impeccable must be able to build the check from
the check file alone. The file must give:

1. the law, in one falsifiable sentence;
2. every input, its type, and its meaning;
3. how to get each input on each surface;
4. a portable algorithm: numbered, language-neutral steps with the exact
   formulas and thresholds;
5. the result shape;
6. a runnable fallback script for the primary surface;
7. examples that show a pass and a fail.

The source path and the embedded code are evidence for the law. They are not
a substitute for the portable algorithm.

## Validate the contract

Run the deterministic validator:

```bash
python3 checks/validate-self-contained.py
```

It exits with code 1 and names each file that is missing any of these:

- the `## 10. Embedded source` section,
- a code block with a source path and a line range in the first three lines,
- a `### Portable algorithm` with at least three numbered steps,
- a runnable Python or JavaScript block in section 8,
- the Impeccable attribution.

A check file is not done until the validator passes for it.

## The embedded code

Each check file must embed the code that decides the check. A file path and a
line number are a citation, not a reproduction. Place the code in section 10,
with the exact source path and line range.

The one exception is the HTML parser, the DOM traversal framework, the browser
launcher, and the harness plumbing. For those, name the library and say what
to read. Do not dump the parser.

## Fidelity

The source is the grandfather. A check file must match the source on names,
numbers, thresholds, and order. If the source has both Rust and JavaScript
implementations, say how they compare. If the source has no answer, mark an
open question. Do not invent a threshold.

A check that cannot run is not a pass. A skipped check is `unknown` or
`not-applicable`, with the reason.
