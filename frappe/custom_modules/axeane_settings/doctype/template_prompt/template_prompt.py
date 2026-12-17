# Copyright (c) 2026, Frappe Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class TemplatePrompt(Document):
	def validate(self) -> None:
		# the link query is already restricted to the Facturation module;
		# enforce it server side too
		doctype = frappe.db.get_value(
			"DocType",
			self.document_type,
			["module", "istable"],
			as_dict=True,
		)
		if (
			not doctype
			or doctype.module != "Facturation"
			or doctype.istable
			or "Print Format" in (self.document_type or "")
		):
			frappe.throw(_("Only Facturation document doctypes are allowed."))
