# Use Valtron from Rust

Use the [Valtron usage guide](SKILL.md) to call an existing task, combine streams or pass results to an asynchronous caller.
An adapter changes how the caller receives values while preserving the underlying task.

## What to provide

Show the producing function, its caller and the execution target.
Explain whether the caller needs one result, each item as it arrives or a final collection.
Include restrictions on moving work between threads.

## Example request

> Process each downloaded chunk in a browser task. Keep the browser responsive while the stream waits. Report a failed chunk to the caller.

## What to expect

1. The agent checks the stream item type and whether the task can move between threads.
2. It selects a compatible adapter, such as `into_next_stream()` for successive values.
3. It waits for progress without repeatedly polling a task that cannot run.
4. It verifies item order, errors and the end of the stream.

A task that lacks `Send` cannot move freely between threads. The agent must check the chosen adapter's requirements.
Use the [iterator guide](../iterators/README.md) when the producer itself consumes too many inputs in one call.
