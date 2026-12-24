> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Harden

Designs that only work with perfect data are not production-ready. Harden the
interface against the inputs, errors, languages, and network conditions that
real users will throw at it.

## When to use

Use this before release on a web surface that already passes its basic build.
Use it when the interface must survive long text, empty data, slow networks,
assistive technology, and languages other than English.

Do not use it to fix visual style or hierarchy. That work belongs to
[polish.md](polish.md). Do not use it for a native surface. Use [ios.md](ios.md)
and [android.md](android.md) for a native surface.

## Procedure

### 1. Assess the hardening needs

Find the weak points and the edge cases. Test three areas.

**Extreme inputs:**

- Very long text: names, descriptions, titles.
- Very short text: empty, a single character.
- Special characters: emoji, right-to-left (RTL) text, accents.
- Large numbers: millions, billions.
- Many items: more than 1000 list items, more than 50 options.
- No data: empty states.

**Error scenarios:**

- Network failures: offline, slow, timeout.
- Application Programming Interface (API) errors: 400, 401, 403, 404, 429, 500.
- Validation errors, permission errors, rate limits, concurrent operations.

**Internationalization (i18n):**

- Long translations. German is often 30 percent longer than English.
- RTL languages: Arabic, Hebrew.
- Character sets: Chinese, Japanese, Korean, emoji.
- Date, time, number, and currency formats.

A design that only works with perfect data is not production-ready.

### 2. Harden the text layout

Long text must wrap or truncate without breaking the layout.

```css
/* Single line with an ellipsis. */
.truncate {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Multiple lines, clamped. */
.line-clamp {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* Allow wrapping. */
.wrap {
  word-wrap: break-word;
  overflow-wrap: break-word;
  hyphens: auto;
}
```

A flex or grid child needs `min-width: 0` before it can shrink below its
content size. Without it, the item overflows its container. Use `clamp()` for
fluid type. Keep body text at least 16 pixels (px) on mobile. Test zoom to 200
percent. Make containers expand with the text.

### 3. Harden the internationalization

Add a 30 to 40 percent space budget for translated text. Use flex or grid that
adapts to content. Do not fix a text container's width. Use logical properties
so one layout serves both directions:

```css
margin-inline-start: 1rem; /* Not margin-left. */
padding-inline: 1rem;      /* Not padding-left/right. */
border-inline-end: 1px solid; /* Not border-right. */
```

Preserve the Arabic-script specifics. These are data rules, not decoration:

| Rule | What to do |
|---|---|
| Zero-Width Non-Joiner (ZWNJ, U+200C) | Persian and Kurdish use it inside compound words to break cursive joining. A sanitizer must never strip it. |
| Yeh and Kaf variants | Persian uses ی (U+06CC) and ک (U+06A9). Arabic uses ي (U+064A) and ك (U+0643). Store the original form. Treat the pairs as equal in search and validation. |
| Locale digits | Persian and Arabic locales use Eastern Arabic-Indic numerals (۰-۹ and ٠-٩). Use `Intl.NumberFormat` with the correct locale. |
| Calendar | Persian users expect the Solar Hijri (Jalali) calendar. Many Arabic users expect the Hijri calendar. Use `Intl.DateTimeFormat` with the locale or calendar option. |

```javascript
new Intl.NumberFormat('fa-IR').format(1234); // ۱٬۲۳۴
new Intl.DateTimeFormat('ar-SA-u-ca-islamic').format(new Date());
```

Use Unicode Transformation Format 8-bit (UTF-8) everywhere. Test Chinese,
Japanese, and Korean characters. Test emoji. Use an i18n library for
pluralization. Do not build plural strings with `'s'`.

### 4. Harden the error handling

Show a clear error message, explain what happened, and offer a retry. Handle
each API status by its meaning:

| Status | Response |
|---|---|
| 400 | Show the validation errors. |
| 401 | Send the user to sign in. |
| 403 | Show a permission error. |
| 404 | Show a not-found state. |
| 429 | Show a rate-limit message. |
| 500 | Show a generic error and offer support. |

