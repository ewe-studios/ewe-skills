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
The driver runs entirely in the page. It talks to the live server over five
endpoints:

- `POST /events` — outbound events (generate, steer, checkpoint, accept,
  discard).
- `GET /events` — inbound Server-Sent Events (SSE) stream.
- `GET /source?token=...&path=...` — reads the scaffolded source file back.
- `POST /annotation` — uploads an annotated screenshot.
- `GET /status?token=...` — reads server status for the polling indicator and
  for recovery.

The agent generation itself runs on the server side. The browser picks,
renders, cycles, and reports.

### The `/events` transport

The browser uses two directions of one endpoint.

- Outbound POST. `sendEvent` first sets `msg.token = TOKEN`. It then sends
  `POST http://localhost:<PORT>/events?token=<encodeURIComponent(TOKEN)>`
  with `Content-Type: application/json` and the event as the JSON body
  (`live-browser.js:8051-8104`). The token appears in two places: the query
  string, and the `token` field of the body. The query token authorizes the
  request and its Cross-Origin Resource Sharing (CORS) preflight. The server
  parses the body as JSON, compares its `token` field with the server token,
  and returns status 401 when the values differ
  (`crates/live/src/live_server.rs:1149-1175`). The server does not inspect
  the request content type: `parse_json_body` parses the body as JSON without
  a type check (`crates/live/src/live_server.rs:989-992`). The page always
  sends `application/json`.
- Inbound Server-Sent Events (SSE). `connectSSE` opens
  `new EventSource('http://localhost:<PORT>/events?token=' + TOKEN + '&clientId=' + AGENT_TARGET_CLIENT_ID)`
  (`skill/scripts/live-browser.js:7806-7807`). The token here is not
  Uniform Resource Locator (URL) encoded. `clientId` is one 8-character
  hexadecimal id for the page load from `id8()` (`live-browser.js:7500`). The
  server reads `clientId` from the query and stores it on the SSE client. It
  uses the stored value to retire that overlay's roll-call reports when the
  connection drops (`crates/live/src/server_state.rs:42-50, 1058-1085`). The
  same value names the caller in every agent-target claim and result. The server returns status 401
  when the query token is wrong. A success sets `Content-Type:
  text/event-stream`, `Cache-Control: no-cache`, and `Connection: keep-alive`,
  sends one `data: <connected frame>` frame, then a `: keepalive` comment on
  each heartbeat interval (`crates/live/src/live_server.rs:1065-1147`).

Every outbound event is one JSON object. The `generate` and `steer` events
open the session-creation gate. Every other event waits for that gate, so a
progress event cannot overtake the event that creates its session
(`live-browser.js:8044-8104`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:7500, 7806-7807, 8044-8104`;
`crates/live/src/live_server.rs:989-992, 1065-1147, 1149-1175`;
`crates/live/src/server_state.rs:42-50`;
`tests/live-agent-target.test.mjs:105-140, 272-300`.

#### The `sendEvent` response checks

`sendEvent` is the only outbound path. It sets `msg.token`, then it builds the
inner `doSend`. The listing below gives `sendEvent` and `doSend` in full
(`skill/scripts/live-browser.js:8051-8091`). The gate lines after `doSend`
are in the next subsection.

```js
// skill/scripts/live-browser.js:8051-8091
  function sendEvent(msg, opts) {
    msg.token = TOKEN;
    function handleFailure(err) {
      if (opts && opts.throwOnError) {
        console.error('[impeccable] Failed to send event:', err);
        throw err;
      }
      console.debug('[impeccable] Dropped optional live event:', err);
      return null;
    }
    const doSend = () => fetch('http://localhost:' + PORT + '/events?token=' + encodeURIComponent(TOKEN), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(msg),
    }).then(async res => {
      if (res.ok) return res;
      const body = await res.json().catch(() => ({}));
      if (body.error === 'agent_target_already_served' && msg.type === 'generate'
          && msg.id && msg.id === currentSessionId) {
        abandonSupersededGo(msg.id);
        return null;
      }
      if (body.error === 'unknown_session' && msg.type === 'checkpoint'
          && msg.id && msg.id === currentSessionId) {
        abandonForeignSession(msg.id);
        return null;
      }
      return handleFailure(new Error(body.error || ('HTTP ' + res.status + ' ' + res.statusText)));
    }).catch(handleFailure);
```

`doSend` uses the one `handleFailure` function for every failure. It reads
`opts.throwOnError` from the enclosing `sendEvent` call. The rules, in order:

1. Success: `res.ok` is true for a status of 200 to 299. `doSend` returns the
   `Response` object. It does not read the success body, so the server ack is
   dropped. The promise resolves with the `Response`.
2. Refusal: every status outside 200 to 299 enters the refusal path. This set
   contains every 4xx status and every 5xx status. The code reads the body
   with `res.json()`. A body that is not JSON becomes `{}` through the
   `.catch(() => ({}))` step.
3. Named refusal: two refusal bodies have a local handler. Each one returns
   `null` before `handleFailure` runs. The promise resolves with `null`, and it
   does not reject, even when `opts.throwOnError` is true.
   - `agent_target_already_served` on a `generate` event whose `id` equals
     `currentSessionId`: the code calls `abandonSupersededGo(msg.id)`.
   - `unknown_session` on a `checkpoint` event whose `id` equals
     `currentSessionId`: the code calls `abandonForeignSession(msg.id)`.
   The event type test and the id test are both part of the condition. The
   same error text on another event type, or on another id, is a normal
   failure.
4. Other refusal: the code calls
   `handleFailure(new Error(body.error || ('HTTP ' + res.status + ' ' +
   res.statusText)))`. So the error message is the server `error` field when
   the body has one. In every other case it is `HTTP <status> <statusText>`.
5. Transport failure: a failed fetch skips the `.then` handler and goes to
   `.catch(handleFailure)` directly. Examples are a network error, a refused
   connection, and an aborted request. The `throwOnError` test is the same as
   for a refusal.
6. Reject or resolve: `handleFailure` throws only when `opts.throwOnError` is
   truthy. It logs with `console.error` and throws. The throw happens inside
   the `.then` handler, so the trailing `.catch(handleFailure)` catches it and
   throws it again. The promise rejects with that error, and the caller
   `.catch` runs. When `opts.throwOnError` is absent or false, `handleFailure`
   logs with `console.debug` and returns `null`. The promise resolves with
   `null`.

The short rule: a non-2xx response rejects the promise only when the call sets
`throwOnError: true`. A 2xx response never rejects. A transport failure
follows the same test.

The callers split into two groups:

- `throwOnError: true`: `accept` (`live-browser.js:9516`) and the main
  `discard` (`live-browser.js:9738`) only. A 4xx or 5xx from these calls
  rejects, and their `.catch` shows the retry toast.
- No option:
  - `generate` (`live-browser.js:9011, 9053`) resolves with `null` on a 4xx
    or 5xx. The caller tests `created?.ok`, so the `Response` object is the
    only truthy result.
  - `checkpoint`: `sendCheckpoint` and `sendSteerCheckpoint` add
    `.catch(() => null)` on top of the inner send (`live-browser.js:8141,
    8146-8157`). A 4xx or 5xx resolves with `null` inside the send, and the
    outer catch handles only an unexpected rejection.
  - `variant_mounted` (`live-browser.js:6248-6253`) and
    `variant_mount_failed` (`live-browser.js:6269`) ignore the returned
    promise. A 4xx or 5xx is dropped.
  - The orphan `discard` (`live-browser.js:6497`) adds `.catch(() => {})`. A
    4xx or 5xx resolves with `null`.
  - `steer`, `prefetch`, and `exit` also omit the option
    (`live-browser.js:8358, 11526, 12327`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:6248-6269, 6497, 8051-8099, 8141-8157, 8358,
9011-9056, 9516, 9738, 11526, 12327`;
`tests/live-browser-source.test.mjs:411-425, 1026-1031`;
`tests/live-e2e.test.mjs:1290-1315`.

#### The abandoned-session handlers

Two refusal handlers clear the local session instead of entering the generic
failure path. The listing below gives both functions in full
(`skill/scripts/live-browser.js:8101-8117`).

```js
// skill/scripts/live-browser.js:8101-8117
  function abandonSupersededGo(sessionId) {
    if (sessionId !== currentSessionId) return;
    console.warn('[impeccable] The helper already answered this agent target; clearing session ' + sessionId + '.');
    markSessionHandled();
    cleanup({ instantChrome: true });
    showToast('The helper already answered this request, so this session was cleared. Pick an element to start fresh.', 6000);
  }

  let abandonedForeignSessionId = null;
  function abandonForeignSession(sessionId) {
    if (abandonedForeignSessionId === sessionId || sessionId !== currentSessionId) return;
    abandonedForeignSessionId = sessionId;
    console.warn('[impeccable] The live server has no record of session ' + sessionId + '; clearing stale local state.');
    markSessionHandled();
    cleanup({ instantChrome: true });
    showToast('A saved live session belonged to a different project, so it was cleared. Pick an element to start fresh.', 6000);
  }
```

The rules:

1. Signature: each function takes one `sessionId` string. Neither function
   returns one value. A normal call returns `undefined`.
2. Current-session guard: both functions return at once, with no effect, when
   `sessionId !== currentSessionId`. The caller in `sendEvent` already tested
   this equality. The second test stops a late refusal from clearing a
   replacement session.
3. Duplicate guard: `abandonForeignSession` keeps the module-level field
   `abandonedForeignSessionId`, which starts as `null`. The function returns
   when the field equals `sessionId`. It otherwise writes `sessionId` to the
   field before the cleanup. The field is in memory only. It is not saved to
   `localStorage`, and `cleanup` does not clear it. It stops a second
   `unknown_session` refusal for the same id from a second cleanup and a
   second toast. `abandonSupersededGo` has no duplicate guard.
4. Mark handled: both functions call `markSessionHandled()`
   (`live-browser.js:10034-10037`). That call writes `currentSessionId` into
   the handled-id record in `localStorage` under the key
   `impeccable-live-session-handled` (`live-browser-session.js:51, 126-131`).
   It removes an older copy of the same id, then appends the id, then keeps
   only the last 8 ids. The record stops a reload from resuming the cleared
   session. The call does nothing when `currentSessionId` is empty.
5. Cleanup: both functions call `cleanup({ instantChrome: true })`
   (`live-browser.js:10047-10136`). The call:
   - clears the mount error card and `lastReportedMountFailure`;
   - tears down a Svelte component session with the same id, or hides every
     discarded wrapper for the id and starts the 2-second Hot Module
     Replacement (HMR) fallback;
   - hides the bar at once, hides the highlight, stops scroll tracking,
     disconnects the variant observer and the pending-anchor retry observer,
     stops the scroll lock, and removes the variant state stylesheet;
   - removes the saved session record and the scroll record from
     `localStorage`, under the keys `impeccable-live-session` and
     `impeccable-live-session-scroll`;
   - ends the insert session and clears `currentSourceFile`,
     `currentPreviewFile`, `currentPreviewMode`, `recoveryWaitingForAnchor`,
     `pickedAnchorSnapshot`, and `pickedAnchorViewportTop`
     (`resetSessionFileMeta`, `live-browser.js:9757-9764`);
   - sets `currentSessionId`, `selectedElement`, `hoveredElement`,
     `sessionOrigin`, and `parameterReadyAnnouncedSession` to `null`, sets
     `pagePickSkipClick` and `editBadgeSuppressed` to `false`, sets
     `parameterGenerationState` to `'idle'` and `selectedAction` to
     `'impeccable'`, hides the edit badge, and sets the live state to
     `PICKING`.
6. Toast: both functions show one toast with
   `showToast(message, 6000)` (`live-browser.js:10148-10210`). The toast is
   removed after 6000 milliseconds, plus 250 milliseconds for the fade out.
   The messages differ:
   - `abandonSupersededGo`: "The helper already answered this request, so
     this session was cleared. Pick an element to start fresh."
   - `abandonForeignSession`: "A saved live session belonged to a different
     project, so it was cleared. Pick an element to start fresh."
   Neither call passes `opts`, so the toast has no action button.
7. No send: neither function calls `sendEvent`, `fetch`, or any server
   endpoint. The only network request in the path is the `POST /events`
   request that already returned the refusal. The abandonment stays local.
   Neither function sends a checkpoint, a discard, or a status report.

The two callers are the named refusals in `sendEvent`:
`agent_target_already_served` on a current `generate` event calls
`abandonSupersededGo`, and `unknown_session` on a current `checkpoint` event
calls `abandonForeignSession` (`live-browser.js:8070-8094`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:8070-8094, 8101-8117, 9757-9764,
10027-10136`; `skill/scripts/live-browser-session.js:51, 93-95, 126-131`;
`tests/live-browser-source.test.mjs:1026-1030`;
`tests/live-e2e.test.mjs:1265-1332`.

### The session-creation gate

`sessionCreationGate` is one module-level `Promise`. Its first value is
`Promise.resolve()`, so the first non-creation event can send at once
(`live-browser.js:8049`). Only the `generate` event and the `steer` event own
the gate. Every other outbound event is a waiter.

```js
// skill/scripts/live-browser.js:8049-8104 (abridged)
let sessionCreationGate = Promise.resolve();

function sendEvent(msg, opts) {
  msg.token = TOKEN;
  ...
  const doSend = () => fetch(
    'http://localhost:' + PORT + '/events?token=' + encodeURIComponent(TOKEN),
    { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(msg) },
  ).then(/* response checks; see "The sendEvent response checks" */)
   .catch(handleFailure);

  if (msg.type === 'generate' || msg.type === 'steer') {
    const creation = doSend();
    sessionCreationGate = creation.then(() => {}, () => {});
    return creation;
  }
  return sessionCreationGate.then(doSend);
}
```

The send call starts the gate. `doSend()` starts the HyperText Transfer
Protocol (HTTP) POST at once. The gate is open to waiters when the creation
POST settles. The code assigns `sessionCreationGate` to a derived promise, and
that promise settles when the creation POST settles. The gate does not wait
for status 200. It does not wait for a server acknowledgement. The fulfillment
handler `() => {}` and the rejection handler `() => {}` map both outcomes to
fulfillment. So a failed creation POST also opens the gate.

A waiter is one of `checkpoint`, `accept`, `discard`, or `variant_mounted`.
A waiter returns `sessionCreationGate.then(doSend)`. It sends only after the
current gate promise settles. It can not send before the creation request
starts, because the creation `doSend()` call runs before the assignment. It
can not send before the creation request settles, because it chains on the
gate. A second `generate` or `steer` does not wait for the old gate. It starts
its own POST at once and replaces the gate with its own settlement promise.

When the gate event fails, waiters still run. The failure is not stored on the
gate, because the rejection handler returns a normal value. The creator sees
the failure through the returned `creation` promise and handles it with
`opts.throwOnError`. The gate stays fulfilled and does not reject, so no
waiter is blocked permanently.

A refused creation event can clear the local session instead of a generic
failure. The `generate` refusal `agent_target_already_served` calls
`abandonSupersededGo`. A `checkpoint` refusal `unknown_session` calls
`abandonForeignSession` (`live-browser.js:8070-8094`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:8044-8104`;
`tests/live-browser-source.test.mjs:53-75`;
`tests/live-e2e.test.mjs:1294-1305`.

### The `/status` poll

The browser polls the status endpoint for one boolean and one recovery hint:

```text
GET http://localhost:<PORT>/status?token=<TOKEN>
```

The browser sends no request body and sets `cache: 'no-store'`
(`live-browser.js:11906-11923`). The interval is 5000 milliseconds
(`AGENT_STATUS_POLL_MS`). `startAgentStatusPoll` runs one immediate request,
then starts the interval. The `connected` message starts the poll, and
`teardown` stops it (`live-browser.js:7825, 12574`).

The server route accepts any method and requires a valid token. A bad token
returns status 401 (`crates/live/src/live_server.rs:745-772`). A success
returns this JSON object:

| Field | Type | Meaning |
|---|---|---|
| `status` | string | Always `"ok"`. |
| `port` | number | The server port. |
| `connectedClients` | number | The number of open SSE clients. |
| `pendingEvents` | array | One summary per pending event: `{ id?, type?, leased, leaseUntil, ... }`. |
| `agentPolling` | boolean | True when an agent poll is connected. |
| `hideLiveBar` | boolean | The stored live-bar preference. |
| `activeSessions` | array | The active session summaries, in the same shape as the `connected` message. |
| `manualEdits` | object | The pending manual-edit status. |

The browser uses the reply in two places:

- `fetchAgentPollingStatus` reads `agentPolling` and calls
  `syncAgentPollingUi`. This drives the brand mark, dot, accessibility label,
  and tooltip (`live-browser.js:11906-11923`).
- `settleParameterStateFromHelper(sessionId)` reads the matching
  `activeSessions` entry after a resume. It completes the pending parameter
  generation when the entry has `generationCompletedAt` or
  `generationPhase === 'completed'` (`live-browser.js:11894-11904`).

A failed request is ignored. The SSE stream reports server loss separately.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:7825, 11894-11923, 12574`;
`crates/live/src/live_server.rs:745-772`;
`crates/live/src/server_state.rs:587-625, 646-652`;
`tests/live-browser-source.test.mjs:80-90`;
`tests/oracle/golden/live-daemon-server-status-poll-complete.json`.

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

#### The `id8` id factory

`id8()` is one helper in `live-browser-dom.js`, and the helper object exports
it to the driver (`live-browser-dom.js:87-100, 299`). The exact body is:

```js
// skill/scripts/live-browser-dom.js:87-100
    function id8() {
      // randomUUID is secure-context only (issue #1055); getRandomValues is not.
      try {
        if (typeof crypto?.randomUUID === 'function') return crypto.randomUUID().replace(/-/g, '').slice(0, 8);
      } catch { /* fall through */ }
      try {
        if (typeof crypto?.getRandomValues === 'function') {
          const bytes = crypto.getRandomValues(new Uint8Array(4));
          return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
        }
      } catch { /* fall through */ }
      return (Math.random().toString(16).slice(2) + Date.now().toString(16)).slice(0, 8);
    }
```

The three paths do not read the same number of characters from the same
source:

1. `randomUUID`: `crypto.randomUUID()` returns 36 characters, a hyphenated
   version 4 Universally Unique Identifier (UUID). The code removes every
   hyphen, so 32 hexadecimal characters remain. It then takes the first 8
   characters with `slice(0, 8)`. The id is the first 8 hexadecimal
   characters of the 32-character UUID, which are the first 4 bytes of the
   UUID. The id has no hyphen.
2. `getRandomValues`: the code asks for exactly 4 bytes and writes each byte
   as 2 lower-case hexadecimal digits. The result is always 8 lower-case
   hexadecimal characters.
3. No crypto: the code concatenates the fraction digits of
   `Math.random().toString(16)` (the leading `0.` is removed by `slice(2)`)
   with `Date.now().toString(16)`, then takes the first 8 characters. This
   path also gives 8 lower-case hexadecimal characters in practice, because
   the fraction string is long. This value is not a Universally Unique
   Identifier (UUID). It has no version or variant bits.

The `catch` steps cover a `randomUUID` or `getRandomValues` method that
throws. The `typeof crypto?.randomUUID === 'function'` test also covers a
missing `crypto` object. The `randomUUID` path never needs padding, because
the 32 hexadecimal characters after the hyphen removal are longer than 8.
The tests show the first path with a fixed UUID, and the fallback forms on an
insecure origin and with no crypto
(`tests/live-browser-session.test.mjs:60-83`). Those tests exercise the
session helper `randomId8`, which applies the same `replace(/-/g, '')` then
`slice(0, 8)` steps to the 36-character UUID
(`live-browser-session.js:39-41`). `id8()` does not call that session helper
`randomUUID`. It calls the `crypto` method directly and runs its own fallback
chain. The overlay source test confirms that `live-browser.js` never calls
`crypto.randomUUID(` directly (`tests/live-browser-source.test.mjs:1439-1441`).

The driver uses `id8()` for the agent-target client id, a manual-edit stash
id, a new session id, and a steer request id
(`live-browser.js:3953, 4065, 7500, 8525, 8629, 11518`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-dom.js:87-100, 299`;
`skill/scripts/live-browser-session.js:39-41`;
`skill/scripts/live-browser.js:3953, 4065, 7500, 8525, 8629, 11518`;
`tests/live-browser-session.test.mjs:60-83`;
`tests/live-browser-source.test.mjs:1439-1441`.

#### The `cssId` selector escaper

`cssId(id)` is one helper in `live-browser-dom.js`, and the helper object
exports it to the driver (`live-browser-dom.js:101-104, 300`). The exact body
is:

```js
// skill/scripts/live-browser-dom.js:101-104
    function cssId(id) {
      if (css?.escape) return css.escape(id);
      return String(id).replace(/([ !"#$%&'()*+,./:;<=>?@[\\\]^`{|}~])/g, '\\$1');
    }
