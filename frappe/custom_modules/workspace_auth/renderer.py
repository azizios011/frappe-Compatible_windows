import frappe
from frappe import _
from frappe.core.doctype.navbar_settings.navbar_settings import get_app_logo
from frappe.utils import cint
from frappe.website.page_renderers.base_template_page import BaseTemplatePage

from frappe.custom_modules.workspace_auth.config import WORKSPACE_PORTALS, get_portal_config

PORTAL_PREFIX = "workspace-login"

INDEX_TEMPLATE = """{% extends "templates/web.html" %}
{% block navbar %}{% endblock %}
{% block head_include %}
{{ include_style('login.bundle.css') }}
<script>
(function () {
	var mode = ({{ desk_theme | tojson }} || "light").toLowerCase();
	var root = document.documentElement;
	function apply() {
		var resolved = mode === "automatic"
			? (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")
			: mode;
		root.setAttribute("data-theme-mode", mode);
		root.setAttribute("data-theme", resolved === "dark" ? "dark" : "light");
	}
	apply();
	if (mode === "automatic" && window.matchMedia) {
		var mq = window.matchMedia("(prefers-color-scheme: dark)");
		if (mq.addEventListener) mq.addEventListener("change", apply);
	}
})();
</script>
<style>
html[data-theme="dark"] body {
	background-color: var(--bg-color);
	color: var(--text-color);
	color-scheme: dark;
}
html[data-theme="dark"] .page-card {
	background-color: var(--surface-gray-1);
	border: 1px solid var(--outline-gray-1);
	border-radius: var(--radius-lg);
}
html[data-theme="dark"] a.page-card:hover {
	background-color: var(--surface-gray-2);
	border-color: var(--outline-gray-2);
}
</style>
{% endblock %}
{% block page_content %}
<div class="container py-5" style="max-width: 920px;">
	{% if can_go_to_desk %}
	<div class="mb-4">
		<a href="/desk" class="text-p-sm text-ink-gray-6" style="display: inline-flex; align-items: center; gap: 6px; text-decoration: none;">
			<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
				<line x1="19" y1="12" x2="5" y2="12"></line>
				<polyline points="12 19 5 12 12 5"></polyline>
			</svg>
			<span>{{ _("Back to Desk") }}</span>
		</a>
	</div>
	{% endif %}
	<div class="flex flex-col items-center gap-2 mb-6 text-center">
		<img class="app-logo" src="{{ logo }}" alt="{{ app_name | e }}" style="max-height: 40px;">
		<h4 class="text-3xl-bold text-ink-gray-9 m-0">{{ _("Workspace Portals") }}</h4>
		<p class="text-p-base text-ink-gray-6 m-0">
			{{ _("Select a workspace portal to set your password or sign in.") }}
			&middot; <a href="/login">{{ _("System Login") }}</a>
		</p>
	</div>
	<div class="row">
		{% for p in portals %}
		<div class="col-md-6 col-lg-4 mb-4">
			<a href="/{{ portal_prefix }}/{{ p.slug }}" class="page-card flex flex-col gap-2 text-left" style="text-decoration: none; height: 100%; padding: 20px;">
				<div class="flex items-center justify-between gap-2">
					<h5 class="text-lg font-semibold text-ink-gray-9 m-0">{{ _(p.title) }}</h5>
					<span class="indicator-pill {{ 'green' if p.ready else 'gray' }}">{{ _("Active") if p.ready else _("Pending") }}</span>
				</div>
				<p class="text-p-sm text-ink-gray-6 m-0">{{ _(p.subtitle) }}</p>
				<span class="text-xs text-ink-gray-5 mt-auto">/{{ portal_prefix }}/{{ p.slug }} &middot; {{ p.default_redirect }}</span>
			</a>
		</div>
		{% endfor %}
	</div>
</div>
{% endblock %}
"""

