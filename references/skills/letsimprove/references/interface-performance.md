# Measure interface performance

Use the approved [interface acceptance plan](../../letsbegin/guides/interface-acceptance-plan.md) as the measurement contract.
Use this reference to measure the browser or native host, isolate a cost, and verify an improvement.

## Terms

| Term | Meaning |
| --- | --- |
| Budget | An approved limit for one measurement under stated conditions. |
| Baseline | Evidence from a named revision or configuration used for comparison. |
| Hit area | The part of the interface that accepts a point input for a control. |
| Receipt | The recorded input, resulting state, and measurements for one check. |
| Usable | The expected view responds to its first relevant action and shows the result. |
| Cold start | The declared process, profile, cache, and storage state contains no prepared run state. |
| Warm reload | The same site or application reopens with the stated saved state and cache conditions. |
| Percentile | A value at a stated rank in sorted samples. Use p50 for the median and p95 for the 95th percentile. |
| Fixture | Test-owned data, processes, and profiles that reproduce one case. |

## Set the workload and budgets

1. Name the user outcome, interaction, host, delivery mode, and required scenario.
2. Set the fixture size, representative inputs, start state, and exact completion condition.
3. Name the operating system, browser or device, build mode, revision, and runtime versions.
4. Record viewport, scale, input method, and refresh rate when they affect the measurements.
5. Record process, profile, disk cache, browser cache, saved data, network conditions, and any warm-up.
6. State the number of trials, percentile method, sample exclusions, and workload duration.
7. Give each budget its value, unit, comparison, host scope, and failure meaning.
8. Agree the budgets with the owner. Record a baseline before you change behavior or a limit.

Use the budget from the approved plan. Report an observed baseline when the plan has no approved limit.
Keep a harness timeout and an outcome budget as separate recorded values.
Record a host-specific value when hosts use different units or meet different requirements.
A small sample can explain a regression. It cannot establish a stable tail percentile.
Keep cold trials, warm trials, failures, and interrupted trials identifiable in the raw output.
Do not include warm-up samples in a declared steady measurement.

## Collect browser and native evidence

Use the real host and usual input path for an acceptance result.
Keep the browser profile, device, input, and captures separate from a person's active session.
Record whether the browser is headless or visible. Record whether a device is physical, simulated, or emulated.

