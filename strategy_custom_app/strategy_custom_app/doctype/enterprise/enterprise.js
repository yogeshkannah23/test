// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt
let customized_fields = {
    'rccm_trade_and_personal_property_credit_register': 'rccm_check',
    'rccm_sigici': 'rccm_sigici_check',
    'telephone': 'telephone_check',
    'telephone_sigici': 'telephone_sigici_check',
    'email': 'email_check',
    'email_sigici': 'email_sigici_check',
    'postal_address': 'postal_address_check',
    'postal_address_sigici': 'postal_address_sigici_check',
    'last_name': 'name_check',
    'name_sigici': 'name_sigici_check',
    'first_name': 'first_name_check',
    'first_name_sigici': 'first_name_sigici_check',
    'main_activity': 'main_activity_check',
    'main_activity_sigici': 'main_activity_sigici_check',
    'tax_regime': 'tax_regime_check',
    'tax_regime_sigici': 'tax_regime_sigici_check',
    'share_capital': 'share_capital_check',
    'share_capital_sigici': 'share_capital_sigici_check',
    'start_of_activity': 'start_of_activity_check',
    'start_of_activity_sigici': 'start_of_activity_sigici_check'
}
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
    refresh: function(frm) {
        render_fields(frm)

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.enterprise.enterprise.get_fields_to_make_read_only",
            args: {'doc': frm.doc},
            callback: function(r) {
                r.message.forEach(field => {
                    if (frm.read_only) {
                        if (!frm.fields_dict[field.fieldname]?.df?.hidden_due_to_dependency ){
                            make_read_only_jquery(field)
                        }
                    }
                    else if (check_is_supervisor_workflow(frm)){
                        if (field.fieldtype != 'Check'){
                            make_read_only_jquery(field)
                        }
                    }
                })
            }
        });

    },
    after_save: function(frm){
        if (frm.doc.cadastral_parent) {
            if (frm.doc.creation === frm.doc.modified){
                frappe.set_route('Form', 'cadastral-parcel', frm.doc.cadastral_parent);
            }
        }
    },
    onload: function(frm){
        custom_hidden_field(frm, 'photos_and_documents')
        if (frm.is_new()) { 
            if (!frm.doc.legal_form){
                if (frm.doc.taxpayer_type === "Personne morale") {
                
                    frm.set_value('legal_form', null);
                    frm.refresh_field('legal_form');
                    frm.set_query('legal_form', function() {
                        return {
                            filters: {
                                name: ['!=', '10']
                            }
                        };
                    });
                }
            }
            
            if (!frm.doc.annual_rental_value){
    
                if(frm.doc.are_you_the_owner === 'Oui'){
                    frm.toggle_reqd('annual_rental_value', false);
                    frm.set_value('annual_rental_value',0);
                    frm.refresh_field('annual_rental_value');
                }
            }
            if (!frm.doc.main_activity){ 
                frappe.db.get_value('Enterprise Activity Type', frm.doc.activity_type, 'activity_type_id')
                .then(r => {
                    if (r.message) {
                        let value = r.message.activity_type_id;
                        frm.set_value('main_activity',null);
                        frm.refresh_field('main_activity');
                        frm.set_query('main_activity', function() {
                            return {
                                filters: {
                                    type_id: ['=', value]
                                }
                            };
                        });
                    }
                });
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
        render_fields(frm)
	},

    ncc_tan: function(frm) {
        value = frm.doc.ncc_tan.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('ncc_tan', value)
        render_fields(frm)
    },
    // acronym: function(frm) {
    //     value = frm.doc.acronym.replace(/[^a-zA-Z0-9]/g, '');
    //     cur_frm.set_value('acronym', value)
    // },
    // rccm_trade_and_personal_property_credit_register: function(frm) {
    //     value = frm.doc.rccm_trade_and_personal_property_credit_register.replace(/[^a-zA-Z0-9]/g, '');
    //     cur_frm.set_value('rccm_trade_and_personal_property_credit_register', value)
    // },
    unique_land_identifier_of_ivory_coast: function(frm){
        value = cur_frm.doc.unique_land_identifier_of_ivory_coast.replace(/[^a-zA-Z0-9]/g, '');
        if (value.length > 20){
            cur_frm.set_value('unique_land_identifier_of_ivory_coast', value.slice(0,20))
            frappe.msgprint(__("Only 20 characters are allowed"))
        }else{
            cur_frm.set_value('unique_land_identifier_of_ivory_coast', value)
        }
    },
    // pada: function(frm){
    //     value = frm.doc.pada.replace(/[^a-zA-Z0-9]/g, '');
    //     cur_frm.set_value('pada', value)
    // },
    ncc: function(frm){
        value = frm.doc.ncc.replace(/[^a-zA-Z0-9]/g, '');
        cur_frm.set_value('ncc', value)
    },
    rccm_check: function(frm){
        if(frm.doc.rccm_check){
            frm.set_value('rccm_sigici_check', 0)
        }
    },
    rccm_sigici_check: function(frm){
        if(frm.doc.rccm_sigici_check){
            frm.set_value('rccm_check', 0)
        }
    },
    share_capital_check: function(frm){
        if(frm.doc.share_capital_check){
            frm.set_value('share_capital_sigici_check', 0)
        }
    },
    share_capital_sigici_check: function(frm){
        if(frm.doc.share_capital_sigici_check){
            frm.set_value('share_capital_check', 0)
        }
    },
    start_of_activity_check: function(frm){
        if(frm.doc.start_of_activity_check){
            frm.set_value('start_of_activity_sigici_check', 0)
        }
    },
    start_of_activity_sigici_check: function(frm){
        if(frm.doc.start_of_activity_sigici_check){
            frm.set_value('start_of_activity_check', 0)
        }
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
    status: function(frm){
        render_fields(frm)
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
    // onload_post_render: function(frm){
    //     console.log('onload post')
    //     render_fields(frm)
    // },
    
    taxpayer_type: function(frm) {
        if (frm.doc.taxpayer_type === "Personne physique") {
            frm.set_value('legal_form', "10");
        } else if (frm.doc.taxpayer_type === "Personne morale") {
            frm.set_value('legal_form', null);
            frm.set_query('legal_form', function() {
                return {
                    filters: {
                        name: ['!=', '10']
                    }
                };
            });
        }
    },

    activity_type: function(frm){
        frappe.db.get_value('Enterprise Activity Type', frm.doc.activity_type, 'activity_type_id')
        .then(r => {
            if (r.message) {
                let value = r.message.activity_type_id;
                frm.set_value('main_activity',null);
                frm.set_query('main_activity', function() {
                    return {
                        filters: {
                            type_id: ['=', value]
                        }
                    };
                });
            }
        });
        
    },

    title_deed: function(frm) {
        frm.trigger("are_you_the_owner");
    },
        
    validate: function(frm) {
        if (frm.doc.are_you_the_owner === "Oui" && !frm.doc.title_deed) {
            frappe.msgprint({
                title: __('Validation Error'),
                message: __('Specify the title of ownership'),
                indicator: 'red'
            });
            frappe.validated = false;
        }

        if (frm.doc.title_deed === "Autre" && !frm.doc.to_specify) {
            frappe.msgprint({
                title: __('Validation Error'),
                message: __('Please specify the title deed details'),
                indicator: 'red'
            });
            frappe.validated = false;
        }
    },

    are_you_the_owner: function(frm) {
        if (frm.doc.are_you_the_owner === "Oui") {
            frm.set_df_property("title_deed", "hidden", 0);
            frm.set_df_property("title_deed", "reqd", 1);

            if (frm.doc.title_deed === "Autre") {
                frm.set_df_property("to_specify", "hidden", 0);
                frm.set_df_property("to_specify", "reqd", 1);
            } else {
                frm.set_df_property("to_specify", "hidden", 1);
                frm.set_df_property("to_specify", "reqd", 0);
            }

            frm.toggle_reqd('annual_rental_value', false);
            frm.set_value('annual_rental_value', 0);

        } else {
            frm.set_df_property("title_deed", "hidden", 1);
            frm.set_df_property("title_deed", "reqd", 0);
            frm.set_df_property("to_specify", "hidden", 1);
            frm.set_df_property("to_specify", "reqd", 0);
            frm.toggle_reqd('annual_rental_value', true);

            frm.set_value('title_deed', null);
            frm.set_value('to_specify', null);
        }
    },

    turnover: function(frm) {
        const turnover = parseInt(frm.doc.turnover, 10);

        if (isNaN(turnover)) {
            frm.set_value("tax_regime", "");
            return;
        }

        let tax_regime_id = "";

        if (turnover >= 0 && turnover <= 5000000) {
            tax_regime_id = "10"; // Municipal Tax
        } else if (turnover >= 5000001 && turnover <= 50000000) {
            tax_regime_id = "7";  // State entrepreneur tax
        } else if (turnover >= 50000001 && turnover <= 200000000) {
            tax_regime_id = "12"; // Micro-enterprise regime
        } else if (turnover >= 200000001 && turnover <= 500000000) {
            tax_regime_id = "13"; // Simplified Real Tax
        } else if (turnover >= 500000001) {
            tax_regime_id = "14"; // Actual Normal Tax Rate
        }

        frm.set_value("tax_regime", tax_regime_id);
    }
    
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

function setupCustomRow(frm, checkField, mainField) {
    if (!frm.fields_dict[checkField].$wrapper.parent().hasClass('custom-row')) {
        let row = $('<div class="row custom-row"></div>').appendTo(frm.fields_dict[checkField].$wrapper.parent().parent());
        let checkCol = $('<div class="custom-field check" style="display: flex; align-items: center; padding:23px;"></div>').appendTo(row);
        let mainCol = $('<div class="custom-field" style="width: 84%;"></div>').appendTo(row);
    
        frm.fields_dict[checkField].$wrapper.appendTo(checkCol);
        frm.fields_dict[mainField].$wrapper.appendTo(mainCol);
        frm.refresh_field(checkField);
        frm.refresh_field(mainField);
    }
}

function render_fields(frm){

    // make_field_read_only(frm)
    display_fields(frm)
    // make_field_read_only()
    const check_box_status = ["Pending Supervisor Validation", "SAID Cheif Rejected", "Pending SAID Chief Approval", "Supervisor Rejected", "Supervisor Rejected", "Submitted"];
    const check_box_ncc = ["NCC existant"]
    const can_accesss_sigici_fields = !(['Investigator', 'Investigator Assessment Agent'].some(role => frappe.user_roles.includes(role))) || (['Administrator', 'Survey Admin'].some(role => frappe.user_roles.includes(role)))
    
    if (check_box_status.includes(frm.doc.status) && check_box_ncc.includes(frm.doc.ncc_taxpayer_account_number) && can_accesss_sigici_fields) {
        if (!$('.row.custom-row').length) {
            for (const [field, checkField] of Object.entries(customized_fields)) {
                read_only_user = ((frm.doc.status  ==  'Submitted' && frappe.user_roles.includes('SAID Chief') && !frappe.user_roles.includes('Administrator') )) && !frm.doc[field]
                if (!frm.fields_dict[field].df.hidden) {
                    setupCustomRow(frm, checkField, field);
                }
                
            }
        }
        else {
            // for (const [field, checkField] of Object.entries(customized_fields)) {
            //     $('.row.custom-row').has(`[data-fieldname="${field}"]`).removeAttr('class');
            //     $('.custom-field.check').has(`[data-fieldname="${customized_fields[field]}"]`).removeAttr('style');
            //     $('.custom-field').has(`[data-fieldname="${field}"]`).removeAttr('style');
            //     // frm.set_df_property(customized_fields[field], 'hidden', true)
            //     // read_only_user = ((frm.doc.status  ==  'Submitted' && frappe.user_roles.includes('SAID Chief') && !frappe.user_roles.includes('Administrator') )) && !frm.doc[field]
            //     // if (read_only_user){
                    
            //     // }     
            // }
        }
    }
    else {
        $('.row.custom-row').removeAttr('class');
        $('.custom-field.check').removeAttr('style');
        $('.custom-field').removeAttr('style');
    }  

              
}

function getFieldNameByValue(customized_fields, targetValue) {
    let fieldNames = Object.keys(customized_fields).filter(
        key => customized_fields[key] === targetValue
    );
    if (cur_frm.read_only){
        return fieldNames || null;
    }
    let readOnlyFields = fieldNames.filter(fieldName => cur_frm.fields_dict[fieldName].df.read_only);
    return readOnlyFields || null;
}


function make_read_only_jquery(field){
    
    $(document).ready(function () {
        read_only_sigici_field = field.fieldname
        label_text = field.label

        if (field.hasOwnProperty('translate')){
            label_text = field.translate
        }
        let sigiciDiv = $(`[data-fieldname="${read_only_sigici_field}"]`);
        if (sigiciDiv.length) {
            if (!sigiciDiv.find('label.control-label').html().trim()){
                let lable = sigiciDiv.find('label.control-label')
                lable.html(label_text)
            }
            sigiciDiv.removeClass('hide-control');
            sigiciDiv.find('.control-input').css('display', 'none');
            sigiciDiv.find('.control-input').css('display', 'none');
            sigiciDiv.find('.control-value').removeAttr('style');
        }
    });
}


function display_fields(frm) {
    // To show orange color on all sigici fields base on user login and workflows.
    // if (
    //     ["Pending Supervisor Validation", "SAID Cheif Rejected", "Pending SAID Chief Approval",  "Supervisor Rejected", "Submitted"].includes(frm.doc.status) && 
    //     frm.doc.ncc_taxpayer_account_number === 'NCC existant'
    // ){
    //     const editableFields = Object.values(customized_fields);
    //     sigici_field_name = Object.keys(customized_fields)
    //     sigici_field_name.forEach(field => {
    //         let label = frm.fields_dict[field].df.label
    //         frm.fields_dict[field].df.label = '<span style="color: #FF3C00 !important;">' + label + '</span>'
    //     })
    // }
    if (
        (["Pending Supervisor Validation", "SAID Cheif Rejected", "Pending SAID Chief Approval",  "Supervisor Rejected", "Submitted"].includes(frm.doc.status) &&
        frm.doc.ncc_taxpayer_account_number === 'NCC existant'
        && !frappe.user_roles.includes('Administrator') && !frappe.user_roles.includes('Survey Admin'))
    ) {
        const editableFields = Object.values(customized_fields);
        sigici_field_name = Object.keys(customized_fields)
        sigici_field_name.forEach(field => {
            let label = cur_frm.fields_dict[field].df.label
            cur_frm.fields_dict[field].df.label = label
        })
        
        if (frappe.user_roles.includes('Supervisor')){
            frm.fields_dict && Object.keys(frm.fields_dict).forEach(field => {
                if (!editableFields.includes(field)) {
                    frm.set_df_property(field, 'read_only', 1);
                } else {
                   
                    frm.set_df_property(field, 'read_only', 0);
                }
                });
        }
        if (frappe.user_roles.includes('SAID Chief') || frappe.user_roles.includes('Supervisor')){
            frm.fields_dict && Object.keys(frm.fields_dict).forEach(field => {
                if (editableFields.includes(field)) {
                    // read_only_sigici_field = getFieldNameByValue(customized_fields, field)
                    // make_read_only_jquery(read_only_sigici_field)
                    frm.set_df_property(field, 'read_only', 0);
                }
            });
        }
        // if (frm.doc.status  ==  'Submitted' && frappe.user_roles.includes('SAID Chief')
        // ) {
        //     Object.keys(customized_fields).forEach(field => {
        //         if (!frm.doc[field]){
        //             frm.set_df_property(customized_fields[field], 'hidden', true)
        //         }
                
        //     })
        // }

    } 
}

function check_is_supervisor_workflow(frm){
    is_admin_user = (['Administrator', 'Survey Admin'].some(role => frappe.user_roles.includes(role)))
    is_supervisor_user = frappe.user_roles.includes('Supervisor') && !is_admin_user
    is_ncc_existant = (frm.doc.ncc_taxpayer_account_number == 'NCC existant')

    is_supervisor_on_the_workflow = ["Pending Supervisor Validation", "SAID Cheif Rejected"].includes(frm.doc.status)
    return is_supervisor_user && is_supervisor_on_the_workflow & is_ncc_existant

}

function custom_hidden_field(frm, field){
    frm.set_df_property(field, 'hidden', 1)
}