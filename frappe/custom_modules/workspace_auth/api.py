import frappe
from frappe import _
from frappe.utils import cint, escape_html, validate_email_address
from frappe.utils.password import update_password

from frappe.custom_modules.workspace_auth.config import get_portal_config


@frappe.whitelist(allow_guest=True, methods=["POST"])
def signup_workspace_user(
	workspace_slug: str,
	email: str,
	full_name: str,
	password: str,
) -> dict:
	"""Activate a pre-registered workspace user by letting them set their own password."""
	portal = get_portal_config(workspace_slug)
	if not portal:
		frappe.throw(_("Unknown workspace portal: {0}").format(workspace_slug))

	email = (email or "").strip().lower()
	full_name = escape_html((full_name or "").strip())
	validate_email_address(email, throw=True)

	if not full_name:
		frappe.throw(_("Full name is required."))
	if not password or len(password) < 6:
		frappe.throw(_("Password must be at least 6 characters long."))

	user_dt = portal["user_doctype"]
	if not frappe.db.exists("DocType", user_dt):
		frappe.throw(_("Workspace user registry ({0}) is not installed.").format(user_dt))

	ws_user_name = frappe.db.get_value(user_dt, {"email": email}, "name")
	if not ws_user_name:
		frappe.throw(
			_("This email is not registered for {0}. Please contact your administrator to add it first.").format(
				portal["title"]
			),
			frappe.PermissionError,
		)

	ws_user = frappe.get_doc(user_dt, ws_user_name)
	if cint(ws_user.get("password_set")):
		frappe.throw(_("This account is already activated. Please sign in."))
	if ws_user.get("status") == "Disabled":
		frappe.throw(_("This account is disabled."), frappe.PermissionError)

	parts = full_name.split(" ", 1)
	first_name = parts[0]
	last_name = parts[1] if len(parts) > 1 else ""

	core_user_id = ws_user.get("frappe_user_id") or frappe.db.get_value("User", {"email": email}, "name")
	if core_user_id and frappe.db.exists("User", core_user_id):
		core_user = frappe.get_doc("User", core_user_id)
		core_user.first_name = first_name
		core_user.last_name = last_name
		core_user.enabled = 1
		core_user.flags.ignore_permissions = True
		core_user.save()
	else:
		core_user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"last_name": last_name,
				"enabled": 1,
				"user_type": "Website User",
				"send_welcome_email": 0,
			}
		)
		core_user.flags.ignore_permissions = True
		core_user.flags.no_welcome_mail = True
		core_user.insert()
		core_user.reload()
		if core_user.roles or core_user.user_type != "Website User":
			core_user.set("roles", [])
			core_user.user_type = "Website User"
			core_user.flags.ignore_permissions = True
			core_user.save()

	update_password(core_user.name, password)

	ws_user.full_name = full_name
	ws_user.first_name = first_name
	ws_user.last_name = last_name
	ws_user.frappe_user_id = core_user.name
	ws_user.source = "Login Portal"
	ws_user.password_set = 1
	ws_user.flags.ignore_permissions = True
	ws_user.save()

	frappe.db.commit()
	return {
		"ok": True,
		"email": email,
		"workspace": portal["title"],
		"user_doctype": user_dt,
		"message": _("Password created for {0}. You can now sign in.").format(portal["title"]),
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def login_workspace_user(
	workspace_slug: str,
	email: str,
	password: str,
) -> dict:
	"""Authenticate a pre-registered user via their workspace portal."""
	portal = get_portal_config(workspace_slug)
	if not portal:
		frappe.throw(_("Unknown workspace portal: {0}").format(workspace_slug))

	email = (email or "").strip().lower()
	if not email or not password:
		frappe.throw(_("Email and password are required."))

	frappe.local.login_manager.authenticate(email, password)
	auth_user = frappe.local.login_manager.user
	auth_email = (frappe.db.get_value("User", auth_user, "email") or email).strip().lower()

	if auth_user != "Administrator":
		user_dt = portal["user_doctype"]
		if frappe.db.exists("DocType", user_dt) and not frappe.db.exists(user_dt, {"email": auth_email}):
			frappe.local.login_manager.user = "Guest"
			frappe.throw(
				_("Your account is not registered for the {0} portal.").format(portal["title"]),
				frappe.PermissionError,
			)

		core_user_type = frappe.db.get_value("User", auth_user, "user_type")
		if core_user_type == "Website User":
			frappe.local.login_manager.user = "Guest"
			frappe.throw(
				_("Your account is pending module assignment in {0}. Please contact your administrator.").format(
					portal["title"]
				),
				frappe.PermissionError,
			)

	frappe.local.login_manager.post_login()
	return {
		"ok": True,
		"workspace": portal["title"],
		"redirect_to": portal["default_redirect"],
	}
