"""Check scheduler commands without changing any real user jobs."""

import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from session_fixture import git_directory, linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import scheduler

KEY = "ab" * 16


def response(code=0, output=b"", error=b""):
    return subprocess.CompletedProcess([], code, output, error)


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="a ' $() % & ")
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        commands = patch.object(scheduler, "_run")
        self.command = commands.start()
        self.addCleanup(commands.stop)

    def test_choose_checks_user_access(self):
        with patch.object(sys, "platform", "darwin"):
            self.command.return_value = response(1, error=b"no crontab for user")
            self.assertEqual(scheduler.choose(), "cron")
            self.command.return_value = response(1, error=b"access denied")
            self.assertEqual(scheduler.choose(), "launchd")
        with patch.object(sys, "platform", "linux"):
            with self.assertRaises(ValueError):
                scheduler.choose()
        with patch.object(sys, "platform", "win32"):
            self.assertEqual(scheduler.choose(), "windows")

    def test_bad_arguments_never_reach_a_scheduler(self):
        for args in ((self.root, "other", KEY), (self.root, "cron", "../escape"),
                     (Path("relative"), "cron", KEY), (self.root / "a\nb", "cron", KEY)):
            with self.assertRaises(ValueError):
                scheduler.ensure(*args)
        self.command.assert_not_called()

    @unittest.skipIf(os.name == "nt", "Cron requires a Unix shell.")
    def test_cron_executes_literal_arguments_and_preserves_other_entries(self):
        original = b"# unrelated job \xff\n0 8 * * * echo hello\n"
        table = [original]
        writes = []

        def crontab(cmd, data=None):
            if cmd == ["crontab", "-l"]:
                return response(output=table[0])
            self.assertEqual(cmd, ["crontab", "-"])
            table[0] = data
            writes.append(data)
            return response()

        self.command.side_effect = crontab
        args = self.root, "cron", KEY
        scheduler.ensure(*args)
        scheduler.ensure(*args)
        with patch.object(sys, "executable", "/another/python"):
            with self.assertRaisesRegex(ValueError, "original Python executable"):
                scheduler.remove(*args)
        self.assertEqual(len(writes), 1)
        self.assertTrue(scheduler.present(*args))
        line = table[0][len(original):].decode()
        self.assertTrue(line.startswith("* * * * * "))
        self.assertNotIn("%", line)
        script = self.root / ".agentbench/tools/letsagent.py"
        script.parent.mkdir(parents=True)
        script.write_text("import json,sys,pathlib\n"
                          "pathlib.Path(__file__).with_suffix('.json').write_text(json.dumps(sys.argv))")
        subprocess.run(["/bin/sh", "-c", line[len("* * * * * "):]], check=True)
        self.assertEqual(json.loads(script.with_suffix(".json").read_text()),
                         [str(script), "--root", str(self.root), "reminder-tick", "--key", KEY])
        other = "cd" * 16
        scheduler.ensure(self.root, "cron", other)
        scheduler.remove(*args)
        scheduler.remove(*args)
        self.assertTrue(scheduler.present(self.root, "cron", other))
        scheduler.remove(self.root, "cron", other)
        self.assertEqual(table[0], original)
        table[0] += line.replace("* * * * * ", "*/5 * * * * ", 1).encode()
        with self.assertRaises(ValueError):
            scheduler.remove(*args)
        scheduler.remove_legacy(*args)
        self.assertEqual(table[0], original)

    @unittest.skipIf(os.name == "nt", "Cron requires a Unix shell.")
    def test_cron_rejects_collisions_and_concurrent_edits(self):
        self.command.return_value = response(output=f"# org.ewe-studios.letsagent.{KEY}\n".encode())
        with self.assertRaises(ValueError):
            scheduler.remove(self.root, "cron", KEY)
        self.command.side_effect = [response(), response(output=b"# other\n")]
        with self.assertRaises(ValueError):
            scheduler.ensure(self.root, "cron", KEY)
        self.assertTrue(all(call.args[0] == ["crontab", "-l"] for call in self.command.call_args_list))

    @unittest.skipUnless(hasattr(os, "getuid"), "launchd requires a Unix user.")
    @patch.object(sys, "platform", "darwin")
    def test_launchd_validates_loaded_file_and_confirms_removal(self):
        self.root = linked_checkout(self.root)
        args = self.root, "launchd", KEY
        label = "org.ewe-studios.letsagent." + KEY
        path = git_directory(self.root) / (label + ".plist")
        loaded = response(output=b"\tpath = " + os.fsencode(path) + b"\n")
        self.command.side_effect = [response(113), response(), loaded, loaded]
        scheduler.ensure(*args)
        scheduler.ensure(*args)
        spec = plistlib.loads(path.read_bytes())
        self.assertEqual(spec["StartInterval"], 60)
        self.assertEqual(spec["ProgramArguments"], [
            sys.executable, "-B", str(self.root / ".agentbench/tools/letsagent.py"),
            "--root", str(self.root), "reminder-tick", "--key", KEY])
        self.command.side_effect = [response(output=b"path = /foreign"), loaded, response(), response(113)]
        with self.assertRaises(ValueError):
            scheduler.remove(*args)
        self.assertTrue(path.exists())
        scheduler.remove(*args)
        self.assertFalse(path.exists())
        path.write_bytes(plistlib.dumps({**spec, "StartInterval": 300}))
        self.command.side_effect = [loaded, response(), response(113)]
        scheduler.remove_legacy(*args)
        self.assertFalse(path.exists())
        path.write_bytes(b"foreign")
        with self.assertRaises(ValueError):
            scheduler.remove(*args)
        self.assertEqual(path.read_bytes(), b"foreign")

    @patch.object(sys, "platform", "win32")
    def test_windows_passes_paths_as_data_and_requires_confirmation(self):
        args = self.root, "windows", KEY
        self.command.side_effect = [response(output=b"present\r\n"), response(output=b"present"),
                                    response(1), response(output=b"absent")]
        scheduler.ensure(*args)
        command, env = self.command.call_args
        script = command[0][-1]
        self.assertNotIn(str(self.root), script)
        self.assertIn("New-TimeSpan -Minutes 1", script)
        self.assertIn("PT1M", script)
        self.assertIn("-LogonType Interactive", script)
        self.assertNotIn("-Force", script)
        self.assertEqual(env["LETS_ARGS"], subprocess.list2cmdline([
            "-B", str(self.root / ".agentbench/tools/letsagent.py"),
            "--root", str(self.root), "reminder-tick", "--key", KEY]))
        with self.assertRaises(ValueError):
            scheduler.remove(*args)
        with self.assertRaises(ValueError):
            scheduler.present(*args)
        scheduler.remove(*args)
        self.command.side_effect = [response(output=b"absent")]
        scheduler.remove_legacy(*args)
        self.assertIn("PT5M", self.command.call_args.args[0][-1])
