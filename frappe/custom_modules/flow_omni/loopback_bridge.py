"""Lightweight loopback HTTP/SSE bridge for Flow daemon -> Frappe /flow-omni/v1.

`flow_harness` connects to `127.0.0.1` without an `X-Frappe-Site-Name` header.
When the Frappe site name is e.g. `dev.local` (and not `127.0.0.1`), gunicorn returns
`404: 127.0.0.1 does not exist`. This tiny stdlib bridge listens on `127.0.0.1:8765`
(only one worker binds; the others retry later, so one takes over when the owner exits)
and forwards `/flow-omni/v1/*` to `127.0.0.1:<webserver_port>` with the exact `Host` and
`X-Frappe-Site-Name` headers.
"""

from __future__ import annotations

import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 8765
# A worker that could not bind waits at least this long before trying again.
RETRY_INTERVAL = 10.0

_LOCK = threading.Lock()
# The server this process owns, or None: it is bound or it is not, there is no
# "started" state to get stuck in.
_SERVER: ThreadingHTTPServer | None = None
_NEXT_RETRY = 0.0
_TARGET_SITE = ""
_TARGET_PORT = 8000


def _monotonic() -> float:
	return time.monotonic()


def _resolve_default_site() -> str:
	import frappe

	site = getattr(getattr(frappe, "local", None), "site", None)
	if site:
		return site
	conf = getattr(frappe, "conf", None) or {}
	return conf.get("default_site") or os.environ.get("FRAPPE_SITE") or ""


class _BridgeHandler(BaseHTTPRequestHandler):
	protocol_version = "HTTP/1.1"

	def log_message(self, format, *args):
		return

	def _forward(self):
		path = self.path or "/"
		if not path.startswith("/flow-omni/v1/"):
			self.send_response(404)
			self.send_header("Content-Length", "0")
			self.end_headers()
			return

		content_len = int(self.headers.get("Content-Length") or 0)
		body = self.rfile.read(content_len) if content_len > 0 else None

		fwd_headers = {}
		for k, v in self.headers.items():
			kl = k.lower()
			if kl in ("host", "content-length", "connection", "transfer-encoding"):
				continue
			fwd_headers[k] = v
		if _TARGET_SITE:
			fwd_headers["Host"] = _TARGET_SITE
			fwd_headers["X-Frappe-Site-Name"] = _TARGET_SITE

		target_url = f"http://127.0.0.1:{_TARGET_PORT}{path}"
		try:
			upstream = requests.request(
				method=self.command,
				url=target_url,
				headers=fwd_headers,
				data=body,
				stream=True,
				timeout=(10, 180),
			)
		except requests.RequestException as exc:
			msg = str(exc).encode("utf-8", errors="ignore")
			self.send_response(502)
			self.send_header("Content-Type", "text/plain")
			self.send_header("Content-Length", str(len(msg)))
			self.end_headers()
			self.wfile.write(msg)
			return

		try:
			ct = upstream.headers.get("Content-Type", "application/json")
			is_sse = "text/event-stream" in ct.lower()
			self.send_response(upstream.status_code)
			self.send_header("Content-Type", ct)
			for hk in ("X-Flow-Omni-Provider", "Cache-Control"):
				if hv := upstream.headers.get(hk):
					self.send_header(hk, hv)

			if is_sse:
				self.send_header("Connection", "close")
				self.end_headers()
				for chunk in upstream.iter_content(chunk_size=None):
					if chunk:
						self.wfile.write(chunk)
						self.wfile.flush()
			else:
				payload = upstream.content
				self.send_header("Content-Length", str(len(payload)))
				self.end_headers()
				if payload:
					self.wfile.write(payload)
					self.wfile.flush()
		finally:
			upstream.close()

	def do_GET(self):
		self._forward()

	def do_POST(self):
		self._forward()


class _ReuseServer(ThreadingHTTPServer):
	allow_reuse_address = True
	daemon_threads = True


def bridge_running() -> bool:
	"""Whether this process owns the bound bridge port."""
	return _SERVER is not None


def _serve(srv: ThreadingHTTPServer) -> None:
	global _SERVER
	try:
		srv.serve_forever()
	finally:
		# The thread is gone, so the port is too: let the next call bind again.
		if _SERVER is srv:
			_SERVER = None
		srv.server_close()


def ensure_bridge() -> None:
	"""Start the loopback site-header bridge once per host (non-blocking, safe across workers).

	Only one gunicorn worker can hold BRIDGE_PORT. A worker whose bind fails does not
	remember a "started" state: on later calls it retries, at most once per RETRY_INTERVAL,
	so it takes the port over when the worker that owns it exits.
	"""
	global _SERVER, _TARGET_SITE, _TARGET_PORT, _NEXT_RETRY
	if _SERVER is not None or _monotonic() < _NEXT_RETRY:
		return

	import frappe

	site = _resolve_default_site()
	if site:
		_TARGET_SITE = site
	_TARGET_PORT = int((getattr(frappe, "conf", None) or {}).get("webserver_port") or 8000)

	with _LOCK:
		if _SERVER is not None or _monotonic() < _NEXT_RETRY:
			return
		try:
			srv = _ReuseServer((BRIDGE_HOST, BRIDGE_PORT), _BridgeHandler)
		except OSError:
			# Another gunicorn worker already bound BRIDGE_PORT (expected)
			_NEXT_RETRY = _monotonic() + RETRY_INTERVAL
			return
		_SERVER = srv

	threading.Thread(target=_serve, args=(srv,), name="flow-omni-bridge", daemon=True).start()
