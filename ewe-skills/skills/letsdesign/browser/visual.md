# Visual contrast: the sampled pass and its Input/Output (IO) adapter

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/35-visual.js` and `browser-bundle/30-scan-common.js`.
> Keep this notice in every derived file.

`35-visual.js` is the visual-contrast sampler. It decides whether text has
enough contrast against the surface painted behind it by reading real pixels
off the page. Every decision is a call into the WebAssembly (WASM) rule core
(`crates/core/src/browser/visual.rs`). This file holds only the orchestration
and the Input/Output (IO): image loading, canvas pixel reads, scrolling, and
paint waits.

## 1. What it does and where it runs

The same orchestration runs in two places, so the IO is an adapter:

- In the page, driven by `50-scan.js`. Nodes are live Document Object Model
  (DOM) Elements. The core is called synchronously. Images and canvases are
  right here.
- In the browser extension's offscreen document, driven by `60-offscreen.js`.
  Nodes are snapshot ids. The core runs over the snapshot. Its hit-test needs
  are answered by the extension's content script between calls.

`30-scan-common.js` holds the small shared pieces: which visual-contrast mode
a scan runs in, the options it resolves to, which analyses the lazy pass
retries, and the scanId echo.

```mermaid
flowchart TD
    A[analyzeVisualContrast options] --> B[collectVisualContrastCandidates]
    B --> C[vc_prepare_analysis per candidate]
    C --> D{early result?}
    D -->|yes| E[return early]
    D -->|no| F[sampleVisualBackgroundAtPoint per point]
    F --> G[vc_stack_nodes walk]
    G --> H{node kind}
    H -->|img| I[sampleImageElement]
    H -->|raster| J[sampleDrawablePixel]
    H -->|unreadable| K[vc_unreadable_stack_sample]
    H -->|css| L[sampleCssBackground]
    I --> M[vc_composite_stack or unresolved]
    J --> M
    K --> M
    L --> M
    M --> N[vc_finish_analysis]
```

## 2. The public API and data shape

```text
createVisualContrast(IO) -> {
  collectVisualContrastCandidates(options),
  analyzeVisualContrastCandidate(candidate),
  analyzeVisualContrast(options),
  waitForVisualPaint(),
}
```

The IO contract. `N` is the adapter's node representation, an Element in the
page and a snapshot id offscreen:

```text
core(fn, ...args)           -> Promise<result>   WASM export by name
coreSync(fn, ...args)       -> result             sync candidate collector only
node(handle) / handle(N)    handle <-> N
parentOrBody(N)             -> N                  node.parentElement || document.body
intrinsicImg(N)             -> [w, h]             naturalWidth || videoWidth || width
intrinsicRaster(N)          -> [w, h]             width || videoWidth
imgSrc(N)                   -> currentSrc || src || ''
loadImage(src)              -> Promise<{ref,w,h} | null>
readPixel(ref, plan, px, py)-> Promise<{data} | {error} | {noContext}>
querySelector(selector)     -> N | null           scroll retry only
scroll()                    -> {x, y}
scrollTo(x, y), scrollIntoView(N), waitForPaint() -> Promise
```

The core calls are named `vc_*` and travel as JavaScript Object Notation
(JSON) strings both ways. A candidate is the object
`collect_visual_contrast_candidates` returns. A result is the object
`vc_finish_analysis` returns, with a `status` of `sampled` or `unresolved`,
a `reason` when unresolved, and a `selector`.

## 3. How it works internally

### The three modes

```js
// browser-bundle/30-scan-common.js:17-26
function __visualContrastMode(options = {}, config = {}) {
  const explicit = typeof options.visualContrast === 'boolean'
    ? options.visualContrast
    : typeof config?.visualContrast === 'boolean'
      ? config.visualContrast
      : null;
  if (explicit === true) return 'full';
  if (explicit === false) return false;
  return 'image-only';
}
```

Explicit `true` runs the full sampled pass. Explicit `false` disables it,
which is the deterministic-only mode the test suites use. Unset, the default
overlay run, is `image-only`: it samples only image-backed text, the one class
the analytic walk deliberately skips because a `url()` layer's pixels are
unknowable without looking. The scan options resolve through
`__visualContrastOptions` (`30-scan-common.js:28-48`), which picks
`maxCandidates` and `scrollOffscreen` from the call, then the page or
extension config.

### The raw core twin and the async collector

Two names must be reproduced exactly.

`coreRaw` is the raw twin of `core`. Both call the IO adapter's
`core(fn, ...args)`. The difference is what happens to the result. `core`
awaits it and parses it as JavaScript Object Notation (JSON). `coreRaw`
returns the raw string without a parse:

```js
// browser-bundle/35-visual.js:37-41
const core = async (fn, ...args) => __p(await IO.core(fn, ...args));
const coreRaw = (fn, ...args) => IO.core(fn, ...args);
```

`coreRaw` exists for the one export that returns a plain string.
`vc_raster_error_reason` returns an error reason string, and a `JSON.parse` of
it would corrupt it. So `core` is for WebAssembly (WASM) exports whose return
is JSON text, and `coreRaw` is for WASM exports whose return is a plain
string.

`collectVisualContrastCandidatesAsync(options)` is the async candidate
collector. It calls the WASM export `collect_visual_contrast_candidates`
through `core`, passing a JSON string that carries two option fields,
`maxCandidates` and `imageOnly`. Its sync twin uses `IO.coreSync` and returns
the parsed result directly:

```js
// browser-bundle/35-visual.js:43-55
function collectVisualContrastCandidates(options = {}) {
  return __p(IO.coreSync('collect_visual_contrast_candidates', __j({
    maxCandidates: options.maxCandidates,
    imageOnly: options.imageOnly,
  })));
}

