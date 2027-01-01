// Template Prompt form: manages TWO prompts per Facturation doctype:
//   1. HTML/CSS Prompt (Jinja PDF)
//   2. XLSX Prompt (Python Print Designer)
// with one-click Copy buttons for each so the user can choose which to copy.
function _copy_text(text, label) {
	if (!text || !text.trim()) {
		frappe.msgprint({
			title: __("Template Prompt"),
			message: __("{0} is empty. Click « Load default prompts » first.", [label]),
			indicator: "orange",
		});
		return;
	}
	if (navigator.clipboard && navigator.clipboard.writeText) {
		navigator.clipboard.writeText(text).then(
			() => frappe.show_alert({ message: __("{0} copied to clipboard.", [label]), indicator: "green" }),
			() => frappe.utils.copy_to_clipboard(text)
		);
	} else if (frappe.utils.copy_to_clipboard) {
		frappe.utils.copy_to_clipboard(text);
	}
}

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
		if (!frm.doc.document_type) return;
		const need_html = !(frm.doc.prompt || "").trim();
		const need_xlsx = !(frm.doc.xlsx_prompt || "").trim();
		if (!need_html && !need_xlsx) return;
		frappe.call({
			type: "GET",
			method: "frappe.custom_modules.axeane_settings.api.get_default_prompts",
			args: { document_type: frm.doc.document_type },
			callback(r) {
				if (!r.message) return;
				if (need_html && r.message.html_prompt) {
					frm.set_value("prompt", r.message.html_prompt);
				}
				if (need_xlsx && r.message.xlsx_prompt) {
					frm.set_value("xlsx_prompt", r.message.xlsx_prompt);
				}
			},
		});
	},
	refresh(frm) {
		frm.add_custom_button(__("Copy HTML/CSS Prompt"), () => {
			_copy_text(frm.doc.prompt, __("HTML/CSS Prompt (Jinja PDF)"));
		}, __("Copy Prompt"));

		frm.add_custom_button(__("Copy XLSX Prompt"), () => {
			_copy_text(frm.doc.xlsx_prompt, __("XLSX Prompt (Python)"));
		}, __("Copy Prompt"));

		frm.add_custom_button(__("Load default prompts"), () => {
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
				method: "frappe.custom_modules.axeane_settings.api.get_default_prompts",
				args: { document_type: frm.doc.document_type },
				callback(r) {
					if (!r.message) return;
					frm.set_value("prompt", r.message.html_prompt || "");
					frm.set_value("xlsx_prompt", r.message.xlsx_prompt || "");
					frappe.show_alert({
						message: __("Default HTML/CSS and XLSX prompts loaded from code."),
						indicator: "green",
					});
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
					const ref = r.message || "";
					if (!ref) return;
					frm.set_value("prompt", frm.doc.prompt ? `${frm.doc.prompt}\n\n${ref}` : ref);
					frm.set_value("xlsx_prompt", frm.doc.xlsx_prompt ? `${frm.doc.xlsx_prompt}\n\n${ref}` : ref);
					frappe.show_alert({
						message: __("Contract reference inserted into both prompts."),
						indicator: "green",
					});
				},
			});
		});
	},
});
