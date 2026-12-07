> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# CDP: the browser driver

This file tells the checks runner how to drive a Chromium browser over the
Chrome DevTools Protocol (CDP), and how it takes the screenshots a design
check needs.

## Use it when

- The runner `detect` or `audit` verb scans a live page over a Uniform
  Resource Locator (URL) or an already running Chromium app.
- You debug, reimplement, or wire the browser surface of the runner.
- You need viewport, clip, full-page, stitched, or per-element screenshots for
  evidence.

## Do not use it when

- The target is a static HyperText Markup Language (HTML) or Cascading Style
  Sheets (CSS) file. Use the file route and the matching check file.
- The target is native. Use `ios.md` or `android.md`.
- You drive the live variant loop. Its element captures use an in-page library,
  not CDP. See [live-setup.md](live-setup.md) and the live-server note in
  section 9.
- You need the page snapshot probe. That is
  [../tools/inbrowser_extraction.md](../tools/inbrowser_extraction.md). This
  file is the driver procedure. That file is the page probe. This file does
  not repeat the probe's JavaScript Object Notation (JSON) schema.

## 1. The two browser routes

The runner has two browser routes. Keep them apart.

1. **The scan route.** The runner owns or attaches to a Chromium page, injects
   a plain JavaScript probe, reads the page, and takes screenshots over CDP.
   This file describes that route.
2. **The live route.** The runner starts a small local helper server and
   injects a script tag into the project's HTML entry. The in-page script
   captures element screenshots with `modern-screenshot`, a page-side library.
   It does not use CDP for those captures. See section 9.

```mermaid
flowchart LR
    R[Runner] -->|launch or attach| B[Chromium]
    B -->|CDP commands| P[Page target]
    R -->|inject probe| P
    P -->|JSON snapshot| R
    R -->|Page.captureScreenshot| I[Screenshot files]
    R -->|hit tests and pixel reads| P
```

## 2. Find the browser executable

A scan that launches a browser finds an installed Chromium browser. The
discovery order is:

| Step | Source |
|---|---|
| 1 | A runner-specific override environment variable (`IMPECCABLE_BROWSER`). |
| 2 | `PUPPETEER_EXECUTABLE_PATH`. |
| 3 | `CHROME_PATH`. |
| 4 | Standard install locations for Google Chrome, Chromium, Microsoft Edge, and Brave. |

An override that names a missing file is an error. It is not skipped. When no
browser is found, the scan reports the search list and stops.

### Standard install locations

The scan tests these paths, in this order, after the three environment
variables. It tests both roots for each bundle name.

macOS, under `/Applications` and `$HOME/Applications`:

| Browser | Bundle path |
|---|---|
| Google Chrome | `Google Chrome.app/Contents/MacOS/Google Chrome` |
| Google Chrome Canary | `Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary` |
| Chromium | `Chromium.app/Contents/MacOS/Chromium` |
| Microsoft Edge | `Microsoft Edge.app/Contents/MacOS/Microsoft Edge` |
| Brave | `Brave Browser.app/Contents/MacOS/Brave Browser` |

Windows, under `%ProgramFiles%`, `%ProgramFiles(x86)%`, and `%LOCALAPPDATA%`:

| Browser | Relative path |
|---|---|
| Google Chrome | `Google\Chrome\Application\chrome.exe` |
| Chromium | `Chromium\Application\chrome.exe` |
| Microsoft Edge | `Microsoft\Edge\Application\msedge.exe` |
| Brave | `BraveSoftware\Brave-Browser\Application\brave.exe` |

Linux, under every directory in `PATH`, then `/usr/bin`, `/usr/local/bin`,
`/snap/bin`, and `/opt/google/chrome`:

| Browser | Executable names |
|---|---|
| Google Chrome | `google-chrome`, `google-chrome-stable` |
| Chromium | `chromium`, `chromium-browser` |
| Microsoft Edge | `microsoft-edge`, `microsoft-edge-stable` |
| Brave | `brave-browser` |

Linux also tests three explicit paths: `/opt/google/chrome/chrome`,
`/opt/microsoft/msedge/msedge`, and `/opt/brave.com/brave/brave`.

## 3. Launch a browser

The runner launches the executable headless and waits for its DevTools
endpoint. The launch command uses these arguments:

- `--headless=new`, `--hide-scrollbars`, `--mute-audio`,
  `--disable-extensions`.
- `--force-color-profile=srgb`, so colours do not shift between profiles.
- `--remote-debugging-port=0`. Chromium picks a free port and prints it.
- `--user-data-dir=<fresh temporary profile>`. The profile is created empty,
  so a previous session's cookies or extensions do not leak in.
- One `--disable-features` list. Its complete value is:

  ```text
  --disable-features=Translate,AcceptCHFrame,MediaRouter,OptimizationHints,WebUIReloadButton,ProcessPerSiteUpToMainFrameThreshold,IsolateSandboxedIframes,DeviceBoundSessions
  ```

  `DeviceBoundSessions` is not optional. With that feature on, Chrome holds
  every request of a new profile until it has created and read the profile's
  bound-session store. That store comes after the cookie store and has no
  protocol call to wait on. On a busy disk the wait took more than 15
  seconds, out of the first navigation's timeout. A throwaway profile has no
  bound session to honour. The other entries match the list Puppeteer uses.

- `--no-sandbox` only when the caller asked for it.

Verified against: `crates/browser/src/cdp.rs` carries the list, and its unit
test `bound_sessions_are_off_in_the_only_feature_list` asserts that the
launcher passes one list and that the list contains `DeviceBoundSessions`.

The launcher reads the process error stream and waits for the line
`DevTools listening on <ws-url>`. That wait uses the launch timeout.

**Launch timeout: 30 seconds.** After the endpoint appears, the runner
connects the WebSocket and sends one `Storage.getCookies` call. A fresh
profile loads its cookie store on the first request that needs it. That load
can take many seconds. Warming it at launch moves the wait out of the first
navigation.

Every CDP command then runs under the **protocol timeout: 180 seconds**. A
command that does not answer in that time fails with a timeout message.

To close, the runner sends `Browser.close`, waits for exit, and removes the
temporary profile.

## 4. Attach to a running browser

To scan a page of an app that already runs (Electron, NW.js, CEF, WebView2),
the runner attaches to the app's DevTools endpoint. The command is:

```bash
"$LETS_DESIGN_RUNNER" detect --cdp 127.0.0.1:9222
```

The attach route:

1. Refuse any host that resolves to a non-loopback address. The route never
   attaches to a remote machine.
2. Send an HyperText Transfer Protocol (HTTP) GET to `/json/version`. The
   HTTP timeout is **5 seconds**.
3. Read `webSocketDebuggerUrl` and keep only the `/devtools/browser/<id>` path.
   Dial that WebSocket at the address the caller gave. The connect timeout is
   **10 seconds**.
4. Send `Target.getTargets`. Keep targets of type `page` whose URL does not
   start with `devtools://`.
5. Pick the page the caller named:
   - A page id wins. The id compare is case-insensitive.
   - Else a filter matches a page whose URL or title contains the filter,
     case-insensitive, or whose id equals the filter, case-insensitive.
   - A filter with exactly one match picks that page.
   - No filter picks the only page.
   - No match, several matches, or several pages with no filter is an error.
     The error lists each candidate as its URL, quoted title, and id, and asks
     for a `--target` that names one.
6. Send `Target.attachToTarget` with `flatten: true`.

Verified against: `crates/browser/tests/cdp_attach.rs` test
`attaches_scans_and_leaves_the_page_as_found` (two open pages make a bare
`--cdp` an error that lists both; a filter with no match errors; a filter and
an id each pick the fixture page).

### The attached page setup

`Browser::attach_page` does not own the target. It sends
`Target.attachToTarget` with `flatten: true`, reads the returned `sessionId`,
and builds a `Page` with `attached: true` and no default world. It then calls
`initialize_attached()` and closes the page if setup fails.

Three terms need definitions. An execution world is a separate JavaScript
global environment for one document. An isolated world has its own global
object, prototypes, and timers, so the page's scripts cannot see or replace
them. The isolated world also keeps the browser's original built-ins when the
app replaced its own. The `default_world` field holds the isolated world that
every evaluation uses. Flat mode (`flatten: true`) carries child-target
messages on the same WebSocket connection. The returned `sessionId` names this
page's session, and every later command for the page carries it, so commands
reach this page and not another target.

`initialize_attached()` enables only the domains the attach scan needs, in this
order:

1. `Page.enable`.
2. `Page.getFrameTree`. The method reads `frameTree`. A missing tree is the
   error `the page has no frame tree`. `handle_frame_tree` walks the tree,
   records each frame's `id` and `parent` in `Page::frames`, and sets
   `main_frame_id` to the root frame that has no parent. The method then sets
   the main frame's `loader_id` from `frameTree.frame.loaderId`. Later
   `Page.frameNavigated` events update each frame's `loader_id`.
3. `Runtime.enable`.
4. `Page.createIsolatedWorld`. The method `create_isolated_world` reads the
   main frame's `loader_id`, sends `Page.createIsolatedWorld` with `frameId`,
   `worldName: "impeccable-diagnostic-capture"`, and
   `grantUniveralAccess: false` (the field name is misspelled in the source).
   It reads `executionContextId`, looks up the context's `uniqueId` from the
   `Runtime.executionContextCreated` events, builds an `IsolatedWorld`, and
   calls `validate_world`.

`validate_world` checks that the session, main frame, loader id, and context
unique id still match. To get the current values, it first calls `pump_events`
to drain pending protocol events. It then compares the saved world against
`session_id`, `main_frame_id`, `frames[frame_id].loader_id`, and
`execution_contexts[context_id]`. A mismatch means the document changed, and
the evaluation fails with
`isolated capture context was destroyed or document changed`.

The attach path drops six calls, for three reasons. It does not send
`Page.addScriptToEvaluateOnNewDocument`, because the isolated world already has
untouched globals and needs no new-document prelude. It does not send
`Network.enable`, `Performance.enable`, or `Log.enable`, because the attach scan
does not collect response bodies, performance metrics, or page log entries. It
does not send `Target.setAutoAttach`, because the scan attaches only to the
chosen page and does not scan child targets. It does not send
`Page.setLifecycleEventsEnabled`, because the attach path never navigates or
waits for a load lifecycle. The owned-page setup, `initialize()`, sends all six.

A navigation ends the isolated world. The scan must not report on a document it
did not record, so the failure is deliberate. The person chose the page as
found, and a new document is not that page.

```rust
// crates/browser/src/cdp.rs:910-926
fn initialize_attached(&mut self) -> CdpResult<()> {
    self.send("Page.enable", json!({}))?;
    let tree = self.send("Page.getFrameTree", json!({}))?;
    let Some(ft) = tree.get("frameTree") else {
        return Err(CdpError::new("the page has no frame tree"));
    };
    self.handle_frame_tree(ft, None);
    let loader = ft.pointer("/frame/loaderId").and_then(Value::as_str).unwrap_or("").to_string();
    let main = self.main_frame_id.clone();
    if let Some(frame) = self.frames.get_mut(&main) {
        frame.loader_id = loader;
    }
    self.send("Runtime.enable", json!({}))?;
    let world = self.create_isolated_world()?;
    self.default_world = Some(world);
    Ok(())
}
```

Verified against: source revision `c4cd1924c`; `crates/browser/src/cdp.rs:910-926`;
`crates/browser/tests/cdp_attach.rs` tests
`an_attached_scan_reports_what_a_url_scan_reports` and
`attaches_scans_and_leaves_the_page_as_found`.

### The prepare and restore scripts

`PREPARE_JS` is not part of `initialize_attached()`. `attach::scan_target` calls
`browser.attach_page()`, then evaluates `PREPARE_JS`, then calls
`scan_attached()`, then evaluates `RESTORE_JS`, then detaches. `scan_attached`
reads the page's own viewport with `Page.getLayoutMetrics` (it never resizes),
turns consent and overlay hiding off with `keep_consent_banners: true` and
`keep_overlays: true` in `ScanOptions`, and calls the shared `scan_loaded` pass
list. `scan_loaded` is the same pass list the URL scan uses. The hiding stays off
because the person seeded the page state they want reviewed, and hiding part of
it would change what they see.

`PREPARE_JS` does two things. First, it installs a timer and animation-frame
shim. A window behind others or minimized is hidden: the browser pauses
`requestAnimationFrame` and throttles timers to one second or more. The shim
keeps a `MessageChannel` loop alive when `document.visibilityState` is
`hidden`, caps a frame wait at 100 milliseconds, and stops all callbacks when
`__impeccableAttachCancelled` is set. Second, it records the state the scan must
put back: `window.scrollX`, `window.scrollY`, every scroller that is off zero
with its `scrollTop` and `scrollLeft` (open shadow roots included), and whether
the pixel pass's `#impeccable-visual-contrast-hide-style` element already
existed.

`RESTORE_JS` sets `__impeccableAttachCancelled`, restores every recorded
scroller and the window, returns a scroller the scan moved from 0 to 0, plays
again each video the pixel pass paused (unless it ended or left the document),
removes the hide style only when the scan added it, and deletes the scan's
globals. The marker attributes it removes are
`data-impeccable-visual-contrast-target` and `data-impeccable-bgclip-text`. The
globals it deletes are `__impeccableSnapshot`, `__impCap`, `__impIO`,
`__impeccableContrastRestore`, `__impeccableVisualScrollSaved`,
`__impeccablePausedMedia`, and `__impeccableAttach`. The video state is the set
of videos the pixel pass paused; a video the page had already paused stays
paused.

Verified against: source revision `c4cd1924c`;
`crates/browser/src/attach.rs:408-412` and `crates/browser/src/attach.rs:259-330`;
`crates/browser/tests/cdp_attach.rs` tests `a_hidden_page_still_scans` and
`work_left_running_stops_when_the_page_is_restored`.

An attached page is someone else's window. The scan must not change it:

- It never launches or closes the browser.
- It never navigates, reloads, or resizes.
- Screenshots never resize the view and never use `captureBeyondViewport`
  beyond what is on screen. The attach scan takes no full-page image and no
  element shots. It records findings and notes only. Its screenshots come
  from the visual-contrast pixel reads.
- A clipped screenshot of an attached page runs under the
  **attached-screenshot timeout: 15 seconds**. A hidden window paints no
  frames and would otherwise hold the scan for the full protocol timeout.
- Closing the page detaches it instead of closing the target.
- Consent and overlay hiding stay off. The person seeded the state they want
  reviewed.

The attached scan puts back what it changes. "The prepare and restore scripts"
above lists the exact state. Restoring first cancels the scan's waits, so page
work an evaluation left running cannot move the page again. If the page cannot
be put back, the scan fails and says so.

## 5. Open a page and set up the domains

For a launched browser, the runner creates a page and applies the setup. The
sequence:

1. `Target.createTarget` with `url: "about:blank"`.
2. `Target.attachToTarget` with `flatten: true`.
3. `Page.enable`.
4. `Page.getFrameTree`. This records the main frame and its children.
5. `Page.setLifecycleEventsEnabled` with `enabled: true`.
6. `Page.addScriptToEvaluateOnNewDocument`. The source is the natives prelude.
   It stashes the real built-ins before page script can replace them. The
   source follows.
7. `Runtime.enable`.
8. `Network.enable`.
9. `Performance.enable`.
10. `Log.enable`.
11. `Target.setAutoAttach` with `autoAttach: true`,
    `waitForDebuggerOnStart: true`, `flatten: true`.

The auto-attach covers out-of-process iframes and workers. Each new target gets
`Page.enable`, `Page.setLifecycleEventsEnabled`, `Runtime.enable`, and
`Network.enable`, then `Runtime.runIfWaitingForDebugger`.

### The natives prelude

The prelude runs in the page's own world before any page script. It builds the
built-ins from the untouched globals and stashes them on
`window.__impeccableNatives`. The stash is non-enumerable, read-only, and
non-configurable. A page that declares its own global `Map`, or that
reassigns `Array.from`, cannot reach the capture.

