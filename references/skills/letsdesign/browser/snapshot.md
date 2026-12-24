# Snapshot: the page snapshot producer

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/15-snapshot.js`,
> `crates/core/src/browser/snapshot.rs`,
> `crates/foundation/src/browser/snapshot.rs`. Keep this notice in every
> derived file.

`15-snapshot.js` is the page snapshot producer and the live-page input and
output (IO) the rules cannot do from a snapshot. It is pure measurement. The
probe in `10-probe.js` reads facts on demand; this file reads the same facts
once and serializes them, so the WebAssembly (WASM) rule core can run where
the page's Content Security Policy (CSP) keeps WebAssembly out, such as the
extension's offscreen document.

For the field contract from the runner's side, see
`../tools/inbrowser_extraction.md`. This file stands alone on the behavior.

## 1. Where it runs

The file runs in the page's own world. Two routes inject it:

- The URL engine embeds this file with `05-natives.js` and injects the
  producer, with no WASM in the page.
- The bundle library concatenates this file with the others and the WASM
  core. The core then runs in the page.

The producer is exposed as `window.__impeccableSnapshot`. The injection is
idempotent: if `window.__impeccableSnapshot` already exists, the runner keeps
it.

## 2. The public Application Programming Interface (API)

```js
// browser-bundle/15-snapshot.js:10-17, corrected against the implementations
// at 981-1027. The header names the second argument by its field, but the
// implementation reads the whole capture object.
// Exposed as `__impeccableSnapshot`:
//   capture(options)        -> Capture | { error }
//   answer(needs, capture)  -> facts for the core (`hitTests` -> `hits`)
//   idOf(el, capture)       -> the element's snapshot id (0 when absent)
//   visualIO(capture)       -> the IO half of the visual-contrast pass
//                              (image loads, canvas pixel reads) over live
//                              Elements, keyed by snapshot id
//   STYLE_PROPS / PSEUDO_PROPS / STATE_PSEUDOS (the capture contract)
```

The shared argument is the whole capture object. It is the exact value that
`capture(options)` returns:

```text
Capture = {
  json: string,
  elements: (Element | null)[],
  ids: WeakMap<Element, number>,
  stats: { elements: number, bytes: number, ms: number },
}
```

`answer(needs, capture)` and `idOf(el, capture)` take this object as their
second argument. `visualIO(capture)` takes it as its only argument. `idOf`
reads `capture.ids.get(el)`. `answer` passes the same object to `this.idOf`.
`visualIO` reads `capture.elements[ref]`, where `ref` is a snapshot id. The
`elements` array holds `null` at index 0. The first element has id 1, so
`elements[id]` is the element for that id. Do not pass `capture.elements`
alone. An array has no `ids` property, so `idOf` and `answer` throw a
`TypeError`. It also has no `elements` property, so `visualIO` throws when it
resolves a ref that is not `{ url }`.

The first argument of `answer` is `needs`: `{ hitTests: [[x, y], ...] }`.
`answer` reads `needs.hitTests`. Each pair is one point in viewport
coordinates.

The `capture(options)` call returns one of:

```text
{ json: string, elements: (Element | null)[], ids: WeakMap<Element, number>, stats: { elements, bytes, ms } }
{ error: string }
```

The `elements` array holds `null` at index 0. Element ids start at 1.

`options` has four optional fields:

| Option | Default | Meaning |
|---|---|---|
| `maxElements` | 30000 | The element cap. Exceeded returns an error. |
| `maxBytes` | 48 * 1024 * 1024 (48 mebibytes, MiB) | The serialized size cap. Exceeded returns an error. |
| `exclude(el)` | none | Skips a subtree. The extension passes its own overlay nodes. |
| `hits` | `[]` | Pre-computed hit tests to carry in the snapshot. |

Over the Chrome DevTools Protocol (CDP) the runner raises `maxBytes` to 200
MiB. Large commerce pages can serialize to more than 70 MiB. The 48 MiB
default is for the extension message channel.

`capture(options)` copies `options.hits` straight into the snapshot's `hits`
field, and `answer()` produces entries of the same shape. Each entry is one
recorded hit test: the result of `elementFromPoint` (the `top` element) and
`elementsFromPoint` (the `stack`) at one `(x, y)` point. The four keys:

| Key | Type | Meaning |
|---|---|---|
| `x` | number | The point x coordinate. |
| `y` | number | The point y coordinate. |
| `top` | number | The snapshot element id from `elementFromPoint`; `0` when the point hit no element. |
| `stack` | array of numbers | The snapshot element ids from `elementsFromPoint`, in hit order, with `0` entries dropped. |

The Rust side names the same four keys and types in `HitTest`: `x: f64`,
`y: f64`, `top: u32` (default), and `stack: Vec<u32>` (default), in
`crates/foundation/src/browser/snapshot.rs`.

## 3. The capture contract

Three arrays are the contract. The bundle build checks the style list against
the Rust core's list and fails when they drift.

```js
// browser-bundle/15-snapshot.js:22-71
const __SNAP_STYLE_PROPS = [
  "animationComposition", "animationDelay", "animationDirection", "animationDuration", "animationFillMode",
  "animationIterationCount", "animationName", "animationPlayState", "animationTimeline", "animationTimingFunction",
  "aspectRatio", "backdropFilter", "backfaceVisibility", "background", "backgroundClip",
  "backgroundColor", "backgroundImage", "backgroundPosition", "backgroundRepeat", "backgroundSize",
  "blockSize", "borderBottomColor", "borderBottomWidth", "borderBottomStyle",
  "borderLeftColor", "borderLeftWidth", "borderLeftStyle", "borderRadius",
  "borderRightColor", "borderRightWidth", "borderRightStyle",
  "borderTopColor", "borderTopWidth", "borderTopStyle", "bottom", "boxShadow",
  "clip", "clip-path", "clipPath", "color", "colorScheme", "contain", "content",
  "contentVisibility", "cssFloat", "cursor", "direction", "display", "filter", "flexWrap", "float",
  "fontFamily", "fontFeatureSettings", "fontSize", "fontStretch",
  "fontStyle", "fontVariant", "fontVariantCaps", "fontWeight", "height",
  "hyphens", "inlineSize", "inset", "insetBlock", "insetBlockEnd",
  "insetBlockStart", "insetInline", "insetInlineEnd", "insetInlineStart",
  "isolation", "left", "letterSpacing", "lineHeight", "marginBottom", "marginLeft",
  "marginRight", "marginTop", "maskImage", "maxHeight", "maxWidth", "minHeight", "minWidth",
  "mixBlendMode", "objectFit", "objectPosition", "opacity", "order", "outline",
  "outlineColor", "outlineOffset", "outlineStyle", "outlineWidth", "overflow",
  "overflowClipMargin", "overflowX", "overflowY", "paddingBottom", "paddingLeft", "paddingRight",
  "paddingTop", "perspective", "pointerEvents", "position", "right", "rotate",
  "scale", "textAlign",
  "textDecoration", "textDecorationLine", "textIndent", "textOverflow",
  "textShadow", "textTransform", "textWrap", "textWrapStyle", "top", "transform", "transitionDuration",
  "transitionProperty", "transitionTimingFunction", "translate", "unicodeBidi",
  "verticalAlign",
  "visibility", "webkitBackgroundClip", "webkitClipPath", "webkitHyphens",
  "webkitLineClamp", "webkitMaskImage", "webkitTextFillColor",
  "webkitTextStrokeColor", "webkitTextStrokeWidth", "whiteSpace", "width", "willChange", "wordBreak",
  "wordSpacing", "zIndex",
];
// `::before` / `::after` properties, recorded where `content` is set.
const __SNAP_PSEUDO_PROPS = [
  "content", "position", "opacity", "display", "width", "height", "top",
  "right", "bottom", "left", "backgroundColor", "backgroundImage",
  "background", "borderRadius", "transform", "visibility", "zIndex",
  "translate", "scale", "rotate", "filter", "fontSize", "maskImage",
];
// Pseudo-class states recorded per element (`el.matches(':name')`), so the
// snapshot selector engine can answer `:checked` / `:disabled` / ... the way
// the live DOM would.
const __SNAP_STATE_PSEUDOS = [
  "hover", "active", "focus", "focus-within", "focus-visible", "target",
  "target-within", "checked", "indeterminate", "disabled", "required",
  "invalid", "user-invalid", "user-valid", "in-range", "out-of-range",
  "placeholder-shown", "default", "open", "autofill", "-webkit-autofill",
  "popover-open", "modal", "fullscreen", "-webkit-full-screen",
  "picture-in-picture", "playing", "buffering", "seeking", "muted",
  "volume-locked",
];
```

The namespace map and the two caps follow:

```js
// browser-bundle/15-snapshot.js:72-74
const __SNAP_NS = { "http://www.w3.org/1999/xhtml": 0, "http://www.w3.org/2000/svg": 1, "http://www.w3.org/1998/Math/MathML": 2 };
const __SNAP_DEFAULT_MAX_ELEMENTS = 30000;
const __SNAP_DEFAULT_MAX_BYTES = 48 * 1024 * 1024;
```

Namespace 0 is HyperText Markup Language (HTML), 1 is Scalable Vector
Graphics (SVG), and 2 is MathML. An unknown namespace is recorded as code 3
with its Uniform Resource Identifier (URI) in `nu`.

### The element record

Each element is one object with short keys. The Rust `SnapshotDom` reads the
values by these keys.

| Key | Meaning |
|---|---|
| `t` | Tag name. |
| `n`, `nu` | Namespace code, and the URI for an unknown namespace. |
| `p` | Parent id. |
| `sh` | Shadow host id. |
| `as` | Assigned slot id. |
| `ts` | Text slot id. |
| `c` | Children: ids, text strings, or `[cdata]`. |
| `a` | Attributes as name and value pairs. |
| `s` | Interned style values, in `styleProps` order. |
| `b`, `f` | Interned `::before` and `::after` values. |
| `ph` | Interned placeholder color. |
| `r` | Rectangle: x, y, width, height. |
| `m` | Metrics: client width, client height, client left, scroll width, scroll left, offset width, offset height, scroll height. |
| `v` | Visible: 1 yes, 0 no, -1 unknown. |
| `d` | The union of the element's own text rectangles: `[x, y, width, height]`, four numbers. Absent when the element has no own text rectangle. |
| `dl` | The element's own text rectangles, unmerged: an array of `[x, y, width, height]` tuples, one per client rectangle, in document order. Absent when the element has no own text rectangle. |
| `lw` | Last-word rectangles. |
| `st` | Matching state pseudo-classes. |
| `an` | Animated properties. |
| `md` | Media data. |
| `e` | Content editable. |
| `h` | Hidden attribute. |
| `i` | The `id` is not a string. |
| `k` | The `className` is not a string. |

The `d` and `dl` values come from the element's own text, not its subtree.
"Own" means the direct text-node children of the element only. The capture
skips blank text nodes. It selects the contents of each direct text node with
a `Range`, reads the client rectangles, and keeps each rectangle whose width
and height are at least 1 pixel. `dl` maps each kept rectangle to
`[r.x, r.y, r.width, r.height]`. Its length is the number of kept rectangles,
in document order. `d` is the union of those rectangles:
`[min left, min top, max right - min left, max bottom - min top]`. This is the
same `[x, y, width, height]` form. `d` is always four numbers and never the
eight-number form. Both keys are absent when the element has no kept
rectangle. The consumer builds an element's lines by walking its descendants
and reading each descendant's `dl` once.

### The top-level record

| Field | Meaning |
|---|---|
| `v` | Snapshot version, 1. |
| `textLines` | True, a capability flag. |
| `hostname` | The page host. |
| `quirks` | True in BackCompat mode. |
| `innerWidth`, `innerHeight` | The viewport. |
| `scrollX`, `scrollY` | The scroll position. |
| `html` | A clone of the document with live overlay nodes removed. |
| `keyframes`, `keyframeKeys` | Keyframe rules and their frame selectors. |
| `linkedCss` | Text of linked stylesheets the page can read. |
| `prettyWrap` | Whether `text-wrap: pretty` is supported. |
| `fontFaces`, `renderedFaces` | Font faces and which ones the browser draws. |
| `styleProps`, `pseudoProps` | The capture lists, embedded so the reader knows the order. |
| `strings` | The interned string pool. |
| `els` | The element records. |
| `documentElement`, `body` | The ids of the root and the body. |
| `bodyInnerText` | The body's rendered text. |
| `hits` | Carried hit tests. |
| `anim`, `shadow` | Capability flags. |

## 4. How it works

`capture()` is one function with three stages: assign ids, record elements,
record document facts. Then it serializes and checks the byte cap.

### Stage 1: assign ids

```js
// browser-bundle/15-snapshot.js:766-815
    // 1. Walk in document order, assign ids.
    const elements = [null];
    const ids = new WeakMap();
    const stack = [root];
    while (stack.length) {
      const el = stack.pop();
      if (options.exclude && options.exclude(el)) continue;
      const id = elements.length;
      elements.push(el);
      ids.set(el, id);
      if (elements.length > maxElements) {
        return { error: `page has more than ${maxElements} elements` };
      }
      const kids = el.children;
      for (let i = kids.length - 1; i >= 0; i--) stack.push(kids[i]);
    }

    // 1b. Open shadow trees, after every light-DOM element so light ids do
    // not move. Their top-level nodes are nobody's child (`sh` names the
    // host), so the core's document walks never reach them; the flat-tree
    // walk the contrast surface reads does, through `as` and `ts`.
    const shadowHosts = new Map();
    const shadowRoots = [];
    shadowWalk: for (let i = 1; i < elements.length; i++) {
      const host = elements[i];
      let root = null;
      try { root = host.shadowRoot; } catch { root = null; }
      if (!root) continue;
      const hostId = i;
      const mark = elements.length;
      const shadowStack = [];
      const tops = root.children;
      for (let k = tops.length - 1; k >= 0; k--) shadowStack.push(tops[k]);
      while (shadowStack.length) {
        const el = shadowStack.pop();
        if (options.exclude && options.exclude(el)) continue;
        if (elements.length >= maxElements) {
          for (const dropped of elements.splice(mark)) ids.delete(dropped);
          break shadowWalk;
        }
        ids.set(el, elements.length);
        elements.push(el);
        const kids = el.children;
        for (let k = kids.length - 1; k >= 0; k--) shadowStack.push(kids[k]);
      }
      for (let k = 0; k < tops.length; k++) shadowHosts.set(tops[k], hostId);
      shadowRoots.push(root);
    }
