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

## Compare four data movement routes

Compare the full operation from the original data source to the verified result.
A sender can copy a payload before it sends a reference to a worker.
A staging buffer is a separate area that temporarily holds bytes between the producer and consumer.
An offset is the byte position of the first item in a memory region.

| Route | What it does | What the test must prove |
| --- | --- | --- |
| Conventional copy | The sender keeps its bytes. The receiver gets a separate payload. | Verify content and independence after a write. Count copies at each boundary, including generated bindings. |
| Transferable `ArrayBuffer` | A message transfers ownership of the backing buffer. | Verify sender detachment and receiver contents. Include any copy into or out of the buffer. Account for replacement buffers. |
| Separate shared staging buffer | The producer and consumer use a `SharedArrayBuffer` outside Wasm linear memory. | Measure each fill and drain. Count copies between the staging buffer and each module's memory. Verify ownership during reuse. |
| Direct shared Wasm memory | Both participants use the same shared `WebAssembly.Memory`. The producer writes the result directly at an agreed offset. | Pass the offset and length. Verify the consumer reads the same region in place. Count any input or output copies outside it. |

Transfer a backing buffer only when the sender owns its full extent and can release all views.
For each shared route, publish the region only after the write completes.
Check the memory identity, bounds, alignment, and operation identifier before each read.
Prevent reuse until the final reader releases the region. Detect stale results after cancellation or reuse.
A shared buffer alone does not prove that either participant processes the data in place.

### Browser reference control

When the application only displays an image, compare a browser-owned `File` or `Blob` reference separately.
Pass the reference or use an object address from `URL.createObjectURL`.
Check the visible result. Release the address with `URL.revokeObjectURL` after its final use.
Record object creation, decode, presentation, retained memory, and cleanup.
Keep this control separate from workloads that must read, hash, or transform bytes.
A reference can avoid an application copy. Browser decoding and internal storage can still use memory.

### Check sharing and memory growth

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

1. Use identical input bytes, useful computation, output requirements, and completion conditions across the four routes.
2. Keep engine, process count, worker topology, build, input order, and error handling constant.
3. Run empty, representative, and upper-bound payloads. Use the empty case to measure dispatch cost.
4. Run first-use allocation and steady reuse separately. Apply the same warm-up and reuse policy where possible.
5. Test each direction and a round trip. Repeat reads and writes with known changes on every pass.
6. Run concurrent producers and consumers, sustained load, saturation, cancellation, and recovery.
7. Verify every output byte against an independent expected result for every operation. Check order, length, and operation identity.
8. Check ownership, released regions, memory retention, and errors after the run.
9. Repeat with diagnostics disabled when instrumentation can change the result.

A check of only the first and last bytes measures message delivery. It cannot verify the full payload.
Report unsupported routes separately. Record the reason and the fallback that actually runs.
Keep failed, missing, duplicate, stale, and corrupted results in the report.

## Measure the full operation

Start timing before allocation or buffer acquisition. Stop after the consumer verifies the complete result.
Record time to the user-visible result separately when the action includes presentation.
Use one monotonic clock for each duration. Align trace clocks before comparing events from different workers.
Record overlapping spans separately. Measure total elapsed time directly.

| Cost | Required observations for each route and direction |
| --- | --- |
| Setup | Allocation count, bytes, allocation time, pool wait, initialization, growth, and reuse. |
| Movement | Logical bytes, actual copy count, copied bytes and time per site, serialization, transfer time, and queue delay. |
| Coordination | Publication, synchronization, lock waits, contention, ownership return, and release time. |
| Execution | Producer and consumer work, repeated reads and writes, verification time, and CPU time. |
| Memory | Baseline, peak, and retained memory for each process, worker, and Wasm memory where measurable. Define the accounting scope. |
| Outcome | Total elapsed time, request rate, completed operations per second, observed errors, and time through cleanup. |

Report raw samples, workload duration, concurrency, and latency percentiles with sample counts.
Keep unobservable copies and missing measurements unknown. Check whether process totals count shared memory more than once.
Recommend a route only when it preserves correctness and improves the agreed outcome within the resource limits.

## Worked example

A worker transforms every byte of a 256-kibibyte tile. One kibibyte is 1,024 bytes.
The producer generates a different pattern for each tile. The consumer returns the transformed tile.
Verify all 262,144 output bytes on each round trip.
Run the same transformation and checks with each route.

- A copy into Wasm and a copy into a worker buffer move 524,288 bytes before dispatch.
- A transfer can remove a message copy while retaining both earlier copies.
- A separate shared staging buffer can still require one copy to fill it and another to drain it.
- Direct production in shared Wasm memory lets the consumer process the tile by offset. Verify reuse after the reply.

These counts illustrate the outbound path. Measure the return path, synchronization, and total duration before choosing a route.

Keep a trace row by phase, workload, revision, host, and measured boundary.
Include the raw counts and units, the approved budget, and the claim each observation can support.
Use the [Lets Design reporting guide](../../letsdesign/guidance/interaction-and-performance.md) for the audit.
