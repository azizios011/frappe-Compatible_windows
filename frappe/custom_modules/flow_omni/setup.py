"""Idempotent setup & seeding for Flow Omni."""

from __future__ import annotations

import json
import secrets

import frappe
from frappe.utils import cint

from frappe.custom_modules.flow_omni.free_catalog import PROVIDER_PRESETS

OMNI_FLOW_PROVIDER = "omnirouter"
DEFAULT_FREE_COMBO = "free-auto"
DEFAULT_FAST_COMBO = "fast-free"
DEFAULT_VISION_COMBO = "free-vision"
# Bookkept in Patch Log the way a patches.txt entry is, so the switch runs once per site.
LOOPBACK_NO_AUTH_PATCH = "frappe.custom_modules.flow_omni.setup.disable_loopback_no_auth"


def clear_module_map_cache() -> None:
	frappe.cache.delete_value("app_modules")
	frappe.cache.delete_value("installed_app_modules")


def get_router_base_url() -> str:
	settings_url = None
	if frappe.db.exists("DocType", "Flow Omni Settings"):
		settings_url = frappe.db.get_single_value("Flow Omni Settings", "router_base_url")
	if settings_url:
		return settings_url.strip().rstrip("/")
	from frappe.custom_modules.flow_omni.loopback_bridge import BRIDGE_HOST, BRIDGE_PORT

	return f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/flow-omni/v1"


def ensure_settings() -> None:
	if not frappe.db.exists("DocType", "Flow Omni Settings"):
		return
	doc = frappe.get_single("Flow Omni Settings")
	changed = False
	if not doc.get_password("router_api_key", raise_exception=False):
		doc.router_api_key = f"fo-{secrets.token_urlsafe(24)}"
		changed = True
	if not doc.default_combo and frappe.db.exists("Flow Omni Combo", DEFAULT_FREE_COMBO):
		doc.default_combo = DEFAULT_FREE_COMBO
		changed = True
	if changed:
		doc.save(ignore_permissions=True)


def disable_loopback_no_auth() -> None:
	"""Turn keyless loopback access off once on sites that predate its 0 default.

	The setting shipped enabled, so any local process could call the router as
	Administrator. A new site now gets 0 from the DocType, but a saved Single keeps the 1
	it was saved with, which only this switch resets. The dashboard can turn it back on;
	the Flow daemon itself authenticates with the Router API Key either way.
	"""
	if not frappe.db.exists("DocType", "Patch Log") or not frappe.db.exists("DocType", "Flow Omni Settings"):
		return
	if frappe.db.exists("Patch Log", {"patch": LOOPBACK_NO_AUTH_PATCH, "skipped": 0}):
		return
	if cint(frappe.db.get_single_value("Flow Omni Settings", "allow_local_no_auth")):
		frappe.db.set_single_value("Flow Omni Settings", "allow_local_no_auth", 0, update_modified=False)
	frappe.get_doc({"doctype": "Patch Log", "patch": LOOPBACK_NO_AUTH_PATCH}).insert(ignore_permissions=True)


def seed_providers() -> None:
	if not frappe.db.exists("DocType", "Flow Omni Provider"):
		return
	for idx, preset in enumerate(PROVIDER_PRESETS, start=1):
		key = preset["provider_key"]
		if frappe.db.exists("Flow Omni Provider", key):
			continue
		enabled = 1 if preset.get("auth_type") == "none" else 0
		doc = frappe.get_doc(
			{
				"doctype": "Flow Omni Provider",
				"provider_key": key,
				"display_name": preset["display_name"],
				"base_url": preset["base_url"],
				"api_format": preset.get("api_format", "chat_completions"),
				"enabled": enabled,
				"is_free_tier": preset.get("is_free_tier", 0),
				"auth_type": preset.get("auth_type", "api_key"),
				"priority": idx * 10,
				"weight": 1,
				"last_status": "unconfigured" if preset.get("auth_type") == "api_key" else "ok",
				"free_note": preset.get("free_note", ""),
				"signup_url": preset.get("signup_url", ""),
			}
		)
		doc.insert(ignore_permissions=True)


