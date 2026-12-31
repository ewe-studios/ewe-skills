# Craft floor

The craft floor is the quality baseline every user interface (UI) edit must
meet. Load it after the direction is settled. Build to it without announcing
the checklist.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/craft-floor.md`.

## When to use

Load this file right before any UI edit. Load it for code work, not for
planning-only work. Do not load it for a brief, a plan, or a discussion.

## What wins

A pinned brief or a committed visual world overrides everything here except a
line marked as an absolute ban. Your own habit does not override anything.

When the design hook is active it enforces the mechanical checks below as you
edit. Act on its findings. Do not re-audit each rule by hand.

## Verify

Each item is a check on the built result, not an intention. Run them together
in one batched look at the render, not as separate screenshot trips. The checks
share one render.

- **Contrast.** Body and placeholder text are at least 4.5 to 1. Large text is
  at least 3 to 1. On colored surfaces, tint secondary text from that hue or
  the foreground. Never use gray.
- **Depth.** Shadows carry an offset and a soft blur. A zero-offset colored
  halo is decoration, not depth.
- **Spacing.** Keep tight groups and generous separation. Put more space above
  a heading than below it. Read the computed values.
- **Type.** Body measure is 65 to 75 characters. Display is at most 6 root em
  (rem). Tracking floor is -0.04 em. Headings are balanced. Scale and weight
  steps are obvious. Run the real copy at every breakpoint and fix what
  overflows.
- **Motion.** One authored moment, not scattered effects, and not one identical
  entrance on every section. Use exponential ease-out from an already-visible
  default. Reach past transform and opacity: blur, backdrop-filter, clip-path,
  mask, and shadow belong to the palette when they stay smooth.
- **States.** Hover, disabled, loading, error, and empty. Add real content,
  working controls, responsive composition, and keyboard focus.
- **Browser surfaces.** The parts you did not draw still carry the design.
  Text selection, the caret, custom scrollbars, focus rings, underline offset,
  and the numerals in tabular data all ship with browser defaults that belong
  to no design system. Theme them from the palette. This is the cheapest signal
  that a page was built rather than assembled, and the one models skip most.
- **Copy.** Use the product's own language. Controls name their action. Errors
  name the problem and the recovery.
- **Coverage.** Every brief requirement is present and findable within seconds.

## Refuse

These are the category defaults, not bans. The brief's own words can earn any
of them. Reaching for one when the axis is free means you were not deciding.
Recognizing that means rewriting the element, not softening it.

Page scaffolds:

- Same-size cards of icon plus heading plus text as the page structure. Cards
  are the lazy container. Nested cards are always wrong.
- The hero-metric template: big number, small label, supporting stats, accent.
- A kicker or eyebrow above a heading. This one is an absolute ban, not a
  default. No brief earns it back. The heading carries its own weight. Delete
  the label and let the heading speak.
- Section numbers such as 01, 02, 03, unless the sequence itself carries
  information the reader needs.
- A modal for a task that needs neither interruption nor protected focus.

Surface habits:

- Gradient text. Emphasis comes from weight or size.
- Glass and blur as decoration rather than as a specific effect.
- A colored `border-left` or `border-right` above 1 pixel (px) on cards, list
  items, callouts, or alerts.
- Hard offset shadows such as `box-shadow: 4px 4px 0` outside a world that is
  actually neobrutalist. The zero-blur block shadow is a costume, not a depth
  system. A world that did not choose it never earns it as a default.
- Sparklines, progress rings, and soft-shadowed rounded rectangles standing in
  for content.
- Monospace as a costume for "technical" rather than for code, data, or
  measurement.
- A system display face such as Impact, Arial Black, or the platform sans as
  the display voice of an own-world page. Source and self-host a face whose
  character matches the approved lettering. The closest installed font is a
  failure, not a fallback.
- Unicode glyphs or emoji standing in for an icon system. Icons are drawn, from
  a real library or authored Scalable Vector Graphics (SVG), in one consistent
  stroke and weight.
- Geometric masks standing in for organic contours. A circle, polygon, or
  radial-gradient cutout that approximates a photographic subject's edge is the
  cheap version of the effect and reads worse than omitting it. Derive an alpha
  matte from the actual image, or produce a cut-out asset.
- Light or dark picked by category. Pick it from the use scene: who, where,
  under what ambient light.

## Coding-model floor

- Tracking stops at -0.04 em. -0.02 to -0.03 em usually reads better.
- Declare elevation once, border or shadow. A 1 pixel border under a wide soft
  shadow is the ghost card. Card radii stay at 12 to 16 px. Pills are for small
  controls.
- Real illustration or none. Sketch-style SVG scenes, `loose-sketch` or
  `doodle` class names, and `feTurbulence` grain read as amateur. This bans SVG
  imitating pictures, never SVG doing geometry: crisp vector shapes, diagrams,
  animated linework, and shader-driven effects remain first-class media. A
  shaded, perspectived, or figure-bearing illustration is a picture even in
  line-art style. Geometry means shapes a session can specify exactly.
- Backgrounds are surfaces, textured only from the subject's world.
  `repeating-linear-gradient` stripes and two-axis grid overlays need an actual
  canvas, map, blueprint, or measuring tool under them.
- Claims and configuration come from supplied truth. Label illustrative values
  honestly. Naming a concept and then making fun of it is not a claim.

The floor holds the mechanics. It never picks the direction. With every check
green, spend the page on the committed world. When torn between refined and
committed, commit.

## Evidence

These checks back the floor. Run the ones the edit can change. Read the file in
`../checks/` for each.

| Floor item | Check files |
|---|---|
| Contrast | `../checks/check-low-contrast.md`, `../checks/check-gray-on-color.md` |
| Depth and glow | `../checks/check-dark-glow.md`, `../checks/check-radial-halo.md`, `../checks/check-radial-spotlight-glow.md` |
| Type floor and overflow | `../checks/check-line-length.md`, `../checks/check-tiny-text.md`, `../checks/check-oversized-h1.md`, `../checks/check-text-overflow.md`, `../checks/check-wide-tracking.md`, `../checks/check-extreme-negative-tracking.md`, `../checks/check-flat-type-hierarchy.md`, `../checks/check-tight-leading.md`, `../checks/check-heading-rhythm.md` |
| Motion | `../checks/check-bounce-easing.md`, `../checks/check-pulsing-dot.md`, `../checks/check-marquee.md`, `../checks/check-blinking-cursor.md` |
| Card grids and hero metric | `../checks/check-nested-cards.md`, `../checks/check-icon-tile-stack.md`, `../checks/check-hero-eyebrow-chip.md` |
| Eyebrow and section labels | `../checks/check-kicker-above-heading.md`, `../checks/check-numbered-section-labels.md` |
| Gradient text and side stripes | `../checks/check-gradient-text.md`, `../checks/check-border-accent-on-rounded.md` |
| Hard shadows and ghost cards | `../checks/check-hard-offset-shadow.md`, `../checks/check-gpt-thin-border-wide-shadow.md` |
| Fonts and icons | `../checks/check-overused-font.md`, `../checks/check-italic-serif-display.md`, `../checks/check-icon-tile-stack.md` |
| Masks and SVG illustration | `../checks/check-organic-clip-path.md`, `../checks/check-shape-assembled-illustration.md`, `../checks/check-buried-raster.md` |
| Stripes and grid backgrounds | `../checks/check-repeating-stripes-gradient.md`, `../checks/check-codex-grid-background.md` |
| Copy and claims | `../checks/check-marketing-buzzword.md`, `../checks/check-theater-slop-phrase.md`, `../checks/check-aphoristic-cadence.md`, `../checks/check-repeated-container-text.md`, `../checks/check-all-caps-body.md`, `../checks/check-justified-text.md` |

No runner is required. Each check file states the inputs it needs and what it
cannot prove without a live browser or a device.

## Report shape

Report only what changed: which floor items the edit touched, which checks you
ran, and the result of each. A floor item that did not apply is not a pass.
Say so.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/craft-floor.md`.
