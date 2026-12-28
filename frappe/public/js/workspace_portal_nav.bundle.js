// Quick navigation button to /workspace-login placed next to the top-right notification bell on Desk.
(function () {
	"use strict";

	const BTN_CLASS = "desktop-portal-btn";
	const PORTAL_URL = "/workspace-login";

	function inject_btn() {
		const notif = document.querySelector(".desktop-navbar .desktop-notifications");
		if (!notif || !notif.parentElement) return;
		if (notif.parentElement.querySelector(`.${BTN_CLASS}`)) return;

		const btn = document.createElement("button");
		btn.type = "button";
		btn.className = `btn-reset nav-link text-muted ${BTN_CLASS}`;
		btn.title = __("Workspace Portals");
		btn.setAttribute("aria-label", __("Workspace Portals"));
		btn.style.display = "inline-flex";
		btn.style.alignItems = "center";
		btn.style.justifyContent = "center";
		btn.innerHTML =
			'<svg class="icon icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
			'<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>' +
			'<polyline points="10 17 15 12 10 7"/>' +
			'<line x1="15" y1="12" x2="3" y2="12"/>' +
			"</svg>";

		btn.addEventListener("click", () => {
			window.location.href = PORTAL_URL;
		});

		notif.parentElement.insertBefore(btn, notif);
	}

	function boot() {
		if (!frappe.session || frappe.session.user === "Guest") return;
		inject_btn();
		$(document).on("page-change", inject_btn);

		if (!document.body.__workspace_portal_observer) {
			const observer = new MutationObserver(() => inject_btn());
			observer.observe(document.body, { childList: true, subtree: true });
			document.body.__workspace_portal_observer = observer;
		}
	}

	if (document.readyState === "complete" || document.readyState === "interactive") {
		setTimeout(boot, 0);
	} else {
		document.addEventListener("DOMContentLoaded", boot);
	}
})();
