"""Whitelisted API for the Flow Omni Dashboard (OmniRoute features + full Flow Settings CRUD)."""

from __future__ import annotations

import csv
import io
import json
import secrets
import time
from typing import Any

import requests

import frappe
from frappe import _
from frappe.utils import cint, add_days, now_datetime, today

from frappe.custom_modules.flow_omni.free_catalog import (
	FREE_MODEL_CATALOG,
	ROUTING_STRATEGIES,
	is_free_model,
)
from frappe.custom_modules.flow_omni.router import (
	_today_usage,
	clear_cooldown,
	handle_chat_completions,
	list_active_cooldowns,
)
from frappe.custom_modules.flow_omni.setup import (
	OMNI_FLOW_PROVIDER,
	ensure_default_flow_models,
	get_router_base_url,
	sync_flow_bridge_provider,
)

# Strict allowlist of Framework Flow doctypes manageable directly inside the Dashboard
FLOW_STUDIO_DOCTYPES = {
	"Flow Agent": [
		"name", "title", "description", "enabled", "model", "app",
		"max_iterations", "token_budget", "session_retention_days",
		"instructions", "additional_instructions", "chat_access", "is_system_generated",
	],
	"Flow Tool": [
		"name", "title", "slug", "type", "enabled", "requires_confirmation",
		"background", "description", "summary", "import_path", "code", "is_system_generated",
	],
	"Flow Skill": [
		"name", "title", "enabled", "is_global", "user_invocable",
		"app", "description", "instructions", "is_system_generated",
	],
	"Flow Trigger": [
		"name", "title", "enabled", "app", "agent", "event", "run_as",
		"target_doctype", "doc_event", "cron_expression", "last_fired_at",
		"condition", "prompt_template", "is_system_generated",
	],
	"Flow Knowledge Base": [
		"name", "title", "enabled", "description", "is_system_generated",
	],
	"Flow Knowledge Source": [
		"name", "title", "knowledge_base", "source_type", "content", "file",
		"url", "reference_doctype", "filters", "content_fields", "auto_sync",
		"chunk_size", "chunk_overlap", "status", "chunk_count", "last_synced_at", "error_log",
	],
	"Flow Model": [
		"name", "title", "provider", "model_id", "enabled", "embedding",
		"context_window", "base_url", "extra_params",
	],
	"Flow Provider": [
		"name", "provider", "api", "enabled", "base_url",
	],
	"Flow Session": [
		"name", "title", "agent", "model", "owner", "modified", "creation",
	],
	"Flow Agent Memory": [
		"name", "agent", "modified", "creation",
	],
}


def _require_admin() -> None:
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required"), frappe.PermissionError)
	if not frappe.has_permission("Flow Omni Settings", "read"):
		frappe.throw(_("System Manager role required to manage Flow Omni."), frappe.PermissionError)


def _safe_json(value: Any, default: Any) -> Any:
	if isinstance(value, (dict, list)):
		return value
	if not value:
		return default
	try:
		return json.loads(value)
	except Exception:
		return default


