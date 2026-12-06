# Visualize: direction comps and asset production

`visualize` turns a locked direction into three compositional comps, puts them
before the user at one approval point, and then turns the approved comp into a
measured spec and produced plates.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/visualize.md`.

## When to use

Load this from `new-work.md` on a comp-led build when image generation is
available. `PRODUCT.md` is a precondition. `DESIGN.md` is a precondition only
on an established world, since a new or replacement world writes it at the
finish.

Do not load this on a code-led build. A code-led contract skips this file by
design, not by drift.

## Image methods

The comp measurement, the comp comparison, and the font ranking are image work.
Read these before you start:

- `../images/comp.md`: measure a comp, diff a build, and gate the phases.
- `../images/fonts.md`: fingerprint lettering and rank faces.

The browser capture and the plate production methods are also in `../images/`.

## The comp round

Start the phase state first:

```bash
"$LETS_DESIGN_RUNNER" build-phase start --direction <seed reference>
```

Then render three distinct high-fidelity north-star comps of the requested
surface, saved under `.impeccable/mocks/`. When the chosen card has a decision
comp, it is option one. Render the other two. Comp at the surface's own
viewport: portrait at device size for a native app or mobile-first surface,
desktop landscape otherwise.

Comps are the build thread's own work, never delegated. The thread that writes
the prompts holds the direction's full context and has seen every comp when the
build starts. On an established world, anchor every comp on the real identity:
capture a screenshot of a representative existing page and pass it as a
reference image. The reference carries palette, type, and component character.
The reference page's own content does not carry over.

### The prompt rules

A comp prompt is short, 150 to 300 words, and carries only what the image model
cannot know. A prompt that specifies everything gets back a template.

- Open with the surface: the kind of screen it is, for the product, by name,
  rendered edge to edge with crisp readable text and no browser window, device,
  or desk around it.
- Then the product and the visitor's job in plain words, with the real content
  that answers it: names, numbers with units, the offer or the state, any claim
  at its honest certainty, and the next action by name.
- Then what leads this comp, its product concept, and the parts the screen
  holds in reading order, a phrase each.
- Then the frame in one line: the product's mark and name, its navigation, its
  utility controls, and the far edge. The comp is a finished screen, never a
  fragment.
- Leave sizes, positions, colors, and component styling out, except a color,
  typeface, or brand element the user pinned.

Self-check every render. If it could hang as a poster, or reads as a photograph
with some text on it, it is not a comp. Regenerate.

- **The subject must be in it.** A render that depicts the world and nothing of
  the subject fails, however faithful its atmosphere.
- **Judge a comp as the shipped screen.** The visitor's job must be readable
  from the image alone. Name the surface's mode from the render with no
  caption. A render whose mode cannot be read back is art direction without a
  surface.
- **Commitment is depth, not performance spread across regions.** The world
  enters through one dominant move plus the material, type, and spacing that
  support it. A second element competing with the lead at the same scale is the
  comp shouting.
- When the user shortlisted multiple concepts, spread the three across them.
- When one direction is committed, vary the structural uncertainty an image can
  resolve: what leads the screen, topology, sequence, density, hierarchy, focal
  composition, or interaction framing.
- Show enough beyond the opening moment to prove the concept can govern the
  whole surface.
- Do not generate a palette artifact, ask new atmosphere questions, introduce a
  different type voice, or invent a new motif.

## One approval point

Show the three together. Ask what should carry forward, what feels false to the
world, and whether the selected concept should be approved, combined, revised,
or rejected. Then stop and wait. A structured simulated user counts as
attended.

Do not begin code until the user approves a direction or explicitly delegates
the choice. If they delegate, choose using the task brief, `PRODUCT.md`, and
`DESIGN.md`, and state the evidence.

This approval point has no substitute and no skip condition. The finish
reviewer treats comp-round comps with no recorded approval as a material
finding.

After approval, record the choice where tools can find it. The approved comp's
path goes in the surface brief, and its prompt sidecar gains `"approved":
true`. Summarize the composition and the parts of the comp that must not be
made literal. Return to `new-work.md`, record the direction contract, and
build.

## After approval: the comp becomes a spec

The approved comp is a north star for translation into semantic, responsive,
accessible code. It is never a license to recompose. Keeping the palette and
mood while redrawing the topology is a second art direction.

Do not rasterize core UI text or controls. Do not substitute a different visual
driver after approval without asking.

What the comp shows is measured, not remembered. The spec phase turns the comp
into region boxes with sampled palettes. The medium of every region follows
from what the pixels are, never from what feels buildable:

- A figure, a product object, machinery, any illustration with perspective,
  shading, or drawing skill in it, and any texture by name is a `plate`,
  `image`, or `texture` region and ships as a raster.
- Text, controls, chrome, diagrams with countable elements, flat shape systems,
  and anything that must move, scale, or respond are semantic.

Writing CSS for a sculpted panel's finish, or a many-vertex clip-path for a
torn edge, is the quiet deletion of the approved design. Dropping an
image-native region is a scope decision the user makes at the approval point,
never a silent flattening after it.

## Plates and provenance

Every raster region's plate is produced in the plates phase, before any page
code, by the shipped asset producer (`agents/asset_producer.md`) or in the
current thread.

- Run `comp-spec --crop <id>` to write the reference, and save
  `comp-spec --plate-prompt <id>` to a prompt file.
- Pass the crop and prompt to the harness image tool.
- For isolated cutouts, use a transparent background on both the prompt and the
  generation. Use native Portable Network Graphics (PNG) alpha and preserve
  white paint and clear gaps. Use an opaque background for full-frame imagery.
- Inspect alpha on light and dark grounds.

Generation context is part of the asset. After generating any image with any
tool, run:

```bash
"$LETS_DESIGN_RUNNER" embed-prompt <image> --prompt "<prompt>"
```

Use the exact string the tool received. `--read` recovers it, and
`--scan <dir>` lists rasters still missing one. The embedded prompt plus the
region's row in the spec is the raster's provenance, and every raster the
artifact references carries it. A sourced, stock, or pre-existing raster embeds
its origin instead. A raster created or replaced later, in a fix batch or a
reviewer's rebuild, is produced the same way. A raster a fix abandons is
deleted in the same batch.

Convert images with the converter the runner reported at boot. Probe only when
it reported none, at most once per session.

Return to `new-work.md` for the direction contract, the phased build, and the
finishing pass.

## Invariants

- Three comps, one approval point. No substitute and no skip.
- The comp is a spatial contract, never a mood board.
- A crop of the comp is a reference, never a shipping pixel.
- Every shipping raster carries its provenance.

## Evidence

The comp gates and the plate scoring are image checks. Their methods are in
`../images/comp.md`. The font ranking is in `../images/fonts.md`. When no
runner implements the comp or font verbs, use those files and the matching
checks:

- `../checks/check-organic-clip-path.md` for a many-vertex clip where a plate
  belongs.
- `../checks/check-buried-raster.md` for an image-native region drawn in code.

## Report shape

Return:

1. The three comp paths and which one is approved.
2. The prompt sidecar state for each comp.
3. The regions spec summary: how many regions, and how many are raster.
4. The plates produced and their provenance state.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/visualize.md`.
