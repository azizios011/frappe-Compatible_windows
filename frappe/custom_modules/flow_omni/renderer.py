"""Page renderer serving both the Flow Omni Dashboard (/flow/dashboard) and
the OpenAI-compatible smart router API (/flow-omni/v1/*)."""

from __future__ import annotations

import json
from urllib.parse import urlencode

import frappe
from frappe.website.page_renderers.base_template_page import BaseTemplatePage
from werkzeug.wrappers import Response

from frappe.custom_modules.flow_omni.router import handle_chat_completions, handle_models_request

DASHBOARD_PREFIX = "flow/dashboard"
API_PREFIX = "flow-omni/v1"


class FlowOmniRenderer(BaseTemplatePage):
	def can_render(self) -> bool:
		clean = (self.path or "").strip("/")
		return (
			clean == DASHBOARD_PREFIX
			or clean.startswith(f"{DASHBOARD_PREFIX}/")
			or clean == f"{API_PREFIX}/models"
			or clean == f"{API_PREFIX}/chat/completions"
		)

	def render(self):
		clean = (self.path or "").strip("/")
		request = frappe.local.request

		# OpenAI-compatible smart router endpoints
		if clean == f"{API_PREFIX}/models":
			if frappe.session.user == "Guest" and not frappe.flags.get("flow_omni_authenticated"):
				return Response(
					json.dumps({"error": {"message": "Unauthorized", "type": "auth_error"}}),
					status=401,
					mimetype="application/json",
				)
			return handle_models_request()

		if clean == f"{API_PREFIX}/chat/completions":
			if request.method != "POST":
				return Response(
					json.dumps({"error": {"message": "Method not allowed", "type": "invalid_request"}}),
					status=405,
					mimetype="application/json",
				)
			if frappe.session.user == "Guest" and not frappe.flags.get("flow_omni_authenticated"):
				return Response(
					json.dumps({"error": {"message": "Unauthorized", "type": "auth_error"}}),
					status=401,
					mimetype="application/json",
				)
			try:
				raw = request.get_data(as_text=True) or "{}"
				payload = json.loads(raw)
			except ValueError:
				return Response(
					json.dumps({"error": {"message": "Invalid JSON body", "type": "invalid_request"}}),
					status=400,
					mimetype="application/json",
				)
			return handle_chat_completions(payload, source="flow")

		# Dashboard UI (/flow/dashboard and /flow/dashboard/<tab>)
		if frappe.session.user == "Guest":
			frappe.local.flags.redirect_location = f"/login?{urlencode({'redirect-to': request.path})}"
			raise frappe.Redirect

		csrf_token = frappe.sessions.get_csrf_token()
		frappe.db.commit()  # nosemgrep: frappe-manual-commit

		tab = clean[len(DASHBOARD_PREFIX) :].strip("/") or "overview"
		desk_theme = (frappe.get_cached_value("User", frappe.session.user, "desk_theme") or "Dark").lower()
		html = frappe.render_template(
			"custom_modules/flow_omni/templates/dashboard.html",
			{
				"csrf_token": csrf_token,
				"user": frappe.session.user,
				"full_name": frappe.utils.get_fullname(frappe.session.user),
				"desk_theme": desk_theme,
				"initial_tab": tab,
				"can_admin": int(frappe.has_permission("Flow Omni Settings", "read")),
				"site_name": frappe.local.site,
			},
		)
		resp = self.build_response(html, http_status_code=200)
		resp.headers["Cache-Control"] = "no-store"
		return resp
