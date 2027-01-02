"""Frappe-free unit tests for the Gemini thought signatures the router adds.

Gemini 3 refuses a history whose assistant tool calls carry no thought_signature,
which is what a call made by another provider looks like. For provider "gemini" the
router adds `extra_content.google.thought_signature` to every unsigned call, and
must leave the caller's payload as it was.
Run outside a site:

	python3 frappe/custom_modules/flow_omni/tests/test_router_gemini.py -v
"""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _router_stub as stubs  # noqa: E402  (the tests directory is not a package on sys.path)

SKIP = "skip_thought_signature_validator"


class TestGeminiThoughtSignatures(unittest.TestCase):
	def setUp(self):
		self.router, _ = self.enterContext(stubs.over_frappe(stubs.frappe_stub()))
		self.history = stubs.history()

	def _signed_call(self, payload):
		out = self.router.with_gemini_thought_signatures(payload)
		return out["messages"][2]["tool_calls"][0]

	def test_every_assistant_tool_call_gets_a_signature(self):
		signed = self._signed_call({"model": "m", "messages": self.history})
		self.assertEqual(signed["extra_content"], {"google": {"thought_signature": SKIP}})
		self.assertEqual(signed["function"], self.history[2]["tool_calls"][0]["function"], "the call itself is preserved")

	def test_original_payload_is_not_mutated(self):
		payload = {"model": "m", "messages": self.history}
		before = copy.deepcopy(payload)
		self.router.with_gemini_thought_signatures(payload)
		self.assertEqual(payload, before)
		self.assertNotIn("extra_content", self.history[2]["tool_calls"][0])

	def test_a_call_that_already_has_a_signature_is_left_alone(self):
		for existing in ({"extra_content": {"google": {"thought_signature": "real-sig"}}}, {"thought_signature": "real-sig"}):
			with self.subTest(existing=existing):
				signed_call = {**self.history[2]["tool_calls"][0], **existing}
				messages = [{"role": "assistant", "tool_calls": [signed_call]}]
				out = self.router.with_gemini_thought_signatures({"messages": messages})
				self.assertIs(out["messages"][0], messages[0], "nothing to change: the message is reused")

	def test_other_extra_content_and_google_keys_are_preserved(self):
		call = {**self.history[2]["tool_calls"][0], "extra_content": {"anthropic": {"x": 1}, "google": {"other": 2}}}
		signed = self.router.with_gemini_thought_signatures({"messages": [{"role": "assistant", "tool_calls": [call]}]})["messages"][0]["tool_calls"][0]
		self.assertEqual(signed["extra_content"], {"anthropic": {"x": 1}, "google": {"other": 2, "thought_signature": SKIP}})
		self.assertEqual(call["extra_content"], {"anthropic": {"x": 1}, "google": {"other": 2}}, "the original call is untouched")

	def test_messages_without_unsigned_tool_calls_are_reused(self):
		messages = [
			{"role": "assistant", "content": "plain"},
			{"role": "user", "content": [{"type": "text", "text": "x"}, stubs.image_part()]},
			{"role": "tool", "tool_call_id": "c", "content": "r"},
			{"role": "assistant", "tool_calls": []},
		]
		out = self.router.with_gemini_thought_signatures({"messages": messages})
		self.assertTrue(all(out["messages"][i] is messages[i] for i in range(len(messages))))

	def test_only_unsigned_calls_are_copied_within_a_message(self):
		signed_call = {**self.history[2]["tool_calls"][0], "id": "kept", "extra_content": {"google": {"thought_signature": "real"}}}
		messages = [{"role": "assistant", "tool_calls": [signed_call, self.history[2]["tool_calls"][0]]}]
		out = self.router.with_gemini_thought_signatures({"messages": messages})
		self.assertIs(out["messages"][0]["tool_calls"][0], signed_call)
		self.assertIn("extra_content", out["messages"][0]["tool_calls"][1])

	def test_payload_without_messages_is_returned_as_is(self):
		payload = {"model": "m"}
		self.assertIs(self.router.with_gemini_thought_signatures(payload), payload)


class TestPostedUpstream(unittest.TestCase):
	def test_posted_to_gemini_but_not_to_other_providers(self):
		for provider in ("gemini", "groq"):
			with self.subTest(provider=provider):
				upstream = stubs.Upstream()
				with stubs.over_frappe(stubs.frappe_stub()) as (router, _docs):
					stubs.quiet_router(self, router, upstream)
					stubs.resolve_to(self, router, stubs.targets((provider, "some-model")))
					payload = {"model": "combo", "messages": stubs.history()}
					resp = router.handle_chat_completions(payload)
				self.assertEqual(resp.status_code, 200)
				posted_call = upstream.bodies[0]["json"]["messages"][2]["tool_calls"][0]
				if provider == "gemini":
					self.assertEqual(posted_call["extra_content"]["google"]["thought_signature"], SKIP)
				else:
					self.assertNotIn("extra_content", posted_call)
				self.assertNotIn("extra_content", payload["messages"][2]["tool_calls"][0], "caller's payload intact")


if __name__ == "__main__":
	unittest.main(verbosity=2)
