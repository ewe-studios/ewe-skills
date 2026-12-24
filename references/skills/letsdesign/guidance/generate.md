> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Generate

Generate is the fast lane into live mode. The user names an element, a
direction, and a count in one sentence, and within a minute they cycle through
variants in the browser. One command starts the session, one edit writes the
variants, and one reply waits for the user's choice, which the helper bakes
into source.

> **Context needed.** Only the target element, when the request does not name
> one that resolves uniquely on the page.

This file owns the lane's plumbing. From the generate event onward the design
work is [live.md](live.md)'s, unchanged. Read live.md in full if you have not
this session.

## When to use

Use this for a one-shot variant run on a named element in a web surface with a
running dev server.

Do not use it on a native project (`ios`, `android`, or `adaptive`). Decline
and offer a source edit with a direction playbook instead. Do not use it to
produce image or comp variants. For comp and image work, use the comp playbooks
[visualize.md](visualize.md) and [region-map.md](region-map.md), and the
methods in `../images/`.

## The three prohibitions

- **Never run init or document, and never ask for `PRODUCT.md` or `DESIGN.md`.**
  When they exist, the start command prints them and you use them. When they do
  not, it says so and you extract the identity from the event. A missing file
  is never a reason to interview the user inside this command. Offer init in
  one line after the session ends.
- **Never hand-write a variants wrapper or invent a session id.** Only the
  browser mints session ids. A missing event is fixed by rerunning the start
  step, never with a direct source edit.
- **Do not act on hook findings while live markers are in the file**, and do
  not restyle variants to appease them. The accept step verifies the file once
  the variant is permanent.

## Step 1: Parse the request

Three parts, all from the user's sentence:

- **A number in the request** is the count. No number means 3. The protocol
  caps the count at 8.
- **The direction wording** maps onto the live action vocabulary. Never invent
  a new action value:

  | Wording | Action |
  |---|---|
  | bold, bolder, stronger, punchier | `bolder` |
  | quiet, calmer, softer, toned down | `quieter` |
  | simpler, minimal, stripped | `distill` |
  | refined, tightened, polished | `polish` |
  | font and type words | `typeset` |
  | color words | `colorize` |
  | arrangement and spacing words | `layout` |
  | device and breakpoint words | `adapt` |
  | motion words | `animate` |
  | playful words | `delight` |
  | rule-breaking words | `overdrive` |
  | intent with no vocabulary word | freeform, with the user's wording as the prompt |
  | an action plus extra intent | that action, with the rest as the prompt |

  When the wording names no direction at all, ask one question offering the
  vocabulary: "Which direction should the variants take? bolder, quieter,
  simpler, polished, typography, color, layout, motion, playful, or
  rule-breaking." Map the answer with the table above. An answer that is still
  open, such as "surprise me", is freeform with the user's original wording as
  the prompt.
- **The element description**, such as "the pricing cards" or "the hero
  heading". The start step resolves it to a selector.

Done when you hold an action from the vocabulary, a count from 1 to 8, and the
element description.

## Step 2: Reuse the page, then start

Reuse the dev server already running and the tab already showing it. A second
server or a second browser window is the failure this step prevents.

1. Find the dev server, cheapest source first: the user's message, a browser
   tab already on the app, a server the harness started, or a terminal that
   printed its Uniform Resource Locator (URL). Its origin is the dev URL.
2. Open the page that renders the element in the browser, then start:

   ```bash
   "$LETS_DESIGN_RUNNER" generate \
     --target src/App.jsx \
     --dev-url http://127.0.0.1:5173/ \
     --selector ".pricing-grid" \
     --action bolder \
     --count 3 \
     --boot \
     --wait-for-browser 60000
   ```

   - `--target`: the file that renders the element, when the request or the
     project makes it obvious. Skip it otherwise.
   - `--dev-url`: the origin from step 1. Omit it and the boot probes.
   - `--selector`: a unique class first, then a landmark tag plus class, an id
     last. Every variant mounts a copy of the element, so an id repeats in the
     Document Object Model (DOM). For a repeated component named in plural,
     target the container that holds the set, so one scoped stylesheet restyles
     every instance. One read of the source file is allowed when the selector
     is not obvious. A dry-run flag resolves and reports without starting.
   - `--boot`: runs the lane's boot and reuses a helper that is already
     running.
   - Also available: `--prompt`, `--text` to keep only matches whose visible
     text contains a snippet, and `--index` for a one-based pick among matches.