@frappe.whitelist()
def get_overview() -> dict[str, Any]:
	_require_admin()
	since_14d = f"{add_days(today(), -13)} 00:00:00"
	logs = frappe.db.get_all(
		"Flow Omni Log",
		filters={"creation": (">=", since_14d)},
		fields=[
			"creation", "status", "resolved_provider", "resolved_model",
			"latency_ms", "is_free", "total_tokens", "prompt_tokens",
			"completion_tokens", "estimated_cost", "saved_cost", "error_message",
			"requested_model", "combo", "http_status", "attempt",
		],
		order_by="creation desc",
		limit_page_length=2000,
	)

	total_req = len(logs)
	ok_req = sum(1 for r in logs if r.status == "ok")
	err_req = sum(1 for r in logs if r.status in ("error", "rate_limited", "quota_exceeded"))
	fallback_req = sum(1 for r in logs if r.status == "fallback")
	free_req = sum(1 for r in logs if r.status == "ok" and r.is_free)
	total_tokens = sum(int(r.total_tokens or 0) for r in logs if r.status == "ok")
	saved_cost = round(sum(float(r.saved_cost or 0) for r in logs if r.status == "ok"), 4)
	paid_cost = round(sum(float(r.estimated_cost or 0) for r in logs if r.status == "ok"), 4)
	latencies = [int(r.latency_ms or 0) for r in logs if r.status == "ok" and r.latency_ms]
	avg_latency = round(sum(latencies) / len(latencies)) if latencies else 0

	# 14-day series
	day_map: dict[str, dict[str, Any]] = {}
	for i in range(13, -1, -1):
		d = add_days(today(), -i)
		day_map[d] = {"date": d, "ok": 0, "err": 0, "tokens": 0, "saved": 0.0}
	for r in logs:
		d = str(r.creation)[:10]
		if d in day_map:
			if r.status == "ok":
				day_map[d]["ok"] += 1
				day_map[d]["tokens"] += int(r.total_tokens or 0)
				day_map[d]["saved"] = round(day_map[d]["saved"] + float(r.saved_cost or 0), 4)
			else:
				day_map[d]["err"] += 1

	# Provider breakdown
	prov_stats: dict[str, dict[str, Any]] = {}
	for r in logs:
		p = r.resolved_provider or "unknown"
		slot = prov_stats.setdefault(p, {"provider": p, "requests": 0, "ok": 0, "tokens": 0, "saved": 0.0, "avg_ms": 0, "_ms": []})
		slot["requests"] += 1
		if r.status == "ok":
			slot["ok"] += 1
			slot["tokens"] += int(r.total_tokens or 0)
			slot["saved"] = round(slot["saved"] + float(r.saved_cost or 0), 4)
			if r.latency_ms:
				slot["_ms"].append(int(r.latency_ms))
	provider_breakdown = []
	for slot in prov_stats.values():
		ms = slot.pop("_ms")
		slot["avg_ms"] = round(sum(ms) / len(ms)) if ms else 0
		provider_breakdown.append(slot)
	provider_breakdown.sort(key=lambda x: -x["requests"])

	providers = frappe.get_all(
		"Flow Omni Provider",
		fields=["name", "display_name", "enabled", "is_free_tier", "auth_type", "last_status"],
		order_by="priority asc",
	)
	active_providers = sum(1 for p in providers if p.enabled)
	configured_providers = sum(1 for p in providers if p.enabled and p.last_status in ("ok", "unconfigured"))
	active_combos = frappe.db.count("Flow Omni Combo", {"enabled": 1})

	flow_counts = {
		"agents": frappe.db.count("Flow Agent") if frappe.db.exists("DocType", "Flow Agent") else 0,
		"tools": frappe.db.count("Flow Tool") if frappe.db.exists("DocType", "Flow Tool") else 0,
		"skills": frappe.db.count("Flow Skill") if frappe.db.exists("DocType", "Flow Skill") else 0,
		"triggers": frappe.db.count("Flow Trigger") if frappe.db.exists("DocType", "Flow Trigger") else 0,
		"models": frappe.db.count("Flow Model", {"enabled": 1}) if frappe.db.exists("DocType", "Flow Model") else 0,
		"sessions": frappe.db.count("Flow Session") if frappe.db.exists("DocType", "Flow Session") else 0,
		"runs": frappe.db.count("Flow Run") if frappe.db.exists("DocType", "Flow Run") else 0,
		"kbs": frappe.db.count("Flow Knowledge Base") if frappe.db.exists("DocType", "Flow Knowledge Base") else 0,
	}

	settings = frappe.get_single("Flow Omni Settings")
	default_model = frappe.db.get_single_value("Flow Settings", "default_model") if frappe.db.exists("DocType", "Flow Settings") else None

	return {
		"kpis": {
			"total_requests": total_req,
			"ok_requests": ok_req,
			"error_requests": err_req,
			"fallback_requests": fallback_req,
			"free_requests": free_req,
			"success_rate": round((ok_req / total_req) * 100, 1) if total_req else 100.0,
			"total_tokens": total_tokens,
			"saved_cost": saved_cost,
			"paid_cost": paid_cost,
			"avg_latency_ms": avg_latency,
			"active_providers": active_providers,
			"configured_providers": configured_providers,
			"active_combos": active_combos,
			"free_catalog_count": len(FREE_MODEL_CATALOG),
		},
		"daily_series": list(day_map.values()),
		"provider_breakdown": provider_breakdown[:10],
		"providers_topology": providers,
		"cooldowns": list_active_cooldowns(),
		"recent_logs": logs[:12],
		"flow_counts": flow_counts,
		"default_model": default_model,
		"default_combo": settings.default_combo,
		"router_base_url": get_router_base_url(),
		"router_enabled": int(settings.enabled or 0),
		"strategies": ROUTING_STRATEGIES,
	}