async function collectVisualContrastCandidatesAsync(options = {}) {
  return core('collect_visual_contrast_candidates', __j({
    maxCandidates: options.maxCandidates,
    imageOnly: options.imageOnly,
  }));
}
```

The async collector is a private helper. `createVisualContrast` returns only
four functions, and the async collector is not one of them; the returned
object exposes the sync `collectVisualContrastCandidates`. The async collector
is called once, inside `analyzeVisualContrast`, the exported entry point that
runs the whole pass. `imageOnly` is enforced inside the collector, before the
candidate cap.

### The pixel read chain

The core produces a raster plan and a pixel address; the IO performs the read
and hands the four channels back to the core to finish the sample:

```js
// browser-bundle/35-visual.js:59-70
  async function sampleDrawablePixel(ref, intrinsic, sourcePoint) {
    const plan = await core('vc_raster_plan', intrinsic[0], intrinsic[1]);
    const px = await core('vc_raster_pixel', __j(plan), sourcePoint.x, sourcePoint.y);
    const read = await IO.readPixel(ref, plan, px.x, px.y);
    if (read.noContext) return core('vc_raster_no_context_sample');
    if (read.error !== undefined) {
      const reason = await coreRaw('vc_raster_error_reason', read.error || '');
      return core('vc_raster_failure_sample', reason);
    }
    const d = read.data;
    return core('vc_pixel_sample', d[0], d[1], d[2], d[3]);
  }
