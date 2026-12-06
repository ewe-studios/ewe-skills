> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Live

Interactive live variant mode. The user selects an element in the browser,
picks a design action, and the agent generates HyperText Markup Language (HTML)
and Cascading Style Sheets (CSS) variants that the dev server swaps in through
hot module replacement (HMR).

## Prerequisites

A running dev server with HMR, or a static HTML file open in the browser. If
the dev server's default port is busy, the app is very likely already running.
Probe the default Uniform Resource Locator (URL) before starting a second
server.

Live editing requires a local checkout. Injection into a deployed production
site, including one served over HyperText Transfer Protocol Secure (HTTPS), is
not supported. For production inspection, use the detect verb against the URL,
not the live helper. Do not disable browser security or weaken a production
Content Security Policy (CSP) to enable live mode.

## When to use

Use this for in-browser iteration on an existing surface in a local checkout.
The user picks an element, names a direction, and cycles through variants
without leaving the page.

Do not use it on a deployed production site. Do not use it on a native project;
the browser overlay has no native equivalent. Do not weaken a production CSP.

## The contract

Execute in order. No step skipped, no step reordered. Every tool output in
live mode may carry an `_instructions` field. It is the authoritative next step
for that exact situation, with real ids and paths substituted. When it
conflicts with this document, `_instructions` wins.

```mermaid
flowchart TD
    A[Boot with live verb] --> B[Open the page]
    B --> C[Poll loop]
    C -->|generate| D[Wrap, plan, deliver, reply done]
    C -->|steer| E[Do the work, reply steer_done]
    C -->|accept or discard| F[Finish cleanup, poll]
    C -->|exit| G[Cleanup and stop the helper]
    D --> C
    E --> C
    F --> C
```

1. Boot the session with the live verb, always with `--allow-missing-context`
   and `--dev-url`. If the request names a file, route, or app inside a
   monorepo, infer the concrete path and add `--target <path>`. Run the rest of
   the session from the returned project root.
2. Open the page that renders the target. `devUrl` is the origin of a running
   dev server. Append the route the request names. When `devUrl` is null and
   the project has no dev script, open the page file directly, `file://`
   included. When it is null and there is a dev script, check the terminal
   output, the dev config's port, and any open tab first, and start the dev
   script only when nothing is running. Always tell the user the URL in one
   line. On the project's first live session, add the first move in the same
   breath: turn on Pick, click anything, say what to change, press Go.
3. Poll with the default long timeout. Run the poll again immediately after
   every event or reply. Never pass a short timeout.
4. On `generate`, reuse the event scaffold when present, read the screenshot if
   present, load the action's reference, deliver variants, reply done, and poll
   again. Generate in this thread. The overlay preview is the verification
   channel. Do not screenshot, re-render, or quality-check variants between
   generate and accept. Apply the craft floor by construction as you write.
   Full verification runs once, at accept, on the chosen variant.
5. On `steer`, read the message and the page URL, do the work, reply
   `steer_done`, and poll again.
6. On `accept` or `discard`, the poll has already acknowledged delivery. A
   plain accept or discard is terminal at once. A carbonize accept stays
   recoverable until the complete step runs. Finish that cleanup before
   polling again.
7. If interrupted, run the status or resume verb before guessing. The journal
   under `.impeccable/live/sessions/` is canonical and replays unacknowledged
   work after a helper restart. Fall back to the direct-edit loop only when
   resume reports no active session, never because disconnects felt frequent.
8. On `exit`, run the cleanup.

Chat is overhead. No recap, no tutorial output, no pasting the product or
design bodies. Spend the turns on tools and edits. On failure, one or two short
sentences.

## Poll loop