```rust
// crates/browser/src/cdp.rs:2562-2597
pub const NATIVES_JS: &str = include_str!("../../../browser-bundle/05-natives.js");

pub fn natives_prelude_script() -> String {
    format!(
        "(function(){{\n{NATIVES_JS}\ntry {{ Reflect.defineProperty(window, '__impeccableNatives', {{ value: __impeccableNatives, enumerable: false, writable: false, configurable: false }}); }} catch (e) {{}}\n}})()"
    )
}

pub const NATIVE_NAMES: &[&str] = &[
    "Map", "Set", "WeakMap", "WeakSet", "Error", "URL", "Image", "ResizeObserver", "String",
    "Boolean", "Array", "Object", "Number", "Promise", "JSON", "Math", "Reflect", "CSS",
    "performance", "getComputedStyle", "matchMedia", "setTimeout", "clearTimeout",
    "requestAnimationFrame", "parseFloat",
];
```

The builder copies the statics the page reads, and keeps the native
constructors and prototypes. It holds `Reflect.construct` and `Reflect.apply`
before page script can replace them. The builder reaches every built-in
through `g`, never by bare name, because the bare names are the destructured
`const`s and are not initialized yet.

```js
// browser-bundle/05-natives.js
function __impeccableBuildNatives(g) {
  const O = g.Object;
  const R = g.Reflect;
  const freeze = O.freeze;
  const construct = R.construct;
  const apply = R.apply;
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
    Map: g.Map, Set: g.Set, WeakMap: g.WeakMap, WeakSet: g.WeakSet,
    Error: g.Error, URL: g.URL, Image: g.Image, ResizeObserver: g.ResizeObserver,
    String: g.String, Boolean: g.Boolean,
    Array: callable(g.Array), Object: callable(g.Object), Number: callable(g.Number),
    Promise: callable(g.Promise),
    JSON: namespace(g.JSON), Math: namespace(g.Math), Reflect: namespace(g.Reflect),
    CSS: namespace(g.CSS),
    performance: g.performance,
    getComputedStyle: bound('getComputedStyle'), matchMedia: bound('matchMedia'),
    setTimeout: bound('setTimeout'), clearTimeout: bound('clearTimeout'),
    requestAnimationFrame: bound('requestAnimationFrame'),
    parseFloat: g.parseFloat,
  });
}
```

The last lines of `05-natives.js` take the stash when it exists, else build it,
else fall back to the current globals, and destructure the names:

```js
// browser-bundle/05-natives.js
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

`__impeccableBuildNatives` copies the statics of `Array`, `Object`, `Number`,
`Promise`, `JSON`, `Math`, `Reflect`, and `CSS` at capture time. It binds
`getComputedStyle`, `matchMedia`, `setTimeout`, `clearTimeout`, and
`requestAnimationFrame` to `globalThis`. It holds `Reflect.construct` and
`Reflect.apply` before page script can replace them. The full body is
`browser-bundle/05-natives.js`.

Verified against: `crates/browser/tests/page_globals.rs` test
`page_replaced_builtins_do_not_change_the_capture` and test
`page_replaced_builtins_do_not_change_the_scan` (a page that replaces every
listed built-in and the `Reflect` statics captures byte for byte like the
benign page), and the `crates/browser/src/cdp.rs` unit test
`native_names_match_the_natives_file` (the names and their order match the
destructure in `05-natives.js`).

## 6. Set the capture environment

Set the environment before navigation. A later change would trigger another
layout.

**Viewport.** `Emulation.setDeviceMetricsOverride` with:

- `mobile: false`
- `width` and `height`, in CSS pixels
- `deviceScaleFactor: 1`, so one CSS pixel is one image pixel
- `screenOrientation: { "angle": 0, "type": "portraitPrimary" }`

**Touch.** `Emulation.setTouchEmulationEnabled` with `enabled: false`.

**Reduced motion.** `Emulation.setEmulatedMedia` with the feature
`prefers-reduced-motion`, value `reduce` or `no-preference`. This is an
explicit preference. It is never injected as page CSS.

**Transparent background.** `Emulation.setDefaultBackgroundColorOverride` with
an alpha of 0. Use this only when a component's own paint must keep its
transparency.

**Pinned clock.** `Page.addScriptToEvaluateOnNewDocument` with the Date proxy
script below. It pins `new Date()`, `Date()`, `Date.now()`, and an
argument-less `Intl.DateTimeFormat` `format` and `formatToParts` to one start
instant. The clock then advances in real time. A page that renders the current
time or day renders the same state in every capture pinned to the same
instant, while code that measures elapsed time still sees time pass. Call it
before navigation. The epoch is floored to whole milliseconds.

```rust
// crates/browser/src/cdp.rs:2610-2620
pub fn pinned_clock_script(epoch_ms: f64) -> String {
    format!(r#"(()=>{{const T={epoch},P=performance.now(),N=Date;const now=()=>Math.floor(T+performance.now()-P);
const D=new Proxy(N,{{construct(t,a,nt){{return Reflect.construct(N,a.length?a:[now()],nt)}},apply(){{return new N(now()).toString()}},get(t,k,r){{return k==="now"?now:Reflect.get(t,k,r)}}}});
Object.defineProperty(globalThis,"Date",{{value:D,writable:true,configurable:true,enumerable:false}});
Object.defineProperty(N.prototype,"constructor",{{value:D,writable:true,configurable:true,enumerable:false}});
const F=Intl.DateTimeFormat.prototype,g=Object.getOwnPropertyDescriptor(F,"format").get,p=F.formatToParts;
Object.defineProperty(F,"format",{{configurable:true,get(){{const f=g.call(this);return d=>f(d===undefined?now():d)}}}});
F.formatToParts=function(d){{return p.call(this,d===undefined?now():d)}};}})()"#, epoch = epoch_ms.floor() as i64)
}
```

A `new Date(...)` call with arguments passes them through. A `Date(...)` call
returns `new Date(now).toString()`. A `Date.now()` call returns `now`. Other
property reads go to the real `Date`. The proxy is the global `Date` and the
prototype `constructor`.

Verified against: `crates/browser/src/cdp.rs` carries the exact script and
its caller `Page::pin_clock` (`crates/browser/src/cdp.rs:1267-1273`). No test
runs the pinned clock; the source defines it.


## 7. Navigate and wait

Navigation is `Page.navigate` with `url` and the main `frameId`. The
`waitUntil` names map to lifecycle events:

| Name | Lifecycle event |
|---|---|
| `load` | `load` |
| `domcontentloaded` | `DOMContentLoaded` |
| `networkidle0` | `networkIdle` |
| `networkidle2` | `networkAlmostIdle` |

The wait works like this:

1. Record the current loader id and clear the navigation flags.
2. Send `Page.navigate` and read its reply. A non-empty `errorText` other than
   `net::ERR_HTTP_RESPONSE_CODE_FAILURE` fails the navigation.
3. Track events as they arrive:
   - `Page.lifecycleEvent` `init` clears the frame's lifecycle set and records
     the new loader id.
   - Each later `Page.lifecycleEvent` inserts its name.
   - `Page.frameStartedLoading` and `Page.frameStoppedLoading` mark loading
     state. `Page.frameStoppedLoading` also inserts `DOMContentLoaded` and
     `load`.
   - `Page.frameNavigated` handles a cross-process frame swap.
   - `Page.navigatedWithinDocument` marks a same-document navigation.
4. Wait until the expected lifecycle event is present on the main frame and on
   every child frame that started loading.
5. Then require the document condition. A fresh navigation needs the loader id
   to change or the frame to swap. A same-document navigation counts when the
   flag was set.

The navigation runs under a deadline the caller passes. A navigation timeout
reports the deadline in milliseconds.

The scan also records the uncaught page errors that arrive as
`Runtime.exceptionThrown` events, deduplicated and cut to a short first line,
with the script position. A production React invariant is decoded to its
message. A page that throws without end keeps only the first 50 distinct
errors.

### Page-error normalization

Each `Runtime.exceptionThrown` event carries `exceptionDetails`. The scan keeps
two fields for one error:

- `message`: the result of `page_error_message(details)`.
- `source`: the result of `page_error_source(details)`, the script position, or
  null when there is no named script and no stack frame.

The line has one of two shapes. When the event carries an `exception`
object, or when `exceptionDetails.text` starts with a marker, the line is a
marker, one space, and a body. The marker comes from the start of
`exceptionDetails.text`. A text that starts with `Uncaught (in promise)` uses
that longer marker. Every other text uses `Uncaught`. A text with no
`exception` object and no marker is the capped first line alone.

Which field supplies the type is a set of conditions, not one fixed field:

| Throw shape | Type source | Separator |
|---|---|---|
| Error object (`type: "object"`, `subtype: "error"`), description first line is empty | `exception.className`, alone | None |
| Error object, description first line is non-empty, and the class is empty or the line names a type | The first line. Its leading token is the type when the line names one | The line's own separator, if any |
| Error object, description first line is non-empty, the class is non-empty, and the line names no type | `exception.className`, before the line | Colon and space |
| Plain object or class instance (`type: "object"`, no `subtype`), with a preview | `exception.className`, or `Object`, in the preview label | None |
| Throw with no `exception` object | `exceptionDetails.text`, after the marker | The text's own separator, if any |
| Primitive | No type field | None |

The body source follows the shape. For an Error, the body is the first line of
`exception.description`, or `exception.className` when that line is empty. For
a plain object or class instance with a preview, the body is the rendered
preview. For a primitive, the body is `String(value)`. For a throw with no
exception object, the body is the first line of `exceptionDetails.text` after
the marker and one space, when the text has a marker and a space. Otherwise
the whole first line is the body.

A line names a type when two conditions hold. The line is the first line,
trimmed. Its leading run of Unicode alphanumeric, `_`, or `$` characters is
non-empty and starts with a character that is not a digit in the range 0
through 9. The next character is absent or a colon. This rule is
`names_a_type`. The leading token excludes the colon.

The body is cut to **160** characters, counted as Unicode characters, not
bytes, with no ellipsis. The cut does not cut a detected type. It applies to
the body after the type and its separator, so the type and the separator do
not count toward the 160. An error with no type is cut from its first
character. A body that is empty returns an empty string, and the handler drops
that message. The message of a decoded React invariant is added after this
cut, so that message is never cut.

A thrown plain object or class instance uses `exception.preview` when it
exists. The shape is `Class {name: value, name: value, ...}`:

- The class is `exception.className` when it is non-empty, else `Object`.
- The properties run in `preview.properties` array order. The code does not
  sort them.
- The separator between properties is a comma and one space.
- A string value is JSON-quoted and escaped.
- `undefined` prints `undefined`.
- Another value with an empty `value` prints its `type`.
- Another value prints its raw `value` string.
- Nesting is one level. A nested object prints its preview text or type, for
  example `Object`. The code does not descend into it.
- `preview.overflow: true` adds an ellipsis part `...` after the properties.
  A comma and one space separate it from the property before it.
- A preview with no `properties` array is not used. The message falls back to
  the description path.

| Input | Output |
|---|---|
| Error: `text: "Uncaught"`, `className: "ReferenceError"`, `description: "ReferenceError: jQuery is not defined\n    at ..."` | `Uncaught ReferenceError: jQuery is not defined` |
| Syntax error: `text: "Uncaught"`, `className: "SyntaxError"`, `description: "SyntaxError: Unexpected token '}'"` | `Uncaught SyntaxError: Unexpected token '}'` |
| Thrown object: `text: "Uncaught"`, `className: "ApiError"`, `description: "ApiError"`, preview with `status: 500`, `body: Object`, `cause: undefined`, `overflow: true` | `Uncaught ApiError {status: 500, body: Object, cause: undefined, ...}` |

The deduplication key is `page_error_key(message)`. The key changes the
`Uncaught (in promise)` prefix to `Uncaught` and keeps the rest. The source is
not part of the key. A throw that reports both synchronously and as an
unhandled rejection therefore has one key, and the scan keeps the first
report. An empty message is dropped. The list keeps at most **50** distinct
errors. A later distinct error is dropped; the scan continues.

The script position reads `exceptionDetails`. It uses the top stack frame when
that frame names a script. It uses the details' own `url`, `lineNumber`, and
`columnNumber` when the top frame has no URL and the details name a script; a
syntax error has no stack and takes this path. It uses the top frame with the
URL `<anonymous>` when neither the top frame nor the details names a script.
When there is neither a frame nor a script, `source` is null. A URL past
**160** characters is cut to 160 characters and followed by `...`.

The position format is:

- `at <function>, <URL>:<line>:<column>` when the frame names a function.
- `at <URL>:<line>:<column>` when the function name is empty.

The Chrome DevTools Protocol (CDP) counts lines and columns from 0. The scan
adds 1 to each, so the position counts from 1 the way an editor does. A
missing or negative value reads 0 before the add, so it prints as 1.

Verified against: `crates/browser/src/cdp.rs` (the `Runtime.exceptionThrown`
handler at `crates/browser/src/cdp.rs:1084-1110`, `page_error_message`,
`page_error_key`, `first_line`, `cap_message`, and `page_error_source`) and the
`crates/browser/src/cdp.rs` unit tests
`page_error_message_names_the_type_on_every_path` (the first-line split, the
160 cut after the type, and the empty message),
`page_error_names_a_thrown_object_by_its_preview`,
`a_throw_reported_sync_and_in_promise_has_one_key` (the key),
`page_error_source_is_the_top_frame_or_the_script_position` (both formats, the
0-based to 1-based add, `<anonymous>`, and the 160-character URL cut), and
`a_page_that_throws_without_end_keeps_its_first_errors` (the 50 cap). The
`crates/browser/tests/evidence_findings.rs` tests
`script_errors_name_the_thrown_value_and_where_it_was_thrown` and
`one_throw_reported_sync_and_in_promise_reports_once` pin the same rules through
the finding snippet. The marker source, the type precedence table,
`names_a_type`, the preview shape, and the three examples are verified
against `crates/browser/src/cdp.rs:1913-1935`, `:1987-2013`, `:2015-2033`,
`:2047-2081`, `:2083-2093`, `:2095-2122`, `:2166-2236`, `:2267-2306`, and
`:2308-2361`, and `crates/browser/tests/evidence_findings.rs:164-194`.

### React invariant decoding

A production React build throws a message like
`Minified React error #418; visit <url> for the full message ...`. The scan
finds the marker `Minified React error #`, reads the decimal digits after it,
and looks the number up in this table. It replaces the text after the number
with `: <message>`, but only when the tail is empty or starts with `; visit `.
The number is kept. The message is added after the 160-character first-line
cut, so the message is never cut. An unknown number, an empty tail that does
not match, and any other text stay as they were.

| Code | Message |
|---|---|
| 31 | Objects are not valid as a React child. |
| 130 | Element type is invalid: expected a string (for built-in components) or a class/function (for composite components). |
| 185 | Maximum update depth exceeded. |
| 300 | Rendered fewer hooks than expected. This may be caused by an accidental early return statement. |
| 301 | Too many re-renders. React limits the number of renders to prevent an infinite loop. |
| 310 | Rendered more hooks than during the previous render. |
| 321 | Invalid hook call. Hooks can only be called inside of the body of a function component. |
| 418 | Hydration failed because the initial UI does not match what was rendered on the server. |
| 419 | The server could not finish this Suspense boundary, likely due to an error during server rendering. Switched to client rendering. |
| 421 | This Suspense boundary received an update before it finished hydrating. |
| 422 | There was an error while hydrating this Suspense boundary. Switched to client rendering. |
| 423 | There was an error while hydrating. Because the error happened outside of a Suspense boundary, the entire root will switch to client rendering. |
| 425 | Text content does not match server-rendered HTML. |
| 426 | A component suspended while responding to synchronous input. |

