# In-browser extraction

This file explains the page snapshot probe: the plain JavaScript that reads a
live page and returns one JSON object. The rule engine runs in the runner
process, not in the page. No WebAssembly (WASM) module is compiled next to the
page.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/15-snapshot.js`,
`crates/browser/src/snapshot_engine.rs`,
`crates/foundation/src/browser/snapshot.rs`.

## 1. Why the probe exists

The first design of the browser route injected a WASM build of the rules into
the page. A strict Content Security Policy (CSP) refuses `WebAssembly.Module`.
The old route needed `Page.setBypassCSP`, which turns the scan into an active
intervention. It also lets inline scripts run that the site meant to block.

The snapshot route changes the direction:

1. Inject one plain JavaScript file.
2. Read the page once.
3. Return the page as JSON.
4. Run the same rule core in the runner process over a `SnapshotDom`.

The page gets no WASM and no CSP change. The scan stays passive. A blocked
inline script stays blocked.

```mermaid
flowchart LR
    R[Rules in runner] -->|inject| P[Plain JS probe]
    P -->|read| D[Live Document Object Model]
    D -->|one JSON string| S[SnapshotDom]
    S --> R
    R -->|hit tests| P
    R -->|image and canvas reads| P
```

The loop at the end is important. A snapshot is a still picture. Two things
cannot be answered from a still picture:

- **Hit tests:** which element is on top at a point.
- **Visual contrast input and output:** image pixels and canvas pixels.

The probe keeps a handle to the live elements. The runner asks follow-up
questions over the Chrome DevTools Protocol (CDP). The rules run to a fixpoint.

## 2. The injection

The runner sends one expression through `Runtime.evaluate`:

```js
(function () {
  if (window.__impeccableSnapshot) return true;
  // 05-natives.js runs here: capture built-ins before the page replaces them
  // 15-snapshot.js runs here: define the producer
  window.__impeccableSnapshot = __impeccableSnapshot;
  return true;
})()
```

The producer is idempotent. If `window.__impeccableSnapshot` already exists,
the runner keeps it. The natives prelude runs first, so the probe reaches the
real `Map`, `Set`, `Promise`, and other built-ins even when the page has
replaced a global.

The probe is injected after the page loads. It is not added to the new-document
script list for a one-shot scan. A live session may add a prelude for a pinned
clock, but that is a separate concern.

## 3. The capture

The runner calls:

```js
const capture = window.__impeccableSnapshot.capture({
  maxElements: 30000,
  maxBytes: 48 * 1024 * 1024
});
```

Over CDP the runner raises `maxBytes` to 200 mebibytes (MiB). Large commerce
pages can serialize to more than 70 MiB. The default 48 MiB exists for the
extension message channel.

The call returns one of:

```ts
{ json: string, elements: Element[], ids: WeakMap, stats: {...} }
{ error: string }
```

The runner keeps the capture in the page as `window.__impCap` and its input and
output object as `window.__impIO`. Both are keyed by the snapshot element id.
The ids are assigned in document order. A re-capture after a scroll keeps the
same ids because the Document Object Model (DOM) did not change.

## 4. What the probe reads

### 4.1 Elements and ids

The probe walks the document in order and gives every element an integer id.
The root is id 1. The parent records the parent id. Text nodes are stored as
strings in the child list. A CDATA node is stored as a one-item array.

Open shadow trees come after the light DOM. A light id never moves because a
shadow tree was added. The shadow host is recorded in `sh`. A slotted node
records its slot in `as`. The namespace is 0 for HyperText Markup Language
(HTML), 1 for Scalable Vector Graphics (SVG), and 2 for MathML.

A closed shadow root is not reachable. A shadow tree that would cross the
element cap is dropped whole, and so is every later tree.

### 4.2 Styles

For each element, the probe reads a fixed list of computed-style properties.
The list is `STYLE_PROPS`. It covers:

- box and layout: display, position, width, height, padding, margin, inset;
- color and paint: color, background, border, outline, shadow, filter, mask,
  blend mode, opacity;
- type: family, size, weight, style, stretch, line height, letter spacing,
  transform, decoration, wrapping;
- motion: animation and transition names, durations, timing functions, and
  timelines;
- clipping and overflow: overflow, clip, clip-path, contain, content-visibility.

The values are interned. The snapshot has one `strings` array. Each element
`style` field is an array of indexes into that array. This keeps a large page
small.

The probe reads `::before` and `::after` with a shorter property list, and only
when `content` is set. It records the placeholder color for an input or a text
area.

### 4.3 Geometry and text

For each element, the probe records:

- `rect`: x, y, width, and height from `getBoundingClientRect()`;
- `metrics`: client width, client height, client left, scroll width, scroll
  left, offset width, offset height, and scroll height;
- `visibility`: the result of `checkVisibility()`, or `-1` when the browser
  does not support it;
- `directText`: the union of the element's own non-blank text node rects;
- `directLines`: each own text rect, unmerged;
- `lastWords`: for a paragraph, list item, definition, blockquote, or figure
  caption, the rects of the last two words. A word can cross text nodes.

The probe records only an element's own text rects, not its subtree's. If every
ancestor recorded every descendant line, a deep page would multiply the
snapshot by its depth. The Rust side walks the tree and assembles a line from
the rects each descendant recorded once.

### 4.4 State, animation, and media

The probe records the state pseudo-classes that match: `:hover`, `:focus`,
`:checked`, `:disabled`, `:open`, and the rest of `STATE_PSEUDOS`.

It records the properties that each running animation or transition animates,
per element. It also records every `@keyframes` rule in stylesheet order. When
the Web Animations Application Programming Interface (API) is present, it uses
the browser's resolved keyframes, so duplicate names, imports, cascade layers,
and container queries are already applied.

For an image, video, canvas, or picture, it records:

- natural width and height;
- video width and height;
- the element width and height;
- the current source and the source;
- for an image, whether the load completed;
- for a video, the ready state.

An image with `naturalWidth` 0 and `complete` false is not yet requested. The
same width with `complete` true is a failed load. The two cases are different.

### 4.5 Document facts

The capture also records:

| Field | Meaning |
|---|---|
| `html` | A clone of the document with live overlay nodes removed |
| `linkedCss` | Text of linked stylesheets that the page can read |
| `keyframes` | Keyframe rules and their declarations |
| `fontFaces` | Font faces and their status |
| `renderedFaces` | Faces the browser can draw, measured with a canvas |
| `bodyInnerText` | The body's rendered text |
| `innerWidth`, `innerHeight` | The viewport |
| `scrollX`, `scrollY` | The scroll position |
| `quirks` | True in BackCompat mode |
| `prettyWrap` | Whether `text-wrap: pretty` is supported |

A cross-origin stylesheet is skipped when the browser refuses `cssRules`. The
probe does not bypass the same-origin rule.

## 5. The JSON shape

The top level:

```json
{
  "v": 1,
  "textLines": true,
  "hostname": "example.com",
  "quirks": false,
  "innerWidth": 1440,
  "innerHeight": 900,
  "scrollX": 0,
  "scrollY": 0,
  "html": "<html>...</html>",
  "keyframes": [],
  "keyframeKeys": [],
  "linkedCss": "…",
  "prettyWrap": true,
  "fontFaces": [],
  "renderedFaces": [],
  "styleProps": ["display", "color", "..."],
  "pseudoProps": ["content", "position", "..."],
  "strings": ["block", "rgb(20, 33, 43)", "..."],
  "els": [
    {
      "t": "DIV",
      "p": 0,
      "c": [2, "Hello", 3],
      "a": [["class", "card"]],
      "s": [0, 1, 2],
      "r": [24, 80, 400, 240],
      "m": [400, 240, 0, 400, 0, 400, 240, 240],
      "v": 1,
      "d": [24, 80, 400, 24],
      "dl": [[24, 80, 400, 24]],
      "st": ["hover"]
    },
    {
      "t": "SPAN",
      "p": 1,
      "c": ["Hello"],
      "s": [0, 1, 2],
      "r": [24, 80, 120, 24]
    }
  ],
  "documentElement": 1,
  "body": 2,
  "bodyInnerText": "Hello",
  "hits": [],
  "shadow": true
}
```

An element record uses short keys:

| Key | Meaning |
|---|---|
| `t` | Tag name |
| `n`, `nu` | Namespace code, and the URI for an unknown namespace |
| `p` | Parent id |
| `sh` | Shadow host id |
| `as` | Assigned slot id |
| `ts` | Text slot id |
| `c` | Children: ids, text strings, or `[cdata]` |
| `a` | Attributes as name and value pairs |
| `s` | Interned style values, in `styleProps` order |
| `b`, `f` | Interned `::before` and `::after` values |
| `ph` | Interned placeholder color |
| `r` | Rectangle: x, y, width, height |
| `m` | Metrics: client width, client height, client left, scroll width, scroll left, offset width, offset height, scroll height |
| `v` | Visible: 1 yes, 0 no, -1 unknown |
| `d` | Direct text rectangle |
| `dl` | Direct text rectangles |
| `lw` | Last-word rectangles |
| `st` | Matching state pseudo-classes |
| `an` | Animated properties |
| `md` | Media data |
| `e` | Content editable |
| `h` | Hidden attribute |
| `i` | The `id` is not a string |
| `k` | The `className` is not a string |

## 6. The follow-up channels

### 6.1 Hit tests

A rule that needs to know what covers a point records a miss. The runner sends
the points to `answer()`:

```js
window.__impeccableSnapshot.answer({ hitTests: [[120, 240], [300, 400]] }, capture)
```

The answer is:

```json
{
  "hits": [
    { "x": 120, "y": 240, "top": 7, "stack": [7, 4, 2] }
  ]
}
```

`top` is the id from `document.elementFromPoint`. `stack` is the id list from
`document.elementsFromPoint`, top first. The rules re-run with the hits. Text
occlusion converges in two rounds.

### 6.2 Visual input and output

The visual contrast pass needs pixels. The probe exposes:

```js
window.__impIO.loadImage(src)
window.__impIO.readPixel(ref, plan, px, py)
```

`loadImage` waits up to 800 milliseconds. It sets `crossOrigin = "anonymous"`
for a cross-origin image, unless the scheme is `data:` or `blob:`. A
cross-origin image without Cross-Origin Resource Sharing (CORS) permission
fails. The failure is reported, not hidden.

`readPixel` draws the image, video, or canvas to a cached canvas and reads one
pixel. A tainted canvas returns an error. A missing 2D context returns
`noContext`.

## 7. Limits and caps

| Limit | Value or behavior |
|---|---|
| Default element cap | 30,000 |
| Default byte cap | 48 MiB |
| Cap over CDP | 200 MiB |
| Shadow trees | Open roots only. Over-budget trees are dropped whole. |
| Cross-origin stylesheets | Skipped when `cssRules` is refused |
| Cross-origin images | Need CORS for pixel reads |
| Closed shadow roots | Not reachable |
| Iframes | The probe reads the top document. A cross-origin frame is not read. |
| Pseudo-elements | `::before` and `::after` only |
| Animation | Reads declared values and running animations. It does not sample the animation over time. |
| Layout | Uses the page's own layout. It has no separate layout engine. |
| Scroll-dependent content | Needs a scroll probe and a re-capture. |

A snapshot is not a video. It cannot prove a transition curve over time. It can
read the declared timing function and the running animation. A motion check
that needs the rendered change over time must use the live route.

## 8. Reproduce without the original probe

If no runner provides the snapshot producer, use a smaller probe. Read only the
facts the check needs. This example gets the common ones:

```js
(() => {
  const elements = [];
  for (const el of document.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    const ownText = [...el.childNodes]
      .filter((n) => n.nodeType === 3)
      .map((n) => n.textContent)
      .join('')
      .trim();
    elements.push({
      tag: el.tagName.toLowerCase(),
      rect: [r.x, r.y, r.width, r.height],
      text: ownText,
      style: {
        display: cs.display,
        position: cs.position,
        color: cs.color,
        backgroundColor: cs.backgroundColor,
        fontFamily: cs.fontFamily,
        fontSize: cs.fontSize,
        fontWeight: cs.fontWeight,
        lineHeight: cs.lineHeight,
        letterSpacing: cs.letterSpacing,
        borderTopWidth: cs.borderTopWidth,
        borderLeftWidth: cs.borderLeftWidth,
        borderTopColor: cs.borderTopColor,
        borderLeftColor: cs.borderLeftColor,
        borderRadius: cs.borderRadius,
        boxShadow: cs.boxShadow,
        opacity: cs.opacity,
        visibility: cs.visibility,
        overflow: cs.overflow,
      },
    });
  }
  return JSON.stringify({
    innerWidth: window.innerWidth,
    innerHeight: window.innerHeight,
    scrollX: window.scrollX,
    scrollY: window.scrollY,
    elements,
  });
})()
```

Run it with `Runtime.evaluate` and `returnByValue: true`. Keep the command and
the JSON as evidence.

This small probe does not read:

- open shadow trees,
- `::before` or `::after`,
- the last two words of a block,
- running animations,
- linked stylesheet text,
- font faces,
- hit tests,
- image or canvas pixels,
- cross-origin frames.

A check that needs one of those returns `unknown`. The note says which fact is
missing.

## 9. Safety

- The probe does not call `Page.setBypassCSP`.
- The probe does not inject WASM.
- The probe does not change the page's styles.
- A scroll probe moves the page and restores the top. It waits about 700
  milliseconds before the next read.
- The scan is passive. It must not weaken a production CSP or run on a deployed
  site without permission.

## 10. Fidelity

The JavaScript property lists and the Rust reader must agree. The capture
`styleProps` and `pseudoProps` arrays are the source of truth for the order.
The Rust `SnapshotDom` reads the values by that order. If one side adds a
property, the other side must add it at the same position.

The rule core is the same core the live route uses. The snapshot route does not
fork a rule. It only changes how the facts arrive.

## 11. Embedded source

The functions that produce the JSON and the follow-up answers, plus the
property contract. The path and the line range name the source. Helpers that
walk the tree (`__snapTextRects`, `__snapLastWordRects`,
`__snapRunningAnimations`, `__snapKeyframes`, `__snapLinkedStylesheetText`,
`__snapTextWrapPrettySupported`, `__snapFontFaces`, `__snapRenderedFaces`,
`__snapStates`, `__snapRendersNoText`) are summarized, not reproduced.

### The property contract

```js
// browser-bundle/15-snapshot.js:22-74 — STYLE_PROPS, PSEUDO_PROPS, STATE_PSEUDOS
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
// Pseudo-class states recorded per element (`el.matches(':name')`).
const __SNAP_STATE_PSEUDOS = [
  "hover", "active", "focus", "focus-within", "focus-visible", "target",
  "target-within", "checked", "indeterminate", "disabled", "required",
  "invalid", "user-invalid", "user-valid", "in-range", "out-of-range",
  "placeholder-shown", "default", "open", "autofill", "-webkit-autofill",
  "popover-open", "modal", "fullscreen", "-webkit-full-screen",
  "picture-in-picture", "playing", "buffering", "seeking", "muted",
  "volume-locked",
];
const __SNAP_DEFAULT_MAX_ELEMENTS = 30000;
const __SNAP_DEFAULT_MAX_BYTES = 48 * 1024 * 1024;
```

### capture()

```js
// browser-bundle/15-snapshot.js:758-979 — capture(options)
  capture(options = {}) {
    const t0 = performance.now();
    const maxElements = options.maxElements || __SNAP_DEFAULT_MAX_ELEMENTS;
    const maxBytes = options.maxBytes || __SNAP_DEFAULT_MAX_BYTES;
    const root = document.documentElement;
    if (!root) return { error: 'no document element' };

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
    // not move. A tree that would cross the budget is dropped whole.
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

    // 2. Intern style values.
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
      for (const [key, pseudo] of [['b', '::before'], ['f', '::after']]) {
        let ps;
        try { ps = getComputedStyle(el, pseudo); } catch { continue; }
        if (!ps) continue;
        const content = ps.content;
        if (content == null || content === '' || content === 'none') continue;
        rec[key] = __SNAP_PSEUDO_PROPS.map(p => intern(ps[p]));
      }
      if ((tag === 'INPUT' || tag === 'TEXTAREA') && el.getAttribute('placeholder')) {
        let ps;
        try { ps = getComputedStyle(el, '::placeholder'); } catch { ps = null; }
        if (ps) rec.ph = intern(ps.color);
      }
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
      const own = __snapTextRects(el, []);
      const dtr = __snapDirectTextRectOf(own);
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

    // 3. Document-level facts.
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
  },
