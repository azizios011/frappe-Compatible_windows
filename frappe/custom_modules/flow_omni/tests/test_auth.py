"""Frappe-free unit tests for the router's authentication hook and its one-time switch.

Keyless loopback access now defaults to off: the Flow daemon must authenticate with
the Router API Key. These tests pin that contract, and that the switch which turns
the setting off on existing sites runs once and never again.
Run outside a site:

	python3 frappe/custom_modules/flow_omni/tests/test_auth.py -v
"""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

_PACKAGE = Path(__file__).resolve().parents[1]


def _load(name: str, filename: str):
	spec = importlib.util.spec_from_file_location(name, _PACKAGE / filename)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


class _Flags(dict):
	__getattr__ = dict.get
	__setattr__ = dict.__setitem__


def _frappe(*, path: str, ip: str, authorization: str, user: str = "Guest", enabled: int = 1, allow: int = 0):
	"""The slice of frappe the auth hook touches, as it looks mid-request."""
	stub = types.ModuleType("frappe")
	stub.local = types.SimpleNamespace(request=types.SimpleNamespace(path=path, remote_addr=ip))
	stub.session = types.SimpleNamespace(user=user)
	stub.flags = _Flags()
	stub.calls = []
	stub.db = types.SimpleNamespace(exists=lambda *a, **k: True)
	stub.get_request_header = lambda name, default="": authorization if name == "Authorization" else default
	stub.set_user = lambda new: (stub.calls.append(("set_user", new)), setattr(stub.session, "user", new))

	settings = types.SimpleNamespace(
		enabled=enabled,
		allow_local_no_auth=allow,
		get_password=lambda fieldname, raise_exception=False: "fo-secret-key",
	)
	stub.get_single = lambda doctype: settings
	return stub


class TestOmniBearerAuth(unittest.TestCase):
	def _request(self, **kwargs):
		"""Run the hook for one request over a stub frappe. The hook binds `frappe` at import,
		so it is loaded with the stub already in sys.modules."""
		self._frappe = _frappe(**kwargs)
		self.enterContext(mock.patch.dict(sys.modules, {"frappe": self._frappe}))
		auth = _load("flow_omni_auth", "auth.py")
		auth.validate_omni_bearer()
		return self._frappe

	def test_valid_key_authenticates_with_loopback_access_off(self):
		frappe = self._request(path="/flow-omni/v1/chat/completions", ip="127.0.0.1", authorization="Bearer fo-secret-key")
		self.assertEqual(frappe.session.user, "Administrator")
		self.assertTrue(frappe.flags.flow_omni_authenticated)
		self.assertTrue(frappe.flags.ignore_csrf)

	def test_valid_key_authenticates_from_any_address(self):
		frappe = self._request(path="/flow-omni/v1/models", ip="10.0.0.7", authorization="Bearer fo-secret-key")
		self.assertEqual(frappe.session.user, "Administrator")

	def test_no_key_on_loopback_stays_guest_when_off(self):
		frappe = self._request(path="/flow-omni/v1/chat/completions", ip="127.0.0.1", authorization="")
		self.assertEqual(frappe.session.user, "Guest")
		self.assertNotIn("flow_omni_authenticated", frappe.flags)

	def test_wrong_key_on_loopback_stays_guest_when_off(self):
		frappe = self._request(path="/flow-omni/v1/chat/completions", ip="127.0.0.1", authorization="Bearer fo-other")
		self.assertEqual(frappe.session.user, "Guest")
		self.assertNotIn("flow_omni_authenticated", frappe.flags)

	def test_no_key_on_loopback_is_admitted_only_when_explicitly_on(self):
		frappe = self._request(path="/flow-omni/v1/chat/completions", ip="127.0.0.1", authorization="", allow=1)
		self.assertEqual(frappe.session.user, "Administrator")

	def test_no_key_off_loopback_stays_guest_even_when_on(self):
		frappe = self._request(path="/flow-omni/v1/chat/completions", ip="192.168.1.9", authorization="", allow=1)
		self.assertEqual(frappe.session.user, "Guest")

	def test_other_paths_and_signed_in_users_are_untouched(self):
		frappe = self._request(path="/app/user", ip="127.0.0.1", authorization="")
		self.assertEqual(frappe.session.user, "Guest")
		frappe = self._request(path="/flow-omni/v1/models", ip="127.0.0.1", authorization="", user="someone@example.com")
		self.assertEqual(frappe.session.user, "someone@example.com")
		self.assertNotIn("flow_omni_authenticated", frappe.flags)


