# Extract

Extract finds reusable patterns, components, and design tokens. It then pulls
them into the design system for systematic reuse.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/extract.md`.

## When to use

Use `extract` when the same pattern, value, or component appears three or more
times with the same intent and the project would keep them in sync better as
one shared version.

Do not use `extract` for a one-off. Premature abstraction is worse than
duplication. Do not use it to create a system from nothing. See the token files
for that.

## Where the design system lives

The design system record is `DESIGN.md` plus its sidecar. The format is not
repeated here. Read these before you extract:

- `../tokens/design-md.md`: the `DESIGN.md` format, the frontmatter schema, the
  eight sections, and the sidecar.
- `../tokens/establish.md`: how a system is scanned or seeded before it is
  extended.
- `../tokens/validation.md`: the four checks that compare code to the system.

Extraction adds to an existing system. If no system exists, read
`establish.md` first and record one before you extract.

## Step 1: Discover the design system

Find the design system, the component library, or the shared UI directory.
Understand its structure: component organization, naming conventions, design
token structure, and import and export conventions.

If no design system exists, do not create one yet. First learn the preferred
location and structure. Confirm them with the user.

## Step 2: Identify patterns

Look for extraction chances in the target area:

- **Repeated components.** Similar UI patterns used three or more times, such
  as buttons, cards, and inputs.
- **Hard-coded values.** Colors, spacing, typography, and shadows that should
  be tokens.
- **Inconsistent variations.** Several implementations of the same concept.
- **Composition patterns.** Layout or interaction patterns that repeat, such as
  form rows, toolbar groups, and empty states.
- **Type styles.** Repeated font size plus weight plus line height
  combinations.
- **Animation patterns.** Repeated easing, duration, or keyframe combinations.

Assess value. Only extract things used three or more times with the same
intent.

## Step 3: Plan the extraction

Make a systematic plan:

- **Components to extract.** Which UI elements become reusable components?
- **Tokens to create.** Which hard-coded values become design tokens?
- **Variants to support.** What variations does each component need?
- **Naming conventions.** Component names, token names, and prop names that
  match existing patterns.
- **Migration path.** How to refactor existing uses to consume the new shared
  versions.

Design systems grow incrementally. Extract what is clearly reusable now, not
everything that might someday be reusable.

## Step 4: Extract and enrich

Build improved, reusable versions:

- **Components.** A clear props API with sensible defaults, proper variants,
  accessibility built in, and documentation with usage examples.
- **Design tokens.** Clear naming, primitive versus semantic, proper hierarchy,
  and documentation of when to use each token.
- **Patterns.** When to use the pattern, code examples, and variations.

## Step 5: Migrate

Replace the existing uses with the new shared versions:

- **Find all instances.** Search for the patterns you extracted.
- **Replace systematically.** Update each use to consume the shared version.
- **Test thoroughly.** Ensure visual and functional parity.
- **Delete dead code.** Remove the old implementations.

## Step 6: Document

Update the design system documentation:

- Add new components to the component library.
- Document token usage and values.
- Add examples and guidelines.
- Update any component catalog.

## Avoid

- Do not extract a one-off, context-specific implementation without
  generalization.
- Do not create components so generic they are useless.
- Do not extract without considering the existing conventions.
- Do not skip proper types or prop documentation.
- Do not create tokens for every single value. Tokens must have semantic
  meaning.
- Do not extract things that differ in intent. Two buttons that look similar
  but serve different purposes stay separate.

## Evidence

Extraction is a source-level task. Verify parity with these checks after the
migration:

- `../checks/check-design-system-font.md`, `../checks/check-design-system-color.md`,
  `../checks/check-design-system-radius.md`, and
  `../checks/check-design-system-font-size.md`, which the token files in
  `../tokens/validation.md` define, confirm the migrated code still sits inside
  the system.

Run the detect verb on the changed targets to confirm no new finding came from
the migration:

```bash
"$LETS_DESIGN_RUNNER" detect --json <targets>
```

Visual parity is confirmed by a screenshot round before and after the change,
not by reading the code alone.

## Report shape

Return:

1. The tokens, components, and patterns extracted.
2. The new names and where they live.
3. The files migrated and the files deleted.
4. The checks run and their result.
5. Any use left in place and why.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/extract.md`.