```

A Cascading Style Sheets (CSS) background that is a `url()` layer is handled
separately: load the image, map the sample point onto the painted image, read
a pixel, then finish through `vc_css_url_finish`. An image that covers neither
its box nor the text is not the surface (`sampleCssBackground`,
`35-visual.js:72-82`).

### The stack walk

One text point may sit above several translucent surfaces. The walk descends
the paint stack, collecting translucent samples until it hits an opaque
ground:

```js
// browser-bundle/35-visual.js:106-146
  async function sampleVisualBackgroundAtPoint(el, point, textColor, depth = 0) {
    const walk = await core('vc_stack_nodes', IO.handle(el), point.x, point.y, depth);
    if (walk.unresolved) return walk.unresolved;
    const nodes = walk.nodes.map(n => ({ node: IO.node(n.el), kind: n.kind }));
    const unresolved = [];
    // Translucent surfaces the walk passed through, topmost first. The walk
    // keeps descending the same stack for the opaque ground under them: a
    // surface's own parent sits below siblings that paint over it, so
    // restarting the walk there would skip whatever those paint.
    const pending = [];

    for (const { node, kind } of nodes) {
      let sample;
      if (kind === 'img') {
        sample = await core('vc_media_sample', IO.handle(node), IO.handle(el), __j(await sampleImageElement(node, point)));
      } else if (kind === 'raster') {
        const intrinsic = IO.intrinsicRaster(node);
        const sourcePoint = await core('vc_raster_source_point', IO.handle(node), intrinsic[0], intrinsic[1], point.x, point.y);
        if (!sourcePoint) continue;
        const raster = await core('vc_raster_finish', IO.handle(node), __j(await sampleDrawablePixel(node, intrinsic, sourcePoint)));
        sample = await core('vc_media_sample', IO.handle(node), IO.handle(el), __j(raster));
      } else if (kind === 'unreadable') {
        sample = await core('vc_unreadable_stack_sample', IO.handle(node));
      } else {
        sample = await sampleCssBackground(node, el, point, textColor);
      }
      if (sample.status === 'sampled') {
        if (await IO.core('vc_sample_is_opaque', __j(sample))) {
          return core('vc_composite_stack', __j(pending), __j(sample));
        }
        pending.push(sample);
        continue;
      }
      unresolved.push(sample.reason);
      if (sample.stop === true) break;
    }

    return core('vc_unresolved_from_reasons', __j(unresolved));
  }
```

`vc_stack_nodes` does the hit test. In the page it runs against the live
`document`; offscreen it runs against the loaded snapshot and asks the content
script for each hit test through `snapshot_has_needs` / `snapshot_take_needs`
/ `snapshot_add_facts`.

### The analysis loop and the paint wait

```js
// browser-bundle/35-visual.js:148-192
  async function analyzeVisualContrastCandidate(candidate) {
    const prepared = await core('vc_prepare_analysis', __j(candidate));
    if (prepared.early) return prepared.early;
    const el = IO.node(prepared.el);
    const samples = [];
    for (const point of prepared.points) {
      samples.push(await sampleVisualBackgroundAtPoint(el, point, prepared.textColor));
    }
    return core('vc_finish_analysis', __j(candidate), __j(prepared.textColor), __j(samples), prepared.points.length);
  }

  function waitForVisualPaint() {
    return IO.waitForPaint();
  }

  async function analyzeVisualContrast(options = {}) {
    const candidates = await collectVisualContrastCandidatesAsync(options);
    const results = [];
    const shouldScrollOffscreen = options.scrollOffscreen === true;
    const restoreScroll = IO.scroll();
    for (const candidate of candidates) {
      if (shouldScrollOffscreen) {
        const now = IO.scroll();
        if (now.x !== restoreScroll.x || now.y !== restoreScroll.y) {
          IO.scrollTo(restoreScroll.x, restoreScroll.y);
          await waitForVisualPaint();
        }
      }
      let result = await analyzeVisualContrastCandidate(candidate);
      if (shouldScrollOffscreen && await IO.core('vc_needs_scroll_retry', __j(result))) {
        const el = IO.querySelector(candidate.selector);
        if (el && IO.scrollIntoView(el)) {
          await waitForVisualPaint();
          result = await analyzeVisualContrastCandidate(candidate);
        }
      }
      results.push(result);
    }
    if (shouldScrollOffscreen) {
      const now = IO.scroll();
      if (now.x !== restoreScroll.x || now.y !== restoreScroll.y) IO.scrollTo(restoreScroll.x, restoreScroll.y);
    }
    return results;
  }