```text
LOOP:
  run the poll with the default long timeout
  read the JavaScript Object Notation (JSON), dispatch on its type

  "generate"  -> handle generate; reply done; LOOP
  "steer"     -> handle steer; reply steer_done; LOOP
  "accept"    -> handle accept; finish carbonize cleanup if required; LOOP
  "discard"   -> handle discard; LOOP
  "prefetch"  -> handle prefetch; LOOP
  "manual_edit_apply" -> handle manual edit apply; reply done or partial or error; LOOP
  "variant_mount_failed" -> fix the variant files; reply done with the file; LOOP
  "timeout"   -> LOOP
  "exit"      -> break and clean up
```

`variant_mount_failed` means the browser could not render what you published.
The user sees a persistent error card. Fix the variant files, then reply done
with the file path. The browser retries on its own.

## Start

```bash
"$LETS_DESIGN_RUNNER" live --allow-missing-context --dev-url
```

The output JSON carries the dev URL, the page files, the roots, the target
path, and the context state. `contextMissing` lists `PRODUCT.md` or `DESIGN.md`
when they are absent. Live never waits on init or document. Work from the page,
and offer init or document after the session.

Precedence for generation: `DESIGN.md` wins on visual decisions, `PRODUCT.md`
wins on durable product and voice decisions, and the surface brief wins on this
surface's strategy. When `DESIGN.md` is missing, identity is not absent. Extract
it from the Cascading Style Sheets (CSS) custom properties, the computed
styles, and the sibling components. Identity preservation is the default.
Departure requires the user's explicit redesign intent. The design system
record lives in `../tokens/`.

If the output reports `config_missing` or `config_invalid`, this project needs
one-time configuration. Read [live-setup.md](live-setup.md) and follow it. Do
not auto-edit the config.

## Recovery commands

The append-only journal under `.impeccable/live/sessions/` is the canonical
durable state, not project source. After an interruption, a missed poll, a
helper restart, or a browser reload:

```bash
"$LETS_DESIGN_RUNNER" live-status
"$LETS_DESIGN_RUNNER" live-resume --id SESSION_ID
"$LETS_DESIGN_RUNNER" live-complete --id SESSION_ID
```

Restart rule: start the helper server again, then poll. Startup requeues
unacknowledged events. Never ask the user to click Go again unless resume says
no active session exists.

## Handle generate

**Replace mode** (the default) carries the id, the action, an optional
freeform prompt, the count, the page URL, the element, and an optional
screenshot with annotations.

**Insert mode** (`event.mode === "insert"`) carries the id, the count, the page
URL, an insert position and anchor, a placeholder size, and an optional
freeform prompt or annotations. There is no action. The placeholder is a soft
size hint.

Speed matters. The user is watching the selected element. Reuse preflight
metadata. Minimize discovery calls.

### 1. Read the screenshot, if present

The screenshot is sent only when the user annotated before Go. Read it before
planning. When absent, do not ask for one or take one yourself. Without
annotations a screenshot anchors you on the existing design and fights the
three-distinct-directions brief. Work from the element's outer HTML, the
computed styles, and the prompt.

Annotation semantics: a comment's position binds its text to the child under
that point. Strokes read by shape: a closed loop means emphasis, an arrow means
direction or movement, a cross or slash means delete, a scribble means emphasis
or delete by context. If a stroke's intent is ambiguous and it changes the
brief, ask one short question. Otherwise state your reading in one sentence.

### 2. Wrap the element

When `event.scaffold` is present, the helper already found the source and
computed the wrapper. Treat it as the successful output and skip the wrap
command. When the scaffold was attempted but failed, run the wrap command:

```bash
"$LETS_DESIGN_RUNNER" live-wrap --id EVENT_ID --count EVENT_COUNT \
  --element-id "ELEMENT_ID" --classes "class1,class2" --tag "div" --text "TEXT_SNIPPET"
```

Flag mapping, kept separate and never collapsed into a query:

- `--element-id` from `event.element.id`.
- `--classes` from the classes joined with commas.
- `--tag` from the tag name.
- `--text` from the first 80 characters of the text content, every call. It
  disambiguates repeated sibling components.

