# Ewe Skills

> Guides for planning, building and checking software with coding agents.

This repository holds the `ewe-skills` plugin.
A workbench keeps the stories, tasks, checks and shared tools for one outcome together.
The main model is the coordinator. It decides the order and guards each step.

Start with [letsbegin](ewe-skills/skills/letsbegin/README.md) to organize the work.
Read the **[letsagent setup and hook guide](ewe-skills/skills/letsagent/README.md)** to manage workers and resume from Git.

[Install the plugin](#install) · [Manage agent sessions](#manage-agent-sessions) · [Browse all skill guides](#skill-guides)

## What is here

- **`AGENTS.md`** is the entry point. It sends the main model and the worker to their role guide.
- The [main agent](ewe-skills/skills/letsagent/agents/main-agent.md), [worker](ewe-skills/skills/letsagent/agents/worker-agent.md) and [temporary state writer](ewe-skills/skills/letsagent/agents/state-writer.md) share one set of role guides.
- **`ewe-skills/skills/`** holds the skills. A skill is a directory with a `SKILL.md` file.
- **`ewe-skills/skills/letsbegin/`** holds the coordinator, the story skill, the task skill, and the workbench templates.
- **`templates/`** holds older specification templates. New work uses `letsbegin/templates/`.

## Structure

```text
.
├── .github/
│   └── workflows/
│       └── publish-antigravity-plugin.yml
├── README.md
├── AGENTS.md
├── CHANGELOG.md
├── plugins.json               # Submodule Antigravity plugins
├── skills.json                # Submodule Antigravity skills
├── .agents/
│   ├── plugins.json           # Standalone Antigravity plugins
│   ├── skills.json            # Standalone Antigravity skills
│   └── plugins/marketplace.json
├── ewe-skills/
│   ├── .antigravity-plugin/plugin.json
│   ├── .claude-plugin/plugin.json
│   ├── .codex-plugin/plugin.json
│   └── skills/
│       ├── letsagent/         # Agent sessions and recovery
│       │   └── agents/
│       │       ├── main-agent.md
│       │       ├── worker-agent.md
│       │       └── state-writer.md
│       ├── letsbegin/         # Coordinator, story, tasks, templates
│       ├── letsimprove/       # Performance profiling and proof
│       ├── rust/              # Rust skills
│       ├── python/            # Python skills
│       ├── systemic-implementation/
│       ├── systemic-verification/
│       ├── mobile-designing/
│       ├── games/
│       ├── researching/
│       └── git-workflow/
├── scripts/
│   └── build-antigravity-plugin.py
└── templates/                 # Older specification templates
```

## Manage agent sessions

Use [letsagent](ewe-skills/skills/letsagent/README.md) with an existing letsbegin workbench.
A worktree is a directory that holds one checkout. On `master`, [find the assigned checkout](ewe-skills/skills/letsagent/README.md#discover) before setup.
Use a linked checkout at `[project]/.worktrees/<name>` for every agent, even after cloning.
The branch must match `<name>` exactly. For example, use branch `gallery` in `.worktrees/gallery`.
Use the workbench name for the main branch and directory. Ask the owner before creating or renaming a checkout.
Each `.workbenches/<name>` directory has a 1-to-1 pairing with `.agentbench/<name>` using the exact same `<name>`.
Never split one body of work across workbenches. Each separate workbench is an independent body of work on its own.
Because each workbench is independent, there is no global pointer file on `master`.
The main and worker records show each worktree path relative to the primary project directory.
The main agent manages workers and publishes their records with project changes.
Workers in linked checkouts [save their records in the main worktree](ewe-skills/skills/letsagent/README.md#use-the-assigned-worktree).

| Product | Begin | Resume |
| --- | --- | --- |
| Codex | `$ewe-skills:letsagent begin demo` | `$ewe-skills:letsagent resume demo` |
| Claude Code | `/ewe-skills:letsagent begin demo` | `/ewe-skills:letsagent resume demo` |

Replace `demo` with your workbench name. Use `close` for normal closure or `close --force` for immediate handover.
To manage an existing conversation, use `letsagent overtake demo` or `letsbegin overtake demo`.
Add the conversation's session identifier after `demo` to select it. The selected conversation must confirm its identity and project.
The [command guide](ewe-skills/skills/letsagent/README.md) explains each command and its recovery steps.

The main agent reviews completed assignments and new blockers as workers report them.
During steady work, routine checks repeat after waits of 5, 10 and 15 minutes.

Begin installs local Python commands and hooks in the project. Review new Codex hooks with `/hooks`.
Another computer needs the latest pushed branch. Local reminders do not publish changes.

## Install

Install `ewe-skills` from the `ewe-studios` marketplace.

### Codex

```sh
codex plugin marketplace add ewe-studios/ewe-skills
codex plugin add ewe-skills@ewe-studios
```

Start a session and enter `$ewe-skills:lets-begin`.

### Claude Code

```sh
claude plugin marketplace add ewe-studios/ewe-skills
claude plugin install ewe-skills@ewe-studios --scope project
```

Start a session and enter `/ewe-skills:letsbegin`.

### Antigravity

Install `ewe-skills` with the Antigravity command-line interface (CLI).
Clone `https://github.com/ewe-studios/ewe-skills`, or open an existing `.agents` checkout:

```sh
git clone https://github.com/ewe-studios/ewe-skills.git
cd ewe-skills
```

Validate `ewe-skills/.antigravity-plugin/plugin.json` and install the plugin from the `./ewe-skills` directory:

```sh
agy plugin validate --strict ./ewe-skills
agy plugin install ./ewe-skills
```

Antigravity scans plugin `skills/` directories one level deep.
In a workspace, Antigravity loads nested skills from `skills.json`.
For a `.agents/` submodule mount, use the root `plugins.json` and `skills.json` files.
For a standalone checkout of this repository, use `.agents/plugins.json` and `.agents/skills.json`.

#### Flat bundle without a `.agents` submodule

Use the `antigravity-plugin` branch to install all 42 skills without a `.agents` submodule:

```sh
git clone --branch antigravity-plugin --single-branch https://github.com/ewe-studios/ewe-skills.git ~/.local/share/ewe-skills-antigravity
agy plugin validate --strict ~/.local/share/ewe-skills-antigravity
agy plugin install ~/.local/share/ewe-skills-antigravity
```

The GitHub Actions workflow `.github/workflows/publish-antigravity-plugin.yml` runs `scripts/build-antigravity-plugin.py` on pushes to `master` to publish this branch.

### Local checkout

Run the marketplace command from your target project.
Replace `ewe-studios/ewe-skills` with the absolute path to the repository root that contains the marketplace files.
If this repository is a submodule, use the path to that submodule, such as `/path/to/project/.agents`.
The marketplace selects the nested `ewe-skills/` plugin directory.
Run the plugin installation command for your client in the target project.

## Skill guides

Each guide explains when to use the skill and what to provide. Start with the task you want to complete.

### Plan and coordinate work

- [Workbenches](ewe-skills/skills/letsbegin/README.md) · [Stories](ewe-skills/skills/letsbegin/story/README.md) · [Specification by example](ewe-skills/skills/letsbegin/story/spec-by-example/README.md) · [Tasks](ewe-skills/skills/letsbegin/tasks/README.md)
- [Agent sessions](ewe-skills/skills/letsagent/README.md) · [Research](ewe-skills/skills/researching/README.md) · [Local research hub](ewe-skills/skills/researching/local-research-hub/README.md)

### Design screens and games

- [Interface design](ewe-skills/skills/letsdesign/README.md) · [Ewe applications](ewe-skills/skills/letseweui/README.md) · [Mobile design](ewe-skills/skills/mobile-designing/README.md) · [Android](ewe-skills/skills/mobile-designing/android-material-design/README.md)
- [iPhone](ewe-skills/skills/mobile-designing/ios-human-interface-design/README.md) · [Games](ewe-skills/skills/games/README.md) · [Reference art direction](ewe-skills/skills/games/reference-art-direction/README.md)

### Implement, verify and deliver

- [Implementation](ewe-skills/skills/systemic-implementation/README.md) · [Implementation practices](ewe-skills/skills/systemic-implementation/implementation-practices/README.md) · [Test-driven development](ewe-skills/skills/systemic-implementation/test-driven-development/README.md) · [Verification](ewe-skills/skills/systemic-verification/README.md)
- [Code verification](ewe-skills/skills/systemic-verification/code-verification/README.md) · [Canvas capture](ewe-skills/skills/systemic-verification/headless-canvas-capture/README.md) · [Git workflow](ewe-skills/skills/git-workflow/README.md) · [Performance measurement](ewe-skills/skills/letsimprove/README.md)

### Rust

- [Rust guide](ewe-skills/skills/rust/README.md) · [Directories and configuration](ewe-skills/skills/rust/directory-and-configuration/README.md) · [Implementation](ewe-skills/skills/rust/implementation/README.md) · [Testing](ewe-skills/skills/rust/testing/README.md)
- [Tokio](ewe-skills/skills/rust/tokio/README.md) · [Deterministic simulation testing](ewe-skills/skills/rust/tokio/dst/README.md) · [Valtron](ewe-skills/skills/rust/valtron/README.md) · [Iterator creation](ewe-skills/skills/rust/valtron/iterators/README.md)
- [Valtron usage](ewe-skills/skills/rust/valtron/usage/README.md)

### Python

- [Python guide](ewe-skills/skills/python/python-clean-code/README.md) · [Directories and configuration](ewe-skills/skills/python/python-clean-code/directory-and-configuration/README.md) · [Implementation](ewe-skills/skills/python/python-clean-code/implementation/README.md) · [Testing](ewe-skills/skills/python/python-clean-code/testing/README.md)
- [Asynchronous code](ewe-skills/skills/python/python-clean-code/async/README.md) · [Shared repositories](ewe-skills/skills/python/python-clean-code/monorepo/README.md) · [Django configuration](ewe-skills/skills/python/python-clean-code/django/configuration/README.md) · [Django models](ewe-skills/skills/python/python-clean-code/django/models/README.md)
- [Django testing](ewe-skills/skills/python/python-clean-code/django/testing/README.md) · [Protocol Buffers](ewe-skills/skills/python/python-clean-code/grpc/protobuf/README.md) · [Remote procedure call services](ewe-skills/skills/python/python-clean-code/grpc/services/README.md)

### Repository only

The [GitHub runners guide](skills/ci-github-runners/README.md) covers virtualization in continuous integration jobs.
Use it from this checkout. The plugin excludes this guide.

## Use the workbench

1. Start a session in your project.
2. Enter the coordinator skill: `/ewe-skills:letsbegin` in Claude Code, or `$ewe-skills:lets-begin` in Codex.
3. Answer **What are we working on today?**
4. The coordinator creates `.workbenches/<name>/` with:
   - `WORKBENCH.md` — the order and the gates
   - `GOAL.md` and `RELEASE.md`
   - `progress.md` and `learnings.md`
   - `stories/`, `tasks/`, `checks/`, and `tools/`
5. The coordinator detects the stack, copies the stack checks, creates the first task, and starts the first unit.

A workbench holds one outcome. A story is a user outcome. A task is work outside a story, such as continuous integration (CI), tooling, dependencies, migrations, or hooks.
A check is a runnable observation. A fresh agent runs every check.
Profile or verify a performance improvement with [Lets Improve](ewe-skills/skills/letsimprove/SKILL.md).
Use `/ewe-skills:letsimprove` in Claude Code or `$ewe-skills:letsimprove` in Codex.

## How it works

### The coordinator

The main model is the coordinator.
It reads `WORKBENCH.md`, chooses the first unit whose prerequisites are complete, and runs the unit.
It does not write every unit itself. It loads the story skill or the task skill and delegates the work.
It starts the story process, the fact gathering, the writing, the fresh review, and the checks.

### Stories

A story has an outcome, examples, terms, behaviours, features, laws, and scenarios.
The coordinator asks the owner the questions one at a time.
A writer agent records only the agreed answers.
A fresh review agent checks the records against the agreed examples.
Each feature has an executable specification and checks.

### Tasks

A task has an outcome with no user story: a CI fix, a dependency pin, a migration, a hook, or a tool.
It has `task.md`, optional scripts, and checks.
A blocking task runs before the story that needs it.

### Checks

Each check has a directory with `check.md` and the script or tool it needs.
`check.md` states the trigger, the prerequisites, the exact command, the expected observation, and the failure meaning.
The coordinator runs the checks in numeric order.
A fresh agent runs each check and returns the evidence.
The coordinator cannot mark a check passed without that report.

### Research approval

A research note needs an owner approval.
The note stores an exact quote, the session identifier, and a hash of the note body.
The check finds the quote in a user message in the session transcript.
The check can run as a `PreToolUse` hook on writes to `research/*.md`.

### Skills map

`ewe-skills/skills/letsbegin/skills.md` maps every skill to its path and the task that needs it.
The coordinator selects the rows for the workbench and writes them to `WORKBENCH.md` under `## Skills`.
It gives an agent only the skills that its task needs.

## Discovery

Antigravity reads `ewe-skills/.antigravity-plugin/plugin.json` and scans one level under `skills/`.
In a workspace, Antigravity also reads `plugins.json` and `skills.json` to discover plugins and nested skills.
Claude Code scans one level under `skills/` and reads the `skills` list in `.claude-plugin/plugin.json`.
Codex scans the `skills/` tree recursively.
All three clients require the exact file name `SKILL.md`.

When you add a nested skill, add its directory to the Claude `skills` list.
Also add any new parent skill directory to `skills.json` and `.agents/skills.json` for Antigravity.
From this repository root, run `claude plugin validate ./ewe-skills` or `agy plugin validate --strict ./ewe-skills`.

## Core principles

1. **Record only agreed work.** Do not record a story, a task, or research that the owner did not settle.
2. **One unit at a time.** Finish the current story, task, or feature before the next.
3. **A fresh agent runs every check.** The coordinator records the evidence.
4. **A check is a runnable observation.** A promise is not a check.
5. **One owner per topic.** A skill that repeats another skill points to it instead.
6. **Stack examples live in stack skills.** A process skill stays stack-neutral.
7. **No artificial-intelligence attribution.** No commit or pull request names a tool.
8. **Short progress, indexed learnings.** `progress.md` holds the active unit. `learnings.md` holds the lifetime record.

## Customize

### Add a skill

1. Create `ewe-skills/skills/<group>/<name>/SKILL.md`.
2. Write the front matter with `name`, `description` and `metadata.law`.
   Add a sibling `README.md` and link it from the skill guides above.
3. Add the skill to `ewe-skills/skills/letsbegin/skills.md`.
4. If the skill is nested, add its directory to the `skills` list in `.claude-plugin/plugin.json`.
   If its parent directory is new, add that directory to `skills.json` and `.agents/skills.json`.
5. From this repository root, run `claude plugin validate ./ewe-skills` and `agy plugin validate --strict ./ewe-skills`.

### Add a group index

A group of related skills can have a `SKILL.md` at the group level.
The index states which sub-skill to read and in what order.
Do not add an index that only repeats the index one level down.

### Add an agent role

Keep role definitions in `ewe-skills/skills/letsagent/agents/`. Use the [worker guide](ewe-skills/skills/letsagent/agents/worker-agent.md) as a model.
Projects that mount this repository at `.agents/` use `.agents/ewe-skills/skills/letsagent/agents/`.
The installer copies the three supported roles into `.agentbench/tools/agents/`.
For a new role, update the [installer and hooks](ewe-skills/skills/letsagent/scripts/hooks.py) and [installation tests](ewe-skills/skills/letsagent/tests/test_hooks.py).
Edit the packaged guides. Local edits to installed copies can prevent an upgrade.

## Key documents

| Document | Purpose |
| --- | --- |
| `AGENTS.md` | The entry point and the role guide selection |
| [Main agent](ewe-skills/skills/letsagent/agents/main-agent.md) | The coordinator role |
| [Worker agent](ewe-skills/skills/letsagent/agents/worker-agent.md) | An assignment or supervision of other workers |
| [Temporary state writer](ewe-skills/skills/letsagent/agents/state-writer.md) | One delegated record update |
| `ewe-skills/skills/letsbegin/SKILL.md` | The coordinator skill |
| `ewe-skills/skills/letsbegin/Coordinator.md` | The order, the gates, and the check contract |
| `ewe-skills/skills/letsbegin/skills.md` | The skills map |
| `ewe-skills/skills/letsbegin/templates/README.md` | The workbench templates |

## Troubleshooting

### A skill is not listed

- Check the file name. It must be `SKILL.md`, exactly.
- Check the folder. Claude Code and Antigravity scan one level under `skills/`.
- Add a nested skill directory to the Claude `skills` list.
- Add a nested skill parent directory to `skills.json` and `.agents/skills.json` for Antigravity.
- From this repository root, run `claude plugin validate ./ewe-skills` and `agy plugin validate --strict ./ewe-skills`.

### A check fails

1. Read `check.md`.
2. Run the command yourself.
3. Fix the cause in the owning unit.
4. Rerun the check in a new fresh agent.

Do not waive the check and do not reuse the earlier agent.

### A research note is blocked

Add the approval metadata to the note:
`approved`, `approved-by`, `approval-quote`, `session-id`, and `content-sha256`.
Run the check with `--hash` to get the body hash.
The quote must be an owner message in the session transcript.

### The workbench is missing

Run the coordinator. It creates `.workbenches/<name>/` from the templates.

## Contributing

1. Report an issue on GitHub.
2. Suggest an improvement.
3. Open a pull request.
4. Share a learning that helps a later agent.

Repository: https://github.com/ewe-studios/ewe-skills

## License

This repository is released under the MIT License.

## Credits

Developed by [Ewe Studios](https://github.com/ewe-studios).

---

**Version**: 8.4.0
**Last Updated**: 2026-12-04
**Repository**: https://github.com/ewe-studios/ewe-skills
