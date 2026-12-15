# Implement a Rust change

Use [Rust Clean Implementation](SKILL.md) to design public functions, handle failures and keep shared code portable.

## What to provide

Identify the public operation, expected result, failure cases and supported targets.
Describe how a caller receives data and whether the crate can use the Rust standard library.

## Example request

> Update the download client to return data as it arrives. Reject a failed response before reading the body. Keep the current request type.

## What to expect

1. The agent checks existing project types and helpers before choosing another dependency.
2. It checks the response status and returns a stream that supplies data in parts.
3. It defines errors that callers can distinguish and documents when they occur.
4. It adds diagnostic events through `tracing` and checks successful and failed requests.

Ask for the public signature, changed callers and test results.
If a generated request type lacks a field, the generator and its output need a coordinated change.

See [error handling](examples/error-handling-guide.md), [standard library constraints](examples/no-std-support.md) and [testing](../testing/README.md).
