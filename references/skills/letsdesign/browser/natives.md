# Natives: the built-in capture

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/05-natives.js`. Keep this notice in every derived
> file.

`05-natives.js` captures the JavaScript (JS) built-ins the page JS uses and
holds them where page script cannot replace them. It is the first file after
the header, so every later file reads built-ins through its bindings.

## 1. Where it runs

The file runs in the page's own world. There are two callers:

- The Uniform Resource Locator (URL) engine runs the file as a script on
  every new document before any page script. That run stashes what it built
  on `window.__impeccableNatives`, read-only and non-enumerable.
- The live `/detect.js` script tag runs the file inside the in-page bundle.
  It has no stash, so it uses the current globals as they are. Live mode sees
  the user's own app.

The extension does not ship this file. Its content scripts already have their
own globals, and in Firefox the `window` there is an Xray view of the page's
window. Built-ins built from that view throw.

## 2. Why the page can replace globals

A site may declare `var Map = ...` or assign `Array.from = ...`. The
Impeccable comment names a real case: `work24.go.kr` ships its own global
`Map`, which failed every capture with `states.set is not a function`.

The builder reaches every built-in through the global object `g`, never by
bare name. While it runs, the bare names are the `const` bindings at the end
of the file, which are not yet initialized. This is the central idea of the
file.

**Aha:** the `const` destructuring at the end shadows the globals for
everything after it in the same function scope. Every consumer of the file
provides that scope: the in-page bundle's immediately invoked function
expression (IIFE), the URL engine's wrapper, and its prelude. So the page
cannot touch the names the bundle uses.

## 3. The public Application Programming Interface (API) and data shape

The file declares one frozen object, `__impeccableNatives`, and then
destructures it into `const` bindings:

```text
Map, Set, WeakMap, WeakSet, Error, URL, Image, ResizeObserver, String,
Boolean, Array, Object, Number, Promise, JSON, Math, Reflect, CSS,
performance, getComputedStyle, matchMedia, setTimeout, clearTimeout,
requestAnimationFrame, parseFloat
```

The object has three kinds of value:

| Kind | Built-ins | Shape |
|---|---|---|
| Raw constructors | `Map`, `Set`, `WeakMap`, `WeakSet`, `Error`, `URL`, `Image`, `ResizeObserver`, `String`, `Boolean` | The native itself. `new` and `instanceof` work. |
| Callable facades | `Array`, `Object`, `Number`, `Promise` | A function that calls or constructs the native, with statics copied. |
| Namespaces | `JSON`, `Math`, `Reflect`, `CSS` | A frozen null-prototype object with statics copied and bound. |
| Page object | `performance` | The page's own Performance object. |
| Bound window functions | `getComputedStyle`, `matchMedia`, `setTimeout`, `clearTimeout`, `requestAnimationFrame` | The global function bound to the global object. |
| Bare global | `parseFloat` | The global function, which does not read `this`. |

## 4. How it works

The builder is one function, `__impeccableBuildNatives(g)`. It reads the
global object once and builds a frozen object.

```js
// browser-bundle/05-natives.js:41-101
function __impeccableBuildNatives(g) {
  const O = g.Object;
  const R = g.Reflect;
  const freeze = O.freeze;
  // Held now, so a page that later replaces `Reflect.construct` or
  // `Reflect.apply` on the shared object cannot reach the facades below.
  const construct = R.construct;
  const apply = R.apply;
  // Own properties of `owner`, functions bound to it (`Array.from` and
  // `Promise.resolve` read `this`), onto `target`.
  const copyStatics = (owner, target) => {
    if (owner == null) return target;
    for (const name of O.getOwnPropertyNames(owner)) {
      if (name === 'length' || name === 'name' || name === 'prototype' || name === 'caller' || name === 'arguments') continue;
      let value;
      try { value = owner[name]; } catch { continue; }
      O.defineProperty(target, name, {
        value: typeof value === 'function' ? R.apply(g.Function.prototype.bind, value, [owner]) : value,
        enumerable: false, writable: false, configurable: false,
      });
    }
    return target;
  };
  const namespace = (owner) => (owner == null ? owner : freeze(copyStatics(owner, O.create(null))));
  // A constructor whose statics the page JS reads: calls and `new` reach the
  // native, `instanceof` still works, the statics are the copies.
  const callable = (native) => {
    if (typeof native !== 'function') return native;
    const facade = function (...args) {
      return new.target ? construct(native, args) : apply(native, undefined, args);
    };
    O.defineProperty(facade, 'prototype', { value: native.prototype, writable: false });
    return freeze(copyStatics(native, facade));
  };
  const bound = (name) => {
    const fn = g[name];
    return typeof fn === 'function' ? R.apply(g.Function.prototype.bind, fn, [g]) : undefined;
  };
  return freeze({
    // Constructors used for `new` or calls only, and objects whose methods
    // live on their prototype: the natives themselves.
    Map: g.Map, Set: g.Set, WeakMap: g.WeakMap, WeakSet: g.WeakSet,
    Error: g.Error, URL: g.URL, Image: g.Image, ResizeObserver: g.ResizeObserver,
    String: g.String, Boolean: g.Boolean,
    // Constructors whose statics are read.
    Array: callable(g.Array), Object: callable(g.Object), Number: callable(g.Number),
    Promise: callable(g.Promise),
    // Namespaces.
    JSON: namespace(g.JSON), Math: namespace(g.Math), Reflect: namespace(g.Reflect),
    CSS: namespace(g.CSS),
    // The page's own Performance object: its methods (`now`,
    // `getEntriesByType`, ...) live on its prototype, like Map's.
    performance: g.performance,
    // Window functions.
    getComputedStyle: bound('getComputedStyle'), matchMedia: bound('matchMedia'),
    setTimeout: bound('setTimeout'), clearTimeout: bound('clearTimeout'),
    requestAnimationFrame: bound('requestAnimationFrame'),
    // Global functions that do not read `this`.
    parseFloat: g.parseFloat,
  });
}
```

The helpers do four jobs:

- `copyStatics(owner, target)` copies every own property of `owner` onto
  `target`. A function value is bound to `owner` first. All copies are
  non-enumerable, non-writable, and non-configurable.
- `namespace(owner)` is `copyStatics` onto a null-prototype object, then
  frozen. `JSON.stringify` and `Object.keys` are copied here so a later
  assignment to the shared object reaches nothing.
- `callable(native)` makes a facade. A plain call applies the native. A
  `new` call constructs it. `instanceof` still works because the facade's
  prototype is the native's prototype. Statics are copied.
- `bound(name)` binds a window function to the global object, so
  `getComputedStyle` does not lose its `this`.

The stash and the destructuring come after the builder:

```js
// browser-bundle/05-natives.js:103-127
const __impeccableNatives = (() => {
  const g = globalThis;
  try {
    const stash = g.__impeccableNatives;
    if (stash && typeof stash === 'object') return stash;
  } catch { /* fall through */ }
  try { return __impeccableBuildNatives(g); } catch { /* fall through */ }
  return {
    Map: g.Map, Set: g.Set, WeakMap: g.WeakMap, WeakSet: g.WeakSet,
    Error: g.Error, URL: g.URL, Image: g.Image, ResizeObserver: g.ResizeObserver,
    String: g.String, Boolean: g.Boolean, Array: g.Array, Object: g.Object,
    Number: g.Number, Promise: g.Promise, JSON: g.JSON, Math: g.Math,
    Reflect: g.Reflect, CSS: g.CSS, performance: g.performance,
    getComputedStyle: g.getComputedStyle, matchMedia: g.matchMedia,
    setTimeout: g.setTimeout, clearTimeout: g.clearTimeout,
    requestAnimationFrame: g.requestAnimationFrame, parseFloat: g.parseFloat,
  };
})();

