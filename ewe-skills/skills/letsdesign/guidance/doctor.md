# Doctor

`doctor` reports and repairs drift between the project's design artifacts and
what the runner reads: `PRODUCT.md`, `DESIGN.md` and its sidecar, the config,
the persisted surface briefs, and the design hook.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/doctor.md`.

## When to use

Use `doctor` for maintenance, not design. Do not redesign anything, do not open
files outside the ones the report names, and do not run any other command as a
side effect.

## What this owns, and what it does not

Three kinds of drift travel under "out of date". Keep them apart:

- **Tool version.** The installed skill is older than the published one. Not
  this command's job.
- **Schema drift.** An artifact was written by an older version: fields nothing
  reads, fields now expected, files in retired locations. Mechanical, and this
  command repairs most of it.
- **Truth drift.** The code moved on and the document no longer describes it.
  No file comparison settles this. `document` owns `DESIGN.md`, `init` owns
  `PRODUCT.md`, and this command hands them a specific gap rather than a vague
  suspicion.

## Step 1: Run the pass

```bash
"$LETS_DESIGN_RUNNER" doctor --json
```

Add `--target <path>` when the user named a workspace, file, or route in a
monorepo. Without it the report describes the repo root, and in a monorepo that
is often the wrong project.

The output carries `findings`. Each finding has `id`, `artifact`, `path`,
`severity`, `summary`, and `fix`. In a monorepo it also carries `workspaces`
with each app's product and design resolution.

An empty `findings` array is the good outcome. Say so in one line and stop.

## Step 2: Act by severity

The severity says what should happen, not how bad it is.

- **`auto`.** Carries no decision. Run the fix once and report what it moved in
  one line:

```bash
"$LETS_DESIGN_RUNNER" doctor --fix
```

Do not ask permission first, and do not ask about it afterward.

- **`mention`.** The user needs to know but not to decide anything now. State
  each one in a sentence with its offered fix.
- **`route`.** Needs a specific command. Name the command and the gap it would
  close. Run it only if the user asks in this turn. `init` and `document` are
  conversations, not repairs you perform unattended.

Report all three groups in one pass. Findings are not errors, and the command
does not fail on them.

## Step 3: Deprecated fields are binding

A finding that reports a deprecated field is not a style note. Treat that field
as absent for every decision from here on, whatever value it holds, and offer
to delete the section. Preserving it "just in case" is how a retired axis keeps
steering current output.

## Step 4: Do not overclaim on truth drift

`design-md-drift` counts commits to the visual source directories since
`DESIGN.md` was last edited. A commit count is not a contradiction. Report the
number, say what it measures, and if the user wants to know whether the
document is actually wrong, read `DESIGN.md` against the current tokens and
components and answer from that. Never assert that `DESIGN.md` is stale because
the number is large.

The same restraint applies to `workspace-context-inherited`. Inheritance is a
designed behavior. Whether one product record truthfully describes several apps
is a question for the user, not a defect to fix.

## Monorepo notes

- `workspace-platform-native-evidence` is the finding that matters most here. A
  workspace carrying native build files while inheriting a root record that
  resolves to web gets web guidance for its whole life and never loads
  `ios.md` or `android.md`. The repair is a child `PRODUCT.md` in that
  workspace, because one inherited record cannot hold two platforms.
- `config-project-roots-match-nothing` means every project-root glob missed, so
  the repo root is silently standing in as the active project. A renamed
  workspace directory is the usual cause. Report the patterns and ask which
  directories they should name.
- `config-invalid-build-path` and `config-build-path-unset` concern one key,
  `buildPath` in the config. It holds `comp` or `code` and sets whether new
  Persuade and Experience surfaces are built from a generated comp or straight
  in code. Operate and Read surfaces are code-led whatever it holds. Report the
  exact value. Offer to record a preference only when image generation exists
  and the user can choose.
- Use the `workspaces` table to show the user which apps carry their own
  context, which inherit, and which have none, before proposing any change.

## The boot check

The context verb reports the cheap subset of these findings at session start.
A user who wants the report only when they ask can silence the boot check in
the config. This command still works with the check disabled.

## The fixed checks

Two `doctor` findings carry a threshold. The rest are schema checks the report
names outright. The two fixed checks:

- **`design-md-drift`.** Count the commits to the visual source directories
  since `DESIGN.md` last changed. Charge at 25 or more.
- **`design-md-coverage`.** A full record needs the `colors`, `typography`,
  and `components` sections. A seed needs only `colors` and `typography`.

```rust
// crates/context/src/staleness_deep.rs:13
const VISUAL_SOURCE_DIRS: [&str; 7] = ["src", "app", "pages", "components", "site", "styles", "public"];
```

```rust
// crates/context/src/staleness_deep.rs:21-64
pub fn check_design_drift(design_path: Option<&str>, project_root: &str, threshold: usize) -> Vec<Finding> {
    let Some(design_path) = design_path else { return vec![] };
    if project_root.is_empty() {
        return vec![];
    }
    match git(&["rev-parse", "--is-inside-work-tree"], project_root) {
        Some(s) if !s.is_empty() => {}
        _ => return vec![],
    }
    let rel_design = to_relative(Some(design_path), project_root).unwrap();
    let last = match git(&["log", "-1", "--format=%H", "--", &rel_design], project_root) {
        Some(s) if !s.is_empty() => s,
        _ => return vec![],
    };
    let dirs: Vec<&str> = VISUAL_SOURCE_DIRS.iter().copied().filter(|d| exists(&jsp::join(&[project_root, d]))).collect();
    if dirs.is_empty() {
        return vec![];
    }
    let mut args: Vec<&str> = vec!["log", "--oneline"];
    let range = format!("{}..HEAD", last);
    args.push(&range);
    args.push("--");
    args.extend(dirs.iter());
    let Some(log) = git(&args, project_root) else { return vec![] };
    let commits = if log.is_empty() { 0 } else { log.split('\n').filter(|l| !l.is_empty()).count() };
    if commits < threshold {
        return vec![];
    }
    let when = git(&["log", "-1", "--format=%ad", "--date=short", "--", &rel_design], project_root).filter(|s| !s.is_empty());
    vec![finding(
        "design-md-drift",
        "DESIGN.md",
        Some(rel_design.clone()),
        "route",
        format!(
            "{} commits have touched {} since {} was last edited{}. This counts commits, not contradictions: it says the document is worth re-reading, not that it is wrong.",
            commits,
            dirs.join(", "),
            rel_design,
            when.map(|w| format!(" ({})", w)).unwrap_or_default()
        ),
        "Read DESIGN.md against the current tokens and components before trusting it as authority. If it has genuinely drifted, `document` regenerates it from the code.".to_string(),
    )]
}
```

```rust
// crates/context/src/staleness_deep.rs:95-114
    let required: Vec<&str> = if is_seed { vec!["colors", "typography"] } else { vec!["colors", "typography", "components"] };
    let missing: Vec<&str> = required
        .into_iter()
        .filter(|s| !model.has_section(s) && !has_coverage_value(model.frontmatter.as_ref().and_then(|f| f.get(*s))))
        .collect();
    if missing.is_empty() {
        return vec![];
    }
    vec![finding(
        "design-md-coverage",
        "DESIGN.md",
        design_path.map(|s| s.to_string()),
        "mention",
        format!(
            "{} has no {} section. Agents generating new screens get no normative guidance for those, and the live design panel renders generic approximations in their place.",
            design_path.filter(|p| !p.is_empty()).unwrap_or("DESIGN.md"),
            missing.join(", ")
        ),
        "Ask whether the section never applied or was never written. `document` fills it from the code if the project has the answer in its CSS.".to_string(),
    )]