PORTAL_TEMPLATE = """{% extends "templates/web.html" %}
{% block navbar %}{% endblock %}
{% block head_include %}
{{ include_style('login.bundle.css') }}
<script>
(function () {
	var mode = ({{ desk_theme | tojson }} || "light").toLowerCase();
	var root = document.documentElement;
	function apply() {
		var resolved = mode === "automatic"
			? (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")
			: mode;
		root.setAttribute("data-theme-mode", mode);
		root.setAttribute("data-theme", resolved === "dark" ? "dark" : "light");
	}
	apply();
	if (mode === "automatic" && window.matchMedia) {
		var mq = window.matchMedia("(prefers-color-scheme: dark)");
		if (mq.addEventListener) mq.addEventListener("change", apply);
	}
})();
</script>
<style>
html[data-theme="dark"] body {
	background-color: var(--bg-color);
	color: var(--text-color);
	color-scheme: dark;
}
html[data-theme="dark"] .page-card {
	background-color: var(--surface-gray-1);
	border: 1px solid var(--outline-gray-1);
	border-radius: var(--radius-lg);
}
html[data-theme="dark"] a.page-card:hover {
	background-color: var(--surface-gray-2);
	border-color: var(--outline-gray-2);
}
</style>
{% endblock %}
{% block page_content %}
<div>
	<section class="for-login" id="section-login">
		<div class="login-content page-card flex flex-col gap-5">
			<div class="page-card-head flex flex-col items-start gap-4 text-left">
				<img class="app-logo" src="{{ logo }}" alt="{{ app_name | e }}">
				<div class="page-card-head-text flex flex-col gap-1.5 w-full">
					<h4 class="text-3xl-bold text-ink-gray-9 w-full mt-0 mb-0">{{ _(portal.title) }}</h4>
					<p class="page-card-subtitle text-p-base text-ink-gray-6 mb-0">{{ _(portal.subtitle) }}</p>
				</div>
			</div>
			<form class="form-signin form-login flex flex-col gap-8" id="ws-form-login" role="form" novalidate>
				<div class="page-card-body flex flex-col gap-4">
					<div id="login-msg" class="text-base text-ink-red-8 mb-0" style="display: none;"></div>
					<div class="form-group flex flex-col items-start gap-1.5 mb-0">
						<label class="text-base text-ink-gray-5 w-full mb-0" for="ws_login_email">{{ _("Email") }}</label>
						<div class="email-field w-full">
							<input type="email" id="ws_login_email" class="form-control"
								placeholder="{{ _('jane@example.com') }}" required autofocus autocomplete="username">
						</div>
					</div>
					<div class="form-group flex flex-col items-start gap-1.5 mb-0">
						<label class="text-base text-ink-gray-5 w-full mb-0" for="ws_login_password">{{ _("Password") }}</label>
						<div class="password-field w-full">
							<input type="password" id="ws_login_password" class="form-control"
								placeholder="••••••••" autocomplete="current-password" required>
							<svg toggle="#ws_login_password" class="icon icon-sm toggle-password" xmlns="http://www.w3.org/2000/svg">
								<use href="#icon-eye"></use>
							</svg>
						</div>
					</div>
				</div>
				<div class="page-card-actions flex flex-col gap-3">
					<button class="es-button w-full" data-variant="solid" type="submit">{{ _("Continue") }}</button>
				</div>
			</form>
			<div class="text-center sign-up-message text-p-sm text-ink-gray-6 mt-auto mb-0">
				{{ _("Don't have an account?") }}
				<a href="#signup" id="go-signup" class="text-p-sm-semibold text-ink-gray-6">{{ _("Sign up") }}</a>
				<div class="mt-2">
					<a href="/{{ portal_prefix }}" class="text-base text-ink-gray-5">{{ _("All portals") }}</a>
				</div>
			</div>
		</div>
	</section>

	<section class="for-signup" id="section-signup" style="display: none;">
		<div class="login-content page-card flex flex-col gap-5">
			<div class="page-card-head flex flex-col items-start gap-4 text-left">
				<img class="app-logo" src="{{ logo }}" alt="{{ app_name | e }}">
				<div class="page-card-head-text flex flex-col gap-1.5 w-full">
					<h4 class="text-3xl-bold text-ink-gray-9 w-full mt-0 mb-0">{{ _("Sign Up") }}</h4>
					<p class="page-card-subtitle text-p-base text-ink-gray-6 mb-0">{{ _(portal.title) }} &mdash; {{ _("Enter your invited email to set your password.") }}</p>
				</div>
			</div>
			<form class="form-signin flex flex-col gap-8" id="ws-form-signup" role="form" novalidate>
				<div class="page-card-body flex flex-col gap-4">
					<div id="signup-msg" class="text-base mb-0" style="display: none;"></div>
					<div class="form-group flex flex-col items-start gap-1.5 mb-0">
						<label class="text-base text-ink-gray-5 w-full mb-0" for="ws_signup_name">{{ _("Full Name") }}</label>
						<input type="text" id="ws_signup_name" class="form-control"
							placeholder="{{ _('Jane Doe') }}" required autocomplete="name">
					</div>
					<div class="form-group flex flex-col items-start gap-1.5 mb-0">
						<label class="text-base text-ink-gray-5 w-full mb-0" for="ws_signup_email">{{ _("Email") }}</label>
						<div class="email-field w-full">
							<input type="email" id="ws_signup_email" class="form-control"
								placeholder="{{ _('jane@example.com') }}" required autocomplete="email">
						</div>
					</div>
					<div class="form-group flex flex-col items-start gap-1.5 mb-0">
						<label class="text-base text-ink-gray-5 w-full mb-0" for="ws_signup_password">{{ _("Password") }}</label>
						<div class="password-field w-full">
							<input type="password" id="ws_signup_password" class="form-control"
								placeholder="••••••••" minlength="6" required autocomplete="new-password">
							<svg toggle="#ws_signup_password" class="icon icon-sm toggle-password" xmlns="http://www.w3.org/2000/svg">
								<use href="#icon-eye"></use>
							</svg>
						</div>
					</div>
				</div>
				<div class="page-card-actions flex flex-col gap-3">
					<button class="es-button w-full" data-variant="solid" type="submit">{{ _("Sign up") }}</button>
				</div>
			</form>
			<div class="text-center sign-up-message text-p-sm text-ink-gray-6 mt-auto mb-0">
				{{ _("Already have an account?") }}
				<a href="#login" id="go-login" class="text-p-sm-semibold text-ink-gray-6">{{ _("Login") }}</a>
				<div class="mt-2">
					<a href="/{{ portal_prefix }}" class="text-base text-ink-gray-5">{{ _("All portals") }}</a>
				</div>
			</div>
		</div>
	</section>
</div>
<script>
(function () {
	const SLUG = {{ portal.slug | tojson }};
	const CSRF = {{ csrf_token | tojson }};
	const secLogin = document.getElementById("section-login");
	const secSignup = document.getElementById("section-signup");
	const loginMsg = document.getElementById("login-msg");
	const signupMsg = document.getElementById("signup-msg");

	function showSection(mode) {
		secLogin.style.display = mode === "signup" ? "none" : "block";
		secSignup.style.display = mode === "signup" ? "block" : "none";
		loginMsg.style.display = "none";
		signupMsg.style.display = "none";
	}

	function setMsg(el, text, ok) {
		el.textContent = text;
		el.className = ok ? "text-base text-ink-green-7 mb-0" : "text-base text-ink-red-8 mb-0";
		el.style.display = "block";
	}

	window.addEventListener("hashchange", function () {
		showSection(window.location.hash === "#signup" ? "signup" : "login");
	});
	if (window.location.hash === "#signup") {
		showSection("signup");
	}

	document.querySelectorAll(".toggle-password").forEach(function (icon) {
		icon.addEventListener("click", function () {
			const input = document.querySelector(icon.getAttribute("toggle"));
			if (!input) return;
			const isPwd = input.getAttribute("type") === "password";
			input.setAttribute("type", isPwd ? "text" : "password");
			const use = icon.querySelector("use");
			if (use) use.setAttribute("href", isPwd ? "#icon-eye-off" : "#icon-eye");
		});
	});

	async function callApi(method, payload) {
		const token = (window.frappe && frappe.csrf_token) || CSRF;
		const res = await fetch("/api/method/" + method, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-Frappe-CSRF-Token": token,
			},
			body: JSON.stringify(payload),
		});
		const data = await res.json();
		if (!res.ok || data.exc) {
			let text = "Request failed.";
			if (data._server_messages) {
				try {
					const arr = JSON.parse(data._server_messages);
					text = JSON.parse(arr[0]).message || text;
				} catch (e) {}
			} else if (data.message && typeof data.message === "string") {
				text = data.message;
			}
			throw new Error(text.replace(/<[^>]+>/g, ""));
		}
		return data.message;
	}

	document.getElementById("ws-form-login").addEventListener("submit", async function (e) {
		e.preventDefault();
		loginMsg.style.display = "none";
		const btn = this.querySelector("button[type='submit']");
		btn.disabled = true;
		try {
			const out = await callApi("frappe.custom_modules.workspace_auth.api.login_workspace_user", {
				workspace_slug: SLUG,
				email: document.getElementById("ws_login_email").value.trim(),
				password: document.getElementById("ws_login_password").value,
			});
			window.location.href = out.redirect_to || "/desk";
		} catch (err) {
			setMsg(loginMsg, err.message, false);
		} finally {
			btn.disabled = false;
		}
	});

	document.getElementById("ws-form-signup").addEventListener("submit", async function (e) {
		e.preventDefault();
		signupMsg.style.display = "none";
		const btn = this.querySelector("button[type='submit']");
		btn.disabled = true;
		try {
			const out = await callApi("frappe.custom_modules.workspace_auth.api.signup_workspace_user", {
				workspace_slug: SLUG,
				full_name: document.getElementById("ws_signup_name").value.trim(),
				email: document.getElementById("ws_signup_email").value.trim(),
				password: document.getElementById("ws_signup_password").value,
			});
			setMsg(signupMsg, out.message || "Account created.", true);
			this.reset();
		} catch (err) {
			setMsg(signupMsg, err.message, false);
		} finally {
			btn.disabled = false;
		}
	});
})();
</script>
{% endblock %}
"""


