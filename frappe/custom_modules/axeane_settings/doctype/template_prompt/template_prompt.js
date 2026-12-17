// Template Prompt form: loads the code-backed default prompt + canonical
// metadata contract for each Facturation doctype and lets System Manager
// customize it or attach a reference image.
frappe.ui.form.on("Template Prompt", {
	setup(frm) {
		frm.set_query("document_type", () => ({
			filters: {
				module: "Facturation",
				istable: 0,
				name: ["not like", "%Print Format%"],
			},
		}));
	},
	document_type(frm) {
		if (!frm.doc.document_type || (frm.doc.prompt || "").trim()) {
			return;
		}
		frappe.call({
			type: "GET",
			method: "frappe.custom_modules.axeane_settings.api.get_default_prompt",
			args: { document_type: frm.doc.document_type },
			callback(r) {
				if (r.message && !(frm.doc.prompt || "").trim()) {
					frm.set_value("prompt", r.message);
				}
			},
		});
	},
	refresh(frm) {
		frm.add_custom_button(__("Load default prompt"), () => {
			if (!frm.doc.document_type) {
				frappe.msgprint({
					title: __("Template Prompt"),
					message: __("Select a Document Type first."),
					indicator: "orange",
				});
				return;
			}
			frappe.call({
				type: "GET",
				method: "frappe.custom_modules.axeane_settings.api.get_default_prompt",
				args: { document_type: frm.doc.document_type },
				callback(r) {
					if (r.message) {
						frm.set_value("prompt", r.message);
						frappe.show_alert({
							message: __("Default prompt loaded from code."),
							indicator: "green",
						});
					}
				},
			});
		});

		frm.add_custom_button(__("Insert contract reference"), () => {
			if (!frm.doc.document_type) {
				frappe.msgprint({
					title: __("Template Prompt"),
					message: __("Select a Document Type first."),
					indicator: "orange",
				});
				return;
			}
			frappe.call({
				type: "GET",
				method: "frappe.custom_modules.axeane_settings.api.get_contract_reference",
				args: { document_type: frm.doc.document_type },
				callback(r) {
					const current = frm.doc.prompt || "";
					frm.set_value("prompt", current ? `${current}\n\n${r.message}` : r.message);
					frappe.show_alert({
						message: __("Contract reference inserted."),
						indicator: "green",
					});
				},
			});
		});
	},
});