The one exception: an element with neither an id nor classes. Drop the two
empty flags and pass the opening-tag prefix as the query instead. Text under
eight characters cannot tell repeated tags apart, and wrap then lands on the
first. When that happens, undo the wrong wrap by hand before writing any
variant, and write the wrapper around the picked element where it stands.

The success output carries the file, the insert line, the comment syntax, and
the style mode. `styleMode` is a detected capability, not a framework guess.
`scoped` means `@scope ([data-impeccable-variant="N"])` rules.
`astro-global-prefixed` means explicit `[data-impeccable-variant="N"]` prefixes
with the returned style tag. `cssAuthoring` is the source of truth for the
current file. Apply no framework-specific exception unless it says to.

For Svelte targets, wrap returns a component-preview mode with a manifest, a
component directory holding the variant components, and the real route as the
source file. Edit the variant component files in place. Never delete and
recreate them. Keep the stub's control flow and prop names. Never flatten a
loop into literal items. On accept, any seeded rule your variant does not
re-declare is removed from the source. Reply with the manifest path.

**Fallback errors.** Wrap refuses to write into non-source files, because
accepting into one is silent data loss. All three shapes carry
`fallback: "agent-driven"` and go to the Handle fallback section.

### 3. Load the action's reference

`event.action` is freeform when the user gave wording without a vocabulary
word. Work from the craft floor and the skill's design rules. Decide the
visitor mode from the surface. Do not load a sub-command reference.

Any other action (`bolder`, `quieter`, `distill`, `polish`, `typeset`,
`colorize`, `layout`, `adapt`, `animate`, `delight`, `overdrive`): read its
playbook before planning. Its required parameters layer on top of the
parameter budget in section 7.

### 4. Plan three variants: identity first, then mode, then axes

Live runs on an existing surface. The brand is already chosen. The job is
variation within identity, not selection between identities. The worst failure
is three off-brand variants the user cannot accept. Four phases, in order.

**Phase A: extract the identity.** Non-skippable. Sources in priority order:
the `DESIGN.md` visual system, the CSS custom properties as de-facto tokens,
the computed styles on the picked element and its parent, and the sibling
components' visual rhetoric. Write one sentence recording what is actually on
screen: the dominant surface and accent color as real values, the loaded font
pairing, the layout topology, the surface treatment, and the voice tone read
off the copy. Be specific. Skip an axis rather than fabricate. Do not name an
aesthetic family. This sentence is the identity lock. Every variant must read
as the same brand side by side. The absence of `DESIGN.md` is never an excuse.

**Phase B: pick the mode.** Default preserves the identity and varies
expression within it. It is right for most sessions. Departure rejects the
identity. Trigger it only on the user's explicit ask in the current request,
such as "redesign this" or "something completely different". A stale critique
or an old note is not authorization. Unsure means default.

**Phase C: plan three variants.** In default mode, each variant commits to a
different primary axis while preserving the identity sentence. The six axes:
hierarchy, layout topology, typographic system within the available faces,
color strategy from the existing palette roles, density, and structural
decomposition. Three variants, three different axes. In departure mode, each
variant anchors to a different aesthetic direction derived from the brand's
personality words, never a fixed catalog. Each direction is one concrete
sentence naming a real-world referent.

In both modes, name each variant's parameter knobs while planning.

**Phase D: the squint test.** In default mode, compare each variant against the
identity lock. Palette, type voice, or rhetoric drift means it crossed into
departure by accident. Then confirm three different primary axes. Three
"tighter density" variants is failure. In departure mode, run two passes: the
family pass first, then the sentence pass. Three one-line descriptions that
rhyme mean rework. When the primary axis is color or theme, the trio must not
share a theme and a dominant hue.

Action-specific invocations must vary along the action's dimension. For
example, `bolder` amplifies a different dimension per variant, `distill`
removes a different class of excess per variant, and `colorize` in default mode
gives each variant a different existing palette role and contrast strategy.

