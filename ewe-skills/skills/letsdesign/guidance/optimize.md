> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Optimize

Performance is a feature. Find the actual bottleneck for this interface, fix
it, then measure. Do not optimize what is not slow.

## When to use

Use this when a specific surface feels slow, when the Core Web Vitals miss
their targets, or when the bundle is visibly too large.

Do not use it on a surface nobody reports as slow. Optimizing without a
measurement spends effort on things that do not matter. Do not use it on a
native surface; use [ios.md](ios.md) and [android.md](android.md).

## Procedure

### 1. Measure the current state

- **Core Web Vitals:** Largest Contentful Paint (LCP), Interaction to Next Paint
  (INP), Cumulative Layout Shift (CLS).
- **Load time:** time to interactive, first contentful paint (FCP).
- **Bundle size:** JavaScript, Cascading Style Sheets (CSS), image sizes.
- **Runtime:** frame rate, memory, Central Processing Unit (CPU) usage.
- **Network:** request count, payload sizes, the waterfall.

Measure before and after. A bottleneck is a measured fact, not a guess.

### 2. Find the bottleneck

What is slow: initial load, interactions, or animations? What causes it: large
images, expensive JavaScript, or layout thrashing? How bad is it: visible,
annoying, or blocking? Who is affected: everyone, mobile only, or slow
connections only?

### 3. Fix the loading performance

**Images.** Use modern formats such as WebP and AVIF. Size them correctly: do
not load a 3000 pixel image for a 300 pixel slot. Lazy-load below the fold. Use
responsive sources with `srcset` and the `picture` element. Compress at 80 to
85 percent quality. Serve through a Content Delivery Network (CDN).

**JavaScript bundle.** Split code by route and component. Tree-shake unused
code. Remove unused dependencies. Lazy-load non-critical code and large
components.

**CSS.** Remove unused CSS. Inline the critical CSS and defer the rest. Use CSS
containment for independent regions.

**Fonts.** Use `font-display: swap` or `optional`. Subset fonts to the
characters you need. Preload critical fonts. Limit the weights loaded.

**Loading strategy.** Load critical resources first. Preload critical assets.
Prefetch likely next pages. Use HyperText Transfer Protocol version 2 (HTTP/2)
or 3 for multiplexing.

### 4. Fix the rendering performance

Do not thrash the layout. Read all the layout values first, then write:

```javascript
// Bad: alternating reads and writes force a reflow each pass.
// Good: batch the reads, then batch the writes.
const heights = elements.map(el => el.offsetHeight);
elements.forEach((el, i) => {
  el.style.height = heights[i] * 2;
});
```

Use CSS `contain` for independent regions. Keep the Document Object Model (DOM)
shallow and small. Use `content-visibility: auto` for long lists. Virtualize
very long lists.

Use `transform` and `opacity` for reliable movement. Blur, filters, masks, clip
paths, shadows, and color shifts are allowed when they create real polish, but
bound the expensive areas. Do not casually animate layout-driving properties
such as `width`, `height`, `top`, `left`, and margins. Use `will-change` only
for a known expensive animation, and remove it at rest.

### 5. Fix the animation and framework cost

Keep the frame budget at 16 milliseconds for 60 frames per second. Use
`requestAnimationFrame` for JavaScript animations. Debounce or throttle scroll
handlers. Prefer CSS animations. Avoid long-running JavaScript during
animations. Use an `IntersectionObserver` to detect when an element enters the
viewport.

In a framework, memoize expensive components and computed values, virtualize
long lists, split routes, and avoid inline function creation in render. Minimize
re-renders. Debounce expensive operations.

### 6. Fix the network cost

Combine small files. Use Scalable Vector Graphics (SVG) sprites for icons.
Inline small critical assets. Remove unused third-party scripts. Use
Application Programming Interface (API) pagination. Do not load everything.
Use response compression such as gzip or brotli.
Set HTTP caching headers. Serve static assets through a CDN. For slow
connections, adapt loading to the connection, use optimistic updates, and
prioritize requests.

### 7. Hit the Core Web Vitals targets

| Metric | Target | What to do |
|---|---|---|
| LCP | under 2.5 seconds | Optimize hero images, inline critical CSS, preload key resources, use a CDN, render on the server. |
| INP | under 200 milliseconds | Break up long tasks, defer non-critical JavaScript, use web workers, reduce JavaScript execution time. |
| CLS | under 0.1 | Set dimensions on images and videos, reserve space, use `aspect-ratio`, do not inject content above existing content. |

### 8. Verify the improvement

Compare the before and after scores. Track real users, not only a lab machine.
Test a low-end device and a throttled connection. Confirm no functionality
regressed. Ask whether it feels faster.

## Invariants

- Measure before and after. Never optimize a guess.
- Optimize the biggest bottleneck first. Skip micro-optimizations while a major
  issue stands.
- Do not sacrifice accessibility for performance.
- Do not break functionality while optimizing.
- Do not use `will-change` everywhere. It creates layers and uses memory.
- Do not lazy-load above-the-fold content.
- Remember mobile: slower devices and slower connections.

## Evidence

The detect verb reads declared values, not runtime performance. It cannot
measure frame rate, load time, or layout shift. For those, use a live browser
surface and a tool such as Lighthouse, WebPageTest, or the browser performance
panel. Read the surface limits in `../checks/README.md` and the browser probe
route in `../tools/inbrowser_extraction.md`.

For declared-value checks, run:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

If there is no runner, `../checks/check-buried-raster.md` covers an image
region drawn in code, and `../checks/check-broken-image.md` covers broken image
loading. The rest of the performance evidence needs a live browser. If no live
browser is available, report `unknown` for the time-based metrics and say what
is missing.

## Report shape

Return:

1. The measured baseline and the bottleneck found.
2. Each change made and the metric it targets.
3. The before and after numbers on real devices.
4. The Core Web Vitals against their targets.
5. Any check that did not run and why.

When the user-facing numbers move, hand off to [polish.md](polish.md) for the
final pass.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/optimize.md`.