Keep inline validation errors near the field. Give specific messages. Preserve
the user's input on error. The core must still work without JavaScript:
progressive enhancement, image alt text, and fallbacks for unsupported
features.

### 5. Harden the edge cases

Build every state the surface can reach:

- **Empty states.** No items, no search results, no notifications, no data. Give
  a clear next action.
- **Loading states.** Initial load, pagination, refresh. Name what is loading.
- **Large data sets.** Paginate or virtualize. Do not load all 10,000 items at
  once.
- **Concurrent operations.** Disable the button while loading. Handle races.
  Support optimistic updates with rollback.
- **Interrupted gestures.** For a custom slider or drag surface: a second finger
  landing mid-drag must not steal the first drag. On `pointercancel`,
  `lostpointercapture`, release outside the control, or window `blur`, clear the
  dragging state and release capture. The next tap or drag must work without a
  reload.
- **Permission states.** Explain why the user cannot view or edit, and how to
  get access.
- **Browser compatibility.** Use feature detection, polyfills, and fallbacks.
  Test in the target browsers.

### 6. Harden the validation and the accessibility

Validate on the client for speed and on the server for safety. Never trust
client-side validation alone. Set clear constraints:

```html
<input
  type="text"
  maxlength="100"
  pattern="[A-Za-z0-9]+"
  required
  aria-describedby="username-hint"
/>
<small id="username-hint">
  Letters and numbers only, up to 100 characters.
</small>
```

Every action must work from the keyboard. Keep a logical tab order. Manage
focus in modals. Give controls proper Accessible Rich Internet Applications
(ARIA) labels. Announce dynamic changes in live regions. Do not rely on color
alone.

### 7. Test the hardening

Test the edge cases by hand and by automation:

- Long text: a name with more than 100 characters.
- Emoji in every text field.
- RTL text: Arabic or Hebrew.
- Chinese, Japanese, and Korean text.
- Network failure: offline, or throttled to a slow connection.
- Large data: more than 1000 items.
- Concurrent actions: submit 10 times fast.
- Interrupted gestures: add a second finger mid-drag, scroll across the
  control, release outside it, switch windows mid-drag, then drag again.
- Errors: force each API error and test each error state.
- Empty: remove all data and test each empty state.

For gesture fixes, say what produced the evidence: an emulated viewport,
synthesized touch input, which browser engine, or a physical device. Name what
stayed untested.

## Invariants

- Assume no input is perfect. Validate everything.
- Design for global use. Do not assume English length or left-to-right flow.
- Never trust client-side validation alone.
- Do not use fixed widths for text containers.
- Do not block the whole interface when one component errors.
- Preserve ZWNJ and the Yeh and Kaf variants. A sanitizer that strips them
  changes meaning.
- A filtered or sanitized input must never change what the user typed.

## Evidence

The checks runner covers the layout and type rules:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

If there is no runner, use the matching check files in `../checks/`:

- Text overflow and clipping: `check-text-overflow.md`,
  `check-clipped-overflow-container.md`, `check-body-text-viewport-edge.md`,
  `check-first-viewport-column-overflow.md`.
- Text size: `check-tiny-text.md`, `check-undersized-ui-text.md`,
  `check-line-length.md`.
- Contrast: `check-low-contrast.md`, `check-gray-on-color.md`.
- Graceful images and no-JavaScript fallback: `check-broken-image.md`,
  `check-script-error.md`.

The i18n rules have no detector. They need manual testing with real-language
samples. The gesture rules need a live browser that can synthesize touch, or a
physical device. A rendered screenshot proves layout, never a gesture.

## Report shape

Return:

1. The three areas assessed and what you tested in each.
2. The defects found, each tagged with a priority from 0 to 3 and a fix.
3. The Arabic-script and pluralization decisions you changed, if any.
4. The check results, each finding judged in context.
5. The gesture evidence: what produced it and what stayed untested.

When the edge cases are covered, hand off to [polish.md](polish.md) for the
final pass.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/harden.md`.