### 5. Apply the freeform prompt, if present

The freeform prompt is the user's ceiling on direction. All variants honor it
while exploring different interpretations within the chosen mode. In default
mode the prompt narrows the axes, not the identity. In departure mode the
prompt narrows the lanes, not the families. When the prompt conflicts with a
binding brand commitment or a `DESIGN.md` invariant, preserve the invariant
unless the user explicitly revokes it.

### 6. Deliver the variants

Deliver a complete HTML replacement of the original element per variant, not a
CSS-only patch. Put the preview CSS in a `<style>` tag inside the wrapper.
Atomic default: the CSS, all variants, and the parameter manifests land in one
edit at the insert line.

```html
<!-- Variants: insert below this line -->
<style data-impeccable-css="SESSION_ID">
  /* rules matching cssAuthoring.rulePattern */
</style>
<div data-impeccable-variant="1">
  <!-- variant 1: full element replacement (single top-level element) -->
</div>
<div data-impeccable-variant="2" style="display: none">
  <!-- variant 2 -->
</div>
<div data-impeccable-variant="3" style="display: none">
  <!-- variant 3 -->
</div>
```

Each variant div contains exactly one top-level element, the same tag as the
original. Loose siblings break outline tracking and accept. The first variant
is visible, all others `display: none`. For a scoped style mode, author every
rule with a descendant combinator, because the scope boundary is the variant
wrapper div, not your element.

### 7. Parameters

Each variant can expose coarse knobs. The browser docks one control per
parameter with no regeneration cost. Wire an axis as soon as the user could
plausibly say "a bit tighter" or "a touch more accent". Micro-margins and
one-off nudges are not parameters.

Budget scales with the element's visual weight, counted by visual children,
not by Document Object Model (DOM) depth:

- Leaf or tiny, such as a button, an icon, or a bare heading: 0 parameters.
- Small composition, such as a simple card or a labeled input, with 5 visual
  children or fewer: 0 or 1 parameter.
- Medium composition, such as a section or a navigation cluster, with 6 to
  15 visual children: target 2 parameters, or 1 when the composition is
  simple.
- Large composition, such as a hero, a full region, or a group with 16 or
  more visual children or sub-sections: target 2 to 3 parameters, and up to
  4 when independent axes are all authored in CSS.

These counts are the source budget, not a judgment call. Hard cap: four per
variant. A hero with 0 parameters is almost always a mistake, and 1 is
underweight unless the design is a fixed point.

Three kinds: `range` (a slider), `steps` (a segmented control), and `toggle`.
Declare them on the variant wrapper div as
the `data-impeccable-params` attribute, a JavaScript Object Notation (JSON)
array with one object per parameter:

```html
<div data-impeccable-variant="1" data-impeccable-params='[
  {"id":"color-amount","kind":"range","min":0,"max":1,"step":0.05,"default":0.5,"label":"Color amount"},
  {"id":"density","kind":"steps","default":"snug","label":"Density","options":[{"value":"airy","label":"Airy"},{"value":"snug","label":"Snug"}]},
  {"id":"serif","kind":"toggle","default":false,"label":"Serif display"}
]'>
```

Each kind has its own schema:

- `range` (a slider): fields `id`, `kind`, `min`, `max`, `step`, `default`,
  `label`. It drives the custom property `--p-<id>`; author
  `var(--p-<id>, <default value>)`.
- `steps` (a segmented control): fields `id`, `kind`, `options`, `default`,
  `label`. Each `options` item is `{"value", "label"}`. It drives the data
  attribute `data-p-<id>`; author `:scope[data-p-<id>="value"]`.
- `toggle`: fields `id`, `kind`, `default`, `label`. It drives both the custom
  property `--p-<id>` as 0 or 1 and the attribute's presence.

On accept, the browser sends the current values and the helper writes them as a
sibling comment. The carbonize cleanup bakes them in.

