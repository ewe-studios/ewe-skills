"""Check coordination reminders with a local registry, fake jobs and a fixed clock."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import reminders
import registry

THREAD = "019bfe21-239f-7160-96aa-e533dccf8723"


class Reminders(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="a % b's (project) ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.data = dict(version=1, workbench="alpha", status="active", agents={},
                         main_agent=dict(name="main-agent", harness="codex", session_id=THREAD))
        self.jobs = set()
        self.timer = self.replace("scheduler")
        self.timer.choose.return_value = "cron"
        self.timer.present.side_effect = lambda *job: job in self.jobs
        self.timer.ensure.side_effect = lambda *job: self.jobs.add(job)
        self.timer.remove.side_effect = lambda *job: self.jobs.discard(job)
        self.clock = self.replace("time")
        self.clock.time.return_value = 600
        self.queue = self.replace("_queue")
        self.queue.return_value = False

    def replace(self, name):
        change = patch.object(reminders, name)
        self.addCleanup(change.stop)
        return change.start()

    def save(self):
        registry._save(self.root, self.data, advance=False)

    def worker(self, name="first", role="worker", parent="main-agent"):
        self.data["agents"][name] = dict(role=role, parent=parent, status="active")

    def sync(self, **options):
        self.save()
        with registry.locked(self.root):
            return reminders.reconcile(self.root, self.data, **options)

    def tick(self, key, ack=False):
        return reminders.tick(self.root, SimpleNamespace(key=key, ack=ack))

    def control(self, action, job=None, mode=None, session=THREAD):
        return reminders.manage(self.root, SimpleNamespace(
            action=action, job_id=job, scheduler=mode, workbench=self.data["workbench"], session=session))

    def test_no_implicit_jobs_and_one_job_for_nested_workers(self):
        self.worker("writer", "state-writer")
        self.assertEqual(self.sync(), {})
        self.assertEqual(self.sync(scheduler="auto")["status"], "idle")
        self.assertFalse(self.jobs)
        self.worker()
        key = self.sync()["key"]
        self.worker("nested", parent="first")
        self.assertEqual(self.sync()["key"], key)
        self.data["status"] = "stopping"
        self.data["agents"]["first"]["status"] = "completed"
        self.data["agents"]["nested"]["status"] = "blocked"
        self.assertEqual(self.sync()["key"], key)
        self.timer.ensure.assert_called_once_with(self.root, "cron", key)
        self.data["agents"]["nested"]["status"] = "completed"
        self.assertEqual(self.sync()["status"], "idle")
        self.assertFalse(self.jobs)
        self.assertEqual(self.tick(key)["status"], "expired")
        self.data["status"] = "active"
        self.worker("fresh")
        self.assertNotEqual(self.sync()["key"], key)
        self.assertNotIn(key, (self.root / ".agentbench/alpha/agents.json").read_text())
        self.assertTrue((self.root / ".git/letsagent-reminders/alpha.json").is_file())

    def assert_coordination_message(self, message):
        self.assertIn(reminders.CHECKLIST, message)
        self.assertIn("Remember to check every agent. Do not leave any agent idle while approved work is ready. "
                      "Assign ready work to each idle agent now.", message)
        self.assertIn("Assign only approved work.", message)
        self.assertIn("Wait for required owner input before restarting blocked work.", message)
        self.assertIn("If no approved work remains, collect handovers and release finished workers.", message)

    def test_one_pending_message_only_main_hook_consumes(self):
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        self.assertEqual(self.tick(key)["status"], "pending")
        self.clock.time.return_value += 300
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.queue.assert_called_once_with(self.root, THREAD, reminders._codex_binary(self.root), key)
        for options in (dict(event="PostToolUse", main=False), dict(event="Stop")):
            self.assertNotIn(reminders.CHECKLIST, self.sync(**options).get("message", ""))
        self.assert_coordination_message(self.sync(event="UserPromptSubmit")["message"])
        self.assertNotIn("message", self.sync(event="PostToolUse"))
        self.queue.return_value = True
        self.assertEqual(self.tick(key)["status"], "submitted")
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.clock.time.return_value += 600
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.assertEqual(self.queue.call_count, 2)
        self.assert_coordination_message(self.tick(key, ack=True)["message"])
        self.assertEqual(self.tick(key, ack=True)["status"], "duplicate")
        self.assertEqual(self.tick(key)["status"], "submitted")
        self.data["status"] = "destroying"
        self.save()
        self.assertEqual(self.tick(key, ack=True)["status"], "expired")

    def test_takeover_expires_old_job_and_pending_check(self):
        self.worker()
        old = self.sync(scheduler="auto")["key"]
        self.tick(old)
        self.data["main_agent"]["session_id"] = "next"
        self.save()
        self.assertEqual(self.tick(old)["status"], "expired")
        self.assertFalse(self.jobs)
        new = self.sync(event="SessionStart")
        self.assertNotIn("message", new)
        self.assertNotEqual(old, new["key"])
        self.assertEqual(self.tick(old)["status"], "expired")
        self.queue.assert_called_once()

    def test_independent_workbenches_and_session_closure(self):
        self.worker()
        first = self.sync(scheduler="auto")["key"]
        self.data["workbench"] = "beta"
        self.data["main_agent"]["session_id"] = "other"
        second = self.sync(scheduler="windows")["key"]
        self.assertEqual(len(self.jobs), 2)
        self.sync(event="SessionEnd")
        self.assertEqual(self.jobs, {(self.root, "cron", first)})
        self.assertEqual(self.tick(second)["status"], "expired")
        self.sync(event="resume")
        self.data["status"] = "destroying"
        self.sync()
        self.assertEqual(self.jobs, {(self.root, "cron", first)})

    def test_missing_scheduler_and_failed_removal_can_retry(self):
        self.worker()
        self.timer.choose.side_effect = ValueError("No user scheduler")
        failed = self.sync(scheduler="auto")
        self.assertIn("No user scheduler", failed["message"])
        self.assertEqual(failed["status"], "unavailable")
        self.timer.choose.side_effect = None
        self.timer.ensure.side_effect = None
        self.assertEqual(self.sync()["status"], "unavailable")
        self.timer.ensure.side_effect = lambda *job: self.jobs.add(job)
        self.assertEqual(self.sync()["status"], "registered")
        self.data["status"] = "destroyed"
        self.timer.remove.side_effect = None
        self.assertEqual(self.sync()["status"], "unavailable")
        self.timer.remove.side_effect = lambda *job: self.jobs.discard(job)
        self.assertEqual(self.sync()["status"], "idle")
        self.assertFalse(self.jobs)

    def test_native_confirmation_and_deletion_check_identifiers(self):
        self.worker()
        self.data["main_agent"]["harness"] = "claude"
        request = self.sync(scheduler="auto")
        for word in ("CronList", "CronCreate", "*/5 * * * *", request["key"]):
            self.assertIn(word, request["message"])
        self.assertEqual(request["status"], "requested")
        with self.assertRaises(ValueError):
            self.control("confirm", "job", session="wrong")
        self.assertEqual(self.control("confirm", "job")["status"], "registered")
        self.assert_coordination_message(self.tick(request["key"])["message"])
        self.assertEqual(self.tick(request["key"])["status"], "duplicate")
        self.assertIn("CronDelete", self.control("disable")["message"])
        with self.assertRaises(ValueError):
            self.control("removed", "different")
        self.assertEqual(self.control("removed", "job")["status"], "idle")
        self.assertEqual(self.tick(request["key"])["status"], "expired")
        self.assertFalse(self.jobs)
        self.queue.assert_not_called()

    def test_native_takeover_requires_verified_expiry_then_replaces_key(self):
        self.worker()
        key = self.sync(scheduler="native")["key"]
        self.control("confirm", "old")
        self.data["main_agent"]["session_id"] = "next"
        report = self.sync(event="resume", scheduler="auto")
        self.assertEqual(report["status"], "cancelling")
        self.assertIn("expiry", report["message"])
        self.assertEqual(self.tick(key)["status"], "expired")
        replacement = self.control("removed", "old", session="next")
        self.assertNotEqual(replacement["key"], key)
        self.assertEqual(replacement["backend"], "cron")
        self.assertEqual(self.tick(key)["status"], "expired")

    def test_clock_boundary_cannot_duplicate_a_check(self):
        self.worker()
        key = self.sync(scheduler="native")["key"]
        self.control("confirm", "job")
        self.clock.time.return_value = 899
        self.assertEqual(self.tick(key)["status"], "current")
        self.clock.time.return_value = 900
        self.assertEqual(self.tick(key)["status"], "duplicate")

    def test_session_end_fences_native_timer_until_verified_expiry(self):
        self.worker()
        key = self.sync(scheduler="native")["key"]
        self.control("confirm", "job")
        self.data["main_agent"]["session_ended"] = True
        self.sync(event="SessionEnd")
        self.assertEqual(self.tick(key)["status"], "expired")
        self.data["main_agent"]["session_ended"] = False
        pending = self.sync(event="resume")
        self.assertEqual(pending["status"], "cancelling")
        self.assertIn("expiry", pending["message"])
        self.assertNotEqual(key, self.control("removed", "job")["key"])

    def test_concurrent_ticks_submit_only_once(self):
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        self.queue.return_value = True
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = [r["status"] for r in pool.map(self.tick, [key, key])]
        self.assertCountEqual(statuses, ["submitted", "duplicate"])
        self.queue.assert_called_once()

    def test_native_can_fall_back_to_system(self):
        self.worker()
        requested = self.sync(scheduler="native")
        self.assertEqual(requested["status"], "requested")
        self.assertEqual(self.control("enable", mode="system")["backend"], "cron")
        self.assertEqual(len(self.jobs), 1)
        self.assertEqual(self.tick(requested["key"])["status"], "expired")


class Delivery(unittest.TestCase):
    @patch("reminders.subprocess.run")
    def test_only_queue_real_thread_identifiers_without_resuming(self, run):
        root = Path.cwd()
        binary = str(root.parent / "codex")
        self.assertFalse(reminders._queue(root, "manual-label", binary, "abc"))
        self.assertFalse(reminders._queue(root, THREAD, str(root / "codex"), "abc"))
        run.assert_not_called()
        run.return_value.returncode = 0
        self.assertTrue(reminders._queue(root, THREAD, binary, "abc"))
        command = run.call_args.args[0]
        self.assertEqual(command[:-1], [binary, "queue", "--thread", THREAD, "--message"])
        self.assertIn("reminder-tick --key abc --ack", command[-1])
        run.side_effect = FileNotFoundError
        self.assertFalse(reminders._queue(root, THREAD, binary, "abc"))
