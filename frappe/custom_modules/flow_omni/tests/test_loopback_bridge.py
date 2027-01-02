"""Frappe-free unit tests for the loopback bridge's bind/retry behaviour.

Only one gunicorn worker can hold the bridge port. These tests pin the contract
the other workers rely on: a failed bind leaves no permanent "started" state,
retries are rate limited, and the port is taken over once its owner exits.
Run outside a site:

	python3 frappe/custom_modules/flow_omni/tests/test_loopback_bridge.py -v
"""

import http.client
import importlib.util
import socket
import sys
import threading
import time
import types
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

# Loaded by path: the module only touches frappe inside ensure_bridge, which tests
# supply through sys.modules, so neither a site nor the frappe package is needed.
_MODULE_PATH = Path(__file__).resolve().parents[1] / "loopback_bridge.py"


def _load_bridge():
	spec = importlib.util.spec_from_file_location("flow_omni_loopback_bridge", _MODULE_PATH)
	module = importlib.util.module_from_spec(spec)
	sys.modules[spec.name] = module  # ThreadingHTTPServer resolves the handler module by name
	spec.loader.exec_module(module)
	return module


try:
	loopback_bridge = _load_bridge()
except ImportError:  # pragma: no cover - requests missing
	loopback_bridge = None

_RealServer = getattr(loopback_bridge, "_ReuseServer", None)


def _free_port() -> int:
	with socket.socket() as probe:
		probe.bind((loopback_bridge.BRIDGE_HOST, 0))
		return probe.getsockname()[1]


@contextmanager
def _owner(port: int):
	"""Another worker that holds the port: a listening socket, as gunicorn's owner has."""
	srv = socket.socket()
	srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
	srv.bind((loopback_bridge.BRIDGE_HOST, port))
	srv.listen(1)
	try:
		yield srv
	finally:
		srv.close()


class _CountingServer:
	"""Factory over the real server: binds for real (so it fails like gunicorn's losers do)
	and counts every attempt, failed or not."""

	attempts = 0
	bound: list = []

	def __new__(cls, address, handler):
		cls.attempts += 1
		srv = _RealServer(address, handler)
		cls.bound.append(srv)
		return srv


class _FakeServer:
	"""Stands in for a bound server without opening a socket."""

	def __init__(self):
		self.serve_forever_calls = 0
		self.closed = False
		self._stop = threading.Event()

	def serve_forever(self):
		self.serve_forever_calls += 1
		self._stop.wait()

	def server_close(self):
		self.closed = True
		self._stop.set()


def _fake_frappe(site: str, port: int) -> types.ModuleType:
	stub = types.ModuleType("frappe")
	stub.local = types.SimpleNamespace(site=site)
	stub.conf = {"webserver_port": port}
	return stub


