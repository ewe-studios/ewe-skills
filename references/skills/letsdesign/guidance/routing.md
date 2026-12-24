# Routing

Routing picks the right playbook when the user asks "what should I do?" It
gives advice and does not run a command on its own.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/routing.md`.

## When to use

Use this when the user invokes the skill with no argument, or asks a workflow
question. Give advice without executing commands. The menu below is only for
bare invocations.

Do not use this when the user names a command. Load that command's playbook
instead. When the user also asks you to execute, follow that request.

## The context-aware menu

Make the menu context-aware instead of static.

Run the checks runner's context verb once per session:

```bash
"$LETS_DESIGN_RUNNER" context --target <path>
```

If that reported no `PRODUCT.md`, the project has no captured context yet.
Lead the menu with the `init` playbook as the top recommendation, with one
line on why. Still show the rest of the menu below. Do not jump into `init`
without telling the user.

Otherwise run the runner's signals verb once and read its JSON:

```bash
"$LETS_DESIGN_RUNNER" signals
```

Then lead with the 2 to 3 highest-value next commands, each with a one-line
reason pulled from the signals. Follow with the full menu, the command table
grouped by category. Never auto-run a command. The recommendation is a
suggestion the user confirms.

## Reason over the signals

There is no score to obey. Reason over these facts:

- `setup.hasDesign` is false while `setup.hasCode` is true: recommend
  `document`, to capture the visual system.
- `critique.latest` is null: the project has never been critiqued. For a
  set-up project with a real surface, offer the `critique` command.
- `critique.latest` has a low score or non-zero priority 0 or priority 1
  findings: recommend `polish`. It reads that snapshot as its backlog.
- `git.changedFiles` points at one surface: scope `audit` or `polish` to those
  files and name them.
- `devServer.running` is true: `live` is available for in-browser iteration,
  and `generate` for one-shot variant runs on a named element. If false, do
  not lead with either. `live`, `generate`, and the bundled detect pass are
  web-only. If `setup.platform` is `ios`, `android`, or `adaptive`, do not
  lead with any of them. The browser overlay and the HyperText Markup Language
  (HTML) rule engine do not apply to native app code.
- Otherwise group by intent: build new, improve what is there, or iterate
  visually. Tailor the group to the current surface and `setup.platform`.

## Fold in the detect pass

If `scan.targets` is not empty and `setup.platform` is not a native platform,
run the detect verb once over the targets:

```bash
"$LETS_DESIGN_RUNNER" detect --json <targets>
```

The bundled detector reads HTML and Cascading Style Sheets (CSS) over local
files. Skip it for native projects. `scan.via` says what the targets are:
`git-changes`, `source-dir`, `html`, or `root`.

Fold the hits into your picks:

- Many quality or contrast hits: recommend `audit` or `polish`.
- One specific slop family: recommend the matching command. Gradient text or
  eyebrows point to `quieter` or `typeset`. A flat or gray palette points to
  `colorize`.

It is a real, current signal that beats guessing. If the detect pass errors or
the tree is large and slow, skip it and recommend the user run `audit`
themselves. Never block the suggestion on it.

## Keep it pointed

Give 2 to 3 pointed picks with the exact command to type. The menu stays the
fallback. The recommendation is the lead.

## Report shape

Return:

1. The 2 to 3 recommended commands, each with one reason.
2. The full menu grouped by category.
3. One line on any signal you could not read.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/routing.md`.
