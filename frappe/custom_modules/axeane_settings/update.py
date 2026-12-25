# Copyright (c) 2026, Frappe Technologies and contributors
# For license information, please see license.txt

"""Axeane update helpers.

Whitelisted entry points (System Manager only):
  - check_for_updates: fetch upstream refs (no working-tree change) and list
    incoming commits per bench app, using saved Update Settings PAT when present
  - run_update: start (or join) a detached `bench update --reset` process
  - get_update_status: poll the status/log of the current or last update

Status and logs live under `<bench>/logs/` so they survive a worker/web restart.
The subprocess itself runs in update_runner.py in its own session, so an update
is not killed when bench restarts its own services.
"""

from __future__ import annotations

import base64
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

_CHECK_TIMEOUT = 25
_MAX_COMMITS_LISTED = 50
_LOG_TAIL_BYTES = 64 * 1024
_LOG_TAIL_CHARS = 12000
_START_GRACE_SECONDS = 30

_COMMIT_REC_SEP = "\x1e"
_COMMIT_FLD_SEP = "\x1f"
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


def _saved_credentials() -> tuple[str, str]:
	from frappe.custom_modules.axeane_settings.doctype.update_settings.update_settings import (
		get_saved_credentials,
	)

	return get_saved_credentials()


def _command_env(github_pat: str = "") -> dict[str, str]:
	"""Environment for git/bench subprocesses.

	Bench workers inherit a minimal supervisor environment (no HOME, no nvm
	path), so rebuild PATH with the user's tools and point HOME/USER at the
	bench user. Optional GitHub PAT is injected via GIT_CONFIG_* in memory only.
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

	pat = (github_pat or "").strip()
	if pat:
		token_b64 = base64.b64encode(f"x-access-token:{pat}".encode("utf-8")).decode("ascii")
		try:
			count = int(env.get("GIT_CONFIG_COUNT") or 0)
		except ValueError:
			count = 0
		env[f"GIT_CONFIG_KEY_{count}"] = "http.https://github.com/.extraHeader"
		env[f"GIT_CONFIG_VALUE_{count}"] = f"Authorization: Basic {token_b64}"
		env["GIT_CONFIG_COUNT"] = str(count + 1)

	return env


def _clean_error(value: object, secrets: list[str] | None = None) -> str:
	text = value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value or "")
	if secrets:
		for secret in secrets:
			if secret and len(secret) >= 3:
				text = text.replace(secret, "***")
	text = _URL_RE.sub("<remote>", text)
	text = " ".join(text.split())
	return text[:300]


def _git(
	app_dir: Path,
	*args: str,
	timeout: int = _CHECK_TIMEOUT,
	github_pat: str = "",
) -> subprocess.CompletedProcess:
	return subprocess.run(
		["git", *args],
		cwd=str(app_dir),
		env=_command_env(github_pat),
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


def _parse_commits(raw: str) -> list[dict]:
	commits = []
	for chunk in raw.split(_COMMIT_REC_SEP):
		if not chunk.strip():
			continue
		parts = chunk.split(_COMMIT_FLD_SEP, 5)
		if len(parts) < 5:
			continue
		sha, short_sha, author, date, subject = (p.strip() for p in parts[:5])
		body = parts[5].strip() if len(parts) > 5 else ""
		commits.append(
			{
				"sha": sha,
				"short_sha": short_sha,
				"author": author,
				"date": date,
				"subject": subject,
				"body": body,
			}
		)
	return commits


def _check_app(app: str, app_dir: Path, github_pat: str = "") -> dict:
	secrets = [github_pat] if github_pat else []
	result = {
		"app": app,
		"branch": "",
		"remote": "",
		"remote_branch": "",
		"current_commit": "",
		"remote_commit": "",
		"commits_ahead": 0,
		"commits": [],
		"commits_truncated": False,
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
			raise RuntimeError(_clean_error(local_proc.stderr, secrets) or _("Commit local introuvable"))
		local_sha = local_proc.stdout.strip()
		result["current_commit"] = local_sha[:10]

		dirty_proc = _git(app_dir, "status", "--porcelain", "--untracked-files=no")
		result["dirty"] = dirty_proc.returncode == 0 and bool(dirty_proc.stdout.strip())

		remote_name, remote_branch = _remote_branch(app_dir, branch)
		result["remote"] = remote_name
		result["remote_branch"] = remote_branch if remote_branch != branch else ""
		if not remote_name:
			raise RuntimeError(_("Aucun dépôt distant configuré"))

		# Fetch the single target branch into FETCH_HEAD (never modifies working tree or HEAD).
		fetch_proc = _git(
			app_dir,
			"fetch",
			"--quiet",
			"--no-tags",
			remote_name,
			f"refs/heads/{remote_branch}",
			github_pat=github_pat,
		)
		if fetch_proc.returncode != 0:
			# Fallback to ls-remote so we still report whether HEAD differs.
			ls_remote = _git(
				app_dir,
				"ls-remote",
				"--exit-code",
				remote_name,
				f"refs/heads/{remote_branch}",
				github_pat=github_pat,
			)
			if ls_remote.returncode != 0:
				message = _clean_error(fetch_proc.stderr, secrets) or _clean_error(ls_remote.stderr, secrets)
				raise RuntimeError(message or _("Impossible de contacter le dépôt distant"))
			line = next((row for row in ls_remote.stdout.splitlines() if row.strip()), "")
			remote_sha = line.split()[0] if line else ""
			result["remote_commit"] = remote_sha[:10]
			if remote_sha and remote_sha != local_sha:
				result["status"] = "update_available"
				result["update_available"] = True
				result["commits_ahead"] = 1
			return result

		remote_proc = _git(app_dir, "rev-parse", "FETCH_HEAD")
		remote_sha = remote_proc.stdout.strip() if remote_proc.returncode == 0 else ""
		if not remote_sha:
			raise RuntimeError(
				_("Référence distante introuvable: {0}/{1}").format(remote_name, remote_branch)
			)
		result["remote_commit"] = remote_sha[:10]

		if remote_sha == local_sha:
			result["status"] = "up_to_date"
			return result

		count_proc = _git(app_dir, "rev-list", "--count", "HEAD..FETCH_HEAD")
		commits_ahead = int(count_proc.stdout.strip()) if count_proc.returncode == 0 and count_proc.stdout.strip().isdigit() else 0

		log_format = f"{_COMMIT_REC_SEP}%H{_COMMIT_FLD_SEP}%h{_COMMIT_FLD_SEP}%an{_COMMIT_FLD_SEP}%ad{_COMMIT_FLD_SEP}%s{_COMMIT_FLD_SEP}%b"
		log_proc = _git(
			app_dir,
			"log",
			"--no-color",
			f"-n{_MAX_COMMITS_LISTED}",
			"--date=short",
			f"--format={log_format}",
			"HEAD..FETCH_HEAD",
		)
		commits = _parse_commits(log_proc.stdout) if log_proc.returncode == 0 else []

		result["commits_ahead"] = commits_ahead
		result["commits"] = commits
		result["commits_truncated"] = commits_ahead > len(commits)
		result["status"] = "update_available"
		result["update_available"] = True
	except subprocess.TimeoutExpired:
		result["status"] = "error"
		result["error"] = _("Délai dépassé lors de la vérification du dépôt distant")
	except Exception as error:
		result["status"] = "error"
		result["error"] = _clean_error(error, secrets) or _("Erreur de vérification")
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
	"""Compare each bench app's HEAD with its upstream fork branch by commits.

	Never modifies the working tree or HEAD; returns incoming commit details
	plus boolean flags indicating whether credentials are saved in Update Settings.
	"""
	frappe.only_for("System Manager")
	bench_path = _bench_path()
	apps = _bench_apps(bench_path)
	saved_pat, saved_sudo = _saved_credentials()

	results = []
	if apps:
		with ThreadPoolExecutor(max_workers=min(4, len(apps))) as executor:
			futures = [executor.submit(_check_app, app, app_dir, saved_pat) for app, app_dir in apps]
			results = [future.result() for future in futures]

	updates = sum(1 for row in results if row.get("update_available"))
	total_commits = sum(int(row.get("commits_ahead") or 0) for row in results if row.get("update_available"))
	errors = sum(1 for row in results if row.get("status") == "error")
	dirty_apps = [row["app"] for row in results if row.get("dirty")]
	return {
		"apps": results,
		"updates_available": updates,
		"total_commits": total_commits,
		"errors": errors,
		"dirty_apps": dirty_apps,
		"has_github_pat": bool(saved_pat),
		"has_sudo_password": bool(saved_sudo),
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


@frappe.whitelist(methods=["POST"])
def run_update(github_pat: str = "", sudo_password: str = "") -> dict:
	"""Start the bench `run update` workflow (`bench update --reset`) detached.

	Uses explicit credentials if supplied; otherwise falls back to encrypted
	credentials saved in Update Settings. Never persists secrets to logs or status.
	"""
	frappe.only_for("System Manager")
	bench_path = _bench_path()
	logs_dir = bench_path / "logs"
	logs_dir.mkdir(parents=True, exist_ok=True)
	status_path = _status_file(bench_path)
	log_path = _log_file(bench_path)
	lock_path = logs_dir / LOCK_FILENAME

	saved_pat, saved_sudo = _saved_credentials()
	resolved_pat = (github_pat or "").strip() or saved_pat
	resolved_sudo = sudo_password if sudo_password else saved_sudo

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
		secrets_payload = json.dumps(
			{
				"github_pat": resolved_pat,
				"sudo_password": resolved_sudo,
			}
		)
		try:
			process = subprocess.Popen(
				command,
				cwd=str(bench_path),
				env=_command_env(),
				stdin=subprocess.PIPE,
				stdout=subprocess.DEVNULL,
				stderr=subprocess.DEVNULL,
				start_new_session=True,
				close_fds=True,
			)
			if process.stdin is not None:
				try:
					process.stdin.write(secrets_payload.encode("utf-8"))
				finally:
					process.stdin.close()
		except Exception as error:
			failed = dict(
				initial,
				state="failed",
				finished_at=time.time(),
				error=_clean_error(error, [resolved_pat, resolved_sudo])
				or _("Impossible de démarrer la mise à jour."),
			)
			_write_status(status_path, failed)
			return _status_payload(bench_path, failed)

		initial["pid"] = process.pid

	return _status_payload(bench_path, initial)