```

The rules:

1. Signature: `cssId(id)` takes one argument, `id`. The argument can have any
   type.
2. Return value: one string. The string is the escaped form of `id` for use
   inside a Cascading Style Sheets (CSS) id selector. It is not a selector.
   A caller writes `'#' + cssId(id)`.
3. Primary path: when `css.escape` is truthy, the function returns
   `css.escape(id)`. The `CSS.escape` function applies the CSS escaping
   rules. It converts the argument to a string. It also escapes a leading
   digit, so `1x` becomes `\31 x`.
4. Fallback path: when `css.escape` is falsy, the function returns
   `String(id).replace(/.../g, '\\$1')`. The regular expression matches one
   character from this set: space, `!`, `"`, `#`, `$`, `%`, `&`, `'`, `(`,
   `)`, `*`, `+`, `,`, `.`, `/`, `:`, `;`, `<`, `=`, `>`, `?`, `@`, `[`,
   `\`, `]`, `^`, `` ` ``, `{`, `|`, `}`, and `~`. The replacement adds one
   backslash before the matched character. Every other character stays as it
   is.
5. The two paths can return different strings for the same input. The
   fallback does not escape a leading digit, so `'#' + cssId('1x')` gives
   `#1x` through the fallback path. That value is not a valid selector. The
   primary path gives `#\31 x`, which is valid.
6. The return value is always a string. The primary path returns the string
   result of `CSS.escape`, and the fallback path starts with `String(id)`.
7. The helper uses the function in two places. `cloneWithoutChrome` uses it
   to find and remove the parked top-layer host
   (`live-browser-dom.js:194-198`). `uiGetById` uses it to query a chrome
   node by id (`live-browser-dom.js:260`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-dom.js:101-104, 194-198, 260, 300`.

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

The four metadata globals have these shapes and these readers:

| Global | Type | Source and driver reader |
|---|---|---|
| `__IMPECCABLE_COMMAND_PREFIX__` | string | The host command prefix from provider detection (`crates/live/src/live_server.rs:698`). The driver builds `IMPECCABLE_COMMAND = (window.__IMPECCABLE_COMMAND_PREFIX__ || '/') + 'impeccable'` (`live-browser.js:69`). It uses that value in the missing-PRODUCT.md toast and in the DESIGN.md panel messages, so the hint matches the host command syntax. |
| `__IMPECCABLE_VOCAB__` | array of 12 objects | Each object is `{ value, label, icon }`, and `icon` is a full inline Scalable Vector Graphics (SVG) element string. The server builds it with `live_commands()` (`crates/live/src/vocabulary.rs:10-100`). The driver maps it into `ACTIONS`, which drives the action-picker grid, and `ICONS`, which maps each value to its icon (`live-browser.js:107-118`). An absent or non-array value becomes an empty array, so the picker has no actions. |
| `__IMPECCABLE_LIVE_UI_SURFACES__` | array of 14 objects | Each object is `{ key, ids }`, and `ids` is an array of element ids, each `impeccable-live-` plus a short name. The server builds it with `live_ui_surfaces()` (`crates/live/src/vocabulary.rs:125-197`). The driver flattens every `ids` array and removes duplicates to make `LIVE_UI_COMPONENT_IDS` (`live-browser.js:129-132`). It exposes `surfaces` and `componentIds` in `window.__IMPECCABLE_LIVE_CHROME_CORE__` for the external UI-lab check (`live-browser.js:325-333`). |
| `__IMPECCABLE_LIVE_MOUNT_CONTRACT__` | array of 4 strings | The fixed array `["root", "transport", "state", "actions"]` (`crates/live/src/vocabulary.rs:121`). The driver uses the same four strings as its fallback when the global is absent (`live-browser.js:126-128`). It exposes the value as `mountContract` in `window.__IMPECCABLE_LIVE_CHROME_CORE__` (`live-browser.js:328`). No picking or variant behavior reads it. |

The server serializes all four values with `serde_json::to_string`
(`crates/live/src/browser_assets.rs:87-124`), so each global is already a
JavaScript value, not a string that the driver must parse.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:69, 107-132, 325-333`;
`crates/live/src/browser_assets.rs:87-124`;
`crates/live/src/vocabulary.rs:10-121, 125-197`;
`crates/live/src/live_server.rs:698`.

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
                insert?, placeholder?, agentTarget?, screenshotPath? }
              { type: 'checkpoint', id, revision, revisionDomain: 'browser',
                owner, phase, reason, pageUrl, expectedVariants,
                arrivedVariants, visibleVariant, sourceFile?, previewFile?,
                previewMode?, paramValues, message? }
              { type: 'accept', id, variantId, pageUrl, clientSentAt, paramValues? }
              { type: 'steer', id, message, pageUrl }
              { type: 'discard', id }
              { type: 'variant_mounted', id, variant, url? }

GET /events (SSE) messages: connected, live_bar, agent_polling,
  agent_target, agent_phase, variant_progress, steer_done, manual_edit_*,
  done, complete, accept, agent_done, discarded, error
```

The `message?` key is a top-level checkpoint key only on a steer checkpoint.
The generic `checkpointPayload` builder has no such key. The subsection "The
steer checkpoint envelope and `message`" defines it.

`variant_mounted` is one outbound event type. It is not an inbound SSE
message and not a checkpoint reason. The browser sends it through `sendEvent`
with method `POST` to `/events`, so its transport is the same as `generate`,
`checkpoint`, `accept`, `steer`, and `discard` (`live-browser.js:6245-6254`).
The fields are:

| Field | Type | Value |
|---|---|---|
| `type` | string | The literal `"variant_mounted"`. |
| `id` | string | The session id. |
| `variant` | number | The mounted variant number, an integer from 1 to 999. |
| `url` | string, optional | The module URL, cut to 2000 code units. |

The server validates the event (`crates/live/src/event_validation.rs:255-272`),
journals it, and does not queue it for the agent, the same as `checkpoint`
(`crates/live/src/live_server.rs:1318`;
`docs/CLI-CONTRACT.md:1700, 1709, 1725`). A successful ack adds the variant to
the durable session `mountedVariants` array and recomputes `renderState`
(`crates/live/src/session.rs:647-671`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:6245-6254`;
`crates/live/src/event_validation.rs:255-272`;
`crates/live/src/live_server.rs:1318`;
`crates/live/src/session.rs:647-671`;
`docs/CLI-CONTRACT.md:1700, 1709, 1725`.

#### The steer payload and the steer session

The Steer bar sends one outbound event (`live-browser.js:11514-11539`):

```text
POST /events  { type: 'steer', id, message, pageUrl }
```

The fields are:

| Field | Type | Value |
|---|---|---|
| `type` | string | The literal `"steer"`. |
| `id` | string | A new 8-character session id from `id8()`. |
| `message` | string | The trimmed input text. The server requires a non-empty value of at most 4000 Unicode Transformation Format 16-bit (UTF-16) code units. |
| `pageUrl` | string | `location.href`, the full Uniform Resource Locator (URL), not only the path. |

`sendEvent` adds `token` to the body and sends the request. The `steer`
event, like `generate`, opens the session-creation gate, so a checkpoint can
not overtake it (`live-browser.js:8093-8099`).

The flow, in order:

1. `submitSteerMessage` returns when the text is empty or a steer is already
   in flight. It calls `id8()`, stores the id in `steerRequestId`, locks the
   page chat, and starts a 120000-millisecond timeout
   (`live-browser.js:10614, 11186-11196`).
2. It sends the event. After a successful response it sends one
   `steer_input_focused` checkpoint when the input had focus, then one
   `steer_submitted` checkpoint with `message` and `pageUrl`
   (`live-browser.js:11526-11538`). A checkpoint always follows the steer
   event, never precedes it, because the steer event creates the server
   session.
3. The server journals the steer event and the agent poller reads it. The
   agent applies the change and replies `steer_done` with an optional
   `message` and `file` (`crates/live/src/live_poll.rs:30, 41-42`). The
   server validates that a `steer_done` reply has a file or a message
   (`crates/live/src/live_server.rs:1757-1778`).
4. The server broadcasts `steer_done` on the SSE stream. `maybeCompleteSteer`
   accepts it only when `msg.id === steerRequestId`
   (`live-browser.js:11541-11556`). It unlocks the chat with the message and
   file, and sends a `steer_done` checkpoint.
5. For a file that ends in `.svelte`, it shows a reload toast after 4500
   milliseconds.
6. On an `error` reply for the same id, it unlocks the chat with the error,
   puts the message back in the input, and sends a `steer_error` checkpoint.
