# Offscreen: the extension's snapshot scan session

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/60-offscreen.js`. Keep this notice in every derived
> file.

`60-offscreen.js` is the browser extension's offscreen document. It hosts the
WASM rule core, whose own CSP allows `'wasm-unsafe-eval'` even when the page's
does not, and runs the same scan the in-page bundle runs, but over a page
snapshot the content script captured (`15-snapshot.js`). No rule logic lives
here: only marshalling, the session protocol, and the visual-contrast IO
adapter whose every read is a question back to the content script.

## 1. What it does and where it runs

It runs in a Chrome extension offscreen document. It cannot see the page. The
content script captured the page once into a snapshot; this document loads
that snapshot into the core and runs `collect_browser_findings` and the
visual-contrast pass over snapshot ids. Every hit test, image load, and pixel
read is answered by the content script, which maps snapshot ids back to live
Elements through the capture it made.

## 2. The protocol and data shape

Messages are `chrome.runtime` messages with `target: 'impeccable-offscreen'`.
Each request is answered exactly once. `groups` are `[{ el, findings }]` with
snapshot ids.

```text
{ action: 'scan-start', session, snapshot, config }
    -> { ask: { hitTests: [[x, y]] } }           answer: { hits: [...] }
    -> { ask: { io: { kind: 'loadImage', src } } }
                                                 answer: { ref, w, h } | null
    -> { ask: { io: { kind: 'readPixel', ref, plan, px, py } } }
                                                 answer: { data } | { error } | { noContext }
    -> { stage: 'findings', groups, pageLevel, collapsed, serialized, stats }   answer: {}
    -> { stage: 'visual', groups, serialized, lazy }            answer: {}
    -> { done: true }
    -> { error: message }
    -> { superseded: true }   (a newer scan-start took the session over)
{ action: 'scan-continue', session, answer }    (the answer to the last ask/stage)
{ action: 'analyze-candidate', session, snapshot, candidate, groups, collapsed }
    -> asks as above, then { result, el, finding, serialized } (el 0 = no addition)
{ action: 'antipatterns' }         -> the registry slice for the overlay labels
{ action: 'ping' }                 -> { ok: true, ready }
```

A `scan-start` response is held open by the `sendResponse` callback and
answered in stages. Between stages the content script sends `scan-continue`
with `answer`, the answer to the previous ask or stage.

```mermaid
sequenceDiagram
    participant CS as content script
    participant OD as offscreen document
    participant C as WASM core
    CS->>OD: scan-start {session, snapshot, config}
    OD->>C: snapshot_load
    OD->>C: collect_browser_findings
    C-->>OD: needs (hit tests)
    OD-->>CS: {ask: hitTests}
    CS-->>OD: scan-continue {hits}
    OD->>C: snapshot_add_facts
    OD-->>CS: {stage: findings, groups, serialized}
    CS-->>OD: scan-continue {answer:{}}
    OD->>C: visual contrast pass (asks pixels)
    OD-->>CS: {stage: visual, groups, serialized}
    CS-->>OD: scan-continue {answer:{}}
    OD-->>CS: {done: true}
```

## 3. How it works internally

### The ask/answer coroutine

`sendResponse` is a one-shot callback. `ask` parks a pending request behind a
promise and releases the callback; the next `scan-continue` resolves it:

```js
// browser-bundle/60-offscreen.js:42-71
  // Coroutine over messages: `ask` answers the pending request with a
  // question and parks until the next 'scan-continue' brings the answer.
  function ask(session, payload) {
    return new Promise((resolve, reject) => {
      const respond = session.respond;
      session.respond = null;
      session.resume = { resolve, reject };
      if (!respond) {
        reject(new Error('session has no pending request'));
        return;
      }
      respond(payload);
    });
  }

  function finish(session, payload) {
    const respond = session.respond;
    session.respond = null;
    if (sessions.get(session.id) === session) sessions.delete(session.id);
    if (respond) respond(payload);
  }

  // The core holds one loaded snapshot at a time, so scans (which park at
  // asks) run one after another; a second tab's scan waits its turn.
  let chain = Promise.resolve();
  function serialized(fn) {
    const run = chain.then(fn, fn);
    chain = run.catch(() => {});
    return run;
  }
