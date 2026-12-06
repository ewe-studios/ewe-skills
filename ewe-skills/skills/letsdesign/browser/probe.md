# Probe: the on-demand Document Object Model (DOM) Application Programming Interface (API)

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/10-probe.js`. Keep this notice in every derived
> file.

`10-probe.js` is the Document Object Model (DOM) probe the WebAssembly (WASM)
rule core calls back into. It is pure measurement: one function per DOM API
the rules read. Nothing in it decides anything about a design.

## 1. Where it runs

The probe runs in the page's own world, inside the in-page bundle. It is
concatenated after `05-natives.js`, so it reaches built-ins through the
natives bindings. It runs only when a rule calls it. It is not shipped in the
extension's snapshot piece, which carries its own copy of the few helpers it
needs.

## 2. The public Application Programming Interface (API) and data shape

The probe exposes one object, `__impeccableDom`. Every method takes element
handles and returns plain values the Rust side can cross a boundary.

### The handle contract

Elements travel as integer handles: indexes into a registry. `0` is null.
`0xFFFFFFFF` (4294967295) is a selector error. A rectangle is an array of
eight numbers:

```text
[x, y, width, height, top, right, bottom, left]
```

The eight-tuple carries all four edges and the size so the consumer does not
recompute them.

### The methods

| Group | Methods | Returns |
|---|---|---|
| Document | `document_element()`, `body()` | A handle. |
| Query | `query_all(root, selector)`, `query_one(root, selector)` | Handle list, or one handle. `[4294967295]` / `4294967295` on a bad selector. |
| Viewport | `inner_width()`, `inner_height()`, `scroll_x()`, `scroll_y()`, `hostname()` | A number or a string. |
| Hit test | `element_from_point(x, y)`, `elements_from_point(x, y)` | One handle, or a handle list. |
| Style read | `css_escape(s)`, `keyframes(name)`, `keyframe_keys(name)` | A string, or JSON. |
| Corpus | `linked_stylesheet_text()`, `text_wrap_pretty_supported()`, `document_font_faces()`, `rendered_faces()`, `document_html_for_patterns()` | A string, a code, or JSON. |
| Tree | `tag_name`, `namespace_uri`, `parent`, `children`, `shadow_children`, `previous_element_sibling`, `next_element_sibling`, `contains`, `matches`, `closest` | A string or handle(s). |
| Attributes | `attr(el, name)`, `id_prop(el)`, `class_name_prop(el)` | A string or `undefined`. |
| Text | `text_content(el)`, `inner_text(el)`, `direct_text_nodes(el)`, `child_node_kinds(el)` | A string or a list. |
| State | `is_content_editable(el)`, `hidden_prop(el)` | A boolean. |
| Style | `style(el, prop)`, `pseudo_style(el, pseudo, prop)` | A string (empty for null). |
| Geometry | `rect(el)`, `client_width`, `client_height`, `client_left`, `scroll_width`, `scroll_left`, `scroll_height`, `offset_width`, `offset_height` | Numbers. |
| Visibility | `check_visibility(el)` | 1, 0, or -1 for unsupported. |
| Media | `image_natural_size`, `image_complete`, `image_current_src`, `video_ready_state` | Numbers or a string. |
| Text rects | `direct_text_rect(el)`, `text_rects(el)`, `last_word_rects(el)` | Eight-tuples. |
| Motion | `running_animation_properties(el)` | JSON list of property names. |

The contract that names which DOM API the Rust core reads is
`crates/core/src/browser/dom.rs`. The probe is one function per entry in that
contract.

### The exact data shapes of five rebuild-critical methods

Five methods have exact return shapes a rebuild must reproduce. Each is a
plain value that crosses the boundary.

| Method | Return type | Exact shape |
|---|---|---|
| `keyframes(name)` | JavaScript Object Notation (JSON) string, or `undefined` | An array of frames. Each frame is an array of `[property, value]` string pairs. It reads the first `@keyframes` rule named `name` in `document.styleSheets` order, and walks nested rules breadth-first. It returns `undefined` when no rule has that name, or when `name` is empty. |
| `keyframe_keys(name)` | JSON string, or `undefined` | An array of strings. Each string is the `keyText` selector of one frame, in the same order and the same walk as `keyframes(name)`. It returns `undefined` when no rule has that name. |
| `document_html_for_patterns()` | string | The `outerHTML` of a deep clone of the document element, after every descendant whose id starts with `impeccable-live-` is removed. The removal keeps the live overlay's own injected nodes out of the pattern corpus. |
| `direct_text_nodes(el)` | array of strings | The `textContent` (`''` when empty) of each direct child that is a text node (node type 3), in order. Element children add nothing. |
| `child_node_kinds(el)` | array of numbers | The element and text children of `el.childNodes` in order. An element child becomes its handle. A text node becomes `0`. Other node types are omitted. A `0` entry's data is the matching entry of `direct_text_nodes(el)`, which walks the same list. |

The two keyframe methods differ in one field only. `keyframes(name)` reads
each frame's style declarations into `[property, value]` pairs, and
`keyframe_keys(name)` reads each frame's `keyText`. Both return `undefined`
for an empty name or a missing rule.

## 3. How it works

Three internal structures do the work: the handle registry, the computed-style
cache, and the text-rect walk.

### The registry and the style cache

```js
// browser-bundle/10-probe.js:7-47
const __els = [null];
let __ids = new WeakMap();
const __csCache = [null];
// Drop every handle (a new scan re-interns what it touches; JS keeps
// Elements, never handles, across calls).
function __resetRegistry() {
  __els.length = 1;
  __csCache.length = 1;
  __ids = new WeakMap();
}
function __intern(el) {
  if (!el) return 0;
  let id = __ids.get(el);
  if (id === undefined) {
    id = __els.length;
    __els.push(el);
    __csCache.push(null);
    __ids.set(el, id);
  }
  return id;
}
function __el(id) {
  return __els[id] || null;
}
function __cs(id) {
  let cs = __csCache[id];
  if (!cs) {
    cs = getComputedStyle(__els[id]);
    __csCache[id] = cs;
  }
  return cs;
}
function __ids_of(list) {
  const out = new Array(list.length);
  for (let i = 0; i < list.length; i++) out[i] = __intern(list[i]);
  return out;
}
const __SEL_ERR = 0xFFFFFFFF;
function __rectArray(r) {
  return [r.x, r.y, r.width, r.height, r.top, r.right, r.bottom, r.left];
}
```

**Aha:** handles are only ever integers. JavaScript keeps Elements, never
handles, across calls. `__resetRegistry` therefore just truncates the arrays
and drops the `WeakMap`. A new scan re-interns what it touches. This is why
re-intern is cheap and why `0` can mean null: the array starts with a null
placeholder at index 0.

The computed-style cache is a parallel array, `__csCache`, indexed by the same
handle. `getComputedStyle` is slow, so the cache reads it once per element per
scan.

### The text-rect walk

```js
// browser-bundle/10-probe.js:63-92
const __NO_TEXT_TAGS = new Set(['style', 'script', 'noscript', 'template']);
const __NO_CONTAINMENT_DISPLAYS = new Set([
  'inline', 'inline flow', 'contents', 'table-row', 'table-row-group',
  'table-header-group', 'table-footer-group', 'table-column',
  'table-column-group', 'ruby', 'ruby-base', 'ruby-text',
  'ruby-base-container', 'ruby-text-container',
]);
function __rendersNoText(el) {
  if (__NO_TEXT_TAGS.has(String(el.localName || '').toLowerCase())) return true;
  const cs = getComputedStyle(el);
  if (cs.display === 'none') return true;
  return String(cs.contentVisibility || '').toLowerCase() === 'hidden'
    && !__NO_CONTAINMENT_DISPLAYS.has(String(cs.display || '').toLowerCase().trim());
}
function __collectTextRects(node, deep, out) {
  for (const child of node.childNodes) {
    if (child.nodeType === 3) {
      if (!(child.textContent || '').trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(child);
      for (const rect of range.getClientRects()) {
        if (rect.width >= 1 && rect.height >= 1) out.push(rect);
      }
      range.detach?.();
    } else if (deep && child.nodeType === 1 && !__rendersNoText(child)) {
      __collectTextRects(child, true, out);
    }
  }
  return out;
}
```

The walk collects the client rects of the non-blank text nodes under a node.
`deep` walks element children too, so one line of prose is one line box
however the markup splits it. An inline `<strong>` in the middle of a sentence
is a separate text node whose rects belong to the same line. Nothing is merged
here. The rects travel as the page gave them, and the consumer groups them
into lines.

`__rendersNoText` skips a descendant whose text is on no line. It treats
`display: none` as no text, and treats `content-visibility: hidden` as no text
except where layout containment does not apply. This matches the shared Rust
test `renders_no_text` in `crates/foundation/src/browser/dom.rs`.

### The method table

The `__impeccableDom` object is the rest of the file, lines 104 to 386. A few
representative methods show the shape:

```js
// browser-bundle/10-probe.js:104-128
const __impeccableDom = {
  document_element() { return __intern(document.documentElement); },
  body() { return __intern(document.body); },
  query_all(root, selector) {
    try {
      const scope = root ? __el(root) : document;
      return __ids_of(scope.querySelectorAll(selector));
    } catch { return [__SEL_ERR]; }
  },
  query_one(root, selector) {
    try {
      const scope = root ? __el(root) : document;
      return __intern(scope.querySelector(selector));
    } catch { return __SEL_ERR; }
  },
  inner_width() { return window.innerWidth; },
  inner_height() { return window.innerHeight; },
  scroll_x() { return window.scrollX; },
  scroll_y() { return window.scrollY; },
  hostname() { return location.hostname; },
  element_from_point(x, y) { return __intern(document.elementFromPoint(x, y)); },
  elements_from_point(x, y) {
    return typeof document.elementsFromPoint === 'function' ? __ids_of(document.elementsFromPoint(x, y)) : [];
  },
  css_escape(s) { return CSS.escape(s); },
```

The style and geometry methods all follow the same pattern. They resolve the
handle, read one live property, and return it:

```js
// browser-bundle/10-probe.js:267-295
  style(el, prop) {
    const v = __cs(el)[prop];
    return v == null ? '' : String(v);
  },
  pseudo_style(el, pseudo, prop) {
    let ps;
    try { ps = getComputedStyle(__el(el), pseudo); } catch { return undefined; }
    if (!ps) return undefined;
    const v = ps[prop];
    return v == null ? '' : String(v);
  },
  rect(el) {
    const node = __el(el);
    if (typeof node.getBoundingClientRect !== 'function') return [];
    return __rectArray(node.getBoundingClientRect());
  },
  client_width(el) { return __el(el).clientWidth; },
  client_height(el) { return __el(el).clientHeight; },
  client_left(el) { return __el(el).clientLeft; },
  scroll_width(el) { return __el(el).scrollWidth; },
  scroll_left(el) { return __el(el).scrollLeft; },
  scroll_height(el) { return __el(el).scrollHeight; },
  offset_width(el) { return __el(el).offsetWidth; },
  offset_height(el) { return __el(el).offsetHeight; },
  check_visibility(el) {
    const node = __el(el);
    if (typeof node.checkVisibility !== 'function') return -1;
    return node.checkVisibility({ checkOpacity: false, checkVisibilityCSS: true }) ? 1 : 0;
  },
```

The text-rect methods combine the walk with the eight-tuple format:

```js
// browser-bundle/10-probe.js:320-330
  // getDirectTextRect(el) from the JS driver: union of the client rects of
  // the element's non-blank direct text nodes.
  direct_text_rect(el) {
    const rects = __directTextRects(el);
    if (rects.length === 0) return [];
    const left = Math.min(...rects.map(r => r.left));
    const top = Math.min(...rects.map(r => r.top));
    const right = Math.max(...rects.map(r => r.right));
    const bottom = Math.max(...rects.map(r => r.bottom));
    return [left, top, right - left, bottom - top, top, right, bottom, left];
  },
```

Four methods delegate to helpers that live in `15-snapshot.js`, concatenated
after this file: `linked_stylesheet_text`, `text_wrap_pretty_supported`,
`document_font_faces`, `rendered_faces`, and `last_word_rects`. The probe
calls `__snapLinkedStylesheetText()`, `__snapTextWrapPrettySupported()`,
`__snapFontFaces()`, `__snapRenderedFaces()`, and `__snapLastWordRects()`.
Both routes read the same corpus this way. See `snapshot.md`.

## 4. Reproduce it

A minimal probe needs only the registry and the reads a check uses:

```js
// Reproduce a handle registry and a few probe reads in a page.
const els = [null];
const ids = new WeakMap();
const csCache = [null];
const intern = (el) => {
  if (!el) return 0;
  let id = ids.get(el);
  if (id === undefined) {
    id = els.length;
    els.push(el);
    csCache.push(null);
    ids.set(el, id);
  }
  return id;
};
const el = (id) => els[id] || null;
const cs = (id) => {
  let v = csCache[id];
  if (!v) { v = getComputedStyle(els[id]); csCache[id] = v; }
  return v;
};
const rectArray = (r) => [r.x, r.y, r.width, r.height, r.top, r.right, r.bottom, r.left];
const dom = {
  query_all: (root, sel) => {
    try { return [...(root ? el(root) : document).querySelectorAll(sel)].map(intern); }
    catch { return [0xFFFFFFFF]; }
  },
  rect: (id) => rectArray(el(id).getBoundingClientRect()),
  style: (id, prop) => String(cs(id)[prop] ?? ''),
  element_from_point: (x, y) => intern(document.elementFromPoint(x, y)),
  direct_text_rect: (id) => {
    const rects = [];
    for (const n of el(id).childNodes) {
      if (n.nodeType !== 3 || !(n.textContent || '').trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(n);
      for (const r of range.getClientRects()) if (r.width >= 1 && r.height >= 1) rects.push(r);
    }
    if (!rects.length) return [];
    const left = Math.min(...rects.map(r => r.left));
    const top = Math.min(...rects.map(r => r.top));
    const right = Math.max(...rects.map(r => r.right));
    const bottom = Math.max(...rects.map(r => r.bottom));
    return [left, top, right - left, bottom - top, top, right, bottom, left];
  },
};
// Use dom.query_all(0, '.card'), dom.rect(id), dom.style(id, 'display'), ...
```

Add one method per DOM read the check needs. The full `__impeccableDom` is
the complete list above.

## 5. Limits

- The probe needs a live page. It reads `document`, `window`, and
  `getComputedStyle`. It cannot run on an HTML file alone.
- It reads the top document. A cross-origin frame is not reached.
- It measures only. No thresholds, no rule names, no snippet strings live
  here.
- Selector errors collapse to one sentinel, `0xFFFFFFFF`. The probe does not
  carry the error message.
- The text walk does not merge rects into lines. The consumer must group
  them.

## 6. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/10-probe.js`.