@frappe.whitelist()
def get_providers() -> list[dict[str, Any]]:
	_require_admin()
	rows = frappe.get_all(
		"Flow Omni Provider",
		fields=[
			"name", "provider_key", "display_name", "enabled", "is_free_tier",
			"auth_type", "base_url", "api_format", "priority", "weight",
			"daily_request_limit", "daily_token_limit", "rate_limit_rpm",
			"last_status", "last_error", "last_checked_at", "free_note", "signup_url",
		],
		order_by="priority asc, name asc",
	)
	out = []
	for r in rows:
		doc = frappe.get_doc("Flow Omni Provider", r.name)
		has_key = bool(doc.get_password("api_key", raise_exception=False))
		usage = _today_usage(r.name)
		out.append(
			{
				**r,
				"has_api_key": has_key,
				"today_requests": usage["reqs"],
				"today_tokens": usage["tokens"],
			}
		)
	return out


@frappe.whitelist(methods=["POST"])
def save_provider(data: str | dict[str, Any]) -> dict[str, Any]:
	_require_admin()
	payload = _safe_json(data, {})
	key = (payload.get("provider_key") or payload.get("name") or "").strip().lower()
	if not key:
		frappe.throw(_("Provider key is required."))

	if frappe.db.exists("Flow Omni Provider", key):
		doc = frappe.get_doc("Flow Omni Provider", key)
	else:
		doc = frappe.new_doc("Flow Omni Provider")
		doc.provider_key = key

	for field in (
		"display_name", "base_url", "api_format", "auth_type",
		"enabled", "is_free_tier", "priority", "weight",
		"daily_request_limit", "daily_token_limit", "rate_limit_rpm",
		"free_note", "signup_url",
	):
		if field in payload:
			doc.set(field, payload[field])

	# Only overwrite stored API key if caller passed a non-empty value
	if payload.get("api_key"):
		had_key_before = bool(doc.get_password("api_key", raise_exception=False))
		doc.api_key = str(payload["api_key"]).strip()
		if not had_key_before and "explicit_disable" not in payload:
			doc.enabled = 1
	elif payload.get("clear_api_key"):
		doc.api_key = ""

	if doc.auth_type != "none" and not doc.get_password("api_key", raise_exception=False):
		doc.last_status = "no_key"
	elif doc.last_status == "no_key":
		doc.last_status = "unconfigured"

	doc.save(ignore_permissions=True)
	return {"ok": True, "name": doc.name}


@frappe.whitelist(methods=["POST"])
def delete_provider(name: str) -> dict[str, Any]:
	_require_admin()
	if frappe.db.exists("Flow Omni Provider", name):
		frappe.delete_doc("Flow Omni Provider", name, ignore_permissions=True)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def test_provider(name: str) -> dict[str, Any]:
	_require_admin()
	doc = frappe.get_doc("Flow Omni Provider", name)
	api_key = doc.get_password("api_key", raise_exception=False) or ""
	headers: dict[str, str] = {}
	if api_key and doc.auth_type != "none":
		headers["Authorization"] = f"Bearer {api_key}"
	url = f"{doc.base_url.rstrip('/')}/models"
	t0 = time.monotonic()
	try:
		resp = requests.get(url, headers=headers, timeout=12)
		ms = int((time.monotonic() - t0) * 1000)
		if resp.status_code >= 400:
			err = f"HTTP {resp.status_code}: {(resp.text or '')[:180]}"
			doc.db_set({"last_status": "error", "last_error": err, "last_checked_at": now_datetime()})
			return {"ok": False, "latency_ms": ms, "error": err}
		data = resp.json() if resp.content else {}
		models = data.get("data") or data.get("models") or []
		doc.db_set({"last_status": "ok", "last_error": "", "last_checked_at": now_datetime()})
		return {"ok": True, "latency_ms": ms, "model_count": len(models)}
	except Exception as exc:
		ms = int((time.monotonic() - t0) * 1000)
		err = str(exc)[:200]
		doc.db_set({"last_status": "error", "last_error": err, "last_checked_at": now_datetime()})
		return {"ok": False, "latency_ms": ms, "error": err}