@unittest.skipIf(loopback_bridge is None, "requests absent")
class TestBridgeRetry(unittest.TestCase):
	def setUp(self):
		self.port = _free_port()
		self.clock = [1000.0]
		_CountingServer.attempts = 0
		_CountingServer.bound.clear()
		self.enterContext(mock.patch.object(loopback_bridge, "BRIDGE_PORT", self.port))
		self.enterContext(mock.patch.object(loopback_bridge, "_monotonic", lambda: self.clock[0]))
		self.enterContext(mock.patch.object(loopback_bridge, "_SERVER", None))
		self.enterContext(mock.patch.object(loopback_bridge, "_NEXT_RETRY", 0.0))
		self.enterContext(mock.patch.object(loopback_bridge, "RETRY_INTERVAL", 10.0))
		self.enterContext(mock.patch.dict(sys.modules, {"frappe": _fake_frappe("dev.local", 8001)}))

	def tearDown(self):
		srv, loopback_bridge._SERVER = loopback_bridge._SERVER, None
		if srv is not None:
			if isinstance(srv, loopback_bridge._ReuseServer):
				srv.shutdown()
			srv.server_close()
		for thread in threading.enumerate():
			if thread.name == "flow-omni-bridge":
				thread.join(timeout=5)

	def _assert_answers_404(self):
		conn = http.client.HTTPConnection(loopback_bridge.BRIDGE_HOST, self.port, timeout=5)
		conn.request("GET", "/not-the-api")
		self.assertEqual(conn.getresponse().status, 404)
		conn.close()

	# --- the worker that owns the port -------------------------------------

	def test_binds_once_and_serves(self):
		with mock.patch.object(loopback_bridge, "_ReuseServer", _CountingServer):
			loopback_bridge.ensure_bridge()
			self.assertTrue(loopback_bridge.bridge_running())
			srv = loopback_bridge._SERVER
			self.assertEqual(srv.server_address, (loopback_bridge.BRIDGE_HOST, self.port))

			loopback_bridge.ensure_bridge()
			loopback_bridge.ensure_bridge()
		self.assertEqual(_CountingServer.attempts, 1, "a bound worker must not bind again")
		self.assertIs(loopback_bridge._SERVER, srv)
		self._assert_answers_404()

	def test_targets_the_site_and_web_port_of_its_worker(self):
		loopback_bridge.ensure_bridge()
		self.assertEqual(loopback_bridge._TARGET_SITE, "dev.local")
		self.assertEqual(loopback_bridge._TARGET_PORT, 8001)

	# --- the workers that lost the race ------------------------------------

	def test_failed_bind_leaves_no_started_state(self):
		with _owner(self.port):
			loopback_bridge.ensure_bridge()
			self.assertFalse(loopback_bridge.bridge_running())

	def test_failed_worker_retries_at_most_once_per_interval(self):
		with mock.patch.object(loopback_bridge, "_ReuseServer", _CountingServer), _owner(self.port):
			for _ in range(25):
				loopback_bridge.ensure_bridge()
			self.assertEqual(_CountingServer.attempts, 1, "25 calls within 10s = one bind attempt")
			self.assertEqual(loopback_bridge._NEXT_RETRY, self.clock[0] + 10.0)
			self.assertFalse(loopback_bridge.bridge_running())

			self.clock[0] += 9.9
			loopback_bridge.ensure_bridge()
			self.assertEqual(_CountingServer.attempts, 1, "still inside the interval")

			self.clock[0] += 0.2
			loopback_bridge.ensure_bridge()
			self.assertEqual(_CountingServer.attempts, 2, "a retry after the interval")
			self.assertEqual(loopback_bridge._NEXT_RETRY, self.clock[0] + 10.0)

	def test_failed_worker_takes_over_when_the_owner_exits(self):
		with _owner(self.port):
			loopback_bridge.ensure_bridge()
			self.assertFalse(loopback_bridge.bridge_running())

		# Too soon: still throttled.
		loopback_bridge.ensure_bridge()
		self.assertFalse(loopback_bridge.bridge_running())

		self.clock[0] += loopback_bridge.RETRY_INTERVAL
		loopback_bridge.ensure_bridge()
		self.assertTrue(loopback_bridge.bridge_running(), "the freed port must be taken over")
		self._assert_answers_404()

	# --- the owner's own server going away ---------------------------------

	def test_dead_server_thread_clears_the_state(self):
		"""serve_forever ending means the port is gone: the next call must bind again."""
		fake = _FakeServer()
		with mock.patch.object(loopback_bridge, "_SERVER", fake):
			thread = threading.Thread(target=loopback_bridge._serve, args=(fake,))
			thread.start()
			fake.server_close()
			thread.join(timeout=5)
			self.assertFalse(thread.is_alive())
			self.assertIsNone(loopback_bridge._SERVER)

	def test_a_replaced_server_is_not_cleared_by_an_old_thread(self):
		"""A thread from an earlier server must not unset a newer one that bound meanwhile."""
		old, new = _FakeServer(), _FakeServer()
		with mock.patch.object(loopback_bridge, "_SERVER", new):
			thread = threading.Thread(target=loopback_bridge._serve, args=(old,))
			thread.start()
			old.server_close()
			thread.join(timeout=5)
			self.assertIs(loopback_bridge._SERVER, new)

	def test_real_server_thread_is_started(self):
		with mock.patch.object(loopback_bridge, "_ReuseServer", lambda *a: _FakeServer()):
			loopback_bridge.ensure_bridge()
			fake = loopback_bridge._SERVER
			deadline = time.monotonic() + 5
			while fake.serve_forever_calls == 0 and time.monotonic() < deadline:
				time.sleep(0.01)
		self.assertEqual(fake.serve_forever_calls, 1)
		self.assertEqual(
			[t.name for t in threading.enumerate() if t.name == "flow-omni-bridge"],
			["flow-omni-bridge"],
		)


if __name__ == "__main__":
	unittest.main(verbosity=2)
