// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Enterprise", {
    async validate(frm){
        if (frm.doc.ncc_taxpayer_account_number == 'NCC existant'){
            const is_valid_ncc = await validate_ncc_tan(frm);
            if (!is_valid_ncc ) {
                frappe.msgprint(__('NCC must be 8 characters long: 1 capital letter followed by 7 digits.'));
                frappe.validated = false; 
            }
        }
    },
    number_of_establishments: function(frm) {
        
        frm.clear_table('establishments');
        let count = frm.doc.number_of_establishments;
        for (let i = 0; i < count; i++) {
            let row = frm.add_child('establishments');
            row.is_data_added = 'Yes'; 
            row.location = '';  
        }

        frm.refresh_field('establishments');
        frm.fields_dict.establishments.grid.fields_map.establishment_name.reqd = true;
        frm.fields_dict.establishments.grid.fields_map.location.reqd = true;
    },

    number_of_secondary_activities: function(frm){
        frm.clear_table('enterprise_secondary_activities');
        let count = frm.doc.number_of_secondary_activities;
        for (let i = 0; i < count; i++) {
            let row = frm.add_child('enterprise_secondary_activities');
            row.is_data_added = 'Yes'; 
            row.location = '';  
        }

        frm.refresh_field('enterprise_secondary_activities');
        frm.fields_dict.establishments.grid.fields_map.establishment_name.reqd = true;
        frm.fields_dict.establishments.grid.fields_map.location.reqd = true;
    },
	ncc_taxpayer_account_number(frm) {
        
        if (frm.doc.ncc_taxpayer_account_number == 'NCC inexistant')
            cur_frm.set_value('ncc_tan', '0000000A')
        if (frm.doc.ncc_taxpayer_account_number == 'NCC oublié')
            cur_frm.set_value('ncc_tan', '11111111A')
        if (frm.doc.ncc_taxpayer_account_number == 'NCC existant')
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
        value = cur_frm.doc.unique_land_identifier_of_ivory_coast.replace(/[^a-zA-Z0-9]/g, '');
        if (value.length > 20){
            cur_frm.set_value('unique_land_identifier_of_ivory_coast', value.slice(0,20))
            frappe.msgprint(__("Only 20 characters are allowed"))
        }else{
            cur_frm.set_value('unique_land_identifier_of_ivory_coast', value)
        }
    },
    pada: function(frm){
        value = frm.doc.pada.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('pada', value)
    },
    ncc: function(frm){
        value = frm.doc.ncc.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('ncc', value)
    },
    telephone_check: function(frm){
        if (frm.doc.telephone_check){
            frm.set_value('telephone_sigici_check', 0)
        }
    },
    telephone_sigici_check: function(frm){
        if (frm.doc.telephone_sigici_check){
            frm.set_value('telephone_check', 0)
        }
    },
    email_check: function(frm){
        if (frm.doc.email_check){
            frm.set_value('email_sigici_check', 0)
        }
    },
    email_sigici_check: function(frm){
        if (frm.doc.email_sigici_check){
            frm.set_value('email_check', 0)
        }
    },
    postal_address_check: function(frm){
        if (frm.doc.postal_address_check){
            frm.set_value('postal_address_sigici_check', 0)
        }
    },
    postal_address_sigici_check: function(frm){
        if (frm.doc.postal_address_sigici_check){
            frm.set_value('postal_address_check', 0)
        }
    },
    name_check: function(frm){
        if (frm.doc.name_check){
            frm.set_value('name_sigici_check', 0)
        }
    },
    name_sigici_check: function(frm){
        if (frm.doc.name_sigici_check){
            frm.set_value('name_check', 0)
        }
    },
    first_name_check: function(frm){
        if (frm.doc.first_name_check){
            frm.set_value('first_name_sigici_check', 0)
        }
    },
    first_name_sigici_check: function(frm){
        if (frm.doc.first_name_sigici_check){
            frm.set_value('first_name_check', 0)
        }
    },
    main_activity_check: function(frm){
        if (frm.doc.main_activity_check){
            frm.set_value('main_activity_sigici_check', 0)
        }
    },
    main_activity_sigici_check: function(frm){
        if (frm.doc.main_activity_sigici_check){
            frm.set_value('main_activity_check', 0)
        }
    },
    tax_regime_check: function(frm){
        if (frm.doc.tax_regime_check){
            frm.set_value('tax_regime_sigici_check', 0)
        }
    },
    tax_regime_sigici_check: function(frm){
        if (frm.doc.tax_regime_sigici_check){
            frm.set_value('tax_regime_check', 0)
        }
    },
    onload: function(frm){
        check_box_status = ["Pending Supervisor Validation", "SAID Cheif Rejected", "Pending SAID Chief Approval", "Submitted"]
        if (check_box_status.includes(frm.doc.status)){
            function setupCustomRow(frm, checkField, mainField) {
                if (!frm.fields_dict[checkField].$wrapper.parent().hasClass('custom-row')) {
                    let row = $('<div class="row custom-row"></div>').appendTo(frm.fields_dict[checkField].$wrapper.parent().parent());
                    let checkCol = $('<div class="custom-field" style="width: 20%; display: flex; align-items: center;"></div>').appendTo(row);
                    let mainCol = $('<div class="custom-field" style="width: 78%;"></div>').appendTo(row);
            
                    frm.fields_dict[checkField].$wrapper.appendTo(checkCol);
                    frm.fields_dict[mainField].$wrapper.appendTo(mainCol);
                    
                    frm.fields_dict[checkField].$wrapper.css({
                        'padding': '20px',             
                        'margin-left': '32px',
                        'margin-top': '10px',
                        'display': 'flex',
                        'align-items': 'center',
                    });
                }
            }
            setupCustomRow(frm, 'telephone_check', 'telephone');
            setupCustomRow(frm, 'telephone_sigici_check', 'telephone_sigici');
            setupCustomRow(frm, 'email_check', 'email');
            setupCustomRow(frm, 'email_sigici_check', 'email_sigici');
            setupCustomRow(frm, 'postal_address_check', 'postal_address');
            setupCustomRow(frm, 'postal_address_sigici_check', 'postal_address_sigici');
            setupCustomRow(frm, 'main_activity_check', 'main_activity');
            setupCustomRow(frm, 'main_activity_sigici_check', 'main_activity_sigici');
            setupCustomRow(frm, 'tax_regime_check', 'tax_regime');
            setupCustomRow(frm, 'tax_regime_sigici_check', 'tax_regime_sigici');
            setupCustomRow(frm, 'name_check', 'last_name');
            setupCustomRow(frm, 'name_sigici_check', 'name_sigici');
            setupCustomRow(frm, 'first_name_check', 'first_name');
            setupCustomRow(frm, 'first_name_sigici_check', 'first_name_sigici');
        }
        
    },
    after_save: function(frm){
        if (frm.doc.cadastral_parent) {
            if (frm.doc.creation === frm.doc.modified){
                frappe.set_route('Form', 'cadastral-parcel', frm.doc.cadastral_parent);
            }
        }
    },
});

function map(){
    const map = cur_frm.get_field('surveys').map

    const tileLayer = L.tileLayer.wms(`https://geoserver.groupstrategy7.com/geoserver/donness_app_recensement/wms`, {
                        layers: '	donness_app_recensement:LOTS',
                        format: 'image/png',
                        transparent: true,
                        version: '1.1.0',
                        attribution: 'GeoServer WMS'
                    }).addTo(map);

    tileLayer.addTo(map);
    map.setView([5.300, -3.980], 14);
    cur_frm.get_field('surveys').map.invalidateSize();
}


const validate_ncc_tan = async (frm) => {
    const ncc_tan_value = frm.doc.ncc_tan;
    const ncc_pattern = /^(?=(?:[^0-9]*[0-9][^0-9]*){7})(?=.*[A-Z]).*$/;
    return ncc_tan_value && ncc_pattern.test(ncc_tan_value);
}