```

**Aha:** shadow trees are appended after every element of the light Document
Object Model (DOM), so a light id never moves because a shadow tree was
added. A re-capture after a scroll keeps the same ids because the DOM did not
change.

A closed shadow root is not reachable. A shadow tree that would cross the
element cap is dropped whole, and so is every tree after it. A page whose
light DOM fits the budget still captures when its shadow trees do not.

### Stage 2: record elements

```js
// browser-bundle/15-snapshot.js:818-866, 881-930 (elided: the
// ::before/::after and ::placeholder blocks at 868-880)
    const strings = [];
    const stringIndex = new Map();
    const intern = (v) => {
      const s = v == null ? '' : String(v);
      let i = stringIndex.get(s);
      if (i === undefined) { i = strings.length; strings.push(s); stringIndex.set(s, i); }
      return i;
    };

    const states = __snapStates(ids, shadowRoots);
    const animated = __snapRunningAnimations(ids, shadowRoots);
    const els = new Array(elements.length - 1);
    for (let id = 1; id < elements.length; id++) {
      const el = elements[id];
      const rec = { t: el.tagName };
      const tag = rec.t;
      const nsUri = el.namespaceURI || '';
      const ns = __SNAP_NS[nsUri];
      if (ns === undefined) { rec.n = 3; rec.nu = nsUri; } else if (ns !== 0) { rec.n = ns; }
      const parent = el.parentElement;
      if (parent) rec.p = ids.get(parent) || 0;
      const shadowHost = shadowHosts.get(el);
      if (shadowHost) rec.sh = shadowHost;
      const slot = el.assignedSlot;
      if (slot) {
        const slotId = ids.get(slot);
        if (slotId) rec.as = slotId;
      }
      // childNodes: element ids, text data, CDATA as [data].
      const c = [];
      for (const n of el.childNodes) {
        if (n.nodeType === 1) {
          const cid = ids.get(n);
          if (cid) c.push(cid);
        } else if (n.nodeType === 3) {
          const data = n.textContent || '';
          c.push(data);
          if (rec.ts === undefined && data.trim() && n.assignedSlot) {
            const slotId = ids.get(n.assignedSlot);
            if (slotId) rec.ts = slotId;
          }
        } else if (n.nodeType === 4) {
          c.push([n.textContent || '']);
        }
      }
      rec.c = c;
      const names = el.getAttributeNames();
      if (names.length) rec.a = names.map(name => [name, el.getAttribute(name)]);
      const cs = getComputedStyle(el);
      rec.s = __SNAP_STYLE_PROPS.map(p => intern(cs[p]));
      // ::before / ::after record `rec.b` / `rec.f` with __SNAP_PSEUDO_PROPS
      // where `content` is set; ::placeholder records `rec.ph` for INPUT and
      // TEXTAREA (lines 868-880).
      if (typeof el.getBoundingClientRect === 'function') rec.r = __snapRect4(el.getBoundingClientRect());
      rec.m = [
        __snapNum(el.clientWidth), __snapNum(el.clientHeight), __snapNum(el.clientLeft),
        __snapNum(el.scrollWidth), __snapNum(el.scrollLeft),
        __snapNum(el.offsetWidth), __snapNum(el.offsetHeight),
        __snapNum(el.scrollHeight),
      ];
      rec.v = typeof el.checkVisibility === 'function'
        ? (el.checkVisibility({ checkOpacity: false, checkVisibilityCSS: true }) ? 1 : 0)
        : -1;
      // The element's OWN text rects, unmerged (`dl`), and their union
      // (`d`, the long-standing field). Own and not the subtree's: every
      // ancestor would otherwise carry a copy of every line under it.
      const own = __snapTextRects(el, []);
      const dtr = __snapDirectTextRectOf(own); // [x, y, width, height]
      if (dtr) rec.d = dtr;
      if (own.length) rec.dl = own.map(r => [r.x, r.y, r.width, r.height]);
      if (__SNAP_LAST_WORD_TAGS.has(tag)) {
        const lw = __snapLastWordRects(el, __snapRendersNoText);
        if (lw) rec.lw = lw.map(__snapRect4);
      }
      if (el.isContentEditable) rec.e = true;
      if (el.hidden) rec.h = true;
      if (typeof el.id !== 'string') rec.i = true;
      if (typeof el.className !== 'string') rec.k = true;
      const st = states.get(id);
      if (st) rec.st = st;
      const an = animated && animated.get(id);
      if (an && an.length) rec.an = an;
      if (tag === 'IMG' || tag === 'VIDEO' || tag === 'CANVAS' || tag === 'PICTURE') {
        rec.md = {
          nw: el.naturalWidth || 0, nh: el.naturalHeight || 0,
          vw: el.videoWidth || 0, vh: el.videoHeight || 0,
          w: typeof el.width === 'number' ? el.width : 0,
          h: typeof el.height === 'number' ? el.height : 0,
          cur: el.currentSrc || '', src: typeof el.src === 'string' ? el.src : '',
        };
        if (tag === 'IMG' && typeof el.complete === 'boolean') rec.md.cp = el.complete;
        if (tag === 'VIDEO' && typeof el.readyState === 'number') rec.md.rs = el.readyState;
      }
      els[id - 1] = rec;
    }
