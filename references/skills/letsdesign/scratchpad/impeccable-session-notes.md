# Impeccable Session Notes

> Internal provenance. Not required to use the skill. The portable
> specification is in `../checks/` and `../tokens/`.

This file records what the study found. It is the scratchpad behind the
`letsdesign` skill. It keeps the ideas that the skill uses. It does not copy
the install, release, or harness plumbing.

Source: `/Volumes/Outside/GitSources/src.aidesign/impeccable`, Apache-2.0,
copyright Paul Bakaus, https://github.com/pbakaus/impeccable.

## 1. What Impeccable is

Impeccable is a design skill with a deterministic evidence engine. It does
three things:

1. It gives an agent a shared design vocabulary. The vocabulary is a set of
   Markdown playbooks.
2. It gives the agent facts about a target. The facts come from 62 checks.
3. It lets the agent judge and edit. The engine never edits the design.

The skill is one Markdown source. A build step turns that source into 21
harness distributions. The distributions are copies. They are not 21 different
products.

The engine is a Rust binary. The same rule logic also compiles to
WebAssembly (WASM) for the live page and the extension.

```mermaid
flowchart LR
    S[One skill source] --> D[21 harness copies]
    S --> P[Design playbooks]
    R[Rust engine] --> C[62 checks]
    R --> W[WASM rule build]
    C --> F[Findings JSON]
    W --> F
    F --> A[Agent judgment]
    P --> A
    A --> E[Source edit]
    E --> C
```

The important split is **extraction** and **judgment**:

- The engine extracts values and applies a fixed law. It returns a finding.
- The agent reads the finding in context. It decides whether the finding is
  real. It edits the source.

The engine is not a designer. It is a witness.

## 2. The JavaScript question

The JavaScript is not the source of the design rules. It is a runtime:

- `browser-bundle/10-probe.js` reads the live page.
- `browser-bundle/15-snapshot.js` builds a DOM snapshot.
- `browser-bundle/50-scan.js` runs the in-page scan.
- The `skill/scripts` files launch the engine and drive the live browser.

These are runtime names, not the specification. The portable snapshot contract
is `../tools/inbrowser_extraction.md`. The browser driver procedure is
`../guidance/cdp.md`. The image methods are `../images/`.

Some JavaScript is generated from the Rust rules. Some is hand-written runtime
code. The rule table is in Rust. The browser runtime is a second implementation
that must stay faithful to the Rust laws. A `JS-PARITY` marker records a case
where the two do not match.

The lesson for this skill: do not copy the runtime. Copy the law and say what
the runtime must supply.

## 3. The crates that matter

The study covered every crate. Only some crates are part of the design loop.
The user excluded the crates that build the harness copies, the repository
automation, and the account system.

| Crate | What it does in the design loop |
|---|---|
| `foundation` | Shared types: `Dom`, `SnapshotDom`, color, CSS values, the rule registry, findings. |
| `core` | The pure checks and the browser adapters. This is where a rule becomes a finding. |
| `detect` | The text and regex engine, configuration, ignores, and the command line. |
| `html` | The static HTML engine. It parses a file and applies the author cascade. |
| `browser` | The Chrome DevTools Protocol (CDP) driver, screenshots, and the snapshot route. |
| `live` | The loopback server and the source writeback for Live mode. |
| `context` | Project boot, staleness, and the doctor. |
| `hook` | The per-edit and Stop hooks. |
| `comp` | Image decode, raster operations, metrics, font fingerprint, and hero checks. |
| `comp-verbs` | Comp specification, diff, font match, approved comp, and build phases. |
| `wasm` | The rule build for the in-page and extension routes. |
| `cli` | The command surface. |
| `common` | Small shared helpers. |

The harness build and install crates, the repository automation, and the
account crate are out of scope. They do not serve a check, a design playbook,
or the agent loop.

The parser is a library choice, not a skill lesson. This skill names `html5ever`
and says what to read from the tree. It does not copy the parser.