```

The core holds one loaded snapshot at a time, so `serialized` chains every
scan behind the previous one.

### The visual IO over the snapshot

```js
// browser-bundle/60-offscreen.js:76-106
  function createOffscreenVisualIO(wasm, session) {
    async function core(fn, ...args) {
      for (;;) {
        const out = wasm[fn](...args);
        if (!wasm.snapshot_has_needs()) return out;
        const needs = JSON.parse(wasm.snapshot_take_needs());
        const facts = await ask(session, { ask: { hitTests: needs.hitTests || [] } });
        wasm.snapshot_add_facts(JSON.stringify(facts || { hits: [] }));
      }
    }
    const media = (id) => JSON.parse(wasm.snapshot_media(id)) || {};
    return {
      core,
      coreSync() { throw new Error('the offscreen adapter is asynchronous'); },
      node: (handle) => handle,
      handle: (id) => id,
      parentOrBody: (id) => wasm.snapshot_parent_or_body(id),
      intrinsicImg(id) { const m = media(id); return [m.nw || m.vw || m.w || 0, m.nh || m.vh || m.h || 0]; },
      intrinsicRaster(id) { const m = media(id); return [m.w || m.vw || 0, m.h || m.vh || 0]; },
      imgSrc(id) { const m = media(id); return m.cur || m.src || ''; },
      loadImage: (src) => ask(session, { ask: { io: { kind: 'loadImage', src } } }),
      readPixel: (ref, plan, px, py) => ask(session, { ask: { io: { kind: 'readPixel', ref, plan, px, py } } }),
      querySelector: () => null,
      scroll() { const v = JSON.parse(wasm.snapshot_viewport()) || {}; return { x: v.scrollX || 0, y: v.scrollY || 0 }; },
      scrollTo() {},
      scrollIntoView: () => false,
      waitForPaint: () => Promise.resolve(),
    };
  }
```

This is the same `createVisualContrast` IO contract from `visual.md`. Here
`core` loops: after each core call it checks `snapshot_has_needs()`, asks the
content script for the hit tests, and feeds the facts back. Media facts
(intrinsic sizes, current source) come from `snapshot_media`. `loadImage` and
`readPixel` are direct asks. Scrolling is a no-op: the snapshot is frozen, and
the lazy pass re-captures instead.

### The scan stages

```js
// browser-bundle/60-offscreen.js:141-190
  async function runScan(session, msg) {
    const wasm = await coreReady();
    const n = wasm.snapshot_load(msg.snapshot);
    if (n === 0xFFFFFFFF) throw new Error('snapshot did not parse');
    const config = msg.config || {};
    const IO = createOffscreenVisualIO(wasm, session);
    const vc = createVisualContrast(IO);
    const t0 = performance.now();
    const collected = JSON.parse(await IO.core('collect_browser_findings', configJson(config)));
    const groups = collected.groups;
    const collapsed = Array.isArray(collected.collapsed) ? collected.collapsed : [];
    const stats = { elements: n, coreMs: performance.now() - t0, unknownStyleProps: JSON.parse(wasm.snapshot_unknown_style_props()) };
    await ask(session, {
      stage: 'findings',
      groups,
      pageLevel: collected.pageLevel,
      collapsed,
      serialized: serialize(wasm, groups),
      stats,
    });
    const options = config;
    if (config.skipScan !== true && __visualContrastMode(options, config) !== false) {
      const resolved = __visualContrastOptions(options, config);
      if (__visualContrastMode(options, config) === 'image-only') resolved.imageOnly = true;
      const analyses = await vc.analyzeVisualContrast(resolved);
      const added = [];
      for (const result of analyses) {
        const el = addVisualContrastResult(wasm, groups, result, collapsed);
        if (el) added.push(el);
      }
      const lazy = (resolved.visualContrastLazy === false || resolved.scrollOffscreen !== false)
        ? []
        : __lazyVisualContrastCandidates(analyses);
      await ask(session, {
        stage: 'visual',
        groups,
        added,
        analyses,
        serialized: serialize(wasm, groups),
        lazy,
        stats: { visualMs: performance.now() - t0 - stats.coreMs },
      });
    }
    wasm.snapshot_clear();
    finish(session, { done: true });
  }
