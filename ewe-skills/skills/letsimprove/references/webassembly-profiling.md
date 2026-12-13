# Profile WebAssembly loading, execution, and data movement

Use this guide when a WebAssembly (Wasm) application crosses a loading, execution, memory, or worker boundary.
Keep the application behavior check and the profile linked to the same workload.
Agree separate budgets for the user-visible result and any internal measurement in the plan.
See the [interface performance guide](interface-performance.md).

## Terms

| Term | Meaning |
| --- | --- |
| Linear memory | The byte-addressable memory that a Wasm module reads and writes. |
| Boundary | A move between the host, linear memory, a worker, or a rendering service. |
| Copy | A movement that creates a second instance of the payload bytes. A view can refer to existing bytes. |
| Transfer | A move of ownership. A transferred `ArrayBuffer` loses its bytes at the sending side. |
| Shared memory | Storage that connected agents can access. Coordinate access before they read or change it. |
| Span | Observed start and end events for one operation in a trace. |
| Control run | A run that holds selected conditions constant to measure the effect of one change. |

## Measure loading and readiness

Measure the usual application entry point with the intended production assets and host.
Use separate cold and warm conditions. Record whether the browser reuses network bytes, a compiled module, workers, or persistent data.
Keep the following stages visible.

| Stage | Evidence |
| --- | --- |
| Fetch | Request start, response start and end, status, cache source, compression, transfer size, and decoded module size. |
| Compile and instantiate | Compile and instantiate spans where the runtime supplies them. Record the loading method and module cache state. |
| Initialize | Binding setup, imports, worker creation, memory setup, and the application start function. |
| Restore | Saved data lookup and decode, connection opens and closes, waits, migrations, and dependencies. |
| Present and use | First relevant frame, first usable action, its final response, and startup errors. |

Streaming compilation can overlap download. Record the overlapping spans.
Compute overall duration from the stage boundaries. Record overlap separately.
If the runtime exposes only a combined stage, record its duration and mark the individual durations unknown.
For a server-side Wasm host, record engine version, module cache, compilation method, imports, and guest startup.
Use the same measured action to reach a usable state in every comparison. [Navigation Timing](https://www.w3.org/TR/navigation-timing-2/), [WebAssembly streaming instantiation](https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/instantiateStreaming_static).

## Measure execution and boundary costs

Begin with the user-visible duration. Then profile the stages it uses.
Keep a cold first execution and a warmed steady execution separate.
Record task or thread, central processing unit (CPU) time, wall time, blocking, allocation, and memory growth where available.
Collect a browser trace or a native host profile for the same input sizes. [Chrome Performance panel](https://developer.chrome.com/docs/devtools/performance/).

For each transfer route, record:

- the sending and receiving contexts and the direction of movement
- the operation count and logical payload bytes at the boundary
- observed payload copy counts and copied bytes, by direction and copy site
- serialization, allocation, copy, queue, synchronization, and decode time when measurable
- ownership after the call, lifetime of views, bytes retained, and cleanup

Count real copying separately from calls, transfers, access to a shared view, and message headers.
A single call can allocate, convert text, copy into linear memory, and later copy out.
Inspect generated bindings and hot paths. Instrument known copy sites and retain trace evidence for those counts.
Separate observed counts from estimates. Browser, engine, and graphics driver copies can remain unknown.
Claim zero copies only for a measured boundary. Preserve the scope of the observations.

## Compare the data movement routes

| Route | What it does | What the test must prove |
| --- | --- | --- |
| Copy | The sender retains its bytes and the receiver gets a separate payload. | Count bytes copied per site. Identify allocation and serialization. Verify both copies keep their expected values. |
| Transferable `ArrayBuffer` | The message transfers ownership of the buffer. The sender's original buffer becomes detached. | Verify detachment and receiver contents. Count copies into and out of the transferred buffer separately. Transfer the typed array's backing buffer only when its ownership and extent are correct. |
| `SharedArrayBuffer` | Eligible contexts can access the same backing memory. Posting the buffer does not transfer ownership. | Verify the target supports sharing. Declare the synchronization and ownership protocol. Measure copies used to fill or consume the shared region separately. |

Check secure context and cross-origin isolation when the browser requires them.
Check the actual origin policy, worker support, and the fallback on each target.
Do not weaken the application's isolation policy to run a measurement.
With shared memory, verify synchronization, bounds, ownership, and recovery under contention.
Use the runtime's atomic operations when the shared protocol needs them.
Do not block the browser's main thread while it waits for a worker.

When memory grows, obtain a valid view for the new extent.
For unshared Wasm memory, growth can detach the old buffer.
A previous shared-memory view can remain valid for its old extent. Obtain the new view to access the added bytes.
Track those lifetimes and the cost of growth separately from transfer costs. [Transferable objects](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Transferable_objects), [SharedArrayBuffer](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/SharedArrayBuffer), [Wasm memory growth](https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/Memory/grow).

## Run comparison controls

1. Use equal logical payloads and verify identical results before comparing times.
2. Keep engine, process count, worker topology, runtime mode, input order, and error handling constant.
3. Record allocation strategy, reuse, memory limits, and any warm-up for each route.
4. Run a copy control, an eligible transfer run, and an eligible shared-memory run separately.
5. Include an empty payload control to measure dispatch cost. Include representative and upper-bound payload sizes.
6. Include saturation and cancellation. Verify ownership and resource release after a sustained run.
7. Compare tested routes with and without diagnostic instrumentation when instrumentation can change the result.

Report unsupported modes as such and record which fallback actually ran.
Compare wall time, CPU time, bytes, memory, and response correctness together.
Keep timing differences between source, destination, and presentation clocks explicit.

## Worked example

A test sends a 256-kibibyte image tile to a worker. One kibibyte is 1,024 bytes.
The instrumentation observes an explicit copy into Wasm memory and an explicit copy into a worker-bound buffer.
It records two copy sites and 524,288 copied bytes per tile.
A transfer control detaches the sender's worker-bound buffer. This proves that handoff, but leaves both earlier copies in the count.
A shared-memory control uses an indexed region of linear memory and records zero copies at the worker handoff.
It records any copies that populate the region or produce a rendered result separately.
In every row, keep unobservable engine copies unknown.

Keep a trace row by phase, workload, revision, host, and measured boundary.
Include the raw counts and units, the approved budget, and the claim each observation can support.
Use the [Lets Design reporting guide](../../letsdesign/guidance/interaction-and-performance.md) for the audit.
