# Test Python behavior with pytest

Use [Python Testing Excellence](SKILL.md) to add regression tests or review what an existing test actually proves.
A regression test reproduces a failure and checks that the correction continues to work.

## What to provide

Identify the public function or workflow, expected results, known failures and required services.
Include a small failing example when possible.

## Example request

> Test the discount calculator at zero, one and the maximum quantity. Verify the exact error above the limit.

## What to expect

1. The agent puts tests under `tests/` and separates isolated calculations from checks that need another service.
2. It uses repeatable inputs and keeps setup data near the tests that need it.
3. It checks actual results and errors. It uses real project code and services where available.
4. It reports the cases, failures, coverage and any unavailable dependencies.

The skill sets a 100 percent coverage target for new code.
Coverage measures which code runs. Explicit checks show whether each result is correct.

See [Django testing](../django/testing/README.md) for database models and [asynchronous Python](../async/README.md) for cancellation.
