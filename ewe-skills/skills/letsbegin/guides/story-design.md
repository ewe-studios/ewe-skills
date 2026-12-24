# Organize workbench and story design

Create a `design/` directory only when the owner explicitly requests design work.
Omit `design/` from both the workbench and the story otherwise.
Keep shared core files and page designs at the workbench root: `.workbenches/<workbench>/design/`.
Keep focused story pointers and verification evidence inside the story: `.workbenches/<workbench>/stories/<xx-story>/design/`.
First finish the feature discussion and document the complete outcome.
Wait for the owner to read and explicitly confirm the feature before exploring design choices for it.

## Directory layout

```text
.workbenches/<workbench>/
├── design/  (only when the owner requests design work)
│   ├── core/
│   │   ├── design.json
│   │   ├── design.md
│   │   ├── theme.json
│   │   ├── tokens.json
│   │   ├── style.md
│   │   ├── direction.md
│   │   └── principles.md
│   ├── references/  (visual references and screenshots)
│   └── screens/
│       └── pages/
│           └── 01-pagename/
│               ├── desktop/
│               └── mobile/
└── stories/
    └── <xx-story>/
        └── design/  (only when the owner requests design work; focused pointers to workbench design/)
            └── screens/
                └── evidence/  (only after verification)
                    └── 01-pagename/
                        ├── README.md
                        ├── desktop/
                        └── mobile/
```

The story `design/` directory holds focused pointers to workbench `design/` artifacts.
Add story-specific tokens or files inside story `design/` only when needed.
Place shared core and page artifacts at the workbench root, even when ideation starts during a story.

## Explore ideas with Lets Design

When the owner requests design work, read and follow [Lets Design](../../letsdesign/SKILL.md) first.
Use it to explore ideas, directions, and options with the owner before approval.

