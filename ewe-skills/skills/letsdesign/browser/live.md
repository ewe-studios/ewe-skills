# Live: the picker, the variant loop, the DOM patch, the session, and the source writeback

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `skill/scripts/live-browser.js`, `live-browser-dom.js`,
> `live-browser-session.js`, `live-browser-ignores.js`. Keep this notice in
> every derived file.

Live mode is the browser half of a pick-to-cycle loop: the user picks an
element, an agent generates several variants, the page cycles through them,
and the accepted one is written back into the source file. The browser file
(`live-browser.js`, about 564 kilobytes) is served as one script and drives
everything on the page. Three small helpers are served before it and hang off
`window`.

## 1. What it does and where it runs

The live server injects the driver into the user's page with
`<script src="http://localhost:PORT/live.js">`. The server prepends
`window.__IMPECCABLE_TOKEN__` and `window.__IMPECCABLE_PORT__`, plus the
command vocabulary (`__IMPECCABLE_VOCAB__`) and the chrome surface inventory.
The driver runs entirely in the page. It talks to the live server over four
endpoints:

- `POST /events` — outbound events (generate, checkpoint, accept, discard).
- `GET /events` — inbound Server-Sent Events (SSE) stream.
- `GET /source?token=...&path=...` — reads the scaffolded source file back.
- `POST /annotation` — uploads an annotated screenshot.

The agent generation itself runs on the server side. The browser picks,
renders, cycles, and reports.

```mermaid
flowchart LR
    A[PICKING] -->|click pickable element| B[CONFIGURING]
    B -->|edit text or remove| B
    B -->|Go| C[GENERATING]
    C -->|variants arrive| D[CYCLING]
    D -->|prev/next| D
    D -->|Accept| E[SAVING]
    E --> F[CONFIRMED]
    D -->|Discard or Escape| A
    F --> A
```

## 2. The public API and data shape

### The helper globals

| Global | From | Purpose |
|---|---|---|
| `window.__IMPECCABLE_LIVE_DOM__` | `live-browser-dom.js` | `createLiveBrowserDomHelpers`: `own`, `pickable`, `desc`, `makeFrozenAnchor`, `id8`, `cssId`, `uiAppend`, `topLayerHost`, `watchModalDialogs`, and friends. |
| `window.__IMPECCABLE_LIVE_SESSION__` | `live-browser-session.js` | `createLiveBrowserSessionState`: durable session, handled ids, and scroll storage. |
| `window.__IMPECCABLE_LIVE_IGNORES__` | `live-browser-ignores.js` | `resolveDetectIgnores`: the project detector waivers for one page. |

The driver exposes one live state for debugging: `window.__IMPECCABLE_LIVE_STATE__`.

### The injected prelude and the page file identity

The live server does not serve `live-browser.js` alone. It serves one script
that starts with a prelude of global assignments, then the four script parts.
The prelude sets these globals, in this order: `window.__IMPECCABLE_TOKEN__`,
`window.__IMPECCABLE_PORT__`, `window.__IMPECCABLE_LIVE_BAR_HIDDEN__` (only
when set), `window.__IMPECCABLE_APP_ROOT__`,
`window.__IMPECCABLE_COMMAND_PREFIX__`, `window.__IMPECCABLE_VOCAB__`,
`window.__IMPECCABLE_LIVE_UI_SURFACES__`,
`window.__IMPECCABLE_LIVE_MOUNT_CONTRACT__`, and
`window.__IMPECCABLE_PROJECT_IGNORES__`. The parts follow in the order
`live-browser-session.js`, `live-browser-dom.js`, `live-browser-ignores.js`,
`live-browser.js`.

