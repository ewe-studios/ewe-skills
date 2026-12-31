# Tokens

This directory defines the design system record: how to write it, how to
establish it, what artifacts come from it, and how to validate it.

The design system record is not a palette file. It is the contract that keeps
new screens on brand. It has a normative Markdown document, a machine-readable
frontmatter, a sidecar for values the schema cannot hold, and a set of derived
artifacts for the code.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/extract.md`,
`crates/detect/src/design_system.rs`.

## The chain

```mermaid
flowchart TD
    P[PRODUCT.md: product truth] --> D[DESIGN.md: tokens and laws]
    D --> F[YAML frontmatter: normative tokens]
    D --> S[".workbenches/<workbench>/design/core/design.json: sidecar extensions"]
    F --> G[Generated code tokens]
    S --> G
    G --> C[Components and screens]
    C --> R[Checks: font, color, radius, size]
    R --> D
```

The arrow from a check back to `DESIGN.md` is the important one. A value that
is outside the system is either a code defect or a missing token. The agent
decides which. It does not weaken the check to hide the gap.

## The files

| File | Use |
|---|---|
| `design-md.md` | The `DESIGN.md` format: frontmatter schema, eight sections, sidecar, and parsing rules. |
| `establish.md` | The procedure to scan or seed a system, ask the qualitative questions, and freeze it. |
| `artifacts.md` | Every artifact from the system: normative, derived, evidence, and which one wins. |
| `validation.md` | The four design-system checks, their tolerances, and the drift loop. |
| `example.md` | One small complete example from `DESIGN.md` to generated Cascading Style Sheets (CSS). |

## What is normative

| Artifact | Role |
|---|---|
| `DESIGN.md` frontmatter | Normative for token values. |
| `DESIGN.md` prose | Normative for intent, named rules, and do and do not lists. |
| `.workbenches/<workbench>/design/core/design.json` | Normative for extensions: tonal ramps, shadows, motion, breakpoints, component snippets, narrative. It extends the frontmatter. It does not repeat it. |
| Generated CSS, JSON, Tailwind, or theme files | Derived. Regenerate them from `DESIGN.md`. Do not hand-edit them. |
| Component code | A consumer. It can drift. The checks find the drift. |
| Screenshots and comps | Evidence. They show what the code made. They do not define the system. |

One value has one home. If a color is in `colors.signal`, do not write a
different hex for it in prose or in a generated file.

## When to establish

- A new surface needs a visual world. Use seed mode.
- A coherent interface exists but has no `DESIGN.md`. Use scan mode.
- The first implementation of a new world is complete. Record the provisional
  decisions before they harden.
- An existing `DESIGN.md` is stale. Refresh it against the code and the live
  page.
- A large redesign needs the current state as a reference.

Do not write `DESIGN.md` during product discovery. `PRODUCT.md` comes first.
Product truth explains why the world fits. It does not supply visual tokens.

Create design files only when the user indicates a design is needed. Store
core files in `.workbenches/<workbench>/design/core/`. Store shared pages in
`.workbenches/<workbench>/design/screens/pages/<page-key>/`. Store story
verification evidence in
`stories/<xx-story>/design/screens/evidence/<page-key>/`.

## How the checks use it

The runner looks for `DESIGN.md` from the target directory upward. It accepts
the names `DESIGN.md`, `Design.md`, and `design.md`. It stops at a project
boundary: `.git`, `package.json`, or `.impeccable`. If it finds no file at the
root, it tries `.agents/context/` and `docs/`.

The runner reads four allowlists:

1. Fonts from the frontmatter `typography.*.fontFamily`.
2. Font sizes from the frontmatter `typography.*.fontSize`.
3. Colors from the frontmatter `colors.*` and the sidecar `colorMeta`.
4. Radii from the frontmatter `rounded.*` and the sidecar `rounded`.

`check-design-system-font`, `check-design-system-color`,
`check-design-system-radius`, and `check-design-system-font-size` use these
lists. The exact tolerances are in `validation.md`.

If no `DESIGN.md` exists, the checks are not applicable. They do not prove a
pass. Say that the project has no system to compare against.

## Non-negotiables

- The frontmatter is the source of truth for token values.
- Prose gives context and named rules. It does not redefine a value.
- Do not invent a token the project does not use.
- Do not add a top-level frontmatter group outside the schema. Put motion,
  shadows, and breakpoints in the sidecar.
- Do not overwrite an existing `DESIGN.md` without asking.
- A generated file carries a header that names `DESIGN.md` as its source.
- A check finding is evidence, not an order. Judge it in context.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/extract.md`,
`crates/detect/src/design_system.rs`.
