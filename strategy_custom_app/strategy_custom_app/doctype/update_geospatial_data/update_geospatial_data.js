// Copyright (c) 2025, Oumar and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Update GeoSpatial Data", {
// 	refresh(frm) {

// 	},
// });
frappe.realtime.on('updating_cadastral_progress', function(data) {
    if (check_admin_user){
        const progressPercent = (data.count / data.total) * 100;
        frappe.show_progress(__('Updating Cadastral Records..'), progressPercent, 100, `${data.count} of ${data.total}`);

        if (progressPercent === 100) {
            frappe.hide_progress();
        }
    }
    
});

check_admin_user = () => {
    return frappe.user_roles.includes('Survey Admin') || frappe.session.user == 'Administrator'
}