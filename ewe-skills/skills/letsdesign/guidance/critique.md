> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Critique

Resolve one stable target, run two independent assessments, synthesize a design
critique, persist a snapshot, and ask the user what to improve next. The chat
response is the primary deliverable. The snapshot is an archive of that run.

## Hard invariants

- Assessment A (design review) and Assessment B (detector and browser evidence)
  are both required, except on a native platform.
- Assessment A and B must run as two isolated sub-agents whenever a sub-agent
  tool is exposed. Running them inline is a degraded run. Inline is allowed
  only when no sub-agent tool exists, or the user declined on a harness that
  asks.
- If you degrade for any reason, the report's first line must be a banner:
  `DEGRADED: single-context (<reason>)`. A silent degraded critique is a failed
  critique.
- Assessment A must finish before detector findings enter the synthesis
  context. Detector output is deterministic, but it still anchors judgment.
- A skipped detector is a failed critique unless the `detect` verb is missing or
  crashes after a real attempt, or the platform is native.
- Viewable targets require browser inspection when a browser is available.
- Any local server started only for the critique must run in the background,
  have a recorded stop method, and be stopped before the final report unless
  the user asks to keep it.
- Do not claim a user-visible overlay exists unless the script injection
  succeeded and the detector ran in the page.
- The question is the last thing in the response. Write the whole report first,
  then ask. Nothing follows the question.
- A run that ends with neither the targeted questions nor a literal
  `Questions skipped: <reason>` line is incomplete. The report is not the
  finish. The close is.

## When to use

Use this for a judgment call on an existing surface: what works, what fails,
and what to fix next. The judgment (Assessment A) and the deterministic
evidence (Assessment B) stay separate and are synthesized at the end.

Do not use it to fix issues. It documents them. Do not run it on a native
platform with the detector; run Assessment A alone (see the orchestration
section).

## Setup

1. **Resolve the target** to a concrete file path or Uniform Resource Locator
   (URL). Prefer a source path over a dev-server URL when both name the same
   surface. Ports drift, paths do not.
   - "the homepage" means `site/pages/index.astro` or `index.html`.
   - "the settings modal" means the primary component file.
   - "this page" means the current URL or source file.
2. **Confirm the target slugs cleanly.** If your checks runner implements a
   `critique-storage` verb, run:

   ```bash
   "$LETS_DESIGN_RUNNER" critique-storage slug "<resolved-path-or-url>"
   ```

   Never hand-write a slug. If this exits non-zero, skip persistence and trend
   for this run, but continue the critique. If the runner has no
   `critique-storage` verb, skip persistence and trend and say so.
3. **Read `.impeccable/critique/ignore.md`** if it exists. Drop matching
   findings silently. It is the only prior-run input the critique consumes.

## Assessment orchestration

**Native platforms** (`ios`, `android`, `adaptive`): Assessment B does not
apply. The detector and the browser overlay read only web markup. Run
Assessment A alone. Skip both sub-agent gates. This is the complete native
method and carries no degraded banner. Do not run the detect verb on native
source; its empty result reads as clean.

Delegate Assessment A and Assessment B to separate sub-agents. They must not
see each other's output. Do not show findings to the user until synthesis.

- Spawn A and B as two isolated, parallel sub-agents whenever a sub-agent tool
  is exposed. Do not run them inline because it is faster.
- A desktop app is the one exception to parallel: both sub-agents would drive
  the app's single window at once. Seed the window, run A, wait until it
  finishes and restores the window, then run B. They are still two isolated
  sub-agents, so this is not the degraded path.
- "Unavailable" means exactly one thing: no sub-agent tool is exposed in this
  session, or the user declined. It does not mean inconvenient.
- If and only if sub-agents are unavailable, fall back sequentially: finish and
  record Assessment A, then run Assessment B, then synthesize, and emit the
  degraded banner.
- Declare the path taken in the report header. Skipping sub-agents without the
  banner is the most common failure of this command.

Give each sub-agent a self-contained prompt: the working directory, the target,
the live URL when there is one, the reference files, the product context, and
the output contract. Do not give one sub-agent the other's output. If browser
automation is available, each assessment opens its own new tab. Never reuse an
existing tab, except for a desktop app.

## Assessment A: design review

Read the relevant source files and visually inspect the live page when a
browser is available. Think like a design director.

Evaluate:

- **Design specificity.** Is the composition, interaction, and visual language
  grounded in this product, or could an unrelated product use it unchanged?
  Make this judgment before seeing any detector output.
