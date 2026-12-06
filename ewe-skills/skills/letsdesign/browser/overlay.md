# Overlay: outlines, labels, the banner, and the spotlight

> **Attribution.** This skill is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
> Source: `browser-bundle/40-overlay.js`. Keep this notice in every derived
> file.

`40-overlay.js` is the presentation layer. It draws an outline and a label per
flagged element, a page-level banner, and a hover spotlight, and it toggles
their visibility. It is pure presentation over a findings list: no rules, no
thresholds, no snippet strings. The rule names and categories come from the
registry it is handed.

## 1. What it does and where it runs

It runs in the page, inside the in-page bundle where `50-scan.js` calls it,
and as `overlay.js` in the extension's content script. It mounts plain
HyperText Markup Language (HTML) `div` elements onto `document.body`, so it
works on any page that lets a script append to the body.

## 2. The public API and data shape

```text
createImpeccableOverlay({ extensionMode, antipatterns }) -> {
  highlight(el, findings), showPageBanner(findings), clearOverlays(),
  remove(), toggleOverlays() -> visible, spotlight(target),
  unspotlight(), highlightSelector(selector), setFirstScanDone(),
  overlays, TYPE_LABELS, RULE_CATEGORY,
}
```

`antipatterns` is the registry slice: an array of `{ id, name, category }`.
`TYPE_LABELS` maps an id to its lowercase name. `RULE_CATEGORY` maps an id to
its category, defaulting to `quality`. A finding is the object the scan
produced: `{ type` or `id`, `detail` or `snippet` `}`.

## 3. How it works internally

### The brand tokens and the injected style sheet

The marker is one gold across light and dark pages. The label is dark ink on
gold. The page-level banner is paper, not gold.

```js
// browser-bundle/40-overlay.js:31-53
  const BRAND_COLOR = 'oklch(84% 0.19 80.46)';
  const BRAND_COLOR_HOVER = 'oklch(74% 0.18 80)';
  const LABEL_INK = 'oklch(14% 0.018 95)';
  const LABEL_BG = BRAND_COLOR;
  const OUTLINE_COLOR = BRAND_COLOR;
  const GLOW = '0 0 0 3px oklch(84% 0.19 80.46 / 0.20), 0 0 12px oklch(84% 0.19 80.46 / 0.45)';
  const GLOW_HOVER = '0 0 0 3px oklch(74% 0.18 80 / 0.28), 0 0 16px oklch(74% 0.18 80 / 0.6)';
  const PAPER = 'oklch(97.8% 0 0)';
  const PAPER_INK = 'oklch(13% 0 0)';
  const PAPER_MUTED = 'oklch(46% 0 0)';
  const PAPER_GRAY = 'oklch(92% 0 0)';
  const GOLD_LINE = 'oklch(77% 0.13 82)';
  const BANNER_LIFT = '0 1px 0 oklch(13% 0 0 / 0.10), 0 6px 18px oklch(0% 0 0 / 0.35)';
  const MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
  const SANS = 'system-ui, -apple-system, "Segoe UI", sans-serif';
```

One style element carries the reveal animation, the hover state, the spotlight
dim, the backdrop, and the hidden toggle. The key rules:

```js
// browser-bundle/40-overlay.js:57-107 (abridged)
  styleEl.textContent = `
    @keyframes impeccable-reveal {
      from { opacity: 0; }
      to { opacity: 1; }
    }
    .impeccable-overlay:not(.impeccable-banner) {
      pointer-events: none;
      outline: 1px solid ${OUTLINE_COLOR};
      box-shadow: ${GLOW};
      border-radius: 4px;
      transition: outline-color 0.15s ease, box-shadow 0.15s ease;
      animation: impeccable-reveal 0.4s cubic-bezier(0.16, 1, 0.3, 1) both;
      animation-play-state: paused;
      border-top-left-radius: 0;
    }
    .impeccable-overlay.impeccable-visible {
      animation-play-state: running;
    }
    .impeccable-overlay.impeccable-hover {
      outline-color: ${BRAND_COLOR_HOVER};
      box-shadow: ${GLOW_HOVER};
      z-index: 100001 !important;
    }
    .impeccable-overlay.impeccable-spotlight-dimmed {
      opacity: 0.15 !important;
      animation: none !important;
      filter: blur(3px);
    }
    .impeccable-hidden .impeccable-overlay${extensionMode ? '' : ':not(.impeccable-banner)'} {
      display: none !important;
    }
  `;
```