class WorkspaceAuthRenderer(BaseTemplatePage):
	def can_render(self) -> bool:
		clean = (self.path or "").strip("/")
		if clean == PORTAL_PREFIX:
			return True
		if clean.startswith(f"{PORTAL_PREFIX}/"):
			slug = clean.split("/", 1)[1].strip("/")
			return get_portal_config(slug) is not None
		return False

	def _prepare_context(self, title: str, csrf_token: str) -> None:
		self.init_context()
		self.context.no_header = True
		self.context.no_breadcrumbs = True
		self.context.hide_login = True
		self.context.show_footer_on_login = cint(frappe.get_website_settings("show_footer_on_login"))
		self.context.title = title
		self.context.logo = get_app_logo()
		self.context.app_name = (
			frappe.get_website_settings("app_name") or frappe.get_system_settings("app_name") or _("Frappe")
		)
		self.context.csrf_token = csrf_token
		self.context.portal_prefix = PORTAL_PREFIX
		self.context.body_class = "page-login"
		user = frappe.session.user
		is_logged_in = bool(user and user != "Guest")
		self.context.can_go_to_desk = bool(
			is_logged_in
			and frappe.get_cached_value("User", user, "user_type") == "System User"
		)
		desk_theme = (
			frappe.get_cached_value("User", user, "desk_theme") if is_logged_in else "Automatic"
		)
		self.context.desk_theme = (desk_theme or "Light").lower()
		self.post_process_context()

	def render(self):
		clean = (self.path or "").strip("/")
		csrf_token = frappe.sessions.get_csrf_token()
		frappe.db.commit()

		if clean == PORTAL_PREFIX:
			self._prepare_context(_("Workspace Portals"), csrf_token)
			self.context.portals = WORKSPACE_PORTALS
			page_html = frappe.render_template(INDEX_TEMPLATE, self.context)
		else:
			slug = clean.split("/", 1)[1].strip("/")
			portal = get_portal_config(slug)
			self._prepare_context(f"{portal['title']} - {_('Login')}", csrf_token)
			self.context.portal = portal
			page_html = frappe.render_template(PORTAL_TEMPLATE, self.context)

		page_html = self.add_csrf_token(page_html)
		resp = self.build_response(page_html, http_status_code=200)
		resp.headers["Cache-Control"] = "no-store"
		return resp
