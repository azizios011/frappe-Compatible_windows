"""OpenAI-compatible smart AI router with OmniRoute-inspired routing, fallback,
circuit-breaker cooldowns, quota enforcement, streaming SSE, and cost/savings logging.

Zero runtime dependency on OmniRoute.
"""

from __future__ import annotations

import json
import random
import time
import uuid
from typing import Any, Iterator

import requests
from werkzeug.wrappers import Response

import frappe
from frappe.utils import now_datetime, today

from frappe.custom_modules.flow_omni.free_catalog import estimate_paid_equivalent, is_free_model, supports_vision

COOLDOWN_KEY_PREFIX = "flow_omni:cooldown:"
RR_KEY_PREFIX = "flow_omni:rr:"


def _cooldown_key(provider: str, model_id: str) -> str:
	return f"{COOLDOWN_KEY_PREFIX}{provider}:{model_id}"


def _rr_key(combo_name: str) -> str:
	return f"{RR_KEY_PREFIX}{combo_name}"


def is_in_cooldown(provider: str, model_id: str) -> float:
	"""Return remaining cooldown seconds (0 if healthy)."""
	until = frappe.cache.get_value(_cooldown_key(provider, model_id))
	if not until:
		return 0.0
	rem = float(until) - time.time()
	if rem <= 0:
		frappe.cache.delete_value(_cooldown_key(provider, model_id))
		return 0.0
	return rem


def set_cooldown(provider: str, model_id: str, seconds: int, reason: str = "") -> None:
	ttl = max(5, int(seconds))
	until = time.time() + ttl
	frappe.cache.set_value(_cooldown_key(provider, model_id), until, expires_in_sec=ttl)
	frappe.cache.set_value(f"{_cooldown_key(provider, model_id)}:reason", reason[:240], expires_in_sec=ttl)


def clear_cooldown(provider: str | None = None, model_id: str | None = None) -> int:
	"""Clear cooldown for one target or all targets."""
	redis = frappe.cache
	if provider and model_id:
		redis.delete_value(_cooldown_key(provider, model_id))
		redis.delete_value(f"{_cooldown_key(provider, model_id)}:reason")
		return 1
	keys = redis.get_keys(f"{COOLDOWN_KEY_PREFIX}*") or []
	count = 0
	for k in keys:
		key_str = k.decode() if isinstance(k, bytes) else str(k)
		if provider and f":{provider}:" not in key_str:
			continue
		redis.delete_value(key_str)
		count += 1
	return count


def list_active_cooldowns() -> list[dict[str, Any]]:
	keys = frappe.cache.get_keys(f"{COOLDOWN_KEY_PREFIX}*") or []
	out = []
	now = time.time()
	for k in keys:
		key_str = k.decode() if isinstance(k, bytes) else str(k)
		if key_str.endswith(":reason"):
			continue
		# Strip Frappe site prefix if present
		idx = key_str.find(COOLDOWN_KEY_PREFIX)
		if idx == -1:
			continue
		suffix = key_str[idx + len(COOLDOWN_KEY_PREFIX) :]
		provider, _, model_id = suffix.partition(":")
		until = frappe.cache.get_value(_cooldown_key(provider, model_id))
		if not until:
			continue
		rem = round(float(until) - now, 1)
		if rem <= 0:
			continue
		reason = frappe.cache.get_value(f"{_cooldown_key(provider, model_id)}:reason") or ""
		out.append(
			{
				"provider": provider,
				"model_id": model_id,
				"remaining_seconds": rem,
				"reason": reason,
			}
		)
	return sorted(out, key=lambda x: -x["remaining_seconds"])


def _today_usage(provider: str | None = None) -> dict[str, int]:
	start = f"{today()} 00:00:00"
	if provider:
		rows = frappe.db.sql(
			"""
			SELECT COUNT(*) AS reqs, COALESCE(SUM(total_tokens), 0) AS tokens
			FROM `tabFlow Omni Log`
			WHERE creation >= %s AND status = 'ok' AND resolved_provider = %s
			""",
			(start, provider),
			as_dict=True,
		)
	else:
		rows = frappe.db.sql(
			"""
			SELECT COUNT(*) AS reqs, COALESCE(SUM(total_tokens), 0) AS tokens
			FROM `tabFlow Omni Log`
			WHERE creation >= %s AND status = 'ok'
			""",
			(start,),
			as_dict=True,
		)
	if not rows:
		return {"reqs": 0, "tokens": 0}
	return {"reqs": int(rows[0].reqs or 0), "tokens": int(rows[0].tokens or 0)}