The reveal animation is paused until the overlay gets `impeccable-visible`, so
the IntersectionObserver, not the stylesheet, drives the stagger.

### Positioning: fixed versus absolute, and the modal top layer

`isInFixedContext` answers whether the overlay's target is inside a context
that is positioned fixed. It starts at the target element itself and walks up
through `parentElement`, stopping before `document.body`. For every node on
the walk it reads `getComputedStyle(p).position`. It returns `true` the moment
any computed position equals the exact string `'fixed'`, and `false` only
after the walk ends with no fixed ancestor:

```js
// browser-bundle/40-overlay.js:183-190
  function isInFixedContext(el) {
    let p = el;
    while (p && p !== document.body) {
      if (getComputedStyle(p).position === 'fixed') return true;
      p = p.parentElement;
    }
    return false;
  }
```

The loop condition is `p && p !== document.body`, so `document.body` itself is
never checked. The two fixed conditions are: the overlay mounts in the live
top-layer host `#impeccable-live-top-layer` (itself a fixed box), or the
target element or any ancestor before `document.body` has a computed
`position` of `fixed`. When either holds, the overlay is `position: fixed` and
takes viewport-relative coordinates (`rect.top - 2`, `rect.left - 2`). When
neither holds, it is `position: absolute` and takes document-relative
coordinates (`rect.top + scrollY - 2`, `rect.left + scrollX - 2`).

```js
// browser-bundle/40-overlay.js:192-231
  function positionOverlay(overlay) {
    const el = overlay._targetEl;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (overlay._isFixed) {
      overlay.style.top = `${rect.top - 2}px`;
      overlay.style.left = `${rect.left - 2}px`;
    } else {
      overlay.style.top = `${rect.top + scrollY - 2}px`;
      overlay.style.left = `${rect.left + scrollX - 2}px`;
    }
    overlay.style.width = `${rect.width + 4}px`;
    overlay.style.height = `${rect.height + 4}px`;
  }

  function placeOverlay(overlay) {
    const host = document.getElementById('impeccable-live-top-layer');
    const mount = host && host.parentNode.contains(overlay._targetEl) ? host : document.body;
    if (overlay.parentNode !== mount) mount.appendChild(overlay);
    overlay._isFixed = mount === host || isInFixedContext(overlay._targetEl);
    overlay.style.position = overlay._isFixed ? 'fixed' : 'absolute';
  }
```

A modal `<dialog>` paints in the browser's top layer and makes everything
outside its subtree inert. Live mode parks a popover
(`#impeccable-live-top-layer`) inside the topmost open dialog; an outline whose
target is inside that dialog mounts there, in viewport coordinates, because
the host is a fixed box. Live fires an `impeccable-live-top-layer` event on
every move of the host, and the overlay re-places each outline:

```js
// browser-bundle/40-overlay.js:224-230
  document.addEventListener('impeccable-live-top-layer', () => {
    for (const o of overlays) {
      if (!o._targetEl) continue;
      placeOverlay(o);
      positionOverlay(o);
    }
  });
```

### The highlight: outline, label, and cycle buttons