7. On timeout, it unlocks with one of three messages: the agent is still busy
   with a generation, no agent is polling, or the agent took the request but
   did not reply (`live-browser.js:11200-11210`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:10614, 11186-11210, 11514-11556`;
`crates/live/src/event_validation.rs:399-415`;
`crates/live/src/live_server.rs:1256-1262, 1527, 1757-1778`;
`crates/live/src/live_poll.rs:30, 41-42`; `tests/live-e2e/steer.mjs:44-75`;
`tests/live-e2e/ui.mjs:1307-1360`.

#### The steer checkpoint envelope and `message`

The generic checkpoint builder `checkpointPayload` and `sendCheckpoint` have
no `message` key. The steer path uses a second builder,
`sendSteerCheckpoint` (`live-browser.js:8144-8157`):

```js
// skill/scripts/live-browser.js:8144-8157
function sendSteerCheckpoint(id, reason, extra) {
  if (!id) return Promise.resolve(null);
  return sendEvent({
    type: 'checkpoint',
    id,
    revision: sessionState.nextCheckpointRevision(),
    revisionDomain: 'browser',
    owner: browserOwner,
    phase: 'steer',
    reason,
    pageUrl: location.pathname,
    ...(extra || {}),
  }).catch(() => null);
}
```

`message` is not a parameter of this builder. It is one key of the `extra`
object. The spread `...(extra || {})` copies `message` into the top level of
the checkpoint event. The `steer_submitted` call is
`sendSteerCheckpoint(id, 'steer_submitted', { message: text, pageUrl:
location.href })` (`live-browser.js:11537`). The exact envelope is:

```text
POST /events  { type: 'checkpoint', id, revision, revisionDomain: 'browser',
                owner, phase: 'steer', reason: 'steer_submitted',
                pageUrl: location.href, message: text }
```

The fields are:

| Field | Type | Value |
|---|---|---|
| `type` | string | The literal `"checkpoint"`. |
| `id` | string | The steer request id from `id8()`. |
| `revision` | number | The next browser checkpoint revision. |
| `revisionDomain` | string | The literal `"browser"`. |
| `owner` | string | The browser owner id. |
| `phase` | string | The literal `"steer"`. |
| `reason` | string | The literal `"steer_submitted"`. |
| `pageUrl` | string | `location.href`, the absolute URL. The `extra` value replaces the base `location.pathname`. |
| `message` | string | The trimmed steer input text, at the top level. |

The builder adds no `expectedVariants`, `arrivedVariants`, `visibleVariant`,
`sourceFile`, `previewFile`, `previewMode`, or `paramValues`. The checkpoint
is sent only after the steer POST resolves with a truthy response. A null steer
response sends no checkpoint. `steer_input_focused` carries `{ focused: true
}` and no message. `steer_done` and `steer_error` carry `{ message, file }`,
where `message` is `opts.message || opts.error || ''` and `file` is
`opts.file || ''` (`live-browser.js:11289-11292`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:8144-8157, 11289-11292, 11526-11537`;
`crates/live/src/event_validation.rs:399-415`.

### The generate mode and extra fields

The `generate` event has these optional fields beyond the base envelope.
`mode`, `insert`, and `placeholder` belong to insert mode. `agentTarget`
belongs to a Go that an agent target fired. `screenshotPath` can appear on
either kind of event.

- `mode`: the string `"insert"`, or absent. It is present only for an insert
  event.
- `insert`: an object `{ position, anchor }`. `position` is `"before"` or
  `"after"`: the new element goes before or after the anchor element.
  `anchor` is the `extractContext` result for the element that the pointer
  hovered to choose the gap (`skill/scripts/live-browser.js:8644-8656`).
- `placeholder`: an object `{ width, height }`. Both values are numbers. They
  are the rounded dimensions of the dotted placeholder element in CSS pixels
  (`live-browser.js:8653-8656`).
- `agentTarget`: an object `{ targetId, clientId, result }`. It is present
  only when an agent target fired the Go. `targetId` is the server target id.
  `clientId` is this page's 8-character id. `result` is
  `{ ok: true, matchCount, sessionId, action, count, element }`, where
  `element` is `{ tag, id, classes, text }` from
  `describeAgentTargetCandidate`. The event carries the object because the
  server can resolve the held target from the event as well as from
  `POST /agent-target-result`, so a page that dies after Go does not leave
  the target pending (`live-browser.js:8561-8577`).
- `screenshotPath`: a string, or absent. It is added only when the page
  captured and uploaded an annotated screenshot. The value is the absolute
  path that `POST /annotation` returned. The page adds this field as
  `{ ...basePayload, screenshotPath }` after the upload
  (`live-browser.js:9002-9058`).

Insert mode begins from the Insert toggle, not from a click on an element:

1. `toggleInsert` (`live-browser.js:12512-12533`) flips `insertActive`,
   clears pick mode, hides the pick chrome, saves the preference, and sets
   `PICKING` when the state is `IDLE` or `PICKING`.
2. In `PICKING` with `insertActive`, `handleMouseMove`
   (`live-browser.js:8172-8203`) finds the element under the pointer, finds
   the layout axis of its parent, computes `before` or `after` from the
   pointer position, and shows the insert line at that gap.
3. A click (`live-browser.js:8244-8268`) calls `createInsertPlaceholder`.
   That function inserts a `div` with id
   `impeccable-live-insert-placeholder` and attribute
   `data-impeccable-insert-placeholder="true"` before or after the anchor
   (`live-browser.js:2305-2343`). The click then sets
   `configureKind = 'insert'`, selects the placeholder, and enters
   `CONFIGURING`.
4. The Create button calls `handleInsertCreate`
   (`live-browser.js:8609-8675`), which sends the insert event. Create is
   enabled only when the prompt is not empty, or at least one comment
   exists, or at least one stroke has two or more points
   (`live-browser.js:1936-1943`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:2305-2343, 8172-8203, 8244-8268,
8561-8577, 8609-8675, 9002-9058, 12512-12533`;
`tests/live-e2e/ui.mjs:344-371`.

#### Insert placement and the layout axis

In `PICKING` with `insertActive` true, `handleMouseMove`
(`live-browser.js:8172-8203`) uses `document.elementFromPoint` to find the
element under the pointer. It returns when the element is chrome or is not
pickable. The element under the pointer is the anchor. Its parent supplies the
layout axis.

`detectInsertAxis(parent)` (`live-browser.js:1752-1761`) reads four computed
style values from the parent: `display`, `flex-direction`,
`grid-template-columns`, and `grid-auto-flow`. `detectInsertAxisFromStyle`
(`live-browser.js:1733-1750`) uses these tests, in order:

1. If `display` contains `flex`, the axis is `row` when `flex-direction`
   starts with `row`, and `column` in every other case. The default direction
   is `row`.
2. If `display` is `grid` or `inline-grid`, the axis is `column` when
   `grid-auto-flow` contains `column`. The axis is `row` in every other case.
   A `grid-template-columns` track count greater than one also gives `row`,
   but the code returns `row` even for one track or no explicit track.
3. Every other display value gives `column`.

The rectangle is the anchor's own `getBoundingClientRect()`, not the parent's
rectangle. The pointer comparison is in `computeInsertPosition`
(`live-browser.js:1770-1780`):

- On a `row` axis, the code compares `clientX` with
  `rect.left + rect.width / 2`.
- On a `column` axis, the code compares `clientY` with
  `rect.top + rect.height / 2`.

The result is `before` when the pointer value is less than the midpoint, and
`after` in every other case. A missing rectangle, or a width or height of zero
or less, gives `after`. The axis also sets the insert line. A `row` line is
vertical at the left or right edge of the rectangle. A `column` line is
horizontal at the top or bottom edge (`live-browser.js:1862-1872`).

`resolveInsertHover` (`live-browser.js:1872-1878`) first calls
`hitSiblingInsertGap(clientX, clientY, siblings)`. A returned gap wins.
Otherwise it uses the pointer comparison above. The gap call returns null when
it gets fewer than two siblings. Its two default limits are `slop = 12` pixels
and `minOverlap = 0.25` (`live-browser.js:1805-1810`).

`siblings` is the direct-child list of the anchor parent, filtered to pickable
elements. `handleMouseMove` builds it with `layoutFlowChildren(parent)`
(`live-browser.js:1763-1768, 8180-8191`). `layoutFlowChildren` returns
`[...parent.children]` with `filter(pickable)`, then maps each element to
`{ el, rect: el.getBoundingClientRect() }`. The list has these properties:

- It contains only element children. A text node is not in `children`, so the
  list cannot contain one.
- It contains only children that pass `pickable`. An unpickable child is
  absent, so it cannot start or join a gap.
- It contains the anchor when the anchor is a pickable child of the parent.
  It does not add the parent, the grandparent, or any chrome node. A chrome
  node fails `pickable`, because `own` returns true for it.
- It does not add the anchor a second time and does not cross a shadow
  boundary. `parent.children` stops at the parent.

The horizontal pass uses rows. `groupSiblingRows(siblings)` sorts a copy by
`rect.top` ascending, then by `rect.left` ascending
(`live-browser.js:1781-1797`). For each entry, in that order, the function
compares the entry `rect.top` with the `rect.top` of the first entry of each
row, in row creation order. The absolute difference must be 8 pixels or less;
this is the default `rowThreshold`. The entry joins the first row that passes.
If no row passes, the entry starts a new row. The test uses only the first
entry of a row, not the last entry added, so an entry does not join a row only
because it is within 8 pixels of a later row member. The call passes no
threshold, so the tolerance is always 8 pixels (`live-browser.js:1811`).

For each row with two or more entries, the function sorts a copy by `rect.left`
ascending and visits each adjacent pair `a`, `b`
(`live-browser.js:1813-1834`):

1. A gap must exist: `b.rect.left` must be greater than `a.rect.right`. A
   touching pair or an overlapping pair is skipped.
2. `top` is `max(a.rect.top, b.rect.top)`. `bottom` is
   `min(a.rect.bottom, b.rect.bottom)`. `span` is `bottom - top`.
3. The overlap test uses the smaller height: `span` must be at least
   `0.25 * min(a.rect.height, b.rect.height)`. A negative `span` fails.
4. The pointer must be inside the slop box. On the horizontal axis,
   `clientX` must be from `a.rect.right - 12` to `b.rect.left + 12`. On the
   vertical axis, `clientY` must be from `top - 12` to `bottom + 12`.

A hit returns `{ anchor: b.el, position: 'before', axis: 'row', line: { axis:
'row', left: (a.rect.right + b.rect.left) / 2, top, width: 0, height: span } }`.
The line is vertical at the midpoint of the gap, and it spans only the shared
vertical overlap.

The vertical pass does not use rows. It sorts a copy of all siblings by
`rect.top` ascending, then `rect.left` ascending, and visits each adjacent pair
`a`, `b` (`live-browser.js:1837-1858`):

1. `overlap` is `max(0, min(a.rect.right, b.rect.right) -
   max(a.rect.left, b.rect.left))`. It must be at least
   `0.25 * min(a.rect.width, b.rect.width)`.
2. A vertical gap must exist: `b.rect.top` must be greater than
   `a.rect.bottom`. `gapTop` is `a.rect.bottom` and `gapBottom` is
   `b.rect.top`.
3. The shared horizontal band is from `overlapLeft = max(a.rect.left,
   b.rect.left)` to `overlapRight = min(a.rect.right, b.rect.right)`.
4. The pointer must be inside the slop box: `clientY` from `gapTop - 12` to
   `gapBottom + 12`, and `clientX` from `overlapLeft - 12` to
   `overlapRight + 12`.

A hit returns `{ anchor: b.el, position: 'before', axis: 'column', line: {
axis: 'column', top: (gapTop + gapBottom) / 2, left: overlapLeft,
width: overlap, height: 0 } }`. The line is horizontal at the vertical
midpoint of the gap, and it spans only the shared horizontal band. The function
returns null when no pair matches.

In both passes, a hit uses the second sibling as the anchor with
`position: "before"`. When neither pass matches, the code uses the pointer
comparison above.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:1763-1768, 1781-1860, 1872-1878, 8180-8191`;
`tests/live-e2e/ui.mjs:1397-1404`.

The hover result stores `insertHoverAnchor`, `insertHoverPosition`, and
`insertHoverAxis`. A click in `PICKING` (`live-browser.js:8244-8268`) passes
these three values to `createInsertPlaceholder`. That function inserts the
placeholder before the anchor or after it and chooses the width with
`placeholderSizing` (`live-browser.js:1884-1901, 2305-2342`). The three
constants are `PLACEHOLDER_DEFAULT_HEIGHT = 80`,
`PLACEHOLDER_MIN_HEIGHT = 48`, and `PLACEHOLDER_MIN_WIDTH = 120`
(`live-browser.js:10526-10528`). Every placeholder gets `box-sizing:
border-box`, `height: 80px`, and `min-height: 48px` before the width rule
runs (`live-browser.js:2322-2333`).

The width rule uses the layout axis, the computed `display` of the parent, the
width of the parent rectangle, and the computed `flex` of the anchor. The
checks run in this order (`live-browser.js:1884-1901`):

1. Row axis and a parent `display` that contains `flex`: the kind is `flex`.
   The flex value is the computed anchor `flex` when it is neither `none` nor
   `0 1 auto`. Every other case uses the literal `1 1 0`. The style sets
   `flex` to that value and `min-width: 0px`. So the flex basis is `0` in the
   default case, and the third value of the anchor shorthand in the other
   case. The flex grow and shrink values come from the same shorthand.
2. Row axis and a parent `display` of `grid` or `inline-grid`: the kind is
   `auto`. The style sets no width, no maximum width, and no flex value, so
   the grid track gives the automatic width.
3. Every other case, which includes a block row axis and every column axis:
   when the parent rectangle width is 120 pixels or more, the kind is
   `percent`. The style sets `width: 100%` and `max-width: 100%`. So the
   percentage width is exactly 100 percent.
4. When the parent rectangle width is less than 120 pixels, the kind is
   `explicit`. The style sets `width` to
   `Math.max(120, parentWidth || 120)` pixels. The branch runs only below 120
   pixels, so the value is always 120 pixels.

Before it writes a kind, `applyPlaceholderSizingStyles` clears `flex`,
`min-width`, `max-width`, and `width`, and writes the kind to
`data-impeccable-placeholder-width` (`live-browser.js:1907-1922`). A `flex`,
`percent`, or `auto` width is implicit. The first resize, or the first
restore, measures the placeholder with `offsetWidth` and changes the kind to
`explicit` with `width = Math.max(120, Math.round(offsetWidth))` pixels
(`live-browser.js:1903-1934, 2225-2232`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:1733-1884, 1903-1934, 2225-2232, 2305-2343,
8172-8203, 8244-8268, 10526-10528`;
`tests/live-e2e/ui.mjs:1387-1453`; `tests/live-e2e/agent-insert.test.mjs:11-25`;
`tests/live-e2e.test.mjs:332-341`.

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

#### The parent context tag

`parentContext` is a string or null. It is the parent element's opening tag
only. It is not an object and it is not HTML markup with children.
`extractContext` builds it with this code
(`skill/scripts/live-browser.js:1057-1063`):

```js
parentContext: el.parentElement
  ? '<' + el.parentElement.tagName.toLowerCase()
    + (el.parentElement.id ? ' id="' + el.parentElement.id + '"' : '')
    + (el.parentElement.className ? ' class="' + el.parentElement.className + '"' : '')
    + '>'
  : null,
```

The rules apply in this order:

1. No parent: the value is `null`. A detached element and the root `<html>`
   element have no `parentElement`, so they get `null`.
2. Tag: the value starts with `<` and the lower-cased `tagName`.
3. Id: the code adds ` id="` and the raw `parentElement.id`, then `"`, only
   when `parentElement.id` is truthy. An empty id adds nothing.
4. Class: the code adds ` class="` and the raw `parentElement.className`, then
   `"`, only when `parentElement.className` is truthy. An empty class adds
   nothing.
5. End: the value ends with `>`.

The attribute order is always id, then class. The quote is always the double
quote. There is no escape step. A double quote, an ampersand, or `>` inside
the id or the class stays unchanged. The result is a string, not parsed
markup, and it can be malformed. The code reads the `className` property, not
`classList`. For a HyperText Markup Language (HTML) element, the value is the
space-separated class string in class order. For a Scalable Vector Graphics
(SVG) element, the value can be an `SVGAnimatedString`. The code does not add
any other attribute, any child, a self-closing slash, or a newline.

An element with a parent always gets a tag. There is no fallback to `<body>`
and no class filter, unlike the `anchor` field. The `anchor` field uses the
identifier test. `parentContext` does not.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:1014-1067`;
`docs/CLI-CONTRACT.md:1720`.

#### The custom property scan

`extractContext` fills `cssCustomProperties` before it builds the rest of the
result (`skill/scripts/live-browser.js:1015-1026`). The steps are:

1. It calls `getComputedStyle(el)` once. This `CSSStyleDeclaration` of the
   picked element supplies every value.
2. It walks `document.styleSheets` in document order. A sheet whose
   `cssRules` access throws is skipped; this is the cross-origin case. Inline
   `<style>` sheets and same-origin linked sheets are scanned.
3. It walks only the top-level entries of `sheet.cssRules`. It reads a rule
   only when the rule has a `.style` declaration list. A style rule has one.
   An at-rule that carries declarations, such as `@font-face`, can have one.
   A grouping at-rule, such as `@media` or `@supports`, has no `.style`, so
   the code does not enter it. A custom property declared inside a nested
   rule is not found.
4. For each declaration name that starts with `--`, it calls
   `cs.getPropertyValue(name).trim()`. This is the computed value on the
   picked element, not the literal value in the rule.
5. It stores the property only when the name is not already stored and the
   computed value is not empty. The first declaration to set a non-empty
   value wins. The key order is the first-seen order across sheets, rules,
   and declarations.

The map does not include a custom property that appears only in an inline
`style` attribute, because an inline style is not a style sheet. A custom
property declared in a style sheet but not set on, or inherited by, the
picked element also has an empty computed value, so it is absent.

For an insert event, the scan runs on the insert anchor element, because
`insert.anchor` is `extractContext(insertAnchorElement)`.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:1014-1067, 8615-8641`.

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

#### The edit-marked node set

Step 4 records the root and its edit-marked descendants with this exact call
(`skill/scripts/live-browser.js:985-986`):

```js
// skill/scripts/live-browser.js:985-986
    unwrapMixedContentTextNodes(root);
    const nodes = [root, ...root.querySelectorAll('[data-impeccable-editable], [data-impeccable-original-text], [data-impeccable-text-wrap]')];
```

The selector is:

`[data-impeccable-editable], [data-impeccable-original-text], [data-impeccable-text-wrap]`

The list starts with `root`, because
`querySelectorAll` does not return the root node. The selector matches the
attribute only. It has no value test.

The record is taken after step 3. Step 3 is the call
`unwrapMixedContentTextNodes(root)` on the line before the record
(`live-browser.js:985, 3548-3558`). Step 3 replaces each element with
`data-impeccable-text-wrap="true"` by a text node. That element is not an
element after the replace, so it can not be in the recorded set. An element
with `data-impeccable-text-wrap` and another value is not replaced. It stays
an element and is in the set. It loses the attribute in the loop, but it gets
no style cleanup, because only `data-impeccable-editable` or
`data-impeccable-original-text` sets `runtimeEditable`
(`live-browser.js:987-1002`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:979-1004, 3548-3558`;
`skill/scripts/live-browser-dom.js:194-198`;
`tests/live-browser-source.test.mjs:336-338, 407-408`.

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

### The `agent_target` lease

An agent target is one held-open request from the `generate` command.

Request. The client sends `POST /agent-target?token=<TOKEN>` with a JSON body
`{ token, selector, text?, index?, action, count, prompt?, dryRun?,
hideLiveBar? }`. `selector` is required and must not be empty or longer than
1000 characters. `action` must be one of the 12 visual actions. `count` must
be an integer from 1 to 8. `text`, `prompt`, `dryRun`, and `hideLiveBar` are
optional. The server requires at least one connected overlay. It mints an
8-character `targetId`, sends one `agent_target` SSE message, and holds the
HyperText Transfer Protocol (HTTP) response open
(`crates/live/src/live_server.rs:2821-2885`,
`crates/live/src/server_state.rs:838-895`).

Response. The held call returns `{ targetId, ...verdict }`. A success verdict
is the overlay result, normally `{ ok: true, matchCount, sessionId, action,
count, element }`. A failure verdict is `no_browser_connected`, a timeout
(`browser_timeout` with `timeoutMs`), or a roll-call verdict (`busy` or a
resolution error such as `no_match` or `invalid_selector`). The timeout is
15000 milliseconds by default; the environment variable is
`IMPECCABLE_AGENT_TARGET_TIMEOUT_MS` (`server_state.rs:808-814`).

Claim and expiry. Each overlay claims with
`POST /agent-target-claim?token=<TOKEN>` and a JSON body
`{ token, targetId, clientId, eligible, state, reason?, result? }`. The reply
is `{ ok: true, granted, pending }` (`live_server.rs:2962-2990`). The lease key is the pair
`(targetId, clientId)`: the granted `clientId` becomes `owner`, and the
expiry is `claimed_until = now + lease_ms`. The lease duration is 3000
milliseconds by default; the environment variable is
`IMPECCABLE_AGENT_TARGET_CLAIM_LEASE_MS` (`server_state.rs:816-825`). An
eligible claim is granted when the target has no owner, when the same client
already owns it (a renew), or when `claimed_until <= now` (a rescue after the
old holder lapsed). A denied claimant retries every 3500 milliseconds while
the reply says `pending: true` (`live-browser.js:7594-7610`).

The hidden/visible test is on the client. `handleAgentTarget` starts a hidden
tab's first claim after 150 milliseconds and a visible tab's first claim
after 0 milliseconds, so a visible tab wins when both tabs can serve. A
hidden tab still serves the target when no visible tab claims it
(`live-browser.js:7686-7704`).

Decline report. A busy overlay sends `eligible: false` with `state` and a
`reason` of `manual_apply_in_flight`, `session_active`, or
`agent_target_in_flight`. An overlay that cannot resolve the target sends
`eligible: false`, `reason: "no_match"`, and `result` equal to its resolution
error. It rechecks every 500 milliseconds while the target is pending. The
server keeps the roll call open for 3000 milliseconds after the first
`no_match` (`IMPECCABLE_AGENT_TARGET_RESOLVE_GRACE_MS`), so a late mount can
still claim. A busy report outranks a `no_match` report in the verdict. When
every connected overlay has reported, the server answers at once instead of
waiting for the timeout (`server_state.rs:999-1055, 1744-1770`).

Result. The holder answers with `POST /agent-target-result?token=<TOKEN>` and
a JSON body `{ token, targetId, clientId, ...result }`. The server accepts
the result only from the current owner. A non-holder gets status 409 with
reason `not_holder` or `unclaimed` (`live_server.rs:2888-2935`,
`server_state.rs:899-945`). A `generate` event that carries `agentTarget`
also resolves the target, and the envelope never reaches the journal or the
poller (`live_server.rs:1195-1220`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:7500, 7539-7546, 7594-7610, 7686-7704`;
`crates/live/src/live_server.rs:2821-2990`;
`crates/live/src/server_state.rs:808-945, 999-1055, 1744-1770`;
`tests/live-agent-target.test.mjs:200-345`.

#### The claim body and its `state` key

`claimAgentTarget(targetId, report)` builds the claim body. It writes three
fixed keys, then it spreads the `report` object
(`skill/scripts/live-browser.js:7538-7546`):

```js
// skill/scripts/live-browser.js:7538-7546
  function claimAgentTarget(targetId, report) {
    return fetch('http://localhost:' + PORT + '/agent-target-claim?token=' + TOKEN, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: TOKEN, targetId, clientId: AGENT_TARGET_CLIENT_ID, ...report }),
    }).then((res) => res.json())
      .then((j) => ({ granted: !!j && j.granted === true, pending: !!j && j.pending === true }))
      .catch(() => ({ granted: false, pending: false }));
  }
```

The rules:

1. Fixed keys: `token`, `targetId`, and `clientId`. The `report` object adds
   `eligible`, and it can add `state`, `reason`, and `result`.
2. The `state` key is required in every decline report, which is every body
   with `eligible: false`. The busy decline passes
   `{ eligible: false, state, reason: busy }` (`live-browser.js:7571`). The
   no-match decline passes
   `{ eligible: false, state, reason: 'no_match', result: error }`
   (`live-browser.js:7669`). Both pass the module-level `state` variable.
3. An eligible claim passes `{ eligible: true }` only
   (`live-browser.js:7599, 7744`). Its body has no `state` key.
4. Type: string. The value is the module-level `state` variable at the time
   of the call (`live-browser.js:138`). A normal value is one of these eight
   live-state strings: `IDLE`, `PICKING`, `CONFIGURING`, `EDITING`,
   `GENERATING`, `CYCLING`, `SAVING`, and `CONFIRMED`
   (`live-browser.js:2094-2107, 3629, 5493, 9504, 9524, 9551`).
5. What it carries: the overlay's own interaction phase. It is not the server
   session phase and it is not the generation phase. It tells the server why
   the overlay can not serve the target at that moment. The server keeps it in
   the roll-call report and returns it in the busy verdict as
   `{ ok: false, error: 'busy', state, reason }`
   (`server_state.rs:58-65, 1127-1132, 1744-1766`). The test reads the value
   back as `verdict.state` (`tests/live-agent-target.test.mjs:361-377`).
6. Server read: the server reads the key with
   `msg.get("state").cloned().unwrap_or(Value::Null)`
   (`crates/live/src/live_server.rs:2983`). So a missing key becomes
   JavaScript Object Notation (JSON) null, and the server does not refuse the
   claim. An eligible claim, which never sends the key, is accepted for this
   reason.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:138, 2094-2107, 3629, 5493, 7538-7546, 7571,
7599, 7669, 7744, 9504, 9524, 9551`;
`crates/live/src/live_server.rs:2962-2988`;
`crates/live/src/server_state.rs:58-65, 1088-1163, 1744-1766`;
`tests/live-agent-target.test.mjs:361-377, 434-437, 667`;
`docs/CLI-CONTRACT.md:1678`.

#### The agent target matcher

`resolveAgentTargetElement(msg)` turns `selector`, `text`, and `index` into one
element (`live-browser.js:7433-7477`). It applies these steps in order:

1. `selector`: `document.querySelectorAll(msg.selector)` gives the raw list. A
   selector that throws gives `{ ok: false, error: 'invalid_selector',
   selector }`.
2. Pickable filter: `matched.filter((el) => pickable(el))`. `pickable`
   requires an element node, a tag outside the skip set, no chrome ownership,
   and a rectangle of at least 20 by 20 pixels.
3. `text`: when `msg.text` is a non-empty string, the code keeps only the
   candidates whose `textContent`, lower-cased, includes the lower-cased
   `text` (`live-browser.js:7441-7444`). This is a substring test. It is not
   an exact match and not a word match.
4. `index`: when `Number.isInteger(msg.index)` is true, the result is
   `candidates[msg.index - 1]` (`live-browser.js:7458-7463`). The index is
   1-based. It indexes the filtered list, not the raw selector list. A value
   of 0, a negative value, a float, or a string is not an integer index. The
   code ignores it and uses step 5. An integer that is too large or too small
   gives `{ ok: false, error: 'index_out_of_range', matchCount:
   candidates.length }`.
5. Ambiguity: when no integer index is present and the filtered list has more
   than one element, the result is `{ ok: false, error: 'ambiguous',
   matchCount: candidates.length, candidates: <first 8 descriptors> }`
   (`live-browser.js:7465-7475`).
6. Single result: when the filtered list has exactly one element, the result
   is `{ el, matchCount: 1 }` (`live-browser.js:7476`).

`matchCount` is the length of the filtered candidate list. So it counts the
elements that pass both the `pickable` filter and the `text` filter. A
no-match result uses `matchCount: 0` and also `rawMatchCount: matched.length`.
`rawMatchCount` is the unfiltered selector hit count. It tells a wrong
selector (raw count 0) from an unpickable or text-mismatched match (raw count
greater than 0) (`live-browser.js:7445-7456`). An `index_out_of_range` result
and an `ambiguous` result use `matchCount: candidates.length`. A single
result uses `matchCount: 1`.

`describeAgentTargetCandidate(el)` returns this object
(`live-browser.js:7424-7431`):

| Key | Value |
|---|---|
| `tag` | `el.tagName.toLowerCase()` |
| `id` | `el.id || null` |
| `classes` | `[...el.classList]` with every class that starts with `impeccable-` removed |
| `text` | `(el.textContent || '').trim().slice(0, 80)` |

The driver uses the object in the dry-run reply, in the ambiguous candidate
list, in the generate event `agentTarget.result.element` field, and in the
build of `agentTargetForGo` (`live-browser.js:7727-7734, 7778-7790,
8561-8570`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:7424-7477, 7727-7790, 8561-8570`;
`tests/live-agent-target.test.mjs:218-260, 654-680`;
`tests/live-e2e.test.mjs:847-859`.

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
margin. Its text is `desc(el)` (`live-browser-dom.js:35-41`). The tooltip is
hidden in `CONFIGURING` and `EDITING`, because the bar selection pill already
shows the tag.

`desc(el)` returns the empty string when `el` is null. Otherwise it starts with
`el.tagName.toLowerCase()`. When `el.id` is not empty, it appends `#` and the
id, and then it stops: the classes are ignored. When `el.id` is empty and
`el.classList` is not empty, it appends `.` and the first two class names,
joined by `.`. When both are empty, the result is only the tag name. The
separators are exactly `#` before the id and `.` before each class. The class
list is not filtered, and the order is the `classList` order. Examples:
`div#hero`, `button.primary.large`, `span`, and `a.link`. The removal toast
shows `Removed <desc>`, and the restore toast shows `Restored <desc>`
(`live-browser.js:3974, 4002`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-dom.js:35-41`;
`skill/scripts/live-browser.js:433, 3974, 4002`.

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

#### The chrome mount: `uiAppend`, the adapter root, and the top-layer host

The DOM helpers expose three mount functions and one mount target to the
driver (`live-browser-dom.js:200-251`). They share one target selection.

- `uiAppend(el)` returns the same element. It selects the UI root with
  `liveUiRoot()`. When the root is `document.body`, it calls
  `uiAppendToPage(el)`. When the root is another node, it adds the node
  `uiRoot.host` to `pageRoots` when that property exists, appends `el` to
  `uiRoot`, and returns `el`.
- `uiAppendToPage(el)` returns the same element. It adds `el` to `pageRoots`
  and appends it to `topLayerHost` when the host has a parent node. In every
  other case it appends `el` to `document.body`.
- `uiAppendStyle(styleEl)` returns the same element. It appends the style to
  the UI root when the root is not `document.body`, and to `document.head` in
  every other case.
- `topLayerHost` is a `div` with id `impeccable-live-top-layer`. It is not a
  function.

`liveUiRoot()` selects `window.__IMPECCABLE_LIVE_UI_ROOT__` when the value is
truthy and has an `appendChild` function. Every other case uses
`document.body` (`live-browser-dom.js:106-110`). The SvelteKit adapter creates
the other case. It creates or finds an `impeccable-live-root` element with id
`impeccable-live-root`, gives it a fixed 0 by 0 box, attaches an open shadow
root, adds a reset style, and sets `window.__IMPECCABLE_LIVE_UI_ROOT__` to
that shadow root (`crates/live/src/inject/sveltekit.rs:249-284`). So the
adapter shadow root selection rule is: use the value of the global, and use
it only when it can accept an append. The shadow root `host` is the element
that sits in the page, so `uiAppend` registers the host in `pageRoots` before
it appends the chrome to the shadow root. `pageRoots` lets the top-layer host
move that element with the rest of the chrome.

`watchModalDialogs()` takes no arguments. It returns a stop function, and it
returns an empty function when `topLayerHost.showPopover` is not a function
(`live-browser-dom.js:174-190`). The function sets `popover="manual"`, stops
clicks on the host from bubbling, fills `openModals` with the open modal
dialogs in document order, raises the hit modal, and watches the document for
child changes and for `open` attribute changes. The stop function disconnects
the observer, clears `openModals`, and runs one sync.

`openModals` holds the open `dialog:modal` elements in open order. The last
entry is the topmost open dialog (`live-browser-dom.js:131-171`). The rule
that chooses it is:

1. An `open` attribute change from null puts that dialog at the end of
   `openModals`. This change is an open, or a close and a reopen in one task,
   and both put the dialog on top. An `open` write on a dialog that is
   already open does not move it.
2. A dialog that no longer matches `dialog:modal` is removed. This removal
   covers a close and a removal from the document.
3. Dialogs that were open before the watch started have no readable top-layer
   order. `raiseHitModal` casts a hit test at viewport point `(0, 0)` and
   takes the closest `dialog:modal` of the result. The topmost modal backdrop
   covers that point, so the hit lands in the topmost dialog. That dialog
   moves to the end, which makes it the topmost entry.
4. The host target is `openModals[openModals.length - 1] || null`.

The mount then follows the target:

- With a target dialog, `syncTopLayerHost` appends `topLayerHost` to the
  dialog, moves each child of `document.body` that is in `pageRoots` into the
  host, and calls `topLayerHost.showPopover()`. A modal subtree is not inert,
  and a popover shown after the dialog paints above it.
- With no target, it moves every child of the host back to `document.body`
  and removes the host from the document.
- If the host is already a child of the target, the function returns without
  a change.
- Every move dispatches an event named `impeccable-live-top-layer` on the
  document, so the detect overlay can move its outlines.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-dom.js:106-110, 123-171, 174-206, 237-251`;
`crates/live/src/inject/sveltekit.rs:249-302`;
`tests/live-top-layer.test.mjs:81-179`;
`tests/live-browser-source.test.mjs:338-341, 1443-1450`;
`tests/live-svelte-adapter-deepseek.test.mjs:789-800`.

#### The inline edit state, removal, and pick mode

Inline edit and removal use four data attributes. The driver adds and removes
them at run time. They are marks on page nodes, never source markup.

The four attributes are produced as follows:

- `data-impeccable-text-wrap`: `wrapMixedContentTextNodes(rootEl)` makes a
  `span` around each non-whitespace direct text node of a mixed-content
  element, and sets `wrap.dataset.impeccableTextWrap = 'true'`
  (`live-browser.js:3523-3547`). A mixed-content element has at least one
  direct text node and at least one element child. The function skips
  `script`, `style`, `template`, `noscript`, `svg`, `code`, and `pre`.
- `data-impeccable-editable`: `enableInlineEdit(targetEl)` calls
  `collectEditableTextRows`, then sets `contenteditable="true"` and
  `el.dataset.impeccableEditable = 'true'` on each row
  (`live-browser.js:3481-3521, 3561-3579`). A row is an element whose direct
  children are all text nodes, with at least one non-whitespace text node.
- `data-impeccable-original-text`: the same loop sets
  `el.dataset.impeccableOriginalText = row.text`. `row.text` is the join of
  the row's direct text-node values. It is the pre-edit text.
- `data-impeccable-removed`: `removeSelectedElement` sets
  `target.setAttribute(REMOVED_ATTR, ref || op.tag)` after the
  `POST /manual-edit-stash` call returns a success (see The manual-edit stash
  below). `REMOVED_ATTR` is `data-impeccable-removed`
  (`live-browser.js:68, 3969-3970`). The node stays in the page document. One
  stylesheet rule gives it `display: none !important`
  (`live-browser.js:3867-3873`). The node is never detached, so a framework
  reconciler still finds it.

Text becomes editable through the `contenteditable` attribute.
`enterEditingMode` sets `EDITING` and calls `enableInlineEdit(selectedElement)`.
Each row gets `contenteditable`, three inline styles (`user-select: text`,
`cursor: text`, `outline: none`), and an `input` listener. The listener writes
the current text to `inlineEditDrafts` (`live-browser.js:3571-3577, 3601-3603,
3627-3649`). Escape on an editable row writes
`data-impeccable-original-text` back, deletes the draft, and blurs the row
(`live-browser.js:8395-8407`).

Removal is undone from the toast. `undoElementRemoval` sends
`POST /manual-edit-discard?token=...&pageUrl=...&ref=<ref>`, then removes the
attribute (`live-browser.js:3979-4007`). A status 409 leaves the removal
staged while an Apply owns the page. `restoreRemovedElement(op)` also drops
the attribute for the matching ref during a discard
(`live-browser.js:4009-4015`). The driver refuses a removal of `html`,
`body`, the insert placeholder, or an element inside a variants or carbonize
wrapper (`live-browser.js:3900-3907`).

#### The manual-edit stash

A text edit and a removal both stage the operation before the page shows a
result. One endpoint receives both calls.

```text
POST http://localhost:<PORT>/manual-edit-stash?token=<encodeURIComponent(TOKEN)>
Content-Type: application/json

{ token, id: id8(), pageUrl: location.pathname,
  element: extractContext(element), ops: [op, ...] }
```

`applyEditing` builds the text-edit call (`live-browser.js:4017, 4060-4070`).
`removeSelectedElement` builds the removal call
(`live-browser.js:3912, 3948-3958`). The query token authorizes the
Cross-Origin Resource Sharing (CORS) preflight, because the preflight carries
no request body. The body also carries `token` (`live-browser.js:4057-4059`).
The server requires the body `token` to equal the server token. A mismatch
returns status 401. The server validates the body as a `manual_edits` event.
It writes the entry to the manual-edit buffer, emits one
`manual_edit_stashed` activity message, and returns
`{ ok: true, pendingCount, totalCount, perPage }`
(`crates/live/src/live_server.rs:2009-2093`).

The text edit sends one operation for each changed row. The removal sends one
operation. The operations share these keys:

| Key | Text edit | Removal |
|---|---|---|
| `ref` | present | present |
| `tag`, `elementId`, `classes` | present | present |
| `originalText` | the pre-edit text | the element text |
| `newText` | the edited text | absent |
| `deleted`, `removeElement` | absent | `true`, `true` |
| `leaf` | the row leaf context | an empty-new-text leaf |
| `nearbyEditableTexts` | present | absent |
| `restore?` | the wrap restore hint | absent |
| `sourceHint?` | present when found | present when found |
| `contextRef?`, `container?` | present when found | present when found |

The operation fields have these exact types and shapes. All builders are in
`skill/scripts/live-browser.js`.

`ref` is a string or null. `documentRefForElement(el)` (`live-browser.js:3756-3772`)
walks from the element to the root. It stops at `html`. It returns a path
joined by `>`, for example
`body>main#app.shell:nth-of-type(1)>div.card:nth-of-type(2)>span:nth-of-type(1)`.
Each segment is the lower-case tag, then `#` and the id when present, then `.`
and at most two class names that do not start with `impeccable-`, then
`:nth-of-type(n)`. `n` is the 1-based index of the element among its siblings
with the same tag. The id and class tokens replace each run of `>` or white
space with `_`. A body segment is exactly `body`. A null element or a
non-element gives null.

`leaf` is an object or null. `copyEditLeafContext(el, originalText, newText)`
builds it (`live-browser.js:3811-3825`):

```js
// skill/scripts/live-browser.js:3811-3825
function copyEditLeafContext(el, originalText, newText) {
  if (!el) return null;
  const clone = sanitizedContextClone(el);
  return {
    ref: documentRefForElement(el),
    tagName: el.tagName ? el.tagName.toLowerCase() : null,
    id: el.id || null,
    classes: el.classList ? [...el.classList].filter((cls) => cls.indexOf('impeccable-') !== 0) : [],
    originalText,
    newText,
    textContent: (clone.textContent || '').slice(0, 500),
    outerHTML: (clone.outerHTML || '').slice(0, 3000) || null,
  };
}
```

| Field | Type | Value |
|---|---|---|
| `ref` | string or null | The document path of the leaf. |
| `tagName` | string or null | The lower-case tag, or null when the element has no tag name. |
| `id` | string or null | The element id, or null when it is empty. |
| `classes` | array of strings | The class list, minus every class name that starts with `impeccable-`. |
| `originalText` | string | The pre-edit text. The removal passes the same value as `originalText`. |
| `newText` | string | The edited text. The removal passes the empty string. |
| `textContent` | string | Sanitized-clone text, cut to 500 code units. |
| `outerHTML` | string or null | Sanitized-clone HTML, cut to 3000 code units. Null when the serialized clone is empty. |

`nearbyEditableTexts` is an array of 0 to 12 objects.
`nearbyEditableTextsForManualEdit(rows, activeEl, originalText, newText)`
builds it (`live-browser.js:3826-3845`):

```js
// skill/scripts/live-browser.js:3826-3845
function nearbyEditableTextsForManualEdit(rows, activeEl, originalText, newText) {
  const out = [];
  const seen = new Set();
  const skip = new Set([normalizeManualContextText(originalText), normalizeManualContextText(newText)]);
  for (const row of rows || []) {
    if (!row || row.el === activeEl) continue;
    const text = normalizeManualContextText(row.text);
    if (!text || text.length < 2 || seen.has(text) || skip.has(text)) continue;
    seen.add(text);
    out.push({
      ref: documentRefForElement(row.el),
      tag: row.el?.tagName ? row.el.tagName.toLowerCase() : null,
      classes: row.el?.classList ? [...row.el.classList].filter((cls) => cls.indexOf('impeccable-') !== 0) : [],
      text,
    });
    if (out.length >= 12) break;
  }
  return out;
}
```

Each entry is `{ ref: string|null, tag: string|null, classes: string[],
text: string }`. The builder skips the edited row, empty text, text shorter
than 2 code units, a duplicate text, and text equal to the original text or
the new text. `normalizeManualContextText(value)` converts the value to a
string, replaces each white-space run with one space, and trims
(`live-browser.js:1131-1133`). The list stops at 12 entries.

`restore` is an object or null. `mixedTextWrapRestoreHint(el)` builds it
(`live-browser.js:4636-4646`):

```js
// skill/scripts/live-browser.js:4636-4646
function mixedTextWrapRestoreHint(el) {
  if (!el || !el.dataset || el.dataset.impeccableTextWrap !== 'true' || !el.parentElement) return null;
  const siblings = directMixedTextRestoreNodes(el.parentElement);
  const textIndex = siblings.indexOf(el);
  return {
    kind: 'mixedTextNode',
    parentRef: documentRefForElement(el.parentElement),
    textIndex,
  };
}
```

The shape is `{ kind: 'mixedTextNode', parentRef: string|null, textIndex:
number }`. The hint exists only when the edited row carries
`data-impeccable-text-wrap="true"` and has a parent. `textIndex` is the index
of the row in the parent's direct restore nodes. `directMixedTextRestoreNodes`
returns that list. A restore node is a direct non-white-space text node, or a
direct element with
`data-impeccable-text-wrap="true"` and non-white-space text. The value is `-1`
when the row is not in that list. A removal has no `restore` key.

`sourceHint` is an object or null. `sourceHintForElement(el)` builds it
(`live-browser.js:3732-3746`):

```js
// skill/scripts/live-browser.js:3732-3746
function sourceHintForElement(el) {
  if (!el || !el.getAttribute) return null;
  const file = el.getAttribute('data-astro-source-file');
  const loc = el.getAttribute('data-astro-source-loc');
  if (file || loc) {
    const parsed = parseSourceLoc(loc);
    return {
      file: file || '',
      loc: loc || '',
      line: parsed.line,
      column: parsed.column,
    };
  }
  return null;
}
```

The shape is `{ file: string, loc: string, line: number|null, column:
number|null }`. `parseSourceLoc` matches `/^(\d+)(?::(\d+))?/` against `loc`.
The first group becomes `line` and the second group becomes `column`. A group
that is absent gives null. The builder reads the edited leaf itself, not an
ancestor. A leaf with neither a non-empty file nor a non-empty `loc` gives
null.

`contextRef` is a string or null, from `documentRefForElement(contextElement)`.
The builder adds it to every operation in the batch when it is non-null. For a
text edit, `contextElement` is
`contextElementForManualEdit(selectedElement, inlineEditRows, ops)`. That
helper returns the selected element when the edit is not one leaf row. For one
leaf row, it climbs at most 4 ancestors and returns the first ancestor that
has useful context and is not chrome. Otherwise it returns the selected
element (`live-browser.js:1071-1093`). For a removal, `contextElement` is the
removed element's parent.

`container` is an object or null. `copyEditContainerContext(el)` builds it
(`live-browser.js:3846-3858`):

```js
// skill/scripts/live-browser.js:3846-3858
function copyEditContainerContext(el) {
  if (!el) return null;
  const clone = sanitizedContextClone(el);
  return {
    ref: documentRefForElement(el),
    tagName: el.tagName ? el.tagName.toLowerCase() : null,
    id: el.id || null,
    classes: el.classList ? [...el.classList].filter((cls) => cls.indexOf('impeccable-') !== 0) : [],
    textContent: (clone.textContent || '').slice(0, 1000),
    outerHTML: (clone.outerHTML || '').slice(0, 10000) || null,
  };
}
```

The shape is `{ ref: string|null, tagName: string|null, id: string|null,
classes: string[], textContent: string, outerHTML: string|null }`. It is the
same shape as `leaf`, without `originalText` and `newText`. `textContent` is
cut to 1000 code units and `outerHTML` to 10000. The builder adds the same
object to every operation in the batch.

The removal operation is built in `removeSelectedElement`
(`live-browser.js:3925-3945`):

```js
// skill/scripts/live-browser.js:3925-3945 (abridged)
const op = {
  ref,
  tag: target.tagName.toLowerCase(),
  elementId: target.id || null,
  classes: [...target.classList].filter((cls) => cls.indexOf('impeccable-') !== 0),
  originalText,
  deleted: true,
  removeElement: true,
  leaf: copyEditLeafContext(target, originalText, ''),
};
const contextRef = documentRefForElement(parent);
if (contextRef) op.contextRef = contextRef;
const container = copyEditContainerContext(parent);
if (container) op.container = container;
const sourceHint = sourceHintForElement(target);
if (sourceHint) op.sourceHint = sourceHint;
```

The text-edit operation is built in `applyEditing` for each changed row
(`live-browser.js:4030-4054`):

```js
// skill/scripts/live-browser.js:4030-4054 (abridged)
const op = {
  ref: row.ref,
  tag: locator.tag,
  elementId: locator.elementId,
  classes: locator.classes,
  originalText: row.text,
  newText,
};
op.leaf = copyEditLeafContext(row.el, row.text, newText);
op.nearbyEditableTexts = nearbyEditableTextsForManualEdit(inlineEditRows, row.el, row.text, newText);
const restoreHint = mixedTextWrapRestoreHint(row.el);
if (restoreHint) op.restore = restoreHint;
const sourceHint = sourceHintForElement(row.el);
if (sourceHint) op.sourceHint = sourceHint;
ops.push(op);
...
const contextRef = documentRefForElement(contextElement);
if (contextRef) for (const op of ops) op.contextRef = contextRef;
const container = copyEditContainerContext(contextElement);
if (container) for (const op of ops) op.container = container;
```

`tag`, `elementId`, and `classes` come from
`buildLocatorForLeaf(row.el, selectedElement)` (`live-browser.js:3706-3730`).
The locator uses the leaf's own id or class list when one exists. When it has
neither, the builder climbs to the nearest ancestor before `body` with an id or
a class. The fallback is the selected element. The tag and the locator always
come from the same node.

The removal path sets `data-impeccable-removed` only after this call returns a
success. A failed call shows "Remove failed - retry or cancel" and sets no
attribute (`live-browser.js:3946-3975`). A success sets the attribute to
`ref || op.tag`, clears the selection, returns to `PICKING`, updates the
pending counter, and shows the Undo toast.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:1071-1093, 1131-1133, 3706-3754, 3756-3810,
3811-3858, 3912-3958, 4017-4070, 4636-4646`;
`crates/live/src/live_server.rs:2009-2093`;
`tests/live-browser-source.test.mjs:115-116, 311-331, 364-370, 388`.

The non-insert `configureKind` value is `'replace'`. It is the initial value
(`live-browser.js:10565`). Insert is the only other value, and an insert click
sets it (`live-browser.js:8256`). Every insert exit resets it to `'replace'`:
cancel insert configure, finalize insert session, toggle insert on, or toggle
pick off (`live-browser.js:2156, 8602, 12504, 12521`).

Outside insert mode, `IDLE` reaches `PICKING` through the `pickActive` flag.
The flag is a boolean and its default is `false`. It loads from
`localStorage` key `impeccable-live-interaction` as `!!prefs.pickActive`; an
absent or malformed value gives `false` (`live-browser.js:10525-10547,
10563`). `togglePick` flips the flag, turns insert off, saves the preference,
and sets `PICKING` when the state is `IDLE` (`live-browser.js:12484-12510`).
It sets `IDLE` when it turns off from `PICKING` or `CONFIGURING`. The
`connected` message also sets `PICKING` when the state is `IDLE` and pick or
insert is active (`live-browser.js:7828`). A click picks an element only when
`state === 'PICKING'` and `pickActive` is true
(`live-browser.js:8202, 8266`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:68, 2156, 3481-3579, 3601-3603, 3627-3649,
3867-3873, 3900-3915, 3969-3970, 3979-4015, 7828, 8202, 8256, 8266,
8395-8407, 8602, 10525-10565, 12484-12510`;
`tests/live-browser-source.test.mjs:374-408`;
`tests/live-e2e/ui.mjs:396-404, 1373-1376`.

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

#### The user Go inputs: `selectedAction` and `selectedCount`

A user Go starts in the configure bar. The bar holds the action control, the
count control, and the Go button. Two module variables hold the values that
the Go reads.

```js
// skill/scripts/live-browser.js:228-229
  let selectedAction = 'impeccable';
  let selectedCount = 3;
```

`selectedAction` starts as `'impeccable'`, the Freeform action. Its label in
the action list is `Freeform` (`live-browser.js:2963-2966`;
`crates/live/src/vocabulary.rs:10-14`). The action control shows that label
and a down caret (`live-browser.js:1620-1639`). A click on the control opens
the action picker. Each chip has one `data-action` value. A chip click sets
`selectedAction = action.value`, hides the picker, and rebuilds the configure
row (`live-browser.js:3031-3040`). So a user Go sends the default value, the
last chip value that the user clicked, or the value restored from a saved
session. The agent-target path presets the pair from its message before it
calls the same `handleGo` (`live-browser.js:7766-7767`).

`selectedCount` starts as `3`. The count control is one button with the
multiplication sign and the current value, for example `×3`
(`live-browser.js:1650-1654`). A click calls `cycleSelectedCount()` and writes
the new value into the button (`live-browser.js:2477-2486`). The cycle is:

```js
// skill/scripts/live-browser.js:1641-1648
  const VARIANT_COUNT_MIN = 1;
  const VARIANT_COUNT_MAX = 4;

  function cycleSelectedCount() {
    if (selectedCount >= VARIANT_COUNT_MAX) selectedCount = VARIANT_COUNT_MIN;
    else selectedCount += 1;
    return selectedCount;
  }
```

The allowed range is `1` to `4` inclusive. The value increases by one on each
click, and it wraps from `4` to `1`. From the default, the values in order are
`3`, `4`, `1`, `2`, `3`. The configure bar puts the action control and the
count control in the same trailing cluster (`live-browser.js:2526`). The
insert configure row uses the same count control and the same cycle, but its
generate payload has no action (`live-browser.js:2558-2565, 2630,
8644-8648`).

The Go button calls `handleGo`, and the Enter key in the prompt input calls it
too (`live-browser.js:2497, 2522`). `handleGo` returns without a change when
`selectedElement` is null or `state` is not `CONFIGURING`
(`live-browser.js:8506`). It then sets `expectedVariants = selectedCount` and
sends `action: selectedAction` and `count: selectedCount`
(`live-browser.js:8526, 8548-8551`). The insert path sets
`expectedVariants = selectedCount` and `count: selectedCount` in the same way
(`live-browser.js:8630, 8648`).

A saved session restores both values. `saveSession` writes `action` and
`count` (`live-browser.js:9989-9994`). `applySavedSessionMeta` writes them
back to the two variables when the saved values are truthy
(`live-browser.js:9790-9791, 10401-10402`). `cleanup` and `handleServerLost`
set `selectedAction` back to `'impeccable'`
(`live-browser.js:8039, 9700, 10133`). They do not change `selectedCount`, so
the count keeps its last value.

The live test helper `setCount` finds the control by its `×<number>` text and
clicks it until the requested value shows. It states that the default is `3`,
but it accepts only `2` to `4`, so it does not exercise the `1` step
(`tests/live-e2e/ui.mjs:555-571`). The helper `selectAction` opens the action
control by its caret, then clicks the chip with the requested `data-action`
value (`tests/live-e2e/ui.mjs:574-600`). The Svelte adapter test uses it to
select `Polish` before Go
(`tests/live-svelte-adapter-deepseek.test.mjs:198, 279, 295`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:228-229, 1620-1660, 2497, 2522, 2526,
2558-2565, 2630, 2963-2966, 3031-3040, 7766-7767, 8039, 8506, 8526,
8548-8551, 8630, 8644-8648, 9700, 9790-9791, 9989-9994, 10133, 10401-10402`;
`crates/live/src/vocabulary.rs:10-14`;
`tests/live-e2e/ui.mjs:555-571, 574-600`;
`tests/live-svelte-adapter-deepseek.test.mjs:198, 279, 295`.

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

`findVariantsWrapper(sessionId)` returns null when `sessionId` is falsy
(`live-browser.js:7245-7248`). Otherwise it calls
`pickPopulatedVariantsWrapper('[data-impeccable-variants="' + sessionId + '"]')`.
That helper runs `document.querySelectorAll(selector)`. When the list has fewer
than two entries, it returns `matches[0] || null` (`live-browser.js:7233-7242`).
With two or more entries, it walks the list in document order and returns the
first entry that has a descendant matching
`[data-impeccable-variant]:not([data-impeccable-variant="original"])`. When no
entry has a non-original variant, it returns `matches[0]`. A single match is
therefore the first match. When several wrappers match, a populated wrapper
wins over an empty scaffold. The lookup does not deduplicate wrappers and does
not merge matches: it returns one element. `findAnyVariantsWrapper()` uses the
same helper with the id-less selector `[data-impeccable-variants]`
(`live-browser.js:7251-7253`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:7219-7253`;
`tests/live-browser-source.test.mjs:815-840`.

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

The constant is `VARIANT_STATE_STYLE_ID`, and its literal value is
`'impeccable-variant-state'` (`live-browser.js:242`). The driver reads the
element with `document.getElementById(VARIANT_STATE_STYLE_ID)`. When the
element is absent, the driver creates a `<style>` element, sets its id to this
value, and appends it to `document.head`, or to `document.documentElement` when
the page has no head (`live-browser.js:6960-6965`). Each variant change
rewrites the `textContent` of the element. `removeVariantStateStylesheet`
removes the element with
`document.getElementById(VARIANT_STATE_STYLE_ID)?.remove()`
(`live-browser.js:6979-6981`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:242, 6960-6981`.

Cycling is `selectVariant` (`live-browser.js:6835-6868`). It accepts an index
only inside the arrived range, updates the stylesheet, saves the session, and
queues a `variant_changed` checkpoint. The visible content element is
`pickVariantContent` (`live-browser.js:6908-6919`), which skips `STYLE`,
`SCRIPT`, `LINK`, `META`, and `TEMPLATE` children and returns the single
visual child, or the variant div when there are several. Per-variant coarse
knobs are declared on the wrapper as `data-impeccable-params` and applied as
CSS custom properties (`--p-<id>`) or `data-p-<id>` attributes by
`variantParamDecls`.

#### The `selectVariant` range rule

`selectVariant` starts with four guard statements, in this order
(`live-browser.js:6835-6839`):

```js
// live-browser.js:6835-6839
  async function selectVariant(next, checkpointReason) {
    if (pendingApplyInFlight) { showManualApplyBusyToast(); return; }
    if (variantSelectionInFlight) return;
    if (next < 1 || next > arrivedVariants) return;
    if (next === visibleVariant) return;
```

The range is inclusive at both ends: `1 <= next <= arrivedVariants`.

- Minimum: 1. A value of 0 or less, including a negative value, returns at
  once.
- Maximum: `arrivedVariants`, not `expectedVariants`. During streaming the
  observer sets `arrivedVariants` to the number of variant children that are
  in the document now (`live-browser.js:7318`). The maximum therefore rises
  one step at a time. Before the last variant arrives, an index that is at or
  below `expectedVariants` but above `arrivedVariants` is out of range. When
  `arrivedVariants` equals `expectedVariants`, the two values are equal.
- Out of range: the function returns. It does not clamp the value to 1 or to
  `arrivedVariants`. It changes no state, no DOM, and no saved session, and it
  queues no checkpoint. A jump to a variant that is not present yet is
  ignored, not moved to a boundary.
- Equal to the current value: the function returns with the same effect. So an
  arrow-key press at a boundary is a no-op. There is no wrap.
- Manual apply in flight: the function shows the busy toast and returns.
- Selection in flight: the function returns with no toast.
  `variantSelectionInFlight` serializes the changes, so a second jump that
  arrives during the first is dropped.

The code applies no integer test and no floor test to `next`. A fractional
value inside the range passes the range test. The restore path is stricter:
`clampVariantIndex` applies `Math.floor`.

All three callers pass an integer. The prev and next buttons call
`cycleVariant(-1)` and `cycleVariant(1)` (`live-browser.js:2720, 2739`), and
`cycleVariant` calls `selectVariant(visibleVariant + dir, 'variant_changed')`
(`live-browser.js:6870-6872`). The variant dots call
`selectVariant(idx, 'variant_changed')` with the dot number
(`live-browser.js:2936-2941`). The ArrowLeft and ArrowRight keys call
`cycleVariant` (`live-browser.js:8498-8499`).

A value that passes the range test can still roll back. `selectVariant` sets
`visibleVariant = next` before it awaits `showVariantInDOM`. When that call
returns a falsy value, the function sets `visibleVariant` back to the previous
value, shows the previous variant again, and returns without a checkpoint
(`live-browser.js:6844-6854`). This rollback is a DOM failure, not a range
clamp.

`showVariantInDOM(sessionId, num)` is `async`, so it returns a `Promise` that
resolves to a boolean. On the non-Svelte source path it resolves `true` or
`false`, and it has one failure condition
(`live-browser.js:5282-5300`):

1. Failure: `findVariantsWrapper(sessionId)` returns `null`. The function
   returns `false` at once. It does not update the stylesheet, does not
   refresh the parameter panel, and does not change any other state.
2. Success: the wrapper is an element. The function calls
   `updateVariantStateStylesheet(sessionId, num)`, calls
   `refreshParamsPanel()`, and returns `true`.

`findVariantsWrapper(sessionId)` returns `null` in two cases: `sessionId` is
falsy, or no element matches `[data-impeccable-variants="<sessionId>"]`
(`live-browser.js:7245-7248`). The function has no throw of its own for a
missing wrapper. A rejection can come from a call that it makes, such as
`document.querySelectorAll` on the selector. That call throws only for an
abnormal session id. Session ids come from `id8()`, so this case does not
occur in normal use (`live-browser.js:7233-7248`).

The source path has no other falsy result. A no-op return in
`updateVariantStateStylesheet` is not a failure: that function returns early
when `sessionId` is falsy, when `num` is `null`, or when `num < 1`, and
`showVariantInDOM` still returns `true` (`live-browser.js:6957-6958`). So the
rollback in `selectVariant` runs only when the wrapper is absent. The rollback
then shows the previous variant with a second call. That second call can also
return `false` when the wrapper is still absent, and the caller ignores the
second result (`live-browser.js:6848-6854`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:5282-5300, 6844-6854, 6957-6958, 7233-7248`;
`tests/live-browser-source.test.mjs:1694-1701`;
`tests/live-e2e.test.mjs:549-556`; `tests/live-e2e/ui.mjs:771-789`.

#### The restored variant range

A restored saved variant does not enter `selectVariant`. The restore path uses
`clampVariantIndex` (`live-browser.js:9829-9835`):

```js
// live-browser.js:9829-9835
  function clampVariantIndex(value, count) {
    const num = Number(value);
    const max = Number(count);
    if (!Number.isFinite(num) || num < 1) return 0;
    if (Number.isFinite(max) && max > 0 && num > max) return 0;
    return Math.floor(num);
  }
```

`clampVariantIndex` returns 0 for a value below 1 and for a value above the
count. It does not return the nearest boundary. `restoreFromActiveSessions`
uses the result in this chain (`live-browser.js:9915-9917`):

```js
    visibleVariant = clampVariantIndex(saved.visible, arrivedVariants || expectedVariants)
      || clampVariantIndex(serverSession?.visibleVariant, arrivedVariants || expectedVariants)
      || (arrivedVariants > 0 ? 1 : 0);
```

So an out-of-range saved variant is ignored. The chain tries the server
summary value next. It then falls back to 1 when at least one variant arrived,
and to 0 when none arrived. The test count is `arrivedVariants` when it is not
zero, and `expectedVariants` in every other case.

The observer path applies the same "ignore, then fall back to 1" rule when the
first variant arrives (`live-browser.js:7320-7324`). It keeps the saved number
only when `savedVisibleVariant > 0 && savedVisibleVariant <= arrivedVariants`.
It uses 1 in every other case.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:2720, 2739, 2936-2941, 6835-6872, 7318-7324,
8498-8499, 9829-9835, 9915-9917`;
`tests/live-e2e/ui.mjs:724-793`;
`tests/live-e2e.test.mjs:2150-2166`.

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

The marker fallback. The code extracts a block only when it finds both
markers and the end marker is after the start marker. If the start marker is
absent, if the end marker is absent, or if `endIdx <= startIdx`, `block` is
the full file text (`live-browser.js:6691-6697`):

```js
// skill/scripts/live-browser.js:6691-6698
        const startMark = '<!-- impeccable-variants-start ' + sessionId + ' -->';
        const endMark = '<!-- impeccable-variants-end ' + sessionId + ' -->';
        const startIdx = html.indexOf(startMark);
        const endIdx = html.indexOf(endMark);
        const block = startIdx !== -1 && endIdx !== -1 && endIdx > startIdx
          ? html.slice(startIdx + startMark.length, endIdx).trim()
          : html;
        const doc = parser.parseFromString(block, 'text/html');
```

`String.prototype.indexOf` returns `-1` for an absent marker, so either absent
marker selects the whole-file branch. The `trim()` applies to the marker
slice only. The whole-file branch does not trim. The parser parses the whole
file as HTML, and the next line queries
`[data-impeccable-variants="<sessionId>"]` in it (`live-browser.js:6699`).

The call site. The `done` message starts the completion-driven fallback. It
waits 750 milliseconds, checks that the session is still `GENERATING` and
that the variant count is short, then calls
`injectVariantsFromSource(msg.file, msg.id, { generationCompleted: true })`
(`live-browser.js:7911-7916`). `recoverMissedGenerationCompletion` makes the
same call with the same 750-millisecond delay after a reconnect
(`live-browser.js:9978-9982`). A restored `CYCLING` session calls it with
`orphanDiscard: true` instead (`live-browser.js:9939-9941`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:6599-6610, 6660-6668, 6691-6699, 7911-7916,
9939-9941, 9978-9982`;
`tests/live-browser-source.test.mjs:1191-1200, 1259-1263, 1317-1325`.

#### The picked anchor snapshot

`buildPickedAnchorSnapshot(el)` (`live-browser.js:5328-5335`) returns null
when `el` is absent or is not an element. Otherwise it returns this object:

| Key | Type | Value |
|---|---|---|
| `tag` | string | `el.tagName`, in upper case. |
| `id` | string | `el.id`, or the empty string. |
| `classes` | array of strings | Every entry of `el.classList`, in class order, with no filter. |
| `text` | string | `el.textContent`, trimmed and cut to 120 code units. |

`handleGo` captures the snapshot synchronously, before it sends the generate
event: `pickedAnchorSnapshot = buildPickedAnchorSnapshot(elForCapture)`
(`live-browser.js:8540`). The insert path does not call this function. It
stores `insertPlaceholderSnapshot` instead. `saveSession` persists the object
as `pickedAnchor`, and `applySavedSessionMeta` restores it unchanged
(`live-browser.js:9788, 10005`).

`findLiveElementFromAnchorSnapshot(snapshot)` (`live-browser.js:5367-5388`)
uses two candidate fields:

- The id. When `snapshot.id` is not empty, the function calls
  `document.getElementById(snapshot.id)`. It returns that element when
  `isUsableInjectionAnchor` accepts it.
- The tag. The function lower-cases `snapshot.tag` and requires a non-empty
  value. It then walks every element with that tag name in document order.

For each tag candidate, the function applies these tests, in order:

1. `isUsableInjectionAnchor` must accept the candidate. The candidate needs a
   parent, must be in the document body, must not be chrome, and must not be
   inside a variants or carbonize wrapper.
2. The class test applies only when `snapshot.classes` has at least one
   identifier-safe name. Every such name must be in the candidate's class list.
3. The text test applies only when the snapshot has no id, no identifier-safe
   class, and the trimmed snapshot text is at least 4 code units. The live text
   must contain the first 40 code units of the snapshot text, or the snapshot
   text must contain the first 40 code units of the live text.

The function returns the first candidate that passes. It returns null when no
candidate passes.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:5328-5335, 5337-5343, 5367-5388, 8540, 9788,
10005`; `tests/live-browser-source.test.mjs`.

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

The normal source loop is in `completeSourceInjection`
(`live-browser.js:6598-6611`):

```js
// skill/scripts/live-browser.js:6598-6611 (abridged)
        const attempt = opts.attempt || 0;
        if (attempt < COMPLETED_SOURCE_FALLBACK_RETRIES) {
          setTimeout(() => {
            if (state !== 'GENERATING' || currentSessionId !== sessionId) return;
            if (arrivedVariants > 0) return;
            injectVariantsFromSource(opts.filePath, sessionId, { ...opts, attempt: attempt + 1 });
          }, COMPLETED_SOURCE_FALLBACK_RETRY_MS);
          return;
        }
      }
      recoverEmptyCycling('source-fallback-empty');
```

The compiled-template loop has the same shape and no variant guard
(`live-browser.js:6660-6668`):

```js
// skill/scripts/live-browser.js:6660-6668 (abridged)
      if (opts.generationCompleted && sessionId === currentSessionId) {
        const attempt = opts.attempt || 0;
        if (attempt < COMPLETED_SOURCE_FALLBACK_RETRIES) {
          setTimeout(() => {
            if (state !== 'GENERATING' || currentSessionId !== sessionId) return;
            injectVariantsFromSource(filePath, sessionId, { ...opts, attempt: attempt + 1 });
          }, COMPLETED_SOURCE_FALLBACK_RETRY_MS);
          return;
        }
```

The initial call does not set `attempt`, so `opts.attempt || 0` gives 0. Each
timer passes `attempt + 1`. The guard stops at attempt 3. A session that is
no longer `GENERATING`, or a changed session id, also stops the loop. The
normal source path then calls `recoverEmptyCycling('source-fallback-empty')`.

`recoverEmptyCycling` ends the empty session. It returns immediately when a
recovery is already in progress. Otherwise it writes one warning and sets the
message to `No variants were mounted. Please try again.`
(`live-browser.js:3098-3113`). The behavior then depends on the session type:

- A Svelte component session calls
  `resetSvelteComponentSession(currentSessionId, message)`. That function
  restores the preview wrapper, hides the shader overlay, disconnects the
  variant and anchor observers, stops the scroll lock, removes the variant
  style, clears the mount error card, the session, the handled ids, and the
  file metadata, resets the counters and the selection, sets `PICKING`, hides
  the bar, and shows the message for 5000 milliseconds
  (`live-browser.js:6446-6479`).
- Every other session calls `cleanup()`. That function hides the bar and the
  highlight, stops the observers and the scroll lock, removes the variant
  style, clears the scroll position, finalizes an insert session, clears the
  session and the file metadata, clears the selection, sets `PICKING`, and
  then shows the same message for 5000 milliseconds
  (`live-browser.js:10047-10136, 3108-3109`).

The normal source path is not a Svelte component session, so it uses the
`cleanup()` branch. After the retries exhaust, the session is over. The page
returns to pick mode with the toast. The code does not retry again.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:3098-3113, 6446-6479, 6484-6485, 6598-6611,
6660-6668, 10047-10136`;
`tests/live-browser-source.test.mjs:1184-1188, 1259-1263`.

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

### The Svelte component preview

A Svelte source file does not use the source-preview wrapper. The server
scaffolds real `.svelte` component variants under
`node_modules/.impeccable-live/<sessionId>/` and writes a manifest at
`<componentDir>/manifest.json`
(`crates/live/src/svelte_component.rs:23-52, 233-320, 493-560`).
`scaffold_svelte_component_session` builds the replace
manifest, and `scaffold_svelte_component_insert_session` builds the insert
manifest. The server writes the manifest; the browser only reads it.

The replace manifest has these keys: `id`, `previewMode` (always
`"svelte-component"`), `contractVersion` (2), `sourceFile`,
`sourceStartLine`, `sourceEndLine`, `count`, `propContract`,
`originalMarkup`, `seededSelectors`, `componentDir`, `componentDirAbs`,
`runtimeModule`, `runtimeModuleAbs`, `probeModule`, and `probeModuleAbs`
(`svelte_component.rs:233-320`). The insert manifest replaces
`contractVersion` and `seededSelectors` with `mode: "insert"`, `insertLine`,
`position`, `anchorStartLine`, `anchorEndLine`, `anchorMarkup`, and
`propContract: []` (`svelte_component.rs:493-560`). An agent can add
`arrivedVariants`. A publish can add `revision`, `revisionDir`, and
`revisionDirAbs`. The browser reads `id`, `count`, `arrivedVariants`,
`sourceFile`, `previewMode`, `mode`, `position`, `originalMarkup`,
`anchorMarkup`, `componentDir` or `revisionDir`, `runtimeModule`,
`probeModule`, and `propContract` (`live-browser.js:6052-6206`).

#### How the browser gets the manifest path

The manifest path arrives in the inbound Server-Sent Events (SSE)
`previewFile` field. It is not a separate `manifestPath` field on the wire.
`manifestPath` is the server-side key that `read_manifest` adds when it reads
the file (`crates/live/src/svelte_component.rs:561-575`).

- `variant_progress`: the handler calls
  `injectSvelteComponentsFromManifest(msg.previewFile, msg.id)` when
  `previewMode` is a framework component mode and `previewFile` is present
  (`live-browser.js:7856-7863`).
- `done`: `rememberSessionFileMeta(msg)` sets `currentPreviewFile` from
  `msg.previewFile`, or from `msg.file` when `msg.file` is a manifest path.
  The handler then calls
  `injectSvelteComponentsFromManifest(currentPreviewFile, msg.id)`
  (`live-browser.js:7887-7893, 9766-9782`).

The server adds `previewFile` to the `variant_progress` message from the
event `previewFile`, or from `file` when `previewFile` is absent
(`crates/live/src/server_state.rs:1215-1238`). For a poll reply, the server
reads the manifest at `file` when that path ends in `manifest.json`, has a
known preview directory, and has `previewMode` equal to `svelte-component`.
It then sends the manifest path as `previewFile` and the Svelte source file
as `file` and `sourceFile` (`crates/live/src/live_server.rs:1444-1494`).

The browser then reads the manifest with the same `/source` route that reads a
source file:

```text
GET http://localhost:<PORT>/source?token=<TOKEN>&path=<encodeURIComponent(manifestPath)>
```

`injectSvelteComponentsFromManifest` builds this request, parses the reply as
JSON, and stops with a mount failure when `manifest.id` is not the session id
(`live-browser.js:6052-6069`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:6052-6069, 7856-7863, 7887-7893, 9766-9782`;
`crates/live/src/svelte_component.rs:561-575`;
`crates/live/src/server_state.rs:1215-1238`;
`crates/live/src/live_server.rs:1444-1494`.

The `paramsByVariant` value shape. Svelte variants cannot carry a
`data-impeccable-params` attribute, because the Svelte compiler reads `{` in
an attribute value as an expression delimiter. The parameter declarations
are in `<componentDir>/params.json` instead. That file is a JSON object. Each
key is a variant number as a string, and each value is an array of parameter
entries. One entry has the same shape as one `data-impeccable-params` entry:
`{ id, kind, default, label, min?, max?, step?, options? }`. The loader
keeps only values that are arrays and drops every other key
(`live-browser.js:5580-5599`). `parseVariantParams` reads
`paramsByVariant[String(visibleVariant)]` for a Svelte session
(`live-browser.js:3228-3240`). The end-to-end fixture writes this file with
one array per variant (`tests/live-e2e/agent.mjs:1751-1793`).

`commitAcceptedSvelteComponentToDom(sessionId)` (`live-browser.js:6032-6050`)
runs from the accept cleanup when the accepted session is a Svelte component
preview. It returns false when no Svelte session matches `sessionId`, or when
the mounted anchor is missing. Otherwise it:

1. Clones the mounted anchor element.
2. For a non-insert manifest, merges the original attributes from
   `manifest.originalMarkup` onto the clone, and only when the original tag
   name matches. A `class` attribute adds each original class name to the
   clone. Every other attribute is set only when the clone does not already
   have it (`live-browser.js:6017-6030`).
3. Unmounts the Svelte instance through the runtime.
4. Removes the variant style element.
5. Replaces the preview wrapper with the clone.
6. Clears the Svelte session and the cached runtime promise, sets
   `selectedElement` to the clone, and returns true.

`scheduleAcceptCleanup` calls it in its microtask only when the accepted
session has `isSvelteComponent` set (`live-browser.js:9557-9572`).

#### The Svelte runtime module

The server writes two helper modules under the application root
(`crates/live/src/svelte_component.rs:23-72`):

| Module | File | Content |
|---|---|---|
| Runtime | `node_modules/.impeccable-live/__runtime.js` | `export { mount, unmount } from 'svelte';` |
| Probe | `node_modules/.impeccable-live/__probe.js` | `export const impeccableLivePreviewProbe = true;` |

The manifest gives both modules a served path and an absolute path:
`runtimeModule`, `runtimeModuleAbs`, `probeModule`, and `probeModuleAbs`
(`svelte_component.rs:195-230`). The browser imports `runtimeModule` with a
dynamic `import()`, tries the served path first and then the absolute path,
and tries again with a cache-busting `t=<timestamp>` query
(`live-browser.js:5567-5578`). The runtime has these calls:

- `runtime.mount(Component, { target, props, intro: false })`. It returns a
  mounted instance. The `target` is the adapter mount element. The `props`
  object is the result of the prop mapping below.
- `runtime.unmount(instance)`. It removes the mounted component.

The runtime has no switch call. A variant switch is one unmount of the current
instance, then one import of `v<number>.svelte`, then one `mount` call
(`live-browser.js:5904-5988`). `probeModule` has no mount or unmount call. The
browser imports it only to prove that the preview tree is reachable from the
development server (`live-browser.js:5556-5565`).

#### The prop contract

`propContract` is an array. Each entry has these keys
(`crates/live/src/svelte_ast.rs:1329-1350`):

| Key | Type | Meaning |
|---|---|---|
| `prop` | string | The property name in the generated component. |
| `expr` | string | The original Svelte expression. |
| `kind` | string | `text`, `raw`, `condition`, `collection`, or `handler`. |
| `placeholder` | string | The original expression in braces. |
| `item` | object, optional | Shape of a `collection` item. |
| `probe` | object, optional | Shape of the element that proves a `condition`. |

An `item` object has these keys: `rootTag`, `rootClasses`, `textSlots`,
`attrSlots`, `staticTexts`, `nestedUnsupported`, and `keyField` when an each
block has a key (`svelte_ast.rs:1150-1205, 528-548`). Each text slot is
`{ key, expr }`. Each attribute slot is `{ key, expr, attr, tag, classes }`. A
`probe` object is `{ tag, classes }` for a rendered element, or `{ className }`
for a `class:` directive (`svelte_ast.rs:1266-1276, 704-711`).

The browser maps live DOM values into one `propValues` object for the mounted
component (`live-browser.js:5720-5810`):

- `text` and `raw`: the value comes from the original markup expression and
  the live text, matched in source order after block regions are removed.
- `condition`: the value is a boolean. For a `probe` with a tag, it is true
  when the live element contains a match for the probe selector. For a probe
  with `className`, it is true when the live element or a descendant has that
  class.
- `collection`: the value is an array. The browser selects each item by
  `rootTag` and `rootClasses`. It fills each text slot from the visible item
  text that is not a static text. It fills each attribute slot from the item
  element or a descendant. It fills a missing `keyField` with
  `impeccable-live-<index>`.
- `handler`: the value keeps the default no-op function.

The scaffold writes one prop script into each generated component. The default
values are `''` for `text` and `raw`, `false` for `condition`, `[]` for
`collection`, and `() => {}` for `handler` (`svelte_ast.rs:1600-1645`).

#### The `text` and `raw` matcher

`buildSveltePropValuesFromLiveElement(liveEl, manifest)` chooses the matcher by
`manifest.contractVersion` (`live-browser.js:5720-5732`). Version 2 calls
`buildSveltePropValuesV2`. Every other version calls
`buildSvelteExpressionTextMap` on the original markup and the live element.
The token is `entry.previewToken || '{' + entry.expr + '}'`. The value is
`map.get(token) || ''`.

Version 2 prepares `text` and `raw` in this order
(`live-browser.js:5794-5810`):

```js
// skill/scripts/live-browser.js:5794-5810 (abridged)
const strippedMarkup = stripSvelteBlockRegions(manifest.originalMarkup || '');
const sourceOriginal = parseOriginalMarkupElement(strippedMarkup);
if (sourceOriginal) {
  const excluded = [];
  for (const els of itemElsByProp.values()) excluded.push(...els);
  const filteredLive = cloneWithoutElements(liveEl, excluded);
  const map = buildSvelteExpressionTextMap(sourceOriginal, filteredLive);
  for (const entry of textEntries) {
    const token = '{' + entry.expr + '}';
    if (map.has(token)) values[entry.prop] = map.get(token) || '';
  }
}
```

`textEntries` is every contract entry with `kind` equal to `text` or `raw`.
`raw` has no separate matcher. Both kinds use the same map. A prop with no map
entry keeps its scaffold default, `''`.

The block removal has this order (`live-browser.js:5834-5885`):

1. `stripSvelteKeyDelimiters` removes each `{#key ...}` opening tag, including
   nested braces, and removes each `{/key}`. It keeps the content, because the
   content always renders.
2. For `each`, then for `if`, the code finds `{#each` or `{#if` and scans with
   a depth count. It removes the balanced `{#each ...}...{/each}` or
   `{#if ...}...{/if}` region, delimiters and content. Nesting is supported. A
   region with no matching close is left unchanged.

`cloneWithoutElements(liveEl, excluded)` removes the hydrated `collection`
items from the live side (`live-browser.js:5887-5905`). It first sets
`data-impeccable-hydration-excluded="1"` on each excluded original. It then
deep-clones `liveEl`, removes each clone with that attribute, and removes the
marker from each original. When the excluded list is empty, it returns
`liveEl` itself, not a clone.

The exact matcher is `buildSvelteExpressionTextMap`
(`live-browser.js:6758-6799`):

```js
// skill/scripts/live-browser.js:6758-6799
function buildSvelteExpressionTextMap(sourceOriginal, liveOriginal) {
  const map = new Map();
  if (!sourceOriginal || !liveOriginal) return map;

  const sourceNodes = collectTextNodes(sourceOriginal)
    .filter((node) => /\{[^{}]+\}/.test(node.nodeValue || ''));
  const liveTexts = collectTextNodes(liveOriginal)
    .map((node) => normalizePreviewText(node.nodeValue || ''))
    .filter(Boolean);
  let liveIndex = 0;

  for (const sourceNode of sourceNodes) {
    const sourceText = sourceNode.nodeValue || '';
    const tokens = sourceText.match(/\{[^{}]+\}/g) || [];
    if (tokens.length === 0) continue;

    const liveText = liveTexts[liveIndex++] || '';
    if (!liveText) continue;

    if (tokens.length === 1) {
      const token = tokens[0];
      const normalizedSource = normalizePreviewText(sourceText);
      if (normalizedSource === token) {
        map.set(token, liveText);
        continue;
      }

      const match = liveText.match(expressionTextMatcher(sourceText, [token]));
      if (match && match[1]) map.set(token, match[1].trim());
      continue;
    }

    if (normalizePreviewText(sourceText) === tokens.join(' ')) {
      for (const token of tokens) {
        const tokenLiveText = liveTexts[liveIndex - 1] || '';
        if (tokenLiveText) map.set(token, tokenLiveText);
      }
    }
  }

  return map;
}
```

The rules are exact:

- `sourceNodes` is every text node in document order whose value contains at
  least one `{...}` token with no nested brace.
- `liveTexts` is every text node in document order. Each value is normalized.
  An empty value is removed.
- One live text node pairs with each source node that has tokens, by index.
  The index advances even when the live text is empty, so an empty pair does
  not shift the next source node to the next live node.
- One token and source text equal to the token: the token maps to the live
  text directly.
- One token and literal text around it: the code builds an anchored regular
  expression from the source text. Each literal span is escaped and each
  white-space run becomes `\s*`. The token becomes the only capture group,
  `(.*?)`. The captured text is trimmed and stored.
- More than one token: a value is stored only when the normalized source text
  equals the tokens joined by one space. Then every token gets the same live
  text, the value paired with this source node. A multi-token node with any
  other literal text sets no value.

The helper code is:

```js
// skill/scripts/live-browser.js:6801-6813, 6827-6829
function expressionTextMatcher(sourceText, tokens) {
  let pattern = '^';
  let cursor = 0;
  for (const token of tokens) {
    const index = sourceText.indexOf(token, cursor);
    if (index === -1) continue;
    pattern += escapeRegExp(sourceText.slice(cursor, index)).replace(/\s+/g, '\\s*');
    pattern += '(.*?)';
    cursor = index + token.length;
  }
  pattern += escapeRegExp(sourceText.slice(cursor)).replace(/\s+/g, '\\s*') + '$';
  return new RegExp(pattern);
}

function normalizePreviewText(value) {
  return String(value || '').replace(/\s+/g, ' ').trim();
}
```

`collectTextNodes(root)` is a `TreeWalker` with `NodeFilter.SHOW_TEXT`. It
returns every text node in document order (`live-browser.js:6815-6825`).
`escapeRegExp(value)` prefixes each regular-expression metacharacter with a
backslash (`live-browser.js:6831-6833`).

#### The `collection` filler

The `collection` branch runs before the text matcher
(`live-browser.js:5749-5785`):

```js
// skill/scripts/live-browser.js:5749-5785 (abridged)
if (entry.kind === 'collection' && entry.item && entry.item.rootTag) {
  const selector = entry.item.rootTag + (entry.item.rootClasses || []).map((c) => '.' + cssEscapeIdent(c)).join('');
  let matches = [];
  try { matches = Array.from(liveEl.querySelectorAll(selector)); } catch { matches = []; }
  itemElsByProp.set(entry.prop, matches);
  const statics = new Set((entry.item.staticTexts || []).map((t) => String(t).trim()));
  const slots = entry.item.textSlots || [];
  values[entry.prop] = matches.map((itemEl, index) => {
    const texts = collectVisibleTexts(itemEl).filter((t) => !statics.has(t));
    const item = {};
    slots.forEach((slot, i) => { item[slot.key] = texts[i] != null ? texts[i] : ''; });
    for (const slot of entry.item.attrSlots || []) {
      if (item[slot.key] != null || !slot.tag) continue;
      const sel = slot.tag + (slot.classes || []).map((c) => '.' + cssEscapeIdent(c)).join('');
      let el = null;
      try { el = itemEl.matches(sel) ? itemEl : itemEl.querySelector(sel); } catch { el = null; }
      const value = el ? el.getAttribute(slot.attr) : null;
      if (value != null) item[slot.key] = value;
    }
    if (entry.item.keyField && item[entry.item.keyField] == null) {
      item[entry.item.keyField] = 'impeccable-live-' + index;
    }
    return item;
  });
}
```

The rules are exact:

1. The item selector is `rootTag`, then a dot and each class in `rootClasses`.
   Each class name is escaped with `cssEscapeIdent`. That helper returns
   `CSS.escape(value)`. When the call throws, it returns the value with every
   character outside `[a-zA-Z0-9_-]` removed (`live-browser.js:5814-5816`).
   Here `CSS` is Cascading Style Sheets.
   The code runs `liveEl.querySelectorAll(selector)`. A selector error gives
   an empty list.
2. `statics` is the set of trimmed `staticTexts` strings.
3. `collectVisibleTexts(itemEl)` walks every text node under the item with a
   `TreeWalker`. It trims each value, keeps non-empty values, and keeps
   document order (`live-browser.js:5818-5832`).
4. The code removes each visible text that exactly equals a static text.
5. `textSlots` are filled in contract order. Slot `i` gets the `i`-th
   remaining text. A missing text becomes `''`.
6. `attrSlots` run after the text slots. A slot is skipped when its key is not
   null or undefined, which includes the empty string that a text slot can
   set, or when `slot.tag` is falsy. The element selector is `slot.tag`, then
   a dot and each class in `slot.classes`. The code uses the item element
   itself when it matches; otherwise it uses the first matching descendant. It
   reads `slot.attr` with `getAttribute`. A null attribute value leaves the
   key unset.
7. `keyField` is filled only when `item[entry.item.keyField] == null`. The
   value is `impeccable-live-` and the 0-based item index. This value prevents
   a Svelte `each_key_duplicate` error, because the key is not rendered.

The `condition` branch runs for each contract entry with `kind ===
'condition'` (`live-browser.js:5786-5798`):

```js
} else if (entry.kind === 'condition') {
  if (entry.probe && entry.probe.tag) {
    const selector = entry.probe.tag + (entry.probe.classes || []).map((c) => '.' + cssEscapeIdent(c)).join('');
    try { values[entry.prop] = !!liveEl.querySelector(selector); } catch { /* keep default */ }
  } else if (entry.probe && entry.probe.className) {
    try {
      values[entry.prop] = liveEl.classList.contains(entry.probe.className)
        || !!liveEl.querySelector('.' + cssEscapeIdent(entry.probe.className));
    } catch { /* keep default */ }
  }
}
```

A tag probe searches descendants only, not `liveEl` itself. A `className`
probe tests `liveEl` first and then its descendants. A selector error keeps
the scaffold default, `false`. A `handler` entry has no branch, so it keeps
the default `() => {}`.

#### The `params.json` route

The parameter file uses the same `/source` route as a source file
(`live-browser.js:5580-5600`):

```js
// skill/scripts/live-browser.js:5580-5600 (abridged)
async function loadSvelteComponentParams(manifest) {
  const dir = String(manifest?.revisionDir || manifest?.componentDir || '').replace(/^\/+/, '');
  if (!dir) return {};
  const paramsPath = dir + '/params.json';
  const url = 'http://localhost:' + PORT + '/source?token=' + TOKEN + '&path=' + encodeURIComponent(paramsPath);
  try {
    const res = await fetch(url);
    if (!res.ok) return {};
    const parsed = JSON.parse(await res.text());
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {};
    const out = {};
    for (const [key, value] of Object.entries(parsed)) {
      if (Array.isArray(value)) out[String(key)] = value;
    }
    return out;
  } catch {
    return {};
  }
}
```

The exact request is:

```text
GET http://localhost:<PORT>/source?token=<TOKEN>&path=<encodeURIComponent((revisionDir || componentDir) + '/params.json')>
```

The directory is `manifest.revisionDir || manifest.componentDir`, with its
leading slashes removed. So after a publish, the browser reads
`<revisionDir>/params.json`. A missing directory gives `{}` before any
request. The server route (`crates/live/src/live_server.rs:886-926`) applies
these rules:

1. A bad token returns status 401.
2. An empty path or a path with `..` returns status 400 with `Bad path`.
3. The server resolves the path against its working directory and canonicalizes
   both the root and the target.
4. An empty relative path, a path that starts with `..`, or an absolute
   relative path returns status 403.
5. A missing or unreadable file returns status 404.
6. A success returns the raw file with `text/html; charset=utf-8`. The route
   does not set a JSON content type.

The browser parses the reply as JSON. A root value that is not an object, or
is an array, gives `{}`. The loader keeps only keys whose value is an array and
writes each key as a string. `parseVariantParams` reads
`byVariant[String(visibleVariant)] || byVariant[visibleVariant]` for a Svelte
session and returns the array, or `[]` when it is missing or not an array
(`live-browser.js:3228-3241`). The loader runs in
`injectSvelteComponentsFromManifest` after the manifest id check and before
the first mount (`live-browser.js:6077`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:3228-3241, 5580-5600, 5720-5810, 5818-5905,
6077, 6758-6829`;
`crates/live/src/live_server.rs:886-926`;
`tests/live-e2e/agent.mjs:1751-1793`;
`tests/live-e2e.test.mjs:451`;
`docs/CLI-CONTRACT.md:1663, 1853, 1855`.

#### Variant switching after mount

The visible variant of a Svelte component preview is the mounted instance, not
a stylesheet rule. `selectVariant` calls `showVariantInDOM`
(`live-browser.js:6835-6868`). When the current session is a Svelte component
session, `showVariantInDOM` calls `mountSvelteComponentVariant(num)`
(`live-browser.js:5904-5988`). That function:

1. Records the previous anchor as a frozen anchor.
2. Loads the runtime.
3. Imports `v<num>.svelte` from the manifest `revisionDir` or `componentDir`.
4. Calls `runtime.unmount` on the current instance when one exists.
5. Calls `runtime.mount` with the new component and the same `propValues`.
6. Sets `mountedVariant = num`, updates `selectedElement`, and sends a
   `variant_mounted` event to the server (`live-browser.js:6245-6255`).

The normal source path instead updates one injected stylesheet rule
(`updateVariantStateStylesheet`). A Svelte mount has no scaffolded variant
`<div>`, so the stylesheet is not used for it.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:3228-3240, 5556-5580, 5720-5810, 5904-5988,
6245-6255, 6835-6868, 9557-9572`;
`crates/live/src/svelte_component.rs:23-72, 195-320`;
`crates/live/src/svelte_ast.rs:528-548, 704-711, 1150-1205, 1266-1276,
1329-1350, 1600-1645`; `tests/live-e2e/agent.mjs:1748-1793`;
`tests/live-e2e.test.mjs:397-405`; `docs/CLI-CONTRACT.md:1842-1851`.

#### The variant module specifier

`mountSvelteComponentVariant` builds one relative module path and one absolute
module path for each variant (`live-browser.js:5904-5928`):

- The directory is `manifest.revisionDir || manifest.componentDir`, with its
  leading slashes removed. The absolute directory is
  `manifest.revisionDirAbs || manifest.componentDirAbs || null`.
- The extension is `manifest.componentExtension || 'svelte'`.
- The relative path is `moduleBase.replace(/\/+$/, '') + '/v<num>.' +
  extension`. `moduleBase` is `manifest.componentModuleBase`, or `'/'` and
  the relative directory.
- The absolute path is the absolute directory, then `/v<num>.` and the
  extension.

`componentModuleCandidates` turns the paths into browser URLs in this order
(`live-browser.js:5523-5536`):

1. `new URL(base + rel, location.origin).href`. `base` is the detected
   development-server base. `detectDevServerBase` reads the `src` of each
   `<script type="module">` and takes the text before `/@vite/client`; the
   default is `/` (`live-browser.js:5510-5521`). `rel` is the relative path
   with its leading slashes removed.
2. When `base` is not `/`, `new URL('/' + rel, location.origin).href`.
3. When the absolute path exists, the served form `base + '@fs/' + absPath`,
   with leading slashes removed.
4. When `base` is not `/`, the same `@fs/` path at the server root.

`importFirstReachable(candidates, true)` tries each candidate in order. It
adds a cache-busting query before each call: `?t=<Date.now()>` when the URL
has no query, and `&t=<Date.now()>` when it has one. It then calls
`import(/* @vite-ignore */ url)` (`live-browser.js:5538-5551`). So the exact
specifier is an absolute browser URL, for example:

```text
http://localhost:5173/node_modules/.impeccable-live/<sessionId>/r1/v1.svelte?t=1754042400000
```

The `revisionDir` form comes first when the manifest has it. The served URL
comes before the absolute `@fs` URL. `importFirstReachable` returns the
candidate URL without the cache-busting query, and that URL is the `url` field
of the `variant_mounted` event (`live-browser.js:5928, 6245-6254`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:5510-5551, 5904-5928, 6245-6254`;
`docs/CLI-CONTRACT.md:1855`;
`tests/live-e2e.test.mjs:1574-1579`.

#### The preview wrapper and mount target

The browser builds the preview tree in
`injectSvelteComponentsFromManifest(manifestPath, sessionId)`
(`live-browser.js:6052-6213`). First it finds the original live element from
`manifest.originalMarkup`. For a non-insert manifest,
`findLiveElementForSvelteManifest` calls
`resolveLiveInjectionAnchor(manifest.originalMarkup || manifest.anchorMarkup
|| '')` (`live-browser.js:5458-5464`). `parseOriginalMarkupElement` wraps the
markup in `<div id="impeccable-anchor">`, parses it, and returns the first
element child (`live-browser.js:5310-5314`). When no live element is found,
the code enters recovery and waits for the element to appear
(`live-browser.js:6115-6127`).

The code then makes two nodes (`live-browser.js:6130-6139`):

- Wrapper: a `div` with `data-impeccable-variants="<sessionId>"`,
  `data-impeccable-variant-count="<count>"`,
  `data-impeccable-preview="<previewMode>"`, and
  `style.display = 'contents'`.
- Mount target: a child `div` with
  `data-impeccable-component-mount="<sessionId>"` and
  `style.display = 'contents'`.

The wrapper goes into the document in one of two ways:

- Replace mode: `liveEl.parentElement.replaceChild(wrapper, liveEl)`
  (`live-browser.js:6148`). The original node is kept in
  `detachedOriginal` (`live-browser.js:6142`).
- Insert mode: the wrapper goes before `liveEl`, or after it, and
  `detachedOriginal` is null (`live-browser.js:6141-6147`).

The mount target is the `target` of every `runtime.mount` call
(`live-browser.js:5935-5939`). The wrapper and the mount target are made once.
A variant switch does not replace them. A switch unmounts the current
instance, imports `v<number>.svelte`, and mounts the new component into the
same `mountTargetEl` (`live-browser.js:5904-5941`).
`getMountedSvelteComponentAnchor` reads
`session.mountTargetEl.firstElementChild` (`live-browser.js:3204-3206`).

The frozen anchor keeps a usable rectangle during a switch. Before the
switch, `makeFrozenAnchor(previousAnchor)` makes a stand-in that keeps the old
rectangle, tag name, id, and class list (`live-browser.js:5924-5925`;
`live-browser-dom.js:47-65`). It returns null when the element has no
rectangle, or when its width or height is not greater than 0.5 pixels. The
driver stores the stand-in in `svelteComponentSession.swapAnchor`, so layout
code still has a rectangle while the old component is unmounted. After the
new component mounts, `applyOriginalAttrsToSvelteAnchor` copies the original
tag's attributes onto the new anchor. A `class` attribute adds class names.
Every other attribute is set only when the new anchor does not have it
(`live-browser.js:5944-5962, 6017-6030`). The driver then clears the swap
anchor.

"Block regions" in the `text` and `raw` value map are the Svelte control-flow
regions `{#each}...{/each}` and `{#if}...{/if}`. `buildSveltePropValuesV2`
fills a `text` or `raw` prop in four steps (`live-browser.js:5744-5812`):

1. `stripSvelteBlockRegions` first calls `stripSvelteKeyDelimiters`. That
   function removes only the two `{#key}...{/key}` delimiters and keeps the
   content, because the content always renders
   (`live-browser.js:5863-5885`).
2. `stripSvelteBlockRegions` then removes each balanced `{#each}...{/each}`
   and `{#if}...{/if}` region, delimiters included, with nesting support
   (`live-browser.js:5829-5861`).
3. The code parses the stripped `manifest.originalMarkup` and makes a copy of
   the live element with every hydrated `collection` item removed
   (`live-browser.js:5798-5803`).
4. `buildSvelteExpressionTextMap` matches the source expression tokens to the
   live text in source order (`live-browser.js:5804-5808`).

The strip keeps loop and condition tokens from consuming a live text slot, so
those tokens cannot shift every following expression. The exact matcher and
the exact block-removal rules are in "The `text` and `raw` matcher" above.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:3204-3206, 5310-5314, 5458-5464, 5744-5812,
5829-5885, 5904-5941, 6017-6030, 6052-6213`;
`skill/scripts/live-browser-dom.js:47-65`;
`tests/live-e2e/ui.mjs:1059`; `tests/live-e2e.test.mjs:564, 2163`;
`tests/live-e2e/agent.mjs:1748-1793`;
`tests/live-svelte-adapter-deepseek.test.mjs:204`.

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
not hijack each other.

#### Scroll, insert, and page identity restore

Scroll position has a separate storage key. `live-browser-session.js` makes the
key as `sessionKey + '-scroll'`, where `sessionKey` is the prefix plus
`-session` (`live-browser-session.js:50-52`). With the `impeccable-live`
prefix, the key is `impeccable-live-session-scroll`. The value is the result of
`String(y)` in `localStorage`. `writeScrollY(y)` writes it. `readScrollY()`
parses it with `parseFloat` and returns null when the value is absent or not
finite. `clearScrollY()` removes it (`live-browser-session.js:147-160`). The
driver wraps these three functions at `live-browser.js:251-253`.

At script parse time, the driver sets `history.scrollRestoration = 'manual'`
and applies the saved value with `window.scrollTo(0, savedY)`. It repeats the
apply on `document.fonts.ready` and on the `load` event, because a font swap
can increase `document.scrollHeight` after the first call
(`live-browser.js:251-277`).

`startScrollLock(sessionId, initialTargetY, initialAnchorTop)`
(`live-browser.js:7085-7202`) holds the page at a fixed scroll position during
DOM changes:

1. It stores the target Y and the anchor top. It sets
   `history.scrollRestoration = 'manual'`.
2. It adds one `<style>` node with id `impeccable-scroll-anchor-lock` and the
   rule `html,body{overflow-anchor:none !important;}`. The rule stops the
   browser's own scroll anchoring from fighting the lock.
3. It observes `document.body` with `childList` and `subtree`. A mutation
   inside the session wrapper, or the addition of the wrapper, schedules one
   animation-frame correction.
4. The correction first compares the anchor's current top with the stored
   top. A difference of 0.5 pixels or more scrolls by that delta and updates
   the stored target Y. Otherwise it compares `window.scrollY` with the target
   and scrolls back to the target when the difference is 0.5 pixels or more.
5. User gestures on `wheel`, `touchstart`, `touchmove`, and the scroll keys
   `PageDown`, `PageUp`, Space, `End`, `Home`, `ArrowDown`, and `ArrowUp`
   re-anchor the target to the new position and write the new Y. A scroll
   event snaps the page back to the target unless a user gesture occurred in
   the last 250 milliseconds.
6. An `AbortController` removes the style node when the lock stops.

`stopScrollLock()` (`live-browser.js:7204-7217`) disconnects the observer,
cancels the animation frame, aborts the controller, and clears the target and
anchor. It does not clear the persistent scroll key, because the next resume
needs the Y value from Go time.

`startScrollTracking()` (`live-browser.js:7367-7399`) is a separate loop. It
runs one `requestAnimationFrame` callback and repeats. On each frame it
repositions the bar, the highlight, the edit badge, the annotation overlay,
the insert placeholder, and the parameter panel for the current state. It
calls `ensureInsertPlaceholder` when an insert session is generating.
`stopScrollTracking()` cancels the frame (`live-browser.js:7401-7403`). It
does not change the scroll lock.

The saved session has these fields for restore:

- `origin`: the string `'agent'` when an agent target fired the Go, and
  `undefined` otherwise. The live value is `sessionOrigin`, which is `'agent'`
  or `null`. Restore sets `sessionOrigin = saved.origin === 'agent' ? 'agent'
  : null` (`live-browser.js:9798`). The value hides the edit badge for an
  agent-started session.
- `insertPlaceholder`: the `insertPlaceholderSnapshot` object. It has the
  keys `width`, `height`, `marginLeft`, `marginTop`, `position`, `layoutAxis`,
  `anchorTag`, `anchorClasses`, and `anchorText`
  (`live-browser.js:2159-2171`). The width and height are rounded
  `offsetWidth` and `offsetHeight` values in CSS pixels. The two margins are
  parsed floating-point pixel values. `position` is `"before"` or `"after"`.
  `layoutAxis` is `"row"` or `"column"`. `anchorTag` is the upper-case tag
  name. `anchorClasses` is the raw `className` string. `anchorText` is the
  trimmed text, cut to 120 code units. Restore assigns the object unchanged
  from `saved.insertPlaceholder` (`live-browser.js:9787, 10407-10408`). An
  insert generation uses it to rebuild the placeholder:
  `findInsertAnchorInDom` (`live-browser.js:2173-2189`) selects the first
  element with the same tag and first class, checks the first 40 code units of
  `anchorText`, and `ensureInsertPlaceholder` applies the saved width, height,
  and margins (`live-browser.js:2197-2235`).
- `pageHash`: `location.hash` when it is not empty. It is a string such as
  `#features`.
- `pageSearch`: `location.search` when it is not empty. It is a string such as
  `?tab=one`.

`pageHash` and `pageSearch` are audit fields. The driver writes them in
`saveSession` (`live-browser.js:10008-10009`) but has no code path that reads
them back. No test reads them. A restored session therefore does not change
the current hash or search string.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-session.js:50-52, 147-160`;
`skill/scripts/live-browser.js:251-277, 7085-7217, 7367-7403, 9787-9799,
10004-10009, 10407-10408`; `tests/live-browser-session.test.mjs:1-90`.

Checkpoints journal progress to the server with a monotonic revision:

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

#### The `sendCheckpoint` builder

`sendCheckpoint` sends one generic checkpoint for the current session. It has
one parameter and no option object. The listing below gives the function in
full (`skill/scripts/live-browser.js:8139-8142`).

```js
// skill/scripts/live-browser.js:8139-8142
  function sendCheckpoint(reason) {
    if (!currentSessionId) return Promise.resolve(null);
    return sendEvent(checkpointPayload(reason)).catch(() => null);
  }
```

The rules:

1. Signature: `sendCheckpoint(reason)`. The one parameter is the checkpoint
   `reason` string, for example `'generate_started'`, `'variants_progress'`,
   or `'variants_ready'`. The function takes no session id and no options. It
   always reads the session id and the payload from the current live state.
2. No session: when `currentSessionId` is falsy, the function returns
   `Promise.resolve(null)` at once. It does not build a payload and does not
   send a request.
3. Payload: `checkpointPayload(reason)` (`live-browser.js:8119-8137`) builds
   the body. The body carries `type: 'checkpoint'`, `id: currentSessionId`,
   one new `revision` from `sessionState.nextCheckpointRevision()`,
   `revisionDomain: 'browser'`, `owner: browserOwner`, `phase:
   String(state || '').toLowerCase()`, `reason`, `pageUrl:
   location.pathname`, `expectedVariants`, `arrivedVariants`,
   `visibleVariant`, `sourceFile`, `previewFile`, `previewMode`, and
   `paramValues`. It has no `message` key. The subsection "The steer
   checkpoint envelope and `message`" gives the separate steer builder.
4. Send: `sendEvent(...)` sends the `POST` to `/events` with the token in the
   query string and in the body. `sendCheckpoint` passes no `opts`, so
   `throwOnError` is absent.
5. Return value: the function returns a promise. The promise resolves with
   the `Response` object when the `POST` returns status 200 to 299. It
   resolves with `null` in every other case: the two named-refusal handlers,
   a 4xx or 5xx status, a transport failure, and any rejection caught by the
   trailing `.catch(() => null)`. The caller does not get a rejected promise
   on the normal path.
6. Local effect: the function shows no toast and changes no live field. A
   refused checkpoint can still clear the local session through
   `abandonForeignSession`, because the refusal handler runs inside
   `sendEvent`.
7. Callers: `queueCheckpoint` calls it after a 120-millisecond debounce
   (`live-browser.js:8159-8166`). `captureAndEmit` sends `generate_started`
   only when the generate response is truthy and the session id is still
   current (`live-browser.js:9012, 9056`). The variant loop sends
   `variants_progress` and `variants_ready` (`live-browser.js:10457,
   10466`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:8119-8142, 8159-8166, 9012, 9056, 10457,
10466`; `tests/live-browser-source.test.mjs:16-20, 695-699`;
`tests/live-e2e.test.mjs:1290-1315`.

#### The checkpoint revision counter

`sessionState.nextCheckpointRevision()` supplies the `revision` number. The
counter is one closure variable in the session helper
(`live-browser-session.js:53, 97-102`). The rules are:

1. Initial value: `0`. `createLiveBrowserSessionState` sets
   `checkpointRevision = 0`. Each helper instance has its own counter. A new
   instance starts at `0` before its first call.
2. Read-back before increment: the function first calls `loadSession()`.
   `loadSession()` raises the counter to the stored value when the stored
   session has an integer `checkpointRevision` and that value is larger than
   the current counter. It uses `Math.max` (`live-browser-session.js:68-78`).
3. Increment: the function adds exactly `1` to the counter.
4. Save: when the loaded session has an `id`, the function writes the session
   back with the new counter through `saveSession(existing)`. When there is no
   stored session, or the stored value has no `id`, the function does not write
   the new counter.
5. Return: the function returns the new counter.

The counter does not reset for each session. It is monotonic for one
`localStorage` key, `<prefix>-session`, and it continues across sessions and
across browser tabs that share that key. A new session id does not set it back
to `0`. The reset happens only at the start of a helper instance with no
stored session value: a new page with empty storage, cleared storage, or
denied storage. In those cases the first call returns `1`, because the
initial `0` plus one is one. `seedCheckpointRevision(value)` can raise the
counter to an integer value, and `currentCheckpointRevision()` reads it, but
neither resets it (`live-browser-session.js:104-111`). `saveSession` also
calls `loadSession()` before it writes, so a save from an instance that is
behind storage does not lower the stored value
(`live-browser-session.js:80-91`). One race remains. `localStorage` has no
compare-and-set. A save from another tab that lands between this read and this
write can still lower the stored value (`live-browser-session.js:82-85`).

The tests show these values. With one shared storage, calls in the first
instance return `1`, then `2`, and the first call in a second instance returns
`3`. A later save from the second instance keeps the stored `2`. With denied
storage, the first call returns `1`
(`tests/live-browser-session.test.mjs:30-56, 89-102`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-session.js:53, 68-111`;
`skill/scripts/live-browser.js:8119-8123, 8144-8149`;
`tests/live-browser-session.test.mjs:30-56, 89-102`.

`resumeSession` (`live-browser.js:10324-10501`) runs at init and after any
deferred wrapper arrival. It finds a `[data-impeccable-variants]` wrapper in
the DOM, restores the saved visible variant, re-arms the observer, and
re-establishes the scroll lock. A browser with no local record can adopt a
durable server session, but only when the session's `pageUrl` matches the
current page and its phase is adoptable.

#### Session adoption and the phase rank

A browser with no local session can adopt one durable server session. The
session must pass every test in `findAdoptableServerSession`
(`skill/scripts/live-browser.js:9844-9869`):

- It has an `id`.
- Its phase is not terminal. The terminal phases are `completed`,
  `discarded`, `discard_requested`, and `accept_requested`
  (`live-browser.js:9816-9818`).
- The driver has not handled its id.
- Its `pageUrl` is present and matches the current page.
- It has a `previewFile` or a `sourceFile`.
- `expectedVariants` is greater than 0.
- Its phase is one of these four adoptable values: `generate_requested`,
  `variants_ready`, `generating`, or `cycling`.

Adoption runs only when the local cache has no matching session
(`restoreSessionWithoutWrapper`, `live-browser.js:9881-9894`). The adopted
session enters `GENERATING` with `serverSessionAsSavedShape`; the source or
manifest injection then settles the final state (`live-browser.js:9871-9880`).

The tie-break among several matching active sessions is first match in the
array. `findAdoptableServerSession` calls `activeSessions.find`, so it takes
the first session that passes the tests. The server builds that array in
`active_session_summaries`. The order comes from `list_active_sessions`,
which removes duplicate ids, sorts the ids as strings with `ids.sort()`, and
returns the snapshots in that order
(`crates/live/src/session.rs:206-224`,
`crates/live/src/server_state.rs:646-652`). Session ids are random
8-character hexadecimal strings, so this
order is not chronological. If no session passes the tests, no adoption
occurs.

`shouldAdvancePhase(current, next)` (`live-browser.js:176-184`) uses this
ordered rank table (`live-browser.js:162-175`):

| `generationPhase` | Rank |
|---|---|
| `queued` | 0 |
| `picked_up` | 1 |
| `scaffolding` | 2 |
| `scaffold_fallback` | 3 |
| `source_ready` | 4 |
| `generation_ready` | 5 |
| `generating` | 5 |
| `variants_progress` | 5 |
| `first_reviewable` | 8 |
| `second_reviewable` | 11 |
| `all_variants_ready` | 12 |
| `variants_ready` | 12 |

The function returns false when `next` is falsy or equal to `current`. When
either phase has no rank, it returns true, so an unknown phase is never
blocked. Otherwise it returns true only when the next rank is greater than
or equal to the current rank. A known lower rank can never replace a known
higher rank. The handler applies it in the `agent_phase` case: it advances
`generationPhase` only when `shouldAdvancePhase` allows it
(`live-browser.js:7846`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:162-184, 9816-9869, 9871-9894, 9948-9956`;
`crates/live/src/server_state.rs:646-652`;
`crates/live/src/session.rs:206-224`.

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

The `accepted == null` branch. `accepted` is the result of
`wrapper.querySelector('[data-impeccable-variant="<pending.variant>"]')`
(`live-browser.js:9719`). When it is null, the code skips the whole
`if (accepted)` block. The `style[data-impeccable-css]` lookup and the
accepted-node work do not run. `wrapper.remove()` is after the `if` block,
not inside it, so it still runs (`live-browser.js:9720-9732`). The source
test checks this rule: "always remove the wrapper, even when the accepted
variant node is missing" (`tests/live-browser-source.test.mjs:487-490`).

The style lookup and carbonize. The function has no carbonize test. The
`style[data-impeccable-css]` lookup runs inside `if (accepted)`, after the
`accepted` test and before `wrapper.remove()`. It is not gated on the wrapper
type. The carbonize case is detected by the callers, with the wrapper
attribute, before the call: `findAcceptedRuntimeWrappers` collects
`[data-impeccable-variants="<id>"]` and
`[data-impeccable-carbonize="<id>"]` (`live-browser.js:9645-9651`), and
`acceptedDomAlreadyClean` tests `[data-impeccable-carbonize]`
(`live-browser.js:9610-9615`). So the lookup runs after the `accepted` test
and before `wrapper.remove()`. It does not run after a carbonize test, because
this function has no carbonize test.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:9610-9615, 9645-9651, 9716-9733`;
`tests/live-browser-source.test.mjs:487-490`;
`tests/live-static-accept.test.mjs:79-126`;
`tests/live-e2e-accept-cleanup-regression.test.mjs:171-187`.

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

#### The pending accepted session

`handleAccept` builds one record and stores it in `pendingAcceptedSession`
(`live-browser.js:9474-9522`). The record has these fields:

| Field | Type | Source |
|---|---|---|
| `id` | string | The accepted session id. |
| `variant` | string | `String(visibleVariant)`. |
| `isSvelteComponent` | boolean | True for a Svelte component preview session. |
| `paramValues` | object | A shallow copy of `paramsCurrentValues`. It is always present, even when empty. |
| `acceptedHtml` | string | The accepted variant's `innerHTML`, or the empty string. |
| `acceptedSelector` | string | A tag-and-class selector for the first element child of the accepted variant, or the empty string. |
| `parentElement` | element or null | The wrapper's parent node at capture time. |
| `parentSelector` | string | A tag-and-class selector for the wrapper's parent, or the empty string. |
| `nextSibling` | node or null | The wrapper's next sibling at capture time. |
| `finalizing` | boolean | Starts as `false`. |

`acceptedHtml`, `acceptedSelector`, `parentElement`, `parentSelector`, and
`nextSibling` come from `snapshotAcceptedVariantDom(sessionId, variantId)`
(`live-browser.js:9589-9600`). The function finds
`[data-impeccable-variants="<sessionId>"]`, then its
`[data-impeccable-variant="<variantId>"]` child. It stores
`accepted.innerHTML`. The capture is synchronous, inside `handleAccept`,
before `setLiveState('SAVING')` and before `sendEvent`. The format is an HTML
string, not a DOM node. `parentElement` and `nextSibling` are live node
references. The two selector strings are the durable fallback.

`ensureAcceptedDomClean(pending, recoveryRevision)`
(`live-browser.js:9617-9643`) runs 1200 milliseconds after accept cleanup. It
returns at once when a newer interaction superseded the cleanup, or when
`acceptedDomAlreadyClean` passes. Otherwise it gets every runtime wrapper for
the session. When a framework owns the first wrapper, it waits another 2000
milliseconds, checks again, and reloads the page when the DOM is still not
clean. When there is no wrapper, it calls `restoreAcceptedDomFromSnapshot`.
When wrappers exist, it commits each one with `commitAcceptedVariantToDom`,
then checks again.

`restoreAcceptedDomFromSnapshot` (`live-browser.js:9653-9673`) rebuilds the
accepted markup from the string:

1. It returns when `acceptedDomAlreadyClean` passes, and reloads when
   `acceptedHtml` is empty.
2. It selects `parentElement` when that node is still connected, or
   `parentSelector` in the document.
3. It makes a `<template>`, assigns `template.innerHTML = pending.acceptedHtml`,
   and inserts the template content before `nextSibling` when that node is
   still a child of the same parent. Otherwise it appends the content.
4. It reloads the page when the DOM is still not clean.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser.js:9474-9522, 9589-9673`;
`tests/live-browser-source.test.mjs:427-500`;
`tests/live-e2e-accept-cleanup-regression.test.mjs:48-120`.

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

#### The carbonize wrapper

Accept leaves a carbonize block in the source until the agent removes it. The
block has a start marker, a scoped style, an optional parameter comment, an end
marker, and the accepted variant (`crates/live/src/live_accept.rs:697-770`).
For JavaScript XML (JSX) and TypeScript XML (TSX) files, the block also has an
outer element:

```jsx
<div data-impeccable-carbonize="<sessionId>" style={{ display: "contents" }}>
  {/* impeccable-carbonize-start <sessionId> */}
  <style data-impeccable-css="<sessionId>">{`...`}</style>
  {/* impeccable-param-values <sessionId>: {"lightness":0.4} */}
  {/* impeccable-carbonize-end <sessionId> */}
  <div data-impeccable-variant="<n>" style={{ display: 'contents' }}>
    ...accepted content...
  </div>
</div>
```

An HTML, Astro, or Vue file gets the same inner block without the outer
`<div data-impeccable-carbonize>`. Its markers use `<!-- -->`. The outer
attribute is therefore a JSX and TSX container, not a universal one. The
browser treats any element that matches `[data-impeccable-carbonize]` as a
runtime wrapper. For one session it also accepts
`[data-impeccable-carbonize="<sessionId>"]` (`live-browser.js:9645-9651`).

Two browser tests decide whether the accepted DOM is clean:

- `acceptedDomAlreadyClean(pending)` (`live-browser.js:9610-9615`) needs at
  least one element that matches `acceptedSelector`, and every match must be
  outside `[data-impeccable-variants]`, `[data-impeccable-variant]`, and
  `[data-impeccable-carbonize]`.
- `isUsableInjectionAnchor(el)` (`live-browser.js:5337-5343`) rejects a
  candidate inside `[data-impeccable-variants]` or
  `[data-impeccable-carbonize]`.

The source test `tests/live-browser-source.test.mjs:475-486` checks both
selectors and the clean test. The end-to-end test
`tests/live-e2e-accept-cleanup-regression.test.mjs:171-187` waits until every
match of the accepted selector is outside all three wrapper attributes. It also
checks that the source has no `data-impeccable-variants=`,
`impeccable-variants-start`, `impeccable-carbonize-start`, or
`data-impeccable-variant=` text
(`tests/live-e2e-accept-cleanup-regression.test.mjs:112-118, 223-227`).

Verified against: Impeccable `c4cd1924` (2026-11-12),
`crates/live/src/live_accept.rs:697-770, 794-880`;
`skill/scripts/live-browser.js:5337-5343, 9610-9651`;
`tests/live-browser-source.test.mjs:475-486`;
`tests/live-e2e-accept-cleanup-regression.test.mjs:112-118, 171-187, 223-227`;
`tests/oracle/golden/live-accept-jsx-variant-1.json`.

#### The framework-owned wrapper test

`hasFrameworkHmrOwnership(el)` is the predicate that classifies a wrapper or a
page as framework-owned (`live-browser-dom.js:67-85`). It walks from `el` up
through `parentElement`. For each node, it reads
`Object.getOwnPropertyNames(node)`. It returns true when any own property name
matches one of these tests:

- It starts with `__reactFiber$`, `__reactProps$`, or `__reactContainer$`.
- It is exactly `_reactRootContainer`, `__vueParentComponent`, `__vue_app__`,
  `__vnode`, or `__svelte_meta`.

The walk continues to the root, so a marker on any ancestor is enough. A
wrapper is framework-owned when it, or one of its ancestors, carries one of
these framework markers. A static page has none of them, so it is not
framework-owned. The source test records that every React, Vue, and Svelte
fixture returns true (`tests/live-browser-source.test.mjs:700-707`).

`watchForHandledRuntimeWrapper(sessionId, recoveryRevision)` watches for
12000 milliseconds. On each mutation of `document.body`, it looks for a node
that matches `[data-impeccable-variants="<sessionId>"]` or
`[data-impeccable-carbonize="<sessionId>"]` (`live-browser.js:10280-10307`).
It passes the found wrapper to `scheduleHandledRuntimeWrapperReload`.

A wrapper is "stale" in that watcher when it carries the watched session id
and `isSessionHandled(sessionId)` is true. `isSessionHandled` reads the
durable handled-session set (`live-browser.js:10039-10041`). The set holds the
ids of sessions that the user already accepted or discarded. A wrapper with a
different, newer session id is not stale.

A stale wrapper causes one page reload after 3000 milliseconds, but only when
the wrapper is still in the document at that time
(`live-browser.js:10261-10276`). The reload budget is two attempts. The driver
stamps the count in `sessionStorage` under
`impeccable-live-handled-wrapper-reload:<sessionId>`
(`live-browser.js:10241-10254`). So "stale" is not a time-only test. The id
must be in the handled set, and the wrapper must remain mounted after the
accept or discard.

Verified against: Impeccable `c4cd1924` (2026-11-12),
`skill/scripts/live-browser-dom.js:67-85`;
`skill/scripts/live-browser.js:10039-10041, 10241-10307`;
`tests/live-browser-source.test.mjs:534-553, 582-652, 700-707`.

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
