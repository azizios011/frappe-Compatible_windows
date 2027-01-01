"""Injects a minimal floating Chat | Dashboard switcher pill on /flow without editing Flow UI."""

from __future__ import annotations

import frappe

FLOATING_PILL_SNIPPET = """
<style id="flow-omni-pill-style">
#flow-omni-floating-nav {
	position: fixed;
	top: 12px;
	left: 50%;
	transform: translateX(-50%);
	z-index: 2147483000;
	display: inline-flex;
	align-items: center;
	gap: 2px;
	padding: 3px;
	border-radius: 9999px;
	background: rgba(24, 24, 24, 0.86);
	border: 1px solid #2e2e2e;
	box-shadow: 0 6px 24px rgba(0, 0, 0, 0.35);
	backdrop-filter: blur(12px);
	-webkit-backdrop-filter: blur(12px);
	font-family: InterVariable, Inter, system-ui, -apple-system, sans-serif;
	font-size: 12px;
	line-height: 1;
	user-select: none;
	pointer-events: auto;
}
#flow-omni-floating-nav a {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	padding: 6px 13px;
	border-radius: 9999px;
	color: #a3a3a3;
	text-decoration: none;
	font-weight: 500;
	transition: background 140ms ease, color 140ms ease;
}
#flow-omni-floating-nav a:hover {
	color: #f5f5f5;
	background: rgba(255, 255, 255, 0.06);
}
#flow-omni-floating-nav a.fo-active {
	background: #2e2e2e;
	color: #fafafa;
	box-shadow: 0 1px 2px rgba(0, 0, 0, 0.35);
}
#flow-omni-floating-nav svg {
	width: 13px;
	height: 13px;
	flex-shrink: 0;
}
@media (prefers-color-scheme: light) {
	html[data-theme="light"] #flow-omni-floating-nav {
		background: rgba(255, 255, 255, 0.88);
		border-color: #e2e2e2;
		box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08);
	}
	html[data-theme="light"] #flow-omni-floating-nav a { color: #666; }
	html[data-theme="light"] #flow-omni-floating-nav a:hover { color: #171717; background: rgba(0,0,0,0.04); }
	html[data-theme="light"] #flow-omni-floating-nav a.fo-active { background: #171717; color: #fff; }
}
</style>
<nav id="flow-omni-floating-nav" aria-label="Flow view switcher">
	<a href="/flow" class="fo-active" id="fo-pill-chat" onclick="event.preventDefault();event.stopPropagation();window.location.assign('/flow');">
		<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
		<span>Chat</span>
	</a>
	<a href="/flow/dashboard/runs" id="fo-pill-runs" onclick="event.preventDefault();event.stopPropagation();window.location.assign('/flow/dashboard/runs');">
		<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
		<span>Agent Runs</span>
	</a>
	<a href="/flow/dashboard" id="fo-pill-dashboard" onclick="event.preventDefault();event.stopPropagation();window.location.assign('/flow/dashboard');">
		<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>
		<span>Dashboard</span>
	</a>
</nav>
"""


def inject_floating_nav(response, request) -> None:
	"""Attach the floating Chat | Dashboard switcher pill only on /flow chat pages."""
	try:
		path = (request.path or "").rstrip("/")
		if (
			request.method != "GET"
			or response.status_code != 200
			or response.mimetype != "text/html"
			or not (path == "/flow" or (path.startswith("/flow/") and not path.startswith("/flow/dashboard")))
			or frappe.session.user == "Guest"
		):
			return
		data = response.get_data(as_text=True)
		if "flow-omni-floating-nav" in data:
			return
		head, body_end, tail = data.rpartition("</body>")
		if body_end:
			response.set_data(head + FLOATING_PILL_SNIPPET + body_end + tail)
	except Exception:
		pass