```

### answer() and visualIO()

```js
// browser-bundle/15-snapshot.js:687-747 — the drawable IO both follow-ups share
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

```js
// browser-bundle/15-snapshot.js:987-1027 — answer and visualIO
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

### Portable algorithm

1. Walk the document and every open shadow tree in document order. Assign each
   element an integer id, the root is id 1. Stop and return an error past
   `maxElements` (default 30,000).
2. For each element, record the tag, namespace, parent id, children (ids,
   text strings, CDATA as a one-item array), attributes, and the interned
   computed-style values in `STYLE_PROPS` order. Record `::before` and
   `::after` in `PSEUDO_PROPS` order only when `content` is set, and the
   placeholder color for an input or a text area.
3. Record the rectangle, the metrics array, the visibility, the element's own
   text rects, the last two words for prose blocks, the matching state
   pseudo-classes, the animated properties, and the media data.
4. Add the document facts: the cloned HTML, linked stylesheet text, keyframes,
   font faces, the body text, the viewport, the scroll position, and the
   `styleProps` and `pseudoProps` order arrays.
5. Serialize to JSON. Return an error past `maxBytes` (default 48 MiB).
6. Follow-up: `answer()` resolves hit tests with `elementFromPoint` and
   `elementsFromPoint`, mapped back to ids. `visualIO().loadImage()` loads an
   image with an 800 ms budget and anonymous cross-origin mode; `readPixel()`
   draws to a cached canvas and returns one RGBA pixel, an error, or
   `noContext`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/15-snapshot.js`,
`crates/browser/src/snapshot_engine.rs`,
`crates/foundation/src/browser/snapshot.rs`.
