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
- One `--disable-features` list. It includes `DeviceBoundSessions`, which
  otherwise delays the first navigation while the profile store loads.
- `--no-sandbox` only when the caller asked for it.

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
5. Pick the page the caller named. When several pages match, list them and ask
   for a more specific name.
6. Send `Target.attachToTarget` with `flatten: true`.

An attached page is someone else's window. The scan must not change it:

- It never launches or closes the browser.
- It never navigates, reloads, or resizes.
- Screenshots never resize the view and never use `captureBeyondViewport`
  beyond what is on screen.
- A clipped screenshot of an attached page runs under the
  **attached-screenshot timeout: 15 seconds**. A hidden window paints no
  frames and would otherwise hold the scan for the full protocol timeout.
- Closing the page detaches it instead of closing the target.
- Consent and overlay hiding stay off. The person seeded the state they want
  reviewed.

What the attached scan changes, it puts back: the window scroll and every
scroller's scroll, videos the pixel pass paused, and the style element and
marker attributes the passes added. Restoring first cancels the scan's waits,
so page work an evaluation left running cannot move the page again. If the
page cannot be put back, the scan fails and says so.

## 5. Open a page and set up the domains

For a launched browser, the runner creates a page and applies the setup. The
sequence:

1. `Target.createTarget` with `url: "about:blank"`.
2. `Target.attachToTarget` with `flatten: true`.
3. `Page.enable`.
4. `Page.getFrameTree`. This records the main frame and its children.
5. `Page.setLifecycleEventsEnabled` with `enabled: true`.
6. `Page.addScriptToEvaluateOnNewDocument`. The source is the natives prelude.
   It stashes the real built-ins before page script can replace them. See
   section 6.
7. `Runtime.enable`.
8. `Network.enable`.
9. `Performance.enable`.
10. `Log.enable`.
11. `Target.setAutoAttach` with `autoAttach: true`,
    `waitForDebuggerOnStart: true`, `flatten: true`.

The auto-attach covers out-of-process iframes and workers. Each new target gets
`Page.enable`, `Page.setLifecycleEventsEnabled`, `Runtime.enable`, and
`Network.enable`, then `Runtime.runIfWaitingForDebugger`.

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

**Pinned clock.** `Page.addScriptToEvaluateOnNewDocument` with a Date proxy
script. It pins `new Date()`, `Date()`, `Date.now()`, and an argument-less
`Intl.DateTimeFormat` format to one start instant. The clock then advances in
real time. A page that renders the current time or day renders the same state
in every capture pinned to the same instant, while code that measures elapsed
time still sees time pass. Call it before navigation.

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
built-ins whatever the app did to its own. The isolated world also carries a
timer shim, so a hidden window that throttles timers and pauses
`requestAnimationFrame` cannot stall the scan's waits. A navigation ends that
world, and the next evaluation fails instead of reading the new document.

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
attached-screenshot timeout of 15 seconds.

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

### 10.4 Stitched shot

The stitched shot scrolls the page in viewport steps and pastes each tile into
one image. The steps:

1. Measure the geometry. `Page.getLayoutMetrics` gives the viewport and the
   content size. A page-side probe finds an inner scroller when the document
   scrolls less than a quarter viewport and one element scrolls further.
2. Compute the tile positions along the width and the height. Tile rows step
   on from where the last scroll actually landed, so a scroll the page snaps
   short leaves no gap.
3. For each tile, scroll with `window.scrollTo` or the scroller's
   `scrollTo`, wait two animation frames plus a short settle, and take a
   viewport PNG.
4. Paste the rows the tile contributes into the canvas at the document
   position it shows.
5. Hide fixed chrome after the first tile. A chat widget or a cookie bar
   paints on every tile, but a beyond-viewport capture shows it once at the
   top. The hide sets `opacity: 0` with importance, because a child can
   override a hidden parent's `visibility`. Sticky boxes stuck at their
   offset are treated the same way.
6. Stop when the page is at its foot or the capture height is reached.
7. Put the page back to the top.

The limits and safeguards:

- **`MAX_TILES` 240.** More tiles than that and the stitch gives up.
- A page that does not scroll to the next tile (it resets the offset or
  scrolls by transform) would paste one tile over and over. The stitch detects
  it and gives up, and the caller keeps the beyond-viewport capture.
- A tile that does not match the viewport size is an error.

The screenshot records its method: `beyond-viewport` or `stitched`.

### 10.5 Per-element shot

A flagged element past the cut or past the right edge still needs a picture.
The steps:

1. Scroll the element into view. Ancestors through slots and shadow roots are
   scrolled too.
2. When several flagged elements show together in one viewport, they share one
   capture.
3. Hide fixed chrome painted over the element, such as a support appeal pinned
   over the lower part of a phone viewport. The hide is a short list of
   covering layers. It is removed after the shot.
