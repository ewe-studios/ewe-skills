# Scan: the in-page scan Application Programming Interface (API) and the WASM bridge

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/50-scan.js`, with shared helpers from
> `browser-bundle/30-scan-common.js`. Keep this notice in every derived file.

`50-scan.js` is the in-page scan and detect API. It bridges the page to the
WASM rule core, appends the visual-contrast findings, renders them through the
overlay, and, in extension mode, answers the content script over window
messages. Every rule decision is a call into `__impeccable.*`; the DOM reads
go through `10-probe.js`; the overlay is `40-overlay.js`; the sampling is
`35-visual.js`.

## 1. What it does and where it runs

It runs in the page's own world, as part of the in-page bundle. It has two
operating shapes, chosen by the `data-impeccable-extension` attribute on the
script tag or `document.documentElement`:

- Standalone: a script tag on a page. It auto-scans and prints a summary.
- Extension mode: the extension's content script loads it. It listens for
  `impeccable-command` window messages and posts results back; it does not
  auto-scan.

If the WASM core could not start, which in practice means a
Content-Security-Policy (CSP) whose `script-src` lacks `'wasm-unsafe-eval'`,
the same API surface is installed but every call throws one clear error.

## 2. The public API and data shape

Installed on `window`:

| Name | Returns |
|---|---|
| `impeccableDetect(options)` | Serialized findings, or the raw group list when `options.serialize === false`. |
| `impeccableDetectAsync(options)` | A promise of the same, with the visual-contrast pass. |
| `impeccableScan(options)` | The raw group list; renders the overlay. |
| `impeccableScanAsync(options)` | A promise of the same. |
| `impeccableMeasureHiddenText()` | The raw hidden-text measurement. |
| `impeccableCollectVisualContrastCandidates(options)` | The candidate list. |
| `impeccableAnalyzeVisualContrast(options)` | A promise of the analyses. |
| `impeccableGetLastVisualContrastAnalyses()` | The last analyses array. |
| `impeccableSnapshotCapture(options)` | The snapshot capture. |
| `impeccableDetectFromSnapshot(options)` | Deterministic findings over a snapshot. |

A finding group is `{ el, findings }`. `findings` is the array of finding
objects the core serializes; each carries `type` or `id`, `detail` or
`snippet`, and a severity. The serialized form runs through
`serialize_findings` and is the wire shape the extension panel reads.

The window-message contract in extension mode:

```text
in:  { source: 'impeccable-command', action: 'scan', config }
     { source: 'impeccable-command', action: 'toggle-overlays' }
     { source: 'impeccable-command', action: 'remove' }
     { source: 'impeccable-command', action: 'highlight', selector }
     { source: 'impeccable-command', action: 'unhighlight' }
out: { source: 'impeccable-ready' }
     { source: 'impeccable-results', findings, count, scanId }
     { source: 'impeccable-error', message }
     { source: 'impeccable-overlays-toggled', visible }
```

## 3. How it works internally

### The config and the group map

```js
// browser-bundle/50-scan.js:66-90
  function collectConfigJson() {
    const config = window.__IMPECCABLE_CONFIG__ || {};
    return JSON.stringify({
      extensionMode: EXTENSION_MODE,
      disabledRules: Array.isArray(config.disabledRules) ? config.disabledRules : [],
      disabledValues: Array.isArray(config.disabledValues) ? config.disabledValues : [],
      designSystem: config.designSystem == null ? null : config.designSystem,
      lineLengthMax: config.lineLengthMax == null ? null : config.lineLengthMax,
      skipScan: config.skipScan === true,
    });
  }

  function skipScanActive() {
    return EXTENSION_MODE && window.__IMPECCABLE_CONFIG__?.skipScan === true;
  }
```

`skipScan` waives a page wholesale. The live overlay resolves the project
`ignoreFiles` globs per page and forwards the verdict; the core repeats the
guard so the snapshot route answers empty too.

The core returns element handles. This side keeps a `Map<Element, findings[]>`
so the visual pass can join the same groups, and serializes through the core
so selectors, labels, and severities come from one place:

```js
// browser-bundle/50-scan.js:92-138
  function serializeFindings(allFindings) {
    const groups = allFindings.map(({ el, findings }) => ({ el: __intern(el), findings }));
    return JSON.parse(__impeccable.serialize_findings(JSON.stringify(groups)));
  }

  function collectBrowserFindings() {
    if (skipScanActive()) {
      return { groupMap: new Map(), allFindings: [], pageLevelFindings: [] };
    }
    __resetRegistry();
    const collected = JSON.parse(__impeccable.collect_browser_findings(collectConfigJson()));
    const groupMap = new Map();
    for (const g of collected.groups) {
      // Handle 0 is the JS `document.body` null key (a bare document).
      groupMap.set(__el(g.el), g.findings);
    }
    groupMap.collapsed = new Set((collected.collapsed || []).map(__el).filter(Boolean));
    return {
      groupMap,
      allFindings: browserFindingsFromMap(groupMap),
      pageLevelFindings: collected.pageLevel,
    };
  }
