# Choose a Valtron skill

Use [Rust Valtron](SKILL.md) to decide how to work with Valtron tasks and streams.
Valtron schedules work in small steps. A stream can report progress before the final result arrives.

## What to provide

Share the producer, the caller and the sequence of results you expect.
Explain whether you want to consume an existing stream or change how it produces values.

| Your task | Guide |
| --- | --- |
| Await a result or process a stream from an asynchronous function | [Use Valtron](usage/README.md) |
| Represent an application task as state transitions | [Use Valtron](usage/README.md) |
| Implement a custom filter or combine several input streams | [Create an iterator](iterators/README.md) |

## Example request

> My caller needs the next available item from an existing stream. Which guide applies, and where should the caller wait?

## What to expect

The agent traces the caller and producer. It identifies where control returns to the scheduler.
For this example, it selects the usage guide and identifies an adapter for the existing stream.

This index selects a guide. Confirm the available methods against your project's Valtron version before changing the caller.
