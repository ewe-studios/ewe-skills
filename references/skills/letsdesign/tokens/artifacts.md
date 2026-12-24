# Artifacts

A design system record produces a small set of artifacts. Each artifact has
one owner, one direction, and one rule for regeneration. This file names them
and keeps them from competing.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/init.md`,
`skill/reference/component-review.md`, `crates/comp-verbs`.

## The artifact set

| Artifact | Producer | Role | Regenerate when |
|---|---|---|---|
| `PRODUCT.md` | Product interview | Upstream truth | The product changes |
| `DESIGN.md` | Establish procedure | Normative system | The visual system changes |
| `.workbenches/<workbench>/design/core/design.json` | Establish procedure | Normative extensions | `DESIGN.md` changes |
| `tokens.css` | Token export | Derived code tokens | `DESIGN.md` changes |
| `tokens.json` | Token export | Derived W3C tokens | `DESIGN.md` changes |
| Tailwind theme | Token export | Derived framework theme | `DESIGN.md` changes |
| `theme.ts` | Token export | Derived JavaScript theme | `DESIGN.md` changes |
| Component library | Build | Consumer | A component changes |
| `.impeccable/config.json` | Init | Workflow setting | The workflow changes |
| `.impeccable/surfaces/<name>.md` | Shape | Surface brief | A surface changes |
| `review/comp-spec.json` | Comp | Build contract | The approved comp changes |
| `review/region-map.json` | Comp | Build contract | The approved comp changes |
| `review/build-phase.json` | Comp | Build state | A phase gate moves |
| `review/screenshots/` | Browser | Evidence | A scan or a critique runs |

Only the first three are design authority. Everything after them is derived,
a consumer, a setting, a brief, or evidence.

In a workbench, `design.md` and `design.json` live in
`.workbenches/<workbench>/design/core/`. Shared pages live in
`.workbenches/<workbench>/design/screens/pages/<page-key>/`. Story
verification evidence lives in
`stories/<xx-story>/design/screens/evidence/<page-key>/`. Create these files
only when the user indicates a design is needed.

## The generation order

```mermaid
flowchart LR
    P[PRODUCT.md] --> D[DESIGN.md]
    D --> S[design.json sidecar]
    D --> T[tokens.css, tokens.json]
    S --> T
    T --> C[components]
    D --> B[surface brief]
    B --> C
    C --> R[review evidence]
```

The arrows never go backward. If a component needs a value that is not in the
system, the value is added to `DESIGN.md` first, then exported. A component
does not become the source by accident.

## The three layers of a token

Use three layers. Do not skip a layer.

1. **Primitive:** a raw value with a descriptive name.
   `color.signal`, `color.paper`, `space.2`, `radius.md`.
2. **Semantic:** a role that points to a primitive.
   `color.action`, `color.surface`, `color.text-muted`.
3. **Component:** a component property that points to a semantic token.
   `button.primary.background = {color.action}`.

A component uses a semantic token. A semantic token uses a primitive. A
primitive holds the raw value. This keeps a theme change to one layer.

## Naming

- Use kebab-case for token keys: `neutral-bg`, `signal-deep`.
- Use a descriptive name, not a framework name: `oxblood-deep`, not `red-800`.
- Keep the project's existing scale names. Do not rename `surface-container-low`
  to `surface-2` unless the user asks.
- A variant is a sibling key: `button-primary-hover`.
- A derived CSS custom property uses the same path:
  `--color-signal`, `--radius-md`, `--space-2`.

## Derived files

Every derived file starts with a header that names its source:

```css
/* Generated from DESIGN.md. Do not edit. Regenerate after a system change. */
:root {
  --color-ink: #14212b;
  --color-paper: #f3f1ea;
  --color-signal: #b8422e;
  --radius-sm: 4px;
  --radius-md: 10px;
  --space-sm: 8px;
  --space-md: 16px;
  --font-display: "Fraunces", Georgia, serif;
  --font-body: "Public Sans", system-ui, sans-serif;
}
```

A W3C Design Tokens Community Group file uses the `$type` and `$value` keys:

```json
{
  "color": {
    "signal": { "$type": "color", "$value": "#b8422e" }
  },
  "radius": {
    "md": { "$type": "dimension", "$value": "10px" }
  }
}
```

A Tailwind theme reads the custom properties. It does not copy the raw values:

```js
theme: {
  extend: {
    colors: { signal: "var(--color-signal)" },
    borderRadius: { md: "var(--radius-md)" }
  }
}
```

A JavaScript theme file exports the same paths. It is a mirror, not a second
source.

## The sidecar is not a duplicate

The sidecar holds only what the frontmatter cannot:

- color metadata and tonal ramps,
- shadow tokens,
- motion tokens,
- breakpoints,
- self-contained component snippets,
- narrative.

If a value is in the frontmatter, the sidecar can name it but must not carry a
second raw value for it. The runner merges both lists. A duplicate becomes two
sources of truth.

## Build and review artifacts

These artifacts guide a build after the system is established:

- **Surface brief:** `.impeccable/surfaces/<name>.md` states the job, the
  audience, the mode, and the acceptance criteria for one surface. It does not
  change the system.
- **Approved comp:** the image the user approved. It is the visual target.
- **Comp specification:** `review/comp-spec.json`. The measured regions, text,
  colors, and type. It comes from the comp.
- **Region map:** `review/region-map.json`. The measured boxes and their
  content.
- **Build phase:** `review/build-phase.json`. The gate state: hero,
  responsive, and plate.
- **Screenshots:** `review/screenshots/`. The evidence for a critique, an
  audit, or a comp diff.

The comp artifacts are a contract for one build. They do not become global
tokens. A value that repeats across comps is a candidate for the system, but
only after the user approves it.

## Regeneration rule

When `DESIGN.md` changes:

1. Regenerate the sidecar.
2. Regenerate every derived token file.
3. Rebuild the components that consume the changed tokens.
4. Run the four design-system checks.
5. Update the review evidence if the build is in flight.

When a derived file is hand-edited, the next regeneration erases the edit. Say
this to the user before you write a derived file.

## Embedded source

The staleness rule that drives the regeneration order. The path and the line
range name the source. The parser, the sidecar reader, and the allowlist
builders are in `design-md.md` and `establish.md`.

```rust
// crates/detect/src/design_system.rs:1129-1155 — mtime and the stale test
fn mtime_ms(p: &str) -> Option<f64> {
    let meta = std::fs::metadata(p).ok()?;
    let m = meta.modified().ok()?;
    let d = m.duration_since(std::time::UNIX_EPOCH).ok()?;
    Some(d.as_secs_f64() * 1000.0)
}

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

### Portable algorithm

1. Read the modification time of `DESIGN.md` and of the sidecar, in
   milliseconds.
2. Mark the sidecar stale when the `DESIGN.md` time is more than 1000
   milliseconds newer than the sidecar time.
3. On a stale sidecar, regenerate the sidecar and every derived token file.
   A derived file that was hand-edited loses the edit on the next
   regeneration.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/init.md`,
`crates/comp-verbs`.
