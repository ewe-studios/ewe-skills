#!/usr/bin/env python3
"""Install scenario parity checks for a selected workbench."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


TEMPLATES = Path(__file__).resolve().parent
LEGACY = {
    "check.py": "8c6439b95bcec7b69de15204c556ca9b6e69d3cd5c58ee4972a0b05d718e0154",
    "check.md": "91601fa7f9123aff4672ad0a7ca1ed207aaa13de413ebab7c8b2043a434394df",
}
HOOK = """#!/bin/sh
# letsbegin scenario parity hook
set -e
root=$(git rev-parse --show-toplevel)
previous="$(dirname "$0")/pre-commit.letsbegin-original"
if [ -x "$previous" ]; then
    "$previous" "$@"
fi
if [ -f "$root/.workbenches/scenario_gate.py" ]; then
    python3 -B "$root/.workbenches/scenario_gate.py" --index
fi
"""
# The last generated workflow before Rust checks used Tree-sitter.
PREVIOUS_WORKFLOW = "8bd8ce249ecc920f5cbab3a6781bdb71e1691151c170bc74e70f040e3f7427f5"
WORKFLOW = """name: Lets Begin acceptance checks
on:
  push:
  pull_request:
  workflow_dispatch:
permissions:
  contents: read
concurrency:
  group: letsbegin-acceptance-${{ github.ref }}
  cancel-in-progress: false
jobs:
  acceptance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python3 -m pip install tree-sitter==0.27.0 tree-sitter-rust==0.24.2
      - uses: actions/setup-node@v4
        with:
          node-version: '22'
      - run: npm install --prefix "$RUNNER_TEMP/letsbegin" typescript@^6
      - run: python3 -B .workbenches/scenario_gate.py
        env:
          NODE_PATH: ${{ runner.temp }}/letsbegin/node_modules
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refresh_checker(parity):
    manifest = parity / "installed-files.json"
    previous = json.loads(manifest.read_text()) if manifest.exists() else LEGACY
    sources = sorted(p for p in (TEMPLATES / "checks/scenario-parity").iterdir() if p.is_file())
    current = {source.name: digest(source) for source in sources}
    for source in sources:
        destination = parity / source.name
        if destination.exists() and digest(destination) not in (
            previous.get(source.name), current[source.name],
        ):
            raise ValueError(f"preserve custom check file: {destination}")
    parity.mkdir(parents=True, exist_ok=True)
    for source in sources:
        shutil.copy2(source, parity / source.name)
    manifest.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")


def install_file(path, content):
    if path.exists() and path.read_text(encoding="utf-8") != content:
        raise ValueError(f"preserve custom file {path}; integrate the scenario gate explicitly")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def reject_symlinks(anchor, destination):
    relative = destination.relative_to(anchor)
    current = anchor
    for part in relative.parts:
        if part == "..":
            raise ValueError(f"destination escapes repository: {destination}")
        current = current / part
        if current.is_symlink():
            raise ValueError(f"refuse symbolic link in installation path: {current}")


def hook_path(root):
    hook = Path(subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-path", "hooks/pre-commit"],
        cwd=root, text=True,
    ).strip())
    common_dir = Path(subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=root, text=True,
    ).strip())
    if hook.is_relative_to(root):
        anchor = root
    elif hook.parent == common_dir / "hooks":
        anchor = common_dir
    else:
        raise ValueError(f"hook directory is outside this repository: {hook.parent}")
    reject_symlinks(anchor, hook)
    reject_symlinks(anchor, hook.with_name("pre-commit.letsbegin-original"))
    return hook


def install_hook(hook):
    prior = hook.with_name("pre-commit.letsbegin-original")
    if hook.exists() and hook.read_text(encoding="utf-8") == HOOK:
        return
    if hook.exists():
        if prior.exists():
            raise ValueError(f"preserve both existing hooks: {hook} and {prior}")
        hook.rename(prior)
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(HOOK, encoding="utf-8")
    hook.chmod(0o755)


def install(root, name):
    if Path(name).name != name or name in ("", ".", ".."):
        raise ValueError("workbench must be a direct child of .workbenches")
    workbench = root / ".workbenches" / name
    reject_symlinks(root, workbench / "WORKBENCH.md")
    if not (workbench / "WORKBENCH.md").is_file():
        raise ValueError(f"missing workbench record: {workbench}")
    if workbench.resolve().parent != (root / ".workbenches").resolve():
        raise ValueError("workbench must be a direct child of .workbenches")
    hook = hook_path(root)
    checks = workbench / "checks"
    parity = checks / "03-scenario-parity"
    spec_lock = checks / "06-spec-lock"
    workflow = root / ".github/workflows/letsbegin-acceptance.yml"
    destinations = [
        parity / "installed-files.json",
        workbench / "spec-lock.json",
        root / ".workbenches/scenario_gate.py",
        workflow,
        checks / ".scenario-parity-enabled",
    ]
    for target, template in ((parity, "scenario-parity"), (spec_lock, "spec-lock")):
        destinations.extend(target / source.name for source in
                            (TEMPLATES / "checks" / template).iterdir() if source.is_file())
    for destination in destinations:
        reject_symlinks(root, destination)
    if workflow.exists():
        previous = workflow.read_text(encoding="utf-8")
        if previous != WORKFLOW and hashlib.sha256(previous.encode()).hexdigest() != PREVIOUS_WORKFLOW:
            raise ValueError(f"preserve custom file {workflow}; integrate the scenario gate explicitly")
    refresh_checker(parity)
    spec_lock.mkdir(parents=True, exist_ok=True)
    for source in (TEMPLATES / "checks/spec-lock").iterdir():
        if source.is_file() and not (spec_lock / source.name).exists():
            shutil.copy2(source, spec_lock / source.name)
    install_file(root / ".workbenches/scenario_gate.py", (TEMPLATES / "scenario_gate.py").read_text())
    workflow.parent.mkdir(parents=True, exist_ok=True)
    workflow.write_text(WORKFLOW, encoding="utf-8")
    install_hook(hook)
    install_file(checks / ".scenario-parity-enabled", "scenario-parity\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("workbench")
    args = parser.parse_args()
    root = args.repository.resolve()
    try:
        actual = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=root, text=True).strip()
        if Path(actual).resolve() != root:
            raise ValueError("repository must name the Git checkout root")
        install(root, args.workbench)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
