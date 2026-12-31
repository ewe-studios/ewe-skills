---
name: letsdesign
description: "Design, review, and improve frontend interfaces with a shared design vocabulary, deterministic checks, and an evidence loop. Use for new UI, redesign, critique, audit, polish, typography, color, layout, motion, live iteration, image and comp work, or capturing a design system."
approved: Yes
created: 2026-12-06
license: "Apache-2.0"
metadata:
  author: "Main Agent"
  version: "1.0"
  last_updated: "2026-12-06"
  tags: [design, frontend, checks, review, browser, mobile, images]
tools: []
files:
  - checks/README.md: "The check contract, the common JSON shape, and the fallback method."
  - checks/index.md: "All 62 checks, grouped by category."
  - checks/_template.md: "The template for one check file."
  - checks/validate-self-contained.py: "The deterministic check for embedded source, portable algorithm, and runnable fallback."
  - guidance/README.md: "The design playbooks and the checks-runner contract."
  - guidance/cdp.md: "How the runner drives Chrome over the Chrome DevTools Protocol (CDP) and takes screenshots."
  - guidance/mobile-extraction.md: "How to read design facts from iOS, Android, React Native, and Flutter."
  - tokens/README.md: "The design system record, its artifacts, and its validation."
  - tools/inbrowser_extraction.md: "The plain JavaScript page probe that returns the snapshot the rules run on."
  - browser/README.md: "The browser bundle order, the two routes, and the file map."
  - images/README.md: "Image processing, comparison, font matching, and asset production."
  - images/screenshots.md: "Browser capture: viewport, clip, full page, stitched, and element shots."
  - NOTICE: "The Impeccable attribution and the Apache-2.0 source notice."
  - scratchpad/impeccable-session-notes.md: "The source study behind this skill."
---

# Lets Design

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> The check rules, design guidance, and image methods come from that source.
> The text is rewritten for a generic checks runner. Keep this notice in every
> derived file.

The thesis: design work needs two things. It needs a shared design vocabulary,
and it needs evidence. The vocabulary lives in `guidance/`. The evidence lives
in `checks/` and `images/`. You supply the judgment.

This skill gives you the same process as Impeccable:

1. Read the project context.
2. Route the request to a playbook.
3. Load the craft floor before any edit.
4. Gather evidence with the checks runner.
5. Judge the evidence in context.
6. Edit the source.
7. Re-run the checks and verify.

## Storage rule

- Never store a `design.json` sidecar under `.impeccable/`.
- Store core files in `.workbenches/<workbench>/design/core/` and shared pages in `.workbenches/<workbench>/design/screens/pages/<page-key>/`.
- Store visual references and screenshots beside the design Markdown file or in `.workbenches/<workbench>/design/references/`, and embed them with relative image links in design Markdown.
- Store story verification evidence in `stories/<xx-story>/design/screens/evidence/<page-key>/`. Create no design files unless the user indicates a design is needed.
- When requested, turn each agreed rule, guideline, and visual standard into a runnable check under workbench or story `checks/<xx-check>/`. Use [checks/README.md](../../references/skills/letsdesign/checks/README.md) and [checks/index.md](../../references/skills/letsdesign/checks/index.md) for check guidance.
- Related `ewe_platform` projects also build dedicated tooling for stronger control and inspection capabilities.

## 1. Context

Run the checks runner's `context` verb once per session:

```bash
"$LETS_DESIGN_RUNNER" context --target <path>
```

If you do not have a runner, read the existing project files directly:
`PRODUCT.md`, `DESIGN.md`, `.impeccable/config.json`, and the surface brief.
Do not invent missing context. If the project has no product truth, run the
`init` playbook in `guidance/init.md` first.

If the project has no `DESIGN.md`, read `tokens/establish.md` before any
visual work. The established system is the contract that keeps later screens
on brand. If a system exists, read `tokens/validation.md` before you change a
token.

## 2. Route

Load one playbook from `guidance/`:

- An explicit command: `guidance/<command>.md`.
- A new surface or a new visual world: `guidance/new-work.md`.
- A workflow question: `guidance/routing.md`.
- Otherwise: general design work, then the closest command.

