> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Quieter

Quieter reduces visual intensity in a design that is too loud, aggressive, or
overstimulating. It keeps the personality and the point of view.

## Use it when

- A surface reads too loud, too busy, or too aggressive.
- The task is to reduce drama without losing character.

## Do not use it when

- The surface is already calm and needs more energy. That is
  [bolder.md](bolder.md).
- The request is to remove a feature. That is [distill.md](distill.md).
- The request is to rebuild the visual world. That is
  [new-work.md](new-work.md).

## What quieter means by mode

- **Persuade and Experience:** a more restrained palette, more whitespace, and
  more typographic air. Drama is reduced, not removed. The point of view stays
  intact.
- **Operate and Read:** less visual noise. Fewer background accents, flatter
  cards, less color, less motion. The tool disappears into the task.

## Procedure

### 1. Assess the current state

Find what makes the design feel too intense:

- color saturation: overly bright or saturated colors;
- contrast extremes: too much high-contrast juxtaposition;
- visual weight: too many bold, heavy elements competing;
- animation excess: too much motion or overly dramatic effects;
- complexity: too many elements, patterns, or decorations;
- scale: everything large and loud with no hierarchy.

Then understand the context:

- the purpose (marketing, a tool, or a reading experience);
- the audience (some contexts need energy);
- what works (do not throw away good ideas);
- the core message (preserve what matters).

If any of these is unclear, do not guess. Ask the user.

### 2. Plan the refinement

Choose a strategy for each axis:

- **Color:** desaturate, or shift to more restrained tones.
- **Hierarchy:** decide the very few elements that stay bold and the ones that
  recede.
- **Simplification:** decide what can be removed entirely.
- **Sophistication:** decide how restraint signals quality.

Subtlety needs precision. Quiet without intent collapses to generic.

### 3. Refine the design

Reduce intensity on these axes.

**Color:**

- Reduce saturation. Shift from fully saturated to 70 to 85 percent saturation.
- Soften the palette. Replace bright colors with muted tones.
- Reduce color variety. Use fewer colors more thoughtfully.
- Let neutrals do more work. Use color as an accent only, near a 10 percent
  rule.
- Keep high contrast only where it matters most.
- Use warm or cool tinted grays instead of pure gray. Tinted grays add depth
  without loudness.
- Never put gray text on a colored background. Use a darker shade of that color
  instead. Avoid transparency for text on color, because transparency ties
  contrast to whatever sits behind the text.

**Visual weight:**

- Reduce font weights (for example, 900 to 600 and 700 to 500). Reduce sizes
  where appropriate.
- Build hierarchy through weight, size, and space, not color and boldness.
- Increase breathing room. Reduce density.
- Reduce border thickness, lower border opacity, or remove borders.

**Simplification:**

- Remove decorative gradients, shadows, patterns, and textures that serve no
  purpose.
- Reduce extreme border radii and custom shapes.
- Flatten the visual hierarchy where possible.
- Reduce or remove blur effects, glows, and multiple shadows.

**Motion:**

- Reduce animation intensity. Use 10 to 20 pixel distances instead of 40
  pixels, and gentler easing.
- Remove decorative animations. Keep functional motion.
- Replace dramatic effects with subtle micro-interactions.
- Use ease-out-quart for smooth, understated motion. Never bounce or elastic.
- Remove an animation entirely when it serves no clear purpose.

**Composition:**

- Reduce scale jumps. Smaller contrast between sizes feels calmer.
- Align rogue elements back to the grid.
- Replace extreme spacing variation with a consistent rhythm.

### 4. Verify the result

Check that the refinement kept quality:

- the task is still easy to complete;
- the surface still has character;
- long text is easier to read;
- the point of view survives the cuts.

When the result feels right, hand off to [polish.md](polish.md) for the final
pass.

## Invariants and bans

Do not:

- make everything the same size and weight (hierarchy still matters);
- remove all color (quiet is not grayscale);
- remove all personality;
- trade usability for looks (functional elements still need clear affordances);
- make everything small and light (some anchors are needed).

Quiet means refined and easier on the eyes, not generic. Generic quiet is gray
text on white, one sans at a uniform weight, and a grid of identical cards.
Restraint still needs a point of view.

## Evidence to collect

- A before screenshot and an after screenshot.
- The list of intensity sources you found, each tied to an element.
- The strategy you chose per axis (color, hierarchy, simplification,
  sophistication).
- A note on which elements you left bold and why.

## Report

Return, in order:

1. the intensity sources you found;
2. the strategy you chose per axis;
3. the changes you made;
4. the elements you left bold and why;
5. the before and after screenshots;
6. one line on the point of view that survived.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/quieter.md`.
