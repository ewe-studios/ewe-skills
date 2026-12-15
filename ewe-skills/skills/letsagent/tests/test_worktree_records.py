"""Verify portable agent records in disposable linked Git checkouts."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1]
ENTRY = SKILL / "scripts/letsagent.py"


class WorktreeRecords(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="records ")
        self.addCleanup(fixture.cleanup)
        self.base = Path(fixture.name)
        self.primary = self.base / "primary"
        self.main = self.primary / ".worktrees/gallery"
        self.worker = self.primary / ".worktrees/browser-check"
        self.session = "owner"
        self.git(self.base, "init", "-q", "-b", "master", "primary")
        (self.primary / ".gitignore").write_text(".worktrees/\n")
        self.git(self.primary, "add", ".gitignore")
        self.git(self.primary, "commit", "-qm", "Prepare fixtures")
        for checkout, branch in ((self.main, "gallery"), (self.worker, "browser-check")):
            self.git(self.primary, "worktree", "add", "-qb", branch, str(checkout))
        self.bench = self.main / ".agentbench/demo"

    def git(self, root, *args):
        return subprocess.check_output(
            ["git", "-c", "user.email=fixture@example.com", "-c", "user.name=Fixture", *args],
            cwd=root, text=True, stderr=subprocess.STDOUT,
        ).strip()

    def run_tool(self, command, *args, cwd=None, fails=False):
        script = self.main / ".agentbench/tools/letsagent.py"
        options = ["--workbench", "demo", "--session", self.session]
        if command in ("begin", "overtake", "resume"):
            options.extend(["--harness", "codex"])
        result = subprocess.run(
            [sys.executable, "-B", script if script.exists() else ENTRY, command, *options, *args],
            cwd=cwd or self.main, env={**os.environ, "CODEX_THREAD_ID": self.session},
            capture_output=True, text=True,
        )
        if fails:
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def record(self, name, expected):
        relative = "main-agent.md" if name == "main-agent" else f"workers/{name}.md"
        text = (self.bench / relative).read_text()
        if expected != "Unassigned":
            expected = f".worktrees/{expected}"
        self.assertTrue(text.startswith(f"# {name}\n\nWorktree: {expected}\n\n"), text)
        self.assertEqual(text.count("Worktree: "), 1)
        return text

    def test_assignment_change_preserves_handover_and_rejects_stale_branch(self):
        nested = self.main / "nested"
        nested.mkdir()
        self.run_tool("begin", cwd=nested)
        self.record("main-agent", "gallery")
        self.run_tool("register", "--name", "browser")
        self.record("browser", "Unassigned")
        self.run_tool("register", "--name", "browser", "--agent-id", "worker")
        self.record("browser", "gallery")
        self.run_tool("checkpoint", "--name", "browser", "--note", "Owner selects WebKit.")
        for value in (".worktrees/browser-check", str(self.worker), "browser-check"):
            worker = self.run_tool("register", "--name", "browser", "--worktree", value)
            self.assertEqual(worker["worktree_name"], "browser-check")
            self.assertEqual(worker["branch"], "browser-check")
            self.assertEqual(worker["worktree_path"], ".worktrees/browser-check")
            self.assertEqual(worker["worktree_history"], [".worktrees/gallery"])
        self.run_tool("checkpoint", "--name", "browser", "--note", "Browser launches.", cwd=self.worker)
        text = self.record("browser", "browser-check")
        self.assertIn("Owner selects WebKit.", text)
        self.assertIn("Browser launches.", text)
        self.assertNotIn(str(self.base), (self.bench / "agents.json").read_text())
        self.assertFalse((self.worker / ".agentbench").exists())
        self.assertFalse(self.git(self.primary, "status", "--porcelain"))
        self.git(self.worker, "switch", "-qc", "unexpected")
        self.run_tool("register", "--name", "browser", fails=True)
        self.run_tool("checkpoint", "--name", "browser", "--note", "Wrong branch", cwd=self.worker, fails=True)
        self.assertEqual(self.record("browser", "browser-check"), text)

    def test_adoption_and_delegated_updates_use_verified_checkouts(self):
        lead = dict(name="lead", agent_id="one", assignment="Supervise.")
        child = dict(name="browser", agent_id="two", parent="lead", assignment="Test.",
                     worktree="browser-check", branch="browser-check")
        result = self.run_tool("overtake", "--note", "Adopt decisions.", "--worker", json.dumps(lead),
                               "--worker", json.dumps(child))
        self.assertEqual(result["main_agent"]["worktree_name"], "gallery")
        self.assertEqual(result["main_agent"]["worktree_path"], ".worktrees/gallery")
        self.record("main-agent", "gallery")
        self.record("lead", "gallery")
        self.record("browser", "browser-check")
        self.run_tool("register", "--name", "writer", "--role", "state-writer", "--parent", "lead",
                      "--worktree", "browser-check", "--agent-id", "three")
        self.run_tool("checkpoint", "--name", "lead", "--writer", "writer",
                      "--note", "Browser checks started.", cwd=self.worker)
        self.assertIn("Browser checks started.", self.record("lead", "gallery"))
        self.record("writer", "browser-check")

    def test_foreign_or_ambiguous_checkouts_fail_before_record_creation(self):
        foreign = self.main / "foreign"
        self.git(self.main, "init", "-q", "-b", "other", str(foreign))
        unrelated = dict(name="invalid", agent_id="id", assignment="Test", worktree=str(foreign))
        self.run_tool("overtake", "--note", "Reject foreign checkout.", "--worker",
                      json.dumps(unrelated), fails=True)
        unrelated.pop("worktree")
        unrelated["branch"] = "browser-check"
        self.run_tool("overtake", "--note", "Reject branch mismatch.", "--worker",
                      json.dumps(unrelated), fails=True)
        self.assertFalse((self.main / ".agentbench").exists())
        self.assertFalse((self.main / ".codex").exists())
        self.assertFalse((self.main / ".claude").exists())
        self.run_tool("begin")
        original = (self.bench / "agents.json").read_bytes()
        for value, flags in ((str(foreign), ()), ("../missing", ()),
                             ("browser-check", ("--branch", "wrong")),
                             (str(self.primary), ()), (".", ("--own-worktree",))):
            self.run_tool("register", "--name", "invalid", "--worktree", value, *flags, fails=True)
        duplicate = self.base / "other/browser-check"
        self.git(self.primary, "worktree", "add", "-qb", "other/check", str(duplicate))
        self.run_tool("register", "--name", "invalid", "--worktree", str(duplicate), fails=True)
        self.assertFalse((self.bench / "workers/invalid.md").exists())
        self.assertEqual((self.bench / "agents.json").read_bytes(), original)

    def test_upgrade_uses_verified_paths_and_preserves_unknown_assignments(self):
        self.run_tool("begin")
        for name in ("known", "unknown"):
            self.run_tool("register", "--name", name, "--worktree", "browser-check")
        registry = self.bench / "agents.json"
        data = json.loads(registry.read_text())
        for agent in [data["main_agent"], *data["agents"].values()]:
            agent.pop("worktree_path")
            agent.pop("worktree_name")
            agent.pop("worktree_history")
            target = self.bench / agent["record"]
            target.write_text(target.read_text().split("\n\n", 1)[0] + "\n\nWorkbench: demo\n\nOld note.\n")
        data["agents"]["known"]["worktree"] = "../browser-check"
        data["agents"]["unknown"]["worktree"] = ".worktrees/missing"
        data["agents"]["unknown"]["worktree_owned"] = True
        registry.write_text(json.dumps(data))
        report = self.run_tool("resume")
        old = report["agents"]["unknown"]
        self.assertEqual(old["unverified_worktree"], dict(worktree=".worktrees/missing",
                         branch="browser-check", worktree_owned=True))
        self.assertFalse(old["worktree_owned"])
        self.run_tool("register", "--name", "unknown", "--agent-id", "new", fails=True)
        for name, expected in (("main-agent", "gallery"), ("known", "browser-check"), ("unknown", "Unassigned")):
            self.assertIn("Old note.", self.record(name, expected))

    def test_fresh_clone_updates_main_and_retains_completed_worker_location(self):
        self.run_tool("begin")
        self.run_tool("register", "--name", "browser", "--agent-id", "worker", "--worktree", "browser-check")
        self.run_tool("checkpoint", "--name", "browser", "--status", "completed",
                      "--note", "Done.", "--evidence", "Browser passes.")
        self.run_tool("register", "--name", "active", "--agent-id", "old-worker")
        self.record("active", "gallery")
        self.git(self.main, "add", ".agentbench")
        self.git(self.main, "commit", "-qm", "Save records")
        self.git(self.primary, "worktree", "remove", str(self.worker))
        self.git(self.base, "clone", "-q", "--no-local", str(self.main), "recovered")
        clone = self.base / "recovered"
        self.main = clone / ".worktrees/restored"
        self.git(clone, "worktree", "add", "-qb", "restored", str(self.main))
        self.bench = self.main / ".agentbench/demo"
        self.session = "replacement"
        result = self.run_tool("resume", "--takeover")
        self.assertEqual(result["main_agent"]["worktree_history"], [".worktrees/gallery"])
        self.assertEqual(result["main_agent"]["worktree_name"], "restored")
        self.record("main-agent", "restored")
        worker = self.run_tool("register", "--name", "active", "--agent-id", "new-worker", "--worktree", ".")
        self.record("active", "restored")
        self.assertEqual(worker["worktree_history"], [".worktrees/gallery"])
        self.assertEqual(worker["branch"], "restored")
        self.assertIn("Browser passes.", self.record("browser", "browser-check"))
        self.assertEqual(result["agents"]["browser"]["status"], "completed")

    def test_mismatched_or_unmanaged_main_fails_before_installation(self):
        self.git(self.main, "switch", "-qc", "elsewhere")
        self.run_tool("begin", fails=True)
        self.assertFalse((self.main / ".agentbench").exists())
        self.git(self.primary, "switch", "-qc", "primary")
        self.run_tool("begin", cwd=self.primary, fails=True)
        self.assertFalse((self.primary / ".agentbench").exists())
