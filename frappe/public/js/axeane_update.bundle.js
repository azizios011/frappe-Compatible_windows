// Axeane update utility: a native dock button next to the accounting context
// selector (erpnext's axeane_context bundle) to check the configured fork
// remotes for new commits and run `bench update --reset` from the browser.
(function () {
	"use strict";

	const API = "frappe.custom_modules.axeane_settings.update";
	const STATUS_POLL_MS = 1500;
	const MAX_POLL_FAILURES = 60;

	window.axeane = window.axeane || {};

	let dialog = null;
	let poll_timer = null;
	let poll_failures = 0;

	function esc(value) {
		return frappe.utils.escape_html(value === null || value === undefined ? "" : String(value));
	}

	function can_update() {
		if (!frappe.session || !frappe.session.user || frappe.session.user === "Guest") {
			return false;
		}
		return (
			frappe.session.user === "Administrator" ||
			(frappe.user && frappe.user.has_role("System Manager"))
		);
	}

	// ── native dock button ───────────────────────────────────────────────────

	function inject_css() {
		if (frappe.__axeane_update_css) return;
		frappe.__axeane_update_css = true;
		$(`<style>
			.axeane-update-apps { width: 100%; border-collapse: collapse; }
			.axeane-update-apps td {
				padding: 8px 6px;
				border-bottom: 1px solid var(--border-color, #d1d8dd);
				vertical-align: top;
			}
			.axeane-update-apps tr:last-child td { border-bottom: 0; }
			.axeane-update-app-name { font-weight: 600; }
			.axeane-update-meta {
				color: var(--text-muted, #6c757d);
				font-size: var(--text-xs, 11px);
				margin-top: 2px;
			}
			.axeane-update-log {
				max-height: 260px;
				overflow: auto;
				margin: 8px 0 0;
				padding: 10px 12px;
				border: 1px solid var(--border-color, #d1d8dd);
				border-radius: var(--border-radius, 6px);
				background: var(--subtle-fg, #f4f5f6);
				color: var(--text-color, #1f272e);
				font-size: var(--text-xs, 11px);
				line-height: 1.45;
				white-space: pre-wrap;
				word-break: break-word;
			}
		</style>`).appendTo("head");
	}

	function find_dock() {
		return frappe.ui && frappe.ui.sidebar && frappe.ui.sidebar.dock;
	}

	function make_update_button(dock) {
		const $btn = dock.make_utility({
			label: __("Mise à jour"),
			icon: "refresh-cw",
			css_class: "axeane-update-utility",
		});
		$btn.on("click", open_update_dialog);
		return $btn;
	}

	function place_update_button($utilities, dock) {
		if (!can_update()) {
			$utilities.find(".axeane-update-utility").remove();
			return;
		}
		let $btn = $utilities.find(".axeane-update-utility");
		if (!$btn.length) {
			if (!dock || typeof dock.make_utility !== "function") return;
			$btn = make_update_button(dock);
		}
		const $context = $utilities.find(".axeane-context-utility");
		if ($context.length) {
			if ($btn.prev()[0] !== $context[0]) {
				$context.after($btn);
			}
			return;
		}
		const $search = $utilities.find(".navbar-modal-search-mobile");
		const $bell = $utilities.find(".sidebar-notification");
		if ($search.length) {
			if ($btn.prev()[0] !== $search[0]) $search.after($btn);
		} else if ($bell.length) {
			if ($btn.next()[0] !== $bell[0]) $bell.before($btn);
		} else if (!$btn.parent().length) {
			$utilities.append($btn);
		}
	}

	function observe_utilities($utilities, dock) {
		if ($utilities[0].__axeane_update_observer) return;
		const Observer = window.MutationObserver || window.WebKitMutationObserver;
		if (!Observer) return;
		const observer = new Observer(() => place_update_button($utilities, dock));
		observer.observe($utilities[0], { childList: true });
		$utilities[0].__axeane_update_observer = observer;
	}

	function ensure_update_button(dock) {
		if (!dock || !dock.$dock) return;
		const $utilities = dock.$dock.find(".dock-utilities");
		if (!$utilities.length) return;
		observe_utilities($utilities, dock);
		place_update_button($utilities, dock);
	}

	function setup_dock() {
		const Dock = frappe.ui && frappe.ui.Dock;
		if (!Dock || !Dock.prototype) return false;
		if (!Dock.prototype.__axeane_update_patched) {
			Dock.prototype.__axeane_update_patched = true;
			const original = Dock.prototype.render_utilities;
			Dock.prototype.render_utilities = function () {
				const result = original.apply(this, arguments);
				try {
					ensure_update_button(this);
				} catch (error) {
					console.warn("axeane-update: dock insert failed", error);
				}
				return result;
			};
		}
		const dock = find_dock();
		if (dock && dock.$dock) {
			try {
				ensure_update_button(dock);
			} catch (error) {
				console.warn("axeane-update: dock insert failed", error);
			}
		}
		return true;
	}

	// ── native dialogs ───────────────────────────────────────────────────────

	function stop_polling() {
		if (poll_timer) {
			clearTimeout(poll_timer);
			poll_timer = null;
		}
	}

	function create_dialog(title) {
		stop_polling();
		if (dialog) {
			const old = dialog;
			dialog = null;
			old.hide();
		}
		const d = new frappe.ui.Dialog({
			title: title || __("Mise à jour"),
			size: "large",
			secondary_action_label: __("Fermer"),
			secondary_action() {
				d.hide();
			},
		});
		dialog = d;
		d.onhide = () => {
			if (dialog === d) {
				dialog = null;
				stop_polling();
			}
		};
		return d;
	}

	function show_loading(message) {
		const d = create_dialog(__("Mise à jour"));
		d.$body.html(`<p class="text-muted" style="margin: 0;">${esc(message)}</p>`);
		d.show();
	}

	function show_error(message) {
		const d = create_dialog(__("Mise à jour"));
		d.$body.html(`<div class="alert alert-danger" role="alert">${esc(message)}</div>`);
		d.show();
	}

	function app_rows(apps) {
		if (!apps.length) {
			return `<p class="text-muted">${esc(
				__("Aucune application git trouvée dans ce bench.")
			)}</p>`;
		}
		const rows = apps
			.map((app) => {
				let pill;
				let detail = "";
				if (app.status === "update_available") {
					pill = `<span class="indicator-pill orange">${esc(
						__("Mise à jour disponible")
					)}</span>`;
					detail = `<div class="axeane-update-meta">${esc(
						__("Actuel {0} → distant {1}", [
							app.current_commit || "?",
							app.remote_commit || "?",
						])
					)}</div>`;
				} else if (app.status === "up_to_date") {
					pill = `<span class="indicator-pill green">${esc(__("À jour"))}</span>`;
					if (app.current_commit) {
						detail = `<div class="axeane-update-meta">${esc(app.current_commit)}</div>`;
					}
				} else {
					pill = `<span class="indicator-pill red">${esc(__("Erreur"))}</span>`;
					detail = `<div class="axeane-update-meta">${esc(app.error || "")}</div>`;
				}
				if (app.dirty) {
					detail += `<div class="axeane-update-meta">${esc(
						__("Modifications locales non commitées")
					)}</div>`;
				}
				const branch = app.branch ? esc(app.branch) : "";
				const remoteBranch = app.remote_branch ? ` / ${esc(app.remote_branch)}` : "";
				const remote = app.remote ? ` · ${esc(app.remote)}` : "";
				return `<tr>
					<td>
						<div class="axeane-update-app-name">${esc(app.app)}</div>
						<div class="axeane-update-meta">${branch}${remoteBranch}${remote}</div>
					</td>
					<td>${pill}${detail}</td>
				</tr>`;
			})
			.join("");
		return `<table class="axeane-update-apps"><tbody>${rows}</tbody></table>`;
	}

	function render_check_result(result) {
		const apps = result.apps || [];
		const updates = result.updates_available || 0;
		const errors = result.errors || 0;
		const dirty_apps = result.dirty_apps || [];

		const d = create_dialog(__("Mise à jour"));
		let html = "";
		if (updates > 0) {
			html += `<div class="alert alert-warning" role="alert">${esc(
				__("{0} mise(s) à jour disponible(s).", [updates])
			)}</div>`;
		} else if (errors > 0) {
			html += `<div class="alert alert-danger" role="alert">${esc(
				__("Impossible de vérifier toutes les applications.")
			)}</div>`;
		} else {
			html += `<div class="alert alert-success" role="alert">${esc(
				__("Toutes les applications sont à jour.")
			)}</div>`;
		}

		if (dirty_apps.length && updates > 0) {
			html += `<div class="alert alert-warning" role="alert">${esc(
				__(
					"Des modifications locales non commitées dans {0} seront écrasées par la mise à jour (git reset --hard).",
					[dirty_apps.join(", ")]
				)
			)}</div>`;
		}

		html += app_rows(apps);
		d.$body.html(html);

		if (updates > 0) {
			d.set_primary_action(__("Mettre à jour maintenant"), () => start_update());
		}
		d.show();
	}

	function elapsed_text(started_at) {
		const started = Number(started_at);
		if (!started) return "";
		const seconds = Math.max(0, Math.round(Date.now() / 1000 - started));
		if (seconds < 60) return __("{0} s", [seconds]);
		const minutes = Math.floor(seconds / 60);
		const rest = seconds % 60;
		return __("{0} min {1} s", [minutes, rest]);
	}

	function log_text(log) {
		const clean = String(log || "")
			.replace(/\u001b\[[0-9;]*m/g, "")
			.trim();
		return clean || __("Aucune sortie pour le moment.");
	}

	function progress_html(status) {
		const state = status.state || "running";
		const log_html = `<pre class="axeane-update-log">${esc(log_text(status.log))}</pre>`;
		if (state === "success") {
			let message = __("Mise à jour terminée avec succès.");
			if (status.restart_skipped) {
				message +=
					" " +
					__(
						"Le redémarrage automatique des services n'est pas disponible; redémarrez le bench si nécessaire."
					);
			}
			return `<div class="alert alert-success" role="alert">${esc(message)}</div>
				<p>${esc(__("Rechargez la page pour charger la nouvelle version."))}</p>
				${log_html}`;
		}
		if (state === "failed") {
			return `<div class="alert alert-danger" role="alert">${esc(
				status.error || __("La mise à jour a échoué.")
			)}</div>
				${log_html}`;
		}
		const elapsed = elapsed_text(status.started_at);
		const title = elapsed
			? __("Mise à jour en cours... ({0})", [elapsed])
			: __("Mise à jour en cours...");
		return `<div class="alert alert-info" role="alert">${esc(title)}</div>
			<p class="text-muted">${esc(
				__(
					"Les applications sont tirées, les dépendances et les assets reconstruits, puis les sites migrés. Cette opération peut prendre plusieurs minutes."
				)
			)}</p>
			${log_html}`;
	}

	function render_progress_content(d, status) {
		if (!d || !d.$body) return;
		const state = status.state || "running";
		d.$body.html(progress_html(status));
		const $log = d.$body.find(".axeane-update-log");
		if ($log.length) {
			$log.scrollTop($log[0].scrollHeight);
		}
		if (state === "success") {
			d.set_primary_action(__("Recharger la page"), () => window.location.reload());
		}
		d.set_secondary_action_label(__("Fermer"));
	}

	function show_progress(status) {
		stop_polling();
		poll_failures = 0;
		const d = create_dialog(__("Mise à jour"));
		render_progress_content(d, status);
		d.show();
		if ((status.state || "running") === "running") {
			schedule_poll();
		}
	}

	function fetch_status() {
		return fetch(`/api/method/${API}.get_update_status`, {
			method: "GET",
			credentials: "same-origin",
			cache: "no-store",
			headers: { Accept: "application/json" },
		})
			.then((response) => {
				if (!response.ok) throw new Error(`HTTP ${response.status}`);
				return response.json();
			})
			.then((data) => data.message || {});
	}

	function schedule_poll() {
		stop_polling();
		poll_timer = setTimeout(poll_status, STATUS_POLL_MS);
	}

	function poll_status() {
		poll_timer = null;
		if (!dialog) return;
		fetch_status()
			.then((status) => {
				if (!dialog) return;
				poll_failures = 0;
				const state = status.state || "idle";
				if (state === "running") {
					render_progress_content(dialog, status);
					schedule_poll();
				} else if (state === "success" || state === "failed") {
					render_progress_content(dialog, status);
				} else {
					poll_failures += 1;
					if (poll_failures > 10) {
						render_progress_content(dialog, {
							state: "failed",
							error: __("État de la mise à jour introuvable."),
						});
					} else {
						schedule_poll();
					}
				}
			})
			.catch(() => {
				if (!dialog) return;
				poll_failures += 1;
				if (poll_failures > MAX_POLL_FAILURES) {
					render_progress_content(dialog, {
						state: "failed",
						error: __(
							"Connexion au serveur perdue pendant la mise à jour. Rouvrez le bouton de mise à jour pour consulter l'état."
						),
					});
				} else {
					schedule_poll();
				}
			});
	}

	// ── actions ──────────────────────────────────────────────────────────────

	function check_updates() {
		show_loading(__("Recherche de nouvelles versions..."));
		frappe.call({
			method: `${API}.check_for_updates`,
			callback(r) {
				if (!dialog) return;
				render_check_result(r.message || {});
			},
			error() {
				if (!dialog) return;
				show_error(__("Impossible de vérifier les nouvelles versions."));
			},
		});
	}

	function start_update() {
		show_loading(__("Démarrage de la mise à jour..."));
		frappe.call({
			method: `${API}.run_update`,
			callback(r) {
				if (!dialog) return;
				const status = r.message || {};
				if (status.state === "idle") status.state = "running";
				show_progress(status);
			},
			error() {
				if (!dialog) return;
				show_error(__("Impossible de démarrer la mise à jour."));
			},
		});
	}

	function open_update_dialog() {
		if (!can_update()) return;
		show_loading(__("Vérification de l'état de la mise à jour..."));
		fetch_status()
			.then((status) => {
				if (!dialog) return;
				if (status.state === "running") {
					show_progress(status);
				} else {
					check_updates();
				}
			})
			.catch(() => {
				if (dialog) show_error(__("Impossible de vérifier l'état de la mise à jour."));
			});
	}

	window.axeane.update = {
		open: open_update_dialog,
		check: check_updates,
	};

	// ── boot ─────────────────────────────────────────────────────────────────

	function boot() {
		inject_css();
		if (setup_dock()) return;
		let tries = 0;
		const timer = setInterval(() => {
			tries += 1;
			if (setup_dock() || tries > 40) clearInterval(timer);
		}, 500);
	}

	if (frappe.session && frappe.session.user !== "Guest") {
		if (document.readyState === "complete" || document.readyState === "interactive") {
			setTimeout(boot, 0);
		} else {
			document.addEventListener("DOMContentLoaded", () => boot());
		}
	}
})();
