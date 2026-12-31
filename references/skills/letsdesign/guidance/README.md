# Guidance

This directory holds the design playbooks. They are extracted and adapted from
Impeccable, https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul
Bakaus. The playbooks keep Impeccable's design laws and procedures. The binary
calls are rewritten for a generic checks runner.

## The checks runner

The playbooks call a **checks runner**: a binary or command that gets facts
from a target and returns JSON. It is not one specific product. Set it once:

```bash
export LETS_DESIGN_RUNNER="/path/to/your/checks-runner"
```

Where an Impeccable playbook calls the Impeccable binary, this skill says:

```bash
"$LETS_DESIGN_RUNNER" <verb> [args]
```

The skill command names stay the same: `bolder`, `quieter`, `critique`,
`audit`, `live`, `generate`, and so on. The runner is the tool that supplies
the facts. The playbook is the policy.

### The runner verbs

| Verb | Purpose |
|---|---|
| `context` | Read `PRODUCT.md`, `DESIGN.md`, the surface brief, and the target. |
| `tokens` | Read `DESIGN.md` and emit the derived token files. |
| `detect` | Scan a file, directory, URL, or running page. Return `CheckResult[]`. |
| `audit` | Return the technical evidence for an audit. |
| `critique` | Return the deterministic half of a critique. |
| `live` | Start the live variant loop. |
| `generate` | Produce variants of a named element. |
| `comp-spec` | Measure an approved comp into a region spec. |
| `comp-diff` | Compare a build or plate with the comp. |
| `font-match` | Rank font candidates for a comp region. |
| `build-phase` | Advance the comp-led build state machine. |
| `pin` | Create a shortcut for one command. |
| `doctor` | Report stale context, config, and hooks. |

If the runner does not implement a verb, the playbook must say which check
files replace it. A verb that returns no data is not a pass.

A playbook may also name `concept-seed`, `surface-brief`, `audit-storage`,
`embed-prompt`, or `hooks`. A runner may implement them. If it does not, use
the local procedure or the matching check file. Do not invent a result for a
missing verb.

For the browser snapshot route, read `../tools/inbrowser_extraction.md`. It
explains the plain JavaScript probe that reads the page without running
WebAssembly (WASM) beside it.

### If no runner is provided

Do not stop the whole design session. The playbooks can still guide the
thinking. For evidence, use the matching file in `../checks/`:

1. Read the check file.
2. Write the smallest local script or query that gets the inputs.
3. Run it and record the command and output.
4. If the input is unavailable, report `unknown` and say what is missing.

A check file is the fallback specification. It does not promise that the
environment has a live browser or a device.

## The playbooks

### The design system record

The playbooks that write, establish, and validate `DESIGN.md` are in
`../tokens/`. Read `../tokens/establish.md` before a new visual world and
`../tokens/validation.md` before a token change.

### Core

| File | Use |
|---|---|
| `craft-floor.md` | The quality floor and the absolute bans. Load before any UI edit. |
| `new-work.md` | A new surface or a replacement visual world. |
| `routing.md` | The no-argument menu and the command selection. |
| `init.md` | Write `PRODUCT.md`. |
| `document.md` | Write `DESIGN.md`. |
| `extract.md` | Pull repeated patterns into the design system. |
| `shape.md` | Plan the UX before code. |
| `visualize.md` | The comp and visual exploration procedure. |
| `region-map.md` | The measured region map for a comp. |
| `component-review.md` | The plan and asset review. |
| `live-setup.md` | The framework setup for Live mode. |
| `doctor.md` | Repair stale context and configuration. |
| `hooks.md` | The design hook administration. |
| `cdp.md` | How the runner drives Chrome over the Chrome DevTools Protocol (CDP), and how it takes screenshots. |
| `mobile-extraction.md` | How to read design facts from iOS, Android, React Native, and Flutter. |

### Modes and platform

| File | Use |
|---|---|
| `mode-persuade.md` | The Persuade and Experience direction and comp rules. |
| `mode-operate.md` | The Operate rules. |
| `mode-read.md` | The Read rules. |
| `operate.md` | Deeper Operate and Read guidance. |
| `ios.md` | Apple Human Interface Guidelines, distilled. |
| `android.md` | Material Design 3, distilled. |
| `audit.native.md` | The native audit. |
| `adapt.native.md` | The native adaptation. |

### Commands

`bolder`, `quieter`, `distill`, `colorize`, `typeset`, `layout`, `animate`,
`delight`, `overdrive`, `clarify`, `harden`, `onboard`, `optimize`, `adapt`,
`polish`, `critique`, `audit`, `live`, `generate`, and `craft`.

One file per command. The file states the purpose, the target, the invariants,
the procedure, the evidence, and the report shape.

### Sub-agent roles

| File | Role |
|---|---|
| `agents/asset_producer.md` | Produce clean raster assets from an approved comp. |
| `agents/documenter.md` | Record `DESIGN.md` from the shipped artifact. |
| `agents/finish_reviewer.md` | Review a finished build against its contract and comp. |
| `agents/manual_edit_applier.md` | Apply a leased Live manual-edit batch. |

The roles are prompts, not binaries. Keep the role boundaries and the
read-only rules. The file names are generic. Each file keeps the Impeccable
attribution for the role it adapts.

## What is not copied

The Impeccable `skill/scripts` directory holds the launcher, the engine
version, the page JavaScript, and the command metadata. This skill does not
copy the launcher or the page runtime. It copies only the guidance that has
design value:

- the command procedures,
- the craft floor,
- the mode and platform rules,
- the sub-agent roles,
- the command metadata as a reference table.

The checks runner supplies the facts. The page JavaScript is a runner
implementation detail, not guidance.

## How to use

1. Read this file.
2. Read `../SKILL.md` for the process.
3. Load the one playbook the request needs.
4. Load `craft-floor.md` before an edit.
5. Run the checks that the playbook names.
6. Judge the evidence in context.
7. Edit the source.
8. Re-run the checks.

Do not give an agent every playbook. A short list of the right files is better
than a long list.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Keep this notice in every derived file.
