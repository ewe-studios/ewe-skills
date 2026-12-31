# Hooks

`hooks` describes the design detector hook and how the agent answers its
findings. The hook is a source-level detector that runs on each edit of a
design file.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/hooks.md`.

## When to use

Use this when the hook reports a finding, when the user asks about an ignore,
or when a finding needs triage. The hook is source-only and the per-edit pass
is a short budget.

Do not use this to install or update the hook. That is harness work, not
design work. Do not use this to review a whole page. The deep pass and the
`audit` and `critique` playbooks do that.

## What the hook does

The hook runs the detector on direct file edits to design-relevant files:
`.tsx`, `.jsx`, `.html`, `.vue`, `.svelte`, `.astro`, `.css`, `.scss`,
`.sass`, `.less`, `.ts`, and `.js`. After an edit it pushes a short reminder
into the agent's context.

The detector rules run in two tiers:

- **Per-edit tier.** Mechanical, unambiguous problems worth interrupting an
  edit for: broken images, overflowing content, contrast and legibility
  failures, gradient text, glow shadows, and design-system drift.
- **Deep pass.** Everything else, copy cadence, palette and typography taste,
  and layout rhythm. It runs once at the end over every UI file touched in the
  session, deduplicated against what the per-edit pass already reported. A
  session with nothing left to report stops silently.

The hook is a source-level detector. It reads HyperText Markup Language (HTML)
and Cascading Style Sheets (CSS). It has no verdict on native app code. Plain
`.ts` and `.js` files are scanned but stay quiet unless the detector finds
something.

The reflexes no scanner catches live in `craft-floor.md`. That file applies
whether or not a hook is wired.

## Configuration

The hook reads its settings from the project config under a `hook` key and the
shared detector ignores under a `detector` key.

- `hook.enabled: false` turns the hook off.
- `hook.quiet: true` silences the clean and pending acknowledgements.
- `hook.perEditRules: "all"` restores the full rule set on every edit.
- `detector.ignoreRules` holds rule ids suppressed across the whole project.
- `detector.ignoreFiles` holds file globs suppressed for every rule.
- `detector.ignoreValues` holds rule-and-value suppressions.
- `detector.designSystem.enabled` toggles the design-system comparisons.
- `detector.extensions` adds server-side template extensions, one entry per
  extension, for example `{ "ext": ".blade.php", "engine": "html" }`.

The hook never blocks an edit. It emits a post-edit reminder. Disabling it
stops the reminders.

A manual detect pass uses the same ignore configuration by default. The raw
pass ignores project config:

```bash
"$LETS_DESIGN_RUNNER" detect --json <targets>
```

## Triage findings

The hook itself never writes ignore config. Every exception goes through the
runner's hooks verb. Triage each finding into one of three outcomes:

- **Real design problem.** Fix it. Never add an ignore to skip a fix or to push
  a blocked write through.
- **Confident false positive or sanctioned exception.** Persist the narrowest
  ignore yourself and disclose it in your reply. The bar is evidence you can
  name: an intentional demo or fixture, documentation of bad design, literal or
  domain-appropriate motion such as a ball that bounces, or a choice the user
  already confirmed. Put that evidence in the reason as `"<who decided:
  evidence>"`. Write "user confirmed" only when the user actually did.
- **Unsure.** Leave the finding standing and give the reason in one line. Ask
  the user only when you genuinely cannot decide.

Self-serve stops at `ignore-value`. `ignore-file` and `ignore-rule` silence too
much to add on your own judgment. Ask the user first.

## The exception actions

| Action | What it does |
|---|---|
| `ignore-rule <id>` | Suppress one rule across the whole project. For `overused-font`, needs `--all-values`. |
| `ignore-file <glob>` | Suppress every rule for the matching files. |
| `ignore-value <id> <value> [--shared] [--reason "..."]` | Suppress one rule-and-value pair in the shared config. |
| `ignore-value <id> <value> --local [--reason "..."]` | Suppress one pair in the private per-developer config. |
| `ignore-value <id> "*" --file <glob>` | Turn one rule off in the matching files only. A bare `"*"` with no `--file` is refused. |

The default scope is the shared config. Add `--local` only when the user
explicitly asks for a private exception.

Prefer the narrowest exception:

- If the finding line shows an `ignore-value <rule> <value>` pair, use it with
  your reason.
- For a value-specific finding such as `overused-font` or `bounce-easing`, use
  `ignore-value` for the specific value. Do not use `ignore-rule` for a
  specific value.
- If the finding has no value-specific form, such as `side-tab`, scope that one
  rule to the file. Run the detect verb on the file first to see what actually
  fires there.
- Reach for `ignore-file` only when the whole file is out of scope for design
  review: a fixture, a generated artifact, a deliberate slop demo.
- Use `ignore-rule` only when the user asks to suppress that whole rule across
  the project.

Example value-specific exception:

```bash
"$LETS_DESIGN_RUNNER" hooks ignore-value overused-font Inter --shared --reason "User confirmed Inter is intentional"
```

Example self-served exception, with the evidence named:

```bash
"$LETS_DESIGN_RUNNER" hooks ignore-value bounce-easing bounce-ball --shared --reason "Agent: literal ball-bounce animation, bounce easing is the subject"
```

Example one-rule-in-one-file exception:

```bash
"$LETS_DESIGN_RUNNER" hooks ignore-value design-system-font-size "*" --file "src/overlay/widget.js" --reason "Injected widget builds its own type scale; DESIGN.md's ramp describes the site"
```

Prefer config ignores. They keep suppressions in one reviewable place. Reach
for an inline comment only when the waiver must travel with a single file that
leaves the repo. The supported markers are `impeccable-disable <rule>` for a
whole file, and `impeccable-disable-line` or `impeccable-disable-next-line`
for one line, in any comment syntax, with an optional reason after `:` or `--`.

## Constraints

- Never modify the config by hand from this flow. Go through the hooks verb so
  writes stay validated. One exception: `detector.extensions` has no admin
  action, so edit that one field directly and leave the rest of the file
  untouched.
- The hook never blocks an edit.
- Never add an ignore to skip a fix.

## Evidence

Every finding maps to a check file. The rule id `X` maps to
`../checks/check-X.md`. The full list is grouped in `../checks/index.md`. Read
the check file to see what the rule measured and what it cannot prove. The
design-system findings map to `../checks/check-design-system-font.md`,
`../checks/check-design-system-color.md`,
`../checks/check-design-system-radius.md`, and
`../checks/check-design-system-font-size.md`, defined in
`../tokens/validation.md`.

## Report shape

Return:

1. The finding, the rule id, and the triage outcome.
2. For a fix, the change made and the re-run result.
3. For an ignore, the exact command, the reason with `"<who decided:
   evidence>"`, and that it was disclosed.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/hooks.md`.
