// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Cadastral Parcel", {
	refresh(frm) {
        map()
        refresh_field('enterprise')
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_enterpresis",
            args: { 'parent': frm.doc.name },
            async: false,
            callback: function (r) {

                html = frappe.render_template('cadastral_parcel', r.message)
                var wrapper = frm.fields_dict["enterprises"].$wrapper;
                wrapper.html(html);
            }
        });

        $('button[data-fieldname="create_enterprise"]').css({
            'background-color':'#171717', 
            'color': 'white',
            'border': 'none',
            'border-radius': '5px',
            'padding': '10px 10px',
            'cursor': 'pointer',
            'float': 'right',
        });
    },
   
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
                        if ('address' in response.message) {
                            frm.set_value("cadastral_parcel_address", response.message['address']);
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
        })
    }

});

function map(){
    const map = cur_frm.get_field('survey').map
    const workspace = 'donness_app_recensement_updates'
    const layer_name = 'donness_app_recensement_updates:lots'
    const tileLayer = L.tileLayer.wms(`https://geoserver.groupstrategy7.com/geoserver/${workspace}/wms`, {
                        maxZoom: 35,
                        layers: layer_name,
                        format: 'image/png',
                        transparent: true,
                        version: '1.1.0',
                        attribution: 'GeoServer WMS'
                    }).addTo(map);

    tileLayer.addTo(map);
    map.setView([5.300, -3.980], 14);
    cur_frm.get_field('survey').map.invalidateSize();

}