```

`runScan` loads the snapshot, runs the deterministic collect, answers the
findings stage, then runs the visual-contrast pass and answers the visual
stage. A `skipScan` page answers both stages empty, mirroring
`skipScanActive()` in `scan.md`. `snapshot_load` returning `0xFFFFFFFF` means
the snapshot did not parse.

`runCandidate` (`60-offscreen.js:192-204`) is the single-candidate variant: it
loads the snapshot, runs `vc.analyzeVisualContrastCandidate`, adds the result
to the id-keyed groups with `addVisualContrastResult`
(`60-offscreen.js:128-139`), and answers with `{ result, el, groups,
serialized }`. Element id `0` means no addition.

### The listener and session supersession

```js
// browser-bundle/60-offscreen.js:217-264
  chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (!msg || msg.target !== TARGET) return false;
    if (msg.action === 'ping') {
      coreReady().then(() => sendResponse({ ok: true, ready: true }), (err) => sendResponse({ ok: false, error: err?.message || String(err) }));
      return true;
    }
    if (msg.action === 'antipatterns') {
      coreReady().then((wasm) => sendResponse({ antipatterns: JSON.parse(wasm.antipatterns_json()) }), (err) => sendResponse({ error: err?.message || String(err) }));
      return true;
    }
    if (msg.action === 'scan-cancel' || msg.action === 'scan-cancel-tab') {
      if (msg.action === 'scan-cancel') cancelSession(sessions.get(msg.session));
      else if (Number.isInteger(msg.tabId)) {
        for (const session of sessions.values()) {
          if (session.tabId === msg.tabId) cancelSession(session);
        }
      }
      sendResponse({ ok: true });
      return false;
    }
    if (msg.action === 'scan-start' || msg.action === 'analyze-candidate') {
      cancelSession(sessions.get(msg.session));
      const session = { id: msg.session, tabId: sender.tab?.id, respond: sendResponse, resume: null, superseded: false };
      sessions.set(msg.session, session);
      const run = msg.action === 'scan-start' ? runScan : runCandidate;
      serialized(() => {
        if (session.superseded) return;
        return run(session, msg);
      }).catch((err) => {
        if (err && err.message === 'superseded') return;
        finish(session, { error: err?.message || String(err) });
      });
      return true;
    }
    if (msg.action === 'scan-continue') {
      const session = sessions.get(msg.session);
      if (!session || !session.resume) {
        sendResponse({ error: 'no such session' });
        return false;
      }
      session.respond = sendResponse;
      const resume = session.resume;
      session.resume = null;
      resume.resolve(msg.answer);
      return true;
    }
    return false;
  });
```

Returning `true` from the listener keeps `sendResponse` open for the
asynchronous answer. A new `scan-start` with the same session id cancels the
old one, which rejects its parked promise with `superseded` and answers
`{ superseded: true }`. `scan-continue` resolves the parked promise with the
content script's `answer`.

```mermaid
flowchart TD
    A[scan-start session S] --> B{existing session S?}
    B -->|yes| C[cancelSession: reject superseded, answer superseded]
    C --> D[register new session]
    B -->|no| D
    D --> E[serialized runScan]
    E --> F{parked at ask?}
    F -->|yes| G[scan-continue resolves ask]
    G --> E
    F -->|no| H[stage findings]
    H --> I[stage visual]
    I --> J[done]
    K[scan-cancel / scan-cancel-tab] --> C
```

## 4. Reproduce it

The core is not reproduced here. The protocol is: a parked callback that is
answered exactly once, re-armed by the next continue message.

1. Hold one `session` per id: `{ id, tabId, respond, resume }`.
2. On `scan-start`, load the snapshot into the core and begin the scan.
3. Whenever the core needs a fact it cannot read, answer the open callback
   with an `ask` payload and park a promise.
4. On `scan-continue`, re-arm `respond` with the new callback and resolve the
   parked promise with `answer`.
5. Answer the findings stage, run the visual pass, answer the visual stage,
   then answer `done`.

A minimal ask/answer coroutine without the extension:

```js
// Reproduce the parked-callback coroutine.
const sessions = new Map();
function makeSession(id, respond) {
  const s = { id, respond, resume: null };
  sessions.set(id, s);
  return s;
}
function ask(session, payload) {
  return new Promise((resolve, reject) => {
    if (!session.respond) return reject(new Error('no pending request'));
    const respond = session.respond;
    session.respond = null;
    session.resume = { resolve, reject };
    respond(payload);
  });
}
function continueSession(id, respond, answer) {
  const s = sessions.get(id);
  if (!s || !s.resume) return false;
  s.respond = respond;
  const { resolve } = s.resume;
  s.resume = null;
  resolve(answer);
  return true;
}
// sendResponse stand-in:
const sendResponse = (payload) => console.log('answer:', payload);
const s = makeSession('s1', sendResponse);
ask(s, { ask: { hitTests: [[10, 10]] } }).then((facts) => console.log('facts', facts));
continueSession('s1', sendResponse, { hits: [['div']] });
```

## 5. Limits

- It needs the extension context: `chrome.runtime.onMessage` does not exist in
  a page.
- It is asynchronous only. The adapter's `coreSync` throws.
- It cannot scroll. `scrollIntoView` returns false and the lazy pass
  re-captures instead.
- One snapshot is loaded at a time; concurrent scans queue behind the
  `serialized` chain.
- It needs a snapshot from the content script. It cannot read the page on its
  own.

## 6. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/60-offscreen.js`.