```js
// browser-bundle/40-overlay.js:315-342, 405-453 (abridged)
  const highlight = function(el, findings) {
    if (el._impeccableOverlay) detachOverlay(el._impeccableOverlay);
    const hasSlop = findings.some(f => RULE_CATEGORY[f.type || f.id] === 'slop');

    const outline = document.createElement('div');
    outline.className = 'impeccable-overlay';
    outline._targetEl = el;
    Object.assign(outline.style, { zIndex: '99999', boxSizing: 'border-box' });

    const entries = findings.map(f => {
      const name = TYPE_LABELS[f.type || f.id] || f.type || f.id;
      const prefix = RULE_CATEGORY[f.type || f.id] === 'slop' ? '✦ ' : '';
      return { name: prefix + name, detail: f.detail || f.snippet };
    });
    const allText = entries.map(e => e.name).join(', ');

    const label = document.createElement('div');
    label.className = 'impeccable-label';
    Object.assign(label.style, {
      position: 'absolute', bottom: '100%', left: '-2px',
      display: 'flex', alignItems: 'center',
      whiteSpace: 'nowrap',
      fontSize: '10px', fontWeight: '600', letterSpacing: '0.06em',
      textTransform: 'uppercase',
      color: LABEL_INK, lineHeight: '14px',
      background: LABEL_BG,
      fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace',
      borderRadius: '3px 3px 0 0',
    });

    const textSpan = document.createElement('span');
    textSpan.style.padding = '3px 8px';
    textSpan.textContent = allText;
    label.appendChild(textSpan);
    outline.appendChild(label);

    // Start hidden; the IntersectionObserver will show it once the target is rendered
    outline.style.display = 'none';
    outline._staggerIndex = overlayIndex++;
    el._impeccableOverlay = outline;
    visibilityObserver.observe(el);

    outline._checkLabel = () => {
      if (entries.length > 1 && label.offsetWidth > outline.offsetWidth) {
        enableCycleMode();
      }
    };

    const onMouseEnter = () => {
      isHovered = true;
      outline.classList.add('impeccable-hover');
      if (cycleMode) {
        updateCycleText();
      } else {
        textSpan.textContent = entries.map(e => e.detail).join(' | ');
      }
    };
    const onMouseLeave = () => {
      isHovered = false;
      outline.classList.remove('impeccable-hover');
      textSpan.textContent = cycleMode ? entries[cycleIndex].name : allText;
    };
    el.addEventListener('mouseenter', onMouseEnter);
    el.addEventListener('mouseleave', onMouseLeave);
    outline._cleanup = () => {
      el.removeEventListener('mouseenter', onMouseEnter);
      el.removeEventListener('mouseleave', onMouseLeave);
    };

    placeOverlay(outline);
    positionOverlay(outline);
    overlays.push(outline);
  };
```

When an element carries more than one finding and the joined names are wider
than the outline, `enableCycleMode` (`40-overlay.js:362-403`) adds previous
and next buttons to the label and cycles one name at a time. Hover shows the
detail text of the current entry.

### The reveal stagger

A single IntersectionObserver with a huge root margin counts every rendered
element as intersecting while `display: none`, closed `<details>`, and hidden
modals do not (`40-overlay.js:260-286`). On first intersection it sets the
stagger delay, capped at 600 milliseconds, and adds `impeccable-visible`. On
later scans `setFirstScanDone()` suppresses the animation, so reveals are
instant.

```mermaid
flowchart TD
    A[highlight] --> B[overlay display none]
    B --> C[visibilityObserver.observe el]
    C --> D{rendered?}
    D -->|no| B
    D -->|yes| E[first reveal?]
    E -->|first scan| F[stagger delay up to 600ms then reveal]
    E -->|after setFirstScanDone| G[reveal instantly no animation]
    F --> H[impeccable-visible]
    G --> H
    H --> I{entries count > 1 and label wider than outline?}
    I -->|yes| J[enableCycleMode prev/next buttons]
    J --> K[hover shows current entry detail]
```

### The page-level banner

```js
// browser-bundle/40-overlay.js:455-473 (abridged)
  const showPageBanner = function(findings) {
    if (!findings.length) return;
    const banner = document.createElement('div');
    banner.className = 'impeccable-overlay impeccable-banner';
    Object.assign(banner.style, {
      position: 'fixed', top: '0', left: '0', right: '0', zIndex: '100000',
      background: PAPER, color: PAPER_INK,
      borderBottom: `1px solid ${GOLD_LINE}`,
      boxShadow: BANNER_LIFT,
      fontFamily: SANS, fontSize: '12px',
      display: 'flex', alignItems: 'center', pointerEvents: 'auto',
      height: '36px', overflow: 'hidden', maxWidth: '100vw',
      transform: 'translateY(-100%)',
      transition: 'transform 0.4s cubic-bezier(0.16, 1, 0.3, 1)',
    });
    requestAnimationFrame(() => requestAnimationFrame(() => {
      banner.style.transform = 'translateY(0)';
    }));
    document.body.appendChild(banner);
    overlays.push(banner);
  };
```

The banner starts translated off-screen and slides down over two frames. It
carries a lit gold dot, a horizontally scrollable row of finding tags and
details, and, in standalone mode only, a visibility toggle and a close button
(`40-overlay.js:476-564`).

### The spotlight

