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
The driver runs entirely in the page. It talks to the live server over three
channels:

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
  done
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
// skill/scripts/live-browser.js:7817-7887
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
```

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

The document listens in capture so page handlers see the chrome first, and
`defangOutsideHandlers` stops page events from bubbling into parked chrome
(`live-browser-dom.js:272-290`). A modal `<dialog>` is handled by
`watchModalDialogs` (`live-browser-dom.js:123-190`): the chrome parks inside a
popover inside the topmost open dialog, because nodes outside a modal are
inert and no z-index reaches them.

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
  // Wrapper: <div data-impeccable-variants="s1" data-impeccable-variant-count="N">
  const styleId = 'impeccable-variant-state';
  let styleEl = document.getElementById(styleId);
  if (!styleEl) {
    styleEl = document.createElement('style');
    styleEl.id = styleId;
    document.head.appendChild(styleEl);
  }
  const sel = (num) => '[data-impeccable-variants="s1"] > ' +
    (num == null ? '[data-impeccable-variant]' : '[data-impeccable-variant="' + num + '"]');
  styleEl.textContent =
    sel(null) + ':not([data-impeccable-variant="' + visible + '"]) { display: none !important; }\n' +
    sel(visible) + ' { display: block !important; }';
  return {
    show(n) {
      if (n < 1 || n > variants.length) return;
      styleEl.textContent =
        sel(null) + ':not([data-impeccable-variant="' + n + '"]) { display: none !important; }\n' +
        sel(n) + ' { display: block !important; }';
      visible = n;
    },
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
