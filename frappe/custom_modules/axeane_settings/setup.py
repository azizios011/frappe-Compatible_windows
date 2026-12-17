# Helpers for the Axeane Settings custom module (frappe/custom_modules/).

import frappe


def clear_module_map_cache():
	"""`frappe.local.app_modules` (the list of modules a migrate will sync) is loaded from a
	Redis-cached `app_modules` key at `frappe.init()` time -- *before* migrate's own
	`frappe.clear_cache()` runs. That means a migrate which adds a brand-new
	custom_modules/<folder> can silently run against a stale cached module list and skip
	syncing that folder's doctypes/workspaces/pages entirely, with no error surfaced.
	Clearing the cache key here (at the end of install/migrate) guarantees the *next*
	migrate run starts with a fresh disk scan, so a newly added custom module is picked up
	after one extra `bench migrate` instead of requiring a full site reinstall."""
	frappe.cache.delete_value("app_modules")
	frappe.cache.delete_value("installed_app_modules")


def seed_template_prompts():
	"""Ensure every registered Facturation doctype has a Template Prompt record
	backed by its code-defined prompt and metadata contract (never overwrites
	admin-edited records)."""
	if not frappe.db.exists("DocType", "Template Prompt"):
		return
	try:
		from erpnext.custom_modules.facturation.template_validators.registry import (
			get_validator,
			registered_document_types,
		)
	except ImportError:
		return

	for document_type in registered_document_types():
		if frappe.db.exists("Template Prompt", document_type):
			continue
		if not frappe.db.exists("DocType", document_type):
			continue
		validator = get_validator(document_type)
		if not validator:
			continue
		doc = frappe.get_doc(
			{
				"doctype": "Template Prompt",
				"document_type": document_type,
				"enabled": 1,
				"prompt": validator.build_default_prompt(),
			}
		)
		doc.insert(ignore_permissions=True)


def after_migrate():
	clear_module_map_cache()
	seed_template_prompts()
