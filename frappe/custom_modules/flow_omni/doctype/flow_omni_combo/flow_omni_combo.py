import json
import re

import frappe
from frappe.model.document import Document

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class FlowOmniCombo(Document):
	def autoname(self):
		self.combo_name = (self.combo_name or "").strip().lower()
		if not SLUG_RE.match(self.combo_name):
			frappe.throw("Combo name must use lowercase letters, digits, hyphens, or underscores.")
		self.name = self.combo_name

	def validate(self):
		self.combo_name = (self.combo_name or "").strip().lower()
		if not self.display_name:
			self.display_name = self.combo_name.replace("-", " ").title()
		raw = self.targets_json or "[]"
		try:
			parsed = json.loads(raw) if isinstance(raw, str) else raw
		except ValueError:
			frappe.throw("Targets must be valid JSON.")
		if not isinstance(parsed, list):
			frappe.throw("Targets must be a JSON array.")
		self.targets_json = json.dumps(parsed)

	def get_targets(self) -> list[dict]:
		try:
			data = json.loads(self.targets_json or "[]")
			return data if isinstance(data, list) else []
		except ValueError:
			return []