@frappe.whitelist()
def sync_provider_models(name: str) -> dict[str, Any]:
	_require_admin()
	doc = frappe.get_doc("Flow Omni Provider", name)
	api_key = doc.get_password("api_key", raise_exception=False) or ""
	headers: dict[str, str] = {}
	if api_key and doc.auth_type != "none":
		headers["Authorization"] = f"Bearer {api_key}"
	url = f"{doc.base_url.rstrip('/')}/models"
	resp = requests.get(url, headers=headers, timeout=15)
	resp.raise_for_status()
	data = resp.json()
	rows = data.get("data") or data.get("models") or []
	out = []
	for item in rows[:200]:
		mid = item.get("id") or item.get("name") or ""
		if not mid:
			continue
		pricing = item.get("pricing") or {}
		is_free = (
			":free" in mid.lower()
			or (str(pricing.get("prompt", "")) == "0" and str(pricing.get("completion", "")) == "0")
			or is_free_model(name, mid)
		)
		out.append({"model_id": mid, "name": item.get("name") or mid, "is_free": is_free})
	return {"ok": True, "provider": name, "models": out}


@frappe.whitelist()
def get_free_catalog(query: str = "", provider: str = "") -> dict[str, Any]:
	_require_admin()
	q = (query or "").strip().lower()
	p = (provider or "").strip().lower()
	enabled_flow_models = set(
		frappe.get_all("Flow Model", filters={"enabled": 1}, pluck="model_id")
	) if frappe.db.exists("DocType", "Flow Model") else set()
	omni_providers = {
		row.name: row.enabled
		for row in frappe.get_all("Flow Omni Provider", fields=["name", "enabled"])
	}

	items = []
	providers_set = set()
	for row in FREE_MODEL_CATALOG:
		providers_set.add(row["provider"])
		if p and row["provider"] != p:
			continue
		if q and q not in row["model_id"].lower() and q not in row["display_name"].lower() and q not in row["provider"].lower():
			continue
		full_id = f"{OMNI_FLOW_PROVIDER}/{row['provider']}/{row['model_id']}"
		items.append(
			{
				**row,
				"flow_model_id": full_id,
				"enabled_in_flow": full_id in enabled_flow_models,
				"provider_configured": row["provider"] in omni_providers,
				"provider_enabled": bool(omni_providers.get(row["provider"])),
			}
		)
	return {
		"items": items[:300],
		"total": len(items),
		"providers": sorted(providers_set),
	}


@frappe.whitelist()
def fetch_openrouter_free_models() -> dict[str, Any]:
	"""Live fetch of currently free (:free / zero-price) models from OpenRouter's public API."""
	_require_admin()
	resp = requests.get("https://openrouter.ai/api/v1/models", timeout=15)
	resp.raise_for_status()
	rows = resp.json().get("data") or []
	enabled_flow_models = set(
		frappe.get_all("Flow Model", filters={"enabled": 1}, pluck="model_id")
	) if frappe.db.exists("DocType", "Flow Model") else set()
	free_rows = []
	for item in rows:
		mid = str(item.get("id") or "")
		pricing = item.get("pricing") or {}
		prompt_p = str(pricing.get("prompt", "1"))
		comp_p = str(pricing.get("completion", "1"))
		if ":free" in mid.lower() or (prompt_p in ("0", "0.0") and comp_p in ("0", "0.0")):
			full_id = f"{OMNI_FLOW_PROVIDER}/openrouter/{mid}"
			free_rows.append(
				{
					"provider": "openrouter",
					"model_id": mid,
					"display_name": item.get("name") or mid,
					"context_length": item.get("context_length") or 0,
					"free_type": "recurring-live",
					"enabled_in_flow": full_id in enabled_flow_models,
					"flow_model_id": full_id,
				}
			)
	free_rows.sort(key=lambda x: x["display_name"].lower())
	return {"ok": True, "items": free_rows, "total": len(free_rows)}


