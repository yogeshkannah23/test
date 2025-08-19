// Copyright (c) 2025, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Enterprise Identification", {
	refresh(frm) {

        
	},
    name_or_trade_name(frm) {
        frm.set_value('name_or_trade_name_1', frm.doc.name_or_trade_name);
    },
    cadastral_parent(frm) {
        if (frm.doc.cadastral_parent) {
            frappe.call({
                method: 'frappe.client.get',
                args: {
                    doctype: 'Cadastral Parcel',
                    name: frm.doc.cadastral_parent
                },
                callback: function(r) {
                    if (r.message) {
                        let ca = r.message;
                        frm.set_value('company_address', ca.cadastral_parcel_address);
                        frm.set_value('latitude', ca.latitude);
                        frm.set_value('longitude', ca.longitude);
                        frm.set_value('region', ca.region);
                        frm.set_value('municipality', ca.municipality);
                        frm.set_value('section', ca.section);
                        frm.set_value('lot', ca.lots);
                        frm.set_value('ilot', ca.ilots);
                        frm.set_value('cadastral_parcel_number', ca.cadastral_parcel_number);
                        frm.set_value('said', ca.said)
                    }
                }
            });
        }
    }
});
