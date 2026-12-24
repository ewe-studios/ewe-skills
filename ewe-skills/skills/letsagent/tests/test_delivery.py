"""Check publication and cleanup against a real local Git remote."""

import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import cleanup
import delivery
import routing


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=SKILL)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        self.root.mkdir()
        self.remote = self.root.parent / "remote"
        self.root = linked_checkout(self.root)
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("init", "--bare", self.remote)
        self.git("remote", "add", "origin", self.remote)
        self.work = self.root / ".workbenches/bench"
        self.work.mkdir(parents=True)
        (self.work / "GOAL.md").write_text("Goal")
        self.record = self.root / ".agentbench/bench/agents.json"
        self.record.parent.mkdir(parents=True)
        self.state = {"workbench": "bench", "version": 1, "revision": 0,
                      "main_agent": {"name": "main-agent", "session_id": "mine", "harness": "codex",
                                     "branch": "example", "worktree_name": self.root.name,
                                     "worktree": ".worktrees/example", "worktree_path": ".worktrees/example"},
                      "agents": {}, "status": "stopped"}
        self.record.write_text(json.dumps(self.state))
        routing.pin(self.root, self.state)
        self.parser = argparse.ArgumentParser()
        commands = self.parser.add_subparsers()
        delivery.add_commands(commands)
        cleanup.add_commands(commands)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def run_command(self, name, *args, session="mine"):
        parsed = self.parser.parse_args([name, "--workbench", "bench", "--session", session, *args])
        return parsed.handler(self.root, parsed)

    def publish(self, *paths):
        return self.run_command("commit", "-m", "Publish project records", *paths)

    def test_scoped_delivery_and_deletion(self):
        for name in ("selected file", "other"):
            (self.root / name).write_text(name)
        self.git("add", "other")
        self.publish("selected file")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "other")
        files = self.git("--git-dir", self.remote, "ls-tree", "-r", "--name-only", "example")
        self.assertEqual(files.splitlines(), [".agentbench/bench/agents.json",
                                              ".workbenches/bench/GOAL.md", "selected file"])
        (self.work / "GOAL.md").unlink()
        (self.record.parent / "main-agent.md").write_text("Next")
        self.publish()
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "other")
        self.assertEqual(self.git("diff", "--name-only", "HEAD~1", "HEAD").splitlines(),
                         [".agentbench/bench/main-agent.md", ".workbenches/bench/GOAL.md"])

    def test_refuse_worker_and_nested_checkout(self):
        with self.assertRaises(ValueError):
            self.run_command("commit", "-m", "Test", session="worker")
        for folder in (".worktrees/temp", "nested", ".agentbench/bench/checkout"):
            self.git("init", folder)
            (self.root / folder / "file").write_text("Local")
            with self.assertRaises(ValueError):
                self.publish(folder + "/file")
        self.assertFalse(self.git("ls-files"))

    def test_preserve_staged_worktree(self):
        self.publish()
        self.git("update-index", "--add", "--cacheinfo", "160000", self.git("rev-parse", "HEAD"), "elsewhere")
        before = self.git("ls-files", "--stage")
        (self.work / "GOAL.md").write_text("New")
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(before, self.git("ls-files", "--stage"))

    def private_folder(self):
        path = self.root / ".agentbench-local/bench/cache"
        path.mkdir(parents=True)
        (path / ".owner").write_text("mine")
        return path

    def test_refuse_failed_push_then_retry(self):
        folder = self.private_folder()
        self.git("remote", "set-url", "origin", self.root.parent / "missing")
        with self.assertRaises(ValueError):
            self.publish()
        with self.assertRaises(ValueError):
            self.run_command("cleanup", "--apply", "--idle")
        self.assertTrue(folder.exists())
        self.git("remote", "set-url", "origin", self.remote)
        self.publish()
        self.run_command("verify-remote")

    def test_cleanup_requires_ownership_remote_and_idle(self):
        folder = self.private_folder()
        self.publish()
        self.run_command("cleanup")
        self.assertTrue(folder.exists())
        with self.assertRaises(ValueError):
            self.run_command("cleanup", "--apply")
        (folder / ".owner").write_text("another")
        with self.assertRaises(ValueError):
            self.run_command("cleanup", "--apply", "--idle")
        (folder / ".owner").write_text("mine")
        self.run_command("cleanup", "--apply", "--idle")
        self.assertFalse(folder.exists())
        self.assertTrue(self.record.is_file())

    def test_ignored_records_block_publication_and_cleanup(self):
        (self.root / ".gitignore").write_text(".agentbench/\n")
        with self.assertRaisesRegex(ValueError, "ignored records"):
            self.publish()
        (self.root / ".gitignore").write_text(".workbenches/bench/local.md\n")
        self.publish()
        folder = self.private_folder()
        (self.work / "local.md").write_text("Missing change")
        with self.assertRaisesRegex(ValueError, "ignored records"):
            self.run_command("cleanup", "--apply", "--idle")
        self.assertTrue(folder.exists())

    def test_shared_worktree_remains(self):
        tree = self.root.parent / "worker"
        self.git("worktree", "add", "-q", "-b", "worker", tree)
        agent = {"worktree": ".worktrees/worker", "worktree_path": ".worktrees/worker",
                 "worktree_name": "worker", "branch": "worker", "worktree_owned": True, "status": "completed"}
        self.state["agents"]["worker"] = agent
        self.record.write_text(json.dumps(self.state))
        other = self.record.parents[1] / "second/agents.json"
        other.parent.mkdir()
        other.write_text(json.dumps({**self.state, "workbench": "second", "status": "active"}))
        self.publish()
        with self.assertRaisesRegex(ValueError, "another workbench"):
            self.run_command("cleanup", "--apply", "--idle")
        self.assertTrue(tree.exists())

    def test_unresponsive_worker_prevents_cleanup(self):
        self.state["agents"]["busy"] = {"status": "active"}
        self.record.write_text(json.dumps(self.state))
        folder = self.private_folder()
        self.publish()
        with self.assertRaisesRegex(ValueError, "handovers"):
            self.run_command("cleanup", "--apply", "--idle")
        self.assertTrue(folder.exists())

    def test_cleanup_keeps_verification_artifacts(self):
        folder = self.root / ".agentbench-local/bench/artifacts"
        kept = folder / "verify"
        kept.mkdir(parents=True)
        (kept / "proof.txt").write_text("Verification output")
        other = folder / "worker"
        other.mkdir()
        (other / "proof.txt").write_text("Other output")
        (folder / ".owner").write_text("mine")
        cache = self.private_folder()
        self.state["agents"]["verify"] = {"name": "verify", "status": "completed",
                                          "story": "01-story", "role": "worker"}
        self.state["agents"]["worker"] = {"name": "worker", "status": "completed", "role": "worker"}
        self.record.write_text(json.dumps(self.state))
        self.publish()
        result = self.run_command("cleanup", "--keep-verification")
        self.assertFalse(result["applied"])
        self.assertEqual(result["kept"], [str(kept)])
        self.assertTrue(kept.exists() and other.exists() and cache.exists())
        applied = self.run_command("cleanup", "--apply", "--idle", "--keep-verification")
        self.assertTrue(applied["applied"])
        self.assertTrue(kept.is_dir() and (kept / "proof.txt").is_file())
        self.assertTrue((folder / ".owner").is_file())
        self.assertFalse(other.exists())
        self.assertFalse(cache.exists())
        self.assertEqual(applied["kept"], [str(kept)])
