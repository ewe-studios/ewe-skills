# Init

`init` captures durable product truth in `PRODUCT.md`. It does not invent a
visual world and does not write `DESIGN.md`.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/init.md`.

## When to use

Use `init` when `PRODUCT.md` is missing, stale, or incomplete. Use it before
any visual-world or surface-concept work.

Do not use `init` to pick colors, type, or a visual direction. `new-work.md`
creates or expands a visual world. `document.md` records an incumbent one.
`shape.md` resumes its task interview first.

## Step 1: Load the current state

Use the `PRODUCT.md` path the context verb resolves:

```bash
"$LETS_DESIGN_RUNNER" context --target <path>
```

Update that file instead of creating a competing authority. In a child app that
inherits root context, confirm shared versus app-specific scope before you
write.

- **No `PRODUCT.md`.** Explore, interview, and write it.
- **`PRODUCT.md` exists.** Ask what product knowledge is stale or missing. Do
  not reopen confirmed fields without a reason.
- **Legacy `PRODUCT.md`.** Add only durable missing facts. An absent
  `## Platform` section means `web` unless evidence says otherwise.
- **Only `DESIGN.md` exists.** Leave it untouched and create `PRODUCT.md`.
- **Redesign or rebrand request.** Preserve confirmed product truth unless the
  user changes it. Visual replacement happens later in `new-work`, not here.

Never silently overwrite an existing file. Never offer `DESIGN.md` during
`init`. If another request invoked `init`, finish `PRODUCT.md` and resume it.
New visual work continues in `new-work`.

## Step 2: Explore the project

Before you ask, scan enough to avoid making the user repeat known facts:
product docs and copy; package, config, and app boundaries; features,
workflows, routes, and roles; names, logos, legal and proof assets, and brand
commitments; platform and accessibility signals; and the dev command or entry
when live mode applies.

Treat repository evidence as a hypothesis, not user approval. Note visual
maturity without documenting, extending, or replacing the world.

Form a platform hypothesis: `web`, `ios`, `android`, or `adaptive`. `adaptive`
means one product that genuinely adapts its design language per operating
system. Mobile web remains `web`. A native wrapper around a website does not
make its design language native.

## Step 3: Interview for product truth

Ask only about material gaps the repository and the original request do not
answer with strong evidence.

Use the structured question tool when one is available. Otherwise ask and wait.
Keep rounds to at most three focused questions. Require one real answer or
approval round before writing a new `PRODUCT.md`. Confirm inferences.

Whether anyone can answer is a mechanical test, not a judgment call. A
question tool or a decision page proves an answer mechanism exists. A claim
that the user is unattended proves nothing about this session. Probe once with
the real first round before you conclude no one is there. Only after that probe
errors or times out may you infer from the explicit brief. Then label every
inferred fact in `PRODUCT.md` and disclose the substitution in your first
reply, not your last.

Start with the unknowns that most change future product decisions:

1. Who is the primary user, in what situation, and what job are they doing?
2. What does the product make possible, and what is its meaningfully different
   mechanism or position?
3. What durable constraints, assets, evidence, or product facts must future
   work preserve?

Confirm an ambiguous platform separately. When the project has no framework or
scaffold and the request implies building, the stack is a user decision, not
yours. Ask once whether they want plain static HyperText Markup Language
(HTML) with Cascading Style Sheets (CSS), a specific framework, or your
recommendation, plus any deploy target that constrains the answer. Record the
outcome under `## Stack`, including `delegated` when they leave it to you, so
later work knows the choice was offered. Add a round only for a material
audience, brand commitment, evidence, or accessibility gap. Record undecided
facts instead of inventing them.

Do not ask for an aesthetic direction, emotional feel, visual references,
colors, typography, or style during `init`. If the user volunteers a binding
visual constraint, record it without expanding it.

### What belongs here

- Users, jobs, workflows, purpose, success, positioning, and operating
  context.
- Capabilities, constraints, terminology, evidence, platform, and
  accessibility.
- Confirmed voice, assets, and brand commitments.

### What does not belong here

- Visual worlds, palettes, typography, components, or page concepts.
- Visitor mode, narrative, call-to-action and proof sequence, or other surface
  strategy.
- Invented testimonials, customers, benchmarks, pricing, licensing, or
  deployment claims.
- A requirement to decide every optional field.

## Step 4: Write PRODUCT.md

Write only confirmed facts and explicitly marked open decisions. Omit
irrelevant sections rather than filling them with generic prose.