The command set is in `guidance/README.md`. It mirrors Impeccable: `bolder`,
`quieter`, `distill`, `colorize`, `typeset`, `layout`, `animate`, `delight`,
`overdrive`, `clarify`, `adapt`, `optimize`, `onboard`, `harden`, `polish`,
`critique`, `audit`, `shape`, `init`, `document`, `extract`, `live`, and
`generate`.

## 3. The craft floor

Read `guidance/craft-floor.md` immediately before any UI edit. It holds the
quality floor, the absolute bans, and the checks no detector catches. Do not
load it for planning-only work.

## 4. Evidence: the checks runner

A **checks runner** is a binary or command that takes a target and returns
check results as JSON. You do not have to use one specific tool. You may give
the agent any runner that implements the contract in `checks/README.md`.

For a browser target, read `guidance/cdp.md` before you write a driver. For a
screenshot, read `images/screenshots.md`. For a page probe, read
`browser/README.md` and `tools/inbrowser_extraction.md`. For a native target,
read `guidance/mobile-extraction.md`.

Set the runner once:

```bash
export LETS_DESIGN_RUNNER="/path/to/your/checks-runner"
```

The runner must implement these verbs:

| Verb | Purpose | Returns |
|---|---|---|
| `context` | Read project context. | Context JSON. |
| `tokens` | Read `DESIGN.md` and emit derived token files. | Token JSON. |
| `detect` | Scan a file, directory, URL, or running page. | `CheckResult[]`. |
| `audit` | Produce technical evidence for an audit. | Audit JSON. |
| `critique` | Produce the deterministic half of a critique. | Critique evidence JSON. |
| `live` | Start the live variant loop. | Session JSON. |
| `comp` | Measure a comp, a build, or a plate. | Comp JSON. |

If `LETS_DESIGN_RUNNER` is set, use it. Do not reimplement a check that the
runner already runs. A playbook may name more verbs, such as `concept-seed`,
`surface-brief`, `audit-storage`, `embed-prompt`, or `hooks`. A runner may
implement them. If it does not, use the local procedure or the matching check
file.

### If no runner is provided

Do not fail the whole session. Do this instead:

1. Read `checks/check-<id>.md` for the check you need.
2. Write the smallest local script or query that gets the inputs the check
   file names. Use the libraries and methods the check file recommends.
3. Run the check on the target. Record the exact command and output.
4. If the check needs an input this environment cannot supply, such as a live
   browser, a device, or an image, stop and ask for a runner or the artifact.
   Do not invent a value.

A check file is a specification, not a promise that the environment has every
input. The check file states what it needs and what it cannot prove.

## 5. Judge

The runner returns evidence. It does not decide the design. You do.

- Verify each finding in context. A rule can be a false positive.
- Separate deterministic findings from visual judgment.
- Honor the brief. A pinned world overrides a category default.
- Discard a finding the brief earns, but say why.
- Rank what to fix: blocking, major, minor, polish.

The `critique` and `audit` playbooks define the report shape and the
sub-agent gates.

## 6. Edit

Edit the source, not the DOM. Keep the incumbent identity for a refinement.
A redesign replaces the visual world, not only its symptoms. Read the
playbook for the command and follow its edit rules.

Never weaken a production Content Security Policy (CSP) or inject code into a
deployed site to make Live mode work. Live mode is for a local checkout.

## 7. Verify

Re-run the checks that the edit can change. Compare the new result with the
old one. Use the [interaction and performance report](../../references/skills/letsdesign/guidance/interaction-and-performance.md) for user impact.
Use [Lets Improve](../letsimprove/SKILL.md) to investigate a measured problem and verify an improvement. If a check needs a rendered page, run it in the browser surface. If
the environment has no browser, say which check did not run. An unrun check is
not a pass.

For every visual comparison against a reference image, enforce the visual parity gate:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Fail any capture automatically by default when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

Before you call the skill done, run:

```bash
python3 checks/validate-self-contained.py
```

It fails when a check file does not embed its source, does not give a portable
algorithm, or does not give a runnable fallback.

## Directory map