```rust
// crates/browser/src/cdp.rs:1966-1984
pub fn decode_react_invariant(message: &str) -> String {
    const MARK: &str = "Minified React error #";
    let Some(at) = message.find(MARK) else {
        return message.to_string();
    };
    let rest = &message[at + MARK.len()..];
    let digits_len = rest.bytes().take_while(u8::is_ascii_digit).count();
    let Ok(code) = rest[..digits_len].parse::<u32>() else {
        return message.to_string();
    };
    let Some((_, text)) = REACT_INVARIANTS.iter().find(|(c, _)| *c == code) else {
        return message.to_string();
    };
    let tail = &rest[digits_len..];
    if !(tail.is_empty() || tail.starts_with("; visit ")) {
        return message.to_string();
    }
    format!("{}: {text}", &message[..at + MARK.len() + digits_len])
}
```

Verified against: `crates/browser/src/cdp.rs` unit test
`a_react_invariant_reads_as_its_message` (React 18 and React 19 URL forms, an
unknown number, and text that only contains the marker), and
`crates/browser/tests/evidence_findings.rs` test
`a_production_react_invariant_reads_as_its_message` (the decoded message keeps
its source position).


## 8. Inject the probe

The probe is one plain JavaScript file. The runner injects it after the page
loads, through `Runtime.evaluate`. The expression checks for an existing
`window.__impeccableSnapshot` and returns early when it is there, so the
injection is idempotent.

The scan does not call `Page.setBypassCSP`. The Content Security Policy (CSP)
stays enforced. `Runtime.evaluate` is not subject to the page's CSP, so the
capture works under a strict CSP, and a blocked inline script stays blocked.
No WebAssembly (WASM) module is compiled next to the page. That is the whole
reason the rules run in the runner process over a snapshot, not in the page.

The natives prelude runs on every document before page script, from the
new-document list in section 5. The probe reaches the real `Map`, `Set`,
`Promise`, and the other built-ins even when the page replaced a global.

For an attached page, every evaluation runs in an isolated world created with
`Page.createIsolatedWorld` with `grantUniveralAccess: false`. The page's
scripts never see the scan's globals, and the scan reads the untouched
built-ins whatever the app did to its own. The isolated world also carries
the timer shim that `PREPARE_JS` installs
(`crates/browser/src/attach.rs`), so a hidden window that throttles timers
and pauses `requestAnimationFrame` cannot stall the scan's waits. Before each
evaluation, `validate_world` drains pending protocol events, then compares the
saved session, main frame, loader id, and context unique id with the current
values. A mismatch fails the evaluation with
`isolated capture context was destroyed or document changed`. Section 4 gives
the full setup order.

The shim replaces `setTimeout`, `clearTimeout`, and `requestAnimationFrame`
on the isolated world's `globalThis` only. The page's own globals stay
unchanged. While the document is hidden, `setTimeout` waits with a chain of
message tasks: a `MessageChannel` port posts a zero message to itself until
`performance.now()` reaches the deadline. When the document becomes visible,
the rest of the wait goes to the native `setTimeout`. In a visible document,
`setTimeout` calls the native one at once. `clearTimeout` deletes the live
entry and clears a native handle when one exists. `requestAnimationFrame`
calls the native frame callback and a 100 millisecond `setTimeout`, and
whichever fires first runs the callback once. After `RESTORE_JS` sets
`__impeccableAttachCancelled`, neither timer calls back, so a page-side pass
that outlived its wait stops at its next wait. A navigation ends that world,
and the next evaluation fails instead of reading the new document.

Verified against: `crates/browser/src/attach.rs` (`PREPARE_JS`, `RESTORE_JS`)
and `crates/browser/tests/cdp_attach.rs` tests `a_hidden_page_still_scans`
(the page stays hidden and the scan still finishes) and
`work_left_running_stops_when_the_page_is_restored` (the cancel flag stops a
running sweep).

The probe returns one JSON object. The runner reads elements, styles, geometry,
text, animation, media, and document facts from it. The schema is in
[../tools/inbrowser_extraction.md](../tools/inbrowser_extraction.md).

Two questions a snapshot cannot answer from its still picture. The probe keeps
handles to the live elements for them:

- **Hit tests.** Which element is on top at a point. The runner asks
  `document.elementFromPoint` and `document.elementsFromPoint`.
- **Visual input and output.** Image pixels and canvas pixels. The runner asks
  `loadImage` and `readPixel`. A cross-origin image without Cross-Origin
  Resource Sharing (CORS) permission fails, and the failure is reported.

## 9. The live server and writeback

The live route is a separate surface. It is listed here only to bound the CDP
route. The runner `live` verb starts a local helper server and injects a
`live.js` script tag into the project's HTML entry.

The endpoints the browser surface uses:

| Endpoint | Purpose |
|---|---|
| `/live.js` | The in-page element picker and variant cycling script. |
| `/modern-screenshot.js` | The in-page capture library. |
| `/events` | Server-Sent Events (SSE) to the browser, and POST back from the browser. |
| `/annotation` | POST a raw image in Portable Network Graphics (PNG) format to stage a variant screenshot. |
| `/manual-edit-stash` | Stage browser copy edits. |
| `/manual-edit-commit` | Apply staged browser copy edits. |
| `/manual-edit-discard` | Discard staged browser copy edits. |
| `/source` | Read a raw source file when hot reload is absent. |

The writeback path: the browser stages copy edits, and the commit writes them
back to the source files. The apply step refuses generated files and files
that `git check-ignore` names. This is the live route's own loop. It is not
part of the CDP scan procedure, and it does not change how the scan takes
screenshots.

## 10. Take the screenshots

All screenshots use `Page.captureScreenshot` with `fromSurface: true`. The
method and the parameters differ by shot kind.

### 10.1 Viewport shot

One capture of what is visible now. Parameters:

- `format: "png"`
- `captureBeyondViewport: false`
- no clip

Use it for an observation that must not trigger responsive source selection,
and for each tile of a stitched capture.

### 10.2 Clipped shot

One capture of a rectangle. Parameters:

- `format: "png"`
- `clip: { "x", "y", "width", "height", "scale": 1 }`
- `captureBeyondViewport: true` on an owned page, `false` on an attached page

A beyond-viewport capture lays the page out at the size of the clip for the
shot. On an attached page that would resize someone else's window, so the
clip reads what is on screen instead. A negative width or height is
normalized: the rectangle is flipped to positive and the origin moves. The
values are rounded. On an attached page the shot runs under the
attached-screenshot timeout of 15 seconds. An attached page takes no
full-page evidence shot and no element shot. Its screenshots come from the
visual-contrast pixel reads.

A Joint Photographic Experts Group (JPEG) clip variant exists with a
`quality` value, clamped to at most 100.

### 10.3 Full-page shot with captureBeyondViewport

One JPEG of the document past the viewport. Parameters:

- `format: "jpeg"`, `quality` (default **82**)
- `clip` at the capture origin, the capture width, and the capture height
- `captureBeyondViewport: true`

The capture width is the document's scroll width, at least the viewport and at
most **4096 CSS pixels** (`MAX_SCREENSHOT_WIDTH`). The capture height is the
document height, cut at a cap (default **12000 CSS pixels**). A flagged
element past the cut or past the right edge gets its own element shot.

This is right for most pages and wrong for four kinds:

1. The page scrolls inside an element. The document is one viewport tall, so
   everything below the fold comes out blank.
2. Content renders only once it is scrolled to, such as a virtualized feed.
   The rows past the viewport do not exist at scroll 0.
3. Content is wider than the viewport. A cut at the viewport width leaves the
   overflow out.
4. The page's script answers the capture's resize. The image shows a layout the
   rectangles were not measured in.

The first is found from the page's geometry and captured by stitching. The
second is found from the image: a uniform blank band taller than two viewports
is recaptured by stitching, and the stitched image is kept when it holds more.
The third captures the scroll width. The fourth is found by measuring a sample
of layout boxes before and after the capture, and stitched once the page has
settled.

**The capture origin.** The capture origin is the document x of the full-page
image's left edge. `Geometry::capture_origin_x()` computes it. `document_width`
is the document's scroll width. `viewport_width` is the page's viewport width.

- `scroll_origin_x` is the furthest left the document scrolls. It is 0, or a
  negative value on a page that scrolls from the right. The probe runs only
  when `scrollWidth > clientWidth + 1`. It scrolls to `-scrollWidth`, records
  `min(0, scrollX)`, and restores the scroll. Otherwise `scroll_origin_x` is
  0.
- `capture_width` is
  `round(max(viewport_width, min(document_width, MAX_SCREENSHOT_WIDTH)))`.
  `MAX_SCREENSHOT_WIDTH` is **4096**.
- When `scroll_origin_x >= 0`, the capture origin is 0.
- Otherwise let `cut = max(round(document_width) - capture_width, 0)`. The
  capture origin is `min(scroll_origin_x + cut, 0)`. Without a cut it is
  `scroll_origin_x`. With a cut it moves right so the viewport stays in the
  image.

`capture_clip_x` is `capture_origin_x - scroll_origin_x`. It is the x value
for `Page.captureScreenshot`, because the clip's x 0 is the left edge of what
the document scrolls. `Screenshot.origin_x` records `capture_origin_x`. An
element's image x is its document x minus `origin_x`. The scroll origin is the
document x of the leftmost scroll position: 0 for a left-to-right page, or the
negative overflow edge for a page that scrolls from the right. The capture
starts at document y 0, so the y value needs no shift. An element's document x
is its rect's left value in document coordinates, with the scroll included.

The visual-contrast pass uses `scroll_origin_x` as its `origin_x`, because its
clip x 0 is the scroll origin.

**The attached-page restriction.** The contradiction is between the full-page
function's beyond-viewport description and the `captureBeyondViewport:
!self.attached` flag. The evidence path that calls `capture_full_page` and
`capture_element_shots` runs only for a URL scan of an owned page. The
`--cdp` attach path calls `scan_loaded` with no evidence, so it records
findings and notes only. It takes no full-page image and no element shots.
`capture_full_page` itself has no attached check; the restriction is at the
caller.

The guard in `Page::screenshot_clip` and `Page::screenshot_jpeg` still sends
`captureBeyondViewport: !self.attached`. The screenshots that an attached scan
does take come from the visual-contrast pixel reads. Those calls read the
visible surface; the engine does not lay the page out at the clip size. The
pixel pass scrolls a candidate into view when its clip is off screen, so the
read sees the candidate. Therefore `captureBeyondViewport` is false on an
attached page, and the full-page evidence shot is not part of that path.

The statement "the full-page shot paints the document past the viewport"
holds only for an owned page. The attach scan does not define a full-page
image. It returns findings and notes only.

Verified against: `crates/browser/src/fullpage.rs:149-175`, `:608-709`,
`:918-1045`, and `:1068-1184`; `crates/browser/src/cdp.rs:1692-1749` and
`:1759-1783`; `crates/browser/src/lib.rs:415-437` and `:1837-1856`;
`crates/browser/src/attach.rs:433-452`;
`crates/browser/src/screenshot_contrast.rs:448-501`;
`crates/browser/src/fullpage.rs:1440-1460` (tests);
`crates/browser/tests/fullpage_screenshot.rs:380-406`; and
`crates/browser/tests/cdp_attach.rs:291-304`.

**The blank band.** `longest_uniform_band` reads the full-page image row by
row. It returns the start and the length of the longest run of uniform rows.
The band can lie anywhere in the image. It does not have to touch the bottom
edge. A row is uniform when the luma spread of its samples is at most `6`
(`UNIFORM_ROW_SPREAD`). The row sample stride is `max(floor(width / 64), 1)`
pixels: the row samples x = 0, stride, 2 * stride, and so on, while the index
is below the width. Each sample luma is
`floor((299 R + 587 G + 114 B) / 1000)` in integer arithmetic, where R, G, and
B are the 8-bit channels. The luma spread of a row is the maximum sampled luma
minus the minimum sampled luma. A run starts at the first uniform row and
ends at the first non-uniform row, or at the image end. The first run of the
greatest length wins, because the length compare is strict.

Zero-sample row case: when the image width is 0, a row has no samples. The
function returns `(0, height)`, so the whole image is one band. When the width
is at least 1, the stride is at least 1, so every row has at least one sample.
A row with one sample has spread 0.

The pass runs only when the image is at least three viewports tall. A shorter
image keeps the beyond-viewport capture, and the band test does not run. Let
`blank` be the band length of the beyond-viewport image. Let `still_blank` be
the band length of the stitched image. When `blank <= 2 * viewport_height`,
the beyond-viewport image stands. Otherwise the engine stitches. When
`still_blank + viewport_height > blank`, the beyond-viewport image stands.
Otherwise the stitched image replaces it. Rows are image rows, and the scan
uses a device scale factor of 1, so one image row is one CSS pixel.
`viewport_height` is in the same pixels.

Verified against: `crates/browser/src/fullpage.rs` unit tests
`a_blank_tail_is_the_longest_uniform_band`,
`a_flat_colour_band_counts_whatever_its_colour`,
`content_everywhere_has_no_band`, and `jpeg_round_trip_keeps_a_band`. The
`6` spread is `UNIFORM_ROW_SPREAD`, and the `2 * viewport height` gate is in
`crates/browser/src/fullpage.rs:683-699`. No test pins the row stride or the
luma coefficients; the source defines them. The zero-sample rule and the
band comparisons are verified against `crates/browser/src/fullpage.rs:57-58`,
`:827-863`, and `:1331-1356` (tests), and
`crates/browser/tests/fullpage_screenshot.rs:111-128`.

**The resize sample.** The sample is a 6 by 6 grid of viewport points. At each
point `(vw * (i + 0.5) / 6, vh * (j + 0.5) / 6)` for `i` and `j` from 0 to 5,
the probe reads `document.elementFromPoint`. It keeps each `HTMLElement` other
than `body` and `documentElement`, deduplicated in a `Set`, so the sample holds
at most 36 elements. The probe measures each box as `[left, top, width,
height]` from `offsetLeft`, `offsetTop`, `offsetWidth`, and `offsetHeight` up
the `offsetParent` chain. A transform therefore does not move the box; only
layout does. A box whose element left the document measures as null.

A box moved when it was measured both times and its left edge or width changed
by 2 pixels or more. Only the horizontal geometry counts, because an image
that loads during the capture pushes content down without a layout change.
`layout_moved` is true when at least 2 boxes moved and the moved count is at
least a quarter of the boxes measured both times. The page then settles when
every box that moved is back to less than 2 pixels from its before left edge
and width in each of the last two measures, with at least 2 measures. The
probe measures every 100 milliseconds and gives up after 2 seconds. A settled
page is stitched. An unsettled page keeps the beyond-viewport capture.

Verified against: `crates/browser/tests/fullpage_screenshot.rs` tests
`a_page_that_relays_itself_for_the_capture_is_stitched`,
`a_page_that_never_stops_moving_keeps_its_beyond_viewport_capture`, and
`a_page_that_only_slides_keeps_its_beyond_viewport_capture`, plus the
`crates/browser/src/fullpage.rs` unit tests
`a_layout_moved_when_a_quarter_of_the_sample_shifted_sideways`,
`a_page_has_settled_when_two_measures_in_a_row_match`, and
`only_the_boxes_that_moved_at_the_capture_decide_settled`. The 6 by 6 grid is
in `PROBE_LAYOUT_JS`; no test counts its points.


### 10.4 Stitched shot

The stitched shot scrolls the page in viewport steps and pastes each tile into
one image. The steps:

1. Measure the geometry. `Page.getLayoutMetrics` gives the viewport and the
   content size. A page-side probe finds an inner scroller. The thresholds:
   - The document is the page when the document's scroll extra, its scroll
     height minus the viewport height, is more than a quarter viewport. The
     probe stops and finds no scroller.
   - Otherwise it visits every element, open shadow trees included. A
     candidate must scroll strictly more than the best extra so far. The
     first best extra is `max(1, document extra)`.
   - Its computed `overflow-y` must be `auto`, `scroll`, `overlay`, or
     `hidden`.
   - Its border box must cover at least half the viewport width and at least
     half the viewport height.
   - The candidate with the most extra scroll wins.
2. Compute the tile positions along the width and the height. Tile rows step
   on from where the last scroll actually landed, so a scroll the page snaps
   short leaves no gap.
3. For each tile, scroll with `window.scrollTo` or the scroller's
   `scrollTo`, wait two animation frames plus a 50 millisecond settle, and
   take a viewport PNG. The settle is `setTimeout(resolve, 50)` after the
   second animation frame.
4. Paste the rows the tile contributes into the canvas at the document
   position it shows.
5. Hide fixed chrome after the first tile. A chat widget or a cookie bar
   paints on every tile, but a beyond-viewport capture shows it once at the
   top. Sticky boxes stuck at their offset are treated the same way. "The
   fixed and sticky hide" below gives the predicates.
6. Stop when the page is at its foot or the capture height is reached.
7. Put the page back to the top.

The trigger has three routes. A detected inner scroller goes straight to stitch.
The engine stitches a beyond-viewport capture when its sampled layout boxes
moved and then settled back. The engine stitches a beyond-viewport capture of
at least three viewport heights when its longest uniform band is taller than
two viewport heights. It keeps the stitched image only when the band shrinks by
at least one viewport height. Section 10.3 gives the exact layout-move and
uniform-band measures.

#### The tile plan and scroll values

`tile_positions(extent, step)` returns `0, step, 2 * step, ...` while the value
is below `extent`, with at least one entry. The count is
`ceil(extent / step)`. A step below 1 returns only `0`.

Two row bounds name the inner scroller's visible range:
`band_top = clamp(scroller.top, 0, viewport_height)` and
`band_bottom = clamp(scroller.top + scroller.client_height, 0, viewport_height)`.
`scroller.top` is the top of the scroller's padding box in viewport coordinates.
`band_top` and `band_bottom` are the first and last viewport row the scroller
shows.

The word `band` has three meanings in this file. In this subsection it means
the scroller's visible row range. In section 10.3 it means a run of one-color
pixel rows. In "The inner-scroller crop and tail" below it means the document
rows above and below the scroller's box.

Columns use `step = viewport_width`. Rows use `step = viewport_height` for a
page scroller. Rows use `step = band_bottom - band_top` for an inner scroller.
Before the loop, the engine rejects a planned grid of more than 240 tiles:
`columns * rows > 240` is the error `too many tiles to stitch`. The row loop
also stops at 240 rows as a safety bound. The `ys` list is for the 240-tile
pre-check only. The loop advances `ty` from the actual scroll, because the page
can reach a different offset than the target.

`capture_origin_x()` is the document x of the image's left edge. Section 10.3
gives its formula. It is 0 for a left-to-right page. The rectangles are the
flagged elements' document rectangles, measured by the evidence scan before the
screenshot. The window is at scroll 0 at that measurement, because the reveal
sweep returns to the top.

For tile `(col, row)`, the target and actual scroll values are:

| Quantity | Page scroller | Inner scroller |
|----------|---------------|----------------|
| Target x | `capture_origin_x() + col * viewport_width` | same |
| First target y | `0` | `scroller.scroll_top`, the offset when the flagged rectangles were measured |
| Later target y | previous actual `y + viewport_height` | previous actual `y + (band_bottom - band_top)` |
| Actual `x` | `window.scrollX` | `window.scrollX` |
| Actual `y` | `window.scrollY` | `scroller.scrollTop` |
| Actual maximum `y` | `document.scrollingElement.scrollHeight - window.innerHeight` | `scroller.scrollHeight - scroller.clientHeight` |
| Canvas paste `x` | actual `x - capture_origin_x()` | same |
| Canvas paste `y` | actual `y - origin`, with `origin = 0` | actual `y - origin`, with `origin = scroller.scroll_top` |

The engine waits two animation frames and 50 milliseconds after each scroll. It
then reads the actual offsets and puts the tile at the position the page really
reached. A page that stops short of the target therefore leaves no gap. The
first row starts at `origin`, so an inner scroller that was already scrolled
keeps the document band above its box at the top of the image.

The `paste` function treats `dy` as the canvas row of the tile's row 0. It
copies each source row `r` in the crop range to canvas row `r + dy`. A later
tile at actual scroll `sy` therefore puts its row 0 at canvas row `sy - origin`,
and its scroller box top (tile row `top`) at canvas row `top + (sy - origin)`.
This convention makes the crop table and the tail paste line up.

#### The image canvas

The canvas is a red, green, blue (RGB) image of `round(width) x round(height)`
pixels. The background is white, `Rgb([255, 255, 255])`.

`document_width = max(document.scrollingElement.scrollWidth, viewport_width)`.
`document_height = max(document.documentElement.scrollHeight,
document.body.scrollHeight, viewport_height)`. `width =
round(max(min(document_width, 4096), viewport_width))`. The constant
`MAX_SCREENSHOT_WIDTH` is 4096. A viewport wider than 4096 keeps its own width.

`max_height` is the `max_screenshot_height` field of the evidence
`EvidenceRequest`, the image height cap.

For a page scroller, `height = min(document_height, max_height)`. For an inner
scroller, let `page_height = geometry.document_height`, the `document_height`
value defined above, and
`unrolled = scroller.unrolled_height(viewport_height, page_height)`. The engine
computes `doc_height = round(max(page_height, unrolled))`, then
`height = max(1, min(doc_height, max_height))`. The method `unrolled_height` is:

```text
top + scroll_height - scroll_top
  + max(0, max(viewport_height, page_height) - (top + client_height))
