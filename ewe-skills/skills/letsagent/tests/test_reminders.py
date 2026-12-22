"""Check coordination reminders with a local registry, fake jobs and a fixed clock."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from session_fixture import git_directory, linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import events
import reminders
import registry
import routing

THREAD = "019bfe21-239f-7160-96aa-e533dccf8723"


class ReminderAssertions(unittest.TestCase):
    def assert_continuation_prompt(self, prompt):
        text = prompt.lower()
        self.assertRegex(text, r"current check.*checklist.*continue.*approved work")
        self.assertRegex(text, r"early.*expired.*duplicate.*ignore the check")
        self.assertRegex(text, r"continue approved pending work.*do not wait for the owner")
        self.assertRegex(text, r"start approved work.*progress report")
        self.assertRegex(text, r"stop or hold work only when the owner says so")
        self.assertNotIn("ignore only", text)
        self.assertNotIn("do not restart work", text)
        self.assertNotIn("follow only", text)


class Reminders(ReminderAssertions):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="a % b's (project) ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.root = linked_checkout(self.root)
        self.data = dict(version=1, workbench="alpha", status="active", agents={},
                         main_agent=dict(name="main-agent", harness="codex", session_id=THREAD,
                                         branch="example", worktree_name=self.root.name,
                                         worktree_path=".worktrees/example", worktree=".worktrees/example"))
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
        routing.pin(self.root, self.data)

    def worker(self, name="first", role="worker", parent="main-agent"):
        self.data["agents"][name] = dict(name=name, role=role, parent=parent, status="active",
                                         agent_id=name, revision=0, record=f"workers/{name}.md")
        events.started(self.data, self.data["agents"][name])

    def report(self, name, status="completed", note="Tests pass"):
        agent = self.data["agents"][name]
        events.record(self.data, agent, status, note, None)
        agent["status"] = status

    def advance(self, seconds):
        self.clock.time.return_value += seconds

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
        self.assertTrue((git_directory(self.root) / "letsagent-reminders/alpha.json").is_file())

    def assert_coordination_message(self, message):
        self.assertEqual(message.count(reminders.CHECKLIST), 1)
        text = message.lower()
        for action in (
            r"check every (worker|agent)",
            r"(tell|update) the user.*who.*chang.*block",
            r"recheck.*paused.*stopped.*blocked",
            r"resume.*unfinished.*approved work.*blocker.*clear",
            r"respect.*owner.*hold.*stop",
            r"verify.*evidence.*upstream.*merge.*pull request",
            r"keep completed.*closed",
            r"assign.*ready.*approved.*idle (worker|agent)",
            r"start.*(workers|agents).*independent",
            r"continue coordinating.*approved work.*owner input",
            r"never pause.*work.*reminder",
        ):
            self.assertRegex(text, action)

    def test_one_pending_message_only_main_hook_consumes(self):
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        self.advance(300)
        delayed = self.tick(key)
        self.assertEqual(delayed["status"], "pending")
        self.assertNotIn("Wait for the next", delayed["message"])
        self.assertRegex(delayed["message"].lower(), r"next.*hook.*continue.*without paus")
        self.clock.time.return_value += 300
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.queue.assert_called_once()
        for options in (dict(event="PostToolUse", main=False), dict(event="Stop")):
            self.assertNotIn(reminders.CHECKLIST, self.sync(**options).get("message", ""))
        self.assert_coordination_message(self.sync(event="UserPromptSubmit")["message"])
        self.assertNotIn("message", self.sync(event="PostToolUse"))
        self.queue.return_value = True
        self.advance(600)
        self.assertEqual(self.tick(key)["status"], "submitted")
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.clock.time.return_value += 600
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.assertEqual(self.queue.call_count, 2)
        receipt = self.queue.call_args.args[-1]
        self.assert_coordination_message(self.tick(receipt, ack=True)["message"])
        self.assertEqual(self.tick(receipt, ack=True)["status"], "expired")
        self.advance(900)
        self.assertEqual(self.tick(key)["status"], "submitted")
        receipt = self.queue.call_args.args[-1]
        self.data["status"] = "destroying"
        self.save()
        self.assertEqual(self.tick(receipt, ack=True)["status"], "expired")

    def test_stale_or_duplicate_reminders_leave_assignments_unchanged(self):
        for name, status in (("running", "active"), ("owner-hold", "paused"),
                             ("missing-access", "blocked"), ("finished", "completed")):
            self.worker(name)
            self.data["agents"][name].update(status=status, assignment=f"Check {name}")
        self.queue.return_value = True
        key = self.sync(scheduler="cron")["key"]
        registry_file = self.root / ".agentbench/alpha/agents.json"
        original = registry_file.read_bytes()
        self.assertEqual(self.tick(key)["status"], "early")
        self.advance(300)
        self.assertEqual(self.tick(key)["status"], "submitted")
        receipt = self.queue.call_args.args[-1]
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.assertEqual(registry_file.read_bytes(), original)
        self.assert_coordination_message(self.tick(receipt, ack=True)["message"])
        self.assertEqual(self.tick(receipt, ack=True)["status"], "expired")
        self.assertEqual(registry_file.read_bytes(), original)
        self.queue.assert_called_once()

    def test_takeover_expires_old_job_and_pending_check(self):
        self.worker()
        old = self.sync(scheduler="auto")["key"]
        self.advance(300)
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
        for word in ("CronList", "CronCreate", "recurring=false", request["key"]):
            self.assertIn(word, request["message"])
        self.assertEqual(request["status"], "requested")
        self.assert_continuation_prompt(request["message"])
        with self.assertRaises(ValueError):
            self.control("confirm", "job", session="wrong")
        self.assertEqual(self.control("confirm", "job")["status"], "registered")
        self.advance(300)
        fired = self.tick(request["key"])
        self.assert_coordination_message(fired["message"])
        self.assertIn("recurring=false", fired["message"])
        self.assert_continuation_prompt(fired["message"])
        self.assertEqual(self.tick(request["key"])["status"], "expired")
        self.assertNotEqual(request["key"], fired["key"])
        self.control("confirm", "job")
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
        self.assertEqual(self.tick(key)["status"], "early")
        self.clock.time.return_value = 900
        self.assertEqual(self.tick(key)["status"], "current")
        self.assertEqual(self.tick(key)["status"], "expired")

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
        self.advance(300)
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = [r["status"] for r in pool.map(self.tick, [key, key])]
        self.assertCountEqual(statuses, ["submitted", "duplicate"])
        self.queue.assert_called_once()

    def test_steady_hour_and_late_delivery(self):
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        for minute in (5, 15, 30, 35, 45, 60):
            self.clock.time.return_value = 600 + minute * 60 - 1
            self.assertEqual(self.tick(key)["status"], "early")
            self.advance(1)
            self.assertEqual(self.tick(key)["status"], "pending")
            self.assert_coordination_message(self.sync(event="UserPromptSubmit")["message"])
        self.assertEqual(self.queue.call_count, 6)
        self.advance(3600)
        self.assertEqual(self.tick(key)["deadline"], self.clock.time.return_value + 600)
        self.assertEqual(self.tick(key)["status"], "duplicate")

    def test_custom_intervals_resets_and_disabled_resets(self):
        settings = events.initialize(self.data)["schedule"]
        settings["intervals_minutes"] = [2, 7]
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        self.advance(120)
        self.assertEqual(self.tick(key)["deadline"], 1140)
        self.sync(event="PostToolUse")
        self.advance(60)
        self.worker("new")
        reset = self.sync()
        self.assertEqual(reset["deadline"], 900)
        self.advance(60)
        self.assertEqual(self.sync(event="SubagentStop")["deadline"], 900)
        events.resumed(self.data)
        self.assertEqual(self.sync(event="resume")["deadline"], 960)
        settings = self.data["coordination"]["schedule"]
        settings.update(reset_on_worker_start=False, reset_on_resume=False)
        self.advance(10)
        self.worker("newer")
        events.resumed(self.data)
        self.assertEqual(self.sync(event="resume")["deadline"], 960)

    def test_coalesce_results_and_preserve_newer_event_during_review(self):
        self.worker("lead")
        self.worker("child", parent="lead")
        key = self.sync(scheduler="cron")["key"]
        self.queue.return_value = True
        self.advance(300)
        self.report("child")
        self.assertEqual(self.sync(event="checkpoint", main=False)["delivery"], "submitted")
        receipt = self.queue.call_args.args[-1]
        self.assertEqual(self.tick(key)["status"], "duplicate")
        self.report("lead")
        self.sync(event="checkpoint", main=False)
        self.queue.assert_called_once()
        message = self.tick(receipt, ack=True)["message"]
        self.assert_coordination_message(message)
        for name in ("lead", "child"):
            self.assertIn(f"workers/{name}.md", message)
        self.assertIn("Tests pass", message)
        self.assertIn("--review-through 2", message)
        events.review(self.data, 1, "none")
        self.assertEqual(len(events.pending(self.data)), 1)
        self.assertEqual(self.sync()["status"], "registered")
        events.review(self.data, 2, "ready")
        self.assertEqual(self.sync()["status"], "registered")
        events.review(self.data, 2, "none")
        self.assertEqual(self.sync()["status"], "idle")
        self.assertFalse(self.jobs)
        self.assertEqual(self.tick(key)["status"], "expired")

    def test_blocker_once_and_last_result_survives_failed_delivery(self):
        self.worker()
        self.sync(scheduler="cron")
        self.advance(120)
        self.report("first", "blocked", "Missing access")
        response = self.sync(event="checkpoint", main=False)
        self.assertEqual(response["delivery"], "pending")
        self.assertEqual(response["deadline"], 1020)
        self.advance(60)
        self.report("first", "blocked", "Missing access")
        self.assertEqual(self.sync()["deadline"], 1020)
        self.queue.assert_called_once()
        message = self.sync(event="PostToolUse")["message"]
        self.assertIn("Missing access", message)
        self.assert_coordination_message(message)
        self.assertNotIn("message", self.sync(event="PostToolUse"))
        events.review(self.data, 1, "blocked")
        self.sync(event="checkpoint")
        self.report("first")
        self.sync(event="checkpoint", main=False)
        self.assertIn("--review-through 2", self.sync(event="UserPromptSubmit")["message"])
        self.assertTrue(self.jobs)
        events.review(self.data, 2, "none")
        self.assertEqual(self.sync()["status"], "idle")

    def test_legacy_upgrade_removes_old_job_before_registering(self):
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        path = git_directory(self.root) / "letsagent-reminders/alpha.json"
        state = json.loads(path.read_text())
        del state["generation"]
        path.write_text(json.dumps(state))
        self.timer.remove_legacy.side_effect = lambda *job: self.jobs.remove(job)
        replacement = self.sync()["key"]
        self.timer.remove_legacy.assert_called_once_with(self.root, "cron", key)
        self.assertNotEqual(key, replacement)
        self.assertEqual(self.jobs, {(self.root, "cron", replacement)})

    def test_explicit_status_recovers_an_unread_queue_receipt_once(self):
        self.worker()
        key = self.sync(scheduler="cron")["key"]
        self.queue.return_value = True
        self.advance(300)
        self.assertEqual(self.tick(key)["status"], "submitted")
        receipt = self.queue.call_args.args[-1]
        self.advance(70)
        recovered = self.control("status")
        self.assert_coordination_message(recovered["message"])
        self.assertEqual(recovered["deadline"], self.clock.time.return_value + 600)
        self.assertEqual(self.tick(receipt, ack=True)["status"], "expired")
        self.assertNotIn("message", self.control("status"))
        self.queue.assert_called_once()

    def test_native_can_fall_back_to_system(self):
        self.worker()
        requested = self.sync(scheduler="native")
        self.assertEqual(requested["status"], "requested")
        self.assertEqual(self.control("enable", mode="system")["backend"], "cron")
        self.assertEqual(len(self.jobs), 1)
        self.assertEqual(self.tick(requested["key"])["status"], "expired")

    def test_antigravity_auto_uses_native_schedule_and_manage_task(self):
        self.worker()
        self.data["main_agent"]["harness"] = "antigravity"
        request = self.sync(scheduler="auto")
        self.assertEqual(request["backend"], "native")
        self.assertEqual(request["status"], "requested")
        for word in ("manage_task (list)", "schedule (DurationSeconds)", "DurationSeconds", request["key"]):
            self.assertIn(word, request["message"])
        self.assert_continuation_prompt(request["message"])
        self.assertEqual(self.control("confirm", "task-1")["status"], "registered")
        self.advance(300)
        fired = self.tick(request["key"])
        self.assert_coordination_message(fired["message"])
        self.assertIn("DurationSeconds", fired["message"])
        self.assert_continuation_prompt(fired["message"])
        self.control("confirm", "task-2")
        disabled = self.control("disable")
        self.assertIn("manage_task (kill)", disabled["message"])
        self.assertIn("manage_task (list)", disabled["message"])
        self.assertEqual(self.control("removed", "task-2")["status"], "idle")
        self.assertFalse(self.jobs)


class Delivery(ReminderAssertions):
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
        self.assert_continuation_prompt(command[-1])
        run.side_effect = FileNotFoundError
        self.assertFalse(reminders._queue(root, THREAD, binary, "abc"))
