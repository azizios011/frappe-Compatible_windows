# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe.model.document import Document


class UpdateSettings(Document):
	pass


def get_saved_credentials() -> tuple[str, str]:
	"""Return decrypted (github_pat, sudo_password) from Update Settings.

	For server-side use inside update.py only; never expose these values to
	any whitelisted API response or log output.
	"""
	if not frappe.db.exists("DocType", "Update Settings"):
		return "", ""
	try:
		doc = frappe.get_single("Update Settings")
		github_pat = (doc.get_password("github_pat", raise_exception=False) or "").strip()
		sudo_password = doc.get_password("sudo_password", raise_exception=False) or ""
		return github_pat, sudo_password
	except Exception:
		return "", ""
