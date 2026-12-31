# Measure and improve performance

Use letsimprove when a user action takes too long or a workload uses too many resources.
Describe the action, expected result, build, host, sample data and any approved limit.
State whether you want a diagnosis or an implementation.

> Measure the time from selecting a gallery image to seeing the next picture. Compare a fresh start with a warm reload.

## Compare the same action

1. Agree on the [acceptance criteria](../letsbegin/guides/interface-acceptance-plan.md). Define the start and end of the measurement.
2. Run the original build with isolated test data. Keep the raw samples, errors and missed actions.
3. Measure how much time the application spends waiting, processing and displaying the result.
4. Choose one change that addresses the measured delay. For a diagnosis, stop with the evidence and recommendation.
5. After approval, implement the change. Repeat the workload under the same conditions.
6. Confirm that the application still produces the expected result. Check errors and resource use.

Expect a comparison with the original measurements and an explanation of any changes in test conditions.
Without an approved limit, report the measurements and leave the acceptance decision open.
A screenshot alone cannot prove a timing improvement.

See the [skill instructions](SKILL.md), [interface measurements](references/interface-performance.md) and [WebAssembly measurements](references/webassembly-profiling.md).
