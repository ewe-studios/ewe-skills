---
id: task-01
status: complete
depends-on: []
blocks: []
checks: [writing-hook, 02-references]
---

# Install the writing reminder

## Outcome

Each letsbegin start or resume ensures one owner-supplied UserPromptSubmit command in each product.
It provides Simplified Technical English guidance for future prompts.

## Why this is a task

The owner requests a project hook. It changes workbench setup without adding a session lifecycle feature.

## Dependencies

Use Python 3 and a writable project directory. No active letsagent session is necessary.

## Steps

1. Let letsagent install the same command in .claude/settings.json and .codex/hooks.json.
   On start and resume, letsbegin uses the letsagent writing-only option. It also reminds the agent directly.
2. Preserve unrelated hooks, the letsagent reminder and project settings.
3. Verify that repeating the operation leaves the files unchanged.
4. Document hook trust, the settings files and when each product reads them.

## Checks

Run these commands from the repository root.

```sh
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -v
python3 -B .workbenches/letsagent/checks/02-references/check.py
```

Expect zero exit codes. Run the installed command in a shell and compare its output with the owner request.

## Done when

Both products receive one matching command. The installer rejects invalid settings before writing either file.

## Risks and rollback

A duplicate command repeats the instructions. Check every handler group.
Remove only this command from each product to undo the installation. Keep other commands and settings.
