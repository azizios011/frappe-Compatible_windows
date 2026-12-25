#!/usr/bin/env python3
"""Detached runner for the Axeane update button.

Spawned by frappe.custom_modules.axeane_settings.update.run_update with the
fixed `bench update --reset` command. It streams the output to the log file and
writes the final state to the status JSON, so the update survives web/worker
restarts. Only the Python standard library is imported on purpose.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path


def read_status(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_status(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp_path, path)


def supervisor_restart_available(env: dict) -> bool:
    """Whether `bench update` will be able to restart the bench processes."""
    if not shutil.which("supervisorctl", path=env.get("PATH")):
        return False

    commands = [["supervisorctl", "status"]]
    if shutil.which("sudo", path=env.get("PATH")):
        commands.append(["sudo", "-n", "supervisorctl", "status"])

    for command in commands:
        try:
            result = subprocess.run(
                command,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
            )
        except Exception:
            continue
        if result.returncode == 0:
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--status-file", required=True)
    parser.add_argument("--log-file", required=True)
    parser.add_argument("--started-at", type=float, default=0)
    parser.add_argument("--started-by", default="")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]

    status_path = Path(args.status_file)
    log_path = Path(args.log_file)
    status = read_status(status_path)
    status.update(
        {
            "state": "running",
            "started_at": args.started_at or time.time(),
            "started_by": args.started_by or status.get("started_by") or "",
            "pid": os.getpid(),
            "returncode": None,
            "finished_at": None,
            "error": "",
            "restart_skipped": False,
        }
    )
    write_status(status_path, status)

    if not command:
        status.update(
            {
                "state": "failed",
                "finished_at": time.time(),
                "error": "Commande de mise à jour absente.",
            }
        )
        write_status(status_path, status)
        return 2

    env = os.environ.copy()
    has_supervisorctl = bool(shutil.which("supervisorctl", path=env.get("PATH")))
    if has_supervisorctl and not supervisor_restart_available(env):
        # `bench update` calls supervisorctl at the very end to restart the
        # bench. If the bench user cannot talk to supervisor non-interactively,
        # bench would exit non-zero after pulling/building and leave the site
        # in maintenance mode. Skip only that restart step so everything else
        # completes cleanly.
        env["FRAPPE_DOCKER_BUILD"] = "1"
        status["restart_skipped"] = True
        write_status(status_path, status)

    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8", errors="replace") as log_file:
        if status.get("restart_skipped"):
            log_file.write(
                "[axeane] supervisor non accessible: redémarrage automatique ignoré.\n"
            )
            log_file.flush()
        try:
            process = subprocess.Popen(
                command,
                cwd=os.getcwd(),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
        except Exception as error:
            message = f"Impossible de démarrer la commande: {error}"
            log_file.write(message + "\n" + traceback.format_exc())
            log_file.flush()
            status.update(
                {
                    "state": "failed",
                    "finished_at": time.time(),
                    "returncode": None,
                    "error": message,
                }
            )
            write_status(status_path, status)
            return 1

        assert process.stdout is not None
        for line in process.stdout:
            log_file.write(line)
            log_file.flush()
        returncode = process.wait()

    status.update(
        {
            "state": "success" if returncode == 0 else "failed",
            "returncode": returncode,
            "finished_at": time.time(),
            "error": ""
            if returncode == 0
            else f"La commande de mise à jour a échoué (code {returncode}).",
        }
    )
    write_status(status_path, status)
    return returncode


if __name__ == "__main__":
    sys.exit(main())
