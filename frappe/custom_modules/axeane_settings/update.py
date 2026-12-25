# Copyright (c) 2026, Frappe Technologies and contributors
# For license information, please see license.txt

"""Axeane update helpers.

Whitelisted entry points (System Manager only):
  - check_for_updates: read-only git ls-remote comparison for every bench app
  - run_update: start (or join) a detached `bench update --reset` process
  - get_update_status: poll the status/log of the current or last update

Status and logs live under `<bench>/logs/` so they survive a worker/web restart.
The subprocess itself runs in update_runner.py in its own session, so an update
is not killed when bench restarts its own services.
"""

from __future__ import annotations

import fcntl
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import frappe
from frappe import _

STATUS_FILENAME = "axeane_update_status.json"
LOG_FILENAME = "axeane_update.log"
LOCK_FILENAME = "axeane_update.lock"
RUNNER_FILENAME = "update_runner.py"

_CHECK_TIMEOUT = 20
_LOG_TAIL_BYTES = 64 * 1024
_LOG_TAIL_CHARS = 12000
_START_GRACE_SECONDS = 30

_URL_RE = re.compile(r"https?://\S+")


def _bench_path() -> Path:
    return Path(frappe.utils.get_bench_path()).resolve()


def _home_dir() -> Path:
    try:
        return Path(pwd.getpwuid(os.getuid()).pw_dir)
    except Exception:
        return Path.home()


def _status_file(bench_path: Path) -> Path:
    return bench_path / "logs" / STATUS_FILENAME


def _log_file(bench_path: Path) -> Path:
    return bench_path / "logs" / LOG_FILENAME


def _version_key(path: Path) -> tuple:
    return tuple(int(part) for part in re.findall(r"\d+", path.parent.name))


def _command_env() -> dict[str, str]:
    """Environment for git/bench subprocesses.

    Bench workers inherit a minimal supervisor environment (no HOME, no nvm
    path), so rebuild PATH with the user's tools and point HOME/USER at the
    bench user.
    """
    env = os.environ.copy()
    try:
        pw = pwd.getpwuid(os.getuid())
        home = Path(pw.pw_dir)
        user = pw.pw_name
    except Exception:
        home = _home_dir()
        user = env.get("USER") or ""

    path_parts: list[str] = [str(home / ".local" / "bin")]
    nvm_versions = home / ".nvm" / "versions" / "node"
    if nvm_versions.is_dir():
        node_bins = sorted(
            (path / "bin" for path in nvm_versions.iterdir() if (path / "bin").is_dir()),
            key=_version_key,
            reverse=True,
        )
        path_parts.extend(str(path) for path in node_bins)

    for part in [
        "/usr/local/sbin",
        "/usr/local/bin",
        "/usr/sbin",
        "/usr/bin",
        "/sbin",
        "/bin",
    ]:
        if part not in path_parts:
            path_parts.append(part)

    for part in env.get("PATH", "").split(os.pathsep):
        if part and part not in path_parts:
            path_parts.append(part)

    env["PATH"] = os.pathsep.join(path_parts)
    env["HOME"] = str(home)
    if user:
        env["USER"] = user
        env["LOGNAME"] = user
    env.setdefault("LANG", "C.UTF-8")
    env["LC_ALL"] = env.get("LC_ALL") or "C.UTF-8"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _clean_error(value: object) -> str:
    text = value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value or "")
    text = _URL_RE.sub("<remote>", text)
    text = " ".join(text.split())
    return text[:300]


