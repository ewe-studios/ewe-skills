# Operate mode depth (and Read notes)

This playbook adds extended depth for Operate surfaces. It also gives the
typography and consistency rules for Read surfaces.

## When to use

Use this playbook when design serves the product: app user interfaces (UIs),
admin dashboards, settings panels, data tables, tools, and authenticated
surfaces. The essentials live in the modes of [../SKILL.md](../SKILL.md) and in
[craft-floor.md](craft-floor.md). This file is the extended depth.

Read surfaces, such as documents, guides, and long-form writing, take the Read
mode from [../SKILL.md](../SKILL.md) plus this file's typography and
consistency rules. Their prose measure and navigation matter more than
component density.

## The product slop test

Familiarity is often a feature here. The test is whether a category-fluent
user can trust the interface immediately, or must pause at every subtly-off
component.

A product user interface's failure mode is not flatness. It is strangeness
without purpose: over-decorated buttons, mismatched form controls, gratuitous
motion, display fonts where labels should be, invented affordances for
standard tasks. The bar is earned familiarity. The tool should disappear into
the task.

## Typography

- **One family is often right.** Product user interfaces do not need a display
  and body pairing. A well-tuned sans serif carries headings, buttons, labels,
  body, and data.
- **Fixed root em (rem) scale, not fluid.** Clamp-sized headings do not serve
  product user interfaces. Users view at a consistent dots-per-inch (DPI)
  density. A fluid h1 that shrinks in a sidebar looks worse, not better.
- **Tighter scale ratio.** A ratio of 1.125 to 1.2 between steps is typical.
  Product user interfaces have more type elements than brand surfaces.
  Exaggerated contrast creates noise.
- **Line length still applies for prose.** Keep 65 to 75 characters. Data and
  compact user interface can run denser. Tables at 120 characters or more are
  fine.

## Color

Product defaults to Restrained. A single surface can earn Committed, such as a
dashboard where one category color carries a report, or an onboarding flow with
a drenched welcome screen. Restrained is the floor.

- **State-rich semantic vocabulary.** Standardize these states: hover, focus,
  active, disabled, selected, loading, error, warning, success, info.
- **Accent color used for purpose only.** Use it for primary actions, current
  selection, and state indicators. Never for decoration.
- **A second neutral layer.** Use it for sidebars, toolbars, and panels,
  slightly cooler or warmer than the content surface.

## Layout

- **Responsive behavior is structural, not fluid typography.** Collapse a
  sidebar, switch a responsive table, use breakpoint-driven columns. Do not
  make the type fluid.

## Components

Every interactive component has all of these states: default, hover, focus,
active, disabled, loading, error. Do not ship with half of them.

- **Skeleton states for loading**, not spinners in the middle of content.
- **Empty states that teach the interface**, not "nothing here."
- **Consistent affordances across the surface.** The same button shape. The
  same form-control vocabulary. The same icon style.
- **Overlays escape their container.** An absolutely positioned dropdown inside
  an `overflow: hidden` or `overflow: auto` ancestor gets clipped. Reach for
  `<dialog>`, the popover Application Programming Interface (API),
  `position: fixed`, or a portal.

## Motion

- **150 to 250 milliseconds (ms) on most transitions.** Users are in flow. Do
  not make them wait for choreography.
- **Motion conveys state, not decoration.** Use it for state change, feedback,
  loading, and reveal. Nothing else.
- **No orchestrated page-load sequences.** A product loads into a task. Users
  do not want to watch it load.

## Product constraints

These are the absolute bans.

- Decorative motion that does not convey state.
- An inconsistent component vocabulary across screens. If the "save" button
  looks different in two places, one is wrong.
- Display fonts in user interface labels, buttons, or data.
- Reinvented standard affordances for flavor, such as custom scrollbars, weird
  form controls, or non-standard modals.
- Heavy color or full-saturation accents on inactive states.
- A modal as the first thought. Modals are usually laziness. Exhaust inline and
  progressive alternatives first.

## Product permissions

A product can afford things a brand surface cannot.

- System fonts and familiar sans serif defaults.
- Standard navigation patterns: a top bar plus side navigation, breadcrumbs,
  tabs, and command palettes.
- Density. Tables with many rows, panels with many labels, and dense
  information where users need it.
- Consistency over surprise. The same visual vocabulary screen to screen is a
  virtue. Delight is saved for moments, not pages.

## Evidence

Collect the rendered screens or the source declarations, and the token values
from `DESIGN.md`. For the token drift checks, read
[../tokens/validation.md](../tokens/validation.md).

## Report shape

Report the slop-test verdict, the palette level (Restrained or Committed), and
any component that lacks a state.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/operate.md`.
