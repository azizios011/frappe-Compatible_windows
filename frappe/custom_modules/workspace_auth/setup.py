import frappe


def clear_module_map_cache():
	frappe.cache.delete_value("app_modules")
	frappe.cache.delete_value("installed_app_modules")


def after_migrate():
	clear_module_map_cache()
