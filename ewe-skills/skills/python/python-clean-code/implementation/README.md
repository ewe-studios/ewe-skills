# Change Python behavior safely

Use [Python Clean Implementation](SKILL.md) to implement a function, refine an interface or make an error useful to callers.

## What to provide

Show a call that should succeed and a call that should fail.
Specify the return value, the expected error and any callers that require compatibility.

## Example request

> Make the quantity parser accept positive integers. Reject zero with our existing quantity error. Keep the return type unchanged.

## What to expect

1. The agent checks existing helpers and error types before adding dependencies.
2. It implements the rule and adds type hints.
3. It documents inputs, return values and errors for public functions.
4. It checks the affected callers and reports the results of available type checks and tests.

A type check cannot prove that the parser rejects zero.
Use the [testing guide](../testing/README.md) to verify the exact error and the smallest valid value.