4. Take a viewport JPEG.
5. Record the element's `[x, y, width, height]` inside that image, and the
   list of hidden covers.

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
4. **Score.** The foreground is the before pixel, or the candidate's declared
   text colour when the candidate says so. The background is the after pixel
   under the glyph. The contrast ratio uses the Web Content Accessibility
   Guidelines (WCAG) relative-luminance formula. The surround mean is sampled
   every sixteenth pixel.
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
   prints the verdict, the median, and `need <threshold>:1`.

The clip is sanitized: x and y are floored at 0, width is rounded up and
capped at the viewport width, and height is rounded up and capped at
**320 pixels**. A clip past the document's content box, or off the visual
viewport on an attached page, is scrolled into view first and the scroll put
back after.

When the first hidden reading is refused because most of the clip repainted,
and a wide halo separates the glyphs from their ground, the pass retries with
the `text-shadow` kept. A glow in the ink's own colour is never kept: under
the glyphs it is the ink again.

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
| `GROUND_DISAGREEMENT` | 2.0 | Ground-to-surround ratio that marks hidden text. |
| Contrast pass threshold | 4.5:1 normal, 3.0:1 large | The WCAG text bar. |
| Large text size | 24 CSS pixels, or 18.666 pixels bold | The threshold switch. |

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
in section 17.

1. **Find the browser.** Try the environment variables in order:
   `IMPECCABLE_BROWSER`, then `PUPPETEER_EXECUTABLE_PATH`, then `CHROME_PATH`.
   A variable that is set but names a missing file is an error, never a skip.
   When none is set, walk the standard install locations for Google Chrome,
   Chromium, Microsoft Edge, and Brave, in that order. When nothing is found,
   stop and report the search list.
2. **Own or attach.** An owned page is a launched headless browser plus a new
   blank target. An attached page is a browser someone else runs; connect to
   its `/devtools/browser/<id>` WebSocket and never navigate, reload, resize,
   launch, or close it.
3. **Navigate.** `waitUntil` maps `load` to `load`, `domcontentloaded` to
   `DOMContentLoaded`, `networkidle0` to `networkIdle`, and `networkidle2` to
   `networkAlmostIdle`. Send `Page.navigate` with `url` and the main
   `frameId`. A non-empty `errorText` fails the navigation except
   `net::ERR_HTTP_RESPONSE_CODE_FAILURE`. Then wait for the lifecycle event on
   the main frame and every child frame that started loading, and require a
   new document (the loader id changed or the frame swapped) or a
   same-document navigation.
4. **Viewport shot.** `Page.captureScreenshot` with `format: "png"`,
   `captureBeyondViewport: false`, and no clip.
5. **Clipped shot.** `Page.captureScreenshot` with `format: "png"` and a clip
   `{ "x", "y", "width", "height", "scale": 1 }`. Normalize a negative width
   or height first: when `width < 0`, set `x = x + width` and `width = -width`;
   the same for `y` and `height`. Round all four values. Set
   `captureBeyondViewport` to `false` on an attached page and `true` on an
   owned page. An attached clip runs under the 15 second attached-screenshot
   timeout.
6. **Full-page JPEG.** `Page.captureScreenshot` with `format: "jpeg"`,
   `quality` clamped to at most 100 (default 82), a clip at the capture
   origin with the capture width and height, and `captureBeyondViewport:
   true`. The capture width is the document scroll width, at least the
   viewport and at most 4096 CSS pixels. The capture height is the document
   height cut at 12000 CSS pixels.
7. **Stitched shot.** Tile the page in viewport steps and paste each tile.
   Give up past 240 tiles. Give up when the page refuses to scroll to the
   next tile. A tile that does not match the viewport size is an error.
8. **Per-element shot.** Scroll the element into view, hide fixed chrome over
   it, take a viewport JPEG, and record the element box inside the image.
   Stop past 40 element shots. Elements that show together share one capture.
9. **Pixel contrast.** Two clips of the same text region, one with the text
   painted and one with `color`, `-webkit-text-fill-color`,
   `-webkit-text-stroke-color`, and `text-shadow` hidden. A pixel whose sum of
   absolute red, green, blue, and alpha channel deltas is at least 10 is a
   glyph pixel; a pixel under 10 is the surface beside the glyphs. Score the
   before pixel against the after pixel with the WCAG relative-luminance
   formula. The set answers nothing with fewer than 8 glyph pixels, with more
   than 55 percent of the clip changed, with more than 25 percent of the glyph
   pixels moving in the minority direction, with fewer than 8 core pixels at
   0.9 and then at 0.75 of the strongest delta, when more than half the cores
   are off-color, when the ground under the cores stands 2.0:1 or more away
   from the surround ground, when the verdict is not finite or not positive,
   or when the median of all changed pixels is more than 3.0 times the
   verdict. The verdict is the 50th percentile of the core ratios. It passes
   at or above the candidate threshold: 4.5:1 for normal text, and 3.0:1 for
   text at least 24 CSS pixels, or at least 18.666 CSS pixels and 700 weight.
10. **Timeouts.** Launch waits 30 seconds for the DevTools endpoint. Every CDP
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