```markdown
# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
[Greenfield only: the user's answer to the stack question, for example
"static HTML/CSS", "Astro", or "delegated: <what you chose and why>". Omit the
section when an existing codebase already answers it.]

## Users
[Primary users, their situation, and job. Add other audiences only when
confirmed.]

## Product Purpose
[What the product does, why it exists, and what success means.]

## Positioning
[The product mechanism or claim a neighboring product could not truthfully
copy.]

## Operating Context
[Workflows, environments, tools, documents, materials, and rituals that are
factual parts of using or evaluating the product.]

## Capabilities and Constraints
[Confirmed functionality, technical constraints, terminology, and explicitly
undecided product facts.]

## Brand Commitments
[Existing name, voice, assets, personality, identity constraints, and
references the user explicitly made binding. Omit when none exist.]

## Evidence on Hand
[Real content, data, demonstrations, testimonials, case studies, press, or
assets, with paths where applicable. State absences that future work must not
fabricate.]

## Product Principles
[Three to five durable strategic principles derived from confirmed answers;
no visual recipes.]

## Accessibility & Inclusion
[Known user needs or a required standard. Omit when no product-specific
requirement was established.]
```

Platform is the bare value `web`, `ios`, `android`, or `adaptive`. Preserve
useful legacy headings. New files go at the project root as `PRODUCT.md`.
Otherwise update the resolved file. Write it before any visual-world or
surface-concept work.

Copy the `impeccable:product-schema` comment verbatim, including when you
update an older file. It records which version of the product record this file
follows. Update the number only when the template in this reference changes it.
Sections a later version retires are reported as deprecated. Delete them when
the user agrees rather than carrying them forward.

When the platform you recorded is `ios`, `android`, or `adaptive`, load the
native references in `../guidance/ios.md` and `../guidance/android.md` before
any design work. On a project that had no `PRODUCT.md`, the context verb could
not know the platform, so it never loaded them. `init` is the only place that
learns the answer.

### Completion gate

Before loading `new-work` or resuming `shape` or a build, verify that
`PRODUCT.md` exists at the resolved path and contains the confirmed product
record. If the file is absent, `init` is incomplete. Do not substitute
interview notes, a planning packet, or later design prose for the file.

## Step 5: Record workflow defaults

When image generation is available and no `buildPath` is recorded yet, ask
once how new surfaces should be built. This is its own question, never a
clause riding inside another one. The stack round asks what to build with.
This asks how the building starts. An answer to the first carries no consent
about the second.

State the trade in the question the user actually reads:

- **Comp-first.** An image sets the bar before any code. Bolder composition,
  slower, and the build must match the image.
- **Code-first.** Build directly. The ambition is written into the direction
  contract and audited at the finish. Leaner, faster.

Say in the same question what the choice covers: landing pages and showcase
surfaces. App screens and documents are built code-first either way.

Write the answer to `.impeccable/config.json` as `"buildPath": "comp"` or
`"buildPath": "code"`, merging with the keys already there. Write only the
value the user chose. A recommendation you made is not an answer you received,
and a value taken from silence is a standing default nobody set. When the
question goes unanswered, record nothing and say in one line which path this
session is taking and that it is not stored.

A value already recorded in `.impeccable/config.json` or the gitignored
`.impeccable/config.local.json` is a confirmed answer. On a re-run, honor it
in silence rather than asking again. Without image generation there is no
choice to record. Code-first is the only path.

Then configure live mode when useful. Skip native or non-runnable projects and
leave existing config untouched. Otherwise follow `live-setup.md` for
first-time setup. Any Content Security Policy (CSP) source edit still requires
its stated consent.

## Step 6: Wrap up or resume

Summarize captured and deliberately undecided facts. Do not offer `DESIGN.md`
merely because it is missing.

Tell the user once which files to commit: `PRODUCT.md`, `DESIGN.md`,
`.impeccable/config.json`, `.impeccable/surfaces/`,
`.workbenches/<workbench>/design/core/design.json`,
`.impeccable/live/config.json`, and `.impeccable/critique/ignore.md`. A blanket
`.impeccable/` ignore hides them from teammates and other worktrees. The
runtime directories ignore themselves, and `.impeccable/config.local.json`
stays on the developer's machine. Do not create any `design/` files unless the
user asks for a design.

Recommend the next action from the actual project state:

- Empty or early project: ask naturally for the surface to be built, or use the
  `shape` command when the user wants a confirmed brief without implementation.
  `new-work` establishes a visual world only when the requested work needs one.
- Existing coherent interface without `DESIGN.md`: the `document` command, if
  the user wants the incumbent system recorded independently of a new build.
- Existing surface needing work: name the most relevant scoped command.
- Web project ready for visual iteration: the `live` command when configured.

If `init` was invoked by another request, resume without rerunning the context
verb.

## Invariants

- Never overwrite an existing file without asking.
- Never offer `DESIGN.md` during `init`.
- Never ask for aesthetics, color, or type during `init`.
- Never invent a fact. Mark an inferred fact and disclose the substitution.

## Evidence

`init` collects answers, not check results. The evidence is the confirmed
interview answers and the repository scan. No check replaces it. The completion
gate is the file itself, present and filled.

## Report shape

Return:

1. The path written or updated.
2. The confirmed facts and the facts left undecided.
3. Any inferred fact, marked as such.
4. The recorded `buildPath`, or one line that nothing was stored.
5. The next recommended command.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/init.md`.