```

Two details matter for size and correctness:

- Style values are interned. The snapshot has one `strings` array, and each
  element's `s` is an array of indexes into it. This keeps a large page small.
- The text rects are the element's own only, not its subtree's. The consumer
  walks the tree and assembles an element's lines from the rects its
  descendants each recorded once. Recording the subtree at every ancestor
  would multiply the snapshot by the depth and can push it past the byte cap.

The media `complete` and `readyState` fields separate failure from not-yet.
An image with `naturalWidth` 0 and `complete` false is not yet requested. The
same width with `complete` true is a failed load. A video with `readyState` 2
or more has a decoded frame, so it paints even where its poster failed.

### Stage 3: document facts and serialize

```js
// browser-bundle/15-snapshot.js:933-978
    const docClone = root.cloneNode(true);
    for (const node of docClone.querySelectorAll('[id^="impeccable-live-"]')) node.remove();
    const body = document.body;
    let bodyInnerText = null;
    if (body) {
      const v = body.innerText;
      bodyInnerText = typeof v === 'string' ? v : null;
    }
    const keyframeKeys = [];
    const snapshot = {
      v: 1,
      textLines: true,
      hostname: location.hostname,
      quirks: document.compatMode === 'BackCompat',
      innerWidth: window.innerWidth,
      innerHeight: window.innerHeight,
      scrollX: window.scrollX,
      scrollY: window.scrollY,
      html: docClone.outerHTML,
      keyframes: __snapKeyframes(keyframeKeys),
      keyframeKeys,
      linkedCss: __snapLinkedStylesheetText(),
      prettyWrap: __snapTextWrapPrettySupported(),
      fontFaces: __snapFontFaces(),
      renderedFaces: __snapRenderedFaces(),
      styleProps: __SNAP_STYLE_PROPS,
      pseudoProps: __SNAP_PSEUDO_PROPS,
      strings,
      els,
      documentElement: ids.get(root) || 0,
      body: body ? (ids.get(body) || 0) : 0,
      bodyInnerText,
      hits: options.hits || [],
    };
    if (animated) snapshot.anim = true;
    snapshot.shadow = true;
    const json = JSON.stringify(snapshot);
    if (json.length > maxBytes) {
      return { error: `snapshot is ${json.length} bytes (limit ${maxBytes})` };
    }
    return {
      json,
      elements,
      ids,
      stats: { elements: elements.length - 1, bytes: json.length, ms: performance.now() - t0 },
    };
