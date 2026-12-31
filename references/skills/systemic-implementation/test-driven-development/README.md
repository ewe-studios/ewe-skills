# Prove a behavior before implementing it

Use Test-Driven Development when adding a behavior or reproducing a defect.
Provide one scenario with concrete inputs, expected output and the reason it matters.

> Reproduce the duplicate submission with two clicks. Check that the store contains exactly one new task.

## Follow one test through the change

1. Name the behavior. Write why the test matters and what it checks above the test.
2. Write one independent test that checks the exact result.
3. Run it. Confirm that the missing behavior causes the failure.
4. Write only the code that makes this test pass.
5. Run the test again. Simplify the code while the test continues to pass.
6. Start the next test only after this cycle succeeds.

Expect evidence of the initial failure and the passing result.
A setup failure cannot prove the defect. A test must make a meaningful assertion.

See the [worked examples](examples/tdd-workflow-examples.md), [test patterns](examples/tdd-patterns.md) and [documentation examples](examples/test-documentation.md).
The [skill instructions](SKILL.md) link to language-specific testing guidance.
