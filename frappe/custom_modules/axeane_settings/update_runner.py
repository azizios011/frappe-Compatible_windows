#!/usr/bin/env python3
"""Detached runner for the Axeane update button.

Spawned by frappe.custom_modules.axeane_settings.update.run_update with the
fixed `bench update --reset` command. Optional secrets (GitHub PAT and Linux
sudo password) arrive once over stdin as a single JSON line — never via CLI
arguments, status JSON, logs, or files on disk.

Only the Python standard library is imported on purpose.
"""

from __future__ import annotations

import argparse
import base64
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


def read_secrets_from_stdin() -> tuple[str, str]:
	"""Read optional JSON credentials line from stdin (empty when omitted)."""
	try:
		if sys.stdin is None or sys.stdin.closed or sys.stdin.isatty():
			return "", ""
		raw = sys.stdin.read()
		if not raw or not raw.strip():
			return "", ""
		payload = json.loads(raw)
		if not isinstance(payload, dict):
			return "", ""
		github_pat = str(payload.get("github_pat") or "").strip()
		sudo_password = str(payload.get("sudo_password") or "")
		return github_pat, sudo_password
	except Exception:
		return "", ""


def scrub(text: str, secrets: list[str]) -> str:
	"""Mask any secret values before writing output to logs or status JSON."""
	out = text
	for secret in secrets:
		if secret and len(secret) >= 3:
			out = out.replace(secret, "***")
	return out


def apply_github_pat(env: dict[str, str], github_pat: str, secrets: list[str]) -> None:
	"""Pass GitHub PAT via BENCH_GH_TOKEN (for bench gh_auth) and GIT_CONFIG_* in memory."""
	if not github_pat:
		return
	token_b64 = base64.b64encode(f"x-access-token:{github_pat}".encode("utf-8")).decode("ascii")
	header_value = f"Authorization: Basic {token_b64}"
	secrets.extend([github_pat, token_b64, header_value])

	env["BENCH_GH_TOKEN"] = github_pat
	try:
		count = int(env.get("GIT_CONFIG_COUNT") or 0)
	except ValueError:
		count = 0
	env[f"GIT_CONFIG_KEY_{count}"] = "http.https://github.com/.extraHeader"
	env[f"GIT_CONFIG_VALUE_{count}"] = header_value
	env["GIT_CONFIG_COUNT"] = str(count + 1)
	env["GIT_TERMINAL_PROMPT"] = "0"


def supervisor_restart_available(env: dict[str, str]) -> bool:
	"""Whether `bench update` can restart supervisor processes non-interactively."""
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


def validate_sudo_password(sudo_password: str, env: dict[str, str]) -> bool:
	"""Validate the Linux sudo password before modifying the bench."""
	if not sudo_password or not shutil.which("sudo", path=env.get("PATH")):
		return False
	try:
		result = subprocess.run(
			["sudo", "-S", "-p", "", "-k", "true"],
			env=env,
			input=f"{sudo_password}\n",
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
			text=True,
			timeout=15,
		)
		return result.returncode == 0
	except Exception:
		return False


def restart_supervisor_with_password(
	sudo_password: str, env: dict[str, str], log_file, secrets: list[str]
) -> bool:
	"""Restart supervisor processes for this bench using the provided sudo password."""
	if not shutil.which("supervisorctl", path=env.get("PATH")) or not shutil.which("sudo", path=env.get("PATH")):
		return False

	bench_name = os.path.basename(os.getcwd())
	log_file.write("[axeane] Redémarrage des services supervisor...\n")
	log_file.flush()

	# Discover groups belonging to this bench; fallback to `all` if none match.
	targets: list[str] = []
	try:
		status_proc = subprocess.run(
			["sudo", "-S", "-p", "", "supervisorctl", "status"],
			env=env,
			input=f"{sudo_password}\n",
			stdout=subprocess.PIPE,
			stderr=subprocess.PIPE,
			text=True,
			encoding="utf-8",
			errors="replace",
			timeout=20,
		)
		groups: list[str] = []
		prefix = f"{bench_name}-"
		for line in (status_proc.stdout or "").splitlines():
			name = line.split()[0] if line.split() else ""
			if ":" in name:
				group = name.split(":", 1)[0] + ":"
				if group.startswith(prefix) and group not in groups:
					groups.append(group)
		targets = groups
	except Exception:
		targets = []

	restart_cmd = ["sudo", "-S", "-p", "", "supervisorctl", "restart", *(targets or ["all"])]
	try:
		proc = subprocess.run(
			restart_cmd,
			env=env,
			input=f"{sudo_password}\n",
			stdout=subprocess.PIPE,
			stderr=subprocess.STDOUT,
			text=True,
			encoding="utf-8",
			errors="replace",
			timeout=120,
		)
		if proc.stdout:
			log_file.write(scrub(proc.stdout, secrets))
			if not proc.stdout.endswith("\n"):
				log_file.write("\n")
			log_file.flush()
		return proc.returncode == 0
	except Exception as error:
		log_file.write(scrub(f"[axeane] Échec du redémarrage supervisor: {error}\n", secrets))
		log_file.flush()
		return False


def main() -> int:
	github_pat, sudo_password = read_secrets_from_stdin()
	secrets: list[str] = [s for s in (github_pat, sudo_password) if s]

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
	apply_github_pat(env, github_pat, secrets)

	has_supervisorctl = bool(shutil.which("supervisorctl", path=env.get("PATH")))
	use_sudo_restart = False

	log_path.parent.mkdir(parents=True, exist_ok=True)
	with log_path.open("a", encoding="utf-8", errors="replace") as log_file:
		if github_pat:
			log_file.write("[axeane] Token GitHub (PAT) chargé en mémoire pour la mise à jour.\n")
			log_file.flush()

		if sudo_password:
			if not validate_sudo_password(sudo_password, env):
				message = "Mot de passe Linux (sudo) incorrect."
				log_file.write(f"[axeane] {message}\n")
				log_file.flush()
				status.update(
					{
						"state": "failed",
						"finished_at": time.time(),
						"returncode": 1,
						"error": message,
					}
				)
				write_status(status_path, status)
				return 1
			log_file.write("[axeane] Mot de passe Linux (sudo) vérifié.\n")
			log_file.flush()
			if has_supervisorctl:
				# Skip bench's interactive supervisorctl step; restart cleanly afterwards with sudo -S.
				env["FRAPPE_DOCKER_BUILD"] = "1"
				use_sudo_restart = True
		elif has_supervisorctl and not supervisor_restart_available(env):
			env["FRAPPE_DOCKER_BUILD"] = "1"
			status["restart_skipped"] = True
			write_status(status_path, status)
			log_file.write("[axeane] supervisor non accessible: redémarrage automatique ignoré.\n")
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
			message = scrub(f"Impossible de démarrer la commande: {error}", secrets)
			log_file.write(message + "\n" + scrub(traceback.format_exc(), secrets))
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
			log_file.write(scrub(line, secrets))
			log_file.flush()
		returncode = process.wait()

		if returncode == 0 and use_sudo_restart:
			restarted = restart_supervisor_with_password(sudo_password, env, log_file, secrets)
			if not restarted:
				status["restart_skipped"] = True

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