```text
letsdesign/
├── SKILL.md
├── checks/
│   ├── README.md          the contract, the JSON shape, the surfaces
│   ├── index.md           every check, grouped
│   ├── _template.md       one check file
│   ├── validate-self-contained.py  the deterministic self-contained check
│   └── check-<id>.md      one file per check
├── guidance/
│   ├── README.md          the playbooks and the runner contract
│   ├── craft-floor.md     the quality floor
│   ├── new-work.md        a new surface or visual world
│   ├── routing.md         the command menu
│   ├── init.md            PRODUCT.md
│   ├── document.md        DESIGN.md
│   ├── cdp.md             CDP driving and screenshots
│   ├── mobile-extraction.md  native source and runtime facts
│   ├── <command>.md       one playbook per command
│   └── agents/            the sub-agent roles
├── tokens/
│   ├── README.md          the system record and its artifacts
│   ├── design-md.md       the DESIGN.md format and sidecar
│   ├── establish.md       scan or seed the system
│   ├── artifacts.md       normative, derived, and evidence files
│   ├── validation.md      the four design-system checks
│   └── example.md         one system end to end
├── tools/
│   └── inbrowser_extraction.md  the plain-JavaScript page probe
├── browser/
│   ├── README.md          bundle order and the two routes
│   ├── natives.md         built-in capture and stash
│   ├── probe.md           handle registry and on-demand DOM API
│   ├── snapshot.md        the snapshot producer and its channels
│   ├── visual.md          visual-contrast sampling
│   ├── scan.md            in-page scan API and WASM bridge
│   ├── offscreen.md       extension offscreen protocol
│   ├── overlay.md         outlines, labels, and banner
│   └── live.md            the live driver
├── images/
│   ├── README.md
│   ├── raster.md          decode, crop, resize, blit
│   ├── metrics.md         similarity, color, detail
│   ├── fonts.md           fingerprint and match
│   ├── comp.md            spec, diff, gates
│   ├── production.md      plates and asset craft
│   └── screenshots.md     browser capture
└── scratchpad/
    ├── impeccable-session-notes.md
    └── check-inventory.md
```

## Surfaces

A check is only as good as the evidence its surface can supply.

| Surface | What it can prove | What it cannot prove |
|---|---|---|
| Live server | The HyperText Transfer Protocol (HTTP) response, linked Cascading Style Sheets (CSS), and source. | Rendered layout, computed style, pixels. |
| Live browser | The Document Object Model (DOM), computed style, layout rectangles, hit tests, and pixels. | Source intent, state behind a login, motion over time. |
| HTML or SVG file | The parsed document, the author cascade, structure, and text. | Layout, real fonts, interaction state. |
| Swift or Kotlin source | Declared sizes, colors, fonts, modifiers, and accessibility labels. | Rendered pixels, real tap-target sizes, runtime layout. |
| React Native or Flutter | Declared styles, components, and accessibility. | Rendered pixels, gestures, platform rendering. |

Every check file has a section for each surface. If a check does not apply to
a surface, the file says so and gives the reason. Do not force a desktop rule
onto a native screen.

## Modes and platform

Four modes name what the visitor's success looks like: **Persuade** (the
visitor decides and acts), **Operate** (the visitor completes a task), **Read**
(the visitor understands something), and **Experience** (the visitor is inside
the work). Choose the mode from the requested surface, not the product.

The platform is `web`, `ios`, `android`, or `adaptive`. A native platform uses
`guidance/ios.md`, `guidance/android.md`, `guidance/audit.native.md`,
`guidance/adapt.native.md`, and `guidance/mobile-extraction.md`. The web checks
and Live mode do not apply to native code. A source read proves a declared
value. It does not prove a rendered pixel or a real tap target.

## Non-negotiables

- The brief wins. A pinned aesthetic overrides a category default.
- Refinement preserves. A redesign replaces.
- Do not invent evidence. If a check cannot run, say so.
- Do not turn a check's advisory into a failure.
- Do not report a finding you did not verify in context.
- Do not edit a generated file or a dependency.
- Do not add attribution to the user's work. This skill's attribution is for
  the skill files, not for the user's site.

## Licensing

This skill is derived from Impeccable, Apache-2.0. The original copyright is
Paul Bakaus. The source is https://github.com/pbakaus/impeccable. Each check
file names the source path it came from. If you redistribute this skill, keep
this notice and the `NOTICE` file.