const {
  Map, Set, WeakMap, WeakSet, Error, URL, Image, ResizeObserver, String, Boolean,
  Array, Object, Number, Promise, JSON, Math, Reflect, CSS, performance,
  getComputedStyle, matchMedia, setTimeout, clearTimeout, requestAnimationFrame,
  parseFloat,
} = __impeccableNatives;
```

The stash read has three stages:

1. Take the stash on `globalThis.__impeccableNatives` when one exists.
2. Build from the current globals.
3. Fall back to the bare globals, in case the builder throws.

Stage 3 is a last resort. It does not protect against a replaced global.

## 5. Reproduce it

The behavior is easy to reproduce in any page. Capture the built-ins before
the page replaces them:

```js
// Reproduce the natives stash in a page before its own scripts run.
function buildNatives(g) {
  const O = g.Object, R = g.Reflect;
  const copyStatics = (owner, target) => {
    for (const name of O.getOwnPropertyNames(owner)) {
      if (['length', 'name', 'prototype', 'caller', 'arguments'].includes(name)) continue;
      let value;
      try { value = owner[name]; } catch { continue; }
      O.defineProperty(target, name, {
        value: typeof value === 'function' ? R.apply(g.Function.prototype.bind, value, [owner]) : value,
        enumerable: false, writable: false, configurable: false,
      });
    }
    return target;
  };
  const namespace = (owner) => O.freeze(copyStatics(owner, O.create(null)));
  const callable = (native) => {
    const facade = function (...args) {
      return new.target ? R.construct(native, args) : R.apply(native, undefined, args);
    };
    O.defineProperty(facade, 'prototype', { value: native.prototype, writable: false });
    return O.freeze(copyStatics(native, facade));
  };
  return O.freeze({
    Map: g.Map, Set: g.Set, WeakMap: g.WeakMap, WeakSet: g.WeakSet,
    Error: g.Error, URL: g.URL, Image: g.Image, ResizeObserver: g.ResizeObserver,
    String: g.String, Boolean: g.Boolean,
    Array: callable(g.Array), Object: callable(g.Object), Number: callable(g.Number),
    Promise: callable(g.Promise),
    JSON: namespace(g.JSON), Math: namespace(g.Math), Reflect: namespace(g.Reflect),
    CSS: namespace(g.CSS),
    performance: g.performance,
    getComputedStyle: g.getComputedStyle.bind(g),
    matchMedia: g.matchMedia.bind(g),
    setTimeout: g.setTimeout.bind(g), clearTimeout: g.clearTimeout.bind(g),
    requestAnimationFrame: g.requestAnimationFrame.bind(g),
    parseFloat: g.parseFloat,
  });
}
const g = globalThis;
const stash = g.__impeccableNatives && typeof g.__impeccableNatives === 'object'
  ? g.__impeccableNatives
  : buildNatives(g);
Object.defineProperty(g, '__impeccableNatives', {
  value: stash, enumerable: false, writable: false, configurable: false,
});
// Use stash.Map, stash.Array.from, stash.getComputedStyle, ... from here on.
```

Run this in a prelude before the page's own scripts. In the live script tag
route, skip the stash write and use the globals as they are.

## 6. Limits

- Prototype methods are not copied. `Map.prototype.set` is shared with the
  page. A page that rewrites it is out of reach.
- `performance` is the page's own object. A page that assigns
  `performance.now` or patches `Performance.prototype` is not covered.
- The stash is page-visible. `Object.getOwnPropertyNames(window)` lists
  `__impeccableNatives` on every document the URL engine loads. A page that
  declares its own global `let __impeccableNatives` fails to load that script.
  Both cases are rare.
- Statics are copied at capture time. A later assignment to the shared object
  reaches nothing here, but the copy is a snapshot, not a live mirror.

## 7. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/05-natives.js`.