def _provider_usable(provider_doc, check_quota: bool = True) -> tuple[bool, str]:
	if not provider_doc or not provider_doc.enabled:
		return False, "Provider disabled"
	if provider_doc.auth_type != "none" and not provider_doc.get_password("api_key", raise_exception=False):
		return False, "API key not configured"
	if check_quota:
		req_lim = int(provider_doc.daily_request_limit or 0)
		tok_lim = int(provider_doc.daily_token_limit or 0)
		if req_lim > 0 or tok_lim > 0:
			usage = _today_usage(provider_doc.name)
			if req_lim > 0 and usage["reqs"] >= req_lim:
				return False, "Daily request quota exceeded"
			if tok_lim > 0 and usage["tokens"] >= tok_lim:
				return False, "Daily token quota exceeded"
	return True, ""


def _order_targets(targets: list[dict[str, Any]], strategy: str, combo_name: str) -> list[dict[str, Any]]:
	if len(targets) <= 1:
		return list(targets)
	strat = (strategy or "priority").strip().lower()
	if strat in ("priority", "fill-first"):
		return list(targets)
	if strat == "random":
		shuffled = list(targets)
		random.shuffle(shuffled)
		return shuffled
	if strat == "round-robin":
		key = _rr_key(combo_name)
		idx = int(frappe.cache.get_value(key) or 0)
		frappe.cache.set_value(key, (idx + 1) % len(targets), expires_in_sec=86400)
		pos = idx % len(targets)
		return targets[pos:] + targets[:pos]
	if strat == "weighted":
		pool = list(targets)
		ordered: list[dict[str, Any]] = []
		while pool:
			weights = [max(1, int(t.get("weight") or 1)) for t in pool]
			chosen = random.choices(pool, weights=weights, k=1)[0]
			ordered.append(chosen)
			pool.remove(chosen)
		return ordered
	if strat == "least-used":
		counts: dict[str, int] = {}
		for t in targets:
			p = t["provider"]
			if p not in counts:
				counts[p] = _today_usage(p)["reqs"]
		return sorted(targets, key=lambda t: counts.get(t["provider"], 0))
	if strat == "cost-optimized":
		return sorted(targets, key=lambda t: (0 if is_free_model(t["provider"], t["model_id"]) else 1))
	return list(targets)


def resolve_candidates(requested_model: str, settings) -> tuple[str | None, list[dict[str, Any]]]:
	"""Resolve a requested model name (combo, direct provider/model, or omnirouter/...) into ordered targets."""
	clean = (requested_model or "").strip()
	if clean.startswith("omnirouter/"):
		clean = clean[len("omnirouter/") :]

	combo_name: str | None = None
	targets: list[dict[str, Any]] = []
	strategy = "priority"
	allow_fallback = bool(settings.auto_fallback_free)

	if frappe.db.exists("Flow Omni Combo", clean):
		combo_doc = frappe.get_doc("Flow Omni Combo", clean)
		if combo_doc.enabled:
			combo_name = combo_doc.name
			strategy = combo_doc.strategy or "priority"
			allow_fallback = allow_fallback or bool(combo_doc.auto_fallback_free)
			targets = [t for t in combo_doc.get_targets() if t.get("enabled", True) and t.get("provider") and t.get("model_id")]
			targets = _order_targets(targets, strategy, combo_name)
	elif "/" in clean:
		provider, _, model_id = clean.partition("/")
		provider = provider.strip().lower()
		model_id = model_id.strip()
		if provider and model_id:
			targets.append({"provider": provider, "model_id": model_id, "weight": 1, "enabled": True})

	# Append default fallback combo targets if enabled
	if allow_fallback and settings.default_combo and settings.default_combo != combo_name:
		if frappe.db.exists("Flow Omni Combo", settings.default_combo):
			fb_doc = frappe.get_doc("Flow Omni Combo", settings.default_combo)
			if fb_doc.enabled:
				seen = {(t["provider"], t["model_id"]) for t in targets}
				for t in _order_targets(fb_doc.get_targets(), fb_doc.strategy, fb_doc.name):
					pair = (t.get("provider"), t.get("model_id"))
					if t.get("enabled", True) and pair[0] and pair[1] and pair not in seen:
						targets.append(t)
						seen.add(pair)

	# Fall back to configured default combo if requested model wasn't found
	if not targets and settings.default_combo and frappe.db.exists("Flow Omni Combo", settings.default_combo):
		fb_doc = frappe.get_doc("Flow Omni Combo", settings.default_combo)
		combo_name = fb_doc.name
		targets = _order_targets(
			[t for t in fb_doc.get_targets() if t.get("enabled", True)],
			fb_doc.strategy,
			fb_doc.name,
		)

	return combo_name, targets