@frappe.whitelist(methods=["POST"])
def enable_model_in_flow(
	provider: str,
	model_id: str,
	display_name: str = "",
	set_default: int = 0,
) -> dict[str, Any]:
	_require_admin()
	sync_flow_bridge_provider()
	provider = provider.strip().lower()
	model_id = model_id.strip()
	routed_sub_id = model_id if provider == OMNI_FLOW_PROVIDER else f"{provider}/{model_id}"
	full_id = f"{OMNI_FLOW_PROVIDER}/{routed_sub_id}"

	existing = frappe.db.get_value("Flow Model", {"model_id": full_id}, "name")
	if existing:
		doc = frappe.get_doc("Flow Model", existing)
		doc.enabled = 1
		doc.save(ignore_permissions=True)
		name = doc.name
	else:
		label = (display_name or model_id).strip()[:120]
		title = f"OmniRoute · {label}"
		if frappe.db.exists("Flow Model", title):
			title = f"{label} ({provider})"
		if frappe.db.exists("Flow Model", title):
			title = full_id[:120]
		doc = frappe.get_doc(
			{
				"doctype": "Flow Model",
				"title": title,
				"provider": OMNI_FLOW_PROVIDER,
				"model_id": routed_sub_id,
				"enabled": 1,
				"embedding": 0,
			}
		)
		doc.insert(ignore_permissions=True)
		name = doc.name

	if int(set_default or 0) and frappe.db.exists("DocType", "Flow Settings"):
		frappe.db.set_single_value("Flow Settings", "default_model", name)

	return {"ok": True, "name": name, "model_id": full_id}


@frappe.whitelist()
def get_combos() -> dict[str, Any]:
	_require_admin()
	rows = frappe.get_all(
		"Flow Omni Combo",
		fields=["name", "combo_name", "display_name", "enabled", "strategy", "auto_fallback_free", "description", "targets_json"],
		order_by="modified desc",
	)
	out = []
	for r in rows:
		out.append({**r, "targets": _safe_json(r.targets_json, [])})
	return {"combos": out, "strategies": ROUTING_STRATEGIES}


@frappe.whitelist(methods=["POST"])
def save_combo(data: str | dict[str, Any]) -> dict[str, Any]:
	_require_admin()
	payload = _safe_json(data, {})
	key = (payload.get("combo_name") or payload.get("name") or "").strip().lower()
	if not key:
		frappe.throw(_("Combo name is required."))
	if frappe.db.exists("Flow Omni Combo", key):
		doc = frappe.get_doc("Flow Omni Combo", key)
	else:
		doc = frappe.new_doc("Flow Omni Combo")
		doc.combo_name = key
	for field in ("display_name", "enabled", "strategy", "auto_fallback_free", "description"):
		if field in payload:
			doc.set(field, payload[field])
	if "targets" in payload:
		doc.targets_json = json.dumps(payload["targets"])
	elif "targets_json" in payload:
		doc.targets_json = payload["targets_json"] if isinstance(payload["targets_json"], str) else json.dumps(payload["targets_json"])
	doc.save(ignore_permissions=True)
	ensure_default_flow_models()
	return {"ok": True, "name": doc.name}


@frappe.whitelist(methods=["POST"])
def delete_combo(name: str) -> dict[str, Any]:
	_require_admin()
	if frappe.db.exists("Flow Omni Combo", name):
		frappe.delete_doc("Flow Omni Combo", name, ignore_permissions=True)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def use_combo_as_default(combo_name: str) -> dict[str, Any]:
	_require_admin()
	sync_flow_bridge_provider()
	ensure_default_flow_models()
	frappe.db.set_single_value("Flow Omni Settings", "default_combo", combo_name)
	res = enable_model_in_flow(OMNI_FLOW_PROVIDER, combo_name, display_name=combo_name, set_default=1)
	return {"ok": True, "default_combo": combo_name, "flow_model": res["name"]}