- **Holistic design.** Hierarchy, information architecture, emotional fit,
  discoverability, composition, typography, color, accessibility, states, copy,
  and edge cases.
- **Cognitive load.** Use the checklist in the reference below. Report failed
  items and decision points with more than 4 visible options.
- **Emotional journey.** The peak-end rule, emotional valleys, and reassurance
  at high-stakes moments.
- **Heuristics.** Score all 10 heuristics from 0 to 4, using the scoring guide
  below. Mark a heuristic `n/a` only where the mode-applicability rule allows.

Return: the design-specificity verdict, the heuristic scores, the cognitive
load, the emotional journey, 2 to 3 strengths, 3 to 5 priority issues, persona
red flags, minor observations, and provocative questions.

## Assessment B: detector and browser evidence

Run the deterministic scan and the browser visualization. On web, Assessment B
is mandatory and must stay isolated from Assessment A until both are complete.

Command-line scan:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target]
```

- Pass markup files or directories as `[target]`. Do not pass files that hold
  only Cascading Style Sheets (CSS).
- For URLs, skip the command-line scan and use browser visualization.
- For very large trees of more than 500 scannable files, narrow the scope or
  ask.
- Exit code 0 means clean. Exit code 2 means findings.
- If the detect entrypoint is missing or fails to load, report that the
  deterministic scan is unavailable and continue with browser and manual
  review.

Browser visualization is required for a viewable target when a browser is
available. Use a localhost dev or static URL for local files. Avoid the `file://`
scheme unless the browser explicitly supports it. Overlay flow:

1. Open a fresh tab and navigate. Prefer the harness's native screenshot path
   before hand-rolling a Playwright script.
2. Preflight mutable injection by setting `document.title` and appending a
   `<script>` tag. A read-only evaluate Application Programming Interface
   (API) does not count.
3. If mutation is unavailable, skip the live server, the browser presentation,
   and the injection, and report the fallback signal.
4. If mutation is available, start the helper server, present the browser,
   scroll to the top, inject the detect page script, wait 2 to 3 seconds, read
   the console messages, then stop the helper server with the keep-inject
   option so a read-only critique does not edit the project's entry file.
5. For multi-view targets, inject on 3 to 5 representative pages.

The browser probe that reads the page is documented in
`../tools/inbrowser_extraction.md`. It is the plain-JavaScript snapshot, not the
overlay injection.

**Desktop apps** (Electron, NW.js, Chromium Embedded Framework (CEF),
WebView2): there is no URL to open, so
Assessment B attaches to the running app.

1. Launch the app with a local DevTools port, kept on 127.0.0.1 and never
   exposed beyond this machine. Prefer a test profile and test data.
2. Seed the state under review. The scan reads the window as it stands. Keep
   the window on screen, because a minimized or hidden window scans without the
   pixel contrast reads.
3. Run:

   ```bash
   "$LETS_DESIGN_RUNNER" detect --cdp 9222 --target <part of the page URL or title> --json
   ```

   It returns the same JavaScript Object Notation (JSON) as a URL scan and
   leaves the page as found. With
   several pages open it fails and lists them; rerun with a `--target` that
   names one.
4. Take screenshots through the harness's DevTools tooling. Skip the overlay;
   there is no visible browser tab.

The app has one window, so the assessments take turns instead of opening tabs
(A, then B), and each must leave it as found. Tauri on macOS and WebKitGTK on
Linux expose no DevTools: run Assessment A and the source scan only, and say so
in the run notes.

Return: the command-line findings JSON or counts, the browser console findings,
false positives, and any skipped or failed browser step with the concrete
reason. After Assessment B returns usable findings, reuse them. Do not rerun the
detect verb in the parent unless Assessment B failed, was truncated, or omitted
counts, rule names, or file locations.

## Synthesize the combined critique report

Synthesize both assessments into one report. Do not concatenate. Weave the
findings together. Note where the design review and the detector agree, where
the detector caught issues the review missed, and where detector findings are
false positives.

The chat response is the primary deliverable. Present the full structured
critique in chat. Do not replace it with a summary and a link. The persisted
snapshot is an archive of that run.

### Report header provenance

The report's first line declares how the assessments ran:

- Dual-agent: `Method: dual-agent (A: <agent-id>, B: <agent-id>)`
- Degraded: `DEGRADED: single-context (<reason>)`
- Native: `Method: design review only (detector not applicable, native platform)`

