"""Check verification scope, story close and completion metadata."""

import argparse
from datetime import datetime, timezone
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import registry
import routing
import verification


class VerificationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=SKILL)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        self.root.mkdir()
        self.remote = self.root.parent / "remote"
        self.root = linked_checkout(self.root, "bench")
        self.prefix = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                       "-c", "commit.gpgsign=false"]
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("init", "--bare", self.remote)
        self.git("remote", "add", "origin", self.remote)
        self.work = self.root / ".workbenches/bench"
        self.work.mkdir(parents=True)
        (self.work / "WORKBENCH.md").write_text("# bench\n")
        (self.work / "GOAL.md").write_text("Goal\n")
        (self.work / "stories").mkdir()
        self.record = self.root / ".agentbench/bench/agents.json"
        self.record.parent.mkdir(parents=True)
        self.state = {
            "workbench": "bench", "version": 1, "revision": 0, "status": "active",
            "main_agent": {"name": "main-agent", "role": "main-agent", "status": "active",
                           "session_id": "mine", "harness": "codex",
                           "branch": "bench", "worktree_name": self.root.name,
                           "worktree": ".worktrees/bench", "worktree_path": ".worktrees/bench",
                           "worktree_owned": False, "record": "main-agent.md",
                           "pending": False, "revision": 0, "history": [],
                           "parent": None, "assignment": "Coordinate bench."},
            "agents": {},
        }
        self.pin()
        self.parser = argparse.ArgumentParser()
        verification.add_commands(self.parser.add_subparsers(), session="mine")

    def git(self, *args, cwd=None):
        return subprocess.check_output(
            ["git", *self.prefix, *args], cwd=cwd or self.root, text=True,
        ).strip()

    def pin(self):
        self.record.write_text(json.dumps(self.state))
        routing.pin(self.root, self.state)

    def add_story(self, story, *, completed=False, front=None, features=("01-feature.md",),
                  plans=(), research=(), checks=()):
        directory = self.work / "stories" / story
        directory.mkdir(parents=True)
        lines = front
        if lines is None and completed:
            lines = ["status: completed\n", "completed: 2026-12-20\n"]
        header = "---\n" + "".join(lines) + "---\n\n" if lines else ""
        (directory / "STORY.md").write_text(header + f"# {story}\n\nStory body.\n")
        for group, names in (("features", features), ("plans", plans), ("research", research)):
            for name in names:
                target = directory / group / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(name + "\n")
        for name in checks:
            target = directory / "checks" / name / "check.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# " + name + "\n")
        return directory

    def add_workbench_check(self, name, *, document=True):
        folder = self.work / "checks" / name
        folder.mkdir(parents=True, exist_ok=True)
        if document:
            (folder / "check.md").write_text("# " + name + "\n")

    def add_agent(self, name, *, story=None, status="completed", parent="main-agent",
                  role="worker", worktree=None, owned=False, branch=None, write=True):
        record = f"workers/{name}.md"
        agent = {
            "name": name, "record": record, "parent": parent, "role": role,
            "assignment": f"Check {name}", "status": status, "revision": 1,
            "resume_required": False, "pending": False, "history": [],
            "worktree": worktree, "worktree_path": worktree,
            "worktree_name": Path(worktree).name if worktree else "Unassigned",
            "branch": branch, "worktree_owned": owned, "agent_id": None, "resume_id": None,
        }
        if story is not None:
            agent["story"] = story
        self.state["agents"][name] = agent
        path = self.record.parent / record
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            story_line = f"Story: {story}\n" if story else ""
            path.write_text(
                f"# {name}\n\nWorktree: {worktree or 'Unassigned'}\n\n"
                f"Workbench: bench\n{story_line}\n## Assignment\n\nCheck {name}\n"
            )
        return agent, path

    def worker_tree(self, name, *, push=True, dirty=False):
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
        (folder / "proof.txt").write_text("Output\n")
        (folder.parent / ".owner").write_text("mine")
        return folder

    def run_verify(self, *args, session="mine", workbench="bench", root=None):
        command = ["verify"]
        if workbench is not None:
            command.extend(["--workbench", workbench])
        command.extend(["--session", session, *args])
        parsed = self.parser.parse_args(command)
        return parsed.handler(root or self.root, parsed)

    def run_story_verify(self, story, *args, session="mine", root=None):
        parsed = self.parser.parse_args(
            ["story", "verify", "--workbench", "bench", "--story", story,
             "--session", session, *args])
        return parsed.handler(root or self.root, parsed)

    def run_story_close(self, story, *args, session="mine", root=None):
        command = ["story", "close", "--workbench", "bench"]
        if story is not None:
            command.extend(["--story", story])
        command.extend(["--session", session, *args])
        parsed = self.parser.parse_args(command)
        return parsed.handler(root or self.root, parsed)

    def test_verify_current_workbench_asks_for_story(self):
        self.add_workbench_check("01-stack")
        self.add_story("01-one", plans=("technicals/01-feature/core.md",),
                       research=("01-research.md",), checks=("01-check",))
        self.pin()
        result = self.run_verify(workbench=None)
        self.assertEqual(result["workbench"], "bench")
        self.assertEqual(result["workbench_path"], ".workbenches/bench")
        self.assertEqual(result["agentbench"], ".agentbench/bench")
        self.assertEqual(result["action"], "choose-story")
        self.assertEqual(result["selected"], [])
        self.assertEqual([entry["id"] for entry in result["stories"]], ["01-one"])
        self.assertEqual(result["stories"][0]["status"], "incomplete")
        self.assertEqual(result["checks"],
                         [".workbenches/bench/checks/01-stack/check.md"])
        self.assertEqual(result["missing"], [])
        self.assertFalse(result["workbench_complete"])
        one = self.run_story_verify("01-one")
        self.assertEqual(one["selected"], ["01-one"])
        self.assertEqual(one["action"], "verify")
        self.assertEqual(one["checks"], [
            ".workbenches/bench/checks/01-stack/check.md",
            ".workbenches/bench/stories/01-one/checks/01-check/check.md",
        ])
        self.assertIn(".workbenches/bench/stories/01-one/STORY.md", one["records"])
        self.assertIn(".workbenches/bench/stories/01-one/features/01-feature.md",
                      one["records"])
        self.assertIn(".workbenches/bench/stories/01-one/plans/technicals/01-feature/core.md",
                      one["records"])
        self.assertIn(".workbenches/bench/stories/01-one/research/01-research.md",
                      one["records"])

    def test_verify_named_workbench_and_target_checkout(self):
        self.add_story("01-one")
        self.pin()
        named = self.run_verify()
        self.assertEqual(named["action"], "choose-story")
        other = self.root.parent / "other"
        self.git("worktree", "add", "-q", "-b", "other", str(other))
        with self.assertRaisesRegex(ValueError, r"\.worktrees/bench"):
            self.run_verify(root=other)
        self.assertEqual(self.record.read_text(), json.dumps(self.state))

    def test_verify_scope_gaps_and_all_selection(self):
        self.add_story("01-done", completed=True)
        self.add_story("02-open", checks=("01-check",))
        empty_check = self.work / "stories/02-open/checks/02-empty"
        empty_check.mkdir(parents=True)
        self.add_story("03-nofeatures", features=())
        self.add_workbench_check("01-stack")
        self.add_workbench_check("02-bad", document=False)
        (self.work / "GOAL.md").unlink()
        self.pin()
        result = self.run_verify("--all")
        self.assertEqual(result["action"], "verify")
        self.assertEqual(result["selected"], ["02-open", "03-nofeatures"])
        self.assertEqual(result["stories"][0], {
            "id": "01-done", "path": ".workbenches/bench/stories/01-done",
            "status": "completed"})
        self.assertFalse(result["workbench_complete"])
        self.assertIn(".workbenches/bench/GOAL.md", result["missing"])
        self.assertIn(".workbenches/bench/stories/02-open/checks/02-empty/check.md",
                      result["missing"])
        self.assertIn(".workbenches/bench/checks/02-bad/check.md", result["missing"])
        self.assertIn(".workbenches/bench/stories/03-nofeatures/features", result["missing"])
        self.assertEqual(result["checks"], [
            ".workbenches/bench/checks/01-stack/check.md",
            ".workbenches/bench/stories/02-open/checks/01-check/check.md",
        ])
        one = self.run_story_verify("01-done")
        self.assertEqual(one["selected"], ["01-done"])
        self.assertEqual(one["action"], "verify")
        with self.assertRaisesRegex(ValueError, "Unknown story"):
            self.run_verify("--story", "missing")
        (self.work / "stories/03-nofeatures/STORY.md").unlink()
        with self.assertRaisesRegex(ValueError, "no STORY.md"):
            self.run_verify("--story", "03-nofeatures")

    def test_verify_all_reports_complete_workbench(self):
        self.add_story("01-one", completed=True)
        self.add_story("02-two", completed=True)
        self.pin()
        result = self.run_verify("--all")
        self.assertEqual(result["action"], "workbench-complete")
        self.assertEqual(result["selected"], [])
        self.assertTrue(result["workbench_complete"])

    def test_verify_requires_main_session_and_open_registry(self):
        self.add_story("01-one")
        self.pin()
        with self.assertRaisesRegex(ValueError, "main session"):
            self.run_verify(session="other")
        self.state["status"] = "stopped"
        self.pin()
        with self.assertRaisesRegex(ValueError, "Resume the workbench"):
            self.run_verify()
        self.state["status"] = "destroying"
        self.pin()
        with self.assertRaisesRegex(ValueError, "closing session"):
            self.run_verify()

    def test_story_close_preview_and_completion_metadata(self):
        directory = self.add_story("01-one", front=["title: Keep\n", "status: draft\n",
                                                    "owner: someone\n"])
        story = directory / "STORY.md"
        original_body = "\n# 01-one\n\nStory body.\n"
        self.assertEqual(story.read_text(), "---\ntitle: Keep\nstatus: draft\n" +
                         "owner: someone\n---\n" + original_body)
        self.add_story("02-two")
        artifact = self.artifact("verify")
        agent, record = self.add_agent("verify", story="01-one")
        self.pin()
        preview = self.run_story_close("01-one")
        self.assertFalse(preview["applied"])
        self.assertFalse(preview["closed"])
        self.assertEqual(preview["story_status"], "incomplete")
        self.assertEqual(preview["agents"], ["verify"])
        self.assertEqual(preview["records"], [".agentbench/bench/workers/verify.md"])
        self.assertEqual(preview["paths"], [str(artifact)])
        self.assertTrue(story.read_text().startswith("---\ntitle: Keep\nstatus: draft\n"))
        self.assertTrue(record.exists() and artifact.exists())
        closed = self.run_story_close("01-one", "--verified")
        self.assertTrue(closed["applied"])
        self.assertTrue(closed["closed"])
        self.assertEqual(closed["story_status"], "completed")
        self.assertEqual(closed["agents"], ["verify"])
        self.assertEqual(closed["revision"], 1)
        self.assertFalse(record.exists())
        self.assertFalse(artifact.exists())
        saved = json.loads(self.record.read_text())
        self.assertNotIn("verify", saved["agents"])
        text = story.read_text()
        self.assertTrue(text.startswith("---\n"))
        values = verification.front_matter(text)
        self.assertEqual(values["title"], "Keep")
        self.assertEqual(values["owner"], "someone")
        self.assertEqual(values["status"], "completed")
        self.assertEqual(values["completed"],
                         datetime.now(timezone.utc).date().isoformat())
        self.assertTrue(text.endswith(original_body))
        self.assertFalse(closed["workbench_complete"])
        self.assertEqual(closed["remaining_stories"], ["02-two"])
        self.assertNotIn("letsagent close", closed["next"])

    def test_story_close_last_story_asks_for_close(self):
        directory = self.add_story("01-one")
        self.add_agent("verify", story="01-one")
        self.pin()
        closed = self.run_story_close("01-one", "--verified")
        self.assertTrue(closed["workbench_complete"])
        self.assertEqual(closed["remaining_stories"], [])
        self.assertIn("letsagent close", closed["next"])
        text = (directory / "STORY.md").read_text()
        self.assertTrue(text.startswith("---\nstatus: completed\ncompleted: "))
        self.assertIn("\n---\n\n# 01-one\n\nStory body.\n", text)
        saved = json.loads(self.record.read_text())
        self.assertEqual(saved["revision"], 1)

    def test_story_close_removes_worktree_artifacts_and_records(self):
        self.add_story("01-one")
        tree = self.worker_tree("verify")
        artifact = self.artifact("verify")
        self.add_agent("verify", story="01-one", worktree=".worktrees/verify",
                       owned=True, branch="verify")
        self.add_agent("other", story="02-other")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertTrue(result["closed"])
        self.assertFalse(tree.exists())
        self.assertFalse(artifact.exists())
        self.assertEqual(result["paths"], sorted([str(tree), str(artifact)]))
        saved = json.loads(self.record.read_text())
        self.assertNotIn("verify", saved["agents"])
        self.assertIn("other", saved["agents"])
        self.assertTrue((self.record.parent / "workers/other.md").exists())

    def test_story_close_blocks_active_and_unreviewed_agents(self):
        self.add_story("01-one")
        self.add_agent("active", story="01-one", status="active")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertFalse(result["applied"])
        self.assertFalse(result["closed"])
        self.assertEqual(result["blocked"][0]["name"], "active")
        self.assertIn("Finish this verification agent", result["blocked"][0]["reason"])
        self.assertIn("active", json.loads(self.record.read_text())["agents"])
        self.assertFalse(verification.story_complete(self.work / "stories/01-one/STORY.md"))
        self.state["agents"].pop("active")
        done, _ = self.add_agent("done", story="01-one")
        self.state["coordination"] = {"events": [
            {"number": 1, "name": "done", "status": "completed",
             "record": ".agentbench/bench/workers/done.md", "outcome": "Pass", "revision": 2}]}
        self.pin()
        blocked = self.run_story_close("01-one", "--verified")
        self.assertFalse(blocked["closed"])
        self.assertIn("Review report event 1 first.", blocked["blocked"][0]["reason"])
        self.assertIn("done", json.loads(self.record.read_text())["agents"])
        self.assertFalse(verification.story_complete(self.work / "stories/01-one/STORY.md"))

    def test_story_close_blocks_supervised_agents(self):
        self.add_story("01-one")
        self.add_agent("lead", story="01-one")
        self.add_agent("child", parent="lead", status="active")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertFalse(result["closed"])
        self.assertIn("Finish supervised agents first.", result["blocked"][0]["reason"])
        self.assertIn("lead", json.loads(self.record.read_text())["agents"])

    def test_story_close_blocks_dirty_and_unpushed_worktrees(self):
        self.add_story("01-one")
        dirty = self.worker_tree("dirty", push=True, dirty=True)
        self.add_agent("dirty", story="01-one", worktree=".worktrees/dirty",
                       owned=True, branch="dirty")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertFalse(result["closed"])
        self.assertIn("local files", result["blocked"][0]["reason"])
        self.assertTrue(dirty.exists())
        self.assertIn("dirty", json.loads(self.record.read_text())["agents"])
        self.state["agents"].pop("dirty")
        unpushed = self.worker_tree("unpushed", push=False)
        self.add_agent("unpushed", story="01-one", worktree=".worktrees/unpushed",
                       owned=True, branch="unpushed")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertFalse(result["closed"])
        self.assertIn("origin/unpushed", result["blocked"][0]["reason"])
        self.assertTrue(unpushed.exists())
        self.assertFalse(verification.story_complete(self.work / "stories/01-one/STORY.md"))

    def test_story_close_blocks_shared_and_unsafe_resources(self):
        self.add_story("01-one")
        tree = self.root.parent / "shared"
        self.git("worktree", "add", "-q", "-b", "shared", str(tree))
        self.add_agent("verify", story="01-one", worktree=".worktrees/shared",
                       owned=True, branch="shared")
        self.add_agent("helper", status="active", worktree=".worktrees/shared",
                       owned=False, branch="shared")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertFalse(result["closed"])
        self.assertIn("another agent", result["blocked"][0]["reason"])
        self.assertTrue(tree.exists())
        self.state["agents"].pop("verify")
        self.state["agents"].pop("helper")
        artifact = self.artifact("verify")
        (artifact / ".git").mkdir()
        self.add_agent("verify", story="01-one")
        self.pin()
        result = self.run_story_close("01-one", "--verified")
        self.assertFalse(result["closed"])
        self.assertIn("nested repositories", result["blocked"][0]["reason"])
        self.assertTrue(artifact.exists())
        self.assertIn("verify", json.loads(self.record.read_text())["agents"])

    def test_story_close_requires_owner_checkout_active_story(self):
        self.add_story("01-one")
        self.pin()
        with self.assertRaisesRegex(ValueError, "main session"):
            self.run_story_close("01-one", session="other")
        self.state["status"] = "stopping"
        self.pin()
        with self.assertRaisesRegex(ValueError, "Resume the active workbench"):
            self.run_story_close("01-one", "--verified")
        self.state["status"] = "stopped"
        self.pin()
        with self.assertRaisesRegex(ValueError, "Resume the workbench"):
            self.run_story_close("01-one", "--verified")
        self.state["status"] = "active"
        self.pin()
        with self.assertRaisesRegex(ValueError, "Unknown story"):
            self.run_story_close("missing", "--verified")
        folder = self.work / "stories/02-bare"
        folder.mkdir()
        with self.assertRaisesRegex(ValueError, "no STORY.md"):
            self.run_story_close("02-bare", "--verified")
        other = self.root.parent / "other"
        self.git("worktree", "add", "-q", "-b", "other", str(other))
        with self.assertRaisesRegex(ValueError, r"\.worktrees/bench"):
            self.run_story_close("01-one", "--verified", root=other)

    def test_register_story_flag_and_record(self):
        self.add_story("01-one")
        self.pin()
        tool = SKILL / "scripts/letsagent.py"
        first = subprocess.run(
            [sys.executable, "-B", str(tool), "register", "--workbench", "bench",
             "--session", "mine", "--name", "verify", "--assignment", "Run the check",
             "--story", "01-one"],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        state = json.loads(self.record.read_text())
        self.assertEqual(state["agents"]["verify"]["story"], "01-one")
        record = (self.record.parent / "workers/verify.md").read_text()
        self.assertIn("\nWorkbench: bench\nStory: 01-one\n", record)
        bound = subprocess.run(
            [sys.executable, "-B", str(tool), "register", "--workbench", "bench",
             "--session", "mine", "--name", "verify", "--agent-id", "native",
             "--assignment", "Run the check"],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(bound.returncode, 0, bound.stderr)
        state = json.loads(self.record.read_text())
        self.assertEqual(state["agents"]["verify"]["story"], "01-one")
        record = (self.record.parent / "workers/verify.md").read_text()
        self.assertEqual(record.count("Story: 01-one"), 1)
        bad = subprocess.run(
            [sys.executable, "-B", str(tool), "register", "--workbench", "bench",
             "--session", "mine", "--name", "bad", "--story", "missing"],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("Unknown workbench story", bad.stderr)
        self.assertNotIn("Traceback", bad.stderr)

    def test_story_close_succeeds_when_unrelated_workbench_is_detached(self):
        self.add_story("01-one")
        self.add_agent("verify", story="01-one")
        self.pin()
        other = self.root.parent / "other"
        self.git("worktree", "add", "-q", "-b", "other", str(other))
        other_worker = self.root.parent / "other-worker"
        self.git("worktree", "add", "-q", "-b", "other-worker", str(other_worker))
        other_record = other / ".agentbench/other/agents.json"
        other_record.parent.mkdir(parents=True)
        other_state = {
            "workbench": "other", "version": 1, "revision": 0, "status": "active",
            "main_agent": {"name": "main-agent", "role": "main-agent", "status": "active",
                           "session_id": "other-session", "harness": "codex",
                           "branch": "other", "worktree_name": "other",
                           "worktree": ".worktrees/other", "worktree_path": ".worktrees/other",
                           "worktree_owned": False, "record": "main-agent.md",
                           "pending": False, "revision": 0, "history": [],
                           "parent": None, "assignment": "Coordinate other."},
            "agents": {
                "helper": {"name": "helper", "record": "workers/helper.md", "parent": "main-agent",
                           "role": "worker", "assignment": "Work", "status": "active",
                           "revision": 1, "resume_required": False, "pending": False,
                           "history": [], "worktree": ".worktrees/other-worker",
                           "worktree_path": ".worktrees/other-worker",
                           "worktree_name": "other-worker", "branch": "other-worker",
                           "worktree_owned": True, "agent_id": None, "resume_id": None},
            },
        }
        other_record.write_text(json.dumps(other_state))
        routing.pin(other, other_state)
        self.git("switch", "--detach", cwd=other)

        protected = routing.protected(self.root, "bench")
        self.assertIn(other, protected)
        self.assertIn(other_worker, protected)
        closed = self.run_story_close("01-one", "--verified")
        self.assertTrue(closed["closed"])
        self.assertTrue(closed["applied"])
        self.assertTrue(verification.story_complete(self.work / "stories/01-one/STORY.md"))
        self.assertTrue(other.exists())
        self.assertTrue(other_worker.exists())

    def test_story_close_all_closes_every_story_in_target_workbench_only(self):
        self.add_story("01-one")
        self.add_story("02-two")
        art1 = self.artifact("verify1")
        art2 = self.artifact("verify2")
        _, rec1 = self.add_agent("verify1", story="01-one")
        _, rec2 = self.add_agent("verify2", story="02-two")
        self.pin()

        other = self.root.parent / "other"
        self.git("worktree", "add", "-q", "-b", "other", str(other))
        other_story = other / ".workbenches/other/stories/01-other/STORY.md"
        other_story.parent.mkdir(parents=True)
        other_story.write_text("# 01-other\n\nStill open.\n")

        with self.assertRaises(SystemExit):
            self.parser.parse_args(
                ["story", "close", "--workbench", "bench", "--story", "01-one", "--all",
                 "--session", "mine"])

        preview = self.run_story_close(None, "--all")
        self.assertTrue(preview["all"])
        self.assertFalse(preview["applied"])
        self.assertFalse(preview["closed"])
        self.assertEqual(preview["closed_stories"], [])
        self.assertEqual(preview["agents"], ["verify1", "verify2"])
        self.assertFalse(verification.story_complete(self.work / "stories/01-one/STORY.md"))
        self.assertFalse(verification.story_complete(self.work / "stories/02-two/STORY.md"))

        closed = self.run_story_close(None, "--all", "--verified")
        self.assertTrue(closed["all"])
        self.assertTrue(closed["applied"])
        self.assertTrue(closed["closed"])
        self.assertEqual(closed["closed_stories"], ["01-one", "02-two"])
        self.assertEqual([item["story"] for item in closed["stories"]], ["01-one", "02-two"])
        self.assertEqual(closed["agents"], ["verify1", "verify2"])
        self.assertEqual(closed["blocked"], [])
        self.assertTrue(closed["workbench_complete"])
        self.assertEqual(closed["remaining_stories"], [])
        self.assertIn("letsagent close", closed["next"])
        self.assertTrue(verification.story_complete(self.work / "stories/01-one/STORY.md"))
        self.assertTrue(verification.story_complete(self.work / "stories/02-two/STORY.md"))
        self.assertFalse(rec1.exists() or rec2.exists())
        self.assertFalse(art1.exists() or art2.exists())
        self.assertEqual(json.loads(self.record.read_text())["agents"], {})
        self.assertFalse(verification.story_complete(other_story))


if __name__ == "__main__":
    unittest.main()