- In a browser, use named input targets, hit tests, computed bounds, and a rendered or accessible result.
  Record dimensions in Cascading Style Sheets (CSS) pixels and record device scale separately.
  Use a supported event or performance trace to measure input delay, execution, and presentation.
  Use a presented frame to prove a visible response. [Event Timing](https://www.w3.org/TR/event-timing/).
- On a native host, use the platform accessibility and input services, the actual window or device, and a platform trace.
  Record points, density-independent pixels, or display pixels as the host reports them.
  Keep accessibility bounds and the actual hit area distinct. Use a physical device when that is the promised performance host. [Android system tracing](https://developer.android.com/topic/performance/tracing), [Apple app performance](https://developer.apple.com/documentation/xcode/improving-your-app-s-performance).
- Use a monotonic clock for elapsed time. Compute a duration within one clock domain.
  Correlate browser, native, worker, and service receipts by a stable action identifier.
  Align trace time origins before comparing timestamps from different processes.
- Record what marks first shell, first usable action, and the final visible state.
  For database-backed startup, record connection counts and time in open, wait, operation, and close when available.
  For WebAssembly loading and execution, use the [profiling guide](webassembly-profiling.md).

Control the environment for budget decisions. Record contention, power state, and the cost of trace collection.
Use an uninstrumented run to check the user-visible timing if instrumentation can affect it.
Use a mocked clock for deterministic order tests. Use actual host timing for budget results.
Use screenshots for observed appearance. Collect input receipts and traces for timing and sustained behavior.

## Diagnose an asset cache on reload

Use the browser network trace with its normal cache policy first.
Save request method, response status, cache source, and the request and response cache headers.
Record whether a memory cache, disk cache, service worker, or network supplies the representation.
If a shared cache is present, collect its available age and cache status.
Repeat with an explicit hard reload or cache bypass. Record the exact browser action and any disabled cache setting.
Keep browser, service worker, and intermediary cache controls identifiable. [Chrome Network panel](https://developer.chrome.com/docs/devtools/network/reference/).

Log the Hypertext Transfer Protocol (HTTP) bytes sent over the measured connection and the decoded size of the representation separately.
State whether the wire count includes headers, framing, and transport overhead.
A browser resource timing transfer size includes response headers and can hide detail for cross-origin requests.
Use the network trace or origin receipt to distinguish missing data, cache reuse, and a bodyless response.
Record the response `Cache-Control`, entity tag (`ETag`), and `Last-Modified` where present.
For revalidation, record the actual `If-None-Match` or `If-Modified-Since` request and response.
A `304 Not Modified` returns response headers and uses the cached representation. Its response has no body.
Check `HEAD` support separately. A supported `HEAD` returns no body. A failed `HEAD` does not prove a browser `GET` or its revalidation failed. [HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110.html#name-head), [HTTP caching](https://www.rfc-editor.org/rfc/rfc9111.html#name-validation), [Resource timing transfer size](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming/transferSize).

### Worked cache diagnostic

Serve one versioned fixture asset at a stable address with `Cache-Control: no-cache`.
Give it a distinct `ETag` and `Last-Modified` value for each version.
Use the same content encoding in the following example. Wire body bytes exclude headers and framing.

| Run | Observed request and status | Source | Wire body bytes | Decoded representation | Correctness check |
| --- | --- | --- | ---: | ---: | --- |
| Cold load | `GET` → `200`, version A | Network | 65,536 | 262,144 bytes | Version A runs. |
| Normal reload, unchanged | `GET` with `If-None-Match: "A"` → `304` | Network validator and cached body | 0 | 262,144 bytes reused | Version A runs. |
| Hard reload, unchanged | `GET` → `200` in this run | Network | 65,536 | 262,144 bytes | Version A runs. |
| Normal reload, after update | `GET` with `If-None-Match: "A"` → `200`, version B | Network | 66,560 | 266,240 bytes | Version B runs on a normal reload. |
| Next normal reload | `GET` with `If-None-Match: "B"` → `304` | Network validator and cached body | 0 | 266,240 bytes reused | Version B still runs. |

These example observations apply to the stated fixture and cache policy. Use the observed browser behavior in an actual report.
Verify the loaded asset with a known version marker or digest and its visible result.
For content-hashed assets, verify a normal reload uses a document or manifest that references the new address.
Keep a hard reload as a diagnostic control. Check correct invalidation with the normal user path.

## Put the evidence in the workbench

Use the [check contract](../../letsbegin/Coordinator.md#7-the-check-contract) for the command, expected result, and failure meaning.
The driver returns typed receipts. Keep host-specific measurements in the driver.

Record the command, exit code, revision, host, mode, and fixture for every run.
Keep the raw samples, traces, and captures in versioned or identified evidence.
Record the observed value, unit, budget, and result for each measurement.
Mark a missing observation as unknown. Give a reason when a category does not apply.
Record the interface effect in the [Lets Design report](../../letsdesign/guidance/interaction-and-performance.md).
Preserve the old samples so the same comparison can be repeated.

## Worked example

A feature plan can require a list to restore the last accepted item after reload.
The rapid interaction check sends two direct selections while the first operation is pending.
With the approved latest-selection behavior, the last item renders and reopens as selected.

A separate response time check uses 100 measured selections after 10 warm-up actions.
The plan approves a p95 budget of 120 milliseconds on its reference host and uses the nearest-rank method.
At 100 samples, that method reads the 95th value in ascending order.
This example records 143 milliseconds before the change and 118 milliseconds afterward.
The new timing passes. Verify separately that each action completes and the saved selection matches the rendered selection.
