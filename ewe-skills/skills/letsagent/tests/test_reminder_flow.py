"""Exercise the command parser and product hooks with isolated fake timers."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import letsagent
import reminders


class ReminderFlow(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="timer project ")
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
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
        return self.command("hook", payload=dict(hook_event_name=event, session_id="owner", **extra))

    def finish(self, name):
        return self.command("checkpoint", "--name", name, "--status", "completed",
                            "--note", "Finished", "--evidence", "Tests pass")

    def test_native_timer_request_confirmation_and_last_worker_cancellation(self):
        self.assertEqual(self.command("begin", "--scheduler", "native")["reminder"]["status"], "idle")
        request = self.command("register", "--name", "lead")["reminder"]
        self.assertIn("CronCreate", request["message"])
        self.assertIn("*/5 * * * *", request["message"])
        self.assertNotIn("CronCreate", str(self.hook("SubagentStart", agent_id="lead-worker")))
        self.command("register", "--name", "scribe", "--role", "state-writer")
        written = self.command("checkpoint", "--writer", "scribe", "--note", "Recorded current assignments.")
        self.assertNotIn("reminder", written)
        self.assertIn("CronCreate", str(self.hook("PostToolUse", tool_name="Read")))
        confirmed = self.command("reminder", "confirm", "--job-id", "fake0001")
        self.assertEqual(confirmed["status"], "registered")
        self.command("register", "--name", "child", "--parent", "lead")
        self.assertNotIn("reminder", self.finish("child"))
        self.assertEqual(self.command("reminder", "status")["key"], request["key"])
        self.assertEqual(self.command("stop")["reminder"]["status"], "registered")
        self.assertNotIn("reminder", self.finish("lead"))
        self.assertIn("CronDelete", self.command("reminder", "status")["message"])
        self.assertIn("CronDelete", str(self.hook("UserPromptSubmit")))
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
        self.command("destroy")
        self.assertFalse(self.jobs)

    def test_direct_commands_without_scheduler_leave_timers_alone(self):
        self.command("begin")
        self.command("register", "--name", "lead")
        self.assertFalse(self.jobs)
        self.assertFalse((self.root / ".git/letsagent-reminders").exists())
        records = json.loads((self.root / ".agentbench/demo/agents.json").read_text())
        self.assertNotIn("reminder", records["agents"]["lead"])
