# Build a Valtron iterator

Use [Rust Valtron Iterator Creation](SKILL.md) for a custom operation that filters, combines or transforms streams.
A poll is one request from the scheduler for progress.

## What to provide

Name the iterator type, the input sequence and the expected result of each poll.
Include cases where an input must wait, where a value should disappear and where the stream ends.

## Example request

> Fix a filter that scans until it finds a match. Show what each poll returns for two rejected values and one accepted value.

## What to expect

1. The agent follows each call to `next()` and counts the input items it consumes.
2. It returns `Ignore` for each rejected value and preserves the waiting and completion signals.
3. It keeps any required state between calls.
4. It tests the sequence of progress signals and the accepted value.

For this example, the first two calls each reject one item. The third returns the accepted item.
Checking only the final value can hide a loop that delays other tasks.

For ordinary application state changes, start with the [Valtron usage guide](../usage/README.md).
