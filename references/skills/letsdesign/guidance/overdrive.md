> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Overdrive

Overdrive pushes an interface past conventional limits. It uses the full power
of the browser to make any part of an interface feel extraordinary: a table
that handles a million rows, a dialog that morphs from its trigger, a form that
validates in real time, a page transition that feels cinematic.

## How to open

Begin your response with one line that names the mode: `OVERDRIVE: entering
overdrive mode.` Then state the proposal step below. Do not write code yet.

## Use it when

- The user asks to make an interface feel extraordinary, not to change what it
  does.
- A specific surface has a performance or effect target that plain Cascading
  Style Sheets (CSS) cannot reach.

## Do not use it when

- The request adds real-time collaboration, offline support, or a new backend.
  Those are product decisions, not interface enhancements.
- The interface has weak design fundamentals. Fix those first with
  [distill.md](distill.md), [quieter.md](quieter.md), or [layout.md](layout.md).
- You are asked to add a second extraordinary moment on top of one that exists.
  Focus creates impact. Excess creates noise.

Context decides what extraordinary means. A particle system on a creative
portfolio is impressive. The same particle system on a settings page is
embarrassing. A settings page with instant optimistic saves and animated state
transitions is extraordinary too. Understand the project's personality and
goals before you decide what fits.

## Propose before building

This command has the highest potential to misfire. Do not jump into
implementation. Follow these steps:

1. Think through two or three different directions. Consider different
   techniques, levels of ambition, and aesthetic approaches. For each
   direction, briefly describe what the result would look and feel like.
2. Get the user's pick before writing any code. Ask the user to choose a
   direction. Put each direction's description and its trade-offs (browser
   support, performance cost, complexity) inside the option itself, so the
   user chooses between things they can read.
3. Proceed only with the direction the user confirms.

Skipping this step risks building something embarrassing that must be thrown
away.

## Assess what extraordinary means here

The right kind of technical ambition depends on the surface. Before choosing a
technique, ask: what would make a user of this specific interface say "that is
nice"?

- **Visual or marketing surfaces** (pages, hero sections, landing pages,
  portfolios): the reaction is often sensory. Use a scroll-driven reveal, a
  shader background, a cinematic page transition, or generative art that
  responds to the cursor.
- **Functional user interfaces** (tables, forms, dialogs, navigation): the
  reaction is in how it feels. Use a dialog that morphs from its trigger via
  View Transitions, a data table that renders 100,000 rows at 60 frames per
  second via virtual scrolling, a form with streaming validation, or
  drag-and-drop with spring physics.
- **Performance-critical interfaces**: the reaction is invisible but felt. Use
  a search that filters 50,000 items without a flicker, a complex form that
  never blocks the main thread, or an image editor that processes near real
  time. The interface just never hesitates.
- **Data-heavy interfaces** (charts and dashboards): the reaction is in
  fluidity. Use Graphics Processing Unit (GPU) accelerated rendering via
  Canvas or WebGL for massive datasets, animated transitions between data
  states, or force-directed graph layouts that settle naturally.

The common thread: the implementation goes beyond what users expect from a web
interface. The technique serves the experience, not the other way around.

## The toolkit

Organized by goal, not by technology name.

### Make transitions feel cinematic

- **View Transitions API** (Application Programming Interface (API);
  same-document: all browsers; cross-document: no Firefox): shared element
  morphing between states. A list item expands into a detail page. A button
  morphs into a dialog. This is the closest thing to native First, Last,
  Invert, Play (FLIP) animations.
- **`@starting-style`** (all browsers): animate elements from `display: none`
  to visible with CSS only, including entry keyframes.
- **Spring physics**: natural motion with mass, tension, and damping instead of
  cubic-bezier. Use a motion library or write your own spring solver.

### Tie animation to scroll position

- **Scroll-driven animations** (`animation-timeline: scroll()`): CSS only, no
  JavaScript. Parallax, progress bars, and reveal sequences driven by scroll
  position. Chrome, Edge, and Safari support it. Firefox needs a flag. Always
  provide a static fallback.

### Render beyond CSS

- **WebGL** (all browsers): shader effects, post-processing, particle systems.
  Use Three.js, OGL, or regl for effects CSS cannot express.
- **WebGPU** (a newer GPU API; Chrome and Edge; Safari 26 and later; Firefox on
  Windows and macOS): next-generation GPU compute, more powerful than WebGL.
  Always fall back to WebGL2. Gate it behind API detection and a
  `navigator.gpu.requestAdapter()` null check, so a blocklisted or headless GPU
  still reaches the fallback.
- **Canvas 2D or OffscreenCanvas**: custom rendering, pixel manipulation, or
  moving heavy rendering off the main thread via Web Workers and
  OffscreenCanvas.
- **Scalable Vector Graphics (SVG) filter chains**: displacement maps,
  turbulence, and morphology for organic distortion effects. These are
  CSS-animatable.

### Make data feel alive

- **Virtual scrolling**: render only visible rows for tables or lists with tens
  of thousands of items. No library is required for simple cases. Use a
  virtualization library for complex ones.
- **GPU-accelerated charts**: Canvas or WebGL data visualization for datasets
  too large for SVG or the Document Object Model (DOM). Use deck.gl or
  custom renderers.
- **Animated data transitions**: morph between chart states rather than
  replacing them. Use a transition library or View Transitions for DOM-based
  charts.

### Animate complex properties

- **`@property`** (all browsers): register custom CSS properties with types.
  This enables animation of gradients, colors, and complex values CSS cannot
  normally interpolate.
