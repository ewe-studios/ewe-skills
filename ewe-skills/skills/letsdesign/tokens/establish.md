# Establish the system

This file is the procedure that turns a product and a codebase into a design
system record. It has two paths: scan an existing system, or seed a new one.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/init.md`.

## Step 0: Confirm the prerequisite

`PRODUCT.md` must exist before a visual system is recorded. It holds the
users, the product purpose, the platform, the constraints, and the brand
commitments.

If `PRODUCT.md` is missing, use `../guidance/init.md` first. Do not infer a
visual world from a product name alone.

## Step 1: Choose the path

```mermaid
flowchart TD
    A[Target] --> B{Code or rendered page?}
    B -->|Yes| S[Scan mode]
    B -->|No| P[PRODUCT.md exists?]
    P -->|No| I[Init playbook]
    P -->|Yes| W[Visual-world workshop]
    W --> E[Seed DESIGN.md]
    E --> R[Re-run scan after first build]
```

- **Scan mode:** the project has tokens, components, or a rendered page.
- **Seed mode:** the project is before implementation.

Scan first. If the scan finds no tokens, no component files, and no rendered
site, offer seed mode. Do not switch to it without saying so.

## Step 2: Find the evidence

Read the assets in this order:

| Order | Source | What to read |
|---|---|---|
| 1 | CSS custom properties | `--color-`, `--font-`, `--spacing-`, `--radius-`, `--shadow-`, `--ease-`, `--duration-` |
| 2 | Tailwind configuration | `theme.extend` for colors, font families, spacing, radii, shadows |
| 3 | CSS-in-JS theme | styled-components, emotion, vanilla-extract, stitches |
| 4 | Token files | `tokens.json`, `design-tokens.json`, Style Dictionary, W3C tokens |
| 5 | Components | Button, card, input, navigation, dialog, and their variants |
| 6 | Global stylesheet | Base typography, color, and layout |
| 7 | Rendered page | Computed style of `body`, `h1`, `a`, `button`, `.card` |

Record the file and the line for each value. A value without a source is a
guess. Do not write a guess into the system.

The rendered page catches values that the tokens miss. Use the browser surface
for it. Read `../guidance/cdp.md` for the driver procedure.

## Step 3: Extract the token classes

Build a draft. Extract only values that are reused or that carry a role.

- **Colors:** group into Primary, Secondary, Tertiary, and Neutral. If the
  project has one accent, write Primary and Neutral only. Do not invent the
  other roles.
- **Typography:** map the observed sizes and weights to Display, Headline,
  Title, Body, and Label. Record the family stack and the scale ratio.
- **Elevation:** catalogue the shadow vocabulary. A flat system with tonal
  layering is a valid answer. State it.
- **Shapes:** radius, border, clipping, and recurring geometry.
- **Layout and spacing:** grid, container, breakpoints, rhythm, and density.
- **Components:** shape, color assignment, hover and focus treatment, and
  internal padding for each common component.

Stop at what is reused. A value used once is not a system token.

## Step 4: Ask the qualitative questions

Some facts cannot be extracted. Ask the user in two rounds of no more than
three questions each. Wait for the answers between rounds.

Round one:

1. What is the creative direction, as one named metaphor?
2. What is the visual mood in two or three sentences?
3. What visual reference or anti-reference is binding?

Round two, only when needed:

1. What character do the main colors have? Offer two or three descriptive
   names for each key color.
2. Is depth flat, layered, or lifted?
3. How should the main components feel: for example "tactile and confident"
   or "refined and restrained"?

Treat an answer as confirmed only when the user gives it. A recommendation is
not an answer. If nobody can answer, label the inferred fact in the file and
say so in your reply.

## Step 5: Stage the frontmatter

Draft the YAML before you write the file.

- One color entry per extracted color. Use a descriptive key.
- One typography entry per role. Include only the properties the project has.
- The radius and spacing steps the project uses.
- One component entry per variant. Reference primitives with
  `{colors.name}` and `{rounded.name}`.
- Nothing the project does not use.

Do not add `motion`, `shadows`, or `breakpoints` at the top level. They go in
the sidecar.

## Step 6: Write `DESIGN.md`

Write the frontmatter first. Then write the eight sections in order. Omit a
section that has no content. The exact format is in `design-md.md`.

The prose does four jobs:

1. It names the creative direction.
2. It explains where and why each token is used.
3. It states the named rules.
4. It lists concrete do and do not items.

Do not restate a token value with a different value. The frontmatter wins.

## Step 7: Write the sidecar

Create design files only when the user indicates a design is needed. Store core
files in
`.workbenches/<workbench>/design/core/{design.json,design.md,theme.json,tokens.json,style.md,direction.md,principles.md}`.
Store shared pages in
`.workbenches/<workbench>/design/screens/pages/<page-key>/`. Store story
verification evidence in
`stories/<xx-story>/design/screens/evidence/<page-key>/`.

Write `.workbenches/<workbench>/design/core/design.json` for the values the
frontmatter cannot hold:

- color metadata and tonal ramps,
- shadow tokens,
- motion tokens,
- breakpoints,
- 5 to 10 self-contained component snippets,
- the narrative copied from `DESIGN.md`.

The schema is in `design-md.md`. Regenerate the sidecar when you regenerate
`DESIGN.md`.

## Step 8: Validate before you freeze

Run the four design-system checks on a sample of the code and the rendered
page:

```bash
"$LETS_DESIGN_RUNNER" detect --check design-system-font --target <target>
"$LETS_DESIGN_RUNNER" detect --check design-system-color --target <target>
"$LETS_DESIGN_RUNNER" detect --check design-system-radius --target <target>
"$LETS_DESIGN_RUNNER" detect --check design-system-font-size --target <target>
```

If there is no runner, use the matching files in `../checks/` to reproduce the
smallest query. The tolerances are in `validation.md`.

Every finding is one of two things:

1. **A code defect:** the code uses a value the system does not allow. Fix the
   code.
2. **A missing token:** the system is incomplete. Add the token only after the
   user approves it, then regenerate the sidecar and the derived files.

Do not widen a tolerance to hide a finding.

## Step 9: Freeze and record

Show the user the full `DESIGN.md` and the sidecar summary. Highlight the
non-obvious choices: the descriptive color names, the named rules, and the
depth model.

Then do this:

1. Record the file set to commit: `PRODUCT.md`, `DESIGN.md`,
   `.workbenches/<workbench>/design/core/design.json`, the generated token
   files, and the surface briefs.
2. Tell the user which files are derived and must not be hand-edited.
3. State the next action: build a surface, refresh the system, or run a
   critique.

## Drift

A system drifts in three ways:

- The code adds a value that is not in `DESIGN.md`.
- `DESIGN.md` changes and the sidecar or the generated files do not.
- The rendered page differs from both.

The checks find the first. The sidecar timestamp finds the second. The browser
surface finds the third. Run the loop again when any of them fires.

## Embedded source

How the runner reads the frontmatter and the sidecar back into the four
allowlists. The path and the line range name the source. The `add_*` helpers
are summarized below the code; the parser and the discovery are in
`design-md.md`.

```rust
// crates/detect/src/design_system.rs:1099-1127 — normalize_design_system
pub fn normalize_design_system(
    frontmatter: Option<&Map<String, Value>>,
    sidecar: Option<&Value>,
    source_path: Option<&str>,
    sidecar_path: Option<&str>,
    md_newer_than_json: bool,
) -> DesignSystem {
    let empty = Map::new();
    let frontmatter = frontmatter.unwrap_or(&empty);
    let mut out = DesignSystem {
        present: true,
        source_path: source_path.map(|s| s.to_string()),
        sidecar_path: sidecar_path.map(|s| s.to_string()),
        md_newer_than_json,
        ..Default::default()
    };
    add_typography_fonts(&mut out, frontmatter.get("typography"));
    add_typography_sizes(&mut out, frontmatter.get("typography"));
    add_color_object(&mut out, frontmatter.get("colors"), "colors");
    add_sidecar_colors(&mut out, sidecar);
    add_rounded_scale(&mut out, frontmatter.get("rounded"));
    add_sidecar_radii(&mut out, sidecar);
    add_sidecar_shadows(&mut out, sidecar);
    out.has_fonts = !out.allowed_fonts.is_empty();
    out.has_colors = !out.allowed_color_keys.is_empty();
    out.has_radii = !out.allowed_radii.is_empty();
    out.has_font_sizes = out.allowed_font_sizes.iter().any(|e| !e.fluid);
    out
}
```

```rust
// crates/detect/src/design_system.rs:1137-1155 — load_design_system_for_cwd
pub fn load_design_system_for_cwd(cwd: &str) -> Option<DesignSystem> {
    let md = resolve_design_md_path(cwd)?;
    let md_stat = mtime_ms(&md.path);
    let text = read_text(&md.path)?;
    let frontmatter = parse_frontmatter(&text)?;
    let sidecar_path = resolve_design_sidecar_path(cwd, &md.context_dir);
    let sidecar = sidecar_path.as_deref().and_then(read_json);
    let sidecar_stat = sidecar_path.as_deref().and_then(mtime_ms);
    let md_newer = matches!((md_stat, sidecar_stat), (Some(m), Some(s)) if m > s + 1000.0);
    let mut ds = normalize_design_system(
        Some(&frontmatter),
        sidecar.as_ref(),
        Some(&md.path),
        sidecar_path.as_deref(),
        md_newer,
    );
    ds.declared_selectors = declared_component_selectors(&text);
    Some(ds)
}
```

The `add_*` helpers, summarized: `add_typography_fonts` walks every
`typography.*.fontFamily` stack, splits it, drops generic families, and keeps
each remaining name once. `add_typography_sizes` reads each
`typography.*.fontSize` (and a `typography.scale` map), resolves it to pixels
at a 16 px root, and skips non-literal values; a `clamp()` value adds its two
endpoints as fluid steps. `add_color_object` parses every `colors.*` value.
`add_sidecar_colors` adds each `extensions.colorMeta` canonical color and each
tonal-ramp step. `add_rounded_scale` resolves each `rounded.*` value to
pixels. `add_sidecar_radii` adds `extensions.roundedMeta` entries and their
`values` and `aliases`. `add_sidecar_shadows` parses every color that appears
in an `extensions.shadows` value.

### Portable algorithm

1. Resolve `DESIGN.md` and parse its frontmatter (see `design-md.md`).
2. Read the sidecar from the first existing path.
3. Build the font and font-size allowlists from `typography`.
4. Build the color allowlist from `colors` plus the sidecar `colorMeta`
   canonical values and tonal ramps.
5. Build the radius allowlist from `rounded` plus the sidecar `roundedMeta`.
6. Build the shadow-color allowlist from the colors inside the sidecar
   `shadows` values.
7. Set `has_fonts`, `has_colors`, `has_radii`, and `has_font_sizes`. A check
   with an empty allowlist proves nothing.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/init.md`,
`crates/detect/src/design_system.rs`.
