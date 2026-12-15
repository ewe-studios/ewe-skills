---
id: 02-references
trigger: after-feature
order: 2
scope: 01-resume-work
severity: high
---

# Check skill and role references

## Purpose

Each tracked skill has a user guide. Each plugin skill has one entry in the [skills map](../../../../ewe-skills/skills/letsbegin/skills.md).
The repository uses one source for each role under [letsagent](../../../../ewe-skills/skills/letsagent/agents/).

## Prerequisites

Use Python 3.9 or later and Git. Start in the repository root.
Stage new files before the final check so Git lists them.

## Command

```sh
python3 -B .workbenches/letsagent/checks/02-references/check.py
```

## Expected observation

The command prints the counts and exits with zero.
It checks each guide's link to its own skill, packaged file references and local Markdown links.
It checks the names, paths and examples in the plugin map. The repository runner skill stays outside that map.
It also checks for duplicate role guides and obsolete role or skill paths.

The check reads the working copies of files in the Git index.
It skips fenced code, inline code, sample project paths and external links during Markdown link checks.
It makes no network requests. It cannot verify files in a downstream project.

## Failure meaning

A missing role or skill can leave an agent without its instructions.
Report the command, exit code and each failing path to the coordinator.