### Design health score

Score the 10 heuristics and present them as a table:

| # | Heuristic | Score | Key issue |
|---|-----------|-------|-----------|
| 1 | Visibility of system status | ? | A specific finding, or "n/a" if solid. |
| 2 | Match between system and real world | ? | |
| 3 | User control and freedom | ? | |
| 4 | Consistency and standards | ? | |
| 5 | Error prevention | ? | |
| 6 | Recognition rather than recall | ? | |
| 7 | Flexibility and efficiency of use | ? | |
| 8 | Aesthetic and minimalist design | ? | |
| 9 | Help users recognize, diagnose, and recover from errors | ? | |
| 10 | Help and documentation | ? | |
| **Total** | | **??/[applicable max]** | **[Rating band]** |

The applicable maximum is 4 times the number of heuristics actually scored:
40 when all ten apply, 32 when two are not applicable. Never print 40 over a
partial set.

Be honest. A 4 means genuinely excellent. Most real interfaces score 20 to 32
out of 40.

**Mode applicability.** Heuristics 7 and 10 may be scored not applicable (n/a)
on Persuade and Experience surfaces, as may any heuristic that genuinely cannot
apply. Write `n/a` in the Score cell with a one-line reason, and renormalize
the total to the applicable maximum so the rating band stays proportional. The
snapshot must record the applicable maximum and which heuristics were n/a.

### Design specificity verdict

**Start here.** Does the result feel authored for this product, or
category-interchangeable?

**Design review.** The unanchored evaluation: overall coherence, structural
sameness, category-interchangeable choices, and missed opportunities for
product character.

**Deterministic scan.** Summarize what the detector found, with counts and file
locations. Note issues the detector caught that the review missed, and flag
false positives. On a native platform write `not applicable (native platform)`.

**Visual overlays.** If injection succeeded, tell the user the overlays are
visible in the browser and summarize the console output. If injection failed,
say no reliable user-visible overlay is available and report the fallback
signal.

### Overall impression

A brief gut reaction: what works, what does not, and the single biggest
opportunity.

### What is working

Highlight 2 to 3 things done well. Be specific about why they work.

### Priority issues

The 3 to 5 most impactful design problems, ordered by importance. Tag each with
a severity from priority 0 (P0) to priority 3 (P3):

- **[P?] What.** Name the problem clearly.
- **Why it matters.** How it hurts users or undermines the goals.
- **Fix.** What to do, concretely.
- **Suggested playbook.** Which playbook could address it, from the command set
  in [README.md](README.md).

### Persona red flags

Consult the persona reference below. Auto-select 2 to 3 personas most relevant
to this interface type. If `PRODUCT.md` has a `## Users` section, also derive 1
to 2 project-specific personas from it and from `## Brand Commitments`. Walk
the primary user action as each persona and name the specific elements and
interactions that fail it. Do not write generic descriptions. Write what broke
for them.

### Minor observations

Quick notes on smaller issues worth addressing.

### Questions to consider

Provocative questions that might unlock better solutions. Example: "What if the
primary action were more prominent?"

Be direct, specific, and concrete. Say what is wrong and why it matters to
users. Prioritize ruthlessly. Do not soften the criticism.

## Deliver the report

Write the full report into the chat response now, before any persistence work.
This is the deliverable. Composing it into a file is not delivering it. If the
report exists only in `.impeccable/critique/`, the run produced nothing.

## Persist the snapshot

Once the report is finalized, write it to `.impeccable/critique/` so the user
can refer back and so [polish.md](polish.md) can pick up the priority issues
without a copy-paste. Skip this step if the setup slug was null.

1. Write the body to a temp file. Use the full report from the heuristic table
   through the questions, but stop before the Ask the User and Recommended
   Actions sections.
2. Pass the structured metadata, then run the write:

   ```bash
   LETS_DESIGN_CRITIQUE_META='{"target":"<user phrasing>","total_score":<n>,"max_score":<n>,"na_heuristics":"<comma-separated numbers, or empty>","p0_count":<n>,"p1_count":<n>}' \
     "$LETS_DESIGN_RUNNER" critique-storage write "<resolved target>" <body-file>
   ```

   `max_score` is the applicable maximum, so a later run can tell a
   renormalized total from a full one. The helper prints the absolute path it
   wrote. Leave that file on disk. Polish closes it; this run does not. If the
   runner has no `critique-storage` verb, skip this step and say no storage
   ran.
