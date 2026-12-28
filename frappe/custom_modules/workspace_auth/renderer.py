import html
import json

import frappe
from frappe.website.page_renderers.base_renderer import BaseRenderer
from frappe.website.utils import build_response

from frappe.custom_modules.workspace_auth.config import WORKSPACE_PORTALS, get_portal_config

PORTAL_PREFIX = "workspace-login"


class WorkspaceAuthRenderer(BaseRenderer):
	def can_render(self) -> bool:
		clean = (self.path or "").strip("/")
		if clean == PORTAL_PREFIX:
			return True
		if clean.startswith(f"{PORTAL_PREFIX}/"):
			slug = clean.split("/", 1)[1].strip("/")
			return get_portal_config(slug) is not None
		return False

	def render(self):
		clean = (self.path or "").strip("/")
		csrf_token = frappe.sessions.get_csrf_token()
		frappe.db.commit()

		if clean == PORTAL_PREFIX:
			page_html = self._render_index()
		else:
			slug = clean.split("/", 1)[1].strip("/")
			portal = get_portal_config(slug)
			page_html = self._render_portal(portal, csrf_token)

		resp = build_response(self.path, page_html, http_status_code=200)
		resp.headers["Cache-Control"] = "no-store"
		return resp

	def _render_index(self) -> str:
		cards = []
		for p in WORKSPACE_PORTALS:
			title = html.escape(p["title"])
			subtitle = html.escape(p["subtitle"])
			accent = html.escape(p["accent"])
			slug = html.escape(p["slug"])
			user_dt = html.escape(p["user_doctype"])
			cards.append(
				f"""
				<a href="/{PORTAL_PREFIX}/{slug}" class="card" style="--accent:{accent}">
					<span class="dot"></span>
					<div class="card-title">{title}</div>
					<div class="card-sub">{subtitle}</div>
					<div class="card-meta">/{PORTAL_PREFIX}/{slug} &middot; {user_dt}</div>
				</a>
				"""
			)
		return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Workspace Login Portals</title>