class TestDisableLoopbackNoAuth(unittest.TestCase):
	def setUp(self):
		catalog = types.ModuleType("frappe.custom_modules.flow_omni.free_catalog")
		catalog.PROVIDER_PRESETS = []
		utils = types.ModuleType("frappe.utils")
		utils.cint = lambda value: int(value or 0)
		self.frappe = types.ModuleType("frappe")
		self.frappe.utils = utils
		writes, patch_log, value = [], [], [1]
		self.writes, self.frappe.patch_log, self.value = writes, patch_log, value
		self.logged = False  # whether Patch Log already holds the switch

		def exists(doctype, filters=None):
			return self.logged if doctype == "Patch Log" else True

		def log_patch(doc, **kwargs):
			patch_log.append(doc["patch"])
			self.logged = True

		self.frappe.db = types.SimpleNamespace(
			exists=exists,
			get_single_value=lambda doctype, field: value[0],
			set_single_value=lambda doctype, field, v, **k: (writes.append((doctype, field, v)), value.__setitem__(0, v)),
		)
		self.frappe.get_doc = lambda doc: types.SimpleNamespace(insert=lambda **kwargs: log_patch(doc, **kwargs))

		def get_single(doctype):
			setattr(get_single, "calls", getattr(get_single, "calls", 0) + 1)
			return types.SimpleNamespace(get_password=lambda *a, **k: "", default_combo="free-auto")

		self.frappe.get_single = get_single
		self.enterContext(
			mock.patch.dict(
				sys.modules,
				{
					"frappe": self.frappe,
					"frappe.utils": utils,
					"frappe.custom_modules.flow_omni.free_catalog": catalog,
				},
			)
		)
		self.setup = _load("flow_omni_setup", "setup.py")

	def test_existing_site_is_switched_off_once(self):
		self.setup.disable_loopback_no_auth()
		self.assertEqual(self.writes, [("Flow Omni Settings", "allow_local_no_auth", 0)])
		self.assertEqual(self.frappe.patch_log, [self.setup.LOOPBACK_NO_AUTH_PATCH])

	def test_never_runs_a_second_time(self):
		self.setup.disable_loopback_no_auth()
		# An administrator turned it back on from the dashboard: that choice stands.
		self.value[0] = 1
		self.setup.disable_loopback_no_auth()
		self.assertEqual(len(self.writes), 1)
		self.assertEqual(len(self.frappe.patch_log), 1)
		self.assertEqual(self.value[0], 1)

	def test_site_already_off_is_left_alone_but_marked_done(self):
		self.value[0] = 0
		self.setup.disable_loopback_no_auth()
		self.assertEqual(self.writes, [])
		self.assertEqual(self.frappe.patch_log, [self.setup.LOOPBACK_NO_AUTH_PATCH])

	def test_after_migrate_runs_the_switch(self):
		steps = []
		with mock.patch.multiple(
			self.setup,
			clear_module_map_cache=lambda: steps.append("cache"),
			seed_providers=lambda: steps.append("providers"),
			seed_combos=lambda: steps.append("combos"),
			disable_loopback_no_auth=lambda: steps.append("switch"),
			ensure_settings=lambda: steps.append("settings"),
			sync_flow_bridge_provider=lambda: steps.append("sync"),
			ensure_default_flow_models=lambda: steps.append("models"),
		), mock.patch.dict(sys.modules, {"frappe.custom_modules.flow_omni.loopback_bridge": types.ModuleType("x")}):
			sys.modules["frappe.custom_modules.flow_omni.loopback_bridge"].ensure_bridge = lambda: steps.append("bridge")
			self.setup.after_migrate()
		self.assertEqual(steps, ["cache", "bridge", "providers", "combos", "switch", "settings", "sync", "models"])


if __name__ == "__main__":
	unittest.main(verbosity=2)