## 4. How a page reaches a check

There are four routes.

```mermaid
flowchart TD
    A[Target] --> B{Surface}
    B -->|HTTP| S[Server: bytes and linked CSS]
    B -->|File| H[Static HTML: parse and author cascade]
    B -->|Open page| P[Browser: inject snapshot probe]
    B -->|Live edit| L[Live: WASM probe on the page]
    S --> X[Extracted values]
    H --> X
    P --> X
    L --> X
    X --> C[Pure check law]
    C --> F[Finding JSON]
```

### 4.1 Server

The engine fetches the response and the linked styles. It reads the bytes and
the declared styles. It cannot prove layout, computed style, or pixels.

### 4.2 HTML file

The static engine parses the file with `html5ever`. It builds a tree and an
author cascade. It resolves declared styles and simple selectors. It has no
layout engine and no real fonts. It cannot prove what the browser paints.

### 4.3 Browser snapshot

The engine injects `15-snapshot.js` into the page. The probe reads the
Document Object Model (DOM), computed styles, rectangles, and text. It returns
one JSON object. The Rust engine parses that object into a `SnapshotDom` and
runs the same pure checks. The scanned page gets no WASM and no Content
Security Policy (CSP) change. The portable snapshot contract is
`../tools/inbrowser_extraction.md`.

This route is fast for a one-shot scan. It pays the browser start cost. It
does not keep a page open.

### 4.4 Live probe

Live mode keeps a browser open. It injects `10-probe.js` and a WASM build of
the rules. The page answers questions in place. An edit can re-run the check
without a full navigation. This route is for iteration, not for a cold audit.

## 5. The check contract

Every check returns one shape. The shape has a rule id, a surface, a target, a
status, a severity, a list of findings, the inputs, the evidence, and notes.
The status is one of `pass`, `fail`, `advisory`, `unknown`, or
`not-applicable`.

Two rules of evidence follow from this:

1. **An unrun check is not a pass.** If the surface cannot supply an input, the
   status is `unknown`. The note says what is missing.
2. **An advisory is not a failure.** Severity is part of the law. An advisory
   never blocks a build gate.

The check file states the law, the inputs, the extraction for each surface, the
evaluation, the result shape, an example, the source fidelity, the fallback,
and the limits.

## 6. The 62 rules

The registry holds 62 product rules: 31 `slop` and 31 `quality`. The severity
is one `error`, 51 `warning`, and 10 `advisory`.

The groups are:

- **Container and surface slop:** side tabs, nested cards, icon tiles, hairline
  borders with wide shadows, hard offset shadows, shape-built illustrations,
  clip-path contours, buried rasters, clipped children.
- **Color and decoration:** gradient text, AI palettes, cream palettes, gray on
  color, low contrast, dark glow, radial halos, radial spotlights, repeating
  stripes, grid backgrounds.
- **Motion and copy:** bounce easing, pulsing dots, blinking cursors, marquees,
  em-dash overuse, marketing buzzwords, aphoristic cadence, theater phrases,
  broken images, script errors.
- **Type:** overused fonts, flat hierarchy, italic serif display, oversized
  headings, crushed tracking, tiny text, undersized UI text, all-caps body,
  wide tracking, overflow.
- **Type and rhythm:** eyebrow chips, kickers, numbered labels, line length,
  tight leading, skipped headings, heading rhythm, justified text, stragglers,
  unbalanced headings, repeated text.
- **Layout and system:** monotonous spacing, hidden content, edge-flush cards,
  text occlusion, first-viewport column overflow, cramped padding, body text at
  the viewport edge, and the four design-system checks.

The rules are deterministic. The judgment is not.

## 7. The questions we asked

### 7.1 Is the same skill duplicated?

Yes, in the repository tree. The duplication is a build output. One source
produces 21 provider copies. The copies are committed because installers read
the repository tree, not a build directory. The design logic is still one
source.

### 7.2 What do the Rust crates enforce?

