> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Onboard

Get users to first value as fast as possible. Onboarding does not teach the
whole product. It gets people to the moment that proves the product is worth
their time.

> **Context needed.** The aha moment the user should reach, and the users'
> experience level.

## When to use

Use this when a new user must learn enough to reach a first success. Use it for
a first-run flow, an empty state, a feature announcement, a guided tour, or an
interactive tutorial.

Do not use it to redesign the core experience. Do not use it to dump the full
manual on a user at once. Onboarding that blocks the product fails.

## Procedure

### 1. Assess the onboarding needs

Understand what users must learn and why:

- **The challenge.** What are users trying to do? What confuses them now? Where
  do they get stuck or leave? What is the aha moment?
- **The users.** What is their experience level? What is their motivation? How
  much time will they give? What alternatives do they know?
- **Success.** What is the minimum a user must learn? What key action should
  they take? How do you know onboarding worked?

Onboarding should reach value quickly. It should not teach everything possible.

### 2. Apply the principles

- **Show, do not tell.** Demonstrate with working examples. Use real
  functionality, not a separate tutorial mode. Teach one thing at a time.
- **Make it optional.** Let experienced users skip. Provide a clear Skip option.
  Do not block access to the product.
- **Time to value.** Front-load the most important concepts. Teach the 20
  percent that delivers 80 percent of the value. Save advanced features for
  contextual discovery.
- **Context over ceremony.** Teach a feature when the user needs it, not
  upfront. Treat empty states as onboarding opportunities. Use tooltips at the
  point of use.
- **Respect the user.** Do not patronize or over-explain. Be concise and clear.
  Assume users understand standard patterns.

### 3. Design the first run

**Welcome screen.** State the value proposition, what the user will accomplish,
and an honest time estimate. Offer a skip.

**Signup and account.** Ask for the minimum information and collect more later.
Explain why you ask for each piece. Use smart defaults.

**Core concepts.** Introduce one to three concepts, not everything. Use simple
language and examples. Prefer doing over reading. Show progress, such as step 1
of 3.

**First success.** Guide the user to accomplish something real. Offer templates
or pre-filled examples. Celebrate the completion lightly. Show the next step.

### 4. Design discovery and adoption

**Empty states.** Instead of blank space, show what will appear here, why it is
valuable, a clear call to action, and a template option. A first-use empty
state carries all five parts:

1. **What will be here.** "Your recent projects will appear here."
2. **Why it matters.** "Projects help you organize your work and collaborate."
3. **How to start.** Create, or import from a template.
4. **Visual interest.** An illustration or an icon.
5. **Contextual help.** A short tutorial link.

Other empty-state types need fewer parts. A user-cleared state stays light. A
no-results state mostly needs a way out. Add a permission state that explains
why, and an error state with a retry.

**Contextual tooltips.** Appear at the right moment. Point at the element.
State the benefit. Be dismissable, with a "Do not show again" option.

**Feature announcements.** Highlight what is new and why it matters. Let the
user try it at once. Be dismissable.

**Progressive onboarding.** Teach features as users meet them. Show badges on
new or unused features. Unlock complexity gradually.

### 5. Design tours and tutorials

A guided tour fits a complex interface, a big change, or a tool that needs
domain knowledge. Spotlight one element at a time. Keep the tour to 3 to 7
steps. Let users click through freely. Include a Skip option and make it
replayable from the help menu. Prefer interactive over passive: let users click
real buttons. Teach the workflow, not the feature ("Create a project", not
"This is the project button").

An interactive tutorial fits hands-on practice, complex concepts, or high
stakes. Use a sandbox with sample data, clear objectives, step-by-step
guidance, validation, and a graduation moment.

In-product help stays contextual: help links, a keyboard-shortcut reference, a
searchable help center, and `?` icons near complex features.

### 6. Implement the patterns

Tooltip libraries: Floating UI or Tippy.js. Tour libraries: Driver.js or React
Joyride. Track completion in local storage, keyed by account and by onboarding
version so one account's progress does not hide onboarding for another:

```javascript
localStorage.setItem('onboarding-completed:v1:' + userId, 'true');
localStorage.setItem('feature-tooltip-seen-reports:v1:' + userId, 'true');
```

Show onboarding once. Track completion and respect dismissals. Do not force a
long onboarding before use, do not show the same tooltip twice, do not block
the interface during a tour, and do not show initial onboarding to returning
users.

### 7. Verify the onboarding quality

Test with real users:

- **Time to completion.** Can users finish quickly?
- **Comprehension.** Do they understand after finishing?
- **Action.** Do they take the desired next step?
- **Skip rate.** Too many skips means the flow is too long or not valuable.
- **Completion rate.** Too low means it needs simplifying.
- **Time to value.** How long until first value?

## Invariants

- Onboarding reaches value, it does not teach everything.
- A skip option always exists and is easy to find.
- One concept at a time. Do not overwhelm upfront.
- Do not build a separate tutorial mode disconnected from the real product.
- Do not patronize users with obvious explanations.
- Respect dismissals and returning users.

## Evidence

No detector checks apply. Onboarding quality comes from user testing. Measure
the completion rate, the skip rate, and the time to value on real users. If
the environment cannot run a user test, say so and report the flow against the
principles above instead of inventing numbers.

The empty-state, contrast, and copy rules run through the normal detect pass:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

If there is no runner, the relevant check files in `../checks/` are
`check-low-contrast.md`, `check-gray-on-color.md`, and
`check-marketing-buzzword.md`.

## Report shape

Return:

1. The aha moment and the minimum learning path to it.
2. The onboarding flow designed, with the skip path named.
3. The empty states and their five parts, where they apply.
4. The user-test measures, or the honest note that no user test ran.
5. The check results, each finding judged in context.

When users hit the aha moment fast and do not drop off, hand off to
[polish.md](polish.md) for the final pass.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/onboard.md`.
