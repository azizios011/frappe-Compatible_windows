import frappe
from frappe import _
from frappe.utils import escape_html, now_datetime, validate_email_address

from frappe.custom_modules.workspace_auth.config import get_portal_config


@frappe.whitelist(allow_guest=True, methods=["POST"])
def signup_workspace_user(
	workspace_slug: str,
	email: str,
	full_name: str,
	password: str,
) -> dict:
	"""Register a role-less user for a specific workspace and record them in its HRMS User DocType."""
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

	if frappe.db.exists("User", email):
		frappe.throw(_("An account with this email already exists."))

	parts = full_name.split(" ", 1)
	first_name = parts[0]
	last_name = parts[1] if len(parts) > 1 else ""

	core_user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name,
			"last_name": last_name,
			"enabled": 1,
			"user_type": "Website User",
			"new_password": password,
			"send_welcome_email": 0,
		}
	)
	core_user.flags.ignore_permissions = True
	core_user.flags.ignore_password_policy = True
	core_user.flags.no_welcome_mail = True
	core_user.insert()

	# Ensure users created via workspace signup remain pure users with NO roles
	# even if other apps attach a role on User.after_insert (e.g. Drive User).
	core_user.reload()
	if core_user.roles or core_user.user_type != "Website User":
		core_user.set("roles", [])
		core_user.user_type = "Website User"
		core_user.flags.ignore_permissions = True
		core_user.save()

	user_dt = portal["user_doctype"]
	recorded_in_hrms = False
	if frappe.db.exists("DocType", user_dt) and not frappe.db.exists(user_dt, email):
		ws_user = frappe.get_doc(
			{
				"doctype": user_dt,
				"email": email,
				"full_name": full_name,
				"first_name": first_name,
				"last_name": last_name,
				"source": "Login Portal",
				"status": "Active",
				"frappe_user_id": core_user.name,
				"created_on": now_datetime(),
			}
		)
		ws_user.flags.ignore_permissions = True
		ws_user.flags.from_portal_signup = True
		ws_user.insert()
		recorded_in_hrms = True

	frappe.db.commit()
	return {
		"ok": True,
		"email": email,
		"workspace": portal["title"],
		"user_doctype": user_dt if recorded_in_hrms else None,
		"message": _("Account created with no roles in {0}.").format(portal["title"]),
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def login_workspace_user(
	workspace_slug: str,
	email: str,
	password: str,
) -> dict:
	"""Authenticate a user via a workspace portal and return its landing route."""
	portal = get_portal_config(workspace_slug)
	if not portal:
		frappe.throw(_("Unknown workspace portal: {0}").format(workspace_slug))

	email = (email or "").strip()
	if not email or not password:
		frappe.throw(_("Email and password are required."))

	frappe.local.login_manager.authenticate(email, password)
	auth_user = frappe.local.login_manager.user

	if auth_user != "Administrator":
		user_dt = portal["user_doctype"]
		if frappe.db.exists("DocType", user_dt) and not frappe.db.exists(user_dt, auth_user):
			frappe.local.login_manager.user = "Guest"
			frappe.throw(_("Your account is not registered for the {0} portal.").format(portal["title"]), frappe.PermissionError)

		core_user_type = frappe.db.get_value("User", auth_user, "user_type")
		if core_user_type == "Website User":
			frappe.local.login_manager.user = "Guest"
			frappe.throw(
				_("Your account is pending module assignment in {0}. Please contact your administrator.").format(portal["title"]),
				frappe.PermissionError,
			)

	frappe.local.login_manager.post_login()
	return {
		"ok": True,
		"workspace": portal["title"],
		"redirect_to": portal["default_redirect"],
	}
