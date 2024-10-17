// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Cadastral Parcel", {
	refresh(frm) {
        map()
        frm.set_query('enterprise', function() {
            return {
                filters: {
                    'parent': frm.doc.name
                }
            };
        });
	},

    // section: function(frm){
    //     if (!frm.doc.cadastral_created_by_map){
    //         frappe.call({
    //             method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_ilots_layers',
    //             args: {'section': frm.doc.section},
    //             callback: function(response) {
    //                 if (response.message) {
    //                     set_field_options("ilots", response.message)
    //                 } 
    //             }
    //         });
    //     }
    // },
    // ilots: function(frm){
    //     if (!frm.doc.cadastral_created_by_map){
    //         frappe.call({
    //             method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_lots_layers',
    //             args: {'section': frm.doc.section, 'ilots': frm.doc.ilots},
    //             callback: function(response) {
    //                 if (response.message) {
    //                     set_field_options("lots", response.message)
    //                 }
    //             }
    //         })
    //     }
    // },
    // lots: function(frm){
    //     if (!frm.doc.cadastral_created_by_map){
    //         frappe.call({
    //             method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.fetch_cadastral_layers',
    //             args: {'lots': frm.doc.lots},
    //             callback: function(response) {
    //                 if (response.message) {
                        
    //                     frm.set_value("cadastral_parcel", response.message)
    //                 } else {
    //                     frappe.msgprint(__('Failed to fetch data from GeoServer'));
    //                 }
    //             }
    //         });
    //     }
        
    // },
    survey: function(frm){
        map()
        const coordinates =  JSON.parse(frm.doc.survey)['features'][0]['geometry']['coordinates'];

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
                        frm.set_value("longitude", long)
                        frm.set_value("latitude", latitude)
                } 
            }
        });
    },
    create_enterprise: function(frm) {
        frappe.new_doc('Enterprise', {
            cadastral_parent: frm.doc.name
        }).then(function(doc) {
            frappe.set_route('Form', 'Enterprise', doc.name);
        });
    }

});

function map(){
    const map = cur_frm.get_field('survey').map

    const tileLayer = L.tileLayer.wms(`https://geoserver.groupstrategy7.com/geoserver/donness_app_recensement/wms`, {
                        layers: '	donness_app_recensement:LOTS',
                        format: 'image/png',
                        transparent: true,
                        version: '1.1.0',
                        attribution: 'GeoServer WMS'
                    }).addTo(map);

    tileLayer.addTo(map);
    map.setView([5.300, -3.980], 14);
    cur_frm.get_field('survey').map.invalidateSize();

}