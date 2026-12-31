# Browser bundles

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> The browser-side bundle code comes from that source. The text is rewritten
> for a generic checks runner. Keep this notice in every derived file.

The browser bundle is the page-side JavaScript (JS) of the detector. It
measures and presents. It does not decide. Every rule decision is a call into
the WebAssembly (WASM) rule core built from the Rust `crates/core` crate.

The bundle is plain JS. It runs inside a page or inside the browser extension.
It has two consumers, which this directory calls the two routes.

## 1. The two routes

```mermaid
flowchart TD
    A[browser-bundle/*.js files] --> B{Which consumer}
    B -->|URL engine| C[crates/browser]
    B -->|standalone bundle| D[bundle builder]
    C --> E[embeds 05-natives.js and 15-snapshot.js only]
    E --> F[snapshot producer injected into the page]
    F --> G[no WASM runs in the page]
    D --> H[embeds every file with include_str]
    H --> I[concatenates in filename order with the WASM core]
    I --> J[in-page bundle plus extension pieces]
```

### Route 1: the Uniform Resource Locator (URL) engine (`crates/browser`)

This route embeds two files only: `05-natives.js` and `15-snapshot.js`. The
snapshot producer reads the page once and serializes it. No WASM runs in the
page. The engine also runs `05-natives.js` on every new document before the
page's own scripts, so the page cannot replace the built-ins the producer
uses. See `natives.md` and `snapshot.md`.

### Route 2: the standalone bundle builder

This route embeds every file in this directory with the Rust `include_str!`
macro. It concatenates them in filename order with the WASM rule core into one
in-page bundle, and writes the extension pieces under `extension/detector/`.
The concatenation order is the injection order below.

## 2. The injection model

The whole bundle is wrapped in one immediately invoked function expression
(IIFE). `00-header.js` opens it and `99-footer.js` closes it.

```js
// browser-bundle/00-header.js:12-13
(function () {
if (typeof window === 'undefined') return;
```

```js
// browser-bundle/99-footer.js:1
})();
```

The header guard exits when there is no `window`, so the bundle does nothing
in a Web Worker. The header comment names the usage:

- Load once with `<script src="detect-antipatterns-browser.js"></script>`.
- Run a new scan with `window.impeccableScan()`.

Page JS runs in the page's own world. A site may declare its own global `Map`
or assign `Array.from`. The page JS therefore names every built-in only
through the bindings `05-natives.js` declares. Any new built-in a file starts
using must go into that file's list.

## 3. The injection order

The bundle builder concatenates the files in filename order. The order is:

1. `00-header.js` — opens the IIFE and guards against a missing window.
2. `05-natives.js` — stashes the built-ins. Documented in `natives.md`.
3. `10-probe.js` — the Document Object Model (DOM) probe. Documented in
   `probe.md`.
4. `15-snapshot.js` — the page snapshot producer. Documented in
   `snapshot.md`.
5. `30-scan-common.js` — shared scan helpers. Documented in `scan.md`.
6. `35-visual.js` — the visual-contrast pass. Documented in `visual.md`.
7. `40-overlay.js` — the presentation layer. Documented in `overlay.md`.
8. `50-scan.js` — the in-page scan Application Programming Interface (API).
   Documented in `scan.md`.
9. `60-offscreen.js` — the extension's offscreen session. Documented in
   `offscreen.md`.
10. `99-footer.js` — closes the IIFE.

The order matters. Each file may call helpers declared by an earlier file.
For example, `10-probe.js` calls `__snapLinkedStylesheetText()` and
`__snapLastWordRects()`, which `15-snapshot.js` defines after it.

## 4. The file map

| File | Documents | Bundle source |
|---|---|---|
| `README.md` | This page: routes, injection, order. | `00-header.js`, `99-footer.js` |
| `natives.md` | The built-in capture and the stash. | `05-natives.js` |
| `probe.md` | The handle registry and the on-demand DOM API. | `10-probe.js` |
| `snapshot.md` | The snapshot producer and its fields. | `15-snapshot.js` |
| `visual.md` | The visual-contrast modes and IO adapter. | `35-visual.js`, `30-scan-common.js` |
| `scan.md` | The in-page scan API and the WASM bridge. | `50-scan.js` |
| `offscreen.md` | The offscreen session protocol. | `60-offscreen.js` |
| `overlay.md` | Outlines, labels, banner, spotlight, toggle. | `40-overlay.js` |
| `live.md` | The live driver and variant loop. | `skill/scripts/live-browser.js` and friends |

The remaining five files are each covered by their own file in this
directory. The first four stand on their own.

## 5. Reproduce it

To reproduce the bundle without the Impeccable build tool:

1. Write each bundle file in the source root, in the order above.
2. Concatenate them in filename order, header first and footer last.
3. Wrap the result in one script. The header and footer already supply the
   IIFE, so the concatenated text is the body.
4. Serve the result as a script tag in a page, or inject it over the Chrome
   DevTools Protocol (CDP) with `Runtime.evaluate`.
5. The rule decisions still need the WASM core. This directory documents the
   measurement half only. The core is built from `crates/core` and is not
   reproduced here.

The concatenation order is the contract. A new file must be added to the
bundle's concatenation list and to the same order here.

## 6. Limits

- This is measurement and presentation, not rule logic. A reader who needs
  the decisions must build or run the WASM core.
- The natives stash is page-visible. A page that declares its own global
  `let __impeccableNatives` can break the stash script.
- Prototype methods are not copied by the natives file. A page that rewrites
  `Map.prototype.set` is out of reach.
- The snapshot route needs a live page. It cannot read a page from its
  HyperText Markup Language (HTML) alone.
- A cross-origin frame is not read. The probe reads the top document only.

## 7. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/README.md`, `browser-bundle/00-header.js`,
`browser-bundle/99-footer.js`.