```

In this formula, `top` is `scroller.top`. `scroll_height - scroll_top` is the
scroller content from the measured offset to its foot.
`max(0, max(viewport_height, page_height) - (top + client_height))` adds the
rows below the scroller's box, to the viewport foot or the document foot.

For a page scroller, canvas `y = 0` is document `y = 0`, because the first tile
is taken at window scroll `0`. For an inner scroller, canvas `y = 0` is the
viewport top at window scroll `0`. The first tile is taken at scroller content
offset `origin = scroller.scroll_top`, so the scroller content at that offset
starts at canvas row `top`. Scroller content above `scroll_top` is not in the
image. This does not remove the document band above the scroller box. That band
is still in the image, because the first tile's crop starts at row 0. The
canvas horizontal origin is `capture_origin_x()`, which is also
`Screenshot::origin_x`, the returned image's `origin_x` field.

#### The inner-scroller crop and tail

Let `top = band_top` and `bottom = band_bottom`. The canvas origin is
`(capture_origin_x(), 0)`. The evidence scan measures `scroller.top` at window
scroll 0, and every scroller tile also forces window scroll 0. On the first
tile, which is taken at offset `origin`, the scroller's box top is at canvas row
`top`, and scroller content at offset `origin` starts there. On a later tile at
actual scroll `sy`, the box top is at canvas row `top + (sy - origin)`. The
engine does not record the scroller's left edge. It pastes the full viewport
width, so the scroller content keeps its page `x` position.

When the page reaches the target, adjacent tiles meet with no overlap and no
gap, because the crop range and the target row step are the same `step`. When
the page stops short, the paste uses the actual scroll and the next target
steps from that actual value, so the image has no gap.

Each viewport image in Portable Network Graphics (PNG) format is
`viewport_width x viewport_height` pixels. The engine crops it by rows before
the paste:

| Tile | Rows pasted |
|------|-------------|
| First tile | `0` to `bottom` |
| Last tile | `top` to `viewport_height` |
| First and last tile | `0` to `viewport_height` |
| Any other tile | `top` to `bottom` |

The last tile is the tile where `actual_y + 1 >= maximum_y`, not the final loop
iteration.

The first tile's rows `0` to `top` paint the band above the scroller once. The
last tile's rows `bottom` to `viewport_height` paint the band below the scroller
once. Middle tiles paint only the scroller rows. The engine crops every tile at
full width, so every tile paints the rows to the left and right of the scroller.
The white canvas shows only where no tile covers it.

When the scroller reaches its foot, the document may scroll a little further.
The engine then targets window scroll `round(page_height - viewport_height)` and
keeps the scroller at its last offset. It pastes the rows that come into view
under the last tile. `document_scroll` is `wy`, the window scroll the engine
actually reached. The engine uses a tile with its row 0 at canvas row
`actual_y - origin + document_scroll` and takes source rows
`viewport_height - document_scroll` to `viewport_height`. The first pasted row
therefore lands at canvas row `actual_y - origin + viewport_height`, directly
under the last tile's scroller content. The engine stops the tail when `wy < 1`
(the document did not scroll) or the scroller moved from its last offset (the
tail would land at the wrong canvas row). It then keeps the tiles it has.

#### The does-not-scroll check

The engine checks the actual vertical scroll at the first column of each row.
Let `p` be the previous row's actual `y`, `sy` be this row's actual `y`, and
`max_y` be the maximum scroll. The check is:

```text
if previous exists and sy < p + 1.0 and sy + 1.0 < max_y:
    fail with "the page did not scroll to the next tile"
```

The window scroll (or the scroller scroll) did not advance by at least one
Cascading Style Sheets (CSS) pixel, and it can still scroll. The stitch then
fails, and the caller keeps the beyond-viewport capture. A page at its maximum
scroll is not an error. That row is marked `at_bottom`.

#### Pseudocode: the page scroller

```text
stitch_page:
  vw = viewport_width
  vh = viewport_height
  width = round(max(min(document_width, 4096), vw))
  height = min(document_height, max_height)
  canvas = white image (width x height)
  xs = [0, vw, 2 * vw, ... while tx < width]
  ys = [0, vh, 2 * vh, ... while y < height]
  if len(xs) * len(ys) > 240: fail "too many tiles to stitch"
  origin = 0
  step = vh
  previous = none
  ty = 0
  for row = 0, 1, ... while row < 240:
    row_y = 0
    at_bottom = false
    for col, tx in xs:
      hideFixed = (row > 0 or col > 0)
      scroll window to (x = capture_origin_x() + tx, y = ty, hideFixed)
      wait two animation frames and 50 ms
      sx = window.scrollX
      sy = window.scrollY
      max_y = scrollingElement.scrollHeight - window.innerHeight
      if col == 0:
        if previous exists and sy < previous + 1 and sy + 1 < max_y:
          fail "the page did not scroll to the next tile"
        row_y = sy
        at_bottom = (sy + 1 >= max_y)
      png = viewport screenshot (vw x vh)
      paste(canvas, png, dx = sx - capture_origin_x(), dy = sy - origin,
            rows = (0, vh))          # rows outside the canvas are clipped
      if sx - capture_origin_x() + 0.5 < tx:
        break                        # 0.5 px absorbs subpixel scroll rounding
    if at_bottom or row_y - origin + vh >= height:
      break                          # the next row would start past the canvas foot
    previous = row_y
    ty = row_y + step
  restore scroll and hidden overlay boxes
```

#### Pseudocode: the inner scroller

```text
stitch_inner:
  vw = viewport_width
  vh = viewport_height
  width = round(max(min(document_width, 4096), vw))
  page_height = geometry.document_height
  top = clamp(scroller.top, 0, vh)
  bottom = clamp(scroller.top + scroller.client_height, 0, vh)
  step = bottom - top
  if step < 1: fail "the page scroller shows no rows"
  unrolled = scroller.top + scroller.scroll_height - scroller.scroll_top
             + max(0, max(vh, page_height) - (scroller.top + scroller.client_height))
  doc_height = round(max(page_height, unrolled))
  height = max(1, min(doc_height, max_height))
  canvas = white image (width x height)
  xs = [0, vw, 2 * vw, ... while tx < width]
  ys = [0, step, 2 * step, ... while y < height]
  if len(xs) * len(ys) > 240: fail "too many tiles to stitch"
  origin = scroller.scroll_top
  previous = none
  ty = origin
  for row = 0, 1, ... while row < 240:
    row_y = 0
    at_bottom = false
    for col, tx in xs:
      hideFixed = (row > 0 or col > 0)
      scroll window to (x = capture_origin_x() + tx, y = 0, hideFixed)
      scroll scroller to (y = ty), keeping its x
      wait two animation frames and 50 ms
      sx = window.scrollX
      sy = scroller.scrollTop
      max_y = scroller.scrollHeight - scroller.clientHeight
      if col == 0:
        if previous exists and sy < previous + 1 and sy + 1 < max_y:
          fail "the page did not scroll to the next tile"
        row_y = sy
        at_bottom = (sy + 1 >= max_y)
      png = viewport screenshot (vw x vh)
      rows = (0 if row == 0 else top, vh if at_bottom else bottom)
      paste(canvas, png, dx = sx - capture_origin_x(), dy = sy - origin, rows)
      if sx - capture_origin_x() + 0.5 < tx:
        break                        # 0.5 px absorbs subpixel scroll rounding
    if at_bottom or row_y - origin + bottom >= height:
      # The tail runs only at the scroller foot, never when the canvas is full.
      extra = round(page_height - vh)
      if at_bottom and extra >= 1:
        for col, tx in xs:
          hideFixed = true
          scroll window to (x = capture_origin_x() + tx, y = extra, hideFixed)
          scroll scroller to (y = row_y), keeping its x
          wait two animation frames and 50 ms
          wy = round(window.scrollY)
          if wy < 1 or abs(scroller.scrollTop - row_y) >= 1:
            break                    # the document did not scroll, or the scroller moved
          png = viewport screenshot (vw x vh)
          paste(canvas, png, dx = window.scrollX - capture_origin_x(),
                dy = scroller.scrollTop - origin + wy,
                rows = (vh - wy, vh))
      break
    previous = row_y
    ty = row_y + step
  restore scroll and hidden overlay boxes
