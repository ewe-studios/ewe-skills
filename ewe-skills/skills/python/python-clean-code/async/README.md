# Keep Python tasks responsive

Use [Python with Async Code](SKILL.md) when one slow operation delays unrelated work.
The event loop schedules tasks whenever a running task gives up control.

## What to provide

Identify the slow call, its caller, the time limit and the work that must continue during the wait.
Describe what should happen to pending tasks when the caller cancels.

## Example request

> The preview generator freezes other requests during file conversion. Keep the service responsive and release its queue slot after cancellation.

## What to expect

1. The agent traces the call and identifies where it blocks the event loop.
2. It checks for an asynchronous alternative or moves blocking work to a suitable worker.
3. It defines how the task handles cancellation, time limits and resource cleanup.
4. It tests that a second request progresses while the conversion runs.

Ask for the changed code and [test results](../testing/README.md), including the cancellation case.
Cancelling a wait can leave work running in a thread. The test must check what happens to that work.
