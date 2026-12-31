> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Adapt

Adapt an existing design to a different context: another screen size, device,
platform, or use case. The trap is treating adaptation as scaling. The job is
rethinking the experience for the new context.

## When to use

Use this for a web surface, mobile web included, that must work in a new
context: desktop to mobile, mobile to desktop, tablet, print, or email.

Do not use it for a native platform (`ios`, `android`, or `adaptive`). Native
work routes to [adapt.native.md](adapt.native.md). Do not use it when the
context is unchanged; that is [polish.md](polish.md).

## Procedure

### 1. Assess the adaptation challenge

- **The source context.** What was it designed for? What assumptions did it
  make: a large screen, a mouse, a fast connection? What works well now?
- **The target context.** Device, input method, screen size, connection, and
  usage. On-the-go or at a desk? A quick glance or focused reading? What do
  users expect on this platform?
- **The challenges.** What will not fit? What will not work, such as hover on
  touch or tiny touch targets? What is inappropriate, such as desktop patterns
  on mobile?

Adaptation rethinks the experience. It does not scale pixels.

### 2. Plan the adaptation strategy

**Desktop to mobile.** One column instead of several. Vertical stacking. Full
width. Bottom navigation instead of top or side. Touch targets of at least 44
by 44 pixels (px), not hover-dependent. Bottom sheets instead of dropdowns. Controls
within thumb reach. Progressive disclosure. Shorter text. Body text at least 16
px.

**Tablet.** Two columns, not one or three. Side panels for secondary content.
Master-detail views. Support both touch and pointer. Adapt to orientation.

**Mobile to desktop.** Multiple columns that use the horizontal space. A
side navigation that is always visible. Several information panels at once.
Fixed widths with a maximum, not a stretch to a 4K screen. Hover states for
extra information, keyboard shortcuts, and drag and drop where helpful.

**Print.** Page breaks at logical points. Remove navigation, footer, and
interactive elements. Prefer black and white or a limited palette. Add page
numbers, headers, footers, and metadata. Expand shortened content such as full
Uniform Resource Locators (URLs).

**Email.** A narrow width, at most 600 px. One column only. Use inline
Cascading Style Sheets (CSS). Use table-based layouts for client
compatibility. Large, obvious calls to action. No hover states. Deep-link
complex interactions to the web app.

### 3. Implement the adaptations

Choose breakpoints where the design breaks, not by device list. Three usually
suffice: 640, 768, and 1024 px. Use `clamp()` for fluid values without a
breakpoint.

- Use Cascading Style Sheets (CSS) Grid or Flexbox to reflow layouts. Use
  container queries to adapt to the container, not the viewport. Use media
  queries for different contexts.
- Detect input method, not only screen size. A laptop can have a touchscreen. A
  tablet can have a keyboard. Use `pointer: fine` or `coarse` and `hover:
  hover` or `none` queries. Never rely on hover for function.
- Handle the notch with safe areas:

```css
body {
  padding-top: env(safe-area-inset-top);
  padding-bottom: env(safe-area-inset-bottom);
  padding-left: env(safe-area-inset-left);
  padding-right: env(safe-area-inset-right);
}
```

Enable `viewport-fit=cover` in the meta tag. Use responsive images with
`srcset` width descriptors and `sizes`, and the `picture` element for art
direction. Transform complex navigation to a drawer on mobile. Keep a
persistent side navigation on desktop.

### 4. Verify across the contexts

Test on real devices, not only emulation. Test both orientations. Test Safari,
Chrome, Firefox, and Edge. Test touch, mouse, and keyboard. Test a very small
screen at 320 px and a very large screen. Test a throttled connection.

Custom controls need their own round. A slider can pass every width check and
still refuse to drag on a touch device:

- **Primary gesture.** Tap it and confirm it responds. Then drag it with the
  target input method. The drag must complete, not only start.
- **Scroll across it.** A swipe along the page's scroll axis must scroll the
  page, not activate the control. A drag that starts on the control along its
  axis must move the control, not the page. Neither failure throws an error, so
  try both.
- **Evidence.** Say what produced the evidence: an emulated viewport,
  synthesized touch input, which engine ran it, or a physical device.
  Screenshots verify layout, never a gesture. Name what stayed untested.

## Invariants

- Do not hide core functionality on mobile. If it matters, make it work.
- Do not assume a desktop device is powerful. Consider older machines and
  accessibility.
- Keep one information architecture across contexts. Different structures
  confuse.
- Do not use a separate mobile codebase. Feature detection beats device
  detection.
- Do not forget landscape, tablet, or touch on desktop.
- The mobile-first pattern starts with base mobile styles and layers complexity
  with `min-width`. Desktop-first loads unnecessary styles on mobile.

## Evidence

The layout and overflow rules run through the detect pass:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

If there is no runner, use the matching check files in `../checks/`:

- Column overflow: `check-first-viewport-column-overflow.md`,
  `check-body-text-viewport-edge.md`.
- Text overflow and clipping: `check-text-overflow.md`,
  `check-clipped-overflow-container.md`.
- Text size and touch targets: `check-tiny-text.md`,
  `check-undersized-ui-text.md`.

The touch and gesture rules need a live browser that can synthesize touch, or
a physical device. A resized viewport proves layout, never a gesture.

## Report shape

Return:

1. The source context, the target context, and the challenges found.
2. The strategy per target context.
3. The breakpoints and layout techniques used.
4. The check results, each finding judged in context.
5. The gesture evidence: what produced it and what stayed untested.

When the adaptation feels native to each context, hand off to [polish.md](polish.md)
for the final pass.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/adapt.md`.
