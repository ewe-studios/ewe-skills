# Choose a Rust skill

Use [Rust Clean Code](SKILL.md) when you need to decide which guidance applies to a Rust change.
A crate is a Rust library or executable. Cargo manages packages and their dependencies.

## What to provide

Name the crate, supported platforms, required features and expected behavior.
Include an example failure or a small change you want to verify.

| Your task | Start here |
| --- | --- |
| Set up a package, compiler or shared build storage | [Directory and configuration](directory-and-configuration/README.md) |
| Design a public function or handle errors | [Implementation](implementation/README.md) |
| Test a public behavior or failure | [Testing](testing/README.md) |
| Coordinate asynchronous tasks in Tokio | [Tokio](tokio/README.md) |
| Reproduce a network failure | [Deterministic simulation](tokio/dst/README.md) |
| Consume or extend a Valtron stream | [Valtron](valtron/README.md) |
| Build or optimize a pure GPUI desktop interface | [GPUI](gpui/README.md) |
| Build a cross-platform Ewe UI component or theme | [Ewe UI](ewe-ui/README.md) |
| Apply `ewe_platform` workspace, test, and CI rules | [Ewe Platform](ewe-platform/README.md) |

## Example request

> Review the changes to the archive reader. Identify the checks for the native and browser targets before we publish the commit.

## What to expect

The agent selects the relevant guides and identifies the affected packages, targets and features.
For delivery, it checks formatting, compilation and focused tests against the candidate commit.
Ask for the commit identifier, exact checks and results per target.

A compilation check leaves behavior untested. The report should list any platform where the tests could not run.
