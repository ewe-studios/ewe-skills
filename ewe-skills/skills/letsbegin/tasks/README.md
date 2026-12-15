# Track a project task

Use a task for supporting work, such as a dependency update or a build check.
Use a [story](../story/README.md) when a person gains a new capability.

> Add a check that reports missing gallery test data before the browser suite starts.

Give the coordinator the [workbench](../README.md) name, affected files, dependencies, expected result and recovery steps.
Explain which story needs the result.

## Run the task

1. Put a blocking task before the dependent story in `WORKBENCH.md`.
2. Create `tasks/01-check-gallery-data/task.md` from the [task template](../templates/task.md).
3. State each step, how to observe its result, and how to undo the change.
4. List the exact check commands, expected output and completion conditions.
5. Give the worker the task file and the relevant [skills](../skills.md).
6. Ask a fresh agent to run the checks. Return failures to the worker and check again.
7. Record the result in `progress.md` and lasting findings in `learnings.md`. Commit the verified task.

In this example, try a complete data set and a copy with one picture missing.
Check that the incomplete case reports the missing file before the browser starts.
The complete case must allow the suite to start.

## Inspect the evidence

A short check fits in `task.md`. A longer check has its own `checks/<number>-<name>/check.md` inside the task.
The check names the command and the observation that proves the result.
A successful build alone cannot show whether the missing file stops the browser suite.

See the [example task](examples/task.md), [example check](examples/check.md) and [skill instructions](SKILL.md).
