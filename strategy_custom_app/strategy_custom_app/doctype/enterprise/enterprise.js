// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Enterprise", {
    async validate(frm){
        if (frm.doc.ncc_taxpayer_account_number == 'Existing NCC'){
            const is_valid_ncc = await validate_ncc_tan(frm);
            if (!is_valid_ncc ) {
                frappe.msgprint(__('NCC must be 8 characters long: 1 capital letter followed by 7 digits.'));
                frappe.validated = false; 
            }
        }
        

    },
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
    refresh: function(frm){
        // frappe.call({
        //     method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_geoserver_layers',
        //     callback: function(response) {
        //         if (response.message) {
                    
        //             set_field_options("section", response.message)
                    
        //         } 
        //     }
        // });
        // map()
            },
    after_save: function(frm){
        if (frm.doc.cadastral_parent) {
            frappe.set_route('Form', 'cadastral-parcel', frm.doc.cadastral_parent);
        }
    },

    section: function(frm){
        if (!frm.doc.cadastral_created_by_map){
            frappe.call({
                method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_ilots_layers',
                args: {'section': frm.doc.section},
                callback: function(response) {
                    if (response.message) {
                        set_field_options("ilots", response.message)
                    } 
                }
            });
        }
    },
    ilots: function(frm){
        if (!frm.doc.cadastral_created_by_map){
            frappe.call({
                method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_lots_layers',
                args: {'section': frm.doc.section, 'ilots': frm.doc.ilots},
                callback: function(response) {
                    if (response.message) {
                        set_field_options("lots", response.message)
                    }
                }
            })
        }
    },
    lots: function(frm){
        if (!frm.doc.cadastral_created_by_map){
            frappe.call({
                method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_cadastral_layers',
                args: {'lots': frm.doc.lots},
                callback: function(response) {
                    if (response.message) {
                        
                        frm.set_value("cadastral_parcel", response.message)
                    } else {
                        frappe.msgprint(__('Failed to fetch data from GeoServer'));
                    }
                }
            });
        }
        
    },
    surveys: function(frm){
        map()
        const coordinates =  JSON.parse(frm.doc.surveys)['features'][0]['geometry']['coordinates'];

        const long = coordinates[0];
        const latitude = coordinates[1];
        frappe.call({
            method: 'strategy_custom_app.strategy_custom_app.api.geoserver_layers.geospatial_data',
            args: {'long': long, 'lat': latitude},
            callback: function(response) {
                if (response.message) {
                        if ('cadastral_parcel' in response.message) {
                            frm.set_value("cadastral_parcel", response.message['cadastral_parcel']);
                        }
                        if ('lots' in response.message) {
                            frm.set_value("lots", response.message['lots']);
                        }
                        if ('ilots' in response.message) {
                            frm.set_value("ilots", response.message['ilots']);
                        }
                        if ('section' in response.message) {
                            frm.set_value("section", response.message['section']);
                        }
                    frm.set_value("cadastral_created_by_map", 1)
                } 
            }
        });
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
    // Regular expression for validation (1 capital letter and 7 digits)
    const ncc_pattern = /^[A-Z][0-9]{7}$/;
    return ncc_tan_value && ncc_pattern.test(ncc_tan_value);
}