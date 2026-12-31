# Keep Tokio tasks responsive

Use [Rust with Async Code](SKILL.md) when a Tokio task waits too long, delays another task or leaves work running.
Tokio schedules asynchronous Rust tasks. A channel carries messages between those tasks.

## What to provide

Describe the sender, receiver and expected behavior when the receiver slows down.
Include the time limit, shutdown conditions and a way to reproduce the delay.

## Example request

> The log writer falls behind during bursts. Limit the queue, keep the status task responsive and report when the writer stops.

## What to expect

1. The agent traces where tasks wait and where a blocking operation occupies a runtime thread.
2. It checks how a bounded channel should handle a full queue and a closed receiver.
3. It defines how tasks finish and how the caller receives failures.
4. It tests each outcome in an isolated runtime using `current_thread`.

Ask for the changes and evidence that the status task still runs under load.
A queue limit alone cannot establish how many messages the writer can process per second.

Use [deterministic simulation](dst/README.md) when the failure depends on network timing.
