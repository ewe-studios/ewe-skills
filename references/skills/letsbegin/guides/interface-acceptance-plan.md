# Plan interface acceptance and performance tests

Agree what a person can do in the interface and what result they must see.
Record the applicable test commitments in the feature plan before implementation.
Use the [acceptance test infrastructure](acceptance-test-infrastructure.md) for the driver and fixture design.

## Page checks

Follow the [story design guide](story-design.md). Match each scenario to the approved page state and design revision in the technical plan.
Use the same page key under workbench `design/screens/pages/` and story `design/screens/evidence/`.
Separate desktop and mobile captures into `desktop/` and `mobile/` subdirectories.
Create no `design/` directory until the owner explicitly requests design work.
When requested, turn each agreed design rule, guideline, and visual standard into a check under `checks/<xx-check>/`.
Use the [Lets Design checks](../../letsdesign/checks/README.md) and [index](../../letsdesign/checks/index.md). Related `ewe_platform` projects also build dedicated control and inspection tooling.
Before verification, describe the intended evidence location only. Create no empty evidence directories or sample results.
After verification, save actual evidence with the tested revision, host, observed result and comparison against the approved state.
Write `README.md` inside story `design/screens/evidence/01-pagename/` with the checks performed.
Compare workbench gold-standard references side by side with `desktop/` and `mobile/` captures using relative image links.
Include `design/references/` assets when used.
State that workbench `design/` pages, directions, and core files are the gold standard.
Keep failures visible. Link results from the check record without changing approved assets or locked plans.

## Test commitments

Use these categories to check what the plan covers. Give a reason when a category does not apply.

| Category | Commit to proof of |
| --- | --- |
| Interaction area | The intended control accepts input in its usable area. Adjacent, disabled, and unrelated areas behave as agreed. |
| Rapid interaction | The agreed outcome for repeated or different actions, including pending actions and saved state. |
| Response time | The time budget for initial feedback and the completed action. |
| Startup and reload | The time and behavior budgets for first usable interaction, restored state, and updated assets. Agree startup data and cache conditions. |
| Resource consumption | The limits for the resources that matter to this workflow. Include peak and retained use where relevant. |
| Sustained interaction | The agreed duration, input rate, responsiveness, resource behavior, and final state during repeated use. |
| Runtime errors | The expected error state, recovery, and observable readiness during startup and interaction. |

Give each test commitment these details:

- The named user outcome, action, expected result, and observable completion.
- The required browser or native host, delivery mode, input method, and starting state.
- The approved workload and budgets, including limits, units, and comparison conditions.
- The acceptance scenario or runnable check that supplies proof.
- The expected receipt, trace, capture, or report, and its planned location.
- The worker, prerequisites, delivery order, and reason for any excluded host or category.

Keep the scenario in the language of the user. The driver owns host-specific inputs and measurements.
Use the same user outcome when you plan checks for several hosts.
Approve the budgets and acceptance criteria before the worker implements the checks.

## Handoff and completion

Give the implementation worker the approved plan and the executable acceptance contract.
Require the planned tests and their evidence before closing the feature.
Use the [check contract](../Coordinator.md#7-the-check-contract) for runnable checks.
Assign [Lets Improve](../../letsimprove/SKILL.md) to design and execute performance measurements and compare results.
Use [Lets Design](../../letsdesign/guidance/interaction-and-performance.md) to report design impact and opportunities.
A missing check or missing evidence stays open. Record the reason and owner in the workbench.
