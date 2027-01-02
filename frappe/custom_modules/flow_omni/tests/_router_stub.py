"""Shared pieces of the Frappe-free router tests: a stub frappe, a loader that binds
router.py / setup.py to it, and a stand-in for requests.post.

router.py does `from frappe.custom_modules.flow_omni.free_catalog import ...` and
`import frappe`: loaded without the aliases below, both resolve through whichever
frappe is installed rather than the files under test.
"""

import importlib.util
import sys
import types
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

_PACKAGE = Path(__file__).resolve().parents[1]


def load(name: str, filename: str):
	spec = importlib.util.spec_from_file_location(name, _PACKAGE / filename)
	module = importlib.util.module_from_spec(spec)
	sys.modules[name] = module
	spec.loader.exec_module(module)
	return module


free_catalog = load("flow_omni_free_catalog", "free_catalog.py")
CATALOG_ALIAS = "frappe.custom_modules.flow_omni.free_catalog"
SETUP_ALIAS = "frappe.custom_modules.flow_omni.setup"


def frappe_stub():
	"""The slice of frappe the router touches for one chat completion."""
	stub = types.ModuleType("frappe")
	stub.utils = types.SimpleNamespace(now_datetime=lambda: "now", today=lambda: "2027-01-02", cint=lambda v: int(v or 0))
	stub.calls = []
	stub.local = types.SimpleNamespace(site="dev.local")
	stub.session = types.SimpleNamespace(user="Administrator")
	stub.cache = types.SimpleNamespace(get_value=lambda *a, **k: None, set_value=lambda *a, **k: None, delete_value=lambda *a, **k: None)
	stub.db = types.SimpleNamespace(
		exists=lambda doctype, name=None: name != "Patch Log",
		get_single_value=lambda *a: 0,  # log_requests off
		set_value=lambda *a, **k: stub.calls.append(("set_value",) + a),
		commit=lambda: stub.calls.append(("commit",)),
	)
	conf = {"enabled": 1, "daily_request_limit": 0, "daily_token_limit": 0, "cooldown_seconds": 60, "max_retries": 3, "request_timeout": 120}
	stub.get_single = lambda doctype: types.SimpleNamespace(**conf)
	stub.get_doc = lambda doctype, name=None, doc=None: types.SimpleNamespace(
		name=name,
		enabled=1,
		daily_request_limit=0,
		daily_token_limit=0,
		base_url=f"https://{name}.example/v1",
		auth_type="api_key",
		get_password=lambda field, raise_exception=False: f"key-{name}",
		insert=lambda **k: None,
	) if name else types.SimpleNamespace(insert=lambda **k: None)
	return stub


@contextmanager
def over_frappe(stub):
	"""Load router.py and setup.py over `stub`. Yields (router, docs) where every doc a
	test has inserted through stub.get_doc(...).insert() lands in `docs`."""
	docs = []
	get_doc = stub.get_doc

	def recording(doctype, name=None, doc=None):
		record = types.SimpleNamespace(insert=lambda **k: docs.append(doctype))
		return types.SimpleNamespace(**{**vars(get_doc(doctype, name, doc)), "insert": record.insert})

	stub.get_doc = recording
	with mock.patch.dict(sys.modules, {"frappe": stub, "frappe.utils": stub.utils, CATALOG_ALIAS: free_catalog}):
		router = load("flow_omni_router", "router.py")
		with mock.patch.dict(sys.modules, {SETUP_ALIAS: load("flow_omni_setup", "setup.py")}):
			yield router, docs
	stub.get_doc = get_doc


def image_part():
	return {"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="}}


def targets(*pairs):
	return [{"provider": p, "model_id": m, "weight": 1, "enabled": True} for p, m in pairs]


def history():
	"""A tool-calling transcript whose assistant call carries no thought signature."""
	return [
		{"role": "system", "content": "sys"},
		{"role": "user", "content": "extract"},
		{
			"role": "assistant",
			"content": None,
			"tool_calls": [
				{"id": "call_1", "type": "function", "function": {"name": "get_facturation_document", "arguments": '{"name": "FA-0001"}'}}
			],
		},
		{"role": "tool", "tool_call_id": "call_1", "content": "{}"},
		{"role": "assistant", "content": "done"},
	]


class Upstream:
	"""Stands in for requests.post: records each body it is posted and answers 200."""

	def __init__(self):
		self.bodies = []

	def __call__(self, url, headers=None, json=None, stream=False, timeout=None):
		self.bodies.append({"url": url, "json": json, "headers": headers})
		return types.SimpleNamespace(
			status_code=200,
			headers={},
			text='{"id": "x", "choices": [{"message": {"role": "assistant", "content": "ok"}}], "usage": {}}',
		)


def quiet_router(testcase, router, upstream):
	"""Patch what handle_chat_completions touches besides the code under test."""
	testcase.enterContext(mock.patch.object(router, "requests", types.SimpleNamespace(post=upstream, RequestException=RuntimeError)))
	testcase.enterContext(mock.patch.object(router, "_mark_provider_status", lambda *a, **k: None))
	testcase.enterContext(mock.patch.object(router.uuid, "uuid4", return_value=types.SimpleNamespace(hex="0" * 32)))


def resolve_to(testcase, router, candidates):
	testcase.enterContext(mock.patch.object(router, "resolve_candidates", lambda model, settings: ("combo", candidates)))
