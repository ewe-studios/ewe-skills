"""Exercise recovery through the installed command and isolated Git repositories."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]


class Sessions(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=SKILL)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.root = linked_checkout(self.root)
        (self.root / ".workbenches/demo").mkdir(parents=True)
        self.session = "first"
        self.script = SKILL / "scripts/letsagent.py"
        self.call("begin", "--harness", "claude")
        self.script = self.root / ".agentbench/tools/letsagent.py"
        self.records = self.root / ".agentbench/demo"

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True)

    def call(self, command, *args, error=False):
        result = subprocess.run(
            [sys.executable, str(self.script), command, "--workbench", "demo",
             "--session", self.session, *args],
            cwd=self.root, capture_output=True, text=True,
        )
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def state(self):
        return json.loads((self.records / "agents.json").read_text())

    def worker(self, name, *args):
        return self.call("register", "--name", name, "--agent-id", "id-" + name, *args)

    def test_decision_survives_repeated_begin_without_commit(self):
        self.call("checkpoint", "--note", "Owner selects one main agent.", "--revision", "0")
        self.call("begin", "--harness", "claude")
        self.call("checkpoint", "--note", "stale", "--revision", "0", error=True)
        text = (self.records / "main-agent.md").read_text()
        self.assertIn("Owner selects one main agent.", text)
        self.assertNotIn("stale", text)
        self.assertFalse(self.git("ls-files"))

    def test_concurrent_registration_and_delegated_notes(self):
        self.worker("lead")
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda name: self.worker(name, "--parent", "lead"), ["a", "b"]))
        state = self.state()
        for agent in (state["main_agent"], state["agents"]["a"], state["agents"]["b"]):
            self.assertEqual(agent["worktree_path"], ".worktrees/example")
            self.assertEqual(agent["branch"], "example")
            record = self.records / agent["record"]
            self.assertIn("\nWorktree: .worktrees/example\n", record.read_text())
        self.worker("scribe", "--role", "state-writer", "--parent", "a")
        self.call("register", "--name", "bad", "--parent", "scribe", error=True)
        with ThreadPoolExecutor(2) as pool:
            a = pool.submit(self.call, "checkpoint", "--name", "a", "--writer", "scribe", "--note", "delegated")
            b = pool.submit(self.call, "checkpoint", "--name", "b", "--note", "direct")
            a.result()
            b.result()
        self.assertIn("delegated", (self.records / "workers/a.md").read_text())
        self.assertIn("direct", (self.records / "workers/b.md").read_text())
        self.assertEqual(self.state()["agents"]["scribe"]["status"], "completed")
        self.call("checkpoint", "--name", "scribe", "--note", "repeat", error=True)

    def test_recover_nested_workers_on_another_product(self):
        self.worker("lead")
        self.worker("linux", "--parent", "lead")
        self.worker("mac", "--parent", "lead")
        self.call("checkpoint", "--name", "linux", "--status", "blocked", "--note", "Need browser.")
        self.call("checkpoint", "--name", "mac", "--status", "completed", "--note", "done", error=True)
        self.call("checkpoint", "--name", "mac", "--status", "completed", "--note", "done", "--evidence", "131 checks pass")
        self.git("add", ".")
        self.git("-c", "user.email=fixture@example.com", "-c", "user.name=Fixture", "commit", "-qm", "Save records")
        clone = self.root / "clone"
        self.git("clone", "-q", "--no-local", ".", str(clone))
        clone = linked_checkout(clone, cloned=True)
        self.root = clone
        self.records = clone / ".agentbench/demo"
        self.script = clone / ".agentbench/tools/letsagent.py"
        self.session = "replacement"
        self.call("close", "--verified", error=True)
        self.call("resume", "--harness", "codex", error=True)
        response = self.call("resume", "--harness", "codex", "--takeover")
        self.assertEqual(set(response["resume"]), {"lead", "linux"})
        reports = response["coordination"]["events"]
        self.assertEqual([(row["number"], row["name"], row["status"]) for row in reports],
                         [(1, "linux", "blocked"), (2, "mac", "completed")])
        self.assertEqual(self.call("status")["coordination"]["events"], reports)
        self.assertEqual(self.state()["agents"]["linux"]["parent"], "lead")
        self.assertIn("Need browser.", (self.records / "workers/linux.md").read_text())
        self.assertEqual(self.state()["main_agent"]["session_id"], "replacement")
        self.assertIn("first", str(self.state()["main_agent"]["history"]))

    def test_close_force_requires_handover_and_close_requires_verification(self):
        workbench_md = self.root / ".workbenches/demo/WORKBENCH.md"
        workbench_md.write_text(
            "---\nworkbench: demo\ncreated: 2026-12-31\nstatus: active\nstack: [rust]\n---\n\n# Workbench: demo\n\nBody.\n",
            encoding="utf-8",
        )
        self.worker("test")
        self.call("checkpoint", "--name", "test", "--status", "waiting", "--note", "Which browser?")
        self.call("close", "--verified")
        self.assertEqual(self.state()["status"], "stopping")
        self.assertIn("status: active\n", workbench_md.read_text(encoding="utf-8"))
        self.call("close", "--force")
        self.assertEqual(self.state()["status"], "destroying")
        self.assertIn("status: active\n", workbench_md.read_text(encoding="utf-8"))
        self.call("checkpoint", "--name", "test", "--status", "paused", "--note", "Save tests.")
        forced = self.call("close", "--force", "--reason", "Owner leaves.")
        self.assertEqual(self.state()["status"], "destroyed")
        self.assertEqual(forced["workbench_status"], "closed")
        forced_text = workbench_md.read_text(encoding="utf-8")
        self.assertEqual(
            forced_text,
            "---\nworkbench: demo\ncreated: 2026-12-31\nstatus: closed\nstack: [rust]\n---\n\n# Workbench: demo\n\nBody.\n",
        )
        self.call("resume", "--harness", "claude")
        self.call("checkpoint", "--name", "test", "--status", "completed", "--note", "done", "--evidence", "Tests pass.")
        self.call("close")
        self.assertEqual(self.state()["status"], "stopping")
        self.assertEqual(self.call("close", "--verified")["status"], "stopping")
        self.assertIn("status: closed\n", workbench_md.read_text(encoding="utf-8"))
        self.call("checkpoint", "--review-through", "1", "--remaining-work", "none",
                  "--note", "I verify the results.")
        graceful = self.call("close", "--verified")
        self.assertEqual(self.state()["status"], "stopped")
        self.assertEqual(graceful["workbench_status"], "completed")
        self.assertEqual(
            workbench_md.read_text(encoding="utf-8"),
            "---\nworkbench: demo\ncreated: 2026-12-31\nstatus: completed\nstack: [rust]\n---\n\n# Workbench: demo\n\nBody.\n",
        )

    def test_close_rejects_removed_subcommands_and_conflicting_flags(self):
        self.call("stop", "--verified", error=True)
        self.call("destroy", error=True)
        self.call("close", "--force", "--verified", error=True)

    def test_reject_path_escape_and_symlink(self):
        self.call("register", "--name", "../x", error=True)
        self.call("register", "--name", "x", "--worktree", "../external", error=True)
        self.call("begin", "--workbench", "../x", "--harness", "claude", error=True)
        target = self.root / "target"
        target.mkdir()
        (self.records / "workers").mkdir(exist_ok=True)
        (self.records / "workers/x.md").symlink_to(target / "note")
        self.call("register", "--name", "x", error=True)
        self.assertFalse((target / "note").exists())

    def test_acknowledgement_never_writes_a_note_or_increments_revision(self):
        original = self.state()
        note = (self.records / "main-agent.md").read_bytes()
        result = subprocess.run(
            [sys.executable, str(self.script), "hook", "--harness", "claude"],
            input=json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": self.session}),
            cwd=self.root, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.state()["main_agent"]["pending"])
        self.call("checkpoint", "--current", "--status", "blocked", error=True)
        self.call("checkpoint", "--current", "--note", "change", error=True)
        self.call("checkpoint", "--current")
        self.assertEqual(self.state(), original)
        self.assertEqual((self.records / "main-agent.md").read_bytes(), note)

    def test_takeover_preserves_failed_delegation_and_rejects_retired_identity(self):
        self.worker("test")
        self.worker("writer", "--parent", "test", "--role", "state-writer")
        self.session = "new-main"
        report = self.call("resume", "--harness", "claude", "--takeover")
        self.assertEqual(report["resume"], ["test"])
        self.assertTrue(report["agents"]["test"]["pending"])
        self.assertIsNone(report["agents"]["test"]["agent_id"])
        self.call("register", "--name", "test", "--agent-id", "id-test", error=True)
        self.call("register", "--name", "test", "--agent-id", "new")
        self.assertEqual(self.state()["agents"]["test"]["agent_id"], "new")

    def test_owner_resumes_while_worker_remains_active(self):
        self.worker("test")
        subprocess.run([sys.executable, str(self.script), "hook", "--harness", "claude"],
                       input=json.dumps({"hook_event_name": "SessionEnd", "session_id": self.session}),
                       cwd=self.root, text=True, capture_output=True, check=True)
        self.assertTrue(self.state()["main_agent"]["session_ended"])
        self.call("resume", "--harness", "claude")
        self.assertFalse(self.state()["main_agent"]["session_ended"])
        self.assertEqual(self.state()["agents"]["test"]["agent_id"], "id-test")

    def test_concurrent_completions_and_review_cursor(self):
        self.worker("linux")
        self.worker("mac")
        def finish(name):
            return self.call("checkpoint", "--name", name, "--status", "completed",
                             "--note", "Finished.", "--evidence", name + " checks pass.")

        with ThreadPoolExecutor(2) as pool:
            list(pool.map(finish, ("linux", "mac")))
        reports = self.call("status")["coordination"]["events"]
        self.assertEqual([row["number"] for row in reports], [1, 2])
        self.assertEqual({row["name"] for row in reports}, {"linux", "mac"})
        for row in reports:
            self.assertTrue((self.root / row["record"]).is_file())
        review = ("checkpoint", "--note", "Results verified.", "--remaining-work", "none", "--review-through")
        for invalid in ("-1", "3"):
            self.call(*review, invalid, error=True)
        self.call(*review, "1", "--name", "linux", error=True)
        self.call(*review, "1")
        state = self.state()
        self.assertEqual(state["coordination"]["events"], reports[1:])
        self.assertEqual(state["coordination"]["remaining_work"], "unknown")
        self.call(*review, "1")
        self.assertEqual(self.state(), state)
        self.call(*review, "2")
        self.assertEqual(self.state()["coordination"]["events"], [])

    def test_legacy_settings_and_repeat_blocker(self):
        source = self.records / "agents.json"
        state = self.state()
        del state["coordination"]
        source.write_text(json.dumps(state))
        self.worker("linux")
        blocked = ("checkpoint", "--name", "linux", "--status", "blocked", "--note")
        first = self.call(*blocked, "Need browser.")
        self.assertRegex(first["relay"], r"idle (agent|worker)")
        self.worker("linux")
        self.assertNotIn("relay", self.call(*blocked, "Need browser."))
        update = self.call("checkpoint", "--name", "linux", "--note", "Documented the workaround.")
        self.assertNotIn("relay", update)
        self.assertEqual(self.state()["coordination"]["sequence"], 2)
        self.call(*blocked, "Need display.")
        state = self.state()
        self.assertEqual(state["coordination"]["last_event"], 2)
        for invalid in ([], [True], [0], ["5"]):
            state["coordination"]["schedule"]["intervals_minutes"] = invalid
            source.write_text(json.dumps(state))
            self.assertIn("minutes", self.call("status", error=True))