@frappe.whitelist()
def get_logs(status: str = "", provider: str = "", limit: int = 100) -> list[dict[str, Any]]:
	_require_admin()
	filters: dict[str, Any] = {}
	if status:
		filters["status"] = status
	if provider:
		filters["resolved_provider"] = provider
	return frappe.get_all(
		"Flow Omni Log",
		filters=filters,
		fields=[
			"name", "creation", "request_id", "combo", "requested_model",
			"resolved_provider", "resolved_model", "status", "http_status",
			"attempt", "latency_ms", "is_free", "prompt_tokens", "completion_tokens",
			"total_tokens", "estimated_cost", "saved_cost", "user", "source", "error_message",
		],
		order_by="creation desc",
		limit_page_length=min(500, max(10, int(limit or 100))),
	)


@frappe.whitelist()
def export_logs(fmt: str = "json") -> dict[str, Any]:
	_require_admin()
	rows = get_logs(limit=500)
	if fmt == "csv":
		buf = io.StringIO()
		if rows:
			w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
			w.writeheader()
			for r in rows:
				w.writerow(r)
		return {"filename": "flow_omni_logs.csv", "content_type": "text/csv", "content": buf.getvalue()}
	return {"filename": "flow_omni_logs.json", "content_type": "application/json", "content": json.dumps(rows, default=str, indent=2)}


@frappe.whitelist(methods=["POST"])
def clear_logs() -> dict[str, Any]:
	_require_admin()
	frappe.db.delete("Flow Omni Log")
	frappe.db.commit()  # nosemgrep: frappe-manual-commit
	return {"ok": True}


@frappe.whitelist()
def get_resilience() -> dict[str, Any]:
	_require_admin()
	providers = get_providers()
	return {
		"cooldowns": list_active_cooldowns(),
		"providers": providers,
	}


@frappe.whitelist(methods=["POST"])
def reset_cooldown(provider: str = "", model_id: str = "") -> dict[str, Any]:
	_require_admin()
	cleared = clear_cooldown(provider or None, model_id or None)
	if provider and frappe.db.exists("Flow Omni Provider", provider):
		frappe.db.set_value("Flow Omni Provider", provider, {"last_status": "ok", "last_error": ""})
	return {"ok": True, "cleared": cleared}


@frappe.whitelist()
def get_quotas_and_settings() -> dict[str, Any]:
	_require_admin()
	s = frappe.get_single("Flow Omni Settings")
	g_usage = _today_usage(None)
	providers = get_providers()
	return {
		"settings": {
			"enabled": int(s.enabled or 0),
			"router_base_url": s.router_base_url or "",
			"effective_base_url": get_router_base_url(),
			"router_api_key": s.get_password("router_api_key", raise_exception=False) or "",
			"default_combo": s.default_combo or "",
			"allow_local_no_auth": int(s.allow_local_no_auth or 0),
			"auto_fallback_free": int(s.auto_fallback_free or 0),
			"cooldown_seconds": int(s.cooldown_seconds or 60),
			"max_retries": int(s.max_retries or 3),
			"request_timeout": int(s.request_timeout or 120),
			"daily_request_limit": int(s.daily_request_limit or 0),
			"daily_token_limit": int(s.daily_token_limit or 0),
			"log_requests": int(s.log_requests or 0),
		},
		"global_usage_today": g_usage,
		"providers": providers,
	}


@frappe.whitelist(methods=["POST"])
def save_router_settings(data: str | dict[str, Any]) -> dict[str, Any]:
	_require_admin()
	payload = _safe_json(data, {})
	s = frappe.get_single("Flow Omni Settings")
	for field in (
		"enabled", "router_base_url", "default_combo", "allow_local_no_auth",
		"auto_fallback_free", "cooldown_seconds", "max_retries", "request_timeout",
		"daily_request_limit", "daily_token_limit", "log_requests",
	):
		if field in payload:
			s.set(field, payload[field])
	s.save(ignore_permissions=True)
	sync_flow_bridge_provider()
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def regenerate_api_key() -> dict[str, Any]:
	_require_admin()
	s = frappe.get_single("Flow Omni Settings")
	new_key = f"fo-{secrets.token_urlsafe(24)}"
	s.router_api_key = new_key
	s.save(ignore_permissions=True)
	sync_flow_bridge_provider()
	return {"ok": True, "router_api_key": new_key}


