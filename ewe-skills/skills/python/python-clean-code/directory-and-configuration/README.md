# Set up a Python project

Use [Python Directory and Configuration](SKILL.md) to organize a package, isolate dependencies or align development tools.
A virtual environment keeps one project's installed packages separate from other projects.

## What to provide

Give the project path, supported Python versions and current package manager.
Name the import that should work after installation.
Supply environment variable names and safe example values. Keep credentials private.

## Example request

> Set up the invoice reader as an importable package. Keep the existing Poetry setup. Show how to run its tests.

## What to expect

1. The agent checks the existing package layout, dependency records and tool settings.
2. It updates package discovery and the relevant sections of `pyproject.toml`.
3. It separates local settings from any example configuration that belongs in Git.
4. It checks the import and reports the test command and result.

The guide covers Poetry, uv and Python virtual environments. A project needs one consistent setup.
Use the [workspace guide](../monorepo/README.md) when several packages share a repository.