They do not enforce a design. They enforce a law on extracted values. For
example, a side tab is a border on one side with a width and a color, on a
card. The crate reads the four border widths and colors. The law says when a
wide colored side border is a slop finding. The agent decides whether the card
earns it.

### 7.3 Does the skill need the crates?

The skill can run without the binary. The playbooks still teach the design
vocabulary. The checks still describe the evidence. The agent must then
reproduce the smallest script that gets the inputs. The skill must not pretend
that an unrun check passed.

The binary is the fast, faithful path. The check file is the fallback path.

### 7.4 How does motion work?

A live page changes over time. A single snapshot cannot prove a transition. The
engine reads the declared animation and transition values: timing functions,
durations, iteration counts, and keyframes. It flags a bounce or elastic
timing function. It flags a decorative pulse or blink when the element is not a
real live indicator.

The check file must say that motion over time needs a live surface. A static
file can only read the declaration.

### 7.5 How does a check reach the agent?

The engine writes a finding. The finding has the rule id, the selector, the
source file and line when known, a snippet, and the values. The hook or the
command returns the findings to the agent. The agent reads them with the
playbook and decides.

The engine does not call the model. The harness does.

### 7.6 Why keep Chrome open?

Starting Chrome and loading a page is the cost. A cold scan pays it once. Live
mode pays it once and then asks many questions. An edit that does not navigate
can re-run a check in place. This is why Live mode exists. It is not a claim
that a browser is cheap. It is a claim that the browser cost is amortized.

### 7.7 Is native precise?

No. Native iOS and Android have no browser scan in Impeccable. The native path
is a source read against the Human Interface Guidelines (HIG) and Material
Design 3. It can prove a declared size, color, font, or label. It cannot prove
a rendered pixel or a real tap target. The skill must say so.

### 7.8 What about the hook?

The hook runs on a source edit and on Stop. It is source-only. It has a short
budget: about 5 seconds per edit and 30 seconds on Stop. It does not start
Chrome. It returns immediate findings and defers the rest. This is why the hook
is not a full audit.

### 7.9 What is comp fidelity?

A comp is an approved visual. The engine measures it into a region spec. A build
is compared with the comp on structure, color, detail, and bands. A build phase
has a gate: hero, responsive, and plate. The gate stops a build that drifts
from the approved comp. The comp is a contract, not a suggestion.

### 7.10 Where are hit tests and occlusion?

The browser route can hit-test a point. It can read the top element at a point.
It can compare a text rectangle with the element that covers it. This is how
text occlusion is detected. A static file cannot do this.

### 7.11 Does the engine inject code into a deployed site?

No. The browser route injects the probe into a page the engine controls. The
live route is for a local checkout. The skill must never weaken a production
CSP or inject code into a deployed site to make Live mode work.

### 7.12 What did we reject?

- We do not copy the harness installers.
- We do not copy the release automation.
- We do not copy the account system.
- We do not copy the HTML parser. We name the library and the values to read.
- We do not copy the browser runtime. We state what the runtime must supply.
- We do not invent a threshold when the source has no threshold.

## 8. What the skill keeps

The skill keeps four things:

1. **The vocabulary.** The playbooks: craft floor, modes, platform rules,
   commands, and sub-agent roles.
2. **The laws.** One check file per rule, with inputs, extraction, evaluation,
   result, and limits.
3. **The image craft.** Raster operations, metrics, font matching, comp
   measurement, and asset production.
4. **The fallback.** If there is no runner, the check file is the specification
   for a small local script.

The skill does not keep the plumbing. The plumbing is not the design.

## 9. Open questions

- How should a checks runner expose a comp gate when the runner has no image
  support? The skill says to use `images/` and to return `unknown` if the image
  cannot be decoded.
- How should a native source check report a declared value that a modifier
  overrides at runtime? The skill says to report the declared value and mark
  the limit.
- Which checks have a different threshold in the text engine and the browser
  engine? The check files must name the difference. A `JS-PARITY` marker is the
  warning.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