1. Establish the workbench core direction and design path first when the owner is ready.
2. Read project context and the [design route](../../letsdesign/SKILL.md#2-route) to select the matching playbook.
3. Use [new visual work](../../letsdesign/guidance/new-work.md#3-choose-the-right-amount-of-invention) to explore a new visual world or surface.
4. Use [establish the system](../../letsdesign/tokens/establish.md) to scan code or seed a missing design system.
5. Validate direction with reference images or simple HyperText Markup Language (HTML) demo pages and prototypes.
6. On a composition-led (comp-led) build, use [visual exploration](../../letsdesign/guidance/visualize.md#the-comp-round) to show three distinct comps.
7. Wait for owner approval before you finalize workbench `design/core/` and `design/screens/pages/<page-key>/`.

## Shared design

Discuss one design choice at a time. Use a confirmed scenario to explain each choice.
Keep the following files in workbench `design/core/`.
Update core themes, `design.json`, `design.md`, and related files as stories evolve.

| File | Purpose |
| --- | --- |
| `design.json` | Store the structured design system definition and authoritative machine-readable values. |
| `design.md` | Document the authoritative visual system, layout rules, and component guidance. |
| `direction.md` | Describe the audience, task, intended visual character, and reasons for the choices. |
| `principles.md` | State the rules that every page must follow. Explain how to check each rule. |
| `style.md` | Show how pages use typography, spacing, color, and interaction states. Refer to token names. |
| `tokens.json` | Export reusable values and references for primitives, semantic roles, and component properties. |
| `theme.json` | Map each theme and mode to token references. Keep raw values in the token definitions. |

Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
Embed them with relative Markdown image links in `design.md`, `style.md`, `direction.md`, and `principles.md`.
Readers then see the visuals that drive each decided element.

Follow the [design system authority and export rules](../../letsdesign/tokens/artifacts.md).
Use workbench `design/core/design.json` and `design/core/design.md` as the authoritative design records.
Where the project uses `PRODUCT.md`, keep it aligned with those workbench records.
Identify the source in each derived file. Explain that regeneration replaces manual edits.
Change approved values at the source and regenerate exports before reviewing affected pages.
Never promote a page detail to a shared design rule without owner approval.

## Page designs before implementation

Finish the [Lets Design exploration](#explore-ideas-with-lets-design) before you store approved page designs.
Validate layouts with reference images or simple HTML demo pages and prototypes first.

1. Give each page a stable number and descriptive name, such as `01-reservations`. This is its page key.
2. Keep proposed layouts, screenshots, and assets under workbench `design/screens/pages/01-pagename/` or in `design/references/`.
   Embed them with relative Markdown image links in page documents under `01-pagename/`.
3. Separate platform captures into `desktop/` and `mobile/` subdirectories inside the page directory.
4. Use the same page key across features and stories that share a page. Keep page states together.
5. Keep focused pointers in story `design/` to the workbench files. Add story-specific tokens only when needed.
6. Map each affected page and state to its scenario in `plans/technicals/01-feature/core.md`.
7. Link exact workbench design assets and core revision. State host, expected result, and [acceptance check](interface-acceptance-plan.md).
8. Obtain explicit owner approval of the plan and its design assets before implementation.

Record the approved revision with the approval evidence. A proposal alone gives no approval.
If a design changes, identify every affected plan and repeat the applicable review before implementation.

## Evidence after verification

Plan the evidence location as text. Leave the story evidence directory absent until a real check produces evidence.
After verification, save actual captures and results under story `design/screens/evidence/01-pagename/`.
Write `README.md` inside that directory to document checks and compare captures side by side with workbench references.
Separate platform captures into `desktop/` and `mobile/` subdirectories inside the page evidence directory.
Match the page key in workbench `design/screens/pages/` exactly. Keep separate hosts and revisions distinguishable.
Record the page state, scenario, check, approved design revision, tested build revision, host, observation, and result.
Link each result back to its technical plan and check. Link the evidence from the existing check record.
Leave locked plans and approved workbench assets unchanged.
Preserve failed results. Keep missing checks open. Never substitute an approved design for an observed result.

### Visual comparison gate

Enforce these rules on every visual comparison against a reference image:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Enforce these thresholds by default so any capture with `DiffPct >= 1.0%` or `SSIM < 0.99` fails automatically.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

## Side-by-side evidence README

Create `README.md` inside story `design/screens/evidence/01-pagename/` after verification.
State clearly that workbench `design/` pages, directions, and core files are the gold standard.
List each check performed, host, approved design revision, tested build revision, and result.
Embed relative image links that compare workbench gold-standard references side by side with `desktop/` and `mobile/` captures.
Include `design/references/` assets when they guide a compared element.
Use inline or reference-style relative Markdown image links.
The owner uses this table to review and correct any mismatch.

```markdown
# Evidence for 01-reservations

Workbench `design/` pages, directions, and core files are the gold standard for this page.
Review each row and report any mismatch between the reference and the captured build.

- Technical plan: `../../../../plans/technicals/03-cancel/core.md`
- Check: `../../../../checks/01-cancel-ui/check.md`
- Approved design revision: `<design-rev>`
- Tested build revision: `<build-rev>`
- Result: pass

| Host and state | Gold-standard reference | Captured evidence | Notes |
| --- | --- | --- | --- |
| Desktop, cancelled | ![Desktop reference][desktop-ref] | ![Desktop capture][desktop-actual] | Shows one available place after two cancellations. |
| Mobile, cancelled | ![Mobile reference][mobile-ref] | ![Mobile capture][mobile-actual] | Shows one available place after two cancellations. |
| Reference detail | ![Reference asset][ref-detail] | ![Desktop capture][desktop-actual] | Matches the approved status indicator. |

[desktop-ref]: ../../../../../../design/screens/pages/01-reservations/desktop/cancelled.png
[desktop-actual]: desktop/cancelled.png
[mobile-ref]: ../../../../../../design/screens/pages/01-reservations/mobile/cancelled.png
[mobile-actual]: mobile/cancelled.png
[ref-detail]: ../../../../../../design/references/cancel-status.png
```

## Turn design rules into checks

Create design checks only when the owner explicitly requests design work.
Turn every agreed design rule, guideline, and visual standard into a runnable check.
Place shared checks in workbench `checks/<xx-check>/`.
Place story-scoped checks in story `checks/<xx-check>/`.
Follow the [check contract](../Coordinator.md#7-the-check-contract) so each check runs and validates alignment.
Use the [Lets Design check contract](../../letsdesign/checks/README.md) and [check index](../../letsdesign/checks/index.md) to structure each check and choose rules.
Related `ewe_platform` projects also build dedicated tooling for stronger control and inspection capabilities.

## Example

The cancellation feature uses the reservations page. The page number and feature number can differ.
The workbench `design/core/` directory holds the seven shared core files for all stories.
The plan `plans/technicals/03-cancel/core.md` maps repeat cancellation to workbench `design/screens/pages/01-reservations/`.
It references `desktop/` and `mobile/` subdirectories for the target hosts.
The check must show a cancelled reservation and exactly one available place after two cancellation requests.
After the check runs, save its evidence in story `design/screens/evidence/01-reservations/` under `desktop/` or `mobile/`.
Its `README.md` compares the workbench gold-standard references side by side with the captured screenshots.