<style>
  body {{ margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:#0f1115; color:#e5e7eb; min-height:100vh; display:flex; align-items:center; justify-content:center; padding:32px 16px; }}
  .wrap {{ max-width:960px; width:100%; }}
  h1 {{ font-size:24px; margin:0 0 6px; }}
  p {{ color:#9ca3af; margin:0 0 24px; font-size:14px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(220px,1fr)); gap:14px; }}
  .card {{ display:block; text-decoration:none; color:inherit; background:#171a21; border:1px solid #262b36; border-radius:12px; padding:18px; transition:border-color .15s, transform .15s; }}
  .card:hover {{ border-color:var(--accent); transform:translateY(-2px); }}
  .dot {{ display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--accent); margin-bottom:10px; }}
  .card-title {{ font-weight:600; font-size:15px; margin-bottom:4px; }}
  .card-sub {{ color:#9ca3af; font-size:12px; margin-bottom:10px; }}
  .card-meta {{ color:#6b7280; font-size:11px; font-family:monospace; }}
</style>
</head>
<body>
  <div class="wrap">
    <h1>Workspace Login &amp; Sign Up Portals</h1>
    <p>Choose the workspace portal to sign in or create a new role-less account.</p>
    <div class="grid">{"".join(cards)}</div>
  </div>
</body>
</html>"""

	def _render_portal(self, portal: dict, csrf_token: str) -> str:
		title = html.escape(portal["title"])
		subtitle = html.escape(portal["subtitle"])
		accent = html.escape(portal["accent"])
		slug_json = json.dumps(portal["slug"])
		csrf_json = json.dumps(csrf_token)
		user_dt = html.escape(portal["user_doctype"])

		return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} &mdash; Login / Sign Up</title>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:#0f1115; color:#e5e7eb; min-height:100vh; display:flex; align-items:center; justify-content:center; padding:24px 16px; }}
  .box {{ width:100%; max-width:420px; background:#171a21; border:1px solid #262b36; border-radius:14px; padding:28px; box-shadow:0 20px 50px rgba(0,0,0,.45); }}
  .badge {{ display:inline-block; width:10px; height:10px; border-radius:50%; background:{accent}; margin-right:8px; vertical-align:middle; }}
  h1 {{ font-size:20px; margin:0 0 6px; }}
  .sub {{ color:#9ca3af; font-size:13px; margin:0 0 20px; }}
  .tabs {{ display:flex; gap:6px; background:#0f1115; padding:4px; border-radius:9px; margin-bottom:18px; border:1px solid #262b36; }}
  .tab {{ flex:1; background:transparent; color:#9ca3af; border:0; padding:8px 10px; border-radius:7px; font-size:13px; font-weight:600; cursor:pointer; }}
  .tab.active {{ background:#222631; color:#f9fafb; }}
  label {{ display:block; font-size:12px; color:#cbd5e1; margin:12px 0 5px; }}
  input {{ width:100%; padding:10px 12px; border-radius:8px; border:1px solid #2d3342; background:#0f1115; color:#f9fafb; font-size:14px; outline:none; }}
  input:focus {{ border-color:{accent}; }}
  button.submit {{ width:100%; margin-top:18px; padding:11px; border:0; border-radius:8px; background:{accent}; color:#0b0e14; font-size:14px; font-weight:700; cursor:pointer; }}
  button.submit:disabled {{ opacity:.6; cursor:not-allowed; }}
  .msg {{ margin-top:14px; font-size:13px; padding:10px 12px; border-radius:8px; display:none; }}
  .msg.err {{ display:block; background:rgba(239,68,68,.12); border:1px solid rgba(239,68,68,.35); color:#fca5a5; }}
  .msg.ok {{ display:block; background:rgba(34,197,94,.12); border:1px solid rgba(34,197,94,.35); color:#86efac; }}
  .foot {{ margin-top:18px; display:flex; justify-content:space-between; font-size:12px; color:#6b7280; }}
  .foot a {{ color:#9ca3af; text-decoration:none; }}
  .foot a:hover {{ color:#e5e7eb; }}
  .hidden {{ display:none; }}
</style>
</head>
<body>
  <div class="box">
    <h1><span class="badge"></span>{title}</h1>
    <p class="sub">{subtitle}</p>
    <div class="tabs">
      <button type="button" class="tab active" id="tab-login">Login</button>
      <button type="button" class="tab" id="tab-signup">Sign Up</button>
    </div>
    <form id="form-login">
      <label for="login-email">Email</label>
      <input id="login-email" type="email" required placeholder="you@example.com" />
      <label for="login-password">Password</label>
      <input id="login-password" type="password" required placeholder="Your password" />
      <button type="submit" class="submit">Sign In</button>
    </form>
    <form id="form-signup" class="hidden">
      <label for="signup-name">Full Name</label>
      <input id="signup-name" type="text" required placeholder="Jane Doe" />
      <label for="signup-email">Email</label>
      <input id="signup-email" type="email" required placeholder="you@example.com" />
      <label for="signup-password">Password</label>
      <input id="signup-password" type="password" minlength="6" required placeholder="Minimum 6 characters" />
      <button type="submit" class="submit">Create Account</button>
    </form>
    <div id="msg" class="msg"></div>
    <div class="foot">
      <a href="/{PORTAL_PREFIX}">&larr; All portals</a>
      <span>Records into {user_dt}</span>
    </div>
  </div>
<script>
const SLUG = {slug_json};
const CSRF = {csrf_json};
const tabLogin = document.getElementById("tab-login");
const tabSignup = document.getElementById("tab-signup");
const formLogin = document.getElementById("form-login");
const formSignup = document.getElementById("form-signup");
const msg = document.getElementById("msg");

function setMsg(text, ok) {{
  msg.textContent = text;
  msg.className = "msg " + (ok ? "ok" : "err");
}}
function clearMsg() {{ msg.textContent = ""; msg.className = "msg"; }}

tabLogin.onclick = () => {{
  tabLogin.classList.add("active"); tabSignup.classList.remove("active");
  formLogin.classList.remove("hidden"); formSignup.classList.add("hidden"); clearMsg();
}};
tabSignup.onclick = () => {{
  tabSignup.classList.add("active"); tabLogin.classList.remove("active");
  formSignup.classList.remove("hidden"); formLogin.classList.add("hidden"); clearMsg();
}};

async function callApi(method, payload) {{
  const res = await fetch("/api/method/" + method, {{
    method: "POST",
    headers: {{
      "Content-Type": "application/json",
      "X-Frappe-CSRF-Token": CSRF,
    }},
    body: JSON.stringify(payload),
  }});
  const data = await res.json();
  if (!res.ok || data.exc) {{
    let text = "Request failed.";
    if (data._server_messages) {{
      try {{
        const arr = JSON.parse(data._server_messages);
        text = JSON.parse(arr[0]).message || text;
      }} catch (e) {{}}
    }} else if (data.message && typeof data.message === "string") {{
      text = data.message;
    }}
    throw new Error(text.replace(/<[^>]+>/g, ""));
  }}
  return data.message;
}}

formLogin.onsubmit = async (e) => {{
  e.preventDefault();
  clearMsg();
  const btn = formLogin.querySelector("button");
  btn.disabled = true;
  try {{
    const out = await callApi("frappe.custom_modules.workspace_auth.api.login_workspace_user", {{
      workspace_slug: SLUG,
      email: document.getElementById("login-email").value.trim(),
      password: document.getElementById("login-password").value,
    }});
    window.location.href = out.redirect_to || "/desk";
  }} catch (err) {{
    setMsg(err.message, false);
  }} finally {{
    btn.disabled = false;
  }}
}};

formSignup.onsubmit = async (e) => {{
  e.preventDefault();
  clearMsg();
  const btn = formSignup.querySelector("button");
  btn.disabled = true;
  try {{
    const out = await callApi("frappe.custom_modules.workspace_auth.api.signup_workspace_user", {{
      workspace_slug: SLUG,
      full_name: document.getElementById("signup-name").value.trim(),
      email: document.getElementById("signup-email").value.trim(),
      password: document.getElementById("signup-password").value,
    }});
    setMsg(out.message || "Account created.", true);
    formSignup.reset();
  }} catch (err) {{
    setMsg(err.message, false);
  }} finally {{
    btn.disabled = false;
  }}
}};
</script>
</body>
</html>"""
