"""Bearer token authentication hook scoped strictly to /flow-omni/v1/* endpoints."""

from __future__ import annotations

import hmac

import frappe

OMNI_API_PREFIX = "/flow-omni/v1/"
LOOPBACK_IPS = {"127.0.0.1", "::1", "localhost"}


def _is_loopback(request) -> bool:
	ip = (getattr(request, "remote_addr", "") or "").strip()
	return ip in LOOPBACK_IPS


def validate_omni_bearer() -> None:
	request = getattr(frappe.local, "request", None)
	if not request or not (request.path or "").startswith(OMNI_API_PREFIX):
		return

	if frappe.session.user not in ("", "Guest"):
		return

	if not frappe.db.exists("DocType", "Flow Omni Settings"):
		return

	settings = frappe.get_single("Flow Omni Settings")
	if not settings.enabled:
		return

	auth_header = frappe.get_request_header("Authorization", "") or ""
	parts = auth_header.split(" ", 1)
	if len(parts) == 2 and parts[0].lower() == "bearer":
		supplied = parts[1].strip()
		stored = settings.get_password("router_api_key", raise_exception=False) or ""
		if stored and supplied and hmac.compare_digest(supplied, stored):
			frappe.set_user("Administrator")
			frappe.flags.flow_omni_authenticated = True
			frappe.flags.ignore_csrf = True
			return

	# Allow local Flow daemon loopback access if explicitly enabled in settings
	if settings.allow_local_no_auth and _is_loopback(request):
		frappe.set_user("Administrator")
		frappe.flags.flow_omni_authenticated = True
		frappe.flags.ignore_csrf = True