3. Delete the temp body file after the write attempt, whether it succeeded or
   failed.
4. Read the trend for context when storage ran:

   ```bash
   "$LETS_DESIGN_RUNNER" critique-storage trend "<resolved target>" 5
   ```

5. Append one line to the user-visible output, after the report and before the
   questions, with the last 5 scores and the written path. When the entries
   share one maximum, state it once. When they differ, print each score with
   its own denominator and note the runs scored different heuristic sets.
6. Close the run. Go to Ask the User and emit the questions, or the
   `Questions skipped: <reason>` line when the count allows it. The run is not
   complete until you do.

This is fire-and-forget. Do not show the user the helper's JSON output. Only
the human-readable trend line and the written path. Failures here must not block
the flow; print the error and move on.

## Ask the user

Ask in the same message that carries the report, with the report written out
first and the question last. Do not split the two across turns.

Adapt the questions to the specific findings. Do not ask generic questions.

1. **Priority direction.** Which issue category matters most right now? Offer
   the top 2 to 3 categories as options.
2. **Design intent.** If there is a tonal mismatch, ask whether it was
   intentional. Offer 2 to 3 tonal directions as options.
3. **Scope.** How much does the user want to take on? Offer options such as
   "Top 3 only", "All issues", "Critical issues only".
4. **Constraints.** Only if relevant: should any sections stay as they are?

Rules for the questions: every question must reference specific findings from
the report. Keep it to 2 to 4 questions. Offer concrete options, not
open-ended prompts. Skipping is allowed only when the report listed fewer than
3 priority issues. At 3 or more, the questions are required.

The user-visible response must end with either the targeted questions or the
literal `Questions skipped: <reason>` line. Each question must include 2 to 3
concrete answer options tied to the actual findings.

## Recommended actions

After the user answers, present a prioritized action summary that reflects
their priorities and scope:

1. **`playbook-name`:** Brief description of what to fix, with the context from
   the findings.
2. **`playbook-name`:** Brief description with the specific context.

Rules: only recommend playbooks from the command set in
[README.md](README.md). Order by the user's stated priorities first, then by
impact. Map each priority issue to the appropriate playbook. Skip playbooks
that would address zero issues. If the user chose a limited scope, only include
items in it. If the user marked areas off-limits, exclude playbooks that touch
them. End with [polish.md](polish.md) as the final step if any fixes were
recommended.

After the summary, tell the user:

> You can ask me to run these one at a time, all at once, or in any order you
> prefer.
>
> Re-run this critique after the fixes to see your score improve.

## Evidence

