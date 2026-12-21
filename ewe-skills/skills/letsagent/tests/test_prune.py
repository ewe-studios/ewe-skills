"""Check pruning of finished agent records in an open workbench."""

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
import pruning
import registry
import routing


class PruneTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=SKILL)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        self.root.mkdir()
        self.remote = self.root.parent / "remote"
        self.root = linked_checkout(self.root)
        self.prefix = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                       "-c", "commit.gpgsign=false"]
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
        self.state = {
            "workbench": "bench", "version": 1, "revision": 0, "status": "active",
            "main_agent": {"name": "main-agent", "session_id": "mine", "harness": "codex",
                           "branch": "example", "worktree_name": self.root.name,
                           "worktree": ".worktrees/example", "worktree_path": ".worktrees/example",
                           "worktree_owned": False, "record": "main-agent.md"},
            "agents": {},
        }
        self.pin()
        self.parser = argparse.ArgumentParser()
        pruning.add_commands(self.parser.add_subparsers())

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *self.prefix, *args], cwd=cwd or self.root, text=True).strip()

    def pin(self):
        self.record.write_text(json.dumps(self.state))
        routing.pin(self.root, self.state)

    def add_worker(self, name, *, status="completed", role="worker", parent="main-agent",
                   worktree=None, owned=False, branch=None, write=True):
        record = f"workers/{name}.md"
        agent = {
            "name": name, "record": record, "parent": parent, "role": role,
            "assignment": f"Check {name}", "status": status, "revision": 1,
            "resume_required": False, "pending": False, "history": [],
            "worktree": worktree, "worktree_path": worktree,
            "worktree_name": Path(worktree).name if worktree else "Unassigned",
            "branch": branch, "worktree_owned": owned, "agent_id": None, "resume_id": None,
        }
        self.state["agents"][name] = agent
        path = self.record.parent / record
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# {name}\n\nWorktree: {worktree or 'Unassigned'}\n\nWorkbench: bench\n")
        return agent, path

    def worker_tree(self, name="worker", *, push=True, dirty=False):
        tree = self.root.parent / name
        self.git("worktree", "add", "-q", "-b", name, str(tree))
        if push or dirty:
            self.git("commit", "--allow-empty", "-qm", "Worker change", cwd=tree)
        if push:
            self.git("push", "-q", "origin", f"{name}:refs/heads/{name}", cwd=tree)
        if dirty:
            (tree / "local.txt").write_text("Unpushed")
        return tree

    def artifact(self, name):
        folder = self.root / ".agentbench-local/bench/artifacts" / name
        folder.mkdir(parents=True)
        (folder / "proof.txt").write_text("Output")
        (folder.parent / ".owner").write_text("mine")
        return folder

    def run_command(self, *args, session="mine"):
        parsed = self.parser.parse_args(
            ["prune", "--workbench", "bench", "--session", session, *args])
        return parsed.handler(self.root, parsed)

    def test_preview_and_apply_remove_finished_agents(self):
        done, done_file = self.add_worker("done")
        active, active_file = self.add_worker("active", status="active")
        writer, writer_file = self.add_worker("scribe", role="state-writer")
        artifact = self.artifact("done")
        self.pin()
        preview = self.run_command()
        self.assertFalse(preview["applied"])
        self.assertEqual(preview["agents"], ["done", "scribe"])
        self.assertEqual(preview["records"], [".agentbench/bench/workers/done.md",
                                              ".agentbench/bench/workers/scribe.md"])
        self.assertEqual(preview["paths"], [str(artifact)])
        self.assertEqual(preview["revision"], 0)
        self.assertTrue(done_file.exists() and active_file.exists())
        self.assertTrue(artifact.exists())
        applied = self.run_command("--apply", "--idle")
        self.assertTrue(applied["applied"])
        self.assertEqual(applied["revision"], 1)
        self.assertEqual(applied["agents"], ["done", "scribe"])
        self.assertEqual(applied["records"], [".agentbench/bench/workers/done.md",
                                              ".agentbench/bench/workers/scribe.md"])
        self.assertFalse(done_file.exists())
        self.assertFalse(writer_file.exists())
        self.assertFalse(artifact.exists())
        self.assertTrue(active_file.exists())
        saved = json.loads(self.record.read_text())
        self.assertNotIn("done", saved["agents"])
        self.assertNotIn("scribe", saved["agents"])
        self.assertIn("active", saved["agents"])

    def test_unreviewed_report_keeps_worker_and_parent(self):
        done, done_file = self.add_worker("done")
        lead, lead_file = self.add_worker("lead")
        child, child_file = self.add_worker("child", parent="lead")
        self.state["coordination"] = {"events": [
            {"number": 1, "name": "child", "status": "completed",
             "record": ".agentbench/bench/workers/child.md", "outcome": "Pass", "revision": 2}]}
        self.pin()
        preview = self.run_command()
        self.assertEqual(preview["agents"], ["done"])
        reasons = {entry["name"]: entry["reason"] for entry in preview["blocked"]}
        self.assertIn("Review report event 1 first.", reasons["child"])
        self.assertIn("Prune or finish supervised agents first.", reasons["lead"])
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["agents"], ["done"])
        self.assertFalse(done_file.exists())
        self.assertTrue(lead_file.exists() and child_file.exists())
        saved = json.loads(self.record.read_text())
        self.assertEqual(set(saved["agents"]), {"lead", "child"})

    def test_completed_supervisor_and_children_go_together(self):
        lead, lead_file = self.add_worker("lead")
        first, first_file = self.add_worker("first", parent="lead")
        second, second_file = self.add_worker("second", parent="lead")
        self.pin()
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["agents"], ["first", "lead", "second"])
        self.assertFalse(lead_file.exists() or first_file.exists() or second_file.exists())
        self.assertEqual(json.loads(self.record.read_text())["agents"], {})

    def test_supervisor_with_active_child_stays(self):
        lead, lead_file = self.add_worker("lead")
        child, child_file = self.add_worker("child", parent="lead", status="active")
        self.pin()
        preview = self.run_command()
        self.assertEqual(preview["agents"], [])
        self.assertEqual(preview["blocked"], [
            {"name": "lead", "reason": "Prune or finish supervised agents first."}])
        self.run_command("--apply", "--idle")
        saved = json.loads(self.record.read_text())
        self.assertEqual(set(saved["agents"]), {"lead", "child"})
        self.assertTrue(lead_file.exists() and child_file.exists())

    def test_exclusive_worktree_removed_only_when_clean_and_pushed(self):
        tree = self.worker_tree("worker")
        self.add_worker("worker", worktree=".worktrees/worker", owned=True, branch="worker")
        self.pin()
        preview = self.run_command()
        self.assertEqual(preview["agents"], ["worker"])
        self.assertEqual(preview["paths"], [str(tree)])
        result = self.run_command("--apply", "--idle")
        self.assertTrue(result["applied"])
        self.assertFalse(tree.exists())
        self.assertEqual(result["paths"], [str(tree)])
        self.assertEqual(json.loads(self.record.read_text())["agents"], {})

    def test_dirty_or_unpushed_worktree_blocks_agent(self):
        tree = self.worker_tree("worker", push=False, dirty=False)
        self.add_worker("worker", worktree=".worktrees/worker", owned=True, branch="worker")
        self.pin()
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["agents"], [])
        self.assertEqual(len(result["blocked"]), 1)
        self.assertIn("worker", [entry.get("name") for entry in result["blocked"]])
        self.assertTrue(tree.exists())
        saved = json.loads(self.record.read_text())
        self.assertIn("worker", saved["agents"])
        self.assertTrue((self.record.parent / "workers/worker.md").exists())

    def test_dirty_worktree_blocks_agent(self):
        tree = self.worker_tree("worker", push=True, dirty=True)
        self.add_worker("worker", worktree=".worktrees/worker", owned=True, branch="worker")
        self.pin()
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["agents"], [])
        self.assertEqual(len(result["blocked"]), 1)
        self.assertIn("local files", result["blocked"][0]["reason"])
        self.assertTrue(tree.exists())
        self.assertIn("worker", json.loads(self.record.read_text())["agents"])

    def test_shared_worktree_remains_but_record_goes(self):
        tree = self.root.parent / "shared"
        self.git("worktree", "add", "-q", "-b", "shared", str(tree))
        self.add_worker("shared", worktree=".worktrees/shared", owned=False, branch="shared")
        self.add_worker("helper", status="active", worktree=".worktrees/shared",
                        owned=False, branch="shared")
        self.pin()
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["agents"], ["shared"])
        self.assertEqual(result["paths"], [])
        self.assertTrue(tree.exists())
        saved = json.loads(self.record.read_text())
        self.assertNotIn("shared", saved["agents"])
        self.assertIn("helper", saved["agents"])

    def test_unsafe_artifact_path_blocks_agent(self):
        folder = self.artifact("worker")
        (folder / ".git").mkdir()
        self.add_worker("worker")
        self.pin()
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["agents"], [])
        self.assertEqual(len(result["blocked"]), 1)
        self.assertIn("nested repositories", result["blocked"][0]["reason"])
        self.assertTrue(folder.exists())
        self.assertTrue((self.record.parent / "workers/worker.md").exists())

    def test_orphan_records_removed_and_referenced_ones_kept(self):
        orphan = self.record.parent / "workers/orphan.md"
        orphan.parent.mkdir(parents=True, exist_ok=True)
        orphan.write_text("# orphan\n")
        kept = self.record.parent / "workers/kept.md"
        kept.write_text("# kept\n")
        link = self.record.parent / "workers/link.md"
        link.symlink_to(orphan)
        self.state["coordination"] = {"events": [
            {"number": 1, "name": "kept", "status": "completed",
             "record": ".agentbench/bench/workers/kept.md", "outcome": "Pass", "revision": 2}]}
        self.pin()
        preview = self.run_command()
        self.assertEqual(preview["orphans"], [".agentbench/bench/workers/orphan.md"])
        paths = {entry.get("path"): entry["reason"] for entry in preview["blocked"]}
        self.assertIn("Review report event 1 first.", paths[".agentbench/bench/workers/kept.md"])
        self.assertIn("regular file", paths[".agentbench/bench/workers/link.md"])
        result = self.run_command("--apply", "--idle")
        self.assertEqual(result["orphans"], [".agentbench/bench/workers/orphan.md"])
        self.assertFalse(orphan.exists())
        self.assertTrue(kept.exists())
        self.assertTrue(link.is_symlink())
        self.assertEqual(json.loads(self.record.read_text())["revision"], 0)

    def test_refuses_closed_sessions_wrong_owner_and_missing_idle(self):
        self.add_worker("done")
        self.pin()
        with self.assertRaisesRegex(ValueError, "idle"):
            self.run_command("--apply")
        with self.assertRaisesRegex(ValueError, "main session"):
            self.run_command(session="other")
        self.state["status"] = "stopped"
        self.pin()
        with self.assertRaisesRegex(ValueError, "closed session"):
            self.run_command()
        self.state["status"] = "destroying"
        self.pin()
        with self.assertRaisesRegex(ValueError, "closing session"):
            self.run_command()

    def test_registry_revision_unchanged_for_preview(self):
        self.add_worker("done")
        self.pin()
        before = self.record.read_text()
        self.run_command()
        self.assertEqual(self.record.read_text(), before)
