// Axeane update utility: dock button placed directly above the profile avatar
// with a live incoming-commit badge, full commit changelog viewer, and encrypted
// credential support via Update Settings (Axeane Settings).
(function () {
	"use strict";

	const API = "frappe.custom_modules.axeane_settings.update";
	const STATUS_POLL_MS = 1500;
	const MAX_POLL_FAILURES = 60;
	const AUTO_CHECK_DELAY_MS = 2500;
	const AUTO_CHECK_INTERVAL_MS = 10 * 60 * 1000;

	window.axeane = window.axeane || {};

	let dialog = null;
	let poll_timer = null;
	let poll_failures = 0;
	let badge_timer = null;
	let badge_check_in_flight = false;
	let last_commit_count = 0;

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

	// ── native dock button (above profile avatar) ────────────────────────────

	function inject_css() {
		if (frappe.__axeane_update_css) return;
		frappe.__axeane_update_css = true;
		$(`<style>
			.axeane-update-utility {
				position: relative;
			}
			.dock > .axeane-update-utility {
				display: none;
				flex: 0 0 auto;
				margin-bottom: 4px;
			}
			body.dock-pinned .dock > .axeane-update-utility {
				display: flex;
			}
			.axeane-update-badge {
				position: absolute;
				top: 2px;
				right: 2px;
				min-width: 16px;
				height: 16px;
				padding: 0 4px;
				border-radius: 999px;
				background: var(--red-500, #e03131);
				color: #fff;
				font-size: 10px;
				font-weight: 700;
				line-height: 16px;
				text-align: center;
				pointer-events: none;
				box-shadow: 0 0 0 1.5px var(--bg-color, #fff);
			}
			.axeane-update-badge.hidden {
				display: none;
			}
			.axeane-update-apps {
				width: 100%;
				border-collapse: collapse;
			}
			.axeane-update-apps td {
				padding: 10px 6px;
				border-bottom: 1px solid var(--border-color, #d1d8dd);
				vertical-align: top;
			}
			.axeane-update-apps tr:last-child td {
				border-bottom: 0;
			}
			.axeane-update-app-name {
				font-weight: 600;
			}
			.axeane-update-meta {
				color: var(--text-muted, #6c757d);
				font-size: var(--text-xs, 11px);
				margin-top: 2px;
			}
			.axeane-update-commits {
				margin-top: 8px;
				max-height: 220px;
				overflow: auto;
				border: 1px solid var(--border-color, #d1d8dd);
				border-radius: var(--border-radius, 6px);
				background: var(--subtle-fg, #f4f5f6);
			}
			.axeane-update-commit {
				padding: 7px 10px;
				border-bottom: 1px solid var(--border-color, #d1d8dd);
			}
			.axeane-update-commit:last-child {
				border-bottom: 0;
			}
			.axeane-update-commit-head {
				display: flex;
				flex-wrap: wrap;
				align-items: baseline;
				gap: 6px;
				font-size: var(--text-sm, 12px);
			}
			.axeane-update-sha {
				font-family: var(--font-stack-monospace, monospace);
				font-size: 10.5px;
				padding: 1px 5px;
				border-radius: 4px;
				background: var(--control-bg, #e9ecef);
				color: var(--text-color, #1f272e);
			}
			.axeane-update-commit-subject {
				font-weight: 600;
				color: var(--text-color, #1f272e);
			}
			.axeane-update-commit-body {
				margin: 4px 0 0;
				padding: 0;
				border: 0;
				background: transparent;
				color: var(--text-muted, #6c757d);
				font-family: inherit;
				font-size: var(--text-xs, 11px);
				white-space: pre-wrap;
				word-break: break-word;
			}
			.axeane-update-creds {
				margin-top: 14px;
				padding: 12px;
				border: 1px solid var(--border-color, #d1d8dd);
				border-radius: var(--border-radius, 6px);
				background: var(--subtle-fg, #f4f5f6);
				display: grid;
				gap: 10px;
			}
			.axeane-update-creds label {
				display: block;
				font-size: var(--text-sm, 12px);
				font-weight: 600;
				margin-bottom: 4px;
				color: var(--text-color, #1f272e);
			}
			.axeane-update-creds .form-control {
				width: 100%;
			}
			.axeane-update-saved-note {
				margin-top: 12px;
				padding: 9px 12px;
				border: 1px solid var(--border-color, #d1d8dd);
				border-radius: var(--border-radius, 6px);
				background: var(--subtle-fg, #f4f5f6);
				font-size: var(--text-xs, 11.5px);
				color: var(--text-color, #1f272e);
				display: flex;
				flex-wrap: wrap;
				align-items: center;
				justify-content: space-between;
				gap: 8px;
			}
			.axeane-update-override {
				margin-top: 8px;
			}
			.axeane-update-override summary {
				cursor: pointer;
				font-size: var(--text-xs, 11.5px);
				color: var(--text-muted, #6c757d);
				user-select: none;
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

	function badge_label(count) {
		const n = Number(count) || 0;
		if (n <= 0) return "";
		return n > 99 ? "99+" : String(n);
	}

	function update_badge(count) {
		last_commit_count = Math.max(0, Number(count) || 0);
		const $badge = $(".axeane-update-utility .axeane-update-badge");
		if (!$badge.length) return;
		const text = badge_label(last_commit_count);
		$badge.text(text).toggleClass("hidden", !text);
	}

	function find_dock() {
		return frappe.ui && frappe.ui.sidebar && frappe.ui.sidebar.dock;
	}

	function make_update_button(dock) {
		const text = badge_label(last_commit_count);
		const badge_html = `<span class="axeane-update-badge${text ? "" : " hidden"}">${esc(text)}</span>`;
		const $btn = dock.make_utility({
			label: __("Mise à jour"),
			icon: "refresh-cw",
			css_class: "axeane-update-utility",
			badge: badge_html,
		});
		$btn.on("click", (e) => {
			e.preventDefault();
			e.stopPropagation();
			open_update_dialog();
		});
		return $btn;
	}

	function place_update_button(dock) {
		if (!dock || !dock.$dock) return;
		const $user_section = dock.$dock.find(".dock-user");
		if (!can_update()) {
			dock.$dock.find(".axeane-update-utility").remove();
			return;
		}
		// Remove any copy placed inside .dock-utilities or .dock-user (whose Dropdown trigger covers all children).
		dock.$dock.find(".dock-utilities .axeane-update-utility, .dock-user .axeane-update-utility").remove();

		if (!$user_section.length) return;
		let $btn = dock.$dock.children(".axeane-update-utility");
		if (!$btn.length) {
			if (typeof dock.make_utility !== "function") return;
			$btn = make_update_button(dock);
		}
		if ($btn.next()[0] !== $user_section[0]) {
			$user_section.before($btn);
		}
		update_badge(last_commit_count);
	}

	function observe_dock(dock) {
		if (!dock || !dock.$dock || !dock.$dock.length) return;
		const node = dock.$dock[0];
		if (!node || node.__axeane_update_observer) return;
		const Observer = window.MutationObserver || window.WebKitMutationObserver;
		if (!Observer) return;
		const observer = new Observer(() => place_update_button(dock));
		observer.observe(node, { childList: true });
		node.__axeane_update_observer = observer;
	}

	function ensure_update_button(dock) {
		if (!dock || !dock.$dock) return;
		observe_dock(dock);
		place_update_button(dock);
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

	function commit_list_html(app) {
		const commits = app.commits || [];
		if (!commits.length) return "";
		const items = commits
			.map((commit) => {
				const meta = [commit.date, commit.author].filter(Boolean).map(esc).join(" · ");
				const body = commit.body
					? `<pre class="axeane-update-commit-body">${esc(commit.body)}</pre>`
					: "";
				return `<div class="axeane-update-commit">
					<div class="axeane-update-commit-head">
						<span class="axeane-update-sha">${esc(commit.short_sha || commit.sha?.slice(0, 7) || "")}</span>
						<span class="axeane-update-commit-subject">${esc(commit.subject || "")}</span>
					</div>
					${meta ? `<div class="axeane-update-meta">${meta}</div>` : ""}
					${body}
				</div>`;
			})
			.join("");
		const extra = app.commits_truncated
			? `<div class="axeane-update-commit axeane-update-meta">${esc(
					__("... et {0} autre(s) commit(s).", [Math.max(0, (app.commits_ahead || 0) - commits.length)])
			  )}</div>`
			: "";
		return `<div class="axeane-update-commits">${items}${extra}</div>`;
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
					const count = Number(app.commits_ahead) || 0;
					const pill_label = count
						? __("{0} nouveau(x) commit(s)", [count])
						: __("Mise à jour disponible");
					pill = `<span class="indicator-pill orange">${esc(pill_label)}</span>`;
					detail = `<div class="axeane-update-meta">${esc(
						__("Actuel {0} → distant {1}", [
							app.current_commit || "?",
							app.remote_commit || "?",
						])
					)}</div>`;
					detail += commit_list_html(app);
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
					<td style="width: 24%;">
						<div class="axeane-update-app-name">${esc(app.app)}</div>
						<div class="axeane-update-meta">${branch}${remoteBranch}${remote}</div>
					</td>
					<td>${pill}${detail}</td>
				</tr>`;
			})
			.join("");
		return `<table class="axeane-update-apps"><tbody>${rows}</tbody></table>`;
	}

	function credentials_html(has_pat, has_sudo) {
		const settings_btn = `<a href="#" class="axeane-open-update-settings">${esc(
			__("Configurer dans Update Settings")
		)}</a>`;
		const pat_input = `<div>
			<label for="axeane-update-pat">${esc(__("Token GitHub (PAT)"))}</label>
			<input id="axeane-update-pat" type="password" class="form-control" autocomplete="off" spellcheck="false" placeholder="${esc(
				has_pat
					? __("Enregistré — laisser vide pour utiliser le token sauvegardé")
					: __("ghp_... (laisser vide si déjà configuré)")
			)}" />
			<div class="axeane-update-meta">${esc(
				__("Transmis uniquement en mémoire via stdin pour git fetch/pull.")
			)}</div>
		</div>`;
		const sudo_input = `<div>
			<label for="axeane-update-sudo">${esc(__("Mot de passe Linux (sudo)"))}</label>
			<input id="axeane-update-sudo" type="password" class="form-control" autocomplete="off" placeholder="${esc(
				has_sudo
					? __("Enregistré — laisser vide pour utiliser le mot de passe sauvegardé")
					: __("Mot de passe utilisateur Linux (laisser vide si non requis)")
			)}" />
			<div class="axeane-update-meta">${esc(
				__("Transmis uniquement en mémoire via stdin pour redémarrer supervisor.")
			)}</div>
		</div>`;

		if (has_pat && has_sudo) {
			return `<div class="axeane-update-saved-note">
				<span>${esc(__("Token GitHub et mot de passe Linux enregistrés (chiffrés) dans Update Settings."))}</span>
				${settings_btn}
			</div>
			<details class="axeane-update-override">
				<summary>${esc(__("Remplacer temporairement les identifiants"))}</summary>
				<div class="axeane-update-creds">${pat_input}${sudo_input}</div>
			</details>`;
		}

		const status_hint =
			has_pat || has_sudo
				? `<div class="axeane-update-meta">${esc(
						has_pat
							? __("Token GitHub déjà enregistré. Vous pouvez aussi sauvegarder le mot de passe dans Update Settings.")
							: __("Mot de passe Linux déjà enregistré. Vous pouvez aussi sauvegarder le token dans Update Settings.")
				  )}</div>`
				: "";

		return `<div class="axeane-update-creds">
			<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
				<strong style="font-size:12px;">${esc(__("Identifiants de mise à jour"))}</strong>
				${settings_btn}
			</div>
			${status_hint}
			${pat_input}
			${sudo_input}
		</div>`;
	}

	function render_check_result(result) {
		const apps = result.apps || [];
		const updates = result.updates_available || 0;
		const total_commits = result.total_commits || 0;
		const errors = result.errors || 0;
		const dirty_apps = result.dirty_apps || [];
		const has_pat = Boolean(result.has_github_pat);
		const has_sudo = Boolean(result.has_sudo_password);

		update_badge(total_commits);

		const d = create_dialog(__("Mise à jour"));
		let html = "";
		if (updates > 0) {
			const msg = total_commits
				? __("{0} nouveau(x) commit(s) disponible(s) dans {1} application(s).", [total_commits, updates])
				: __("{0} mise(s) à jour disponible(s).", [updates]);
			html += `<div class="alert alert-warning" role="alert">${esc(msg)}</div>`;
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
		if (updates > 0) {
			html += credentials_html(has_pat, has_sudo);
		} else {
			html += `<div class="axeane-update-saved-note">
				<span>${esc(__("Gérer le token GitHub et le mot de passe sudo enregistrés."))}</span>
				<a href="#" class="axeane-open-update-settings">${esc(__("Ouvrir Update Settings"))}</a>
			</div>`;
		}

		d.$body.html(html);
		d.$body.find(".axeane-open-update-settings").on("click", (event) => {
			event.preventDefault();
			d.hide();
			frappe.set_route("Form", "Update Settings");
		});

		if (updates > 0) {
			d.set_primary_action(__("Mettre à jour maintenant"), () => {
				const $pat = d.$body.find("#axeane-update-pat");
				const $sudo = d.$body.find("#axeane-update-sudo");
				const github_pat = ($pat.val() || "").trim();
				const sudo_password = $sudo.val() || "";
				$pat.val("");
				$sudo.val("");
				start_update(github_pat, sudo_password);
			});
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
			update_badge(0);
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

	function check_updates_silent() {
		if (!can_update() || badge_check_in_flight) return;
		badge_check_in_flight = true;
		frappe.call({
			method: `${API}.check_for_updates`,
			callback(r) {
				badge_check_in_flight = false;
				const msg = r.message || {};
				update_badge(msg.total_commits || 0);
			},
			error() {
				badge_check_in_flight = false;
			},
		});
	}

	function schedule_badge_checks() {
		if (!can_update() || badge_timer) return;
		setTimeout(check_updates_silent, AUTO_CHECK_DELAY_MS);
		badge_timer = setInterval(check_updates_silent, AUTO_CHECK_INTERVAL_MS);
	}

	function check_updates() {
		show_loading(__("Recherche de nouveaux commits..."));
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

	function start_update(github_pat = "", sudo_password = "") {
		show_loading(__("Démarrage de la mise à jour..."));
		frappe.call({
			type: "POST",
			method: `${API}.run_update`,
			args: {
				github_pat,
				sudo_password,
			},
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
		refresh_badge: check_updates_silent,
	};

	// ── boot ─────────────────────────────────────────────────────────────────

	function boot() {
		inject_css();
		schedule_badge_checks();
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
