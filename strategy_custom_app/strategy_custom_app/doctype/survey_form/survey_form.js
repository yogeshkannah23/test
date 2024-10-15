// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Survey Form", {
	ncc_taxpayer_account_number(frm) {
        
        if (frm.doc.ncc_taxpayer_account_number == 'Non Existent NCC')
            cur_frm.set_value('ncc_tan', '0000000A')
        if (frm.doc.ncc_taxpayer_account_number == 'NCC Forgotten')
            cur_frm.set_value('ncc_tan', '11111111A')
        if (frm.doc.ncc_taxpayer_account_number == 'Existing NCC')
            cur_frm.set_value('ncc_tan', '')
	},

    ncc_tan: function(frm) {
        value = frm.doc.ncc_tan.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('ncc_tan', value)
    },
    acronym: function(frm) {
        value = frm.doc.acronym.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('acronym', value)
    },
    rccm_trade_and_personal_property_credit_register: function(frm) {
        value = frm.doc.rccm_trade_and_personal_property_credit_register.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('rccm_trade_and_personal_property_credit_register', value)
    },
    unique_land_identifier_of_ivory_coast: function(frm){
        value = frm.doc.unique_land_identifier_of_ivory_coast.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('unique_land_identifier_of_ivory_coast', value)
    },
    pada: function(frm){
        value = frm.doc.pada.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('pada', value)
    },
    ncc: function(frm){
        value = frm.doc.ncc.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('ncc', value)
    }
});
