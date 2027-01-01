# Copyright (c) 2026, Frappe Technologies and contributors
# For license information, please see license.txt

"""Whitelisted helpers for the Template Prompt system (Axeane Settings).

Every function is System Manager only and fully type-annotated. Each Facturation
doctype's default HTML/CSS (Jinja PDF) and Python (XLSX Print Designer) prompts
and canonical metadata contract live in code on its validator (erpnext app,
loaded lazily), while Template Prompt records let the admin customize either
prompt, attach a reference scan image, and copy whichever prompt they need."""

import re
import unicodedata

import frappe
from frappe import _


def prompt_filename(document_type: str, mode: str = "HTML/CSS") -> str:
	"""FACTURE_ACHAT_HTML.md / FACTURE_ACHAT_XLSX.md."""
	stripped = unicodedata.normalize("NFD", document_type or "")
	stripped = "".join(char for char in stripped if not unicodedata.combining(char))
	stripped = stripped.upper().replace(" ", "_")
	base_name = re.sub(r"[^A-Z0-9_]", "", stripped)
	if (mode or "").strip().lower() in ("python", "xlsx"):
		return f"{base_name}_XLSX.md"
	return f"{base_name}.md"


def _load_validator(document_type: str):
	"""The per-doctype validators live in the erpnext app; load lazily so a
	frappe-only site still boots."""
	try:
		from erpnext.custom_modules.facturation.template_validators.registry import get_validator
	except ImportError as error:
		frappe.throw(
			_("The template validators package is not available (erpnext app): {0}").format(error)
		)
	validator = get_validator(document_type)
	if not validator:
		frappe.throw(_("No validator for {0} yet.").format(document_type))
	return validator


def _try_load_validator(document_type: str):
	try:
		from erpnext.custom_modules.facturation.template_validators.registry import get_validator
	except ImportError:
		return None
	return get_validator(document_type)


@frappe.whitelist()
def get_default_prompt(document_type: str, mode: str = "HTML/CSS") -> str:
	"""Full code-backed AI generation prompt + metadata contract for a Facturation doctype."""
	frappe.only_for("System Manager")
	if not document_type:
		frappe.throw(_("document_type is required."))
	validator = _load_validator(document_type)
	if (mode or "").strip().lower() in ("python", "xlsx") and hasattr(validator, "build_xlsx_prompt"):
		return validator.build_xlsx_prompt()
	if hasattr(validator, "build_html_prompt"):
		return validator.build_html_prompt()
	return validator.build_default_prompt()


@frappe.whitelist()
def get_default_prompts(document_type: str) -> dict:
	"""Return both code-backed prompts for a Facturation doctype:
	{"html_prompt": "...", "xlsx_prompt": "..."}."""
	frappe.only_for("System Manager")
	if not document_type:
		frappe.throw(_("document_type is required."))
	validator = _load_validator(document_type)
	html_prompt = validator.build_html_prompt() if hasattr(validator, "build_html_prompt") else validator.build_default_prompt()
	xlsx_prompt = validator.build_xlsx_prompt() if hasattr(validator, "build_xlsx_prompt") else validator.build_default_prompt()
	return {
		"html_prompt": html_prompt,
		"xlsx_prompt": xlsx_prompt,
	}


@frappe.whitelist()
def get_template_prompt(document_type: str, mode: str = "HTML/CSS") -> dict:
	"""The enabled Template Prompt of a Facturation doctype for the requested
	mode (`HTML/CSS` or `Python`), falling back to the code-backed prompt."""
	frappe.only_for("System Manager")
	if not document_type:
		frappe.throw(_("document_type is required."))
	is_xlsx = (mode or "").strip().lower() in ("python", "xlsx")
	validator = _try_load_validator(document_type)
	fields = ["name", "enabled", "prompt", "reference_image"]
	if frappe.get_meta("Template Prompt").has_field("xlsx_prompt"):
		fields.append("xlsx_prompt")
	row = frappe.db.get_value(
		"Template Prompt",
		{"document_type": document_type},
		fields,
		as_dict=True,
	)
	if row and not row.enabled:
		frappe.throw(
			_("Template Prompt for {0} is disabled in Axeane Settings.").format(_(document_type))
		)

	raw_prompt = (row.get("xlsx_prompt") if is_xlsx else row.get("prompt")) if row else ""
	if raw_prompt and str(raw_prompt).strip():
		content = str(raw_prompt).strip()
		if validator and "# Contract reference" not in content:
			content = f"{content}\n\n{validator.describe_contract()}"
	elif validator:
		if is_xlsx and hasattr(validator, "build_xlsx_prompt"):
			content = validator.build_xlsx_prompt()
		elif hasattr(validator, "build_html_prompt"):
			content = validator.build_html_prompt()
		else:
			content = validator.build_default_prompt()
	else:
		frappe.throw(
			_("No enabled Template Prompt for {0}. Create it in Axeane Settings.").format(
				_(document_type)
			)
		)

	return {
		"filename": prompt_filename(document_type, mode="Python" if is_xlsx else "HTML/CSS"),
		"mode": "Python" if is_xlsx else "HTML/CSS",
		"content": content,
		"image_url": (row.reference_image or "") if row else "",
	}


@frappe.whitelist()
def get_contract_reference(document_type: str) -> str:
	"""Markdown facts generated from the validator's own registry: canonical
	fields, allowed types, filters, forbidden constructs. Never instructions."""
	frappe.only_for("System Manager")
	if not document_type:
		frappe.throw(_("document_type is required."))
	return _load_validator(document_type).describe_contract()
