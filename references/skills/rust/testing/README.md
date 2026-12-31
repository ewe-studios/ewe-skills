# Verify Rust behavior

Use [Rust Testing Excellence](SKILL.md) when adding tests or checking whether a test exercises the real implementation.

## What to provide

Name the package and public operation. Give an accepted input, a rejected input and a boundary value.
List any required features, services or external runtimes.

## Example request

> Test the reader with empty frames, frames at the limit and frames one byte over the limit.

## What to expect

1. The agent identifies the public entry point and checks how the crate registers its tests.
2. It places Rust tests under the crate's `tests/` directory.
3. It checks the returned data or specific error for each case.
4. It reports which tests run and which features and platforms they cover.

A test that replaces the frame reader with a fake cannot prove the reader enforces its limit.
A browser runner belongs in the crate's `integration/` directory when the browser must drive the test.

See [test organization](examples/test-organization.md), [three input cases](examples/three-test-validations.md) and [feature selection](examples/feature-gated-tests.md).
