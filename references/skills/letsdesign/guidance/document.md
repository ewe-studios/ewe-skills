# Document

`document` writes a `DESIGN.md` file at the project root that records the
current visual design system, so new screens stay on brand.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`.

## When to use

- `new-work` found a coherent incumbent visual system but no `DESIGN.md`.
- The first implementation of a new world is complete and its provisional
  decisions need to be recorded.
- An existing `DESIGN.md` is stale. The design has drifted.
- A large redesign is coming and the current state must be captured first.

## Where the format lives

`DESIGN.md` has two layers: a YAML frontmatter with machine-readable tokens,
and a Markdown body with eight canonical sections. The frontmatter is
normative. The prose gives context.

The full format is not repeated here. Read these before you write:

- `../tokens/design-md.md`: the frontmatter schema, the eight sections, the
  sidecar, and the parsing rules.
- `../tokens/establish.md`: the full scan and seed procedure, step by step.
- `../tokens/validation.md`: the four checks that compare code to the system.

This playbook gives the decision rules. The token files give the format.

## The one absolute rule

If a `DESIGN.md` already exists, do not silently overwrite it. Show the user
the existing file first. Ask whether to refresh, overwrite, or merge. The one
exception is the first build on a seeded world: the choice is refresh, with no
question.

A file written from a catalog world keeps its `world: "<id>"` frontmatter line
and its `seededFrom` sidecar object. Copy both through every refresh.

## Two paths

- **Scan mode** is the default. The project has design tokens, components, or
  rendered output. Extract them, then confirm descriptive language. Use it when
  there is code to analyze.
- **Seed mode** is for a pre-implementation project. Ensure `PRODUCT.md`
  exists, then reuse the `new-work` visual-world workshop and write a
  directional seed. Re-run scan mode once there is code.

Decide by scanning first. If the scan finds no tokens, no component files, and
no rendered site, offer seed mode. Do not switch to it without saying so. The
`--seed` flag requests the world workshop, but it does not authorize replacing
coherent code. When an incumbent system exists, offer scan mode, or route an
explicit identity-replacement request through `new-work`.

## Scan mode

### Step 1: Find the design assets

Search the codebase in priority order. The full ordered list is in
`../tokens/establish.md`. In short:

1. CSS custom properties such as `--color-`, `--font-`, `--spacing-`,
   `--radius-`, `--shadow-`, `--ease-`, and `--duration-`.
2. A Tailwind configuration's `theme.extend` block.
3. CSS-in-JavaScript theme files.
4. Design token files such as `tokens.json` or a Style Dictionary output.
5. The component library.
6. The global stylesheet.
7. The rendered output, when a browser is available.

### Step 2: Auto-extract what can be auto-extracted

Build a structured draft from the discovered tokens. Group colors by role:
Primary, Secondary, Tertiary, and Neutral. Map type to a hierarchy of display,
headline, title, body, and label. Record the shadow vocabulary, the component
shape and states, the layout and spacing rhythm, and the radius and corner
language.

Stage the YAML frontmatter from these tokens. The exact rules, the eight
property limit for components, and the open scale keys are in
`../tokens/design-md.md`. Skip anything the project does not have. Empty scale
keys or fabricated tokens pollute the spec.

### Step 3: Ask for the qualitative language

These need creative input that cannot be auto-extracted. Ask in two structured
rounds of no more than three questions each, waiting between rounds:

- **Creative north star.** A single named metaphor for the whole system. Offer
  two or three options that honor the `PRODUCT.md` brand personality.
- **Overview voice.** Mood adjectives, the aesthetic philosophy in two or
  three sentences, and any confirmed visual anti-reference.
- **Color character.** Descriptive names for the extracted colors.
- **Elevation philosophy.** Flat, layered, or lifted. If shadows exist, is
  their role ambient or structural?
- **Component philosophy.** The feel of buttons, cards, and inputs in one
  phrase.

Carry a line from `PRODUCT.md` only when it is a durable brand commitment that
actually constrains the visual system. Page strategy and surface concepts do
not belong here.

### Step 4: Write DESIGN.md and the sidecar

Write the file with the staged frontmatter and the eight canonical sections in
order. Use the template and section content in `../tokens/design-md.md`.

Write the sidecar at `.workbenches/<workbench>/design/core/design.json` for
the values the frontmatter cannot hold: tonal ramps, shadows, motion,
breakpoints, full component HyperText Markup Language (HTML) and CSS snippets,
and the narrative. It extends the frontmatter. It does not duplicate it.
Regenerate it whenever you regenerate `DESIGN.md`.

### Step 5: Confirm and refine

Show the user the full `DESIGN.md`. Highlight the non-obvious creative choices:
descriptive color names, atmosphere language, and named rules. Mention that the
sidecar was written alongside it. Offer to revise a section, add a missed
component pattern, or adjust the atmosphere language.

## Seed mode

For projects with no visual system to extract yet. It produces a user-chosen
visual-world scaffold, not a fabricated token spec.

1. `PRODUCT.md` is the prerequisite. If it is missing, run `init.md` first.
2. If `PRODUCT.md` exists, load `new-work.md` and resolve visual authority.
   Run the create-or-replace world flow, then commit the world. Stop after the
   directional `DESIGN.md` seed and the surface brief. Do not implement.
3. Write the seed with the canonical section order. Lead with this marker:

```markdown
<!-- SEED: established with the user before implementation; re-run document once there is code to capture the actual tokens and components. -->
```

4. In seed mode: write `Overview`, `Colors`, `Typography`, `Layout`,
   `Elevation & Depth`, and `Shapes` from the chosen direction. Mark values the
   direction did not establish as `[to be resolved during implementation]`.
   Omit `Components` entirely. Write only the durable guardrails in
   `Do's and Don'ts`.
5. Write a minimal frontmatter with `name` and `description` only. Skip the
   sidecar. There is nothing to render yet.
6. Confirm, and tell the user to re-run `document` once there is code.

## Style guidelines

- Frontmatter first, prose second. Do not redefine a token value in two places.
- Carry only durable product constraints. Surface strategy stays in its
  surface brief.
- Match the eight sections in order. Omit a section that is irrelevant.
- Lead with a description, then the exact value in parentheses: "gently curved
  edges (8 px radius)", not "rounded-lg".
- Explain where and why a token is used, not only what it is.
- Use named rules: `**The [Name] Rule.** [short doctrine]`. Aim for one to
  three per section.
- Be decisive where evidence is decisive. Use soft language for provisional
  guidance.

## Pitfalls

- Do not paste raw CSS class names. Translate to descriptive language.
- Do not extract every token. Stop at what is actually reused.
- Do not invent components that do not exist.
- Do not overwrite an existing `DESIGN.md` without asking.
- Do not duplicate content from `PRODUCT.md`. `DESIGN.md` is strictly visual.
- Do not rename a canonical section even slightly. Tooling depends on the
  exact headings.
- Do not duplicate token values between the frontmatter and the prose.
- Do not add a top-level frontmatter group outside the schema. Motion,
  shadows, and breakpoints live in the sidecar.

## Evidence

After writing, validate the record with the four design-system checks defined
in `../tokens/validation.md`:

- `../checks/check-design-system-font.md`
- `../checks/check-design-system-color.md`
- `../checks/check-design-system-radius.md`
- `../checks/check-design-system-font-size.md`

Run the runner's tokens verb to confirm the record parses and the derived
files come out:

```bash
"$LETS_DESIGN_RUNNER" tokens
```

A `DESIGN.md` that does not parse, or a sidecar the runner marks stale, is not
done.

## Report shape

Return:

1. The paths written: `DESIGN.md` and
   `.workbenches/<workbench>/design/core/design.json`, or the seed alone.
2. The mode used and why.
3. The creative choices highlighted.
4. The validation result for each of the four checks.
5. For a seed, the one line telling the user to re-run after code exists.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`.
