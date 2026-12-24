# Plan and asset review

The plan and asset review is the checkpoint on a comp-led build once every
raster region has its plate and the plates gate has scored them, before any
page code exists. The approved comp is the reference.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/component-review.md`.

## When to use

Use this checkpoint on comp-led builds only, after the plates gate and before
page code. The user reviews two things: the plates that will ship, and the
production plan for everything else, meaning which regions code draws.

Do not use it on a code-led build. Do not use it as a substitute for the comp
approval in `visualize.md`.

## Image methods

The spec, the crops, and the comparison sheets are image work. Read
`../images/comp.md` for the methods behind them.

## Plan, capture, serve

Run the plan:

```bash
"$LETS_DESIGN_RUNNER" component-review plan
```

It writes `.impeccable/review/components.json` from the measured spec, the
comp, and the plate files. It refuses, naming each one, while any raster region
lacks its plate. Never write or edit that file for this stage. The packet is
derived from the spec, so every change belongs in the regions file.

If the harness exposes a review capture, call it with the manifest path set to
`.impeccable/review/components.json`. The host captures, presents the review,
and returns the user's decisions. A suspended request is waiting for the user.
It is not a failed build and not an approval.

Otherwise run capture, serve, and status in order:

```bash
"$LETS_DESIGN_RUNNER" component-review capture --manifest .impeccable/review/components.json
"$LETS_DESIGN_RUNNER" component-review serve --session <returned session>
"$LETS_DESIGN_RUNNER" component-review status --session <id>
"$LETS_DESIGN_RUNNER" component-review verify --manifest .impeccable/review/components.json
```

Open the URL the serve step prints and wait for the user. `verify` confirms
approval and refuses pending, needs-work, and stale input. Never submit the
page or write a receipt on the user's behalf.

When this session has no browser, no one is reviewing. Stop waiting. Do not
approve anything yourself and do not build past this checkpoint. End the run
and report the review as pending with its session ID. A waiting review is
pending work, not a completed build.

## Act on the receipt

Apply the user's decisions as given. Never put your own favorable verdict in
their place.

- **Approve.** Once every item is approved and the inventory is confirmed,
  advance to the hero.
- **Revise a plate.** Regenerate that plate at the same path with the user's
  feedback.
- **Revise with split, an asset.** Replace that region in the regions file with
  its layers: a frame plate with a transparent opening, the content as its own
  `image` region at the opening's box, and each moving part as its own plate.
  Name each layer after the original region, as `<id>-frame`, `<id>-view`, or
  `<id>-shutter-left`. Rerun the comp-spec measure and produce the plates.
- **Revise a plan item.** Change the regions file as the feedback says, rerun
  the comp-spec measure, and produce any new plates.
- **Reclassify a code region.** Change that region's `kind` to the one the
  user chose and rewrite its `note`. Rerun the comp-spec measure, then produce
  the new plates with the asset producer.
- **Missing.** Add the region to the regions file, rerun the comp-spec
  measure, and produce its plate if it is raster.

The measure command is:

```bash
"$LETS_DESIGN_RUNNER" comp-spec --comp <comp.png> --regions <regions.json>
```

Then run plan, capture, and serve again. Unchanged decisions carry over, so the
user sees only what changed. Any spec change, or a plate replaced after
acceptance, needs a new round.

## Assemble and review

Build the first viewport from the approved plates and plan, and run the hero
gate. Human review does not waive its integrity checks. After three failed hero
attempts, stop iterating and present the first-viewport review with the current
build.

Present a second manifest at `.impeccable/review/hero.json`. You write this
one, and its shape is fixed:

```json
{
  "schemaVersion": 2,
  "stage": "hero",
  "id": "hero",
  "title": "First viewport",
  "comp": {"path": ".impeccable/mocks/comp.png", "width": 1536, "height": 1024},
  "components": [{
    "id": "first-viewport",
    "name": "First viewport",
    "medium": "HTML / CSS",
    "note": "Assembled first viewport",
    "box": {"x": 0, "y": 0, "w": 1, "h": 1},
    "preview": {"kind": "page", "path": "index.html"},
    "dependencies": ["styles.css", "assets/plates/sky.png", "fonts/display.woff2"]
  }]
}
```

- `schemaVersion` is 2. Version 3 is the plan review packet and requires stage
  `components`. `codeRegions` and `specSha256` exist only in version 3 and are
  refused here.
- `comp.path` is the `comp` value in the build spec, and `width` and `height`
  are that PNG's pixel size.
- Exactly one component, with `box` exactly `{"x": 0, "y": 0, "w": 1, "h": 1}`
  and `name`, `medium`, and `note` as strings.
- `preview.path` is the page entry the build gates.
- `dependencies` lists every other file the page loads as bare strings. Every
  path is project-relative and plain: no leading `./` or `/`, no `..`, no
  Uniform Resource Locator (URL), no `?`, `#`, `%`, `:`, or backslash. A
  request to a file missing from this list, or to another host, fails the
  capture.

The reference stays the approved comp. Needs-work feedback starts another
assembly round.

Acceptance closes human review for this build. Never request plan, asset, or
assembly approval again. While the page renders what the user accepted, the
hero score, the palette check, and every numeric reading are advisories.
Material vetoes still hold: a missing or unreferenced plate, an SVG
illustration, an organic clip, a clipped plate, invented ink, and failed
rendered presence.

This is first-viewport calibration, not a claim that the user reviewed the rest
of the page. Shared stylesheet edits do not reopen approval. A later explicit
user change is a new task.

## Invariants

- Never write or edit the plan packet. Every change belongs in the regions
  file.
- Never submit the page or write a receipt on the user's behalf.
- Never build past this checkpoint while the review is pending.
- Never request approval again after acceptance.
- A crop of the comp is a reference, never a shipping pixel.

## Evidence

The plates gate scores the assets before the review opens. The comp-spec
inspection and comparison sheets are the evidence the user sees. When no runner
implements the component-review or comp-spec verbs, reproduce the crops and
comparisons with `../images/comp.md` and check the assembled page against
`../checks/check-clipped-overflow-container.md`,
`../checks/check-broken-image.md`, and `../checks/check-buried-raster.md`.

## Report shape

Return:

1. The review stage and its session ID when pending.
2. The user's decisions, applied as given.
3. The hero gate result and the first-viewport review state.
4. One line that acceptance closed review for this build.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/component-review.md`.