```

Verified against: source revision `c4cd1924c`; `crates/browser/src/fullpage.rs`
unit tests `tiles_cover_the_extent_in_steps`,
`a_scroller_tile_pastes_the_rows_it_scrolls`, and
`paste_places_rows_at_their_document_position`;
`crates/browser/tests/fullpage_screenshot.rs` tests
`a_body_scroller_page_is_captured_by_scrolling_the_body`,
`a_fixed_scroll_frame_page_is_captured_by_scrolling_the_frame`,
`a_scroller_measured_mid_scroll_keeps_the_band_above_it`,
`a_shell_inside_a_body_margin_is_captured_by_scrolling_the_shell`, and
`a_footer_under_a_scrolled_shell_reaches_the_screenshot`.

#### The fixed and sticky hide

`hideFixed` tells the scroll script whether to hide viewport chrome on this
tile. It is `false` only on tile `(row 0, col 0)`. It is `true` on every other
tile. Chrome means a box that stays at the same viewport position while the
page scrolls: a fixed box, or an absolute or sticky box whose absolute left and
top changes sum to less than 0.5 pixels between the first tile and this tile.

The first tile is the first row's first column. On that tile, the scroll script
records `window.__impeccableShotAnchors = { x: pos.x, y: pos.y, boxes }`.
`boxes` holds `[node, left, top]` for each `position: absolute` or
`position: sticky` element. `left` and `top` are its viewport coordinates on
the first tile. The engine records them on the first tile because every later
tile needs that first tile as the reference. Fixed boxes are not in `boxes`;
the separate fixed pass handles them. `pos.x` is `window.scrollX`, and `pos.y`
is `scroller.scrollTop` for an inner scroller and `window.scrollY` for the
page.

The fixed pass runs once, on the first tile where `hideFixed` is true: tile
`(row 0, col 1)` when a second column exists, else tile `(row 1, col 0)`. It
does not run again because it sets `__impeccableShotHidden`. It visits every
element under `body`, open shadow trees included. It hides every
`position: fixed` box that stays in the same place as the viewport (a header, a
chat widget, a cookie bar). It skips a box that holds the inner scroller. It
also skips a box under an ancestor that is the containing block for fixed
descendants, such as a transformed or filtered ancestor, because such a box
scrolls with the page. Hiding sets `opacity: 0 !important`, because a child can
override a hidden parent's `visibility`. Opacity changes paint only, so the
page does not reflow.

The pass over the recorded absolute and sticky boxes does not run on every
tile. Its gate compares the current scroll offsets with the offsets recorded on
the first tile. The exact comparison is:

```text
Math.abs(pos.x - anchors.x) + Math.abs(pos.y - anchors.y) >= 1
```

`pos.x` is `window.scrollX`. `pos.y` is `scroller.scrollTop` for an inner
scroller and `window.scrollY` for the page. The gate is not the tile index and
not the scroll direction. If the sum of the absolute horizontal and vertical
differences is below one CSS pixel, the current offsets differ from the first
tile's offsets by less than one CSS pixel in total, and the pass hides nothing.

When the gate passes, the pass checks each recorded box. Let `r` be the box's
current rectangle, and let `left` and `top` be the values recorded on the first
tile. The pass hides the box when the sum of its absolute left and top changes
is below 0.5 CSS pixels:
`Math.abs(r.left - left) + Math.abs(r.top - top) < 0.5`. Such a box did not
move while the page did. It behaves like viewport chrome. The pass also
requires that the box is connected, is at least 1 by 1 CSS pixels, and does
not hold the inner scroller.

For a page scroller only, the pass also hides a sticky box that has stuck at
its `top` offset. Two values come from the first tile. `anchorTop` is the box's
recorded `top`. `offset` is `parseFloat(getComputedStyle(node).top)`. The
`stuckSincePainted` check requires a finite `offset` (`auto` gives `NaN`,
which the finite check rejects), `Math.abs(r.top - offset) < 0.5`, and
`anchors.y + anchorTop < pos.y - 0.5`. The sum `anchors.y + anchorTop` is the
box's top in the first tile's coordinate system. The last term means that top
is above the current scroll position, so an earlier tile painted the box. A
sticky box that sits at its offset only because its section starts there, or
that sticks on the tile where its section starts, is not hidden: that tile is
the first tile to paint it at that place. Later tiles repeat the sticky check,
and a box hidden on one tile stays hidden.

The stitch ends with the full-page `RESTORE_JS`. It puts every hidden box's
`opacity` back to its saved value (or removes the property), deletes the saved
lists, scrolls the window to 0, and puts an inner scroller back at its measured
offset. The pixel effect is this: the stitched image shows each fixed or stuck
layer once, where a visitor first sees it, and no later tile repeats it. The
first tile is never hidden.

Verified against: source revision `c4cd1924c`;
`crates/browser/src/fullpage.rs` `SCROLL_TO_JS` carries the predicates and
`RESTORE_JS` puts the layers back; source
`crates/browser/src/fullpage.rs:288-297` and
`crates/browser/src/fullpage.rs:345`. The
`crates/browser/tests/fullpage_screenshot.rs` test
`a_body_scroller_page_is_captured_by_scrolling_the_body` asserts that the fixed
badge and the re-anchored tooltip appear in the first viewport and not below it.
The test `a_page_that_relays_itself_for_the_capture_is_stitched` asserts the
sticky-bar rules: a bar sticks from the second tile, a later bar sticks on a
later tile, a bar stuck on its own start tile stays, a bar at its offset
because its section starts at a tile edge stays, and no stuck bar repeats on a
later tile. No test pins the `0.5` pixel compares or the `1` pixel size gate;
the source defines them.

The limits and safeguards:

- **`MAX_TILES` 240.** More tiles than that and the stitch gives up.
- A page that does not scroll to the next tile (it resets the offset or
  scrolls by transform) would paste one tile over and over. The stitch detects
  it and gives up, and the caller keeps the beyond-viewport capture.
- A tile that does not match the viewport size is an error.

Verified against: `crates/browser/tests/fullpage_screenshot.rs` tests
`a_body_scroller_page_is_captured_by_scrolling_the_body`,
`a_fixed_scroll_frame_page_is_captured_by_scrolling_the_frame`,
`a_shell_inside_a_body_margin_is_captured_by_scrolling_the_shell`,
`a_scroller_measured_mid_scroll_keeps_the_band_above_it`,
`a_footer_under_a_scrolled_shell_reaches_the_screenshot`, and
`rows_rendered_on_scroll_appear_in_the_screenshot`. No test pins the 50
millisecond settle or the half-viewport and overflow thresholds; the source
in `crates/browser/src/fullpage.rs` defines them.

The screenshot records its method: `beyond-viewport` or `stitched`.

### 10.5 Per-element shot

A flagged element past the cut or past the right edge still needs a picture.
The steps:

1. Scroll the element into view. Ancestors through slots and shadow roots are
   scrolled too.
2. When several flagged elements show together in one viewport, they share one
   capture. "The shared capture" below gives the rule.
3. Hide fixed chrome painted over the element, such as a support appeal pinned
   over the lower part of a phone viewport. "The covering layers" below gives
   the selection. It is removed after the shot.
4. Take a viewport JPEG.
5. Record the element's `[x, y, width, height]` inside that image, and the
   list of hidden covers.

#### The shared capture

The scan keeps the last element JPEG as a candidate tile. For each later
element it resolves the element, then measures its visible share.

The share is the clipped area divided by `max(1, element width * element
height)`. The element rectangle `r` is its `getBoundingClientRect()`. The clip
starts with the viewport:

- `left = max(r.left, 0)`
- `top = max(r.top, 0)`
- `right = min(r.right, innerWidth)`
- `bottom = min(r.bottom, innerHeight)`

The pass then builds the ancestor chain with one step. From a node it takes
`assignedSlot`, then `parentElement`, then `parentNode.host`. It starts from
the element and stops when all three are absent. The first node can be the
element's assigned slot. For each ancestor `p`, it reads
`cs = getComputedStyle(p)` and `pr = p.getBoundingClientRect()`:

- When `cs.overflowX !== 'visible'`, `left = max(left, pr.left)` and
  `right = min(right, pr.right)`.
- When `cs.overflowY !== 'visible'`, `top = max(top, pr.top)` and
  `bottom = min(bottom, pr.bottom)`.
- When `cs.position === 'fixed'`, the walk stops after that ancestor's
  overflow applies.

The area is `max(0, right - left) * max(0, bottom - top)`. The share is
`area / max(1, r.width * r.height)`. The element is visible when `area >= 1`
and either `share >= 0.25` or `area >= 0.25 * innerWidth * innerHeight`.

Every computed `overflow-x` or `overflow-y` value except `visible` clips,
including `hidden`, `scroll`, `auto`, and `clip`. Each clip uses the
ancestor's `getBoundingClientRect()` border box. The viewport supplies the
first clip through `innerWidth` and `innerHeight`. The element's own border
box supplies the denominator.

`getBoundingClientRect()` returns the border box after transforms. A
transform therefore changes the rectangles that clip and the denominator. The
rectangles are axis-aligned. A rotated or skewed ancestor can give a larger
rectangle than the true clipped region. The share code has no separate
transform rule. It does not read `contain`. A `contain: paint` box can clip
paint, but this share does not model it. The cover check below does read
`contain`.

The element reuses the candidate tile when three conditions hold:

- The last capture exists.
- Its visible share is at least **0.9**.
- The cover check returns `0`.

The share is measured in the live viewport. The pass does not scroll before
this check, so the current viewport is the last capture's viewport. When the
condition fails and the budget allows, the pass scrolls the element into view.
When the scroll moved, it waits for two animation frames and
**50 milliseconds**. It then measures again. `moved` is true when the scroll
offsets of the window or an ancestor changed. A moved element or a failed
cover check discards the last capture. A new capture is taken while the
global budget of **40** captures allows it. An element with no reusable image
and no budget gets no shot.

The cover check is a hit test, not a rectangle intersection. It answers
whether a layer that the candidate tile left showing covers the element. It
returns `0` when no such layer exists and no hidden layer holds the element.
A nonzero count starts a new capture. "The covering layers" below gives the
details.

Elements that share a tile also share the same `hidden_covers` list.

After **40** captures, `mayScroll` is false. An element that does not already
show at least 0.9 of its area and cannot scroll then gets no shot.

Verified against: `crates/browser/src/fullpage.rs` `ELEMENT_INTO_VIEW_JS`
carries the `0.9` share and the visibility gate, and `capture_element_shots`
decides reuse, the capture cap, and the shared `hidden_covers`. The
`crates/browser/tests/fullpage_screenshot.rs` test
`a_shared_tile_serves_only_elements_no_shown_layer_covers` asserts that two
elements one viewport shows together share a tile only when no shown layer
covers the second, and that the second otherwise gets its own tile with the
cover hidden. The test `an_element_past_the_cut_gets_its_own_shot` asserts the
single-element case. The exact share geometry, the ancestor walk, the `moved`
rule, and the cover count are verified against
`crates/browser/src/fullpage.rs:52-54`, `:413-466`, `:468-590`, and
`:1068-1184`, and `crates/browser/tests/fullpage_screenshot.rs:919-958`.

#### The covering layers

The pass builds the visible box of the element: the element rectangle cut to
the viewport only, not to the ancestor overflow clips. A box smaller than 1
by 1 CSS pixels has no covering layers.

The pass tests 9 points: a 3 by 3 grid over that box, at 1/6, 3/6, and 5/6 of
the visible width and height. For each point, `document.elementsFromPoint`
returns the hit elements in paint order, top first. The pass walks that
order:

- If a hit is the element or is inside it, every fixed layer collected before
  that hit is over the element. The pass adds those layers and stops this
  point.
- If a hit holds the element, the element is not in the stack at this point.
  The pass adds nothing and stops this point.
- Otherwise the pass maps the hit to its nearest `position: fixed` ancestor,
  up to `body` and `documentElement`, and adds that layer when the layer does
  not hold the element.

A fixed layer is the nearest ancestor of a hit with computed `position:
fixed`, below `body` and `html`. A hit inside the element does not count as a
layer over it. A fixed layer is above the element when a hit before the
element resolves to that layer. When the stack reaches an ancestor of the
element before the element, the point adds no layer. `holds(outer, inner)`
means `outer` is `inner` or an ancestor of it.

To test content under a link that covers it, the pass sets the element's
`pointer-events` to `auto` with `important` for the walk, then puts the old
value back.

The pass then drops a layer when either holds:

- The layer scrolls along with the page. An ancestor with `transform`,
  `translate`, `scale`, `rotate`, `filter`, `backdrop-filter`, or
  `perspective`, a matching `will-change` value, or `contain` with `paint`,
  `layout`, `strict`, or `content` makes a fixed layer scroll along.
- The layer holds a modal. An open modal is a shown `dialog[open]` or
  `[aria-modal="true"]` on the layer or inside it. A shown node passes
  `checkVisibility({ opacityProperty: true, visibilityProperty: true })`, or
  has client rectangles where `checkVisibility` is absent. A fixed backdrop
  that wraps an open dialog is the modal too.

The pass hides a layer only when all three conditions hold: it does not hold
the element, it does not scroll along, and it does not hold an open modal.
The pass hides each remaining layer with `opacity: 0` with `important`, then
waits two animation frames and 50 milliseconds. The pixel effect is this: the
layer no longer paints over the element, so the JPEG shows the element. The
hide changes paint only, so the page does not reflow. `RESTORE_COVERS_JS`
puts the layers back after the shot.

The check counts the layers over the element that are not in the tile's
hidden list. It returns `0` when no such layer exists and no hidden layer
holds the element. A nonzero count starts a new capture.

The `hidden_covers` output is the list of short selectors for the hidden
layers. A short selector is `localName#id` when the layer has an id, else
`localName.class1.class2` with at most 2 classes, else `localName`. The list is
empty when the image shows the page as a visitor sees it.

Verified against: `crates/browser/src/fullpage.rs` `HIDE_COVERS_JS` carries the
9-point walk, the filters, and the short selector, and `RESTORE_COVERS_JS`
undoes it. The `crates/browser/tests/fullpage_screenshot.rs` tests
`an_element_shot_hides_the_fixed_sheet_over_the_element`,
`an_element_shot_keeps_a_fixed_backdrop_under_the_element`,
`an_element_shot_keeps_the_backdrop_under_an_element_the_hit_test_misses`,
`an_element_shot_hides_the_fixed_sheet_over_content_the_hit_test_misses`,
`an_element_shot_keeps_a_fixed_box_that_scrolls_along`,
`an_element_shot_keeps_a_modal_wrapped_in_a_fixed_backdrop`,
`an_element_shot_hides_a_sheet_whose_modal_is_closed`, and
`an_element_shot_keeps_an_open_modal` pin the selection and the
`hidden_covers` output. The 9-point positions, the `holds` rule, the hide
conditions, and the return count are verified against
`crates/browser/src/fullpage.rs:468-590` and `:1068-1184`, and
`crates/browser/tests/fullpage_screenshot.rs:919-958`.

The limit is **`MAX_ELEMENT_SHOTS` 40**. An element that stays clipped away
gets no shot. A failed shot skips that element. The findings stand without the
picture.

### 10.6 The pixel contrast fallback

Text over a photo or a gradient has no single background colour to score. The
pixel pass compares two clipped screenshots of the text's region:

1. **First shot (before).** The text painted as the page paints it.
2. **Second shot (after).** The same clip with the text hidden. A style
   element sets `color`, `-webkit-text-fill-color`, and
   `-webkit-text-stroke-color` to `transparent !important`, and `text-shadow`
   to `none !important`, on the marked element. Scalable Vector Graphics (SVG)
   text gets a transparent `fill` and `stroke`. Text with
   `background-clip: text` gets `background-image: none`.
3. **Diff the pixels.** Each pixel's change is the sum of the absolute channel
   deltas over red, green, blue, and alpha. A pixel with a delta of at least
   **10** is a glyph pixel. A pixel under 10 is unchanged, so it is the surface
   beside the glyphs, which is what the surface under them should look like.
4. **Score.** The candidate carries `textColor` and
   `preferRenderedForeground`. `textColor` is the declared Cascading Style
   Sheets (CSS) `color` as red, green, and blue, or null. The foreground is
   `textColor` when it is present and `preferRenderedForeground` is false. In
   every other case the foreground is the before pixel. The background is the
   after pixel under the glyph. The contrast ratio uses the Web Content
   Accessibility Guidelines (WCAG) relative-luminance formula. The surround
   mean samples unchanged pixels whose x and y are both multiples of 4, so one
   pixel in 16. It is used only when at least 8 such pixels exist.
5. **Accept the glyph set.** The set answers nothing, and the pass returns no
   verdict, when any condition holds:
   - fewer than **8** glyph pixels;
   - more than **55 percent** of the clip pixels changed, because the box
     repainted between the captures;
   - more than **25 percent** of the glyph pixels moved in the minority
     direction, because the text moved between the captures;
   - fewer than 8 core pixels at **0.9** of the strongest delta, and still
     fewer than 8 at **0.75**, because too few pixels are fully painted;
   - more than half of the core pixels are off-color, because something else
     paints the text;
   - the mean ground under the cores stands at least **2.0:1** away from the
     surround ground, because the hidden text is still painted;
   - the verdict is not finite or not positive;
   - the median of every changed pixel is more than **3.0 times** the verdict,
     because the sample is bimodal.

   The core is the glyph pixels at or above 0.9 of the strongest delta in the
   box. When that set holds fewer than 8 pixels, the core is the set at or
   above 0.75.
6. **Score and decide.** The verdict is the 50th percentile of the core
   ratios. The candidate carries its own pass threshold. The threshold is
   **4.5:1** for normal text and **3.0:1** for large text. Large text is font
   size at least 24 CSS pixels, or at least 18.666 CSS pixels at font weight
   700 or more. The check passes when the verdict is at or above the
   threshold. It fails when the verdict is below the threshold. The snippet
   prints the verdict, the median, and `need <threshold>:1`. The printed median
   is the core-ratio median, not the all-changed-pixel median. It is the same
   number as the verdict. "The glyph pixel and the percentile" below gives the
   fields.