@frappe.whitelist(methods=["POST"])
def playground_run(
	model: str,
	prompt: str,
	system: str = "",
	temperature: float = 0.7,
	max_tokens: int = 512,
) -> dict[str, Any]:
	_require_admin()
	messages = []
	if system.strip():
		messages.append({"role": "system", "content": system.strip()})
	messages.append({"role": "user", "content": prompt})
	payload = {
		"model": model,
		"messages": messages,
		"temperature": float(temperature or 0.7),
		"max_tokens": int(max_tokens or 512),
		"stream": False,
	}
	t0 = time.monotonic()
	resp = handle_chat_completions(payload, source="playground")
	latency_ms = int((time.monotonic() - t0) * 1000)
	resolved = resp.headers.get("X-Flow-Omni-Provider", "")
	body = _safe_json(resp.get_data(as_text=True), {})
	if resp.status_code >= 400:
		err = (body.get("error") or {}).get("message") or str(body)[:300]
		return {"ok": False, "status": resp.status_code, "error": err, "latency_ms": latency_ms}
	text = ""
	if choices := body.get("choices"):
		text = ((choices[0].get("message") or {}).get("content")) or ""
	return {
		"ok": True,
		"status": resp.status_code,
		"resolved": resolved,
		"latency_ms": latency_ms,
		"content": text,
		"usage": body.get("usage") or {},
	}


# ---------- Framework Flow Settings & Studio CRUD ----------

def _check_flow_doctype(doctype: str) -> list[str]:
	_require_admin()
	if doctype not in FLOW_STUDIO_DOCTYPES:
		frappe.throw(_("Unsupported DocType: {0}").format(doctype))
	if not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType not found: {0}").format(doctype))
	return FLOW_STUDIO_DOCTYPES[doctype]


@frappe.whitelist()
def get_flow_settings() -> dict[str, Any]:
	_require_admin()
	s = frappe.get_single("Flow Settings")
	models = frappe.get_all("Flow Model", filters={"enabled": 1}, fields=["name", "title", "model_id"], order_by="title asc")
	return {
		"default_model": s.default_model or "",
		"small_model": s.small_model or "",
		"search_provider": s.search_provider or "DuckDuckGo",
		"has_search_api_key": bool(s.get_password("search_api_key", raise_exception=False)),
		"guest_messages_per_hour": int(s.guest_messages_per_hour or 0),
		"models": models,
	}


@frappe.whitelist(methods=["POST"])
def save_flow_settings(data: str | dict[str, Any]) -> dict[str, Any]:
	_require_admin()
	payload = _safe_json(data, {})
	s = frappe.get_single("Flow Settings")
	for field in ("default_model", "small_model", "search_provider", "guest_messages_per_hour"):
		if field in payload:
			s.set(field, payload[field])
	if payload.get("search_api_key"):
		s.search_api_key = str(payload["search_api_key"]).strip()
	s.save(ignore_permissions=True)
	return {"ok": True}


@frappe.whitelist()
def get_flow_options() -> dict[str, Any]:
	_require_admin()
	return {
		"models": frappe.get_all("Flow Model", fields=["name", "title", "model_id", "enabled"], order_by="title asc"),
		"agents": frappe.get_all("Flow Agent", fields=["name", "title", "enabled"], order_by="title asc"),
		"tools": frappe.get_all("Flow Tool", fields=["name", "title", "slug", "enabled"], order_by="title asc"),
		"skills": frappe.get_all("Flow Skill", fields=["name", "title", "enabled"], order_by="title asc"),
		"knowledge_bases": frappe.get_all("Flow Knowledge Base", fields=["name", "title", "enabled"], order_by="title asc"),
		"providers": frappe.get_all("Flow Provider", fields=["name", "provider", "enabled", "api", "base_url"], order_by="name asc"),
	}


@frappe.whitelist()
def list_flow_docs(doctype: str) -> list[dict[str, Any]]:
	fields = _check_flow_doctype(doctype)
	return frappe.get_all(doctype, fields=fields, order_by="modified desc", limit_page_length=200)