```

A paint wait is two animation frames:

```js
// browser-bundle/35-visual.js:227-229
    waitForPaint: () => new Promise(resolve => {
      requestAnimationFrame(() => requestAnimationFrame(resolve));
    }),
```

The in-page adapter (`createInPageVisualIO`, `35-visual.js:200-231`) binds the
WASM namespace to `wasm[fn](...args)`, converts handles to Elements through
`__intern` / `__el` from `10-probe.js`, and reads pixels through a shared
drawable helper. It is synchronous where the core allows it. The offscreen
adapter (`60-offscreen.js`) is asynchronous and is described in `offscreen.md`.

```mermaid
sequenceDiagram
    participant S as scan driver
    participant V as createVisualContrast
    participant C as WASM core
    participant I as IO adapter
    S->>V: analyzeVisualContrast(options)
    V->>C: collect_visual_contrast_candidates
    C-->>V: candidates
    loop each candidate
        V->>C: vc_prepare_analysis
        C-->>V: prepared points
        loop each point
            V->>C: vc_stack_nodes
            C-->>V: node walk
            V->>I: loadImage / readPixel
            I-->>V: image ref / pixel data
            V->>C: vc_composite_stack or unresolved
        end
        V->>C: vc_finish_analysis
        C-->>V: result
    end
    V-->>S: results[]
```

## 4. Reproduce it

The decisions live in the WASM core, which is not reproduced here. The
orchestration is reproducible: sample the painted color behind a text point
and finish the sample in a host callback.

1. Collect candidate elements and, for each, the sample points the core names.
2. For each point, walk the paint stack from the topmost hit down.
3. For an image node, load the source image, map the point to the painted
   image, and read one pixel from a canvas.
4. For a raster node, draw the drawable to a canvas and read one pixel.
5. Composite translucent samples until an opaque sample ends the walk.
6. Wait two animation frames after any scroll before re-reading.

A minimal single-point sampler:

```js
// Reproduce one image pixel read without the Impeccable bundle.
async function sampleImagePixel(imgEl, point) {
  const draw = async (src, w, h) => {
    const canvas = document.createElement('canvas');
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(src, 0, 0, w, h);
    const d = ctx.getImageData(point.x, point.y, 1, 1).data;
    return [d[0], d[1], d[2], d[3]];
  };
  // Try the live element first.
  const nw = imgEl.naturalWidth || imgEl.videoWidth || imgEl.width || 0;
  const nh = imgEl.naturalHeight || imgEl.videoHeight || imgEl.height || 0;
  try {
    const d = await draw(imgEl, nw, nh);
    return { status: 'sampled', rgba: d };
  } catch {
    // Cross-origin without CORS: load a fresh image and retry.
    const src = imgEl.currentSrc || imgEl.src || '';
    if (!src) return { status: 'unresolved', reason: 'no source' };
    const loaded = await new Promise((res, rej) => {
      const im = new Image();
      im.crossOrigin = 'anonymous';
      im.onload = () => res(im); im.onerror = () => rej(new Error('no image'));
      im.src = src;
    });
    const d = await draw(loaded, loaded.naturalWidth, loaded.naturalHeight);
    return { status: 'sampled', rgba: d };
  }
}
```

## 5. Limits

- It needs a live page. Pixel reads, `getComputedStyle`, and
  `requestAnimationFrame` do not exist on an HTML file alone.
- A cross-origin image without Cross-Origin Resource Sharing (CORS) headers
  cannot be read from a canvas. The sampler reports unresolved instead of
  guessing.
- A vector artwork surface the walk cannot rasterize is `unreadable`.
- The offscreen adapter is asynchronous only. It throws on `coreSync` and
  never scrolls; scrolling from a snapshot is not meaningful.
- Every threshold, blend, sample point, and reason string is decided by the
  WASM core, not this file.

## 6. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/35-visual.js`, `browser-bundle/30-scan-common.js`.