#### The ground ratio

The ground-disagreement gate calls `luminance_ratio(under, surround)`.
`under` is the mean luminance of the core pixels' ground. `surround` is the
mean luminance of the unchanged pixels beside the glyphs.

```rust
// crates/core/src/browser/visual.rs:4575-4578
fn luminance_ratio(a: f64, b: f64) -> f64 {
    (math_max(a, b) + 0.05) / (math_min(a, b) + 0.05)
}
```

It is the Web Content Accessibility Guidelines (WCAG) relative-luminance
ratio. It is not a plain larger-over-smaller ratio. The larger luminance goes
on top and the smaller on the bottom. The function adds `0.05` to each input
before the divide, as the WCAG formula does. A luminance of `0` is not special.
The `0.05` keeps the denominator above zero. Two zero luminances read `1.0`.
One zero luminance against a luminance `L` reads `(L + 0.05) / 0.05`. The order
of the arguments does not change the result.

Verified against: `crates/core/src/browser/visual.rs:4575-4578` defines the
function and `crates/core/src/browser/visual.rs:4643` is its only call. The
`crates/core/src/browser/visual.rs` test
`pixel_verdict_refuses_what_it_cannot_read` pins the gate (a surround luminance
of `0.02` refuses and a surround of `0.9` answers). No test pins the
zero-luminance endpoints; the formula defines them.

#### The glyph pixel and the percentile

The pass stores one `GlyphPixel` for every pixel with a delta of at least 10:

- `delta`: the summed absolute channel change over red, green, blue, and
  alpha between the two shots.
- `ratio`: the WCAG ratio at that pixel, from the foreground rule above to
  the after pixel.
- `ground`: the luminance of the after pixel.
- `darkened`: true when the before pixel is darker than `ground`.
- `off_color`: true when the declared text colour is the foreground and the
  painted value is not the text colour. The drift is the summed absolute
  channel difference from the declared colour. The span is the summed
  absolute channel difference from the declared colour to the ground. A
  painted pixel is the text colour when `drift <= span * 0.5`.

```rust
// crates/core/src/browser/visual.rs:4502-4509
pub struct GlyphPixel {
    pub delta: f64,
    pub ratio: f64,
    pub ground: f64,
    pub darkened: bool,
    pub off_color: bool,
}
```

The outcome carries three fields:

- `measured`: the verdict, the 50th percentile of the core ratios.
- `median`: the same number over the same core set. The snippet prints it
  beside the verdict, so a verdict never prints above its own median.
- `core_pixels`: the number of core glyph pixels. The snippet does not print
  it.

The all-changed-pixel median is a separate value. It is used only for the
`VERDICT_MEDIAN_DIVERGENCE` gate. It is never printed.

Verified against: `crates/core/src/browser/visual.rs:4664-4668` sets `median`
to `measured` from the core percentile. The
`crates/core/src/browser/visual.rs` test
`pixel_verdict_reads_glyph_cores_and_never_prints_a_verdict_above_its_median`
asserts the printed median is the core value and is never below the verdict,
and `pixel_verdict_reads_the_painted_glyph_not_its_edges` asserts the printed
median reads the painted pixels, not the edges. The
`crates/browser/src/screenshot_contrast.rs` test
`partly_covered_pixels_do_not_set_the_verdict_or_the_median` asserts the
verdict and the printed median come from the same core set.

Every percentile in the pass uses a sorted array and this rule: take
`floor((pct / 100) * length)`, clamp it to `0` through `length - 1`, and
return `sorted[index]`. The 50th percentile uses index
`floor((50 / 100) * n)`, where `n` is the array length. For an even count
that index is the upper of the two middle entries, not the lower. It does
not average them.

```rust
// crates/core/src/browser/visual.rs:4581-4585
fn percentile(sorted: &[f64], pct: f64) -> f64 {
    let n = sorted.len();
    let idx = ((pct / 100.0) * n as f64).floor();
    sorted[math_min((n - 1) as f64, math_max(0.0, idx)) as usize]
}
```

`preferRenderedForeground` is true when the declared colour is missing or
cannot be read, when its alpha is below 0.99, or when a reading reason makes
the declared colour unreliable: `opacity stack`, `blend mode`, `filter`,
`backdrop filter`, `backdrop under near-opaque fill`, `background-clip text`,
or `text outline`.

Verified against: the index rule is
`crates/core/src/browser/visual.rs:4581-4585`, and the
`crates/core/src/browser/visual.rs` tests
`pixel_verdict_reads_the_painted_glyph_not_its_edges`,
`pixel_verdict_reads_glyph_cores_and_never_prints_a_verdict_above_its_median`,
and `pixel_verdict_refuses_what_it_cannot_read`, and
`crates/browser/src/screenshot_contrast.rs` tests
`compare_counts_glyph_pixels_and_ratios`,
`antialiased_edges_do_not_set_the_verdict`, and
`partly_covered_pixels_do_not_set_the_verdict_or_the_median` (which exercise
`textColor` and `preferRenderedForeground`). No test pins the one-in-16
surround sampling, and no test pins the even-count entry; the source defines
both.


The clip is sanitized: x and y are floored at 0, width is rounded up and
capped at the viewport width, and height is rounded up and capped at
**320 pixels**. A clip past the document's content box, or off the visual
viewport on an attached page, is scrolled into view first and the scroll put
back after.

When the first hidden reading is refused because most of the clip repainted,
the pass retries with the `text-shadow` kept, but only when
`haloSeparates` is true and the text is not outlined. `haloSeparates` is true
when `text-shadow` is present and every comma-separated shadow layer's
colour, blended over the ink, stands at least **2.0:1** away from the ink in
WCAG ratio. No pixel width is involved. A glow in the ink's own colour is
never kept: it fails that ratio, and under the glyphs it is the ink again.

```rust
// crates/core/src/browser/visual.rs:261-291
pub const HALO_MIN_SEPARATION: f64 = 2.0;

pub fn halo_separates_ink(dom: &dyn Dom, el: ElId) -> bool {
    let Some(ink) = parse_rgb_or_any(&dom.style(el, "color")) else {
        return false;
    };
    let ink = Rgba { a: Some(1.0), ..ink };
    let shadow = dom.style(el, "textShadow");
    let shadow = js::trim(&shadow);
    if shadow.is_empty() || shadow == "none" {
        return false;
    }
    let layers = crate::js_ext_a::split_commas_outside_parens(shadow);
    !layers.is_empty()
        && layers.iter().all(|layer| {
            crate::checks::rules::find_shadow_color(layer)
                .and_then(|info| info.color)
                .and_then(|c| blend_rgba(Some(&c), Some(&ink)))
                .is_some_and(|over| contrast_ratio(&ink, &over) >= HALO_MIN_SEPARATION)
        })
}
```

Verified against: `crates/core/src/browser/visual.rs` test
`a_halo_separates_ink_only_when_every_layer_stands_apart` (a dark halo under
near-white copy passes; a glow in the ink's colour, a drop shadow under grey
copy, a white shadow on white, and one ink-coloured layer among dark layers
all fail), and `crates/browser/tests/low_contrast_pixel_reads.rs` test
`the_pixels_read_halos_and_near_opaque_glass`.


### 10.7 What a screenshot cannot prove

- A transition or animation curve over time. The snapshot reads the declared
  timing function and the running animation. It does not sample the rendered
  change.
- Which element is on top at a point. That needs a hit test.
- Image or canvas pixel values. That needs the probe's `readPixel`, and a
  cross-origin image needs CORS.
- The content of a closed shadow root.
- The content of a cross-origin iframe.
- Cross-origin stylesheet text.
- That the page looks the same at another viewport, scroll position, or time.

A screenshot is a still picture of one painted region at one instant. It
cannot prove intent or interactivity.

## 11. The constants

| Name | Value | Meaning |
|---|---|---|
| Launch timeout | 30 seconds | Wait for the DevTools endpoint at launch. |
| Protocol timeout | 180 seconds | Per CDP command. |
| Attached-screenshot timeout | 15 seconds | A clipped screenshot of an attached page. |
| Attach connect timeout | 10 seconds | WebSocket connect for `detect --cdp`. |
| HTTP discovery timeout | 5 seconds | The `/json/version` GET. |
| `MAX_SCREENSHOT_WIDTH` | 4096 CSS pixels | Widest screenshot. |
| `MAX_ELEMENT_SHOTS` | 40 | Most viewport captures for element shots. |
| `MAX_TILES` | 240 | Most tiles before stitching gives up. |
| `UNIFORM_ROW_SPREAD` | 6 | Luma spread of a row that reads as one colour. |
| Band sample columns | 64 | Divisor for the row sample stride. |
| Shared capture share | 0.9 | Least visible share that reuses the last tile. |
| Element visibility share | 0.25, or a quarter viewport | Least share or area for a shot. |
| Scroll probe budget | 5000 milliseconds | Most time the scroll probe may spend. |
| Default screenshot height cap | 12000 CSS pixels | Full-page cut. |
| Default JPEG quality | 82 | Full-page and element shots. |
| Contrast clip height cap | 320 pixels | Clipped contrast pair. |
| Channel delta gate | 10 | A pixel that changed between the contrast pair. |
| `GLYPH_MIN_PIXELS` | 8 pixels | Fewest glyph pixels that can answer. |
| `GLYPH_CORE_COVERAGE` | 0.9 | Core share of the strongest delta. |
| `GLYPH_BODY_COVERAGE` | 0.75 | Fallback core share. |
| `GLYPH_CHURN_SHARE` | 0.55 | Clip share that marks a repaint. |
| `GLYPH_DIRECTION_MINORITY` | 0.25 | Minority direction share that marks moved text. |
| `VERDICT_MEDIAN_DIVERGENCE` | 3.0 | Verdict-to-median ratio that marks a bimodal sample. |
| `GROUND_DISAGREEMENT` | 2.0 | Web Content Accessibility Guidelines (WCAG) ground-to-surround luminance ratio that marks hidden text. |
| Contrast pass threshold | 4.5:1 normal, 3.0:1 large | The WCAG text bar. |
| Large text size | 24 CSS pixels, or 18.666 pixels bold | The threshold switch. |
| `HALO_MIN_SEPARATION` | 2.0:1 | Each shadow layer against the ink. |
| Stitch settle | 50 milliseconds | Wait after the second animation frame. |
| Resize sample | 6 by 6 grid | Up to 36 elements. |
| Resize move threshold | 2 CSS pixels | Left edge or width change. |
| Layout moved | at least 2 boxes, and a quarter | Moved boxes to measured boxes. |
| Settle cadence | 100 milliseconds, up to 2 seconds | Time between layout measures. |
| Inner scroller document extra | quarter viewport | Above it the document is the page. |
| Inner scroller overflow | `auto`, `scroll`, `overlay`, `hidden` | Accepted `overflow-y`. |
| Inner scroller size | half the viewport each way | Least border-box width and height. |

## 12. The CDP methods

| Domain | Methods | Events |
|---|---|---|
| `Target` | `getTargets`, `attachToTarget`, `createTarget`, `setAutoAttach`, `detachFromTarget`, `closeTarget` | `attachedToTarget`, `detachedFromTarget` |
| `Page` | `enable`, `getFrameTree`, `setLifecycleEventsEnabled`, `addScriptToEvaluateOnNewDocument`, `navigate`, `getLayoutMetrics`, `captureScreenshot`, `createIsolatedWorld` | `frameAttached`, `frameDetached`, `frameNavigated`, `frameStartedLoading`, `frameStoppedLoading`, `navigatedWithinDocument`, `lifecycleEvent` |
| `Runtime` | `enable`, `evaluate`, `runIfWaitingForDebugger` | `executionContextCreated`, `executionContextDestroyed`, `executionContextsCleared`, `exceptionThrown` |
| `DOM` | `enable`, `getDocument`, `getBoxModel` | none used |
| `CSS` | `enable`, `createStyleSheet`, `setStyleSheetText` | none used |
| `Emulation` | `setDeviceMetricsOverride`, `setTouchEmulationEnabled`, `setEmulatedMedia`, `setDefaultBackgroundColorOverride` | none used |
| `Fetch` | `enable`, `continueRequest` | `requestPaused` |
| `Network` | `enable`, `getResponseBody` | `responseReceived` |
| `Performance` | `enable` | none used |
| `Log` | `enable` | none used |
| `Storage` | `getCookies` | none used |
| `Browser` | `getVersion`, `close` | none used |

## 13. Invariants and absolute bans

- The scan never calls `Page.setBypassCSP`. CSP stays enforced.
- The scan never compiles WASM next to the page.
- The scan never changes a production CSP or runs on a deployed site without
  permission.
- An attached page is never navigated, reloaded, or resized. What the scan
  changes, it puts back.
- A scroll probe moves the page and restores the top. It waits about 700
  milliseconds before the next read.
- A beyond-viewport capture on an owned page must not resize an attached page.
- Consent and overlay hiding stay off on an attached page.
- A command that times out reports the timeout, not a silent skip.
- A failed screenshot skips the element. The findings stand without the
  picture.

## 14. Evidence to collect

- The raw `detect` or `audit` JSON result, with each finding and its snippet.
- The screenshot evidence: the full-page image with its `method`
  (`beyond-viewport` or `stitched`), `origin_x`, width, height, and
  `document_height`, and each element shot with its selector, rectangle, and
  hidden covers. See
  [../images/screenshots.md](../images/screenshots.md).
- The uncaught page errors, deduplicated, with script positions.
- For an attached page, the restore confirmation that the page was put back.
- The consent and overlay hide reports, when they ran.
- The command and the JSON for every `Runtime.evaluate`, as reproducibility
  evidence.

When no runner is provided, the checks that need a browser route are
[check-low-contrast.md](../checks/check-low-contrast.md),
[check-text-occlusion.md](../checks/check-text-occlusion.md),
[check-content-hidden-at-rest.md](../checks/check-content-hidden-at-rest.md),
[check-script-error.md](../checks/check-script-error.md), and
[check-broken-image.md](../checks/check-broken-image.md). Follow their
fallback sections with `puppeteer` or `playwright`, or the CDP sequence in
this file.

## 15. Report shape

Return, in order:

1. The route used: launched scan or attached scan.
2. The target: URL, or the host, port, and page id of the attached page.
3. The viewport, device scale factor, and reduced-motion setting.
4. The navigation result: the wait condition and the time it took.
5. The screenshot list: one entry per image, with method, format, quality,
   width, height, and the file path.
6. The pixel contrast results, with the before and after clip and the ratio.
7. The page errors and the restore confirmation, when present.
8. Any finding judged in context, or `unknown` with the missing fact named.

## 16. Portable algorithm

The prose above is the procedure. These are the fixed decisions behind it, in
one language-neutral list. The source functions that carry them are embedded
in the sections above and in section 17.

1. **Find the browser.** Try the environment variables in order:
   `IMPECCABLE_BROWSER`, then `PUPPETEER_EXECUTABLE_PATH`, then `CHROME_PATH`.
   A variable that is set but names a missing file is an error, never a skip.
   When none is set, walk the standard install locations for Google Chrome,
   Chromium, Microsoft Edge, and Brave, in that order. When nothing is found,
   stop and report the search list.