@frappe.whitelist()
def get_flow_doc(doctype: str, name: str) -> dict[str, Any]:
	fields = _check_flow_doctype(doctype)
	doc = frappe.get_doc(doctype, name)
	out = {f: doc.get(f) for f in fields}
	# Include child multiselect tables for Flow Agent
	if doctype == "Flow Agent":
		out["tools"] = [r.tool for r in (doc.get("tools") or [])]
		out["skills"] = [r.skill for r in (doc.get("skills") or [])]
		out["knowledge_bases"] = [r.knowledge_base for r in (doc.get("knowledge_bases") or [])]
	return out


@frappe.whitelist(methods=["POST"])
def save_flow_doc(doctype: str, data: str | dict[str, Any]) -> dict[str, Any]:
	fields = _check_flow_doctype(doctype)
	payload = _safe_json(data, {})
	name = payload.get("name")
	if name and frappe.db.exists(doctype, name):
		doc = frappe.get_doc(doctype, name)
	else:
		doc = frappe.new_doc(doctype)

	for f in fields:
		if f in ("name", "creation", "modified", "owner", "is_system_generated", "last_fired_at", "last_synced_at", "chunk_count", "error_log"):
			continue
		if f in payload:
			doc.set(f, payload[f])

	if payload.get("api_key") and doctype in ("Flow Provider", "Flow Model"):
		doc.api_key = str(payload["api_key"]).strip()

	if doctype == "Flow Agent":
		if "tools" in payload and isinstance(payload["tools"], list):
			doc.set("tools", [{"tool": t} for t in payload["tools"] if t])
		if "skills" in payload and isinstance(payload["skills"], list):
			doc.set("skills", [{"skill": s} for s in payload["skills"] if s])
		if "knowledge_bases" in payload and isinstance(payload["knowledge_bases"], list):
			doc.set("knowledge_bases", [{"knowledge_base": k} for k in payload["knowledge_bases"] if k])

	doc.save(ignore_permissions=True)
	return {"ok": True, "name": doc.name}


@frappe.whitelist(methods=["POST"])
def delete_flow_doc(doctype: str, name: str) -> dict[str, Any]:
	_check_flow_doctype(doctype)
	if frappe.db.exists(doctype, name):
		frappe.delete_doc(doctype, name, ignore_permissions=True)
	return {"ok": True}

@frappe.whitelist()
def list_agent_runs(source: str = "", status: str = "", limit: int = 80) -> dict[str, Any]:
	"""List background/tool agent runs (source in Agent/Trigger) so they stay
	out of the Flow Chat sidebar and live under the Agent Runs tab."""
	_require_admin()
	sources = [source] if source in ("Agent", "Trigger") else ["Agent", "Trigger"]
	rows = frappe.get_all(
		"Flow Session",
		filters={"source": ("in", sources)},
		fields=["name", "title", "agent", "model", "source", "owner", "creation", "modified"],
		order_by="modified desc",
		limit_page_length=min(cint(limit) or 80, 200),
	)
	if not rows:
		return {"rows": [], "total": 0}

	sess_names = [r["name"] for r in rows]
	runs = frappe.get_all(
		"Flow Run",
		filters={"session": ("in", sess_names)},
		fields=["name", "session", "status", "iterations", "output", "error", "modified"],
		order_by="modified desc",
		limit_page_length=max(200, len(sess_names) * 3),
	)
	latest_by_session: dict[str, dict[str, Any]] = {}
	for run in runs:
		s = run.get("session")
		if s and s not in latest_by_session:
			latest_by_session[s] = run

	out: list[dict[str, Any]] = []
	for r in rows:
		lat = latest_by_session.get(r["name"]) or {}
		r_status = lat.get("status") or "Pending"
		if status and r_status != status:
			continue
		out.append(
			{
				"session": r["name"],
				"title": r.get("title") or r["name"],
				"agent": r.get("agent") or "",
				"model": r.get("model") or "",
				"source": r.get("source") or "Agent",
				"owner": r.get("owner") or "",
				"modified": str(r.get("modified") or ""),
				"run_name": lat.get("name") or "",
				"status": r_status,
				"iterations": cint(lat.get("iterations") or 0),
				"output_preview": (lat.get("output") or "")[:240],
				"error": (lat.get("error") or "")[:240],
				"flow_url": f"/flow/{r['name']}",
			}
		)
	return {"rows": out, "total": len(out)}