Read the output in this order: `boot` first (or the missing-context note), then
`event`, the generate event with the session id. Every verdict carries
`_instructions`, and they win over this file.

- `ambiguous`: the candidates are listed. Target their common container, or
  rerun with a text snippet or an index.
- `dev_server_gone`: the dev server stopped. Start it, then rerun with the dev
  URL.
- `no_match`: the tab is on a route that does not render the element, or the
  selector is wrong. Navigate or derive a better selector.
- `config_missing` or `config_invalid`: follow [live-setup.md](live-setup.md)
  first, then rerun.
- `event: null` with `ok: true`: the event was slower than the wait. Run the
  poll once to collect it, then continue.

Done when the output shows a session id and an event, reached with at most one
server started and one tab opened.

## Step 3: Generate

The event is a standard generate event: the picked element's context, a
preflighted scaffold, and instructions naming the action's reference, the
planning section, and the exact splice. Handle it exactly per live.md's Handle
generate section, which owns everything from the identity lock to the done
reply. The lane changes nothing about what a variant may be.

Reply and wait in one call, with the file you wrote:

```bash
"$LETS_DESIGN_RUNNER" live-poll --reply EVENT_ID done --file src/App.jsx --then-poll
```

This replies done, the browser mounts the variants, and then it blocks until
the user's choice arrives. Run it the way your harness runs a long wait. Never
pass a short timeout. While it runs there is nothing else to do: never sleep
and never poll on a timer. A timeout result means the user has not chosen yet.
Run the poll again and keep waiting. If the edit fails after the browser
flipped to generating, reply error with a short reason so the bar resets.

Then tell the user, in one line, where their variants are: "Three bolder
variants are live on the pricing cards: cycle with the floating bar's arrows,
adjust the knobs, and accept the keeper."

Outside the replace path, read the matching live.md section before acting:
insert mode, `variant_mount_failed`, `steer`, `manual_edit_apply`, and any
agent-driven fallback wrap error.

## Step 4: Accept and close

The call from step 3 returns the user's choice.

- `discard`: nothing to do.
- `accept`: the normal case bakes the variant into source. The cleanup is
  live.md's Required after accept, unchanged: move the accepted variant's rules
  into the stylesheet that already owns the element with real selectors, bake
  the chosen knob values in, unwrap the element, drop every
  `data-impeccable-*` attribute, delete the inline style block and both
  carbonize markers, then:

  ```bash
  "$LETS_DESIGN_RUNNER" live-complete --id SESSION_ID
  ```

  And confirm `phase: "completed"`.

Close without being asked, the moment the choice is handled:

```bash
"$LETS_DESIGN_RUNNER" live-server stop
```

Stopping removes the injected script and reloads the page once. The user sees
the accepted design with no overlay, still served by their dev server. Never
kill or restart the dev server, including one you started.

- **More variants before you closed**: skip the close, run step 2 again for the
  next element, and close after the last choice.
- **Interrupted or unsure of the state**: run the status verb, then resume. The
  journal under `.impeccable/live/sessions/` is canonical.

Done when the helper is stopped and the dev site still answers with the
accepted design.

## Invariants

- Generate is the live lane. The design work is live.md's, unchanged.
- Never run init or document inside this command.
- Never hand-write a variants wrapper or invent a session id.
- Never act on hook findings while live markers are in the file.
- Never kill or restart the dev server.
- Never screenshot the page. The overlay preview is the review channel until
  accept.

## Evidence

The live loop is the evidence channel, exactly as in live.md. The browser
snapshot route is `../tools/inbrowser_extraction.md`. If the runner does not
implement the `generate` verb, use the `live` verb and the Handle fallback
manual wrapper procedure in live.md instead, and note that the fast lane did
not run. A missing verb is not a pass.

## Report shape

Return one line at the end: the direction, the count, the element, and that the
accepted variant is in source and the helper is stopped.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/generate.md`.