def _git(app_dir: Path, *args: str, timeout: int = _CHECK_TIMEOUT) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(app_dir),
        env=_command_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _bench_apps(bench_path: Path) -> list[tuple[str, Path]]:
    apps = []
    apps_txt = bench_path / "sites" / "apps.txt"
    if apps_txt.is_file():
        apps = [
            line.strip()
            for line in apps_txt.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    else:
        apps_dir = bench_path / "apps"
        if apps_dir.is_dir():
            apps = sorted(path.name for path in apps_dir.iterdir() if path.is_dir())

    excluded = set()
    excluded_txt = bench_path / "sites" / "excluded_apps.txt"
    if excluded_txt.is_file():
        excluded = {
            line.strip()
            for line in excluded_txt.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }

    result = []
    seen = set()
    for app in apps:
        if app in seen or app in excluded:
            continue
        app_dir = bench_path / "apps" / app
        if not (app_dir / ".git").exists():
            continue
        seen.add(app)
        result.append((app, app_dir))
    return result


def _remote_branch(app_dir: Path, branch: str) -> tuple[str, str]:
    remote = _git(app_dir, "config", "--get", f"branch.{branch}.remote")
    remotes = _git(app_dir, "remote").stdout.split()
    remote_name = remote.stdout.strip() if remote.returncode == 0 else ""
    if not remote_name or remote_name not in remotes:
        if "upstream" in remotes:
            remote_name = "upstream"
        elif "origin" in remotes:
            remote_name = "origin"
        elif remotes:
            remote_name = remotes[0]
        else:
            remote_name = ""

    merge = _git(app_dir, "config", "--get", f"branch.{branch}.merge")
    merge_ref = merge.stdout.strip() if merge.returncode == 0 else ""
    if merge_ref.startswith("refs/heads/"):
        remote_branch = merge_ref[len("refs/heads/") :]
    else:
        remote_branch = branch
    return remote_name, remote_branch


def _check_app(app: str, app_dir: Path) -> dict:
    result = {
        "app": app,
        "branch": "",
        "remote": "",
        "remote_branch": "",
        "current_commit": "",
        "remote_commit": "",
        "status": "up_to_date",
        "update_available": False,
        "dirty": False,
        "error": "",
    }
    try:
        branch_proc = _git(app_dir, "symbolic-ref", "--quiet", "--short", "HEAD")
        branch = branch_proc.stdout.strip()
        if branch_proc.returncode != 0 or not branch:
            raise RuntimeError(_("HEAD détaché (aucune branche active)"))
        result["branch"] = branch

        local_proc = _git(app_dir, "rev-parse", "HEAD")
        if local_proc.returncode != 0 or not local_proc.stdout.strip():
            raise RuntimeError(_clean_error(local_proc.stderr) or _("Commit local introuvable"))
        local_sha = local_proc.stdout.strip()
        result["current_commit"] = local_sha[:10]

        dirty_proc = _git(app_dir, "status", "--porcelain", "--untracked-files=no")
        result["dirty"] = dirty_proc.returncode == 0 and bool(dirty_proc.stdout.strip())

        remote_name, remote_branch = _remote_branch(app_dir, branch)
        result["remote"] = remote_name
        result["remote_branch"] = remote_branch if remote_branch != branch else ""
        if not remote_name:
            raise RuntimeError(_("Aucun dépôt distant configuré"))

        ls_remote = _git(
            app_dir,
            "ls-remote",
            "--exit-code",
            remote_name,
            f"refs/heads/{remote_branch}",
        )
        if ls_remote.returncode != 0:
            message = _clean_error(ls_remote.stderr) or _clean_error(ls_remote.stdout)
            raise RuntimeError(message or _("git ls-remote a échoué ({0})").format(ls_remote.returncode))

        line = next((row for row in ls_remote.stdout.splitlines() if row.strip()), "")
        if not line:
            raise RuntimeError(
                _("Référence distante introuvable: {0}/{1}").format(remote_name, remote_branch)
            )
        remote_sha = line.split()[0]
        result["remote_commit"] = remote_sha[:10]
        if remote_sha == local_sha:
            result["status"] = "up_to_date"
        else:
            result["status"] = "update_available"
            result["update_available"] = True
    except subprocess.TimeoutExpired:
        result["status"] = "error"
        result["error"] = _("Délai dépassé lors de la vérification du dépôt distant")
    except Exception as error:
        result["status"] = "error"
        result["error"] = _clean_error(error) or _("Erreur de vérification")
    return result


def _pid_alive(pid: object) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _read_status(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_status(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp_path, path)


def _load_status(bench_path: Path) -> dict:
    status_path = _status_file(bench_path)
    status = _read_status(status_path)
    if status.get("state") != "running":
        return status

    pid = status.get("pid")
    if pid:
        if not _pid_alive(pid):
            # The runner may be about to write its final state; read once more
            # before declaring it dead.
            time.sleep(0.2)
            status = _read_status(status_path)
            if status.get("state") == "running" and not _pid_alive(status.get("pid")):
                status.update(
                    {
                        "state": "failed",
                        "finished_at": time.time(),
                        "returncode": None,
                        "error": status.get("error")
                        or _("Le processus de mise à jour s'est arrêté de manière inattendue."),
                    }
                )
                _write_status(status_path, status)
    else:
        try:
            started_at = float(status.get("started_at") or 0)
        except (TypeError, ValueError):
            started_at = 0
        if started_at and time.time() - started_at > _START_GRACE_SECONDS:
            status.update(
                {
                    "state": "failed",
                    "finished_at": time.time(),
                    "returncode": None,
                    "error": status.get("error") or _("Le processus de mise à jour n'a pas démarré."),
                }
            )
            _write_status(status_path, status)
    return status


def _log_tail(path: Path) -> tuple[str, bool]:
    try:
        size = path.stat().st_size
        with path.open("rb") as log_file:
            truncated = size > _LOG_TAIL_BYTES
            if truncated:
                log_file.seek(size - _LOG_TAIL_BYTES)
            data = log_file.read().decode("utf-8", "replace")
    except OSError:
        return "", False
    if len(data) > _LOG_TAIL_CHARS:
        data = data[-_LOG_TAIL_CHARS:]
        truncated = True
    return data, truncated


def _status_payload(bench_path: Path, status: dict) -> dict:
    log, truncated = _log_tail(_log_file(bench_path))
    payload = dict(status)
    payload["log"] = log
    payload["log_truncated"] = truncated
    payload["server_time"] = time.time()
    return payload


def _find_bench_executable(bench_path: Path) -> str:
    candidates = [
        _home_dir() / ".local" / "bin" / "bench",
        bench_path / "env" / "bin" / "bench",
    ]
    which = shutil.which("bench", path=_command_env().get("PATH"))
    if which:
        candidates.append(Path(which))
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    frappe.throw(_("Exécutable bench introuvable."))


@frappe.whitelist()
def check_for_updates() -> dict:
    """Compare each bench app's HEAD with its upstream fork branch.

    Read-only: uses `git ls-remote`, never fetches or modifies the working tree.
    """
    frappe.only_for("System Manager")
    bench_path = _bench_path()
    apps = _bench_apps(bench_path)
    results = []
    if apps:
        with ThreadPoolExecutor(max_workers=min(4, len(apps))) as executor:
            futures = [executor.submit(_check_app, app, app_dir) for app, app_dir in apps]
            results = [future.result() for future in futures]

    updates = sum(1 for row in results if row.get("update_available"))
    errors = sum(1 for row in results if row.get("status") == "error")
    dirty_apps = [row["app"] for row in results if row.get("dirty")]
    return {
        "apps": results,
        "updates_available": updates,
        "errors": errors,
        "dirty_apps": dirty_apps,
        "checked_at": time.time(),
    }


@frappe.whitelist()
def get_update_status() -> dict:
    """Status + log tail of the current or last update."""
    frappe.only_for("System Manager")
    bench_path = _bench_path()
    status = _load_status(bench_path)
    if not status:
        return {
            "state": "idle",
            "log": "",
            "log_truncated": False,
            "server_time": time.time(),
        }
    return _status_payload(bench_path, status)


@frappe.whitelist()
def run_update() -> dict:
    """Start the bench `run update` workflow (`bench update --reset`) detached.

    If an update is already running, return its status instead of starting a
    second one.
    """
    frappe.only_for("System Manager")
    bench_path = _bench_path()
    logs_dir = bench_path / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    status_path = _status_file(bench_path)
    log_path = _log_file(bench_path)
    lock_path = logs_dir / LOCK_FILENAME

    with lock_path.open("a+") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        current = _load_status(bench_path)
        if current.get("state") == "running":
            return _status_payload(bench_path, current)

        bench_executable = _find_bench_executable(bench_path)
        started_at = time.time()
        initial = {
            "state": "running",
            "started_at": started_at,
            "started_by": frappe.session.user,
            "pid": None,
            "returncode": None,
            "finished_at": None,
            "error": "",
            "restart_skipped": False,
        }
        try:
            log_path.write_text("", encoding="utf-8")
        except OSError as error:
            frappe.throw(_("Impossible d'initialiser le journal de mise à jour: {0}").format(error))
        _write_status(status_path, initial)

        runner = Path(__file__).with_name(RUNNER_FILENAME)
        command = [
            sys.executable,
            str(runner),
            "--status-file",
            str(status_path),
            "--log-file",
            str(log_path),
            "--started-at",
            str(started_at),
            "--started-by",
            frappe.session.user,
            "--",
            bench_executable,
            "update",
            "--reset",
        ]
        try:
            process = subprocess.Popen(
                command,
                cwd=str(bench_path),
                env=_command_env(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            )
        except Exception as error:
            failed = dict(
                initial,
                state="failed",
                finished_at=time.time(),
                error=_clean_error(error) or _("Impossible de démarrer la mise à jour."),
            )
            _write_status(status_path, failed)
            return _status_payload(bench_path, failed)

        initial["pid"] = process.pid

    return _status_payload(bench_path, initial)
