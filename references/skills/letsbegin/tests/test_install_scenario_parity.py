"""Check installation and staged acceptance checks in temporary repositories."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_scenario_parity import CHECK, GHERKIN, PYTHON, RUST


INSTALL = Path(__file__).resolve().parents[1] / "templates/install_scenario_parity.py"


class InstallScenarioParityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.test")
        self.git("config", "user.name", "Test")
        self.workbench = self.root / ".workbenches/example"
        self.workbench.mkdir(parents=True)
        (self.workbench / "WORKBENCH.md").write_text("# Example\n")
        self.feature = self.workbench / "stories/01-owner/features/01-owner.md"
        self.feature.parent.mkdir(parents=True)
        self.plans = self.workbench / "stories/01-owner/plans"
        self.gate = self.root / ".workbenches/scenario_gate.py"
        self.hook = self.root / ".git/hooks/pre-commit"

    def command(self, *args):
        return subprocess.run(args, cwd=self.root, text=True, capture_output=True)

    def git(self, *args, expected=0):
        result = self.command("git", *args)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout.strip()

    def install(self, expected=0):
        result = self.command(sys.executable, "-B", str(INSTALL), str(self.root), "example")
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def write_feature(self, code=PYTHON):
        self.feature.write_text(GHERKIN + f"\n```python\n{code}\n```\n")

    def stage(self):
        self.git("add", ".")

    def check(self, *args, expected=0):
        result = self.command(sys.executable, "-B", str(self.gate), *args)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_install_resume_and_existing_hook(self):
        self.hook.write_text("#!/bin/sh\nprintf previous > hook-result\n")
        self.hook.chmod(0o755)
        self.install()
        self.install()
        self.assertTrue((self.root / ".github/workflows/letsbegin-acceptance.yml").is_file())
        self.assertTrue((self.workbench / "checks/.scenario-parity-enabled").is_file())
        self.assertTrue((self.workbench / "checks/03-scenario-parity/evidence.py").is_file())
        self.assertTrue((self.workbench / "checks/06-spec-lock/check.py").is_file())
        self.write_feature()
        self.stage()
        self.git("commit", "-m", "Add valid feature")
        self.assertEqual((self.root / "hook-result").read_text(), "previous")

    def test_rust_parser_install_and_upgrade(self):
        self.install()
        workflow = self.root / ".github/workflows/letsbegin-acceptance.yml"
        current = workflow.read_text()
        setup = (
            "      - uses: actions/setup-python@v5\n"
            "        with:\n"
            "          python-version: '3.12'\n"
            "      - run: python3 -m pip install tree-sitter==0.27.0 tree-sitter-rust==0.24.2\n"
        )
        self.assertIn(setup, current)
        self.assertLess(current.index(setup), current.index("python3 -B .workbenches/scenario_gate.py"))
        workflow.write_text(current.replace(setup, ""))
        self.install()
        self.assertEqual(workflow.read_text(), current)
        self.feature.write_text(GHERKIN + f"\n```rust\n{RUST}\n```\n")
        self.stage()
        self.check("--index")
        path = str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
        with patch.dict(os.environ, {"PATH": path}):
            self.git("commit", "-m", "Accept Rust with installed parser")

    def test_preserve_custom_workflow_before_checker_upgrade(self):
        workflow = self.root / ".github/workflows/letsbegin-acceptance.yml"
        workflow.parent.mkdir(parents=True)
        workflow.write_text("name: Custom workflow\n")
        self.install(expected=1)
        self.assertEqual(workflow.read_text(), "name: Custom workflow\n")
        self.assertFalse((self.workbench / "checks/03-scenario-parity").exists())

    def test_staged_failure_with_valid_working_copy(self):
        self.install()
        self.write_feature(PYTHON.replace("dsl.when_another_person_claims_ownership()", "pass"))
        self.stage()
        self.write_feature()
        self.check(expected=0)
        self.check("--index", expected=1)
        self.git("commit", "-m", "Reject invalid staged feature", expected=1)

    def test_staged_pass_with_unrelated_unstaged_change(self):
        self.install()
        self.write_feature()
        unrelated = self.root / "unrelated.txt"
        unrelated.write_text("staged")
        self.stage()
        unrelated.write_text("working")
        self.git("commit", "-m", "Accept staged feature")

    def planned_feature(self, name):
        feature = self.feature.parent / f"{name}.md"
        feature.write_text(GHERKIN)
        plan = self.plans / "technicals" / name / "core.md"
        plan.parent.mkdir(parents=True, exist_ok=True)
        plan.write_text(f"## Executable specification\n```python\n{PYTHON}\n```\n")
        return feature

    def optional_plans(self, name):
        model = self.plans / "data-models" / name
        database = self.plans / "db" / name
        model.parent.mkdir()
        database.parent.mkdir()
        model.write_text("# Models\n## Owner\n## Account\n")
        database.write_text("# Storage")
        return model, database

    def test_plan_supplies_all_test_evidence(self):
        self.install()
        feature = self.planned_feature("01-owner")
        plan = self.plans / "technicals/01-owner/core.md"
        plan.unlink()
        self.check(expected=1)
        desktop = plan.with_name("desktop.md")
        desktop.write_text(f"## Executable specification\n```python\n{PYTHON}\n```\n")
        self.check(expected=1)
        desktop.write_text("# Desktop notes\n")
        plan.write_text(GHERKIN)
        self.check(expected=1)
        (self.root / "test_owner.py").write_text(PYTHON)
        metadata = "## Executable specification\nacceptance-source: test_owner.py\n"
        mapping = "| Establish owner rejects second owner | `test_establish_owner_rejects_second_owner` |\n"
        plan.write_text("```rust\nexample\n```\n" + metadata + mapping + "## Risks\n| Name | `test` |\n")
        self.check()
        for platform in ("mobile.md", "web.md"):
            plan.with_name(platform).write_text(f"# {platform}\nPlatform tests.\n")
        self.check()
        plan.write_text(metadata + mapping.replace("Establish owner", "Different outcome"))
        self.check(expected=1)
        plan.write_text(metadata + mapping)
        feature.write_text(GHERKIN.replace("keeps the first owner", "allows another claim"))
        self.check(expected=1)
        for evidence in (metadata, "```sql\nSELECT 1;\n```\n", "```python\nprint(1)\n```\n"):
            with self.subTest(evidence=evidence):
                feature.write_text(GHERKIN + evidence)
                self.check(expected=1)
        feature.write_text(GHERKIN)
        for heading in ("", "## Executable specification\n## Executable specification\n"):
            with self.subTest(heading=heading):
                plan.write_text(heading + "acceptance-source: test_owner.py\n" + mapping)
                self.check(expected=1)

    def test_mixed_layout_checks_only_features(self):
        self.write_feature()
        first = self.planned_feature("02-first")
        second = self.planned_feature("03-second")
        self.optional_plans(first.name)
        (self.plans / "technicals/02-first/desktop.md").write_text("# Desktop plan")
        (self.plans / "technicals/02-first/mobile.md").write_text("# Mobile plan")
        (self.plans / "technicals/02-first/web.md").write_text("# Web plan")
        legacy = self.plans / "01-owner.md"
        legacy.write_text("# Legacy plan")
        flat_technical = self.plans / "technicals/01-owner.md"
        flat_technical.write_text("# Ignored flat plan")
        for root, count in ((first, 1), (second, 1), (first.parent, 3),
                            (first.parents[1], 3), (self.workbench, 3)):
            with self.subTest(root=root):
                result = self.command(sys.executable, "-B", CHECK, root)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"checked {count} feature files", result.stdout)
        for path in (first, self.feature):
            with self.subTest(invalid=path):
                original = path.read_text()
                path.write_text("# Missing scenarios")
                result = self.command(sys.executable, "-B", CHECK, self.workbench)
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(path), result.stdout)
                path.write_text(original)
        technical = self.plans / "technicals" / legacy.stem / "core.md"
        technical.parent.mkdir(parents=True)
        technical.write_text("# Missing section")
        result = self.command(sys.executable, "-B", CHECK, self.workbench)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Executable specification", result.stdout)
        technical.write_text(f"## Executable specification\n```python\n{PYTHON}\n```\n")
        result = self.command(sys.executable, "-B", CHECK, self.workbench)
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.feature), result.stdout)

    def test_staged_plan_uses_exact_name(self):
        self.install()
        self.planned_feature("01-owner")
        plan = self.plans / "technicals/01-owner/core.md"
        model, database = self.optional_plans("01-owner.md")
        wrong_dir = self.plans / "technicals/02-other/core.md"
        wrong_dir.parent.mkdir(parents=True)
        flat = self.plans / "technicals/01-owner.md"
        sibling = plan.with_name("desktop.md")
        for other in (model, database, self.plans / "01-owner.md", flat, sibling, wrong_dir):
            other.write_text(plan.read_text())
        plan.unlink()
        self.stage()
        plan.write_text(model.read_text())
        self.check()
        self.check("--index", expected=1)

    def test_lock_still_checks_staged_snapshot(self):
        self.install()
        self.write_feature()
        planned = self.planned_feature("02-owner")
        plan = self.plans / "technicals/02-owner/core.md"
        desktop = plan.with_name("desktop.md")
        desktop.write_text("# Desktop concerns\n")
        model, database = self.optional_plans("02-owner.md")
        test = self.root / "test_owner.py"
        test.write_text(PYTHON)
        self.stage()
        self.git("commit", "-m", "Freeze valid features")
        paths = (self.feature, planned, model, database, plan, desktop, test)
        entries = []
        for path in paths:
            relative = path.relative_to(self.root).as_posix()
            entries.append({
                "path": relative,
                "commit": self.git("rev-parse", "HEAD"),
                "blob": self.git("rev-parse", f"HEAD:{relative}"),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })
        record = {"version": 1, "specifications": entries}
        (self.workbench / "spec-lock.json").write_text(json.dumps(record))
        self.stage()
        self.check("--index")
        self.git("commit", "-m", "Store lock")
        for path in paths:
            with self.subTest(locked=path):
                original = path.read_text()
                path.write_text(original + "\n")
                self.stage()
                path.write_text(original)
                self.check("--index", expected=1)

    def test_existing_custom_check_is_preserved(self):
        self.install()
        custom = self.workbench / "checks/03-scenario-parity/check.py"
        custom.write_text("# Custom checker\n")
        self.install(expected=1)
        self.assertEqual(custom.read_text(), "# Custom checker\n")

    def test_existing_hook_failure_is_preserved(self):
        self.hook.write_text("#!/bin/sh\nexit 1\n")
        self.hook.chmod(0o755)
        self.install()
        self.write_feature()
        self.stage()
        self.git("commit", "-m", "Existing hook rejects commit", expected=1)

    def test_custom_hooks_path_is_preserved(self):
        self.git("config", "core.hooksPath", "project-hooks")
        directory = self.root / "project-hooks"
        directory.mkdir()
        original = directory / "pre-commit"
        original.write_text("#!/bin/sh\nprintf custom > hook-result\n")
        original.chmod(0o755)
        self.install()
        self.write_feature()
        self.stage()
        self.git("commit", "-m", "Use custom hooks")
        self.assertEqual((self.root / "hook-result").read_text(), "custom")

    def test_missing_installed_check_fails(self):
        self.install()
        self.write_feature()
        (self.workbench / "checks/03-scenario-parity/check.py").unlink()
        self.stage()
        self.check("--index", expected=1)

    def test_removing_marker_does_not_skip_installed_check(self):
        self.install()
        self.write_feature(PYTHON.replace("dsl.when_another_person_claims_ownership()", "pass"))
        (self.workbench / "checks/.scenario-parity-enabled").unlink()
        self.stage()
        self.check("--index", expected=1)

    def test_external_hooks_path_is_refused(self):
        temporary = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temporary.cleanup)
        outside = Path(temporary.name)
        self.git("config", "core.hooksPath", str(outside))
        self.install(expected=1)
        self.assertFalse((outside / "pre-commit").exists())

    def test_removing_all_feature_files_fails(self):
        self.install()
        self.write_feature()
        self.stage()
        self.git("commit", "-m", "Add feature")
        self.feature.unlink()
        self.stage()
        self.check("--index", expected=1)

    def test_removing_install_records_does_not_disable_check(self):
        self.install()
        self.write_feature()
        self.stage()
        self.git("commit", "-m", "Add installed feature")
        (self.workbench / "checks/.scenario-parity-enabled").unlink()
        (self.workbench / "checks/03-scenario-parity/installed-files.json").unlink()
        self.stage()
        self.check("--index", expected=1)

    def test_planned_symlink_destinations_are_refused_before_writes(self):
        temporary = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temporary.cleanup)
        external = Path(temporary.name)
        target = external / "sentinel"
        target.write_text("unchanged")
        destinations = (
            self.workbench / "checks",
            self.workbench / "checks/03-scenario-parity",
            self.workbench / "checks/03-scenario-parity/check.py",
            self.workbench / "checks/03-scenario-parity/installed-files.json",
            self.workbench / "checks/06-spec-lock",
            self.workbench / "checks/06-spec-lock/check.py",
            self.workbench / "spec-lock.json",
            self.workbench / "checks/.scenario-parity-enabled",
            self.gate,
            self.root / ".github/workflows",
            self.root / ".github/workflows/letsbegin-acceptance.yml",
            self.hook,
            self.hook.with_name("pre-commit.letsbegin-original"),
        )
        for destination in destinations:
            with self.subTest(destination=destination):
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.symlink_to(target)
                self.install(expected=1)
                self.assertEqual(target.read_text(), "unchanged")
                self.assertTrue(destination.is_symlink())
                self.assertFalse((self.workbench / "checks/03-scenario-parity/evidence.py").exists())
                destination.unlink()

    def test_dangling_symlink_is_refused(self):
        target = self.root / "missing"
        self.gate.symlink_to(target)
        self.install(expected=1)
        self.assertFalse(target.exists())

    def test_task_only_workbench(self):
        self.install()
        self.stage()
        self.check("--index")
        self.git("commit", "-m", "Create task workbench")


if __name__ == "__main__":
    unittest.main()