The deterministic half of the critique is the detect pass:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target]
```

A runner may also implement a `critique` verb that bundles the deterministic
half. The judgment half, Assessment A, is not a check. It is a design review.

If there is no runner, use the matching check files in `../checks/`. The
browser visualization needs a live browser surface; the snapshot probe route is
`../tools/inbrowser_extraction.md`. If the detect verb or the browser is
unavailable, say so in the report header and the run notes. A skipped detector
without that note is a failed run.

## Report shape

Return, in order:

1. The provenance header.
2. The design health score table and the rating band.
3. The design specificity verdict.
4. The overall impression and what is working.
5. The priority issues by severity.
6. The persona red flags and minor observations.
7. The trend line, when storage ran.
8. The targeted questions, or the `Questions skipped:` line.

## Reference material

### Cognitive load

Cognitive load is the total mental effort an interface demands. There are
three kinds:

- **Intrinsic load.** The task itself. You cannot remove it, but you can
  structure it: break tasks into steps, provide templates and defaults, use
  progressive disclosure, group related decisions.
- **Extraneous load.** Bad design. Remove it ruthlessly: confusing navigation,
  unclear labels, visual clutter, inconsistent patterns, unnecessary steps.
- **Germane load.** Learning effort. Support it: progressive disclosure,
  consistent patterns, feedback that confirms understanding, teaching through
  action.

Checklist. Count the failed items:

- Single focus: the primary task has no competing distraction.
- Chunking: information comes in groups of at most 4 items.
- Grouping: related items sit together.
- Visual hierarchy: the most important thing is clear at once.
- One thing at a time: a single decision before the next.
- Minimal choices: at most 4 visible options at any decision point.
- Working memory: nothing must be remembered from a previous screen.
- Progressive disclosure: complexity appears only when needed.

0 to 1 failures means low load. 2 to 3 means moderate. 4 or more means
critical.

**The working memory rule.** A person can hold at most 4 items at once. At any
decision point, count the distinct options a user must consider. At most 4 is
manageable. 5 to 7 pushes the boundary. 8 or more overloads: users skip,
misclick, or leave. Practical uses: one primary button plus one or two
secondary, at most 5 top-level navigation items, one decision per gallery
screen.

### Heuristics scoring guide

Score each of the 10 heuristics from 0 to 4.

| Score | Meaning |
|---|---|
| 0 | Absent or broken. |
| 1 | Rare or mostly missing. |
| 2 | Partial, with significant gaps. |
| 3 | Mostly met, with minor gaps. |
| 4 | Excellent, genuinely so. |

1. **Visibility of system status.** Feedback during async work, confirmation of
   actions, progress on multi-step flows, current location, inline validation.
2. **Match between system and real world.** Familiar words, logical order,
   recognizable icons, domain-appropriate language, natural reading flow.
3. **User control and freedom.** Undo and redo, cancel, a clear way back,
   clearing filters and selections, escape from long flows.
4. **Consistency and standards.** One term for one thing, same action same
   result, platform conventions, consistent visuals and gestures.
5. **Error prevention.** Confirmation before destructive actions, constraints
   on invalid input, smart defaults, clear labels, autosave.
6. **Recognition rather than recall.** Visible options, contextual help, recent
   items, autocomplete, labels on icons.
7. **Flexibility and efficiency of use.** Keyboard shortcuts, customization,
   recent items, bulk actions, power features that do not complicate the
   basics.
8. **Aesthetic and minimalist design.** Only necessary information, clear
   hierarchy, purposeful color, no decorative clutter.
9. **Help users recognize, diagnose, and recover from errors.** Plain-language
   errors, specific problem naming, actionable recovery, errors near the
   source, preserving the user's work.
10. **Help and documentation.** Searchable help, contextual help, task-focused
    organization, concise content, reachable without leaving the context.

Total possible: 40 points. Rating bands: 36 to 40 Excellent. 28 to 35 Good. 20
to 27 Acceptable. 12 to 19 Poor. 0 to 11 Critical. When heuristics are n/a, the
maximum is lower than 40; read the band off the percentage (90 percent or more
Excellent, 70 percent or more Good, 50 percent or more Acceptable, 30 percent
or more Poor, below that Critical).

### Issue severity

| Priority | Name | Description | Action |
|---|---|---|---|
| P0 | Blocking | Prevents task completion. | Fix immediately. |
| P1 | Major | Significant difficulty or confusion. | Fix before release. |
| P2 | Minor | Annoyance, a workaround exists. | Fix in the next pass. |
| P3 | Polish | Nice-to-fix, no real user impact. | Fix if time permits. |

When unsure between two levels, ask: "Would a user contact support about
this?" If yes, it is at least P1.

### Personas

Select 2 to 3 personas most relevant to the interface, then walk the primary
action as each and report specific red flags.

| Persona | Profile | Red flags to report |
|---|---|---|
| Alex, impatient power user | Expert with similar products, hates hand-holding. | Forced tutorials, no keyboard navigation, slow animations, one-at-a-time workflows where batch fits, redundant confirmations. |
| Jordan, confused first-timer | New to this product type, needs guidance. | Icon-only navigation, unexplained jargon, no visible help, ambiguous next steps, no confirmation of success. |
| Sam, accessibility-dependent user | Screen reader, keyboard-only, low vision. | Click-only interactions, missing focus indicators, meaning by color alone, unlabeled fields, time-limited actions, custom components that break the screen reader. |
| Riley, deliberate stress tester | Pushes beyond the happy path. | Features that silently fail, error handling that leaks internals, useless empty states, lost work on refresh, inconsistent behavior between similar interactions. |
| Casey, distracted mobile user | One hand, on the go, often interrupted. | Primary actions out of thumb reach, no state persistence, heavy assets on every page, tiny tap targets, required typing where selection would work. |

Selection by interface type:

| Interface type | Primary personas |
|---|---|
| Landing page or marketing | Jordan, Riley, Casey |
| Dashboard or admin | Alex, Sam |
| E-commerce or checkout | Casey, Riley, Jordan |
| Onboarding flow | Jordan, Casey |
| Data-heavy or analytics | Alex, Sam |
| Form-heavy or wizard | Jordan, Sam, Casey |

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/critique.md`.
