// Copyright (c) 2025, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Update GeoSpatial Data", {
    said_status: function(frm) {
        update_parcel_count(frm);
    },
    start_date(frm) {
        update_parcel_count(frm);
    },
    end_date(frm) {
        update_parcel_count(frm);
    },
    municipality(frm) {
        update_parcel_count(frm);
    }
});

function update_parcel_count(frm) {
    if (!frm.doc.municipality) return;

    frappe.call({
        method: "strategy_custom_app.strategy_custom_app.doctype.update_geospatial_data.update_geospatial_data.get_parcel_count",
        args: {
            municipality: frm.doc.municipality,
            start_date: frm.doc.start_date,
            end_date: frm.doc.end_date,
            said_status: frm.doc.said_status  
        },
        callback: function(r) {
            if (r.message !== undefined) {
                frm.set_value("number_of_parcels", r.message || 0);
            }
        }
    });
}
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