### 8. Signal done

```bash
"$LETS_DESIGN_RUNNER" live-poll --reply EVENT_ID done --file RELATIVE_PATH
```

`RELATIVE_PATH` is relative to the project root. Then poll again immediately.

If wrap or generation fails after the browser flipped to generating, tell the
browser so its bar resets:

```bash
"$LETS_DESIGN_RUNNER" live-poll --reply EVENT_ID error "Short reason"
```

Never use the accept-discard path for this. It is a pure file mutator that the
browser never sees.

## Handle fallback

When wrap returns `fallback: "agent-driven"`, you pick the source file. The
goal is unchanged: three preview variants now, and the accepted one persisted
where the next build cannot wipe it.

1. Find where the element really lives from the error payload. A generated
   file points to its template or partial. A runtime-injected element points to
   the rendering component or data source. A purely visual change may belong in
   a shared stylesheet.
2. Preview in the served file. Write the same wrapper scaffold the wrap
   produces into the file the browser actually loaded, moving the element into
   the original slot. Insert the variant divs after the marker, then reply done
   with the served file. Keep the markers each on their own line. Never drop
   the original slot.
3. On accept, write to the true source, then remove the temporary wrapper from
   the served file.
4. On discard, just remove the temporary wrapper.

## Handle accept

The poll has already run the accept deterministically and acknowledged
delivery. The browser Document Object Model (DOM) is already updated.

- When the completion acknowledgment is not ok, do not poll yet. Run the status
  or resume verb, finish cleanup by hand if needed, then run the complete verb.
- `handled: true, carbonize: false`: nothing to do. Poll again.
- `handled: true, carbonize: true`: run the cleanup below.
- `handled: false, mode: "fallback"`: you already wrote true source in the
  fallback step. Clean the temporary wrapper and poll.
- `handled: false, mode: "error"`: do not hand-edit the file. On `source_locked`,
  rerun the same accept command until the publisher releases. On
  `accept_receipt_conflict`, run the status verb and tell the user. Anything
  else, report briefly and run the status verb first.
- `handled: false` without a mode: manual cleanup. Read the file, find the
  markers, edit.

### Required after accept (carbonize)

`carbonize: true` means the accepted variant is stitched into source with
helper markers and inline CSS, so the browser renders with no gap. That
stitch-in is temporary. Rewrite it into permanent form before anything else,
or dead rules, wrapper divs, and marker comments accumulate. Five steps,
synchronously, before the next poll:

1. Locate the carbonize block, bracketed by the start and end markers, with a
   style element. Read the param-values comment first when present.
2. Move the CSS rules into the project's real stylesheet, the one that already
   owns the surrounding element.
3. Bake the parameter values while rewriting selectors. Retarget the scoped
   rules to real semantic classes. Keep only the branch matching the chosen
   value.
4. Unwrap the accepted content. Delete the inner variant div and the parameter
   attributes.
5. Delete the inline style element, the param-values comment, both markers, and
   any scoped rules for the non-accepted variants.

Then run:

```bash
"$LETS_DESIGN_RUNNER" live-complete --id SESSION_ID
```

And confirm `phase: "completed"` before polling again. The complete verb is a
gate, not a formality. It refuses while any live-mode leftover remains. Fix and
rerun.

## Handle discard

The poll has already restored the original and acknowledged the discard.
Nothing to do unless the completion acknowledgment is not ok. Then run the
complete verb with the discarded flag and poll again.

## Handle steer

A page-level direction from the global bar, with no element context and no
variant cycling. Read the message, inspect the page or files, make edits or
answer in prose. Reply:

```bash
"$LETS_DESIGN_RUNNER" live-poll --reply EVENT_ID steer_done ["Optional short toast"]
```

Or on failure, reply error with a short reason. Then poll immediately.

## Handle prefetch

Fired once per route on the first selection. The user is likely about to Go on
a page you have not read. Resolve the route to its file, read it, and poll
again. No reply. If you cannot resolve it confidently, skip and poll.

