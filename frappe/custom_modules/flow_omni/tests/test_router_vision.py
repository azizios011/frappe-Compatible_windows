"""Frappe-free unit tests for the router's image routing.

A request that carries an image must only reach targets on the explicit vision
allowlist, and must fail with a clear error when none qualifies.
Run outside a site:

	python3 frappe/custom_modules/flow_omni/tests/test_router_vision.py -v
"""

import json
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _router_stub as stubs  # noqa: E402  (the tests directory is not a package on sys.path)

free_catalog = stubs.free_catalog


class TestVisionAllowlist(unittest.TestCase):
	def test_supports_vision_is_an_exact_allowlist_match(self):
		self.assertTrue(free_catalog.supports_vision("gemini", "gemini-2.5-flash"))
		self.assertTrue(free_catalog.supports_vision(" Gemini ", " gemini-2.5-flash "), "keys are trimmed and case-folded")
		self.assertFalse(free_catalog.supports_vision("gemini", "gemini-2.5-pro"), "not listed: text-only by default")
		self.assertFalse(free_catalog.supports_vision("groq", "llama-3.3-70b-versatile"))
		self.assertFalse(free_catalog.supports_vision("gemini", "gemini-2.5-flash-lite-preview"), "no prefix matching")
		self.assertFalse(free_catalog.supports_vision("", ""))

	def test_allowlist_names_real_providers(self):
		presets = {p["provider_key"] for p in free_catalog.PROVIDER_PRESETS}
		catalog = {row["provider"] for row in free_catalog.FREE_MODEL_CATALOG}
		for provider, _model in free_catalog.VISION_MODEL_ALLOWLIST:
			with self.subTest(provider=provider):
				self.assertIn(provider, presets | catalog)

	def test_free_vision_combo_only_lists_vision_targets(self):
		stub = stubs.frappe_stub()
		with stubs.over_frappe(stub) as (_router, docs):
			stub.db.exists = lambda doctype, name=None: doctype == "DocType"  # DocTypes exist, no combo yet
			sys.modules[stubs.SETUP_ALIAS].seed_combos()
		[combo] = [d for d in docs if d["combo_name"] == "free-vision"]
		self.assertEqual(combo["enabled"], 1)
		self.assertEqual(combo["auto_fallback_free"], 0, "falling back to a text combo would only be filtered again")
		targets = json.loads(combo["targets_json"])
		self.assertGreaterEqual(len(targets), 2)
		for target in targets:
			with self.subTest(target=target):
				self.assertTrue(free_catalog.supports_vision(target["provider"], target["model_id"]))
				self.assertTrue(free_catalog.is_free_model(target["provider"], target["model_id"]), "free-vision stays free")


class TestVisionHelpers(unittest.TestCase):
	def setUp(self):
		self.router, _ = self.enterContext(stubs.over_frappe(stubs.frappe_stub()))

	def test_messages_have_images(self):
		r = self.router.messages_have_images
		self.assertFalse(r(None))
		self.assertFalse(r([]))
		self.assertFalse(r([{"role": "user", "content": "hi"}]))
		self.assertFalse(r([{"role": "user", "content": [{"type": "text", "text": "hi"}]}]))
		self.assertFalse(r([{"role": "user", "content": [{"type": "image", "image_url": "x"}]}]), "only image_url parts count")
		self.assertTrue(r([{"role": "user", "content": [{"type": "text", "text": "hi"}, stubs.image_part()]}]))
		self.assertTrue(r([{"role": "user", "content": "earlier"}, {"role": "user", "content": [stubs.image_part()]}]))
		self.assertTrue(r([{"role": "tool", "tool_call_id": "c1", "content": [stubs.image_part()]}]), "a later turn counts too")

	def test_keep_vision_targets_keeps_order_and_drops_text_only(self):
		targets = stubs.targets(
			("groq", "llama-3.3-70b-versatile"),
			("gemini", "gemini-2.5-flash"),
			("openrouter", "liquid/lfm-3-1.7b:free"),
			("openrouter", "google/gemma-4-31b-it:free"),
		)
		self.assertEqual(
			[(t["provider"], t["model_id"]) for t in self.router.keep_vision_targets(targets)],
			[("gemini", "gemini-2.5-flash"), ("openrouter", "google/gemma-4-31b-it:free")],
		)
		self.assertEqual(len(targets), 4, "input is not modified")


