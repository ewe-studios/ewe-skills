# Check interface interaction and performance

Use this guide to audit a working browser or native interface against its approved behavior.
Use the [Lets Begin plan](../../letsbegin/guides/interface-acceptance-plan.md) for agreed tests and budgets.
Use [Lets Improve](../../letsimprove/SKILL.md) to collect measurements, profile bottlenecks, and verify improvements.

The categories below describe evidence for a project check.
The [62 source rules](../checks/index.md) keep their identifiers, thresholds, surfaces, and exemptions.
Use a catalog rule when it applies. Use a project check for limits or behavior that the catalog does not define.

## Match evidence to user impact

| Category | Browser evidence | Native evidence |
| --- | --- | --- |
| Interaction area | Compare the computed control bounds with hit tests at the center, edges, and adjacent points. Check actual input receipts. | Compare platform accessibility bounds with observed window or device input and receipts. Record the unit and scale. |
| Rapid interaction | Give distinct and repeated inputs through the browser driver. Record accepted actions, discarded actions, final selection, and restored state. | Send the same sequence through the native driver. Record activation, action ordering, and resulting saved state. |
| Response time | Record input, first visible feedback, and completed presentation. Use event timing and a frame trace where supported. | Correlate the input timestamp, view update, and presented frame on the same clock where possible. |
| Startup and reload | Record navigation timing, asset fetches, initial view, usable action, and restored state. Test cold and warm conditions separately. | Record process or window start, first frame, usable action, and restored state. Record simulator or device conditions. |
| Resource consumption | Trace the browser process, page, and attributable workers. Record peak and retained memory, processor time, transfers, and storage as applicable. | Attribute allocations, processor time, memory, file activity, and retained resources to the owning process and workload. |
| Sustained interaction | Trace the declared input rate and duration. Check throughput, long frames, errors, final state, and retained resources after idle. | Use a repeated workload and collect frame timing, throughput, resource drift, and recovery. Record thermal or power conditions when relevant. |
| Runtime errors | Collect uncaught exceptions, rejected promises, traps, and action errors before navigation. Check readiness and the visible failure state. | Start log and crash observation before launch. Correlate faults and errors with the action or restart. Verify recovery and readiness. |

Record the browser target, native window or device, and scope of each live observation.
Give the observed effect on the person using the interface. Examples include a missed tap, discarded selection, or unusable first view.
Require an observed result after input before marking an action complete.

For a Web Content Accessibility Guidelines (WCAG) target size claim, check the selected conformance level and its exceptions.
Record Cascading Style Sheets (CSS) pixels for the rendered web region. Keep native points and density-independent units separate.
Apply the host rule the plan names. [WCAG target size and exceptions](https://www.w3.org/TR/WCAG22/#target-size-minimum).

## Decide the result

Compare each measured value with its approved budget on the correct host.
Keep the input behavior result even if its timing meets the budget.
Report the sample size, statistic, maximum, and failures or timeouts. Keep a path to the raw values.
Record data size, fixture identity, device or browser version, build mode, revision, and cache state.
Mark missing measurements as unknown. Mark an inapplicable category separately and give the reason.
Treat a new platform observation as a separate result. A headless run can support automation, while visible or physical evidence needs the applicable host.

Use the comparable baseline and after receipts from Lets Improve.
Report the user-visible effect of each change. Mark cause as unverified when the comparison cannot isolate it.
Link the [WebAssembly profile](../../letsimprove/references/webassembly-profiling.md) when loading, execution, or data movement explains the result.
Link the [cache diagnostic](../../letsimprove/references/interface-performance.md#diagnose-an-asset-cache-on-reload) when reload reuses stale assets or fetches unchanged bytes.
Report normal and hard reload separately. Record the cache source, method, status, policy, validators, wire and decoded bytes, and loaded asset version.
Keep any `HEAD` result separate from the browser load evidence.
An improvement opportunity names the affected action, the measured symptom, and the change to investigate. State what evidence will confirm it.

## Report the evidence

Add one row per category and independently measured condition.
Include the exact command, exit code, revision, platform, input method, named control, fixture, and evidence path.
Keep the working project check and audit finding linked. Keep screenshots and traces beside the original receipts.

| Category | Host and condition | Measure | Budget | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| Rapid interaction | Local browser, warm profile, two different thumbnail selections | Two input attempts. One selection applied. The first item reopens. | The last requested item renders and persists. | Fail | Input and reload receipts |
| Response time | Same build, 100 individual warm selections | 118 milliseconds at the 95th percentile, zero timeouts | At most 120 milliseconds at the 95th percentile | Pass | Raw times and trace |
| Startup and reload | Same build, fresh browser profile | Shell appears. Readiness and first action were not observed. | First action succeeds within the approved budget. | Unknown | Navigation trace and capture |

These are illustrative rows. Use the approved project budgets and identifiers in a real audit.
Keep each category result in its own row.
Use the [web audit](audit.md) or [native audit](audit.native.md) for the surrounding design report.