def seed_combos() -> None:
	if not frappe.db.exists("DocType", "Flow Omni Combo"):
		return
	default_combos = [
		{
			"combo_name": DEFAULT_FREE_COMBO,
			"display_name": "Free Auto (Smart Fallback)",
			"enabled": 1,
			"strategy": "priority",
			"auto_fallback_free": 1,
			"description": "Automatic fallback chain across free-tier models (OpenRouter :free, Groq, Gemini, Cerebras, Mistral).",
			"targets_json": json.dumps(
				[
					{"provider": "openrouter", "model_id": "deepseek/deepseek-r1:free", "weight": 2, "enabled": True},
					{"provider": "openrouter", "model_id": "meta-llama/llama-3.3-70b-instruct:free", "weight": 2, "enabled": True},
					{"provider": "groq", "model_id": "llama-3.3-70b-versatile", "weight": 2, "enabled": True},
					{"provider": "gemini", "model_id": "gemini-2.5-flash", "weight": 2, "enabled": True},
					{"provider": "cerebras", "model_id": "llama-3.3-70b", "weight": 1, "enabled": True},
					{"provider": "mistral", "model_id": "mistral-small-latest", "weight": 1, "enabled": True},
				]
			),
		},
		{
			"combo_name": DEFAULT_FAST_COMBO,
			"display_name": "Fast Free (Low Latency)",
			"enabled": 1,
			"strategy": "round-robin",
			"auto_fallback_free": 1,
			"description": "Balanced low-latency rotation across fast free-tier inference providers.",
			"targets_json": json.dumps(
				[
					{"provider": "groq", "model_id": "llama-3.1-8b-instant", "weight": 3, "enabled": True},
					{"provider": "cerebras", "model_id": "llama3.1-8b", "weight": 3, "enabled": True},
					{"provider": "gemini", "model_id": "gemini-2.0-flash-lite", "weight": 2, "enabled": True},
					{"provider": "openrouter", "model_id": "google/gemini-2.0-flash-exp:free", "weight": 1, "enabled": True},
				]
			),
		},
		# Every target is on VISION_MODEL_ALLOWLIST: the router drops the others for image requests.
		{
			"combo_name": DEFAULT_VISION_COMBO,
			"display_name": "Free Vision (Image Input)",
			"enabled": 1,
			"strategy": "priority",
			"auto_fallback_free": 0,
			"description": "Free models that accept image input (scanned pages, photos, PDF pages rendered as PNG). Text-only models are skipped for image requests.",
			"targets_json": json.dumps(
				[
					{"provider": "gemini", "model_id": "gemini-2.5-flash", "weight": 2, "enabled": True},
					{"provider": "openrouter", "model_id": "google/gemma-4-31b-it:free", "weight": 2, "enabled": True},
					{"provider": "openrouter", "model_id": "nvidia/nemotron-3.5-super-vl:free", "weight": 2, "enabled": True},
					{"provider": "openrouter", "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "weight": 1, "enabled": True},
					{"provider": "openrouter", "model_id": "google/gemma-4-26b-a4b-it:free", "weight": 1, "enabled": True},
					{"provider": "openrouter", "model_id": "particle-ai/particle-1:free", "weight": 1, "enabled": True},
				]
			),
		},
	]
	for item in default_combos:
		if frappe.db.exists("Flow Omni Combo", item["combo_name"]):
			continue
		doc = frappe.get_doc({"doctype": "Flow Omni Combo", **item})
		doc.insert(ignore_permissions=True)


def sync_flow_bridge_provider() -> None:
	"""Register Flow Omni's built-in OpenAI-compatible router inside Flow Provider (zero core edits)."""
	if not frappe.db.exists("DocType", "Flow Provider") or not frappe.db.exists("DocType", "Flow Omni Settings"):
		return
	settings = frappe.get_single("Flow Omni Settings")
	if not settings.enabled:
		return
	base_url = get_router_base_url()
	api_key = settings.get_password("router_api_key", raise_exception=False) or ""
	if frappe.db.exists("Flow Provider", OMNI_FLOW_PROVIDER):
		doc = frappe.get_doc("Flow Provider", OMNI_FLOW_PROVIDER)
		changed = False
		if doc.base_url != base_url:
			doc.base_url = base_url
			changed = True
		if doc.api != "chat_completions":
			doc.api = "chat_completions"
			changed = True
		if api_key and doc.get_password("api_key", raise_exception=False) != api_key:
			doc.api_key = api_key
			changed = True
		if not doc.enabled:
			doc.enabled = 1
			changed = True
		if changed:
			doc.save(ignore_permissions=True)
	else:
		doc = frappe.get_doc(
			{
				"doctype": "Flow Provider",
				"provider": OMNI_FLOW_PROVIDER,
				"api": "chat_completions",
				"base_url": base_url,
				"api_key": api_key,
				"enabled": 1,
			}
		)
		doc.insert(ignore_permissions=True)


def ensure_default_flow_models() -> None:
	"""Expose OmniRoute combos as Flow Model entries so Flow Chat can pick them immediately."""
	if not frappe.db.exists("DocType", "Flow Model") or not frappe.db.exists("Flow Provider", OMNI_FLOW_PROVIDER):
		return
	for combo in frappe.get_all(
		"Flow Omni Combo",
		filters={"enabled": 1},
		fields=["name", "display_name", "combo_name"],
	):
		full_id = f"{OMNI_FLOW_PROVIDER}/{combo.combo_name}"
		if frappe.db.exists("Flow Model", {"model_id": full_id}):
			continue
		title = f"OmniRoute · {combo.display_name or combo.combo_name}"
		if frappe.db.exists("Flow Model", title):
			title = full_id
		try:
			doc = frappe.get_doc(
				{
					"doctype": "Flow Model",
					"title": title,
					"provider": OMNI_FLOW_PROVIDER,
					"model_id": combo.combo_name,
					"enabled": 1,
					"embedding": 0,
				}
			)
			doc.insert(ignore_permissions=True)
		except Exception:
			frappe.logger("flow_omni").warning(f"Could not seed Flow Model for combo {combo.combo_name}", exc_info=True)


def after_migrate() -> None:
	clear_module_map_cache()
	try:
		from frappe.custom_modules.flow_omni.loopback_bridge import ensure_bridge

		ensure_bridge()
	except Exception:
		pass
	seed_providers()
	seed_combos()
	disable_loopback_no_auth()
	ensure_settings()
	try:
		sync_flow_bridge_provider()
		ensure_default_flow_models()
	except Exception:
		frappe.logger("flow_omni").warning("Skipped Flow bridge sync during migrate", exc_info=True)