class TestImageRouting(unittest.TestCase):
	def setUp(self):
		self.router, _ = self.enterContext(stubs.over_frappe(stubs.frappe_stub()))
		self.upstream = stubs.Upstream()
		stubs.quiet_router(self, self.router, self.upstream)

	def _run(self, payload, candidates):
		stubs.resolve_to(self, self.router, candidates or stubs.targets(("gemini", "gemini-2.5-flash")))
		return self.router.handle_chat_completions(payload)

	def test_image_request_without_vision_target_is_a_clear_400(self):
		candidates = stubs.targets(("groq", "llama-3.3-70b-versatile"), ("cerebras", "llama3.1-8b"), ("mistral", "mistral-small-latest"))
		resp = self._run({"model": "free-auto", "messages": [{"role": "user", "content": [stubs.image_part()]}]}, candidates)
		self.assertEqual(resp.status_code, 400)
		body = json.loads(resp.get_data(as_text=True))
		self.assertEqual(body["error"]["type"], "no_vision_candidates")
		for part in ("images", "groq/llama-3.3-70b-versatile", "cerebras/llama3.1-8b", "mistral/mistral-small-latest", "free-vision"):
			with self.subTest(part=part):
				self.assertIn(part, body["error"]["message"])
		self.assertEqual(self.upstream.bodies, [], "nothing is posted upstream")

	def test_image_request_only_reaches_vision_targets(self):
		candidates = stubs.targets(
			("groq", "llama-3.3-70b-versatile"),
			("gemini", "gemini-2.5-flash"),
			("openrouter", "liquid/lfm-3-1.7b:free"),
			("openrouter", "google/gemma-4-31b-it:free"),
		)
		payload = {"model": "free-auto", "messages": [{"role": "user", "content": [{"type": "text", "text": "read"}, stubs.image_part()]}]}
		resp = self._run(payload, candidates)
		self.assertEqual(resp.status_code, 200)
		self.assertEqual(resp.headers["X-Flow-Omni-Provider"], "gemini/gemini-2.5-flash")
		self.assertEqual(len(self.upstream.bodies), 1, "the first vision target answered: no text-only attempt")
		posted = self.upstream.bodies[0]["json"]
		self.assertEqual(posted["model"], "gemini-2.5-flash")
		self.assertEqual(posted["messages"], payload["messages"], "the image part travels intact")

	def test_image_request_falls_over_to_the_next_vision_target(self):
		candidates = stubs.targets(("gemini", "gemini-2.5-flash"), ("gemini", "gemini-2.0-flash-lite"), ("groq", "llama-3.3-70b-versatile"))
		post = self.upstream

		def flaky(url, **kwargs):
			if kwargs["json"]["model"] == "gemini-2.5-flash":
				post.bodies.append({"url": url, "json": kwargs["json"]})
				return types.SimpleNamespace(status_code=429, headers={}, text="rate limited")
			return post(url, **kwargs)

		self.enterContext(mock.patch.object(self.router, "requests", types.SimpleNamespace(post=flaky, RequestException=RuntimeError)))
		resp = self._run({"model": "free-vision", "messages": [{"role": "user", "content": [stubs.image_part()]}]}, candidates)
		self.assertEqual(resp.status_code, 200)
		self.assertEqual(resp.headers["X-Flow-Omni-Provider"], "gemini/gemini-2.0-flash-lite")
		self.assertEqual([b["json"]["model"] for b in post.bodies], ["gemini-2.5-flash", "gemini-2.0-flash-lite"])

	def test_text_request_still_considers_every_target(self):
		candidates = stubs.targets(("groq", "llama-3.3-70b-versatile"), ("gemini", "gemini-2.5-flash"))
		resp = self._run({"model": "free-auto", "messages": [{"role": "user", "content": "hello"}]}, candidates)
		self.assertEqual(resp.status_code, 200)
		self.assertEqual(resp.headers["X-Flow-Omni-Provider"], "groq/llama-3.3-70b-versatile")


if __name__ == "__main__":
	unittest.main(verbosity=2)