2. **Own or attach.** An owned page is a launched headless browser plus a new
   blank target. An attached page is a browser someone else runs; connect to
   its `/devtools/browser/<id>` WebSocket and never navigate, reload, resize,
   launch, or close it. To pick the attached page, keep `page` targets whose
   URL does not start with `devtools://`. A page id wins, compared
   case-insensitive. Else a filter matches a URL or title that contains it,
   case-insensitive, or an id that equals it, case-insensitive. One match
   picks the page. No filter picks the only page. No match, several matches,
   or several pages with no filter is an error that lists the candidates.
   After the attach, enable only `Page`, `Runtime`, and one isolated world:
   `Page.enable`, `Page.getFrameTree`, `Runtime.enable`, and
   `Page.createIsolatedWorld` with `grantUniveralAccess: false`. Read the main
   frame and loader id from the frame tree. Validate the world before each
   evaluation against the session, main frame, loader id, and context unique
   id. Do not send `Page.addScriptToEvaluateOnNewDocument`, `Network.enable`,
   `Performance.enable`, `Log.enable`, `Target.setAutoAttach`, or
   `Page.setLifecycleEventsEnabled`. Run `PREPARE_JS` after the attach and
   `RESTORE_JS` before the detach. `PREPARE_JS` installs the hidden-window
   timer shim and records the window scroll, every non-zero scroller, and the
   existing hide style. `RESTORE_JS` sets the cancel flag, restores the
   scroll, plays the paused videos, removes only the style and markers the
   scan added, and deletes the scan globals.
3. **Set the environment before navigation.** Set the viewport, touch, and
   reduced-motion emulation. Register the natives prelude on every new
   document. Register the clock proxy on every new document when the capture
   pins time.
4. **Navigate.** `waitUntil` maps `load` to `load`, `domcontentloaded` to
   `DOMContentLoaded`, `networkidle0` to `networkIdle`, and `networkidle2` to
   `networkAlmostIdle`. Send `Page.navigate` with `url` and the main
   `frameId`. A non-empty `errorText` fails the navigation except
   `net::ERR_HTTP_RESPONSE_CODE_FAILURE`. Then wait for the lifecycle event on
   the main frame and every child frame that started loading, and require a
   new document (the loader id changed or the frame swapped) or a
   same-document navigation. Record each `Runtime.exceptionThrown` event as a
   page error: take the marker from `exceptionDetails.text`, use the type
   precedence table and `names_a_type`, cut the body to 160 characters after
   the type, render a preview as `Class {name: value, ...}`, and keep the
   first report for each deduplication key.
5. **Viewport shot.** `Page.captureScreenshot` with `format: "png"`,
   `captureBeyondViewport: false`, and no clip.
6. **Clipped shot.** `Page.captureScreenshot` with `format: "png"` and a clip
   `{ "x", "y", "width", "height", "scale": 1 }`. Normalize a negative width
   or height first: when `width < 0`, set `x = x + width` and `width = -width`;
   the same for `y` and `height`. Round all four values. Set
   `captureBeyondViewport` to `false` on an attached page and `true` on an
   owned page. An attached clip runs under the 15 second attached-screenshot
   timeout.
7. **Full-page JPEG.** `Page.captureScreenshot` with `format: "jpeg"`,
   `quality` clamped to at most 100 (default 82), a clip at the capture
   origin with the capture width and height, and `captureBeyondViewport:
   true`. The capture width is
   `round(max(viewport_width, min(document_width, 4096)))`. The capture
   height is the document height cut at 12000 CSS pixels. Compute the
   capture origin first. Probe `scroll_origin_x` only when
   `scrollWidth > clientWidth + 1`: scroll to `-scrollWidth`, record
   `min(0, scrollX)`, and restore the scroll. When `scroll_origin_x >= 0`,
   the origin is 0. Otherwise `cut = max(round(document_width) -
   capture_width, 0)` and the origin is `min(scroll_origin_x + cut, 0)`.
   The clip x is `capture_origin_x - scroll_origin_x`. The shot starts at
   document y 0. This evidence path runs only for an owned page. An attached
   page takes no full-page image and no element shots. Its screenshots come
   from the visible-surface pixel reads, so `captureBeyondViewport` is false
   there.
8. **Stitched shot.** Use stitching for an inner scroller, a settled layout
   move, or a blank band. For the blank-band case, test only an image at
   least three viewports tall. A row is uniform when the luma spread of its
   samples is at most 6. The row sample stride is `max(floor(width / 64), 1)`;
   each sample luma is `floor((299 R + 587 G + 114 B) / 1000)`. A width of 0
   makes the whole image one band. Stitch when the longest uniform band is
   longer than `2 * viewport_height`. Keep the stitched image only when its
   band plus one viewport height is at most the first band. A layout move
   must move at least 2 of at most 36 sampled boxes, and at least a quarter
   of the measured boxes, by 2 pixels or more at the left edge or width. The
   page settled when every moved box is back within 2 pixels in the last two
   measures, 100 milliseconds apart, within 2 seconds. Find an inner scroller
   only when the document scroll extra is at most a quarter viewport. The
   probe walks open shadow roots. A candidate scrolls more than the best
   extra so far, has `overflow-y` of `auto`, `scroll`, `overlay`, or `hidden`,
   and covers at least half the viewport in each direction. The element with
   the largest extra scroll wins.
   The tile positions are `0, step, 2 * step, ...` below the extent, with at
   least one entry. Columns step by `viewport_width`. Rows step by
   `viewport_height` for a page scroller, or by `band_bottom - band_top` for
   an inner scroller, where `band_top = clamp(scroller.top, 0,
   viewport_height)` and `band_bottom = clamp(scroller.top +
   scroller.client_height, 0, viewport_height)`. Reject a plan of more than
   240 tiles. Each tile waits two animation frames and 50 milliseconds, then
   reads the actual scroll and pastes at that position, so a short scroll
   leaves no gap. The canvas is white and `round(width) x round(height)`; the
   width is `round(max(min(document_width, 4096), viewport_width))`. For a
   page scroller the height is `min(document_height, max_height)`. For an
   inner scroller, `unrolled = top + scroll_height - scroll_top + max(0,
   max(viewport_height, page_height) - (top + client_height))`,
   `doc_height = round(max(page_height, unrolled))`, and `height = max(1,
   min(doc_height, max_height))`. An inner scroller pastes the first tile
   rows `0` to `bottom`, the last tile rows `top` to `viewport_height`, a
   first-and-last tile all rows, and every other tile rows `top` to `bottom`.
   The last tile is where `actual_y + 1 >= maximum_y`. At the scroller foot,
   the tail targets `round(page_height - viewport_height)` and pastes source
   rows `viewport_height - wy` to `viewport_height` at canvas row
   `actual_y - origin + wy`; stop when `wy < 1` or the scroller moved. Fail
   with `the page did not scroll to the next tile` when, at the first column,
   `sy < p + 1` and `sy + 1 < max_y`. A tile that does not match the viewport
   size is an error.
   On tile `(row 0, col 0)` the hide flag `hideFixed` is false; on every other
   tile it is true. The first tile records
   `__impeccableShotAnchors = { x: scrollX, y: pageScroll, boxes }`, where
   `pageScroll` is `scroller.scrollTop` for an inner scroller and
   `window.scrollY` for the page, and `boxes` holds each absolute or sticky
   node with its first-tile left and top. The fixed pass runs once, on the
   first tile where `hideFixed` is true. It hides each `position: fixed` box
   that does not hold the inner scroller and has no containing-block ancestor.
   The recorded-box pass runs only when
   `Math.abs(pos.x - anchors.x) + Math.abs(pos.y - anchors.y) >= 1`. It hides
   an absolute or sticky box when `Math.abs(r.left - left) +
   Math.abs(r.top - top) < 0.5`, or a page-scroller sticky box when its
   computed `top` is finite, `Math.abs(r.top - offset) < 0.5`, and
   `anchors.y + anchorTop < pos.y - 0.5`. Hide by `opacity: 0 !important`;
   the first tile is never hidden.
9. **Per-element shot.** Scroll the element into view, hide fixed chrome over
   it, take a viewport JPEG, and record the element box inside the image.
   Stop past 40 element shots. Measure the visible share as the clipped area
   divided by `max(1, element_width * element_height)`. The clip starts at
   `left = max(r.left, 0)`, `top = max(r.top, 0)`, `right = min(r.right,
   innerWidth)`, and `bottom = min(r.bottom, innerHeight)`. Then walk the
   ancestors with `assignedSlot`, `parentElement`, and `parentNode.host`, and
   clip left and right when `overflowX !== 'visible'` and top and bottom
   when `overflowY !== 'visible'`. Stop at a `position: fixed` ancestor after
   its overflow applies. The element is visible when the area is at least 1
   and the share is at least 0.25 or the area is at least a quarter viewport.
   An element reuses the previous capture when the share is at least 0.9 and
   the cover check returns 0. A failed check or a scroll that moves the
   window or an ancestor drops the candidate; wait two animation frames and
   50 milliseconds before a new measure. Otherwise take a new capture. Select
   covers with a 3 by 3 hit-test grid at 1/6, 3/6, and 5/6 of the element's
   viewport-clipped box, drop layers that hold the element, scroll along, or
   hold an open modal, hide the rest by `opacity: 0 !important`, and record
   their short selectors as `hidden_covers`.
10. **Resize check.** Measure a 6 by 6 grid of viewport points before and
    after the full-page capture. A box moved when its left edge or width
    changed by 2 pixels or more. `layout_moved` needs at least 2 moved boxes
    and a quarter of the measured boxes. Measure every 100 milliseconds for up
    to 2 seconds. The page settled when every moved box is back within 2
    pixels in the last two measures. Stitch a settled page; keep the
    beyond-viewport capture otherwise.
11. **Pixel contrast.** Two clips of the same text region, one with the text
    painted and one with `color`, `-webkit-text-fill-color`,
    `-webkit-text-stroke-color`, and `text-shadow` hidden. A pixel whose sum of
    absolute red, green, blue, and alpha channel deltas is at least 10 is a
    glyph pixel; a pixel under 10 is the surface beside the glyphs. The glyph
    pixel holds `delta`, `ratio`, `ground`, `darkened`, and `off_color`. The
    foreground is the candidate `textColor` when it is present and
    `preferRenderedForeground` is false, else the before pixel. `off_color`
    asks whether the painted value is within half the text-to-ground span of
    the declared colour. The surround mean samples unchanged pixels at one in
    16 and needs at least 8 samples. The set answers nothing with fewer than 8
    glyph pixels, with more than 55 percent of the clip changed, with more
    than 25 percent of the glyph pixels moving in the minority direction, with
    fewer than 8 core pixels at 0.9 and then at 0.75 of the strongest delta,
    when more than half the cores are off-color, when the ground under the
    cores stands 2.0:1 or more away from the surround ground, when the verdict
    is not finite or not positive, or when the median of all changed pixels is
    more than 3.0 times the verdict. The verdict and the median use
    `sorted[clamp(floor((pct / 100) * length), 0, length - 1)]`. For the 50th
    percentile the index is `floor((50 / 100) * length)`, so an even count
    takes the upper middle entry. The verdict is the 50th percentile of
    the core ratios. The printed median is that same core value, not the
    all-changed median. The ground gate compares the mean core ground to the
    surround mean with `(max(a, b) + 0.05) / (min(a, b) + 0.05)`. It passes at
    or above the candidate threshold: 4.5:1 for normal text, and 3.0:1 for
    text at least 24 CSS pixels, or at least 18.666 CSS pixels and 700
    weight. A refused reading retries with the halo kept only when every
    shadow layer blended over the ink stands at least 2.0:1 from the ink and
    the text is not outlined.
12. **Timeouts.** Launch waits 30 seconds for the DevTools endpoint. Every CDP
    command runs under 180 seconds. An attached clip runs under 15 seconds.
    The attach WebSocket connect runs under 10 seconds. The `/json/version`
    HTTP GET runs under 5 seconds.

## 17. Embedded source

The code that drives the browser. The path and line range name the source.
The full module is much larger; these are the decisive call functions and the
constants.

```rust
// crates/browser/src/cdp.rs:31-42
const LAUNCH_TIMEOUT: Duration = Duration::from_secs(30);
const PROTOCOL_TIMEOUT: Duration = Duration::from_secs(180);
const PAGE_ERROR_CAP: usize = 50;
const ATTACHED_SCREENSHOT_TIMEOUT: Duration = Duration::from_secs(15);
```

```rust
// crates/browser/src/discovery.rs:17-21
pub const ENV_KEYS: [&str; 3] = [
    "IMPECCABLE_BROWSER",
    "PUPPETEER_EXECUTABLE_PATH",
    "CHROME_PATH",
];
```

```rust
// crates/browser/src/discovery.rs:30-52
pub fn find_browser(env: &HashMap<String, String>) -> Result<PathBuf, String> {
    for key in ENV_KEYS {
        if let Some(raw) = env.get(key) {
            let raw = raw.trim();
            if raw.is_empty() {
                continue;
            }
            let path = PathBuf::from(raw);
            if is_executable_file(&path) {
                return Ok(path);
            }
            return Err(format!(
                "Browser was not found at the configured executablePath ({raw}) from {key}"
            ));
        }
    }
    for candidate in standard_candidates(env) {
        if is_executable_file(&candidate) {
            return Ok(candidate);
        }
    }
    Err(NOT_FOUND_MESSAGE.to_string())
}
```

```rust
// crates/browser/src/discovery.rs:62-130
pub fn standard_candidates(env: &HashMap<String, String>) -> Vec<PathBuf> {
    let mut out = Vec::new();
    if cfg!(target_os = "macos") {
        let bundles = [
            "Google Chrome.app/Contents/MacOS/Google Chrome",
            "Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
            "Chromium.app/Contents/MacOS/Chromium",
            "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "Brave Browser.app/Contents/MacOS/Brave Browser",
        ];
        let mut roots = vec![PathBuf::from("/Applications")];
        if let Some(home) = env.get("HOME") {
            roots.push(Path::new(home).join("Applications"));
        }
        for bundle in bundles {
            for root in &roots {
                out.push(root.join(bundle));
            }
        }
    } else if cfg!(target_os = "windows") {
        let rel = [
            "Google\\Chrome\\Application\\chrome.exe",
            "Chromium\\Application\\chrome.exe",
            "Microsoft\\Edge\\Application\\msedge.exe",
            "BraveSoftware\\Brave-Browser\\Application\\brave.exe",
        ];
        let roots = windows_roots(env);
        for r in rel {
            for root in &roots {
                out.push(root.join(r));
            }
        }
    } else {
        let names = [
            "google-chrome",
            "google-chrome-stable",
            "chromium",
            "chromium-browser",
            "microsoft-edge",
            "microsoft-edge-stable",
            "brave-browser",
        ];
        let path_var = env.get("PATH").cloned().unwrap_or_default();
        let dirs: Vec<PathBuf> = path_var
            .split(':')
            .filter(|d| !d.is_empty())
            .map(PathBuf::from)
            .chain(
                [
                    "/usr/bin",
                    "/usr/local/bin",
                    "/snap/bin",
                    "/opt/google/chrome",
                ]
                .iter()
                .map(PathBuf::from),
            )
            .collect();
        for name in names {
            for dir in &dirs {
                out.push(dir.join(name));
            }
        }
        out.push(PathBuf::from("/opt/google/chrome/chrome"));
        out.push(PathBuf::from("/opt/microsoft/msedge/msedge"));
        out.push(PathBuf::from("/opt/brave.com/brave/brave"));
    }
    out
}
```

```rust
// crates/browser/src/cdp.rs:295-304
pub fn connect(ws_url: &str) -> CdpResult<Browser> {
    let conn = Connection::connect(ws_url, Duration::from_secs(10))?;
    Ok(Browser {
        child: None,
        user_data_dir: None,
        conn,
        ws_url: ws_url.to_string(),
        worker_owner: HashMap::new(),
    })
}
```

```rust
// crates/browser/src/cdp.rs:365-398
pub fn attach_page(&mut self, target_id: &str) -> CdpResult<Page<'_>> {
    let attached = self.conn.send(
        None,
        "Target.attachToTarget",
        json!({ "targetId": target_id, "flatten": true }),
        PROTOCOL_TIMEOUT,
    )?;
    let session_id = attached
        .get("sessionId")
        .and_then(Value::as_str)
        .ok_or_else(|| CdpError::new("Target.attachToTarget returned no sessionId"))?
        .to_string();
    let mut page = Page {
        browser: self,
        session_id,
        target_id: target_id.to_string(),
        frames: HashMap::new(),
        main_frame_id: String::new(),
        page_errors: Vec::new(),
        swapped: false,
        same_document_navigation: false,
        iframe_sessions: HashSet::new(),
        main_document_response: None,
        response_capture: None,
        execution_contexts: HashMap::new(),
        attached: true,
        default_world: None,
    };
    if let Err(e) = page.initialize_attached() {
        page.close();
        return Err(e);
    }
    Ok(page)
}
```