```js
// browser-bundle/40-overlay.js:126-160
  function updateSpotlightClipPath() {
    if (!spotlightBackdrop || !spotlightTarget) return;
    const r = spotlightTarget.getBoundingClientRect();
    const inset = 3;
    const radius = 5;
    const x1 = r.left - inset;
    const y1 = r.top - inset;
    const x2 = r.right + inset;
    const y2 = r.bottom + inset;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const path = `M0 0H${vw}V${vh}H0Z M${x1 + radius} ${y1}H${x2 - radius}A${radius} ${radius} 0 0 1 ${x2} ${y1 + radius}V${y2 - radius}A${radius} ${radius} 0 0 1 ${x2 - radius} ${y2}H${x1 + radius}A${radius} ${radius} 0 0 1 ${x1} ${y2 - radius}V${y1 + radius}A${radius} ${radius} 0 0 1 ${x1 + radius} ${y1}Z`;
    spotlightBackdrop.style.clipPath = `path(evenodd, "${path}")`;
  }

  function showSpotlight(target) {
    if (!target || !target.getBoundingClientRect) return;
    if (window.__IMPECCABLE_CONFIG__?.spotlightBlur === false) {
      spotlightTarget = target;
      return;
    }
    spotlightTarget = target;
    const bd = getSpotlightBackdrop();
    updateSpotlightClipPath();
    bd.classList.add('impeccable-visible');
  }
```

The backdrop is a full-viewport fixed `div` with a backdrop blur, clipped with
an evenodd path that cuts a rounded hole at the target. `highlightSelector`
(`40-overlay.js:590-613`) scrolls the target into view, marks every other
overlay `impeccable-spotlight-dimmed`, and forces the matching one visible.

### Toggle and teardown

`toggleOverlays` flips the `impeccable-hidden` class on `document.body` and
returns the new visibility. `clearOverlays` detaches every overlay and resets
the stagger index. `remove` also drops the style element, the backdrop, and
the hidden class.

```mermaid
flowchart TD
    A[highlight el findings] --> B[detach old overlay]
    B --> C[build outline + label entries]
    C --> D[visibilityObserver.observe el]
    D --> E{rendered?}
    E -->|no| F[display none]
    E -->|yes| G[stagger delay then impeccable-visible]
    C --> H[placeOverlay chooses body or top-layer host]
    H --> I[positionOverlay fixed or absolute]
    I --> J[overlays.push]
    K[showPageBanner] --> L[slide-down paper bar]
    M[highlightSelector] --> N[scroll into view]
    N --> O[spotlight evenodd clip hole]
    O --> P[dim all other overlays]
```

## 4. Reproduce it

The overlay is DOM only, so it is fully reproducible without the WASM core.

1. Create one style element with the outline, hover, and hidden rules.
2. For each flagged element, append an absolutely positioned `div` whose rect
   is the element's bounding rect plus a small inset.
3. Add a label `div` above the outline with the finding names.
4. Use an IntersectionObserver to reveal each outline once its target renders.
5. For the spotlight, clip a fixed backdrop with an evenodd path that cuts a
   hole at the target.

A minimal outline and label:

```js
// Reproduce a single outline + label without the Impeccable bundle.
const style = document.createElement('style');
style.textContent = `
  .impeccable-overlay { position: absolute; outline: 1px solid oklch(84% 0.19 80.46);
    box-shadow: 0 0 0 3px oklch(84% 0.19 80.46 / 0.20); border-radius: 4px; pointer-events: none; }
  .impeccable-label { position: absolute; bottom: 100%; left: -2px; white-space: nowrap;
    font: 600 10px ui-monospace, monospace; letter-spacing: 0.06em; text-transform: uppercase;
    color: oklch(14% 0.018 95); background: oklch(84% 0.19 80.46); padding: 3px 8px;
    border-radius: 3px 3px 0 0; }`;
document.head.appendChild(style);

function highlight(el, findings) {
  const r = el.getBoundingClientRect();
  const outline = document.createElement('div');
  outline.className = 'impeccable-overlay';
  outline.style.top = `${r.top + scrollY - 2}px`;
  outline.style.left = `${r.left + scrollX - 2}px`;
  outline.style.width = `${r.width + 4}px`;
  outline.style.height = `${r.height + 4}px`;
  const label = document.createElement('div');
  label.className = 'impeccable-label';
  label.textContent = findings.map((f) => f.type).join(', ');
  outline.appendChild(label);
  document.body.appendChild(outline);
}
```

## 5. Limits

- It is presentation only. It needs the findings from a scan; it cannot decide
  anything.
- It needs a live page to append to and to read bounding rects.
- The outlines are separate `div` elements, not drawn inside the page's own
  nodes, so a page that changes layout must trigger a reposition (scroll,
  resize, transition end, or the live top-layer event).
- It reads the top document. A cross-origin frame's elements are not outlined.

## 6. Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `browser-bundle/40-overlay.js`.