```

### The fix pass

`doctor --fix` applies only the severity `auto` findings. The severity gate and
the product-schema stamp:

```rust
// crates/context/src/doctor.rs:137-141
    for entry in &report.findings {
        if entry.severity != "auto" {
            skipped.push((entry.id.clone(), "needs a decision from the user".to_string()));
            continue;
        }
```

```rust
// crates/context/src/doctor.rs:184-192
    if let (Some(pp), Some(product)) = (&report.abs_product_path, report.ctx.product.as_deref()) {
        if !product.is_empty()
            && read_product_schema_version(product).is_none()
            && !report.findings.iter().any(|f| f.id == "product-schema-legacy")
        {
            let _ = std::fs::write(pp, stamp_product_schema(product, PRODUCT_SCHEMA_VERSION));
            applied.push(format!("Stamped {} as product-schema {}.", rel(pp, &report.project_root), PRODUCT_SCHEMA_VERSION));
        }
    }
```

The migrations behind `--fix`:

- `design-sidecar-legacy-path`: move the sidecar from the legacy path to the
  canonical one. Skip when the canonical path already exists; never overwrite.
- `cursor-hook-pre-edit-gate`: rewrite the hook entry in the launcher file from
  `preToolUse` to `postToolUse`.
- `legacy-live-state`: never migrated. The user deletes it by hand once no live
  session runs.
- A legacy `PRODUCT.md` with no product-schema marker is stamped with the
  current product-schema version.

### Portable algorithm

1. When there is no `DESIGN.md`, there is no drift finding. When the project
   is not a git worktree, there is no drift finding.
2. `rel_design` is the `DESIGN.md` path relative to the project root. `last` is
   the hash of the last commit that touched it.
3. `dirs` are the visual source directories present among `src`, `app`,
   `pages`, `components`, `site`, `styles`, and `public`.
4. `commits` is the count of `git log --oneline <last>..HEAD -- <dirs>`.
5. When `commits` is under 25, no finding. When it is 25 or more, the finding
   is `design-md-drift`, severity `route`.
6. Coverage: parse `DESIGN.md`. The required sections are `colors`,
   `typography`, and `components`, except a seed, which needs only `colors` and
   `typography`. A section counts as present when the heading exists or the
   frontmatter has a non-empty value for it. Any missing section produces
   `design-md-coverage`, severity `mention`.
7. `--fix` acts only on severity `auto` findings. Everything else waits for a
   user decision.

## Invariants

- This is maintenance. Do not redesign anything.
- Do not open files outside the ones the report names.
- `init` and `document` are conversations, not repairs to run unattended.
- A commit count is not a contradiction.

## Evidence

The pass output is the evidence. When no runner implements the `doctor` verb,
reproduce the cheap checks by hand: read `PRODUCT.md`, `DESIGN.md` and its
sidecar, the config, and the surface briefs, and list the schema fields nothing
reads and the expected fields that are absent. The design-system checks in
`../tokens/validation.md` confirm whether a token drift is real.

## Report shape

Return:

1. The findings grouped by severity: `auto`, `mention`, `route`.
2. What `--fix` moved, in one line.
3. For `route` findings, the command and the gap it would close.
4. The monorepo workspaces table when it applies.
5. One line for the empty case.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/doctor.md`.