```

The `html` clone removes the overlay's own nodes before serializing, so the
pattern corpus never reads the overlay it is about to draw.

### The follow-up channels

A snapshot is a still picture. Two things cannot be answered from it. The
producer keeps the live elements and answers over CDP.

```js
// browser-bundle/15-snapshot.js:981-999
  idOf(el, capture) {
    if (!el || !capture) return 0;
    return capture.ids.get(el) || 0;
  },

  // Answer the core's pending questions from the live page.
  answer(needs, capture) {
    const facts = { hits: [] };
    for (const [x, y] of (needs && needs.hitTests) || []) {
      const top = document.elementFromPoint(x, y);
      const stack = typeof document.elementsFromPoint === 'function' ? document.elementsFromPoint(x, y) : [];
      facts.hits.push({
        x, y,
        top: this.idOf(top, capture),
        stack: [...stack].map(el => this.idOf(el, capture)).filter(Boolean),
      });
    }
    return facts;
  },
```

`answer` resolves hit tests against the live page: `top` is the id from
`document.elementFromPoint`, and `stack` is the id list from
`document.elementsFromPoint`, top first. The rules re-run with the hits. Text
occlusion converges in two rounds.

The visual-contrast pass needs pixels. The IO adapter loads images and reads
pixels through cached canvases:

```js
// browser-bundle/15-snapshot.js:687-747
function __createDrawableIO() {
  const images = new Map();      // src -> Promise<Image|null>
  const rasters = new WeakMap(); // drawable -> { ctx, plan } | { ctx: null, error }
  return {
    loadImageEl(src) {
      if (!src) return Promise.resolve(null);
      if (images.has(src)) return images.get(src);
      const promise = new Promise(resolve => {
        const img = new Image();
        let settled = false;
        const finish = value => {
          if (settled) return;
          settled = true;
          clearTimeout(timer);
          resolve(value);
        };
        const timer = setTimeout(() => finish(null), 800);
        try {
          const absolute = new URL(src, location.href);
          if (absolute.origin !== location.origin && absolute.protocol !== 'data:' && absolute.protocol !== 'blob:') {
            img.crossOrigin = 'anonymous';
          }
        } catch {
          // Let the browser resolve unusual URLs itself.
        }
        img.onload = () => finish(img);
        img.onerror = () => finish(null);
        img.src = src;
      });
      images.set(src, promise);
      return promise;
    },
    // Draw `drawable` to a canvas of plan.width x plan.height (cached per
    // drawable, failures included) and read the pixel at (px, py).
    // -> { data: [r, g, b, a] } | { error: message } | { noContext: true }
    readPixel(drawable, plan, px, py) {
      let cached = rasters.get(drawable);
      if (!cached) {
        const canvas = document.createElement('canvas');
        canvas.width = plan.width;
        canvas.height = plan.height;
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        if (!ctx) return { noContext: true };
        try {
          ctx.drawImage(drawable, 0, 0, canvas.width, canvas.height);
          cached = { ctx, plan };
        } catch (err) {
          cached = { ctx: null, error: err?.message || '' };
        }
        rasters.set(drawable, cached);
      }
      if (!cached.ctx) return { error: cached.error || '' };
      try {
        const data = cached.ctx.getImageData(px, py, 1, 1).data;
        return { data: [data[0], data[1], data[2], data[3]] };
      } catch (err) {
        return { error: err?.message || '' };
      }
    },
  };
}
```

The 800 millisecond budget and the Cross-Origin Resource Sharing (CORS)
opt-in for cross-origin URLs are load policy, not rule logic. A cross-origin
image without CORS permission fails, and the failure is reported. A tainted
canvas returns an error. A missing 2D context returns `noContext`.

```js
// browser-bundle/15-snapshot.js:1005-1027
  visualIO(capture) {
    const io = __createDrawableIO();
    const loadedByUrl = new Map();
    const drawableOf = (ref) => {
      if (ref && typeof ref === 'object' && ref.url) return loadedByUrl.get(ref.url) || null;
      return capture.elements[ref] || null;
    };
    return {
      // -> { ref: { url }, w, h } | null   (w = naturalWidth || width)
      async loadImage(src) {
        const img = await io.loadImageEl(src);
        if (!img) return null;
        loadedByUrl.set(src, img);
        return { ref: { url: src }, w: img.naturalWidth || img.width || 0, h: img.naturalHeight || img.height || 0 };
      },
      // -> { data: [r, g, b, a] } | { error: message } | { noContext: true }
      readPixel(ref, plan, px, py) {
        const drawable = drawableOf(ref);
        if (!drawable) return { error: 'drawable unavailable' };
        return io.readPixel(drawable, plan, px, py);
      },
    };
  },
