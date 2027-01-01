import re

import frappe
from frappe.model.document import Document

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class FlowOmniProvider(Document):
	def autoname(self):
		self.provider_key = (self.provider_key or "").strip().lower()
		if not SLUG_RE.match(self.provider_key):
			frappe.throw("Provider key must use lowercase letters, digits, hyphens, or underscores.")
		self.name = self.provider_key

	def validate(self):
		self.provider_key = (self.provider_key or "").strip().lower()
		if self.base_url:
			self.base_url = self.base_url.strip().rstrip("/")
		if not self.display_name:
			self.display_name = self.provider_key.replace("-", " ").title()
		if self.priority is None:
			self.priority = 100
		if self.weight is None or self.weight < 1:
			self.weight = 1
