"""Check a real scheduler with an inert job in a temporary repository."""

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "ewe-skills/skills/letsagent/scripts"))
import scheduler


def start(backend, key):
    label = "org.ewe-studios.letsagent." + key
    if backend == "launchd":
        subprocess.run(["launchctl", "kickstart", f"gui/{os.getuid()}/{label}"], check=True)
    if backend == "windows":
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "Start-ScheduledTask -TaskPath '\\' -TaskName $env:LETS_NAME -ErrorAction Stop"],
                       env={**os.environ, "LETS_NAME": label}, check=True)


def verify(root, backend):
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    script = root / ".agentbench/tools/letsagent.py"
    script.parent.mkdir(parents=True)
    script.write_text(
        "import json, pathlib, sys\n"
        "result = pathlib.Path(__file__).with_suffix('.json')\n"
        "temp = result.with_suffix('.tmp')\n"
        "temp.write_text(json.dumps(sys.argv))\n"
        "temp.replace(result)\n"
    )
    key = secrets.token_hex(16)
    job = root, backend, key
    if scheduler.present(*job):
        raise RuntimeError("Unexpected existing job.")
    print(f"Checking {backend} job {key} in {root}", flush=True)
    try:
        scheduler.ensure(*job)
        scheduler.ensure(*job)
        if not scheduler.present(*job):
            raise RuntimeError("The scheduler did not register the job.")
        start(backend, key)
        result = script.with_suffix(".json")
        deadline = time.monotonic() + (370 if backend == "cron" else 60)
        while not result.exists() and time.monotonic() < deadline:
            time.sleep(0.2)
        expected = [str(script), "--root", str(root), "reminder-tick", "--key", key]
        if not result.exists() or json.loads(result.read_text()) != expected:
            raise RuntimeError("The scheduler did not run the expected command.")
        print("The job received all expected arguments.")
    finally:
        scheduler.remove(*job)
        if scheduler.present(*job):
            raise RuntimeError("The disposable job remains active.")
        print("The scheduler confirms removal.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", required=True, choices=("cron", "windows", "launchd"))
    parser.add_argument("--isolated-user", action="store_true",
                        help="Confirm that this account is disposable and has no crontab.")
    args = parser.parse_args()
    if args.backend == "cron":
        if not args.isolated_user:
            parser.error("Cron requires a disposable account. Supply --isolated-user only there.")
        table = subprocess.run(["crontab", "-l"], capture_output=True,
                               env={**os.environ, "LC_ALL": "C"})
        if table.returncode != 1 or b"no crontab for " not in table.stderr:
            parser.error("Cron requires an account without an existing crontab.")
    with tempfile.TemporaryDirectory(dir=HERE, prefix="reminder check ") as name:
        verify(Path(name), args.backend)


if __name__ == "__main__":
    main()