```

A ref is a snapshot id for a page element, or `{ url }` for a separately
loaded image. This is the contract `35-visual.js` builds on.

### The helper reads

Five helpers feed the document-level facts. Three are compact and
self-contained.

`__snapStates` records which pseudo-class state each element carries, using
one query per state instead of one `matches` call per element per state. A
document query does not reach into shadow trees, so each captured shadow root
is asked too:

```js
// browser-bundle/15-snapshot.js:660-682
function __snapStates(ids, shadowRoots = []) {
  const states = new Map();
  const scopes = [document, ...shadowRoots];
  const record = (selector, name) => {
    for (const scope of scopes) {
      let list;
      try { list = scope.querySelectorAll(selector); } catch { return; }
      for (const el of list) {
        const id = ids.get(el);
        if (!id) continue;
        let arr = states.get(id);
        if (!arr) { arr = []; states.set(id, arr); }
        arr.push(name);
      }
    }
  };
  for (const name of __SNAP_STATE_PSEUDOS) record(':' + name, name);
  // Custom elements without a definition (`:defined` is the common case;
  // record its complement).
  record(':not(:defined)', 'undefined');
  return states;
}
```

`__snapFontFaces` lists each face in `document.fonts`, one entry per distinct
family and status:

```js
// browser-bundle/15-snapshot.js:319-335
function __snapFontFaces() {
  try {
    if (typeof document === 'undefined' || !document.fonts || typeof document.fonts.forEach !== 'function') return null;
    const seen = new Set();
    const out = [];
    document.fonts.forEach((face) => {
      if (out.length >= 512) return;
      const family = String(face.family || '').trim().replace(/^['"]|['"]$/g, '');
      const status = String(face.status || '');
      const key = family + '\u0000' + status;
      if (!family || seen.has(key)) return;
      seen.add(key);
      out.push([family, status]);
    });
    return out;
  } catch { return null; }
}
```

`__snapRenderedFaces` measures whether the browser draws text in a face at
all. A canvas measures a probe string in the face against the generic alone,
for three generics. Any difference means the face is drawn:

```js
// browser-bundle/15-snapshot.js:344-371
function __snapRenderedFaces() {
  try {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext && canvas.getContext('2d');
    if (!ctx || typeof ctx.measureText !== 'function') return null;
    const generic = new Set(['serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui', 'ui-serif', 'ui-sans-serif', 'ui-monospace', 'ui-rounded', 'math', 'emoji', 'fangsong', '-apple-system', 'blinkmacsystemfont']);
    const faces = [];
    const seen = new Set();
    const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
    let steps = 0;
    for (let node = walker.nextNode(); node && steps < 5000 && faces.length < 40; node = walker.nextNode()) {
      steps++;
      if (!node.nodeValue || !node.nodeValue.trim() || !node.parentElement) continue;
      const stack = getComputedStyle(node.parentElement).fontFamily || '';
      const first = stack.split(',').map((f) => f.trim().replace(/^['"]|['"]$/g, '')).find((f) => f && !generic.has(f.toLowerCase()));
      if (!first || seen.has(first.toLowerCase())) continue;
      seen.add(first.toLowerCase());
      faces.push(first);
    }
    const probe = 'mmmmmmmmmmlliiWW@#0123456789';
    const width = (font) => { ctx.font = font; return ctx.measureText(probe).width; };
    return faces.map((face) => {
      const quoted = '"' + face.replace(/["\\]/g, '') + '"';
      const drawn = ['monospace', 'serif', 'sans-serif'].some((g) => width('72px ' + quoted + ', ' + g) !== width('72px ' + g));
      return [face, drawn];
    });
  } catch { return null; }
}
```

The measurement is synchronous, so a webfont still loading reads as not
drawn. `document.fonts` reports the loading status separately.

`__SNAP_LAST_WORD_TAGS` is a `Set` of five upper-cased tag names. It lists
the prose-block elements the `straggler` rule reads, upper-cased the way
`tagName` is. The capture measures the last two words only on these elements,
because those are the only places the rule will read them:

```js
// browser-bundle/15-snapshot.js:96-99
const __SNAP_LAST_WORD_TAGS = new Set(['P', 'LI', 'DD', 'BLOCKQUOTE', 'FIGCAPTION']);
```

The Rust mirror is `STRAGGLER_TAGS` in `crates/core/src/browser/line_breaks.rs`.
When the capture serializes each element, an element whose tag is in the set
gets a `lw` field with the rects of its last two words.

`__snapLastWordRects` measures the last two words of a prose block, for the
rule that reads stragglers. The walk runs backward from the last text node and
stops at the space before the second word, so a long block reads only its
tail:

```js
// browser-bundle/15-snapshot.js:128-172
function __snapLastWordRects(el, rendersNoText) {
  function* textNodesBackward(node) {
    for (let child = node.lastChild; child; child = child.previousSibling) {
      if (child.nodeType === 3) yield child;
      else if (child.nodeType === 1 && !rendersNoText(child)) yield* textNodesBackward(child);
    }
  }
  // Rust's char::is_whitespace: JS \s less U+FEFF, plus U+0085.
  const space = c => c === '\u0085' || (c !== '\uFEFF' && /\s/.test(c));
  const ink = c => !space(c) && c !== '\u00AD' && c !== '\u200B';
  // [node, offset] of each word's first and last inked character, last
  // word first.
  const words = [];
  let end = null, start = null;
  scan: for (const node of textNodesBackward(el)) {
    const data = node.data;
    for (let i = data.length - 1; i >= 0; i--) {
      const c = data[i];
      if (space(c)) {
        if (end) { words.push([start, end]); end = start = null; if (words.length === 2) break scan; }
      } else if (ink(c)) {
        if (!end) end = [node, i + 1];
        start = [node, i];
      } else if (end) {
        start = [node, i];
      }
    }
  }
  if (end && words.length < 2) words.push([start, end]);
  if (words.length < 2) return null;
  const lowest = ([s, e]) => {
    const range = document.createRange();
    range.setStart(s[0], s[1]);
    range.setEnd(e[0], e[1]);
    let best = null;
    for (const r of range.getClientRects()) {
      if (r.width >= 1 && r.height >= 1 && (!best || r.top >= best.top)) best = r;
    }
    range.detach?.();
    return best;
  };
  const last = lowest(words[0]);
  const before = lowest(words[1]);
  return last && before ? [before, last] : null;
}
```

A word may run across text nodes (`fil<em>ls.</em>`), so a Range spans them.
Each word's rect is the lowest of that word's client rects, because a
hyphenated word ends on its lower line.

### The linked stylesheet corpus

`__snapLinkedStylesheetText` reads Cascading Style Sheets (CSS) that is
absent from `document.outerHTML`. Inline `<style>` blocks are already in the
HTML pattern corpus, so the walk covers linked stylesheets only. It flattens
grouping rules so each declaration keeps its selector, and it admits only
selector rules that target the live DOM:

```js
// browser-bundle/15-snapshot.js:496-534, 536-543, 560-569 (elided: the
// nested-rule and keyframes branch at 514-533)
  const appendRules = (rules, requiresAppliedMatch = false) => {
    for (const rule of rules) {
      if (rule.styleSheet) { appendSheet(rule.styleSheet); continue; }
      const cssText = rule.cssText || '';
      if (rule.selectorText) {
        const matches = __snapSelectorNodesForLiveDom(document, rule.selectorText);
        // Only declarations with a resolvable live host enter the corpus.
        if (
          matches?.length > 0
          && (!requiresAppliedMatch || __snapStyleRuleAppliesToLiveMatches(rule, matches))
        ) {
          parts.push(cssText);
          for (const name of __snapAnimationNamesDeclaredByRule(rule)) animationNames.add(name);
        }
        continue;
      }
      // ... nested rules and keyframes follow (see the source) ...
    }
  };
  const appendSheet = (sheet) => {
    if (!sheet || seen.has(sheet)) return;
    seen.add(sheet);
    let rules;
    try { rules = Array.from(sheet.cssRules || sheet.rules || []); }
    catch { return; }
    appendRules(rules);
  };
  // ... the loop over document.styleSheets walks only <link rel="stylesheet">
  // owners (the sheets loop, lines 544-552) ...
  const resolvedKeyframes = __snapResolvedAnimationKeyframes(new Set(keyframeCandidates.keys()));
  if (resolvedKeyframes) {
    parts.push(...resolvedKeyframes.values());
  } else {
    for (const candidate of keyframeCandidates.values()) {
      if (!animationNames.has(candidate.name)) continue;
      parts.push(candidate.cssText);
    }
  }
  return parts.join('\n');
```

**Aha:** an unused utility class is not evidence. Only selectors with a
resolvable live host enter the corpus. Unresolvable selectors are uncertain,
not evidence that a pattern rendered, and keeping them would leak unused CSS
into findings. Inside a container rule, the walk also probes whether the
declaration actually applies to a live match, by setting a temporary custom
property and reading it back.

The probe helper is `__snapStyleRuleAppliesToLiveMatches(rule, matches)`. It
answers one question: does a style rule from a linked stylesheet actually
apply to a live match, given container and conditional context? It sets a
temporary custom property on the rule's own style, then reads the computed
value back on each match:

```js
// browser-bundle/15-snapshot.js:280-305
function __snapStyleRuleAppliesToLiveMatches(rule, matches) {
  const style = rule?.style;
  if (!style || !matches?.length || typeof getComputedStyle !== 'function') return false;
  const sequence = ++__snapContainerProbeSequence;
  const property = `--impeccable-container-probe-${sequence}-${Math.random().toString(36).slice(2)}`;
  const value = `impeccable-container-active-${sequence}`;
  const previousValue = style.getPropertyValue(property);
  const previousPriority = style.getPropertyPriority(property);
  try { style.setProperty(property, value, 'important'); }
  catch { return false; }

  const pseudoElements = [...new Set(
    String(rule.selectorText || '').match(/::[a-zA-Z-]+(?:\([^)]*\))?/g) || [],
  )];
  try {
    return matches.some(el => [null, ...pseudoElements].some(pseudo => {
      try {
        const computed = pseudo ? getComputedStyle(el, pseudo) : getComputedStyle(el);
        return computed.getPropertyValue(property).trim() === value;
      } catch { return false; }
    }));
  } finally {
    if (previousValue) style.setProperty(property, previousValue, previousPriority);
    else style.removeProperty(property);
  }
}
```

The facts, one by one:

1. The temporary custom property is `--impeccable-container-probe-<sequence>-<random>`. `<sequence>` is the module counter `__snapContainerProbeSequence`, and `<random>` is a base-36 suffix. The value is `impeccable-container-active-<sequence>`.
2. The property is set on `rule.style`, the rule's own declaration block, with priority `important`.
3. The readback asks `getComputedStyle(el)` for each element in `matches`, and `getComputedStyle(el, pseudo)` for each pseudo-element named in `rule.selectorText`. It returns `true` when any computed value, trimmed, equals the probe value.
4. The function restores the previous value and priority, or removes the property when there was no previous value, in a `finally` block.
5. It returns `false` up front when the rule has no style, `matches` is empty, or `getComputedStyle` is absent.

Motion checks need the effective body of a live animation's keyframes. When
the Web Animations API is present, the browser resolves duplicate names across
source order, imports, conditional groups, and cascade layers, and the
serialized frames go back into the corpus. Without the API, the walk falls
back to the last source-order definition referenced by a retained linked rule.

Same-origin CSS and readable CORS sheets participate. Browser security
exceptions for cross-origin sheets are expected and skipped. The probe does
not bypass the same-origin rule.

The remaining helpers are summarized here rather than embedded:
`__snapPseudoElementHostSelector` and `__snapSelectorNodesForLiveDom` resolve
pseudo-elements (`::before`) to their originating live elements and fall back
to the host element for active `:hover` / `:focus` / `:not()` rules.
`__snapKeyframes` walks every `@keyframes` rule in stylesheet order, first
rule per name wins. `__snapRunningAnimations` records, per element, the
properties each running or pending animation and transition animates, using
`getAnimations()` plus each captured shadow root.

## 5. Reproduce it

A smaller probe that reads the common facts is enough to rebuild the
behavior. It uses two passes. The first pass assigns ids in document order.
The second pass records a computed-style subset, the child ids and text, the
element's own text rectangles (`dl`), their union (`d`), and then answers hit
tests. The two passes are necessary: a parent records its child ids, so every
id must exist before any record is built. The full property list is the
`__SNAP_STYLE_PROPS` array above.

```js
// Reproduce a snapshot producer and a hit-test answer in a page.
(() => {
  const elements = [null];
  const ids = new WeakMap();
  const strings = [];
  const stringIndex = new Map();
  const intern = (v) => {
    const s = v == null ? '' : String(v);
    let i = stringIndex.get(s);
    if (i === undefined) { i = strings.length; strings.push(s); stringIndex.set(s, i); }
    return i;
  };
  const props = ['display', 'position', 'color', 'backgroundColor',
    'fontFamily', 'fontSize', 'fontWeight', 'lineHeight', 'letterSpacing',
    'borderTopWidth', 'borderLeftWidth', 'borderTopColor', 'borderLeftColor',
    'borderRadius', 'boxShadow', 'opacity', 'visibility', 'overflow'];
  // Pass 1: assign ids in document order.
  const stack = [document.documentElement];
  while (stack.length) {
    const el = stack.pop();
    const id = elements.length;
    elements.push(el);
    ids.set(el, id);
    const kids = el.children;
    for (let i = kids.length - 1; i >= 0; i--) stack.push(kids[i]);
  }
  // The element's own text rectangles: direct text nodes only, blanks
  // skipped, client rectangles at least 1 by 1 kept.
  const ownTextRects = (el) => {
    const out = [];
    for (const child of el.childNodes) {
      if (child.nodeType !== 3) continue;
      if (!(child.textContent || '').trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(child);
      for (const rect of range.getClientRects()) {
        if (rect.width >= 1 && rect.height >= 1) out.push(rect);
      }
      range.detach?.();
    }
    return out;
  };
  const unionRect = (rects) => {
    if (rects.length === 0) return null;
    const left = Math.min(...rects.map((r) => r.left));
    const top = Math.min(...rects.map((r) => r.top));
    const right = Math.max(...rects.map((r) => r.right));
    const bottom = Math.max(...rects.map((r) => r.bottom));
    return [left, top, right - left, bottom - top];
  };
  // Pass 2: record each element now that every id exists.
  const els = [];
  for (let id = 1; id < elements.length; id++) {
    const el = elements[id];
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    // Child nodes: element ids, text strings, or [cdata].
    const c = [];
    for (const n of el.childNodes) {
      if (n.nodeType === 1) {
        const cid = ids.get(n);
        if (cid) c.push(cid);
      } else if (n.nodeType === 3) {
        c.push(n.textContent || '');
      } else if (n.nodeType === 4) {
        c.push([n.textContent || '']);
      }
    }
    const own = ownTextRects(el);
    const d = unionRect(own);
    const rec = {
      t: el.tagName,
      c,
      s: props.map((p) => intern(cs[p])),
      r: [r.x, r.y, r.width, r.height],
    };
    if (el.parentElement) rec.p = ids.get(el.parentElement) || 0;
    if (d) rec.d = d;
    if (own.length) rec.dl = own.map((q) => [q.x, q.y, q.width, q.height]);
    els.push(rec);
  }
  const snapshot = {
    v: 1,
    hostname: location.hostname,
    innerWidth: window.innerWidth,
    innerHeight: window.innerHeight,
    scrollX: window.scrollX,
    scrollY: window.scrollY,
    strings,
    els,
    documentElement: ids.get(document.documentElement) || 0,
    body: ids.get(document.body) || 0,
  };
  const answer = (needs) => ({
    hits: (needs.hitTests || []).map(([x, y]) => ({
      x, y,
      top: ids.get(document.elementFromPoint(x, y)) || 0,
      stack: (typeof document.elementsFromPoint === 'function'
        ? [...document.elementsFromPoint(x, y)]
        : [])
        .map((el) => ids.get(el) || 0)
        .filter(Boolean),
    })),
  });
  return { json: JSON.stringify(snapshot), answer, idOf: (el) => ids.get(el) || 0 };
})()
```

Run it with `Runtime.evaluate` and `returnByValue: true`. Keep the command
and the JSON as evidence.

This smaller probe writes a traversable tree: `c` holds element child ids and
text, so a reader can walk from the root. It writes `d` and `dl` from the
element's own text rectangles. It does not read open shadow trees, `::before`
or `::after`, the last two words of a block, running animations, linked
stylesheet text, font faces, image or canvas pixels, or cross-origin frames.
It also omits the other element-record keys: `n`, `nu`, `sh`, `as`, `ts`,
`a`, `b`, `f`, `ph`, `m`, `v`, `lw`, `st`, `an`, `md`, `e`, `h`, `i`, and
`k`. A check that needs one of those returns unknown, and the note says which
fact is missing.

## 6. Limits

| Limit | Value or behavior |
|---|---|
| Default element cap | 30000 |
| Default byte cap | 48 MiB |
| Cap over CDP | 200 MiB |
| Shadow trees | Open roots only. Over-budget trees are dropped whole. |
| Cross-origin stylesheets | Skipped when `cssRules` is refused. |
| Cross-origin images | Need CORS for pixel reads. |
| Closed shadow roots | Not reachable. |
| Iframes | The probe reads the top document. A cross-origin frame is not read. |
| Pseudo-elements | `::before` and `::after` only. |
| Animation | Reads declared values and running animations. It does not sample over time. |
| Layout | Uses the page's own layout. It has no separate layout engine. |
| Scroll-dependent content | Needs a scroll probe and a re-capture. |

A snapshot is not a video. It cannot prove a transition curve over time. It
can read the declared timing function and the running animation. A motion
check that needs the rendered change over time must use the live route.

## 7. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/15-snapshot.js`,
`crates/core/src/browser/snapshot.rs`,
`crates/foundation/src/browser/snapshot.rs`.
