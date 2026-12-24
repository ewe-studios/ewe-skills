---
name: letsimprove
description: Profile and improve measured performance. Use when startup, reload, interaction, resource use, sustained load, or WebAssembly work needs a baseline, a targeted change, and comparable before-and-after proof.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Let's improve

Work from one observed user outcome or resource limit.
Use [Lets Begin](../../references/skills/letsbegin/guides/interface-acceptance-plan.md) to agree the acceptance criteria, host, and budgets.
If a request only asks for diagnosis, return the evidence and the proposed change.
Use [Lets Design](../../references/skills/letsdesign/guidance/interaction-and-performance.md) to record the effect on the interface.

## Measure, change, and verify

1. Name the path, symptom, revision, and build under test. Reproduce the symptom on an isolated fixture.
2. Capture an unmodified baseline and record the workload, environment, raw samples, and failed actions.
3. Profile the relevant stages. Separate time spent waiting, executing, and presenting the result.
4. Use the trace to propose one change with an expected effect. Stay within the approved scope.
5. Run the same workload after the change. Use the same measurement and record any changed conditions.
6. Recheck acceptance behavior, errors, resource limits, and cleanup. Preserve the earlier evidence.
7. Report the before and after results, the differences, and the limits of the comparison.

Use real application entry points. A microbenchmark can explain a cost. Confirm the user effect end to end.
Compare equivalent outcomes and payloads. Keep failures, timeouts, noise, and missed samples visible.
Report an unknown result when the required evidence is missing.
Use approved project budgets. Keep any experimental threshold labeled as a choice for that workload.

## References

- [Interface performance](../../references/skills/letsimprove/references/interface-performance.md) covers browser and native workloads, clocks, timing, resource use, and comparable evidence.
- [WebAssembly profiling](../../references/skills/letsimprove/references/webassembly-profiling.md) covers loading, execution, and the count, size, and duration of memory movement across boundaries.