- **Web Animations API** (all browsers): JavaScript-driven animations with the
  performance of CSS. Composable, cancellable, reversible. The foundation for
  complex choreography.

### Push performance boundaries

- **Web Workers**: move computation off the main thread. Use for heavy data
  processing, image manipulation, and search indexing.
- **OffscreenCanvas**: render in a Worker thread. The main thread stays free
  while complex visuals render in the background.
- **WebAssembly (WASM)**: near-native performance for computation-heavy
  features such as image processing, physics simulations, and codecs.

### Interact with the device

- **Web Audio API**: spatial audio, audio-reactive visualizations, and sonic
  feedback. It requires a user gesture to start.
- **Device APIs**: orientation, ambient light, geolocation. Use sparingly and
  always with user permission.

## Implement with discipline

### Progressive enhancement is non-negotiable

Every technique must degrade gracefully. The experience without the
enhancement must still be good.

```css
@supports (animation-timeline: scroll()) {
  .hero { animation-timeline: scroll(); }
}
```

```javascript
if ('gpu' in navigator && await navigator.gpu.requestAdapter()) { /* WebGPU */ }
else if (canvas.getContext('webgl2')) { /* WebGL2 fallback */ }
/* The CSS-only fallback must still look good. */
```

### Performance rules

- Target 60 frames per second. If a device drops below 50, simplify.
- Lazy-initialize heavy resources (WebGL contexts, WASM modules) only when near
  the viewport.
- Pause off-screen rendering. Kill what you cannot see.
- Test on real mid-range devices, not only your development machine.

### Polish is the difference

The gap between "cool" and "extraordinary" is in the last 20 percent of
refinement: the easing curve on a spring, the timing offset in a staggered
reveal, the subtle secondary motion that makes a transition feel physical. Do
not ship the first version that works. Ship the version that feels inevitable.

## Absolute bans

Never:

- ship effects that cause jank on mid-range devices;
- use bleeding-edge APIs without a functional fallback;
- add sound without explicit user opt-in;
- use technical ambition to mask weak design fundamentals;
- layer multiple competing extraordinary moments.

## Procedure

1. Assess what extraordinary means for this surface. See the four surface types
   above.
2. Propose two or three directions with trade-offs. Get the user's pick.
3. Build only the confirmed direction with progressive enhancement.
4. Verify in the browser, not from code. An effect that technically runs can
   still stutter, ease wrong, or land on the wrong frame. Aim the checks at
   timing, easing, and smoothness.
5. Batch the fixes between looks, and keep refining until the effect is
   extraordinary.
6. Run the result on a phone, a tablet, and a mid-range machine.

## Evidence to collect

Verification needs a live browser surface. A static snapshot cannot prove
timing, easing, or smoothness over time. See
[../tools/inbrowser_extraction.md](../tools/inbrowser_extraction.md).

Run the checks runner over the target:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The overdrive scan is this check set. A reader who has no runner can
implement each check from the numbered algorithm below. The full per-check
spec, examples, and fallback scripts live in `../checks/`.

### The overdrive checks

1. `script-error` (error). Fail a first-party uncaught exception. Advisory,
   not a failure: an ad-tech vendor error, a React recoverable hydration
   error (`Minified React error #` 418, 419, 422, 423, or 425), or an
   `AbortError` with `The play() request was interrupted`. Cap each of the
   three classes at 3, counted separately in arrival order.
2. `bounce-easing` (advisory). The same rule as in [animate.md](animate.md):
   fail a bounce, elastic, wobble, jiggle, or spring animation name, the
   `animate-bounce` class, or a `cubic-bezier` whose `y1` or `y2` is below
   -0.1 or above 1.1, unless the page keyframes for every bounce-named name
   only pulse.

### Embedded source

```rust
// crates/foundation/src/registry.rs:812-844
pub fn rule_scopes() -> Vec<&'static str> {
    let mut out: Vec<&'static str> = Vec::new();
    for rule in all_antipatterns() {
        for scope in rule.scopes.unwrap_or(&[]) {
            if !out.contains(scope) {
                out.push(scope);
            }
        }
    }
    out
}

pub fn filter_by_scopes<F, G>(findings: Vec<F>, scopes: &[&str], antipattern_of: G) -> Vec<F>
where
    G: Fn(&F) -> &str,
{
    if scopes.is_empty() {
        return findings;
    }
    findings
        .into_iter()
        .filter(|f| {
            get_antipattern(antipattern_of(f))
                .and_then(|rule| rule.scopes)
                .unwrap_or(&[])
                .iter()
                .any(|scope| scopes.contains(scope))
        })
        .collect()
}
```

```rust
// crates/core/src/script_errors.rs (recoverable hydration list)
pub const REACT_RECOVERABLE_HYDRATION_ERRORS: &[u32] = &[418, 419, 422, 423, 425];
```

```rust
// crates/browser/src/lib.rs (error cap)
pub const SCRIPT_ERROR_CAP: usize = 3;
```

Record a screen capture from the live browser for the wow, removal, device, and
context tests below.

## Report

Return, in order:

1. the direction the user picked and its trade-offs;
2. the technique and its progressive-enhancement fallback;
3. the performance measurements on each test device;
4. the four tests and their results:
   - **Wow test:** show it to someone who has not seen it. Do they react?
   - **Removal test:** take it away. Does the experience feel diminished?
   - **Device test:** run it on a phone, a tablet, and a mid-range machine.
     Is it still smooth?
   - **Context test:** does it make sense for this brand and audience?
5. one line naming what you did not test and why.

"Technically extraordinary" is not about using the newest API. It is about
making an interface do something users did not think a website could do.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/overdrive.md`.