## Handle manual edit apply

The user already clicked Apply. Do not ask what to do, do not discard, and do
not redirect to Go. The parent live thread keeps the foreground poll loop.

When a sub-agent tool is available, delegate the source edits to
[agents/manual_edit_applier.md](agents/manual_edit_applier.md). Pass the
working directory, the runner path, the event id, the page URL, the chunk and
deadline, the batch, and the evidence path. The role must not poll or reply.
If no sub-agent tool is available, apply the same contract inline.

The event shape is:

```json
{
  "type": "manual_edit_apply",
  "id": "8hexid",
  "pageUrl": "http://localhost:5173/pricing",
  "batch": { "version": 1, "pageUrl": "...", "count": 2, "entries": [], "ops": [] },
  "evidencePath": "/abs/.impeccable/live/manual-edit-evidence/8hexid.json",
  "agentAction": {
    "kind": "manual_edit_apply",
    "required": "apply_source_edits_then_reply",
    "replyCommand": "live-poll --reply <id> done --data '<json>'",
    "warning": "Polling only leases this work item; it does not commit source edits."
  },
  "schemaVersion": 1,
  "deadlineMs": 120000,
  "chunk": { "index": 1, "total": 2, "opCount": 3, "totalOpCount": 6 },
  "repair": { "attempt": 1, "maxAttempts": 3, "transactionId": "...", "reason": "...", "failures": [], "files": [], "pageUrl": "..." }
}
```

`chunk` and `repair` are optional. The soft deadline is 120000 ms and the
hard deadline is 150000 ms. A late reply is stale: the files roll back.

The batch shape is:

```json
{
  "version": 1,
  "pageUrl": "http://localhost:5173/pricing",
  "count": 2,
  "entries": [
    {
      "id": "entry-id",
      "pageUrl": "http://localhost:5173/pricing",
      "stagedAt": "2026-12-07T00:00:00.000Z",
      "element": { "ref": "...", "tagName": "h2", "id": "...", "classes": "...", "textContent": "at most 240 characters" },
      "ops": [
        {
          "entryId": "entry-id",
          "ref": "...",
          "contextRef": "...",
          "tag": "h2",
          "elementId": "...",
          "classes": "...",
          "originalText": "Pricing",
          "newText": "Plans",
          "deleted": false,
          "removeElement": false,
          "sourceHint": { "file": "src/App.jsx", "line": 42 },
          "leaf": { "outerHTML": "..." },
          "nearbyEditableTexts": ["at most 4"],
          "container": "...",
          "contextHints": ["at most 8"]
        }
      ]
    }
  ],
  "ops": ["the same operations, flattened, each with entryId"],
  "candidates": ["optional: at most 24 match groups"],
  "context": { "bufferPath": "...", "totalEntries": 2, "totalOps": 3, "chunkIndex": 1, "chunkTotal": 2, "totalApplyOps": 6 }
}
```

An operation with `deleted: true` and `removeElement: true` is the browser's
Remove badge. Delete that whole element from source, children included, not
just its text. An entry counts as applied only when every operation in it
landed. Batches over 3 operations are split into chunks by default; read
`chunk` and apply only the current chunk.

Reply with `live-poll --reply EVENT_ID done --data '<JSON>'`. The `--data`
object is the canonical result. Every result needs these fields: `status`,
`appliedEntryIds`, `failed`, `files`, and `notes`. `message` is optional.
`failed` and `notes` are always arrays. `appliedEntryIds` holds only entries
whose every operation landed. `files` lists every source file you changed.
Never use `--file` for a manual Apply; the helper rejects it.

Done:

```json
{"status":"done","appliedEntryIds":["entry-id"],"failed":[],"files":["src/App.jsx"],"notes":[]}
```

Partial:

