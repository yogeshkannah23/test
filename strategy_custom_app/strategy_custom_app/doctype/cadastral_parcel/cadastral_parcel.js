// Copyright (c) 2024, Oumar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Cadastral Parcel", {
    async setup(frm) {
        const roles = ["SAID Chief", "Supervisor", "Investigator Assessment Agent", "Investigator"];
        const userLists = {};
    
        for (const role of roles) {
            userLists[role] = await get_user_list(role);
        }
    
        const setQuery = (fieldName, role) => {
            frm.set_query(fieldName, function (doc) {
                return {
                    filters: {
                        name: ["IN", userLists[role]],
                    },
                };
            });
        };
    
        setQuery("said_chiefs", "SAID Chief");
        setQuery("plate_investigators", "Investigator Assessment Agent");
        setQuery("investigators", "Investigator");
        setQuery("supervisors", "Supervisor");
    },  

	refresh(frm) {
        map()
        update_read_only(frm)
        refresh_field('enterprise')
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_enterpresis_and_identification",
            args: { 'parent': frm.doc.name },
            async: false,
            callback: function (r) {

                html = frappe.render_template('cadastral_parcel', r.message)
                var wrapper = frm.fields_dict["enterprises"].$wrapper;
                wrapper.html(html);
            }
        });

        $('button[data-fieldname="add_a_company"]').css({
            'background-color':'#171717', 
            'color': 'white',
            'border': 'none',
            'border-radius': '5px',
            'padding': '10px 10px',
            'cursor': 'pointer',
            'float': 'right',
        });
        $('button[data-fieldname="add_a_company_identification"]').css({
            'background-color':'#171717', 
            'color': 'white',
            'border': 'none',
            'border-radius': '5px',
            'padding': '10px 10px',
            'cursor': 'pointer',
            'float': 'right',
        });
        frappe.call({
            method: "frappe.client.get_list",
            args: {
                doctype: "File",
                filters: {
                    attached_to_doctype: frm.doctype,
                    attached_to_name: frm.doc.name
                },
                fields: ["file_url", "file_name"]
            },
            callback: function(r) {
                const files = r.message || [];
        
                if (frm.fields_dict.attachments) {
                    if (files.length === 0) {
                        frm.fields_dict.attachments.$wrapper.html(`
                            <p style="font-style: italic;font-size: 14px;color: #888;margin: 16px 0;padding: 10px;border: 1px dashed #ccc;border-radius: 4px;text-align: center;">
                                ${__("No attachments available.")}
                            </p>
                        `);
                    } else {
                        let photo_count = 0;
                        let video_count = 0;
        
                        const IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "gif", "webp"];
                        const VIDEO_EXTENSIONS = ["mp4", "webm", "ogg"];
        
                        const media_items = [];
        
                        files.forEach(file => {
                            const file_url = file.file_url;
                            const ext = file_url.split('.').pop().toLowerCase();
        
                            if (IMAGE_EXTENSIONS.includes(ext)) {
                                photo_count++;
                                media_items.push(`
                                    <a href="${file_url}" target="_blank">
                                        <img src="${file_url}" style="width: 450px; height: 300px; object-fit: contain; border: 1px solid #ADD5C5; border-radius: 4px;" />
                                    </a>
                                `);
                            } else if (VIDEO_EXTENSIONS.includes(ext)) {
                                video_count++;
                                media_items.push(`
                                    <a href="${file_url}" target="_blank">
                                        <video controls style="width: 450px; height: 300px; object-fit: contain; border: 1px solid #ADD5C5; border-radius: 4px;">
                                            <source src="${file_url}" type="video/${ext}">
                                            Your browser does not support the video tag.
                                        </video>
                                    </a>
                                `);
                            } else {
                                media_items.push(`<p><a href="${file_url}" target="_blank">${file.file_name}</a></p>`);
                            }
                        });
        
                        const countSummary = `
                            <p style="font-weight: 600; font-size: 16px;">
                                ${photo_count} ${__("Photo(s)")}, ${video_count} ${__("Video(s)")}
                            </p><hr>
                        `;
                        const dateInfo = `
                            <div style="font-weight: 600; margin-bottom: 20px; margin-top: 20px; font-size: 16px; color: #555;">
                                <strong>${__("Date of Creation")}:</strong> ${frappe.datetime.str_to_user(frm.doc.creation).split(" ")[0]}<br>
                                <strong>${__("Date of Modification")}:</strong> ${frappe.datetime.str_to_user(frm.doc.modified).split(" ")[0]}
                            </div>
                        `;
        
                        const wrapper_html = `
                            <div style="border: 2px solid #ADD5C5; border-radius: 8px; padding: 20px; background-color: #fff; box-shadow: 0 2px 6px rgba(0,0,0,0.05); margin-bottom: 20px;">
                                ${countSummary}
                                <div id="media-slider" style="position: relative; width: 450px; height: 300px; margin: auto; text-align: center;">
                                    <div id="media-container">${media_items[0]}</div>
                                    <button id="prev-media" style="color: #ADD5C5; position: absolute; left: -40px; top: 40%; transform: translateY(-50%); font-size: 20px; background: none; border: none; cursor: pointer; transition: color 0.3s;"onmouseover="this.style.color='#4CAF50';"onmouseout="this.style.color='#ADD5C5';">&#10094;
                                    </button>
                                    <button id="next-media" style="color: #ADD5C5; position: absolute; right: -40px; top: 40%; transform: translateY(-50%); font-size: 20px; background: none; border: none; cursor: pointer; transition: color 0.3s;"onmouseover="this.style.color='#4CAF50';"onmouseout="this.style.color='#ADD5C5';">&#10095;
                                    </button>
                                </div>
                                ${dateInfo}
                            </div>
        
                            <script>
                                let currentIndex = 0;
                                const mediaItems = ${JSON.stringify(media_items)};
                                document.getElementById('prev-media').addEventListener('click', () => {
                                    currentIndex = (currentIndex - 1 + mediaItems.length) % mediaItems.length;
                                    document.getElementById('media-container').innerHTML = mediaItems[currentIndex];
                                });
                                document.getElementById('next-media').addEventListener('click', () => {
                                    currentIndex = (currentIndex + 1) % mediaItems.length;
                                    document.getElementById('media-container').innerHTML = mediaItems[currentIndex];
                                });
                            </script>
                        `;
        
                        frm.fields_dict.attachments.$wrapper.html(wrapper_html);
                    }
                }
            }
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
                        if ('region' in response.message) {
                            frm.set_value("region", response.message['region']);
                        }
                        if ('municipality' in response.message) {
                            frm.set_value("municipality", response.message['municipality']);
                        }
                        if ('cadastral_parcel_number' in response.message) {
                            frm.set_value("cadastral_parcel_number", response.message['cadastral_parcel_number']);
                        }
                        if ('said' in response.message) {
                            frm.set_value("said", response.message['said']);
                        }
                        frm.set_value("longitude", long)
                        frm.set_value("latitude", latitude)
                } 
            }
        });
    },
    add_a_company: function(frm) {
        frappe.new_doc('Enterprise', {
            cadastral_parent: frm.doc.name,
        })
    },
    add_a_company_identification: function(frm){
        frappe.new_doc('Enterprise Identification', {
            cadastral_parent: frm.doc.name,
        })
    },

    said_chiefs: update_assignment_status,
    plate_investigators: update_assignment_status,
    supervisors: update_assignment_status,
    investigators: update_assignment_status
});
    
