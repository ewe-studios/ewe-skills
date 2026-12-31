"""Exercise the command parser and product hooks with isolated fake timers."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from session_fixture import git_directory, linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import letsagent
import reminders


class ReminderFlow(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="timer project ")
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.root = linked_checkout(self.root)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        self.jobs = set()
        self.product = "claude"
        fake = patch.object(reminders, "scheduler")
        self.addCleanup(fake.stop)
        timer = fake.start()
        timer.choose.return_value = "cron"
        timer.present.side_effect = lambda *job: job in self.jobs
        timer.ensure.side_effect = lambda *job: self.jobs.add(job)
        timer.remove.side_effect = lambda *job: self.jobs.discard(job)

    def command(self, action, *options, payload=None):
        args = ["letsagent.py", "--root", str(self.root), action]
        if action not in ("hook", "reminder-tick"):
            args.extend(["--workbench", "demo", "--session", "owner"])
        if action in ("begin", "resume", "hook"):
            args.extend(["--harness", self.product])
        output = StringIO()
        with patch.object(sys, "argv", [*args, *options]), redirect_stdout(output):
            with patch.object(sys, "stdin", StringIO(json.dumps(payload))):
                self.assertEqual(letsagent.main(), 0)
        return json.loads(output.getvalue())

    def hook(self, event, **extra):
        return self.command("hook", payload=dict(hook_event_name=event, session_id="owner", cwd=str(self.root), **extra))

    def finish(self, name):
        return self.command("checkpoint", "--name", name, "--status", "completed",
                            "--note", "Finished", "--evidence", "Tests pass")

    def test_native_timer_request_confirmation_and_last_worker_cancellation(self):
        self.assertEqual(self.command("begin", "--scheduler", "native")["reminder"]["status"], "idle")
        reservation = self.command("register", "--name", "lead")["reminder"]
        self.assertEqual(reservation["status"], "idle")
        request = self.command("register", "--name", "lead", "--agent-id", "lead-worker")["reminder"]
        self.assertIn("CronCreate", request["message"])
        self.assertIn("recurring=false", request["message"])
        self.assertNotIn("CronCreate", str(self.hook("SubagentStart", agent_id="lead-worker")))
        self.command("register", "--name", "scribe", "--role", "state-writer")
        written = self.command("checkpoint", "--writer", "scribe", "--note", "Recorded current assignments.")
        self.assertNotIn("reminder", written)
        self.assertIn("CronCreate", str(self.hook("PostToolUse", tool_name="Read")))
        confirmed = self.command("reminder", "confirm", "--job-id", "fake0001")
        self.assertEqual(confirmed["status"], "registered")
        self.assertEqual(self.command("close")["reminder"]["status"], "registered")
        self.assertNotIn("reminder", self.finish("lead"))
        self.assertIn("CronDelete", self.command("reminder", "status")["message"])
        self.assertIn("CronDelete", str(self.hook("UserPromptSubmit")))
        self.command("checkpoint", "--review-through", "1", "--remaining-work", "none",
                     "--note", "I verify the final evidence.")
        self.assertEqual(self.command("reminder", "removed", "--job-id", "fake0001")["status"], "idle")
        self.assertEqual(self.command("reminder-tick", "--key", request["key"])["status"], "expired")
        self.assertFalse(self.jobs)

    def test_automatic_local_timer_queues_once_for_main_only_and_stops_on_exit(self):
        self.product = "codex"
        self.command("begin", "--scheduler", "auto")
        self.hook("SubagentStart", agent_id="child")
        self.assertEqual(len(self.jobs), 1)
        root, backend, key = next(iter(self.jobs))
        self.assertEqual((root, backend), (self.root, "cron"))
        due = self.command("reminder", "status")["deadline"]
        with patch.object(reminders.time, "time", return_value=due):
            self.assertEqual(self.command("reminder-tick", "--key", key)["status"], "pending")
        self.assertNotIn(reminders.CHECKLIST, str(self.hook("PostToolUse", agent_id="child")))
        self.assertNotIn("hookSpecificOutput", self.hook("Stop"))
        self.assertEqual(self.hook("PostCompact"), {})
        self.assertIn(reminders.CHECKLIST, self.hook("UserPromptSubmit")["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn(reminders.CHECKLIST, str(self.hook("PostToolUse")))
        self.hook("SessionEnd")
        self.assertFalse(self.jobs)
        self.command("resume", "--scheduler", "auto")
        self.assertEqual(len(self.jobs), 1)
        self.command("close", "--force")
        self.assertFalse(self.jobs)

    def test_direct_commands_without_scheduler_leave_timers_alone(self):
        self.command("begin")
        self.command("register", "--name", "lead")
        self.assertFalse(self.jobs)
        self.assertFalse((git_directory(self.root) / "letsagent-reminders").exists())
        records = json.loads((self.root / ".agentbench/demo/agents.json").read_text())
        self.assertNotIn("reminder", records["agents"]["lead"])

    def test_combined_review_and_ready_work_maintain_one_timer(self):
        self.command("begin", "--scheduler", "system")
        for name in ("linux", "mac"):
            self.command("register", "--name", name, "--agent-id", name)
            relay = self.finish(name)["relay"]
            self.assertIn(reminders.CHECKLIST, relay)
            self.assertIn(f"workers/{name}.md", relay)
        self.assertEqual(len(self.jobs), 1)
        message = self.hook("UserPromptSubmit")["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(message.count(reminders.CHECKLIST), 1)
        self.assertIn("workers/linux.md", message)
        self.assertIn("workers/mac.md", message)
        self.assertIn("--review-through 2", message)
        self.assertNotIn("workers/linux.md", str(self.hook("UserPromptSubmit")))
        self.command("checkpoint", "--note", "Review both results.", "--review-through", "2",
                     "--remaining-work", "ready")
        self.assertEqual(len(self.jobs), 1)
        self.command("checkpoint", "--note", "Finish the final review.", "--review-through", "2",
                     "--remaining-work", "none")
        self.assertFalse(self.jobs)

    def test_antigravity_auto_native_timer_flow(self):
        self.product = "antigravity"
        self.assertEqual(self.command("begin", "--scheduler", "auto")["reminder"]["status"], "idle")
        request = self.command("register", "--name", "lead", "--agent-id", "lead-worker")["reminder"]
        self.assertEqual(request["backend"], "native")
        self.assertIn("schedule (DurationSeconds)", request["message"])
        pre = self.command("hook", payload=dict(
            hookEventName="PreInvocation", conversationId="owner",
            lastUserInput="Check progress", invocationNum=0, cwd=str(self.root),
        ))
        self.assertIn("DurationSeconds", pre["injectSteps"][0]["systemMessage"]["systemMessage"])
        self.assertEqual(self.command("reminder", "confirm", "--job-id", "task-01")["status"], "registered")
        self.finish("lead")
        self.assertIn("manage_task (kill)", self.command("reminder", "status")["message"])
        self.command("checkpoint", "--review-through", "1", "--remaining-work", "none",
                     "--note", "I verify the final evidence.")
        self.assertEqual(self.command("reminder", "removed", "--job-id", "task-01")["status"], "idle")
        self.assertEqual(self.command("reminder-tick", "--key", request["key"])["status"], "expired")
        self.assertFalse(self.jobs)