```

`__resetRegistry()` drops every probe handle, so a handle is only valid until
the next await. That is why the in-page visual IO keeps Elements, never
handles, across awaits.

### Joining visual-contrast findings

The visual pass walks the DOM on its own and adds its findings to the same
groups:

```js
// browser-bundle/50-scan.js:172-186
  function addVisualContrastResult(groupMap, result, options = {}) {
    const elId = __impeccable.visual_contrast_result_el(JSON.stringify(result));
    const el = __el(elId);
    if (!el) return false;
    if (groupMap.collapsed && groupMap.collapsed.has(el)) return false;
    const existing = groupMap.get(el) || [];
    const finding = JSON.parse(__impeccable.visual_contrast_result_finding(elId, JSON.stringify(existing), JSON.stringify(result)));
    if (!finding) return false;
    if (groupMap.has(el)) groupMap.get(el).push(finding);
    else groupMap.set(el, [finding]);
    if (options.decorate && el !== document.body && el !== document.documentElement) {
      ui.highlight(el, groupMap.get(el) || []);
    }
    return true;
  }
```

The two decisions, which element a result names and which finding it becomes,
are the core's. This function only keeps the map and decorates.

### The lazy pass

An analysis that is unresolved only because the text was outside the viewport
is addressable. `scheduleLazyVisualContrast` (`50-scan.js:222-276`) watches
those selectors with an IntersectionObserver at threshold `0.5`. When one
enters the viewport it waits for a paint, re-analyzes the candidate, and posts
the new results. The candidates are chosen by
`__lazyVisualContrastCandidates` in `30-scan-common.js`, which keeps only
`status === 'unresolved'`, `reason === 'text outside viewport'`, with a
selector.

```mermaid
flowchart TD
    A[analyzeVisualContrast returns analyses] --> B[lazy candidates filter]
    B --> C{IntersectionObserver exists?}
    C -->|no| D[do nothing]
    C -->|yes| E[observe each selector at threshold 0.5]
    E --> F{entry isIntersecting?}
    F -->|no| E
    F -->|yes| G[waitForVisualPaint]
    G --> H[analyzeVisualContrastCandidate]
    H --> I{generation still current?}
    I -->|no| J[drop result]
    I -->|yes| K[addVisualContrastResult decorate true]
    K --> L[postSerializedFindings]
```

### The scan and detect entry points

```js
// browser-bundle/50-scan.js:348-391
  const scan = function(options = {}) {
    clearOverlays();
    const generation = scanGeneration;
    const collected = collectBrowserFindings();
    const allFindings = renderBrowserFindings(collected, options);
    if (!skipScanActive() && shouldRunVisualContrast(options)) {
      addVisualContrastFindings(collected.groupMap, options, { decorate: true, generation })
        .then(() => {
          if (generation === scanGeneration) postSerializedFindings(collected.groupMap, options);
        })
        .catch(err => {
          reportVisualContrastError(err);
        });
    }
    return allFindings;
  };

  const scanAsync = async function(options = {}) {
    clearOverlays();
    const generation = scanGeneration;
    if (shouldRunVisualContrast(options)) {
      const collected = await collectBrowserFindingsAsync(options, { generation, scheduleLazy: true });
      if (generation !== scanGeneration) return [];
      return renderBrowserFindings(collected, options);
    }
    lastVisualContrastAnalyses = [];
    return renderBrowserFindings(collectBrowserFindings(), options);
  };

  const detect = function(options = {}) {
    lastVisualContrastAnalyses = [];
    const { allFindings } = collectBrowserFindings();
    return options.serialize === false ? allFindings : serializeFindings(allFindings);
  };

  const detectAsync = async function(options = {}) {
    if (shouldRunVisualContrast(options)) {
      const { allFindings } = await collectBrowserFindingsAsync(options);
      return options.serialize === false ? allFindings : serializeFindings(allFindings);
    }
    lastVisualContrastAnalyses = [];
    const { allFindings } = collectBrowserFindings();
    return options.serialize === false ? allFindings : serializeFindings(allFindings);
  };