function map(){
    frappe.call({
        method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_cadastral_parcel_layer_map_name_and_url",
        callback: function(r){
            
            if (r.message){
                let geoserver_url = r.message['url']
                let layers = r.message['layers']
                const map = cur_frm.get_field('survey').map

                layers.forEach((layer) => {
                    const layerParts = layer.split(':');
                    const namespace = layerParts[0];
                    const layerName = layerParts[1];
                    const tile_layer = tilelayer(geoserver_url, namespace, layer, map);
                    tile_layer.addTo(map);
                })

                if (!cur_frm.doc.survey){
                    map.setView([5.306347667117511, -3.8026428222656254], 10);
                }
                
                cur_frm.get_field('survey').map.invalidateSize();
            }
        }
    })
    
}


function get_user_list(role) {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_user_list_based_on_role",
            args: { role_name: role },
            callback: function(r) {
                if (r.message) {
                    resolve(r.message);
                } else {
                    reject("No data found");
                }
            },
            error: function(err) {
                reject(err);
            }
        });
    });
}

function update_read_only(frm){
    editableFields = ['status']
    if (!(['Administrator', 'Survey Admin'].some(role => frappe.user_roles.includes(role)))){
        frm.fields_dict && Object.keys(frm.fields_dict).forEach(field => {
            if (!editableFields.includes(field)) {
                frm.set_df_property(field, 'read_only', 1);
            }
        })
    }
    
}

function tilelayer(geoserver_url, workspace, layer_name, map) {

    return L.tileLayer.wms(`${geoserver_url}/geoserver/${workspace}/wms`, {
        maxZoom: 35,
        layers: layer_name,
        format: 'image/png',
        transparent: true,
        version: '1.1.0',
        attribution: 'GeoServer WMS'
    }).addTo(map);
}

function update_assignment_status(frm) {
    let doc = frm.doc;
    if (doc.said_chiefs.length > 0 && doc.plate_investigators.length > 0 && doc.supervisors.length > 0 && doc.investigators.length > 0) {
        doc.assigned = 'Yes';
    } else {
        doc.assigned = 'No';
    }
    refresh_field("assigned");
}