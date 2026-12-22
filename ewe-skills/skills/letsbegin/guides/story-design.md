# Keep interface design with the story

Use this guide only for stories with design work. Omit the design directory for other stories.
Use these paths relative to the story that contains `STORY.md`.
First finish the feature discussion and document the complete outcome.
Wait for the owner to read and explicitly confirm the feature before exploring design choices.

## Explore ideas with Lets Design

When a story creates or updates a design, read and follow [Lets Design](../../letsdesign/SKILL.md) first.
Use it to help the owner explore different design ideas, directions, and options before the owner approves the design.

1. Read project context and the [design route](../../letsdesign/SKILL.md#2-route) to select the matching playbook.
2. For a new visual world or surface, use [new visual work](../../letsdesign/guidance/new-work.md#3-choose-the-right-amount-of-invention) to explore options.
3. If no design system exists, use [establish the system](../../letsdesign/tokens/establish.md) to scan existing code or seed a system.
4. On a composition-led (comp-led) build, use [visual exploration](../../letsdesign/guidance/visualize.md#the-comp-round) to show three distinct comps for comparison.
5. Wait for the owner to approve a direction before you finalize `design/core/` and `design/screens/pages/<page-key>/`.

## Shared design

Discuss one design choice at a time. Use a confirmed scenario to explain each choice.
Keep the following files in `design/core/` for the story’s interface.

| File | Purpose |
| --- | --- |
| `direction.md` | Describe the audience, task, intended visual character and reasons for the choices. |
| `principles.md` | State the rules that every page must follow. Explain how to check each rule. |
| `style.md` | Show how pages use typography, spacing, colour and interaction states. Refer to token names. |
| `tokens.json` | Export reusable values and references for primitives, semantic roles and component properties. |
| `theme.json` | Map each theme and mode to token references. Keep raw values in the token definitions. |

Follow the [design system authority and export rules](../../letsdesign/tokens/artifacts.md).
Where the project uses that system, `PRODUCT.md`, `DESIGN.md` and `.impeccable/design.json` remain authoritative.
Identify the source in each derived file. Explain that regeneration replaces manual edits.
Change approved values at the source and regenerate exports before reviewing affected pages.
Never promote a page detail to a shared design rule without owner approval.

## Page designs before implementation

Finish the [Lets Design exploration](#explore-ideas-with-lets-design) before you store approved page designs.

1. Give each page a stable number and descriptive name, such as `01-reservations`. This is its page key.
2. Keep proposed layouts, screenshots and design assets under `design/screens/pages/01-pagename/`. Substitute the actual page key.
3. Use the same key across features that share a page. Keep different states of that page together.
4. Map each affected page and state to its feature scenario in `plans/technicals/01-feature/core.md`.
5. Link the exact design assets and core revision. Specify the host, expected result and [acceptance check](interface-acceptance-plan.md).
6. Obtain explicit owner approval of the plan and its design assets before implementation.

Record the approved revision with the approval evidence. A proposal alone gives no approval.
If a design changes, identify every affected plan and repeat the applicable review before implementation.

## Evidence after verification

Plan the evidence location as text. Leave the evidence directory absent until a real check produces evidence.
After verification, save actual captures and results under `design/screens/evidence/01-pagename/`.
Match the page key in `pages/` exactly. Keep evidence from separate hosts and revisions distinguishable.
Record the page state, scenario, check, approved design revision, tested build revision, host, observation and result with the evidence.
Link each result back to its technical plan and check. Link the evidence from the existing check record. Leave locked plans and approved assets unchanged.
Preserve failed results. Keep missing checks open. Never substitute an approved design for an observed result.

## Example

The cancellation feature uses the reservations page. The page number and feature number can differ.
The plan `plans/technicals/03-cancel/core.md` maps the repeat cancellation scenario to the cancelled state in `design/screens/pages/01-reservations/`.
The check must show a cancelled reservation and exactly one available place after two cancellation requests.
Only after the check runs does its evidence belong in `design/screens/evidence/01-reservations/`.