```

`scan` renders first, then samples in the background. `scanAsync` samples
first, then renders once. `scanGeneration` fences stale async work: a newer
scan invalidates an older one's visual pass and lazy results.

```mermaid
sequenceDiagram
    participant P as page script
    participant S as 50-scan.js
    participant C as WASM core
    participant V as 35-visual.js
    participant O as 40-overlay.js
    P->>S: impeccableScan(options)
    S->>C: collect_browser_findings(config)
    C-->>S: groups + pageLevel + collapsed
    S->>O: highlight each group, show banner
    S->>V: analyzeVisualContrast (async)
    V-->>S: analyses
    S->>C: visual_contrast_result_finding per result
    S->>O: highlight new groups
    S-->>P: allFindings
```

### The extension-mode message loop

```js
// browser-bundle/50-scan.js:393-420
  if (EXTENSION_MODE) {
    window.addEventListener('message', (e) => {
      if (e.source !== window || !e.data || e.data.source !== 'impeccable-command') return;
      if (e.data.action === 'scan') {
        if (e.data.config) window.__IMPECCABLE_CONFIG__ = e.data.config;
        try {
          scan(e.data.config || {});
        } catch (err) {
          postExtensionError(err);
        }
      }
      if (e.data.action === 'toggle-overlays') {
        const visible = ui.toggleOverlays();
        window.postMessage({ source: 'impeccable-overlays-toggled', visible }, '*');
      }
      if (e.data.action === 'remove') {
        clearOverlays();
        ui.remove();
      }
      if (e.data.action === 'highlight') {
        ui.highlightSelector(e.data.selector);
      }
      if (e.data.action === 'unhighlight') {
        ui.unspotlight();
      }
    });
    window.postMessage({ source: 'impeccable-ready' }, '*');
  }
```

`postSerializedFindings` (`50-scan.js:189-198`) is the results post, carrying
`source: 'impeccable-results'`, `findings`, `count`, and the `scanId` echo from
`__scanResultMeta`. Errors post as `source: 'impeccable-error'`.

In standalone mode (`50-scan.js:421-436`), unless
`window.__IMPECCABLE_CONFIG__.autoScan === false`, it waits for
`DOMContentLoaded` plus 100 milliseconds and runs `scan()`, then prints a
console summary.

### The snapshot route

`window.impeccableDetectFromSnapshot` (`50-scan.js:456-477`) exposes the
snapshot route on the same page for comparison. It captures via
`__impeccableSnapshot.capture`, runs `collect_findings_from_snapshot`, answers
the core's hit-test needs from the live page with `snapshot_add_facts`, and
serializes. It is deterministic only; the visual pass over a snapshot is the
extension's offscreen document. See `snapshot.md` and `offscreen.md`.

## 4. Reproduce it

The rule decisions live in the WASM core. The bridge and message loop are
reproducible against a stand-in core that returns plain finding groups.

1. Keep a `Map` from element to findings; intern elements as integer handles.
2. Ask the core for `{ groups, pageLevel, collapsed }` and rebuild the map.
3. Serialize by interning each element and asking the core to serialize.
4. Run the visual pass separately and merge its findings into the same map.
5. In extension mode, answer `impeccable-command` messages and post
   `impeccable-results`.

A minimal in-page scan API:

```js
// Reproduce the scan bridge with a fake core.
window.impeccableScan = function scan(options = {}) {
  const fakeCore = {
    collect_browser_findings: () => JSON.stringify({
      groups: [{ el: 0, findings: [{ type: 'text-density', detail: 'line too long' }] }],
      pageLevel: [], collapsed: [],
    }),
    serialize_findings: (json) => json,
  };
  const els = [document.body];
  const collected = JSON.parse(fakeCore.collect_browser_findings());
  const groupMap = new Map();
  for (const g of collected.groups) groupMap.set(els[g.el], g.findings);
  const allFindings = [...groupMap.entries()].map(([el, findings]) => ({ el, findings }));
  for (const { el, findings } of allFindings) {
    const outline = document.createElement('div');
    outline.textContent = findings.map((f) => f.type).join(', ');
    outline.style.cssText = 'position:absolute;outline:1px solid gold;font-size:10px;';
    el.appendChild(outline);
  }
  return allFindings;
};
```

## 5. Limits

- It needs the WASM core. Without it, every API throws the CSP error.
- It needs a live page. Handles index live Elements in the probe registry.
- The synchronous `scan` and `detect` do not include visual contrast; the
  sampled pass is asynchronous.
- In extension mode it never auto-scans; it waits for a command.
- A cross-origin frame is not reached. The probe reads the top document only.

## 6. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/50-scan.js`, `browser-bundle/30-scan-common.js`.
