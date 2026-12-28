import frappe
from frappe import _
from frappe.core.doctype.navbar_settings.navbar_settings import get_app_logo
from frappe.utils import cint
from frappe.website.context import get_context as get_website_context
from frappe.website.page_renderers.base_renderer import BaseRenderer
from frappe.website.utils import build_response

from frappe.custom_modules.workspace_auth.config import WORKSPACE_PORTALS, get_portal_config

PORTAL_PREFIX = "workspace-login"

INDEX_TEMPLATE = """{% extends "templates/web.html" %}
{% block navbar %}{% endblock %}
{% block head_include %}
{{ include_style('login.bundle.css') }}
{% endblock %}
{% block page_content %}
<div class="container py-5" style="max-width: 920px;">
	<div class="flex flex-col items-center gap-2 mb-6 text-center">
		<img class="app-logo" src="{{ logo }}" alt="{{ app_name | e }}" style="max-height: 40px;">
		<h4 class="text-3xl-bold text-ink-gray-9 m-0">{{ _("Workspace Portals") }}</h4>
		<p class="text-p-base text-ink-gray-6 m-0">{{ _("Select a workspace to sign in or create an account.") }}</p>
	</div>
	<div class="row">
		{% for p in portals %}
		<div class="col-md-6 col-lg-4 mb-4">
			<a href="/{{ portal_prefix }}/{{ p.slug }}" class="page-card flex flex-col gap-2 text-left" style="text-decoration: none; height: 100%; padding: 20px;">
				<h5 class="text-lg font-semibold text-ink-gray-9 m-0">{{ _(p.title) }}</h5>
				<p class="text-p-sm text-ink-gray-6 m-0">{{ _(p.subtitle) }}</p>
				<span class="text-xs text-ink-gray-5 mt-auto">/{{ portal_prefix }}/{{ p.slug }}</span>
			</a>
		</div>
		{% endfor %}
	</div>
</div>
{% endblock %}
"""

PORTAL_TEMPLATE = """{% from "templates/includes/login/macros.html" import alert_banner %}
{% extends "templates/web.html" %}
{% block navbar %}{% endblock %}
{% block head_include %}
{{ include_style('login.bundle.css') }}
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
					<p class="page-card-subtitle text-p-base text-ink-gray-6 mb-0">{{ _(portal.title) }} &mdash; {{ _("Let's set up your account.") }}</p>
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


class WorkspaceAuthRenderer(BaseRenderer):
	def can_render(self) -> bool:
		clean = (self.path or "").strip("/")
		if clean == PORTAL_PREFIX:
			return True
		if clean.startswith(f"{PORTAL_PREFIX}/"):
			slug = clean.split("/", 1)[1].strip("/")
			return get_portal_config(slug) is not None
		return False

	def _base_context(self, title: str, csrf_token: str) -> frappe._dict:
		context = frappe._dict()
		context.no_header = True
		context.no_breadcrumbs = True
		context.hide_login = True
		context.show_footer_on_login = cint(frappe.get_website_settings("show_footer_on_login"))
		context.title = title
		context.logo = get_app_logo()
		context.app_name = (
			frappe.get_website_settings("app_name") or frappe.get_system_settings("app_name") or _("Frappe")
		)
		context.csrf_token = csrf_token
		context.portal_prefix = PORTAL_PREFIX
		context.path = self.path
		context.pathname = f"/{(self.path or '').strip('/')}"
		context.body_class = "page-login"
		context.update(get_website_context(context))
		return context

	def render(self):
		clean = (self.path or "").strip("/")
		csrf_token = frappe.sessions.get_csrf_token()
		frappe.db.commit()

		if clean == PORTAL_PREFIX:
			ctx = self._base_context(_("Workspace Portals"), csrf_token)
			ctx.portals = WORKSPACE_PORTALS
			page_html = frappe.render_template(INDEX_TEMPLATE, ctx)
		else:
			slug = clean.split("/", 1)[1].strip("/")
			portal = get_portal_config(slug)
			ctx = self._base_context(f"{portal['title']} - {_('Login')}", csrf_token)
			ctx.portal = portal
			page_html = frappe.render_template(PORTAL_TEMPLATE, ctx)

		resp = build_response(self.path, page_html, http_status_code=200)
		resp.headers["Cache-Control"] = "no-store"
		return resp
