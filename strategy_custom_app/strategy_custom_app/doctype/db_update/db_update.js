// Copyright (c) 2025, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on('DB Update', {
	onload: function(cur_frm) {
		cur_frm.doc.creation_time = cur_frm.doc.creation;
		refresh_field('creation_time');
	},

	after_save: function(frm) {
		frm.set_df_property('code', 'read_only', 1);
		frm.set_df_property('reason', 'read_only', 1);
		refresh_field('status');
	}
});

