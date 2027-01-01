import secrets

import frappe
from frappe.model.document import Document


class FlowOmniSettings(Document):
	def validate(self):
		if not self.router_api_key:
			self.router_api_key = f"fo-{secrets.token_urlsafe(24)}"
		if self.cooldown_seconds is None or self.cooldown_seconds < 5:
			self.cooldown_seconds = 60
		if self.max_retries is None or self.max_retries < 0:
			self.max_retries = 3
		if self.request_timeout is None or self.request_timeout < 5:
			self.request_timeout = 120