```rust
// crates/browser/src/cdp.rs:910-926
fn initialize_attached(&mut self) -> CdpResult<()> {
    self.send("Page.enable", json!({}))?;
    let tree = self.send("Page.getFrameTree", json!({}))?;
    let Some(ft) = tree.get("frameTree") else {
        return Err(CdpError::new("the page has no frame tree"));
    };
    self.handle_frame_tree(ft, None);
    let loader = ft.pointer("/frame/loaderId").and_then(Value::as_str).unwrap_or("").to_string();
    let main = self.main_frame_id.clone();
    if let Some(frame) = self.frames.get_mut(&main) {
        frame.loader_id = loader;
    }
    self.send("Runtime.enable", json!({}))?;
    let world = self.create_isolated_world()?;
    self.default_world = Some(world);
    Ok(())
}
```

```rust
// crates/browser/src/cdp.rs:408-430
pub fn new_page(&mut self) -> CdpResult<Page<'_>> {
    let created = self.conn.send(
        None,
        "Target.createTarget",
        json!({ "url": "about:blank" }),
        PROTOCOL_TIMEOUT,
    )?;
    let target_id = created
        .get("targetId")
        .and_then(Value::as_str)
        .ok_or_else(|| CdpError::new("Target.createTarget returned no targetId"))?
        .to_string();
    let attached = self.conn.send(
        None,
        "Target.attachToTarget",
        json!({ "targetId": target_id, "flatten": true }),
        PROTOCOL_TIMEOUT,
    )?;
    let session_id = attached
        .get("sessionId")
        .and_then(Value::as_str)
        .ok_or_else(|| CdpError::new("Target.attachToTarget returned no sessionId"))?
        .to_string();
    // ... the rest builds Page with attached: false and runs page.initialize(),
    // the same domain setup listed in section 5.
```

```rust
// crates/browser/src/cdp.rs:1336-1392 (head of goto: waitUntil map and
// Page.navigate; the lifecycle wait loop after it is described in section 7)
    let expected = match wait_until {
        "load" => "load",
        "domcontentloaded" => "DOMContentLoaded",
        "networkidle0" => "networkIdle",
        "networkidle2" => "networkAlmostIdle",
        other => {
            return Err(CdpError::new(format!(
                "Unknown value for options.waitUntil: {other}"
            )));
        }
    };
    self.pump_events();
    let initial_loader = self
        .frames
        .get(&self.main_frame_id)
        .map(|f| f.loader_id.clone())
        .unwrap_or_default();
    self.swapped = false;
    self.same_document_navigation = false;
    self.main_document_response = None;
    let deadline = Instant::now() + timeout;
    let timeout_msg = format!("Navigation timeout of {} ms exceeded", timeout.as_millis());

    let sid = self.session_id.clone();
    let frame_id = self.main_frame_id.clone();
    let nav_id = self.browser.conn.post(
        Some(&sid),
        "Page.navigate",
        json!({ "url": url, "frameId": frame_id }),
    )?;
    // Race the navigate reply against the lifecycle watcher's timeout.
    let ensure_new_document;
    loop {
        let msg = match self.browser.conn.read_one(deadline)? {
            Some(m) => m,
            None => return Err(CdpError::new(timeout_msg)),
        };
        if msg.get("id").and_then(Value::as_u64) == Some(nav_id) {
            if let Some(err) = msg.get("error") {
                let text = err.get("message").and_then(Value::as_str).unwrap_or("");
                return Err(CdpError::new(format!(
                    "Protocol error (Page.navigate): {text}"
                )));
            }
            let result = msg.get("result").cloned().unwrap_or(Value::Null);
            ensure_new_document = result
                .get("loaderId")
                .and_then(Value::as_str)
                .map(|s| !s.is_empty())
                .unwrap_or(false);
            if let Some(text) = result.get("errorText").and_then(Value::as_str) {
                if !text.is_empty() && text != "net::ERR_HTTP_RESPONSE_CODE_FAILURE" {
                    return Err(CdpError::new(format!("{text} at {url}")));
                }
            }
            break;
        }
        if msg.get("method").is_some() {
            self.on_event(&msg);
            if !self.frames.contains_key(&self.main_frame_id) {
                return Err(CdpError::new("Navigating frame was detached"));
            }
        }
    }
```

```rust
// crates/browser/src/cdp.rs:1687-1690
pub fn set_transparent_background(&mut self) -> CdpResult<()> {
    self.send("Emulation.setDefaultBackgroundColorOverride", json!({"color":{"r":0,"g":0,"b":0,"a":0}}))?;
    Ok(())
}
```

```rust
// crates/browser/src/cdp.rs:1694-1706
pub fn screenshot_viewport(&mut self) -> CdpResult<String> {
    let res = self.send(
        "Page.captureScreenshot",
        json!({
            "format": "png", "optimizeForSpeed": false,
            "fromSurface": true, "captureBeyondViewport": false,
        }),
    )?;
    res.get("data")
        .and_then(Value::as_str)
        .map(str::to_owned)
        .ok_or_else(|| CdpError::new("viewport screenshot returned no PNG"))
}
```

```rust
// crates/browser/src/cdp.rs:1710-1749
pub fn screenshot_clip(
    &mut self,
    x: f64,
    y: f64,
    width: f64,
    height: f64,
) -> CdpResult<String> {
    let (x, width) = if width < 0.0 {
        (x + width, -width)
    } else {
        (x, width)
    };
    let (y, height) = if height < 0.0 {
        (y + height, -height)
    } else {
        (y, height)
    };
    let round = |v: f64| impeccable_core::js::math_round(v);
    let timeout = if self.attached { ATTACHED_SCREENSHOT_TIMEOUT } else { PROTOCOL_TIMEOUT };
    let res = self.send_with_timeout(
        "Page.captureScreenshot",
        json!({
            "format": "png",
            "optimizeForSpeed": false,
            "fromSurface": true,
            "clip": { "x": round(x), "y": round(y), "width": round(width), "height": round(height), "scale": 1 },
            "captureBeyondViewport": !self.attached,
        }),
        timeout,
    )?;
    Ok(res
        .get("data")
        .and_then(Value::as_str)
        .unwrap_or("")
        .to_string())
}
```

```rust
// crates/browser/src/cdp.rs:1760-1783
pub fn screenshot_jpeg(
    &mut self,
    x: f64,
    y: f64,
    width: f64,
    height: f64,
    quality: u32,
) -> CdpResult<String> {
    let res = self.send(
        "Page.captureScreenshot",
        json!({
            "format": "jpeg",
            "quality": quality.min(100),
            "fromSurface": true,
            "clip": { "x": x, "y": y, "width": width.round(), "height": height.round(), "scale": 1 },
            "captureBeyondViewport": !self.attached,
        }),
    )?;
    Ok(res
        .get("data")
        .and_then(Value::as_str)
        .unwrap_or("")
        .to_string())
}
```

`Page::screenshot_clip` and `Page::screenshot_jpeg` send `captureBeyondViewport:
!self.attached`. On an attached page the value is false. The attach scan takes
no full-page image and no element shots. Its visual-contrast pixel reads scroll
a candidate into view when its clip is off screen, so they read the visible
surface.

```rust
// crates/browser/src/cdp.rs:1788-1803
pub fn screenshot_viewport_png(&mut self) -> CdpResult<String> {
    let res = self.send(
        "Page.captureScreenshot",
        json!({
            "format": "png",
            "optimizeForSpeed": true,
            "fromSurface": true,
            "captureBeyondViewport": false,
        }),
    )?;
    Ok(res
        .get("data")
        .and_then(Value::as_str)
        .unwrap_or("")
        .to_string())
}
```

```rust
// crates/browser/src/cdp.rs:1825-1834
pub fn content_size(&mut self) -> CdpResult<(f64, f64)> {
    let res = self.send("Page.getLayoutMetrics", json!({}))?;
    let size = res.get("cssContentSize").or_else(|| res.get("contentSize"));
    let dim = |key: &str| {
        size.and_then(|s| s.get(key))
            .and_then(Value::as_f64)
            .ok_or_else(|| CdpError::new("Page.getLayoutMetrics returned no content size"))
    };
    Ok((dim("width")?, dim("height")?))
}
```

```rust
// crates/browser/src/fullpage.rs:49-58
pub const MAX_SCREENSHOT_WIDTH: f64 = 4096.0;
pub const MAX_ELEMENT_SHOTS: usize = 40;
const MAX_TILES: usize = 240;
const UNIFORM_ROW_SPREAD: u8 = 6;
```

```rust
// crates/browser/src/fullpage.rs (the tile positions)
// tile_positions(extent, step) = 0, step, 2 * step, ... below extent.
// The list has at least one entry. The count is ceil(extent / step).
// A step below 1 returns only [0].
// Columns step by viewport_width. Rows step by viewport_height for a page
// scroller, or by band_bottom - band_top for an inner scroller.
// Reject a plan of more than MAX_TILES (240) tiles.
```

```rust
// crates/browser/src/fullpage.rs:608-709 (the capture origin rule)
// scroll_origin_x: probe only when scrollWidth > clientWidth + 1.
//   Scroll to -scrollWidth, record min(0, scrollX), and restore the scroll.
// capture_width = round(max(viewport_width, min(document_width, MAX_SCREENSHOT_WIDTH)))
// capture_origin_x = if scroll_origin_x >= 0 {
//     0.0
// } else {
//     let cut = (document_width.round() - capture_width).max(0.0);
//     (scroll_origin_x + cut).min(0.0)
// };
// capture_clip_x = capture_origin_x - scroll_origin_x
```

```rust
// crates/browser/src/fullpage.rs (the inner-scroller canvas height and crop)
// top = clamp(scroller.top, 0, viewport_height)
// bottom = clamp(scroller.top + scroller.client_height, 0, viewport_height)
// unrolled = scroller.top + scroller.scroll_height - scroller.scroll_top
//   + max(0, max(viewport_height, page_height) - (scroller.top + scroller.client_height))
// doc_height = round(max(page_height, unrolled))
// height = max(1, min(doc_height, max_height))
// first tile rows: 0..bottom
// last tile rows: top..viewport_height
// first and last tile rows: 0..viewport_height
// any other tile rows: top..bottom
// The last tile is where actual_y + 1 >= maximum_y.
// The tail pastes source rows (viewport_height - wy)..viewport_height at
//   canvas row actual_y - origin + wy; stop when wy < 1 or the scroller moved.
```

```rust
// crates/browser/src/fullpage.rs:288-297 and :345 (the fixed and sticky hide)
// hideFixed = !(row == 0 && col == 0)
// first tile: window.__impeccableShotAnchors = { x: pos.x, y: pos.y, boxes }
// gate: Math.abs(pos.x - anchors.x) + Math.abs(pos.y - anchors.y) >= 1
// box:  Math.abs(r.left - left) + Math.abs(r.top - top) < 0.5
// stuck: Math.abs(r.top - offset) < 0.5 && anchors.y + anchorTop < pos.y - 0.5
// The fixed pass runs once, on the first tile where hideFixed is true.
```

```rust
// crates/core/src/browser/visual.rs:4540-4573
/// Below this many pixels the diff is noise, not a glyph.
pub const GLYPH_MIN_PIXELS: usize = 8;
const GLYPH_CORE_COVERAGE: f64 = 0.9;
const GLYPH_BODY_COVERAGE: f64 = 0.75;
const GLYPH_CHURN_SHARE: f64 = 0.55;
pub const BOX_REPAINTED: &str = "box repainted between captures";
const GLYPH_DIRECTION_MINORITY: f64 = 0.25;
const VERDICT_MEDIAN_DIVERGENCE: f64 = 3.0;
const GROUND_DISAGREEMENT: f64 = 2.0;
```

```rust
// crates/core/src/browser/visual.rs:4609-4673
pub fn pixel_contrast_verdict(
    pixels: &[GlyphPixel],
    clip_pixels: usize,
    surround_ground: Option<f64>,
) -> PixelContrastOutcome {
    if pixels.len() < GLYPH_MIN_PIXELS {
        return PixelContrastOutcome::Unresolved("too few glyph pixels");
    }
    if clip_pixels > 0 && pixels.len() as f64 > clip_pixels as f64 * GLYPH_CHURN_SHARE {
        return PixelContrastOutcome::Unresolved(BOX_REPAINTED);
    }
    let darkened = pixels.iter().filter(|p| p.darkened).count();
    let minority = darkened.min(pixels.len() - darkened);
    if minority as f64 > pixels.len() as f64 * GLYPH_DIRECTION_MINORITY {
        return PixelContrastOutcome::Unresolved("text moved between captures");
    }
    let strongest = pixels.iter().fold(0.0f64, |m, p| math_max(m, p.delta));
    let covered = |share: f64| -> Vec<&GlyphPixel> {
        let floor = strongest * share;
        pixels.iter().filter(|p| p.delta >= floor).collect()
    };
    let mut core_pixels = covered(GLYPH_CORE_COVERAGE);
    if core_pixels.len() < GLYPH_MIN_PIXELS {
        core_pixels = covered(GLYPH_BODY_COVERAGE);
    }
    if core_pixels.len() < GLYPH_MIN_PIXELS {
        return PixelContrastOutcome::Unresolved("too few fully painted glyph pixels");
    }
    if core_pixels.iter().filter(|p| p.off_color).count() * 2 > core_pixels.len() {
        return PixelContrastOutcome::Unresolved("the text is painted by something else");
    }
    if let Some(surround) = surround_ground {
        let under: f64 =
            core_pixels.iter().map(|p| p.ground).sum::<f64>() / core_pixels.len() as f64;
        if luminance_ratio(under, surround) >= GROUND_DISAGREEMENT {
            return PixelContrastOutcome::Unresolved("the hidden text is still painted");
        }
    }
    let mut core: Vec<f64> = core_pixels.iter().map(|p| p.ratio).collect();
    let mut all: Vec<f64> = pixels.iter().map(|p| p.ratio).collect();
    core.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    all.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let measured = percentile(&core, 50.0);
    if !measured.is_finite() || measured <= 0.0 {
        return PixelContrastOutcome::Unresolved("no readable glyph pixels");
    }
    if percentile(&all, 50.0) > measured * VERDICT_MEDIAN_DIVERGENCE {
        return PixelContrastOutcome::Unresolved("verdict disagrees with its own median");
    }
    PixelContrastOutcome::Verdict {
        measured,
        median: measured,
        core_pixels: core.len(),
    }
}
```

```rust
// crates/core/src/browser/visual.rs:2302-2308
pub fn contrast_threshold(font_size: f64, font_weight: f64) -> f64 {
    if font_size >= WCAG_LARGE_TEXT_PX || (font_size >= WCAG_LARGE_BOLD_TEXT_PX && font_weight >= 700.0) {
        3.0
    } else {
        4.5
    }
}
```

```rust
// crates/browser/src/screenshot_contrast.rs:547-553
if !measured.is_finite() || metrics.glyph_pixels < GLYPH_MIN_PIXELS {
    return Ok(PixelMeasure::default());
}
let threshold = num(candidate.get("threshold"));
if measured >= threshold {
    return Ok(PixelMeasure { finding: None, measured: true });
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/browser/src/cdp.rs`, `crates/browser/src/attach.rs`,
`crates/browser/src/discovery.rs`, `crates/browser/src/fullpage.rs`,
`crates/browser/src/screenshot_contrast.rs`,
`crates/browser/src/consent.rs`, `crates/browser/src/overlays.rs`,
`crates/live/src/live_server.rs`, `skill/scripts/live-browser.js`.