```json
{"status":"partial","appliedEntryIds":["entry-id"],"failed":[{"entryId":"other-entry","reason":"originalText not found","candidates":[{"file":"src/App.jsx","line":42}]}],"files":["src/App.jsx"],"notes":[]}
```

Error:

```json
{"status":"error","appliedEntryIds":[],"failed":[{"entryId":"entry-id","reason":"could not resolve source"}],"files":[],"notes":[],"message":"could not resolve source"}
```

A `done` result has no failed entries and at least one applied entry ID. A
`partial` result has at least one applied entry ID and at least one failed
entry. An `error` result has no applied entry IDs. Leave no source change
behind for an entry that is failed, omitted, or absent from
`appliedEntryIds`.

After the source edits finish, reply exactly once with the canonical JSON
result, then poll again. Never reply without the event id.

## Exit and cleanup

The user stops live mode by saying so, by closing the tab, or with the
browser's exit button. On exit, kill any still-running background poll, then
clean up:

```bash
"$LETS_DESIGN_RUNNER" live-server stop
```

This stops the helper and strips the injected script. Then search for and
remove any leftover variant wrappers and carbonize blocks.

## First-time setup

Only when the live verb reports `config_missing` or `config_invalid`, or when
config drift needs explaining, or when the config lacks `cspChecked`, read
[live-setup.md](live-setup.md). It owns the config schema, the per-framework
file table, the injection adapters, the drift healing, and the CSP detection
and consent flow.

## Invariants

- Live mode is for a local checkout, never a deployed production site.
- Never weaken a production CSP or disable browser security to enable live
  mode.
- Never auto-edit the live config. The user decides.
- Identity preservation is the default. Departure needs the user's explicit
  redesign intent.
- Never hand-write a variant wrapper or invent a session id. Only the browser
  mints session ids.
- Never kill or restart the dev server, including one you started.
- Never screenshot the page during generation. The overlay preview is the
  review channel until accept.

## Craft floor

The craft floor is [craft-floor.md](craft-floor.md). Load it before any user
interface (UI) edit, and build to it as you write. The live path applies these
floors by construction and runs full verification once, at accept, on the
chosen variant.

- Contrast. Body text and placeholder text are at least 4.5 to 1. Large text
  is at least 3 to 1. On a colored surface, tint secondary text from that hue
  or from the foreground. Never use gray.
- Depth. A shadow has an offset and a soft blur. A zero-offset colored halo is
  decoration, not depth.
- Spacing. Keep tight groups tight and separate groups generous. Put more
  space above a heading than below it. Read the computed values.
- Type. Body measure is 65 to 75 characters. Display type is at most 6 root em
  (rem). Tracking stops at -0.04 em. Balance headings, and make scale and
  weight steps obvious.
- Motion. Use one authored moment, not scattered effects, and not one
  identical entrance on every section. Use exponential ease-out from an
  already visible default.
- States. Cover hover, disabled, loading, error, and empty. Add real content,
  working controls, responsive composition, and keyboard focus.
- Copy. Use the product's own language. A control names its action. An error
  names the problem and the recovery.

The floor also holds the refuse list. The strongest absolute ban is a kicker
or eyebrow above a heading: no brief earns it back. Nested cards are always
wrong. Gradient text, decorative glass, a colored side stripe above 1 px,
hard offset shadows, and Unicode glyphs standing in for icons are category
defaults that a committed world must earn.

## Evidence

The live loop is the evidence channel. The overlay preview verifies the
variants between generate and accept. Full verification runs once, at accept,
on the chosen variant, using the checks in `../checks/`. The browser snapshot
route is `../tools/inbrowser_extraction.md`. If the runner does not implement a
live sub-verb such as `live-wrap` or `live-complete`, follow the Handle
fallback manual procedure and note that the helper did not run. A missing verb
is not a pass.

## Report shape

During the session, chat is minimal. On completion, return one line naming the
accepted variant, where it lives, and that the dev server still serves the
accepted design.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/live.md`.