def messages_have_images(messages: list[dict[str, Any]] | None) -> bool:
	"""Whether any message carries an OpenAI-style `image_url` content part."""
	for message in messages or []:
		content = message.get("content") if isinstance(message, dict) else None
		if not isinstance(content, list):
			continue
		if any(isinstance(part, dict) and part.get("type") == "image_url" for part in content):
			return True
	return False


def keep_vision_targets(targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
	"""The targets that accept image input, in their order. A text-only upstream rejects
	an image request outright, which would cost the attempt and put it in cooldown."""
	return [t for t in targets if supports_vision(t["provider"], t["model_id"])]


GEMINI_SKIP_THOUGHT_SIGNATURE = "skip_thought_signature_validator"


def with_gemini_thought_signatures(payload: dict[str, Any]) -> dict[str, Any]:
	"""A copy of `payload` whose assistant tool_calls each carry a thought_signature.

	Gemini 3 refuses a tool call in the history that has none (MISSING_THOUGHT_SIGNATURE),
	such as one that another provider made earlier in a failover chain. Google's way around
	that is this literal signature in `extra_content.google`. A call that already has one is
	left alone, and so is the caller's payload.
	"""
	messages = payload.get("messages")
	if not isinstance(messages, list):
		return payload
	return {**payload, "messages": [_signed_message(message) for message in messages]}


def _signed_message(message: Any) -> Any:
	if not isinstance(message, dict) or message.get("role") != "assistant" or not isinstance(message.get("tool_calls"), list):
		return message
	tool_calls = []
	for call in message["tool_calls"]:
		if _has_thought_signature(call):
			tool_calls.append(call)
			continue
		extra = call.get("extra_content") if isinstance(call.get("extra_content"), dict) else {}
		google = extra.get("google") if isinstance(extra.get("google"), dict) else {}
		tool_calls.append(
			{
				**call,
				"extra_content": {
					**extra,
					"google": {**google, "thought_signature": GEMINI_SKIP_THOUGHT_SIGNATURE},
				},
			}
		)
	if all(signed is original for signed, original in zip(tool_calls, message["tool_calls"], strict=True)):
		return message
	return {**message, "tool_calls": tool_calls}


def _has_thought_signature(call: Any) -> bool:
	if not isinstance(call, dict):
		return True
	extra = call.get("extra_content")
	google = extra.get("google") if isinstance(extra, dict) else None
	if isinstance(google, dict) and google.get("thought_signature"):
		return True
	return bool(call.get("thought_signature"))


def _log_call(
	*,
	request_id: str,
	combo: str | None,
	requested_model: str,
	provider: str,
	model_id: str,
	status: str,
	http_status: int,
	attempt: int,
	latency_ms: int,
	prompt_tokens: int = 0,
	completion_tokens: int = 0,
	total_tokens: int = 0,
	error_message: str = "",
	source: str = "flow",
) -> None:
	try:
		if not frappe.db.get_single_value("Flow Omni Settings", "log_requests"):
			return
		is_free = 1 if is_free_model(provider, model_id) else 0
		if total_tokens == 0 and (prompt_tokens or completion_tokens):
			total_tokens = prompt_tokens + completion_tokens
		paid_equiv = estimate_paid_equivalent(prompt_tokens, completion_tokens)
		estimated_cost = 0.0 if is_free else paid_equiv
		saved_cost = paid_equiv if is_free else 0.0
		doc = frappe.get_doc(
			{
				"doctype": "Flow Omni Log",
				"request_id": request_id,
				"combo": combo or "",
				"requested_model": (requested_model or "")[:140],
				"resolved_provider": (provider or "")[:140],
				"resolved_model": (model_id or "")[:140],
				"status": status,
				"http_status": int(http_status or 0),
				"attempt": int(attempt),
				"latency_ms": int(latency_ms),
				"is_free": is_free,
				"prompt_tokens": int(prompt_tokens or 0),
				"completion_tokens": int(completion_tokens or 0),
				"total_tokens": int(total_tokens or 0),
				"estimated_cost": estimated_cost,
				"saved_cost": saved_cost,
				"user": frappe.session.user or "Administrator",
				"source": source,
				"error_message": (error_message or "")[:280],
			}
		)
		doc.insert(ignore_permissions=True)
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
	except Exception:
		frappe.logger("flow_omni").warning("Failed to record Flow Omni Log", exc_info=True)


def _mark_provider_status(provider_key: str, status: str, error: str = "") -> None:
	try:
		frappe.db.set_value(
			"Flow Omni Provider",
			provider_key,
			{
				"last_status": status,
				"last_error": (error or "")[:280],
				"last_checked_at": now_datetime(),
			},
			update_modified=False,
		)
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
	except Exception:
		pass


def _build_headers(provider_doc) -> dict[str, str]:
	headers = {"Content-Type": "application/json"}
	api_key = provider_doc.get_password("api_key", raise_exception=False) or ""
	if api_key and provider_doc.auth_type != "none":
		headers["Authorization"] = f"Bearer {api_key}"
	if provider_doc.name == "openrouter":
		headers["HTTP-Referer"] = frappe.utils.get_url() or "http://localhost"
		headers["X-Title"] = "Frappe Flow OmniRoute"
	return headers


def _estimate_messages_tokens(messages: list[dict[str, Any]]) -> int:
	total_chars = 0
	for m in messages or []:
		c = m.get("content", "")
		if isinstance(c, str):
			total_chars += len(c)
		elif isinstance(c, list):
			total_chars += sum(len(str(part.get("text", ""))) for part in c if isinstance(part, dict))
	return max(1, total_chars // 4)


def _retry_after_seconds(resp: requests.Response, base_cooldown: int) -> int:
	hdr = resp.headers.get("Retry-After")
	if hdr:
		try:
			return max(base_cooldown, min(3600, int(float(hdr))))
		except ValueError:
			pass
	return base_cooldown


def handle_models_request() -> Response:
	"""OpenAI-compatible GET /flow-omni/v1/models."""
	data: list[dict[str, Any]] = []
	now_ts = int(time.time())
	for combo in frappe.get_all(
		"Flow Omni Combo",
		filters={"enabled": 1},
		fields=["combo_name", "display_name"],
	):
		data.append(
			{
				"id": combo.combo_name,
				"object": "model",
				"created": now_ts,
				"owned_by": "omnirouter-combo",
			}
		)
	enabled_providers = {
		p.name
		for p in frappe.get_all("Flow Omni Provider", filters={"enabled": 1}, fields=["name"])
	}
	from frappe.custom_modules.flow_omni.free_catalog import FREE_MODEL_CATALOG

	for row in FREE_MODEL_CATALOG:
		if row["provider"] in enabled_providers:
			data.append(
				{
					"id": f"{row['provider']}/{row['model_id']}",
					"object": "model",
					"created": now_ts,
					"owned_by": row["provider"],
				}
			)
	return Response(
		json.dumps({"object": "list", "data": data}),
		status=200,
		mimetype="application/json",
	)


def handle_chat_completions(payload: dict[str, Any], source: str = "flow") -> Response:
	"""OpenAI-compatible POST /flow-omni/v1/chat/completions with full failover & streaming."""
	settings = frappe.get_single("Flow Omni Settings")
	if not settings.enabled:
		return Response(
			json.dumps({"error": {"message": "Flow Omni router is disabled.", "type": "router_disabled"}}),
			status=503,
			mimetype="application/json",
		)

	# Global daily quota check
	g_req = int(settings.daily_request_limit or 0)
	g_tok = int(settings.daily_token_limit or 0)
	if g_req > 0 or g_tok > 0:
		g_usage = _today_usage(None)
		if (g_req > 0 and g_usage["reqs"] >= g_req) or (g_tok > 0 and g_usage["tokens"] >= g_tok):
			return Response(
				json.dumps({"error": {"message": "Global daily quota limit reached.", "type": "quota_exceeded"}}),
				status=429,
				mimetype="application/json",
			)

	requested_model = str(payload.get("model") or "")
	combo_name, candidates = resolve_candidates(requested_model, settings)
	if not candidates:
		return Response(
			json.dumps(
				{
					"error": {
						"message": "No upstream provider/model configured. Add a free provider key in Flow Dashboard → Providers.",
						"type": "no_candidates",
					}
				}
			),
			status=503,
			mimetype="application/json",
		)

	if messages_have_images(payload.get("messages")):
		all_targets, candidates = candidates, keep_vision_targets(candidates)
		if not candidates:
			from frappe.custom_modules.flow_omni.setup import DEFAULT_VISION_COMBO

			skipped = ", ".join(f"{t['provider']}/{t['model_id']}" for t in all_targets[:5])
			return Response(
				json.dumps(
					{
						"error": {
							"message": (
								"This request carries images, but none of its targets accepts them "
								f"({skipped}). Pick a vision model or a combo such as '{DEFAULT_VISION_COMBO}'."
							),
							"type": "no_vision_candidates",
						}
					}
				),
				status=400,
				mimetype="application/json",
			)

	request_id = uuid.uuid4().hex[:12]
	base_cooldown = int(settings.cooldown_seconds or 60)
	max_attempts = max(1, min(len(candidates), int(settings.max_retries or 3) + 1))
	timeout = int(settings.request_timeout or 120)
	want_stream = bool(payload.get("stream"))
	est_prompt_tokens = _estimate_messages_tokens(payload.get("messages") or [])

	errors: list[str] = []
	attempt = 0

	for target in candidates:
		if attempt >= max_attempts:
			break
		provider_key = target["provider"]
		model_id = target["model_id"]

		if not frappe.db.exists("Flow Omni Provider", provider_key):
			continue
		if is_in_cooldown(provider_key, model_id) > 0:
			errors.append(f"{provider_key}/{model_id}: cooldown")
			continue

		provider_doc = frappe.get_doc("Flow Omni Provider", provider_key)
		usable, reason = _provider_usable(provider_doc)
		if not usable:
			errors.append(f"{provider_key}: {reason}")
			continue

		attempt += 1
		url = f"{provider_doc.base_url.rstrip('/')}/chat/completions"
		body = dict(payload)
		body["model"] = model_id
		if want_stream and "stream_options" not in body:
			body["stream_options"] = {"include_usage": True}
		if provider_key == "gemini":
			body = with_gemini_thought_signatures(body)

		headers = _build_headers(provider_doc)
		t0 = time.monotonic()

		try:
			resp = requests.post(
				url,
				headers=headers,
				json=body,
				stream=want_stream,
				timeout=(10, timeout),
			)
		except requests.RequestException as exc:
			latency_ms = int((time.monotonic() - t0) * 1000)
			msg = str(exc)[:240]
			set_cooldown(provider_key, model_id, base_cooldown, msg)
			_mark_provider_status(provider_key, "cooldown", msg)
			_log_call(
				request_id=request_id,
				combo=combo_name,
				requested_model=requested_model,
				provider=provider_key,
				model_id=model_id,
				status="fallback" if attempt < max_attempts else "error",
				http_status=0,
				attempt=attempt,
				latency_ms=latency_ms,
				error_message=msg,
				source=source,
			)
			errors.append(f"{provider_key}/{model_id}: {msg}")
			continue

		if resp.status_code >= 400:
			latency_ms = int((time.monotonic() - t0) * 1000)
			err_text = (resp.text or "")[:240]
			cd = _retry_after_seconds(resp, base_cooldown)
			if resp.status_code in (401, 403):
				cd = max(cd, 300)
			status_tag = "rate_limited" if resp.status_code == 429 else ("fallback" if attempt < max_attempts else "error")
			set_cooldown(provider_key, model_id, cd, f"HTTP {resp.status_code}: {err_text[:120]}")
			_mark_provider_status(provider_key, "cooldown" if resp.status_code == 429 else "error", err_text)
			_log_call(
				request_id=request_id,
				combo=combo_name,
				requested_model=requested_model,
				provider=provider_key,
				model_id=model_id,
				status=status_tag,
				http_status=resp.status_code,
				attempt=attempt,
				latency_ms=latency_ms,
				error_message=err_text,
				source=source,
			)
			errors.append(f"{provider_key}/{model_id}: HTTP {resp.status_code}")
			continue

		# Success!
		if want_stream:
			site_name = getattr(getattr(frappe, "local", None), "site", None)
			current_user = getattr(getattr(frappe, "session", None), "user", "Administrator")

			def sse_stream() -> Iterator[bytes]:
				prompt_tok = est_prompt_tokens
				comp_tok = 0
				tot_tok = 0
				char_count = 0
				try:
					for line in resp.iter_lines(chunk_size=1, decode_unicode=False):
						if not line:
							yield b"\n"
							continue
						yield line + b"\n"
						if line.startswith(b"data: ") and line != b"data: [DONE]":
							try:
								chunk = json.loads(line[6:].decode("utf-8", errors="ignore"))
								if usage := chunk.get("usage"):
									prompt_tok = int(usage.get("prompt_tokens") or prompt_tok)
									comp_tok = int(usage.get("completion_tokens") or comp_tok)
									tot_tok = int(usage.get("total_tokens") or (prompt_tok + comp_tok))
								for ch in chunk.get("choices") or []:
									delta = ch.get("delta") or {}
									if c := delta.get("content"):
										char_count += len(c)
							except Exception:
								pass
				finally:
					resp.close()
					if comp_tok == 0 and char_count > 0:
						comp_tok = max(1, char_count // 4)
					if tot_tok == 0:
						tot_tok = prompt_tok + comp_tok
					latency_ms = int((time.monotonic() - t0) * 1000)
					reopened = False
					try:
						if not getattr(frappe.local, "db", None) and site_name:
							frappe.init(site=site_name)
							frappe.connect(user=current_user)
							reopened = True
						_mark_provider_status(provider_key, "ok", "")
						_log_call(
							request_id=request_id,
							combo=combo_name,
							requested_model=requested_model,
							provider=provider_key,
							model_id=model_id,
							status="ok",
							http_status=resp.status_code,
							attempt=attempt,
							latency_ms=latency_ms,
							prompt_tokens=prompt_tok,
							completion_tokens=comp_tok,
							total_tokens=tot_tok,
							source=source,
						)
					finally:
						if reopened:
							frappe.destroy()

			return Response(
				sse_stream(),
				status=resp.status_code,
				mimetype="text/event-stream",
				headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "X-Flow-Omni-Provider": f"{provider_key}/{model_id}"},
			)

		latency_ms = int((time.monotonic() - t0) * 1000)
		raw_text = resp.text
		prompt_tok = est_prompt_tokens
		comp_tok = 0
		tot_tok = 0
		try:
			parsed = json.loads(raw_text)
			usage = parsed.get("usage") or {}
			prompt_tok = int(usage.get("prompt_tokens") or est_prompt_tokens)
			comp_tok = int(usage.get("completion_tokens") or 0)
			tot_tok = int(usage.get("total_tokens") or (prompt_tok + comp_tok))
		except Exception:
			pass
		_mark_provider_status(provider_key, "ok", "")
		_log_call(
			request_id=request_id,
			combo=combo_name,
			requested_model=requested_model,
			provider=provider_key,
			model_id=model_id,
			status="ok",
			http_status=resp.status_code,
			attempt=attempt,
			latency_ms=latency_ms,
			prompt_tokens=prompt_tok,
			completion_tokens=comp_tok,
			total_tokens=tot_tok,
			source=source,
		)
		return Response(
			raw_text,
			status=resp.status_code,
			mimetype="application/json",
			headers={"X-Flow-Omni-Provider": f"{provider_key}/{model_id}"},
		)

	return Response(
		json.dumps(
			{
				"error": {
					"message": "All candidate providers failed or are unavailable: " + "; ".join(errors[:5]),
					"type": "all_providers_failed",
				}
			}
		),
		status=503,
		mimetype="application/json",
	)