- `APP_ROOT` is `window.__IMPECCABLE_APP_ROOT__ || null`
  (`live-browser.js:28`). The server sets it to the resolved application root
  (the server's current working directory) as a JavaScript Object Notation
  (JSON) string. `saveSession`
  writes it as `appRoot`, and `loadSession` rejects and clears a saved session
  whose `appRoot` differs from the current `APP_ROOT`, so two projects on one
  localhost port do not resume each other's session.
- `browserOwner` is `sessionState.owner` (`live-browser.js:230`). The session
  helper creates the owner with the same id factory as session ids: an
  8-character hexadecimal string from `randomUUID`, or from
  `getRandomValues`, or from `Math.random` when crypto is absent
  (`live-browser-session.js:43-88`). Every checkpoint carries it in `owner`,
  so the server can tell which browser tab sent the checkpoint.
- `currentSourceFile`, `currentPreviewFile`, and `currentPreviewMode` start as
  `null` (`live-browser.js:204-206`). `rememberSessionFileMeta` assigns them
  (`live-browser.js:9766-9782`). The driver calls it with each
  `variant_progress` and `done` message (`rememberSessionFileMeta(msg)`), with
  the saved session on restore, and with `{ file: filePath }` at the start of
  `injectVariantsFromSource`. The function trims paths, converts backslashes
  to slashes, and maps empty values to `null`. A framework component preview
  mode forces `previewMode` to `svelte-component` and keeps the preview file.
  `resetSessionFileMeta` clears all three (`live-browser.js:9757-9764`).
- `filePath` is not a global. It is a function argument. Callers pass a source
  or preview path into `injectVariantsFromSource(filePath, sessionId, opts)`.
  The callers are the `done` message (`msg.file`), a Svelte manifest
  (`currentPreviewFile`), and a restored session (`sourceFile`, `previewFile`,
  or `currentSourceFile`). The function uses `filePath` twice: it records it
  through `rememberSessionFileMeta({ file: filePath })`, which stores it as
  `currentSourceFile` for a normal source file and as `currentPreviewFile` for
  a Svelte manifest, and it puts it in the Uniform Resource Locator (URL) for
  `GET /source` as `path`.

The checkpoint payload and the `/source` read use these values:

- `checkpointPayload(reason)` (`live-browser.js:8119-8145`) sends
  `sourceFile: currentSourceFile || undefined`,
  `previewFile: currentPreviewFile || undefined`,
  `previewMode: currentPreviewMode || undefined`, and `paramValues`.
  `saveSession` (`live-browser.js:9985-10012`) writes the same three fields,
  plus `appRoot: APP_ROOT || undefined`.
- `injectVariantsFromSource` builds
  `http://localhost:PORT/source?token=<TOKEN>&path=<encodeURIComponent(filePath)>`
  (`live-browser.js:6686`). The server route
  (`crates/live/src/live_server.rs:886-926`) requires a valid token, rejects an
  empty path or a path with `..` with status 400, resolves the path against
  the server working directory, canonicalizes both sides, rejects a target
  outside the root with status 403, and returns status 404 when the file is
  missing. A success returns the raw file as `text/html; charset=utf-8`.

The ignores global is one of the prelude values. The server builds it with
`collect_project_detector_ignores` (`crates/live/src/project_ignores.rs:40-130`)
from every configuration root the session spans, not only the application
root. It unions `ignoreRules` and `ignoreFiles`, deduplicates `ignoreValues`
by rule, value, and sorted files, and adds `roots` and `pageFiles` from the
live inject configuration. Section 3 defines the entry schema and the
resolution.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:28, 204-206, 230, 6686, 8119-8145,
9757-9800, 9985-10023`; `skill/scripts/live-browser-session.js:43-88`;
`crates/live/src/browser_assets.rs:77-124`;
`crates/live/src/project_ignores.rs:40-130`;
`crates/live/src/live_server.rs:701-708, 886-926`.

### The event shapes

```text
POST /events  { type: 'generate', id, action, freeformPrompt?, count,
                mode?: 'insert', pageUrl, element, comments?, strokes?,
                insert?, placeholder?, agentTarget? }
              { type: 'checkpoint', id, revision, revisionDomain: 'browser',
                owner, phase, reason, pageUrl, expectedVariants,
                arrivedVariants, visibleVariant, sourceFile?, previewFile?,
                previewMode?, paramValues }
              { type: 'accept', id, variantId, pageUrl, clientSentAt, paramValues? }
              { type: 'discard', id }

GET /events (SSE) messages: connected, live_bar, agent_polling,
  agent_target, agent_phase, variant_progress, steer_done, manual_edit_*,
  done, complete, accept, agent_done, discarded, error
```

The `generate` event carries `element`, which is the output of `extractContext`
(`live-browser.js:1014-1067`): the tag name, id, classes, an anchor selector
and how many elements it matches, sanitized text and outer HTML, a fixed list
of computed styles, the custom CSS properties in scope, the parent context,
and the bounding rect. The next two subsections define the anchor selector and
the sanitizer exactly.

The `element` field keys, in order:

| Key | Type | Meaning |
|---|---|---|
| `tagName` | string | The lower-cased tag name. |
| `id` | string or null | The element id, or null. |
| `classes` | array of strings | The class list. |
| `anchor` | string or null | A mechanical-bake selector: `#id`, or `tag.class1.class2`, from identifier-safe ids and classes only. The subsection below gives the exact rule. |
| `anchorMatches` | number or null | How many elements `anchor` matches right now; null when there is no anchor or the selector throws. |
| `textContent` | string | Sanitized-clone text, cut to 500 code units. |
| `outerHTML` | string | Sanitized-clone HTML, cut to 10000 code units. |
| `computedStyles` | object | Fourteen hyphenated computed-style keys: `font-family`, `font-size`, `font-weight`, `line-height`, `color`, `background`, `background-color`, `padding`, `margin`, `display`, `position`, `gap`, `border-radius`, `box-shadow`. |
| `cssCustomProperties` | object | Custom properties starting with `--` found in the page's style sheets, with their computed values. |
| `parentContext` | string or null | The parent's opening tag, for example `<div id="x" class="y">`. |
| `boundingRect` | object | `{ width, height }`, rounded from the element's rectangle. |

### The anchor builder

`anchor` is the selector that a mechanical bake uses to attach lasting rules
to the picked element. These lines build it
(`skill/scripts/live-browser.js:1034-1040`):

```js
// live-browser.js:1034-1040
const cssIdent = (s) => /^[A-Za-z_-][\w-]*$/.test(s);
const anchorClasses = [...el.classList].filter(cssIdent);
const anchor = el.id && cssIdent(el.id)
  ? '#' + el.id
  : (anchorClasses.length ? el.tagName.toLowerCase() + '.' + anchorClasses.join('.') : null);
let anchorMatches = null;
if (anchor) { try { anchorMatches = document.querySelectorAll(anchor).length; } catch { anchorMatches = null; } }
```

The identifier test is `^[A-Za-z_-][\w-]*$`. The first character must be an
American Standard Code for Information Interchange (ASCII) letter (A-Z or
a-z), an underscore, or a hyphen. Each later character must be an ASCII
letter, a digit, an underscore, or a hyphen. The test does not escape
characters. A leading digit fails. A non-ASCII character fails.

The builder uses the id first. If `el.id` is not empty and it passes the
identifier test, `anchor` is `#` and the id. The builder does not add classes
in this case.

Otherwise the builder takes the class list in `classList` order. It keeps
only the class names that pass the same test. If at least one class name
remains, `anchor` is the lower-cased tag name, then a dot and each kept class
name, in the same order. For example: `div.card.featured`. If no class name
remains, `anchor` is `null`. The `classes` payload field is different: it is
the full `[...el.classList]` with no filter. Only `anchor` filters the class
list.

`anchorMatches` is the number of elements that `document.querySelectorAll`
returns for `anchor` at that moment. It is `null` when `anchor` is `null` or
when the selector throws. The identifier test is not a full CSS syntax check.
For example, a single hyphen passes the test, but `#-` and `.-` are invalid
selectors, so `anchorMatches` is `null` for them.

### The context sanitizer

`textContent` and `outerHTML` come from `sanitizedContextClone(el)`
(`skill/scripts/live-browser.js:1008-1012`). That function makes a deep clone
with `el.cloneNode(true)`, then runs two cleanup functions. It is not a
general HTML sanitizer. It removes live chrome and manual-edit runtime state.
All other markup stays.

The steps, in order:

1. Remove parked chrome (`live-browser-dom.js:194-198`). If the picked
   element contains the top-layer host, the clone removes the node with id
   `impeccable-live-top-layer` and its whole subtree. The prefix is
   `impeccable-live`, and the host id is the prefix and `-top-layer`. This is
   the chrome that parks inside a modal `<dialog>`. No other chrome node is
   removed by this step.
2. Remove removed elements (`live-browser.js:979-984`). Remove each
   descendant that has the attribute `data-impeccable-removed`. Then remove
   that attribute from the root. A `querySelectorAll` call does not include
   the root, so a root with the attribute stays and only loses the attribute.
3. Restore split text (`live-browser.js:3548-3558`). Replace each descendant
   with `data-impeccable-text-wrap="true"` by a text node of its text
   content. Then call `parent.normalize()` to merge adjacent text nodes.
4. Remove edit attributes (`live-browser.js:986-1003`). First record the root
   and each descendant that has `data-impeccable-editable`,
   `data-impeccable-original-text`, or `data-impeccable-text-wrap`. This
   recorded set is the input to step 5. Then remove those three attributes
   from every recorded node.
5. Undo edit styles. For every node in the set recorded in step 4 that had
   `data-impeccable-editable` or `data-impeccable-original-text`, remove the
   `contenteditable` attribute. Clear the inline declarations `user-select`,
   `cursor`, `outline`, and `-webkit-user-modify`. If the `style` attribute is
   then empty or only white space, remove the `style` attribute.
6. Keep everything else. Script and style elements, event-handler attributes,
   other `data-*` attributes, and all other inline declarations stay in the
   clone.

The two payload fields are then:

- `textContent`: `(clone.textContent || '').slice(0, 500)`. It is all
  descendant text of the sanitized clone, in document order, cut to 500
  Unicode Transformation Format 16-bit (UTF-16) code units. It is not
  trimmed, and white space is not collapsed.
- `outerHTML`: `(clone.outerHTML || '').slice(0, 10000)`. It is the serialized
  sanitized clone, cut to 10000 UTF-16 code units. The cut can end in the
  middle of a tag. A reader must treat the value as a prefix, not as valid
  markup.

### The inbound SSE message shapes

The browser's message switch is the authoritative list of what it consumes:

```js
// skill/scripts/live-browser.js:7816-8004 (case labels)
      switch (msg.type) {
        case 'connected':
        case 'live_bar':
        case 'agent_polling':
        case 'agent_target':
        case 'agent_phase':
        case 'variant_progress':
        case 'steer_done':
        case 'manual_edit_stashed':
        case 'manual_edit_discarded':
        case 'manual_edit_commit_started':
        case 'manual_edit_apply_reply_received':
        case 'manual_edit_apply_dispatched':
        case 'manual_edit_repair_needs_decision':
        case 'manual_edit_repair_rollback_done':
        case 'manual_edit_commit_done':
        case 'manual_edit_commit_failed':
        case 'done':
        case 'complete':
        case 'accept':
        case 'agent_done':
        case 'discarded':
        case 'error':
      }
```

The switch has 22 case labels. The effects section below has an entry for
every family, including the five terminal reply types.

Each of the 22 types is read in the `EventSource.onmessage` callback, so each
is an inbound `GET /events` SSE message. None is a local dispatch type. The
browser has no local path that builds one of these objects. The agent posts a
reply to the poll endpoint, and the server broadcasts that reply to every
`EventSource` client. The broadcast
(`crates/live/src/live_server.rs:1908-1938`) copies `type`, then each of `id`,
`message`, `file`, `sourceFile`, `previewFile`, `previewMode`, and `data` when
the reply has it. The broadcast adds no `seq`, no `ts`, and no
`sourceEventType`; `sourceEventType` is written to the journal only.

The poll flow chooses the completion type in
`completion_type_for_accept_result` (`crates/live/src/live_poll.rs:440-461`).
A handled discard returns `discarded`. A handled accept with carbonize returns
`agent_done`. A handled accept without carbonize returns `complete`. A failed
discard, a failed accept, or an unhandled accept with `previewMode` equal to
`svelte-component` returns `error`.

Each message is one JavaScript Object Notation (JSON) object. The shapes:

- `connected`: `{ type, hasProjectContext: boolean, agentPolling: boolean,
  hideLiveBar: boolean, activeSessions: [session summary] }`. Each session
  summary carries the keys `id`, `phase`, `pageUrl`, `sourceFile`,
  `previewFile`, `previewMode`, `expectedVariants`, `arrivedVariants`,
  `visibleVariant`, `checkpointRevision`, `browserCheckpointRevision`,
  `publicationCheckpointRevision`, `paramValues`, `generationPhase`,
  `generationCompletedAt`, `generationCanceled`, `cancelReason`,
  `mountedVariants`, `mountFailures`, and `renderState`.
- `live_bar`: `{ type, hidden: boolean }`.
- `agent_polling`: `{ type, connected: boolean }`.
- `agent_target`: `{ type, targetId, selector, text?, index?, action, count,
  prompt?, dryRun?, hideLiveBar? }`. `selector` and `action` are `string |
  null`, and `count` is `number | null`.
- `agent_phase`: `{ type, id, phase, at, ...details }`. The details commonly
  carry `arrivedVariants`, `expectedVariants`, and `checkpointReason`. The
  browser reads `id` and `phase` only.
- `variant_progress`: `{ type, id, file, sourceFile?, previewFile,
  previewMode, arrivedVariants, expectedVariants, publicationKind }`.
  `publicationKind` is `"variants"` or `"params"`.
- `steer_done`: `{ type, id, message?, file?, sourceFile?, previewFile?,
  previewMode?, data? }`. The browser reads `id`, `message`, and `file`.
- `done`: `{ type, id, message?, file?, sourceFile?, previewFile?,
  previewMode?, data? }`. A redelivered copy (for a tab that reconnected after
  the fact) adds `redelivered: true`.
- `complete`: `{ type: 'complete', id, message?, file?, sourceFile?,
  previewFile?, previewMode?, data? }`. `id` names the finished session. The
  server returns this type for a handled accept without carbonize. The browser
  treats it as the end of the foreground session.
- `accept`: the same envelope as `complete`. The switch groups the two cases
  because both close the awaited accept window and call
  `maybeCompleteAcceptedSession`. The standard completion calculator does not
  return `accept`. This case covers a harness or legacy reply that types the
  accept completion `accept`; the source test calls it a harness accept reply.
- `agent_done`: `{ type: 'agent_done', id, message?, file?, sourceFile?,
  previewFile?, previewMode?, data? }`. `data` is normally
  `{ carbonize: true }` for a carbonize accept. The handler acts only when
  `msg.data.carbonize === true`, so a late generation `agent_done` for the same
  id does not close the accept window.
- `discarded`: `{ type: 'discarded', id, message?, file?, sourceFile?,
  previewFile?, previewMode?, data? }`. The server returns this type for a
  handled discard. The server also journals
  `{ type: 'discarded', id, orphaned: true }` for an orphan discard
  (`crates/live/src/live_server.rs:1312-1317`), but it does not broadcast that
  journal entry. The journal entry is durable state only; the browser cleans up
  locally after it sends the orphan discard.
- `error`: `{ type: 'error', id, message?, file?, sourceFile?, previewFile?,
  previewMode?, data? }`. `message` carries the failure text. `id` names the
  failed session. The handler gives an accept failure, a generation failure,
  and a steer failure different effects.

Every manual-edit activity message shares one envelope: a monotonic `seq`, the
`type`, and an ISO-8601 `ts`, then the caller's detail keys. The browser
consumes nine of these types:

| Type | Detail keys beyond `seq`, `type`, `ts` |
|---|---|
| `manual_edit_stashed` | `id`, `pageUrl`, `opCount`, `pendingCount`, `totalCount`, `hintedFileCount` |
| `manual_edit_discarded` | `pageUrl`, `ref?`, `discarded`, `canceledApplyIds?`, `transactionRollback?`, `totalCount` |
| `manual_edit_commit_started` | `pageUrl`, `repairOnly`, `pendingCount`, `totalCount`, `recoveredTransaction?`, `pendingEntryCount`, `pendingOpCount` |
| `manual_edit_apply_reply_received` | `id`, `pageUrl`, `chunk?`, `repair?`, `status`, `appliedCount`, `failed`, `fileCount`, `noteCount` |
| `manual_edit_apply_dispatched` | `id`, `pageUrl`, `chunk?`, `repair?`, `entryCount`, `opCount`, `fileCount` |
| `manual_edit_repair_needs_decision` | `pageUrl`, `provider`, `transactionId`, `repair?`, `failed`, `files`, `remainingCount`, `totalCount` |
| `manual_edit_repair_rollback_done` | `action`, `pageUrl`, `rollback?`, `remainingCount`, `totalCount`, `perPage` |
| `manual_edit_commit_done` | `pageUrl`, `provider?`, `reason?`, `repair?`, `appliedCount`, `failedCount`, `failed`, `files`, `warnings?`, `rolledBackFiles`, `rollbackFailures?`, `unreportedFiles?`, `noteCount`, `cleared`, `remainingCount`, `totalCount` |
| `manual_edit_commit_failed` | `pageUrl`, `provider`, `error`, `message`, `transactionId?` |

### What the browser does with each message

The switch above names all 22 messages. This list gives the effect of each
one on the state, the variant counters, the bar, the highlight, and the durable
session (`live-browser.js:7813-8017`). The five terminal reply types appear
here and in the switch list, so the two lists agree.

- `connected`: applies `hideLiveBar` to the global bar; stores
  `hasProjectContext` and shows a PRODUCT.md toast when it is false and the
  helper did not hide the bar; updates the agent-polling indicator; starts the
  status poll; calls `restoreFromActiveSessions` to adopt a durable server
  session when the page URL matches and the phase is adoptable; calls
  `recoverMissedGenerationCompletion` to pull finished variants from source
  after a missed `done`; sets `PICKING` when the state is `IDLE` and pick or
  insert is active; and syncs the cursor and chat focus. It can restore the
  variant counters through `restoreFromActiveSessions`, but the handler does
  not increment them.
- `live_bar`: calls `applyLiveBarPreference(msg.hidden === true)`. It sets the
  global bar display to `none` or restores the saved display value. It changes
  no state, counter, highlight, or session.
- `agent_polling`: calls `syncAgentPollingUi(!!msg.connected)`. It changes the
  brand mark, dot, aria label, and tooltip. It changes no session.
- `agent_target`: first claims a server lease. A hidden tab waits 150 ms so a
  visible tab can win. If the claim fails it reports a decline and does
  nothing. If the claim succeeds, it resolves the target element, sets
  `selectedElement`, calls `beginNewLiveConfiguration` (revision increment and
  `CONFIGURING`), shows the highlight, clears annotations, opens the
  annotation overlay, shows the configure bar, suppresses the edit badge,
  starts scroll tracking, and prefetches related context. It sets
  `selectedAction`, `selectedCount`, and the prompt, then calls `handleGo`.
  `handleGo` mints a new session id, sets `expectedVariants` to the count, sets
  `arrivedVariants` and `visibleVariant` to 0, and enters `GENERATING`. It
  then reports the result to the server. So this message is the only one that
  starts a session from the server side.
- `agent_phase`: for the current session in `GENERATING` or `CYCLING`, it
  advances `generationPhase` only when `shouldAdvancePhase` allows it (a known
  lower rank cannot replace a known higher rank), rebuilds the bar for
  `cycling` or `generating`, and saves the session. It changes no variant
  counter and no highlight.
- `variant_progress`: for the current session, a `publicationKind` of `params`
  sets `parameterGenerationState = 'loading'`; it calls
  `rememberSessionFileMeta(msg)` to refresh the source and preview file
  identities; for a framework component preview it injects the manifest to
  mount the streamed variants. For a normal source page it deliberately does
  not inject from source, because Hot Module Replacement (HMR) owns the DOM
  during generation. The
  variant MutationObserver, not this message, updates `arrivedVariants`.
- `steer_done`: calls `maybeCompleteSteer`. It unlocks the steer chat with the
  message and file, and for a Svelte file it shows a reload toast after
  4500 ms. It changes no live variant state.
- `manual_edit_*` (nine types): `handleManualEditActivity` updates the
  pending-edit counter, the apply progress, the repair state, or the decision
  card for the current page. It does not change the live session, bar,
  highlight, or variant counters.
- `done`: first tries `maybeCompleteSteer`. Then it calls
  `rememberSessionFileMeta(msg)`. For a component preview with a current
  preview file it injects the Svelte manifest and stops. When
  `arrivedVariants >= expectedVariants > 0` it moves `GENERATING` to `CYCLING`,
  hides the shader, shows the cycling bar, disables inline edit, refreshes the
  parameter panel, and completes a pending parameter publication. When the
  count is not complete and `msg.file` exists, it waits 750 ms and calls
  `injectVariantsFromSource(msg.file, msg.id, { generationCompleted: true })`
  if the session is still `GENERATING`. When there is no file, it waits
  2000 ms and shows the "retrace the path" toast. It does not increment the
  counters.
- `complete` and `accept`: if either names the session awaiting an accept
  result, they clear `awaitingAcceptResult`. They call
  `maybeCompleteAcceptedSession`, which marks the session handled, commits a
  Svelte accepted DOM when needed, sets `CONFIRMED`, updates the bar, and calls
  `scheduleAcceptCleanup`. This ends the foreground session.
- `agent_done`: acts only when `msg.data.carbonize === true`. It clears the
  awaiting accept window and calls `maybeCompleteAcceptedSession`. A late
  generation `agent_done` does not close the accept window.
- `discarded`: when the id is the current session, it calls
  `markSessionHandled` and `cleanup()`. The bar and highlight go away,
  observers and the scroll lock stop, the saved session clears, and the state
  returns to `PICKING`.
- `error`: if the pending accept names the session, it clears the pending
  accept, returns to `CYCLING`, hides the shader, updates the bar, and shows
  "try Accept again". Else if an accepted session is still awaiting its
  result, it clears the marker and shows a late-failure toast that the variant
  may not be saved. Else it tries `maybeCompleteSteer`. It always logs the
  error and shows a toast. When the id is the current session, it calls
  `markSessionHandled` and `cleanup()`, which ends the session. When the id
  matches only a stored session, it clears the stored session, hides the bar,
  and sets `PICKING`.

The stream has its own retry rule. `sseRetries` resets on `onopen` and on
every message. On `onerror` it increments the count and lets `EventSource`
reconnect while the count is 20 or less. Above 20 it closes the stream and
calls `handleServerLost`, which hides the chrome, stops the observers and the
scroll lock, keeps the local session and current state when a session exists,
and otherwise sets `IDLE` (`live-browser.js:8017-8038`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:4531-4580, 7505-7535, 7686-7800, 7813-8038,
9948-9982, 11541-11558, 11807-11830`;
`crates/live/src/live_server.rs:1872-1938`;
`crates/live/src/live_poll.rs:440-461, 495-570`;
`tests/live-browser-source.test.mjs:427-456`;
`tests/live-e2e/agent.mjs:2228-2312`.

## 3. How it works internally

### The state machine

```js
// live-browser.js:138-149 (state variables)
  let state = 'IDLE';
  let hoveredElement = null;
  let selectedElement = null;
  let currentSessionId = null;
  let liveInteractionRevision = 0;
  let expectedVariants = 0;
  let arrivedVariants = 0;
  let visibleVariant = 0;
  let generationPhase = null;
```

```js
// live-browser.js:2094-2107
  function setLiveState(next) {
    state = next;
    window.__IMPECCABLE_LIVE_STATE__ = next;
    retryDeclinedAgentTargets();
    syncPageInteractionCursor();
    syncSteerQueueHint();
  }

  function beginNewLiveConfiguration() {
    liveInteractionRevision += 1;
    setLiveState('CONFIGURING');
  }
```

The states are `IDLE`, `PICKING`, `CONFIGURING`, `EDITING`, `GENERATING`,
`CYCLING`, `SAVING`, and `CONFIRMED`. `liveInteractionRevision` fences stale
async work: an older accept, discard, or deferred recovery cannot act over a
replacement configuration.

### The picker

`pickable` decides what may be picked: an element node, not in the skip tag
set, not owned by the chrome, and at least 20 by 20 pixels.

```js
// live-browser-dom.js:23-33
    function own(el) {
      return el && (el.id?.startsWith(prefix) || el.closest?.('[id^="' + prefix + '"]'));
    }

    function pickable(el) {
      if (!el || el.nodeType !== 1) return false;
      if (tagsToSkip.has(String(el.tagName || '').toLowerCase())) return false;
      if (own(el)) return false;
      const r = el.getBoundingClientRect();
      return r.width >= 20 && r.height >= 20;
    }
```

The picker refuses elements by tag. The set is defined once in
`live-browser.js` as `SKIP_TAGS` and handed to the DOM helpers as `skipTags`,
where the parameter is renamed `tagsToSkip`:

```js
// skill/scripts/live-browser.js:101-103
  const SKIP_TAGS = new Set([
    'html', 'head', 'body', 'script', 'style', 'link', 'meta', 'noscript', 'br', 'wbr',
  ]);
```

The set, exactly: `html`, `head`, `body`, `script`, `style`, `link`, `meta`,
`noscript`, `br`, `wbr`. `pickable` rejects an element whose lower-cased tag
name is in the set.

Hover and click drive the pick:

```js
// live-browser.js:8202-8210, 8266-8285 (abridged)
    let target = document.elementFromPoint(e.clientX, e.clientY);
    if (own(target)) return;
    // Too small to pick (a bare <label>, an icon): take the nearest ancestor that is.
    while (target && !pickable(target)) target = target.parentElement;
    if (!target || target === hoveredElement) return;
    hoveredElement = target;
    showHighlight(target);
    ...
    if (!hoveredElement || !pickable(hoveredElement)) return;
    e.preventDefault();
    e.stopPropagation();
    selectedElement = hoveredElement;
    beginNewLiveConfiguration();
    showHighlight(selectedElement);
    clearAnnotations();
    showAnnotOverlay(selectedElement);
    showBar('configure');
    renderEditBadge('idle');
    startScrollTracking();
```

#### The highlight box

`initHighlight` (`skill/scripts/live-browser.js:367-392`) builds two fixed
elements and appends each with `uiAppend`, so both mount in the live chrome
root: `<body>`, the top-layer host while a modal `<dialog>` is open, or an
adapter shadow root (`live-browser-dom.js:237-244`):

- `#impeccable-live-highlight`: the outline. It is a `div` with
  `position: fixed`, initial `top: 0`, `left: 0`, `width: 0`, `height: 0`, a
  2-pixel solid border in the brand colour `oklch(84% 0.19 80.46)` (kinpaku
  gold), a 3-pixel border radius, `box-sizing: border-box`,
  `pointer-events: none`, `z-index: 100001` (`Z.highlight`),
  `display: none`, `opacity: 0`, and a transition on `top`, `left`, `width`,
  and `height` at 140 milliseconds and on `opacity` at 150 milliseconds.
- `#impeccable-live-tooltip`: the tag label. It is a `div` with
  `position: fixed`, `pointer-events: none`, `z-index: 100002`
  (`Z.highlight + 1`), `display: none`, a monospaced font at 10 pixels, and a
  transition on `top`, `left`, and `opacity`.

`showHighlight(el)` (`skill/scripts/live-browser.js:405-443`) returns early
when `el` is null, when `highlightEl` is null, or when `el` has the attribute
`data-impeccable-insert-placeholder`. It measures the element it was given
with `el.getBoundingClientRect()`. It never calls `document.elementFromPoint`.
It sets the fixed box to these values:

- `top` = `r.top - 2` pixels.
- `left` = `r.left - 2` pixels.
- `width` = `r.width + 4` pixels.
- `height` = `r.height + 4` pixels.

The 2-pixel outset on each side puts the 2-pixel border outside the element
border box, so the outline does not cover the content. On the first show, or
after `hideHighlight`, the function disables the transition, snaps to the
rectangle, forces a reflow with `void highlightEl.offsetWidth`, restores the
transition, and then fades in. Later moves animate from the old rectangle to
the new one.

The tooltip goes above the element at `r.top - 20`. When that value is less
than 4 pixels from the top of the viewport, the tooltip goes below at
`r.bottom + 4`. Its left edge is `Math.max(4, r.left)`, clamped to the 4-pixel
margin. Its text is `desc(el)`: the lower-cased tag name, then `#id`, or the
first two classes. The tooltip is hidden in `CONFIGURING` and `EDITING`,
because the bar selection pill already shows the tag.

Both elements are non-hit-testable: each sets `pointer-events: none`. This is
required, not cosmetic. The hover handler resolves the target with
`document.elementFromPoint(e.clientX, e.clientY)`. A hit-testable highlight at
`z-index: 100001` would be returned instead of the page element under the
pointer. `own(target)` would then be true, and the handler would return
without updating the hover. Because the outline sets `pointer-events: none`,
the hit test ignores it, the point falls through to the page element, and a
click also reaches the page. The tooltip is non-hit-testable for the same
reason: it sits above the element and could cover a neighbouring pick target.

`own(target)` is the separate guard for chrome that must accept input. It
returns true when the node id starts with `impeccable-live`, or when the node
is inside an ancestor whose id starts with that prefix
(`el.closest('[id^="impeccable-live"]')`). `pickable` calls `own` as well. The
hover walk `while (target && !pickable(target)) target = target.parentElement;`
stops on the first pickable ancestor; `own` stops that walk from leaving page
content and entering chrome. The click handler also returns on
`own(e.target)`, so a click on chrome never selects the page element behind
it. The bar, the action picker, and the panels set `pointer-events: auto`, so
they are hit-testable; `own` is what keeps a pointer over them from selecting
the page. The inline edit tree is the special case: `defangOutsideHandlers`
(`live-browser-dom.js:272-290`) sets `pointer-events: auto` with the important
flag on a parked chrome root and stops `pointerdown`, `mousedown`, and
`focusin` from propagating.

The source test `tests/live-browser-source.test.mjs:20-40` checks this
contract: a small label resolves to its pickable ancestor, and a chrome hit
returns no hover and no highlight.

The document listens in capture so page handlers see the chrome first, and
`defangOutsideHandlers` stops page events from bubbling into parked chrome
(`live-browser-dom.js:272-290`). A modal `<dialog>` is handled by
`watchModalDialogs` (`live-browser-dom.js:123-190`): the chrome parks inside a
popover inside the topmost open dialog, because nodes outside a modal are
inert and no z-index reaches them.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:367-448, 8175, 8202-8210, 8266-8285`;
`skill/scripts/live-browser-dom.js:23-33, 202-244, 272-290`;
`tests/live-browser-source.test.mjs:20-40`.

### Go: capture and the generate event

```js
// live-browser.js:8525-8554, 8580-8593 (abridged)
    currentSessionId = id8();
    expectedVariants = selectedCount;
    arrivedVariants = 0;
    visibleVariant = 0;
    generationPhase = 'queued';
    ...
    const elForCapture = selectedElement;
    pickedAnchorSnapshot = buildPickedAnchorSnapshot(elForCapture);
    const captureRect = elForCapture.getBoundingClientRect();
    pickedAnchorViewportTop = captureRect.top;
    const snapshot = {
      comments: annotState.comments.map(c => ({ x: c.x, y: c.y, text: c.text })),
      strokes: annotState.strokes.map(s => ({ points: s.points.map(p => [p[0], p[1]]) })),
    };
    const basePayload = {
      type: 'generate', id: currentSessionId,
      action: selectedAction,
      freeformPrompt: prompt || undefined,
      count: selectedCount,
      pageUrl: location.pathname,
      element: extractContext(elForCapture),
    };
    ...
    setLiveState('GENERATING');
    showBar('generating');
    saveSession();
    writeScrollY(window.scrollY);
    if (variantObserver) variantObserver.disconnect();
    variantObserver = startVariantObserver(currentSessionId);
    startScrollLock(currentSessionId, window.scrollY, pickedAnchorViewportTop);

    captureAndEmit(elForCapture, basePayload, snapshot, captureRect);
```

`captureAndEmit` (`live-browser.js:9002-9058`) sends a plain generate
immediately, but waits to capture, upload, and attach a screenshot only when
the user drew annotations, because an unannotated screenshot biases the model
toward the current rendering. The capture feeds a WebGL shader overlay, the
generating wait animation.

#### Annotation capture and the screenshot upload

The annotation overlay stores comments and strokes in element-local CSS
pixels. `positionAnnotOverlay` puts the fixed overlay at the element's
`getBoundingClientRect()` origin and size, and sets the stroke Scalable Vector
Graphics (SVG) `viewBox` to `0 0 <width> <height>`
(`live-browser.js:569-578`). `localCoords`
subtracts the overlay rectangle origin from the pointer client coordinates
(`live-browser.js:621-624`). A click adds
`annotState.comments.push({ x, y, text: '' })`; a drag adds
`annotState.strokes.push({ points: [[x, y], ...] })`
(`live-browser.js:798-804`). The origin is the top-left of the element border
box. The unit is one CSS pixel, so scroll and resize do not change a stored
point.

Capture uses the vendored `modern-screenshot` bundle. `captureElementToBlob`
(`live-browser.js:8931-8999`) waits for `document.fonts.ready`, collects
`@font-face` rules from every stylesheet, fetches cross-origin sheets, inlines
font URLs as base64 data URIs, and passes the CSS as `font.cssText`. The
capture scale is `Math.min(window.devicePixelRatio || 1, 2)`. When annotations
exist, the function makes a static target `position: relative`, appends a
detached annotation subtree sized to the element rectangle, and removes it
after capture (`live-browser.js:939-980`). The subtree uses the same
element-local coordinates and a `viewBox` of `0 0 <width> <height>`, so the
scale factor changes the raster size, not the stored coordinate space. The
output is a Portable Network Graphics (PNG) `Blob` from `domToBlob` or from
`canvas.toBlob(..., 'image/png')`. A capture error is logged, and generation
continues without a screenshot.

`captureAndEmit` (`live-browser.js:9002-9058`) sends a plain generate event
before capture when the user drew no annotations, because an unannotated
screenshot would bias the model. When annotations exist, it captures, uploads,
and then sends the generate event. The upload is:

```text
POST http://localhost:<PORT>/annotation?token=<encodeURIComponent(TOKEN)>&eventId=<encodeURIComponent(sessionId)>
Content-Type: image/png
Body: the raw PNG bytes (a Blob), not a data URL and not JSON
```

On success the server returns `{ "ok": true, "path": "<absolute path>" }`. The
driver reads `path` into `screenshotPath` and adds it to the generate event.
The server route (`crates/live/src/live_server.rs:994-1065`) enforces these
rules: the token must be valid; `eventId` must be 1 to 64 characters of ASCII
letters, digits, `_`, or `-`; `Content-Type` must be exactly `image/png`; and
the body must not exceed 10 mebibytes (MiB)
(`MAX_ANNOTATION_BYTES = 10 * 1024 * 1024`). The server writes
`<sessionDir>/<eventId>.png` in
`.impeccable/live/annotations/session-<random>/` and returns the absolute path.

The same rule applies to insert mode: the overlay is placed on the placeholder
element, and the stored coordinates are local to that placeholder.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:466-468, 569-578, 621-624, 798-804, 939-980,
8931-9058`; `crates/live/src/live_server.rs:44, 994-1065`;
`tests/live-e2e.test.mjs:1381-1439`, `tests/live-e2e/ui.mjs:360-371`.

### The variant loop

The server scaffolds a wrapper into the page source. Its shape:

```html
<div data-impeccable-variants="<sessionId>"
     data-impeccable-variant-count="3">
  <div data-impeccable-variant="original">...</div>
  <div data-impeccable-variant="1">...</div>
  <div data-impeccable-variant="2">...</div>
  <div data-impeccable-variant="3">...</div>
</div>
```

A MutationObserver counts the variant children as they arrive, by Hot Module
Replacement (HMR) or by source injection:

```js
// live-browser.js:7255-7361 (abridged)
  function startVariantObserver(sessionId) {
    let updating = false;
    const obs = new MutationObserver((mutations) => {
      if (updating) return;
      let dominated = false;
      for (const m of mutations) {
        if (m.target.closest?.('[data-impeccable-variants]')) { dominated = true; break; }
        for (const n of m.addedNodes) {
          if (n.nodeType !== 1) continue;
          if (n.dataset?.impeccableVariants || n.dataset?.impeccableVariant) { dominated = true; break; }
          if (n.querySelector?.('[data-impeccable-variants],[data-impeccable-variant]')) { dominated = true; break; }
        }
        if (dominated) break;
      }
      if (!dominated) return;

      const wrapper = findVariantsWrapper(sessionId);
      if (!wrapper) return;
      const variants = wrapper.querySelectorAll('[data-impeccable-variant]:not([data-impeccable-variant="original"])');
      const count = variants.length;
      if (count <= arrivedVariants) return;

      updating = true;
      arrivedVariants = count;
      generationPhase = arrivedVariants >= expectedVariants ? 'variants_ready' : 'variants_progress';
      if (visibleVariant === 0 && arrivedVariants > 0) {
        const saved = loadSession();
        const savedVisibleVariant = saved && saved.id === sessionId ? saved.visible : 0;
        visibleVariant = savedVisibleVariant > 0 && savedVisibleVariant <= arrivedVariants ? savedVisibleVariant : 1;
        showVariantInDOM(sessionId, visibleVariant);
        const visEl = pickVariantContent(wrapper, visibleVariant);
        if (visEl) selectedElement = visEl;
      }
      ...
      if (arrivedVariants > 0) {
        setLiveState('CYCLING');
        ...
      }
      saveSession();
      sendCheckpoint(
        arrivedVariants >= expectedVariants && expectedVariants > 0
          ? 'variants_ready'
          : 'variants_progress',
      );
      updating = false;
    });
    obs.observe(document.body, { childList: true, subtree: true });
    return obs;
  }
```

Visibility is expressed through one injected stylesheet, never inline
attributes on the variant divs. Those divs are scaffolded into page source, so
server-rendered frameworks hydrate them; toggling their attributes client-side
would trip a React hydration mismatch. A stylesheet rule has the same effect
without mutating any hydrated element:

```js
// live-browser.js:6930-6977
  const VARIANT_HIDE_DECL = 'display: none !important;';
  const VARIANT_SHOW_DECL = 'display: block !important;';

  function variantStateSelector(sessionId, num) {
    const wrapper = '[data-impeccable-variants="' + sessionId + '"]';
    const variant = num == null
      ? '[data-impeccable-variant]'
      : '[data-impeccable-variant="' + num + '"]';
    return wrapper + ' > ' + variant;
  }

  function updateVariantStateStylesheet(sessionId, num) {
    if (!sessionId || num == null || num < 1) return;
    let styleEl = document.getElementById(VARIANT_STATE_STYLE_ID);
    if (!styleEl) {
      styleEl = document.createElement('style');
      styleEl.id = VARIANT_STATE_STYLE_ID;
      (document.head || document.documentElement).appendChild(styleEl);
    }
    const hideOthers = variantStateSelector(sessionId)
      + ':not([data-impeccable-variant="' + num + '"]) { ' + VARIANT_HIDE_DECL + ' }';
    const showVisible = variantStateSelector(sessionId, num)
      + ' { ' + VARIANT_SHOW_DECL + variantParamDecls(paramsCurrentValues) + ' }';
    styleEl.textContent = hideOthers + '\n' + showVisible + '\n';
  }
```

Cycling is `selectVariant` (`live-browser.js:6835-6868`): it clamps the index,
updates the stylesheet, saves the session, and queues a `variant_changed`
checkpoint. The visible content element is `pickVariantContent`
(`live-browser.js:6908-6919`), which skips `STYLE`, `SCRIPT`, `LINK`, `META`,
and `TEMPLATE` children and returns the single visual child, or the variant
div when there are several. Per-variant coarse knobs are declared on the
wrapper as `data-impeccable-params` and applied as CSS custom properties
(`--p-<id>`) or `data-p-<id>` attributes by `variantParamDecls`.

### The parameter declarations

A variant can declare coarse knobs on its own wrapper. The manifest is a JSON
array in the `data-impeccable-params` attribute of the
`[data-impeccable-variant="N"]` element (`live-browser.js:3120-3140`):

```html
<div data-impeccable-variant="1" data-impeccable-params='[
  {"id":"lightness","kind":"range","min":0.3,"max":0.7,"step":0.05,
   "default":0.5,"label":"Lightness"}
]'>...</div>
```

The entry schema is one object per knob:

| Key | Type | Meaning |
|---|---|---|
| `id` | string | The knob name. It becomes `--p-<id>` or `data-p-<id>`. |
| `kind` | string | `range`, `steps`, or `toggle`. |
| `default` | number, string, or boolean | The value on variant entry. A range value is a number, a steps value is one option value, and a toggle value is a boolean. |
| `label` | string | The visible label. The code falls back to `id`. |
| `min`, `max`, `step` | number, optional | Range bounds and increment. The defaults are `0`, `1`, and `0.05`. |
| `options` | array, required for `steps` | Each item is a string or an object `{ value, label }`. |

`parseVariantParams` reads the attribute as JSON and returns the array
(`live-browser.js:3228-3248`). A missing attribute, invalid JSON, or a
non-array value returns `[]`. For a Svelte component preview, the params come
from the session's sidecar map `paramsByVariant`, keyed by the visible variant
number, because a Svelte compiler cannot store JSON braces in an attribute.

`paramsCurrentValues` is an object `{ paramId: value }`. It mirrors the live
values of the visible variant during `CYCLING` (`live-browser.js:3139`).
`applyParamDefaults` clears the object and sets each `default`
(`live-browser.js:3275-3281`). `refreshParamsPanel` calls it on every variant
change, then applies kept values for the same session and variant when they
exist (`live-browser.js:5147-5172`). A saved value is used only when
`isValidSavedParamValue` accepts it: a range value is a finite number within
`min` and `max`, a toggle value is a boolean, and a steps value is one of the
declared option values (`live-browser.js:3306-3324`). When the state leaves
`CYCLING`, `paramsCurrentValues` becomes `{}`.

The value mapping has two forms:

- `variantParamDecls(values)` serializes numbers and booleans into CSS custom
  property declarations (`live-browser.js:6947-6959`). A number becomes
  ` --p-<id>: <number>;`. A boolean becomes ` --p-<id>: 1;` for true and
  ` --p-<id>: 0;` for false. Every other value, including a steps string,
  becomes an empty string and emits no declaration. The injected
  variant-state stylesheet adds these declarations to the visible variant rule,
  and `commitAcceptedVariantToDom` adds them to the accepted shell.
- `applyParamValue(variantEl, param, value)` writes the attribute form
  (`live-browser.js:3250-3273`). The attribute name is `data-p-<id>`. A
  `toggle` sets `data-p-<id>="on"` when true and removes the attribute when
  false. A `steps` sets `data-p-<id>="<value>"` with `String(value)`. A
  `range` writes no attribute. For a Svelte component mount only, `range` and
  `toggle` also set an inline `--p-<id>` value (`<number>` or `1`/`0`), because
  that mount has no scaffolded variant div. On the normal source path, range
  and toggle values reach the page only through the stylesheet, so a hydrated
  server-rendered div is never mutated.

In short: `range` uses `--p-<id>` only; `steps` uses `data-p-<id>` only; and
`toggle` uses `data-p-<id>="on"` plus `--p-<id>: 1|0`.

Every knob edit calls `noteParamEdited`, which saves the session and queues a
`param_changed` checkpoint. The accept event includes the same object as
`paramValues` when it is not empty (`live-browser.js:9489-9491`), and the
checkpoint payload includes it always.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:3120-3140, 3228-3281, 3306-3324, 5147-5172,
6947-6959, 9489-9491`; `docs/CLI-CONTRACT.md:1821-1826`.

### The DOM patch and the source read

When HMR does not land the variants in this tab, the driver reads the source
back and patches the live DOM itself:

```js
// live-browser.js:6686-6750 (abridged)
    const url = 'http://localhost:' + PORT + '/source?token=' + TOKEN + '&path=' + encodeURIComponent(filePath);
    fetch(url)
      .then(r => { if (!r.ok) throw new Error(r.status); return r.text(); })
      .then(html => {
        const parser = new DOMParser();
        const startMark = '<!-- impeccable-variants-start ' + sessionId + ' -->';
        const endMark = '<!-- impeccable-variants-end ' + sessionId + ' -->';
        const startIdx = html.indexOf(startMark);
        const endIdx = html.indexOf(endMark);
        const block = startIdx !== -1 && endIdx !== -1 && endIdx > startIdx
          ? html.slice(startIdx + startMark.length, endIdx).trim()
          : html;
        const doc = parser.parseFromString(block, 'text/html');
        const srcWrapper = doc.querySelector('[data-impeccable-variants="' + sessionId + '"]');
        ...
        const wrapper = srcWrapper.cloneNode(true);
        const origContent = srcWrapper.querySelector('[data-impeccable-variant="original"] > :first-child');
        if (!origContent) return;
        const liveEl = resolveLiveInjectionAnchor(origContent.outerHTML);
        if (!liveEl) {
          enterRecoveryWaitingForAnchor({ filePath, sessionId, srcWrapper,
            checkpointReason: 'variant_anchor_missing', trackScroll: false });
          return;
        }
        liveEl.parentElement.replaceChild(wrapper, liveEl);
        completeSourceInjection(wrapper, sessionId, { ...opts, filePath });
      })
```

`resolveLiveInjectionAnchor` (`live-browser.js:5430-5466`) finds the live
element that matches the source's `original` markup, by id first, then tag and
class, then text. `completeSourceInjection` (`live-browser.js:6572-6632`)
counts the variants, restores the visible one from the saved session, sets the
state to `CYCLING`, and positions the bar. When the wrapper is not in source
at all, the session is an orphan and self-discards after retries.

#### Anchor recovery and the orphan retry budget

`resolveLiveInjectionAnchor(originalMarkup)` (`live-browser.js:5430-5461`)
parses the original markup into one element and tries three candidates in
order: `selectedElement`, the element from `pickedAnchorSnapshot`, and a
document-wide search for the original markup. It accepts the first candidate
that `elementMatchesOriginalMarkup` accepts. If none passes, it applies a
weaker fallback to `selectedElement` only: the tag must match, then a matching
id returns it, then zero original classes returns it, and then at least one
shared class returns it.

`elementMatchesOriginalMarkup` (`live-browser.js:5346-5365`) applies these
rules in order:

1. The candidate must be usable: it has a parent, it is in the document body,
   it is not chrome, and it is not inside a variants or carbonize wrapper.
2. A non-empty original `id` is decisive. The candidate id must equal it.
   Tag, class, and text are not checked.
3. The tag name must be equal.
4. If the original has identifier-safe classes, the candidate must contain
   every one of them.
5. If the original has no such classes and its trimmed text is at least 4 code
   units, the texts must match in one direction: the live text contains the
   first 40 code units of the original text, or the original text contains the
   first 40 code units of the live text.

The text-only search in `findLiveElementForOriginalMarkup`
(`live-browser.js:5390-5428`) has a tie-break. It scans candidates in document
order and keeps the candidate with the smallest trimmed text length. A later
candidate replaces the current best only when its length is strictly smaller,
so equal-length candidates keep the first one in document order.
`findLiveElementFromAnchorSnapshot` (`live-browser.js:5367-5388`) tries the
snapshot id first, then the tag candidates in document order, and returns the
first one that passes the class and text tests.

`enterRecoveryWaitingForAnchor` (`live-browser.js:5490-5502`) does not use a
timer or a retry count. It sets `recoveryWaitingForAnchor = true`, sets
`selectedElement = document.body`, sets the state to `GENERATING`, shows the
generating bar, starts scroll tracking unless `trackScroll === false`, and
saves the session. When it has `filePath`, `sessionId`, and `srcWrapper`, it
calls `waitForVariantAnchorAndRetry`. Otherwise it queues the checkpoint
reason when it has one.

`waitForVariantAnchorAndRetry` (`live-browser.js:5466-5489`) arms one
`MutationObserver` on `document.body` with `childList` and `subtree`. On each
mutation it retries when either the session wrapper appears or
`resolveLiveInjectionAnchor` returns an element with a parent. It then
disconnects and calls `injectVariantsFromSource` again. There is no maximum
count and no interval; it waits for the DOM to change.

The bounded retry budget belongs to the source fallback and the orphan probe.
Both use `COMPLETED_SOURCE_FALLBACK_RETRIES = 3` and
`COMPLETED_SOURCE_FALLBACK_RETRY_MS = 1200` (`live-browser.js:6484-6485`). An
attempt starts at 0. While `attempt < 3`, the code schedules the next read
after 1200 ms with `attempt + 1`. At attempt 3 it stops retrying. That is the
initial read plus three delayed retries.

The self-discard trigger is the orphan path only:

- A restored `CYCLING` session adds `orphanDiscard: true` unless it uses a
  framework component preview (`live-browser.js:9936-9941`).
- For a normal source file, a read that does not contain
  `[data-impeccable-variants="<id>"]` retries three times, then calls
  `discardOrphanedSession('variant wrapper missing from source')`
  (`live-browser.js:6710-6721`).
- For a JavaScript XML (JSX), TypeScript XML (TSX), Vue, or Svelte source
  file, `probeJsxWrapperForOrphan` reads
  the file as text. A read without the session marker retries three times, then
  discards. A status 404 counts as missing and also retries before discard.
  Any other read error keeps the session and shows a toast
  (`live-browser.js:6527-6562`).
- `discardOrphanedSession` sends `{ type: 'discard', id, orphaned: true }`,
  calls `markSessionHandled`, runs `cleanup({ instantChrome: true })`, and
  shows a toast (`live-browser.js:6489-6500`).

A generation that is still `GENERATING` does not self-discard on an absent
wrapper, because the wrapper may not be written yet.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:5346-5388, 5390-5428, 5430-5502, 6484-6500,
6527-6562, 6710-6721, 9936-9941`;
`tests/live-browser-source.test.mjs`.

### The session and checkpoints

The durable session is per-origin `localStorage`, with the id factory from
`live-browser-session.js` working on plain HyperText Transfer Protocol (HTTP)
origins where `crypto.randomUUID` does not exist:

```js
// live-browser-session.js:16-41 (abridged)
  function randomUUID(cryptoImpl) {
    const c = cryptoImpl === undefined ? root.crypto : cryptoImpl;
    try {
      if (c && typeof c.randomUUID === 'function') return c.randomUUID();
    } catch { /* fall through to getRandomValues */ }
    const bytes = new Uint8Array(16);
    let filled = false;
    try {
      if (c && typeof c.getRandomValues === 'function') {
        c.getRandomValues(bytes);
        filled = true;
      }
    } catch { /* fall through to Math.random */ }
    if (!filled) {
      for (let i = 0; i < 16; i++) bytes[i] = Math.floor(Math.random() * 256);
    }
    bytes[6] = (bytes[6] & 0x0f) | 0x40; // version 4
    bytes[8] = (bytes[8] & 0x3f) | 0x80; // RFC 4122 variant
    const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
    return hex.slice(0, 8) + '-' + hex.slice(8, 12) + '-' + hex.slice(12, 16)
      + '-' + hex.slice(16, 20) + '-' + hex.slice(20);
  }
```

```js
// live-browser.js:9985-10010 (abridged)
  function saveSession() {
    if (!currentSessionId) return;
    sessionState.saveSession({
      id: currentSessionId,
      appRoot: APP_ROOT || undefined,
      state, action: selectedAction, count: selectedCount,
      expected: expectedVariants, arrived: arrivedVariants, visible: visibleVariant,
      sourceFile: currentSourceFile || undefined,
      previewFile: currentPreviewFile || undefined,
      previewMode: currentPreviewMode || undefined,
      pageUrl: location.pathname,
      paramValues: { ...paramsCurrentValues },
      parameterState: parameterGenerationState,
      origin: sessionOrigin || undefined,
      insertPlaceholder: insertPlaceholderSnapshot || undefined,
      pickedAnchor: pickedAnchorSnapshot || undefined,
      pickedAnchorViewportTop: Number.isFinite(pickedAnchorViewportTop) ? pickedAnchorViewportTop : undefined,
      pageHash: location.hash || undefined,
      pageSearch: location.search || undefined,
    });
  }
```

`loadSession` (`live-browser.js:10013-10025`) discards a saved session stamped
with another project's `appRoot`, so two projects sharing a localhost port do
not hijack each other. Checkpoints journal progress to the server with a
monotonic revision:

```js
// live-browser.js:8119-8166
  function checkpointPayload(reason) {
    return {
      type: 'checkpoint',
      id: currentSessionId,
      revision: sessionState.nextCheckpointRevision(),
      revisionDomain: 'browser',
      owner: browserOwner,
      phase: String(state || '').toLowerCase(),
      reason,
      pageUrl: location.pathname,
      expectedVariants,
      arrivedVariants,
      visibleVariant,
      sourceFile: currentSourceFile || undefined,
      previewFile: currentPreviewFile || undefined,
      previewMode: currentPreviewMode || undefined,
      paramValues: { ...paramsCurrentValues },
    };
  }

  function queueCheckpoint(reason) {
    if (!currentSessionId) return;
    if (checkpointTimer) clearTimeout(checkpointTimer);
    checkpointTimer = setTimeout(() => {
      checkpointTimer = null;
      sendCheckpoint(reason);
    }, 120);
  }
```

`resumeSession` (`live-browser.js:10324-10501`) runs at init and after any
deferred wrapper arrival. It finds a `[data-impeccable-variants]` wrapper in
the DOM, restores the saved visible variant, re-arms the observer, and
re-establishes the scroll lock. A browser with no local record can adopt a
durable server session, but only when the session's `pageUrl` matches the
current page and its phase is adoptable.

### The source writeback

Accept and discard are server-side rewrites. The browser only reports the
intent and then reconciles the DOM:

```js
// live-browser.js:9480-9535 (abridged)
    const acceptPayload = {
      type: 'accept',
      id: currentSessionId,
      variantId: String(visibleVariant),
      pageUrl: location.pathname,
      clientSentAt: Date.now(),
    };
    ...
    setLiveState('SAVING');
    updateBarContent('saving');
    pendingAcceptedSession = { id: acceptedSessionId, variant: String(acceptedVariant), ... };
    saveSession();

    sendEvent(acceptPayload, { throwOnError: true })
      .then(() => {
        markSessionHandled();
        setLiveState('CONFIRMED');
        scheduleAcceptCleanup(pending);
      })
      .catch(() => {
        setLiveState('CYCLING');
        showToast('Could not confirm accept with the live server. Session kept for recovery; try Accept again.', 5000);
      });
```

The accepted variant is already the only visible child, so the driver does not
restructure framework-owned DOM. On a page with no HMR it commits the accepted
look itself, moving a scoped style and a `display: contents` shell so the
look survives until reload:

```js
// live-browser.js:9706-9733
  function scopeAcceptedCss(css, pending) {
    return css.replace(/\[\s*data-impeccable-variant\s*=\s*(["']?)([^"'\]\s]+)\1\s*(?:[is]\s*)?\]/gi, (_, __, variant) => (
      '[data-impeccable-accepted="' + pending.id + (variant === pending.variant ? '' : ':' + variant) + '"]'
    ));
  }

  function commitAcceptedVariantToDom(wrapper, pending) {
    const parent = wrapper.parentElement;
    if (!parent) return;
    const accepted = wrapper.querySelector('[data-impeccable-variant="' + pending.variant + '"]');
    if (accepted) {
      const style = wrapper.querySelector('style[data-impeccable-css]');
      if (style) {
        style.textContent = scopeAcceptedCss(style.textContent, pending);
        parent.insertBefore(style, wrapper);
      }
      accepted.removeAttribute('data-impeccable-variant');
      accepted.setAttribute('data-impeccable-accepted', pending.id);
      accepted.style.display = 'contents';
      accepted.style.cssText += variantParamDecls(pending.paramValues);
      parent.insertBefore(accepted, wrapper);
    }
    wrapper.remove();
  }
```

Discard is symmetric (`live-browser.js:9735-9744`): it sends `{ type:
'discard', id }` and cleans up with `restoreOriginal`. `markSessionHandled`
records the id so a later resume does not pick the session back up, and
`handledRuntimeWrapperReloadKey` stamps `sessionStorage` to bound a reload
loop when a framework refresh leaves a stale handled wrapper.

```mermaid
sequenceDiagram
    participant B as browser
    participant S as live server
    participant F as framework HMR
    B->>S: POST /events {type: accept, id, variantId}
    S-->>B: ok (accept intent durable)
    B->>B: setLiveState CONFIRMED, markSessionHandled
    S->>S: rewrite source to the accepted variant
    F-->>B: HMR swaps the wrapper
    Note over B: on a no-HMR page commitAcceptedVariantToDom instead
    B->>B: scheduleAcceptCleanup, then cleanupAcceptedSession
```

#### Accept cleanup and discard restoration

`scheduleAcceptCleanup(accepted)` (`live-browser.js:9557-9588`) releases the
foreground at once. It queues a microtask, so the delay is the end of the
current task, effectively 0 ms. The microtask returns when
`pendingAcceptedSession` no longer names the accepted session. For a Svelte
component preview it calls `commitAcceptedSvelteComponentToDom`. For a normal
page it finds the wrapper and calls `commitAcceptedVariantToDom` only when the
wrapper is not framework-owned. It then calls `cleanupAcceptedSession`.

For a non-Svelte page it also arms two delayed guards:

- `watchForHandledRuntimeWrapper(id, revision)` watches for a runtime wrapper
  for 12 seconds. A stale wrapper after 3 seconds causes one reload.
  `scheduleHandledRuntimeWrapperReload` caps the reload at 2 attempts with the
  `sessionStorage` key `impeccable-live-handled-wrapper-reload:<sessionId>`
  (`live-browser.js:10239-10266, 10280-10313`).
- After 1200 ms, `ensureAcceptedDomClean` checks that the accepted element is
  no longer inside a variants or carbonize wrapper. It restores the accepted
  HTML from the snapshot when the wrapper is gone, commits the accepted node
  when a static wrapper remains, and reloads after another 2000 ms when a
  framework-owned wrapper remains (`live-browser.js:9630-9680`).

`cleanupAcceptedSession` (`live-browser.js:9682-9709`) does not change the
accepted markup. It hides the bar and highlight, stops scroll tracking,
disconnects the variant observer, stops the scroll lock, removes the
variant-state stylesheet, clears the stored scroll position, clears the saved
session, resets the file metadata, clears the selection and hover, resets the
action and parameter state, and sets the state to `PICKING`.

Discard uses `cleanup({ restoreOriginal: true, instantChrome: true })`
(`live-browser.js:9735-9742, 10047-10131`). Its steps are:

1. If the session is a Svelte component preview, tear the mount down and
   restore its original child.
2. Otherwise, collect every wrapper with `[data-impeccable-variants="<id>"]`.
   With `restoreOriginal`, inject the discard stylesheet
   `#impeccable-discard-state-<id>`. That stylesheet hides every non-original
   variant and shows the original variant (`live-browser.js:6987-7005`).
3. After 2000 ms, remove the discard stylesheet. On a static or missed-HMR
   page, `releaseDiscardedStaticWrappers` replaces each wrapper with the first
   child of its original variant, or removes the wrapper when there is no such
   child (`live-browser.js:7016-7045`). On a framework-owned page, it removes
   the stylesheet and reloads when a wrapper remains.
4. Hide the bar and highlight, stop scroll tracking, disconnect the variant
   observer and the anchor retry observer, stop the scroll lock, remove the
   variant-state stylesheet, clear the stored scroll position, clear the saved
   session, reset the file metadata, clear the selection, and set `PICKING`.

So discard removes the wrapper, restores the original child, removes the
discard and variant-state stylesheets, and stops the scroll lock. Accept does
not restore the original; it keeps the accepted child.

`markSessionHandled` (`live-browser.js:10034-10037`) calls
`sessionState.markHandled(currentSessionId)`. The storage key is
`impeccable-live-session-handled`, because the session key is
`impeccable-live-session` and the handled key is the session key plus
`-handled` (`live-browser-session.js:50-51`). The value is a JSON array of
session ids. `markHandled` removes a duplicate, appends the new id, and keeps
only the last 8 ids with `slice(-8)` (`live-browser-session.js:126-131`).
Entries have no time expiry. They stay in `localStorage` until `clearHandled`
removes one, or until more than 8 newer handled sessions push them out. The
session storage reload stamp described above is separate: it has no time
expiry either, but it lives in `sessionStorage`, so it ends with the tab.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:9557-9588, 9630-9709, 9735-9742, 10034-10131,
10239-10313`; `skill/scripts/live-browser-session.js:50-51, 126-147`;
`tests/live-e2e-accept-cleanup-regression.test.mjs`.

### The project ignore resolver

When a detect scan starts, the driver resolves the project waivers for the
page and forwards them to the detect overlay. `resolveDetectIgnores`
(`live-browser-ignores.js:199-240`) reads `window.__IMPECCABLE_PROJECT_IGNORES__`
and returns `{ disabledRules, disabledValues, skipScan }`. Its glob matcher
supports `**`, `*`, `?`, and `{a,b}` alternation:

```js
// live-browser-ignores.js:59-96 (abridged)
  function globToRegex(glob) {
    let re = '^';
    let i = 0;
    while (i < glob.length) {
      const c = glob[i];
      if (c === '*') {
        if (glob[i + 1] === '*') {
          i += 2;
          if (glob[i] === '/') {
            re += '(?:.*/)?';
            i += 1;
          } else {
            re += '.*';
          }
        } else {
          re += '[^/]*';
          i += 1;
        }
      } else if (c === '?') {
        re += '[^/]';
        i += 1;
      } else if (c === '{') {
        const end = glob.indexOf('}', i);
        if (end === -1) { re += '\\{'; i += 1; continue; }
        const parts = glob.slice(i + 1, end).split(',').map((p) => p.replace(/[.+^$()|[\]\\]/g, '\\$&'));
        re += `(?:${parts.join('|')})`;
        i = end + 1;
      } else if (/[.+^$()|[\]\\]/.test(c)) {
        re += `\\${c}`;
        i += 1;
      } else {
        re += c;
        i += 1;
      }
    }
    re += '$';
    return new RegExp(re);
  }
```

`pageCandidates` (`live-browser-ignores.js:122-174`) turns the URL path into
the project-relative paths the page could be known as: the path itself, every
slash suffix, the served-root prefix, and, when the server resolved a page
file list and exactly one entry suffix-matches, that entry.

#### The ignore entry schema and precedence

`window.__IMPECCABLE_PROJECT_IGNORES__` is the object the server serializes.
It has five keys (`crates/live/src/project_ignores.rs:40-130`):

| Key | Type | Meaning |
|---|---|---|
| `ignoreRules` | array of strings | Rule names that are waived for the project. |
| `ignoreValues` | array of objects | Value waivers. Each entry is `{ rule, value, files? }`. |
| `ignoreFiles` | array of strings | Globs for whole files that are waived. |
| `roots` | array of strings | Served-root prefixes from the live inject configuration. |
| `pageFiles` | array of strings | Real page files from the inject configuration. The server omits the list when it has more than 500 entries. |

The browser also accepts a `file` string on one value entry and the server's
`files` array. It merges both into one file list.

`resolveDetectIgnores({ ignores, pathname })` (`live-browser-ignores.js:199-240`)
returns `{ disabledRules, disabledValues, skipScan }`. The precedence is:

1. `ignoreFiles`: if at least one glob matches a page candidate, return
   `{ disabledRules: [], disabledValues: [], skipScan: true }`. The scan does
   not run, so the detector answers with zero findings. This is the whole-file
   waiver.
2. `ignoreRules`: every non-empty rule is normalized to lower case, trimmed,
   and added to `disabledRules`. A rule suppresses every finding of that rule.
3. `ignoreValues` with `value: "*"`: this entry adds its rule to
   `disabledRules` only when it has at least one file glob and one glob matches
   the page. It never applies without a scope, because the command-line
   interface does not apply an unscoped wildcard.
4. All other `ignoreValues`: when the entry has file globs and none matches,
   the entry is skipped. Otherwise the code adds `{ rule, value }` to
   `disabledValues`. The detector bundle applies these values at finding
   assembly.
5. `skipScan` is `false` for every path except step 1.

Normalization is the same as the command-line interface
(`live-browser-ignores.js:39-57`). A rule is trimmed and lower-cased. A value
is trimmed, loses surrounding single or double quotes, changes `+` to a space,
collapses white space, and is lower-cased. An entry with an empty rule or an
empty value is ignored. A malformed config or a malformed global degrades to
no filtering.

Matching uses `pageCandidates` and `globToRegex`. A glob supports `**`, `*`,
`?`, and `{a,b}`. A candidate list starts with the URL path, decoded when
possible, with leading slashes removed and `index.html` added for a directory
URL, and then adds every slash suffix. When exactly one `pageFiles` entry
matches the path, that entry is the identity and its suffixes are added. When
zero or several entries match, the common ancestor of `roots` is prefixed to
the path. The ambiguity resolves toward showing the finding.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-ignores.js:39-57, 59-96, 122-174, 199-240`;
`crates/live/src/project_ignores.rs:40-130`;
`tests/live-browser-ignores.test.mjs`.

## 4. Reproduce it

The generation is server-side; this reproduces the page half. The variant
loop and DOM patch are the pieces that stand on their own.

1. Keep a state variable and a `selectedElement`.
2. On hover, use `document.elementFromPoint` and the 20-by-20 rule to choose a
   pickable element; highlight it with an outline div.
3. On Go, build a payload with `extractContext`, send it to the server, and
   arm a MutationObserver on `document.body` for `[data-impeccable-variant]`
   nodes.
4. When the wrapper mounts, count the variant children and flip to CYCLING.
5. Show exactly one variant by toggling one injected stylesheet rule; never
   mutate the variant divs' inline styles.
6. Save the session id, expected, arrived, and visible variant to
   `localStorage`, and send checkpoints.
7. On Accept, send the accept event; on a no-HMR page, commit the accepted
   node with `display: contents` and a scoped style.

A runnable variant-cycle loop:

```js
// Reproduce the variant loop without the Impeccable server.
function cycleVariants(wrapper, variants, visible) {
  // Wrapper: <div data-impeccable-variants="<sessionId>" data-impeccable-variant-count="N">
  const sessionId = wrapper.dataset.impeccableVariants;
  const styleId = 'impeccable-variant-state';
  let styleEl = document.getElementById(styleId);
  if (!styleEl) {
    styleEl = document.createElement('style');
    styleEl.id = styleId;
    document.head.appendChild(styleEl);
  }
  const sel = (num) => '[data-impeccable-variants="' + sessionId + '"] > ' +
    (num == null ? '[data-impeccable-variant]' : '[data-impeccable-variant="' + num + '"]');
  function render(num) {
    if (!sessionId || num == null || num < 1) return;
    if (num > variants.length) return;
    styleEl.textContent =
      sel(null) + ':not([data-impeccable-variant="' + num + '"]) { display: none !important; }\n' +
      sel(num) + ' { display: block !important; }';
    visible = num;
  }
  if (visible == null || visible < 1 || visible > variants.length) visible = 1;
  render(visible);
  return {
    show: render,
    visible: () => visible,
  };
}
```

## 5. Limits

- It needs the live server for generation, the SSE stream, `/source`, and
  `/events`. The page half alone cannot produce variants.
- It needs a live page. Picking, rects, and the MutationObserver do not exist
  on an HTML file alone.
- The source writeback is performed by the server. The browser reports accept
  and discard and reconciles the DOM; it never edits the file itself.
- The session cache is per origin, not a gate. The server session is the
  durable record, and adoption requires an exact page URL match.
- Framework-owned DOM is never structurally mutated on accept or discard;
  static pages get the `display: contents` fallback, and framework pages rely
  on HMR or a deferred reload.

## 6. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/scripts/live-browser.js`, `live-browser-dom.js`,
`live-browser-session.js`, `live-browser-ignores.js`.
