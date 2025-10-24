frappe.pages['thematic-map'].on_page_load = function (wrapper) {
    
    // ============================================================================
    // PAGE INITIALIZATION
    // ============================================================================
    
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Thematic Map'),
        single_column: true
    });

    $(wrapper).html(frappe.render_template("thematic_map", {}));

    let root_element = $(wrapper).get(0);
    if (!root_element) return;

    // ============================================================================
    // STATE MANAGEMENT
    // ============================================================================
    
    const filterState = {
        region: null,
        municipalities: [],
        sections: [],
        parcels: [],
        parcel_status: [],
        assigned: [],
        activity: [],
        economic_inactivity: [],
        status_ent: [],
        tax_payer: [],
        start_date: null,
        end_date: null
    };
    
    let full_section = []; 
    const legend = {
        assigned: {
            "Yes": "Assigned",
            "No": "Not Assigned"
        },
        status: {
            "à visiter": "To Visit",
            "visitée": "Visited"  
        },
        economic: {
            "yes": "Economic Inactivity - Yes",
            "no": "Economic Inactivity - No"
        },
        activity: {
            "enterprise identification": "Enterprise Identification",
            "enterprise": "Enterprise"
        },
        status_ent: {},
        tax_payer: {
            "personne physique": "#2E8B57",
            "personne morale": "#3C1414"
        }
    }

    const cacheStore = {
        municipality: null,
        sections: {},
        parcels: {}
    };

    // ============================================================================
    // MAP SETUP AND CONFIGURATION
    // ============================================================================
    
    let map = L.map('cadastral-map', {
        zoomControl: false,
        maxZoom: 22,
      }).setView([5.3063, -3.8026], 10);
      

      L.control.zoom({
        position: 'topright'
      }).addTo(map);
      
    setTimeout(() => map.invalidateSize(), 200);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    let cadastralLayers = []; 

    function tilelayer(geoserver_url, workspace, layer_name, style) {
        const layer = L.tileLayer.wms(`${geoserver_url}/geoserver/${workspace}/wms`, {
            maxZoom: 35,
            styles: style,  
            layers: layer_name,
            format: 'image/png',
            transparent: true,
            version: '1.1.0',
            attribution: 'GeoServer WMS'
        });
    
        cadastralLayers.push(layer);  
        return layer;
    }

    function loadCadastralLayers() {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_thematic_layer_map_name_and_url",
            callback: function (r) {
                if (r.message) {
                    let { url: geoserver_url, layers, style } = r.message;
                
                    layers.forEach((layer, index) => {
                        const namespace = layer.split(':')[0];
                        const layerName = layer.split(':')[1];
                        const layerStyle = style[index] || 'polygon'; 
                
                        const tileLayer = tilelayer(geoserver_url, namespace, layerName, layerStyle);
                        tileLayer.addTo(map);
                    });
                }
            }
        });
    }
    
    
    function removeCadastralLayers() {
        cadastralLayers.forEach(layer => {
            map.removeLayer(layer);
        });
        cadastralLayers = [];  
    }

    // ============================================================================
    // MARKER MANAGEMENT SYSTEM
    // ============================================================================
    const markerColors = {
        assigned: {
            "yes": "#DDD06A",
            "no": "#049494"
        },
        status: {
            "à visiter": "#f3be20", 
            "visitée": "Green"
        },
        economic: {
            "yes": "Blue",
            "no": "#8B008B"
        },
        activity: {
            "enterprise identification": "#3C1414",
            "enterprise": "#34495E"
        },
        status_ent: {
            "pending verification": "#0070FF", // blue violet
            "pending supervisor approval": "#3B00DB", //#8B4513 Brown orange
            "rejected by supervisor": "#7C0902", // crimson red
            "rejected by said manager": "#d41919", // dark red
            "pending said manager approval": "#C04000", // dodger blue
            
            "submitted": "#004953" // forest green
        },
        tax_payer: {
            "personne physique": "#CD7F32",
            "personne morale": "#00FF00"
        }
    };

    const markerGroups = {
        assigned: {},
        status: {},
        economic: {},
        activity: {},
        status_ent: {},
        tax_payer: {}
    };

    const markerOffsets = {
        assigned: { lat: 0.00004, lng: 0 }, // Up
        status: { lat: 0, lng: -0.00004 }, // Left  
        economic: { lat: 0, lng: 0.00004 }, // Right
        activity: { lat: -0.00004, lng: 0 }, // Down
        status_ent: { lat: 0.00004, lng: -0.00004 }, // Up-Left diagonal
        tax_payer: { lat: 0.00004, lng: 0.00004 } // Up-Right diagonal
    };

    function getMarkerSize(zoom) {
        if (zoom < 14) return 0;
        if (zoom >= 14 && zoom <= 16) return 2;
        if (zoom >= 17 && zoom <= 19) return 5;
        if (zoom >= 21) return 12;
        return 7;
    }

    document.getElementById("toggleFiltersBtn").addEventListener("click", function () {
        const section = document.querySelector(".my-section");
        const btn = document.getElementById("toggleFiltersBtn");
        const icon = document.getElementById("toggleIcon");
    
        // Toggle panel
        section.classList.toggle("active");
        // Toggle button position
        btn.classList.toggle("active");
    
        // Swap icon
        if (icon.classList.contains("fa-chevron-right")) {
            icon.classList.remove("fa-chevron-right");
            icon.classList.add("fa-chevron-left");
        } else {
            icon.classList.remove("fa-chevron-left");
            icon.classList.add("fa-chevron-right");
        }
    });
    
      
      
    function updateMarkerVisibility() {
        const zoom = map.getZoom();
        Object.values(markerGroups).forEach(groupByValue => {
            Object.values(groupByValue).forEach(layerGroup => {
                layerGroup.eachLayer(marker => {
                    const newSize = getMarkerSize(zoom);
                    if (newSize === 0) {
                        marker.setStyle({ opacity: 0, fillOpacity: 0 });
                    } else {
                        marker.setStyle({
                            radius: newSize,
                            opacity: 1, 
                            fillOpacity: 0.9
                        });
                    }
                });
            });
        });
    }
    
    map.on("zoomend", updateMarkerVisibility);

    function renderMarkersForType(type, values, parcels) {
        Object.keys(markerGroups[type]).forEach(val => {
            if (!values.includes(val)) {
                map.removeLayer(markerGroups[type][val]);
                delete markerGroups[type][val];
            }
        });
        values.forEach(val => {
            if (markerGroups[type][val]) {
                map.removeLayer(markerGroups[type][val]);
            }
            const group = L.layerGroup();
            parcels
                .filter(parcel => {
                    let prop = parcel[type];
                    return prop && (prop.toLowerCase() === val.toLowerCase());
                })
                .forEach(parcel => {
                    const lat = parseFloat(parcel.latitude || parcel.lat);
                    const lng = parseFloat(parcel.longitude || parcel.lng);
                    if (isNaN(lat) || isNaN(lng)) return;
                    
                    const color = markerColors[type]?.[(val.toLowerCase())] || "black";
                    const offset = markerOffsets[type] || { lat: 0, lng: 0 };

                    let marker;
                    if (type === 'status') {
                        marker = L.shapeMarker([lat + offset.lat, lng + offset.lng], {
                            shape: 'square',
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2,
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    } else if (type === 'activity') {
                        marker = L.shapeMarker([lat + offset.lat, lng + offset.lng], {
                            shape: 'triangle',
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2,
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    } else if (type === 'economic') {
                        marker = L.shapeMarker([lat + offset.lat, lng + offset.lng], {
                            shape: 'diamond',
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2,
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    } else if (type === 'status_ent') {
                        marker = L.shapeMarker([lat + offset.lat, lng + offset.lng], {
                            shape: 'square',
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2,
                            fillColor: color,
                            fillOpacity: 0.9,
                        });
                    }else {
                        marker = L.circleMarker([lat + offset.lat, lng + offset.lng], {
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2,
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    }

                    const legendLabel = legend[type] && legend[type][val] ? legend[type][val] : val; // fallback if not found
                    marker.bindPopup(`
                        <b>${__("Parcel")}:</b> ${parcel.name || ""}<br>
                        <b>${__("Legend")}:</b> ${__(legendLabel)}
                    `);
                    
                    group.addLayer(marker);
                });
                
            markerGroups[type][val] = group;
            group.addTo(map);
        }); 
        updateMarkerVisibility();
    }

    // ============================================================================
    // BACKEND DATA FETCHING FUNCTIONS
    // ============================================================================

    function fetchAssignedParcels(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections.length) || (!filterState.municipalities.length)) {
            frappe.msgprint(__("Select Municipality and Section"));
            resetParcel();
            return;
        }

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_assigned_parcels",
            args: {
                assigned: selectedValues,
                sections: filterState.sections,
                municipality: filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("assigned", selectedValues, res.message);
                }
            }
        });
    }

    function fetchEntStatus(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections.length) || (!filterState.municipalities.length)) {
            frappe.msgprint(__("Select Municipality and Section"));
            resetParcel();
            return;
        }

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_enetrprise_status_parcels",
            args: {
                status_ent: selectedValues,
                sections: filterState.sections,
                municipality: filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("status_ent", selectedValues, res.message);
                }
            }
        });
    }

    // const StatusParcelsId = root_element.querySelector('#multiSelectParcelStatus');
    // StatusParcelsId.addEventListener('change', function () {
    //     fetchStatusParcels(filterState.parcel_status)
    // });
    function fetchStatusParcels(selectedValues) {
        if (!selectedValues.length) {
            selectedValues='thematic_map'
        };
        if ((!filterState.sections.length) || (!filterState.municipalities.length)) {
            frappe.msgprint(__("Select Municipality and Section"));
            resetParcel();
            return;
        }
        values =filterState.parcel_status.length ? filterState.parcel_status : ['thematic_map']
       
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_thematic_map_polygons_and_url",
            args:{region:filterState.region,
                parcel_status: values
            },
            callback: function (r) {
                if (r.message) {
                    removeCadastralLayers(); 
                    let { url: geoserver_url, layers, style } = r.message;
                
                    layers.forEach((layer, index) => {
                        const namespace = layer.split(':')[0];
                        const layerName = layer.split(':')[1];
                        const layerStyle = style[index] || 'polygon'; 
                
                        const tileLayer = tilelayer(geoserver_url, namespace, layerName, layerStyle);
                        tileLayer.addTo(map);
                    });
                }
            }
        });
    }

    function fetchEconomicParcels(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections.length) || (!filterState.municipalities.length)) {
            frappe.msgprint(__("Select Municipality and Section"));
            resetParcel();
            return;
        }

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_economic_parcels",
            args: {
                economic: selectedValues,
                sections: filterState.sections,
                municipality: filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("economic", selectedValues, res.message);
                }
            }
        });
    }

    function fetchActivityParcels(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections.length) || (!filterState.municipalities.length)) {
            frappe.msgprint(__("Select Municipality and Section"));
            resetParcel();
            return;
        }

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_activity_parcels",
            args: {
                activity: selectedValues,
                sections: filterState.sections,
                municipality: filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("activity", selectedValues, res.message);
                }
            }
        });
    }

    function fetchTaxPayer(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections.length) || (!filterState.municipalities.length)) {
            frappe.msgprint(__("Select Municipality and Section"));
            resetParcel();
            return;
        }

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_tax_payer",
            args: {
                tax_payer: selectedValues,
                sections: filterState.sections,
                municipality: filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("tax_payer", selectedValues, res.message);
                }
            }
        });
    }
    
    // ============================================================================
    // FILTER RESET FUNCTIONS
    // ============================================================================

    function clearAllMarkerGroups() {
        Object.values(markerGroups).forEach(groupByValue => {
            Object.values(groupByValue).forEach(layerGroup => {
                map.removeLayer(layerGroup);
            });
        });
        Object.keys(markerGroups).forEach(type => {
            markerGroups[type] = {};
        });
    }

    function resetEconomicInactivity() {
        const noActivityYes = root_element.querySelector('#noActivityYes');
        const noActivityNo = root_element.querySelector('#noActivityNo');

        if (noActivityYes) noActivityYes.checked = false;
        if (noActivityNo) noActivityNo.checked = false;

        filterState.economic_inactivity = []; 
        resetEnterpriseStatus();
    }

    function resetEnterprise() {
        const enterpriseControl = root_element.querySelector('#enterpriseControl');
        const enterpriseIdentification = root_element.querySelector('#enterpriseIdentification');

        if (enterpriseIdentification) enterpriseIdentification.checked = false;
        if (enterpriseControl) enterpriseControl.checked = false;

        filterState.activity = [];
        resetEconomicInactivity();
    }

    function resetEnterpriseStatus() {
        filterState.status_ent = [];
        const multiSelectEntStatus = root_element.querySelector('#multiSelectEntStatus');
        if (multiSelectEntStatus) multiSelectEntStatus.value = "";
        const entStatusContainer = root_element.querySelector("#multiselect-entstatus-container");
        if (entStatusContainer) entStatusContainer.innerHTML = "";
        resetTaxPayer();
    }

    function resetTaxPayer() {
        filterState.tax_payer = [];
        const multiSelectTaxpayer = root_element.querySelector('#multiSelectTaxpayer');
        if (multiSelectTaxpayer) multiSelectTaxpayer.value = "";
        const taxpayerContainer = root_element.querySelector("#multiselect-taxpayer-container");
        if (taxpayerContainer) taxpayerContainer.innerHTML = "";
    }

    function resetParcel() {
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        filterState.activity = [];
        filterState.economic_inactivity = [];
        filterState.status_ent = [];
        filterState.tax_payer = [];

        const multiSelectParcel = root_element.querySelector('#multiSelectParcel');
        const multiSelectParcelStatus = root_element.querySelector('#multiSelectParcelStatus');
        const multiSelectAssigned = root_element.querySelector('#multiSelectAssigned');

        if (multiSelectParcel) multiSelectParcel.innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
        if (multiSelectParcelStatus) multiSelectParcelStatus.value = "";
        if (multiSelectAssigned) multiSelectAssigned.value = "";

        const parcelContainer = root_element.querySelector("#multiselect-parcel-container");
        const statusContainer = root_element.querySelector("#multiselect-parcel-status-container");
        const assignedContainer = root_element.querySelector("#multiselect-assigned-container");

        if (parcelContainer) parcelContainer.innerHTML = "";
        if (statusContainer) statusContainer.innerHTML = "";
        if (assignedContainer) assignedContainer.innerHTML = "";

        resetEnterprise();
        clearAllMarkerGroups();
    }

    function resetSection() {
        filterState.sections = [];
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        filterState.activity = [];
        filterState.economic_inactivity = [];
        filterState.status_ent = [];
        filterState.tax_payer = [];

        const multiSelectSection = root_element.querySelector('#multiSelectSection');
        const sectionContainer = root_element.querySelector("#multiselect-section-container");

        if (multiSelectSection) multiSelectSection.innerHTML = '<option value="">' + __('Select Section') + '</option>';
        if (sectionContainer) sectionContainer.innerHTML = "";

        resetParcel();
    }

    function resetMunicipality() {
        filterState.municipalities = [];
        filterState.sections = [];
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        filterState.activity = [];
        filterState.economic_inactivity = [];
        filterState.status_ent = [];
        filterState.tax_payer = [];

        const multiSelectMunicipality = root_element.querySelector('#multiSelectMunicipality');
        const municipalityContainer = root_element.querySelector("#multiselect-municipality-container");

        if (multiSelectMunicipality) multiSelectMunicipality.innerHTML = '<option value="">' + __('Select Municipality') + '</option>';
        if (municipalityContainer) municipalityContainer.innerHTML = "";

        resetSection();
    }

    // ============================================================================
    // REGION FILTER MANAGEMENT
    // ============================================================================


    function fetchRegion() {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_region",
            callback: function (r) {
                let regions = r.message || [];
                let options = '<option value="">' + __('Select Region') + '</option>';
                regions.forEach(item => {
                    options += `<option value="${item}">${item}</option>`;
                });

                const filterRegion = root_element.querySelector('#filterRegion');
                if (filterRegion) filterRegion.innerHTML = options;
            }
        });

        const filterRegionElement = root_element.querySelector('#filterRegion');
        if (filterRegionElement) {
            filterRegionElement.addEventListener('change', function () {
                filterState.region = this.value || null;
                enableBtn()
                resetMunicipality();

            if (this.value) {
                fetchMunicipality(this.value);
                showSectionLoader();
                
                frappe.call({
                    method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.load_municipality_data",
                    args: { region_name: this.value },
                    callback: function (res) {
                        if (res.message) {
                            cacheStore.municipality = res.message.municipality;
                            cacheStore.sections = res.message.sections;
                            cacheStore.parcels = res.message.parcels;
                        }
                        hideSectionLoader();
                    },
                    error: function () {
                        hideSectionLoader();
                    }
                });
                loadCadastralLayers()
            }
            });
        }
    }

    // ============================================================================
    // MUNICIPALITY FILTER MANAGEMENT  
    // ============================================================================
    
    function fetchMunicipality(region) {
        if (!region) return;

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
            args: { region },
            callback: function (r) {
                let municipalities = r.message || [];
                let options = '<option value="">' + __('Select Municipality') + '</option>';
                municipalities.forEach(item => {
                    options += `<option value="${item}">${item}</option>`;
                });

                const select = root_element.querySelector('#multiSelectMunicipality');
                if (select) {
                    select.innerHTML = options;
                    select.addEventListener('change', function () {
                        const value = this.value;
                        // resetSection();

                        if (value && !filterState.municipalities.includes(value)) {
                            filterState.municipalities.push(value);
                            renderSelectedItems("#multiselect-municipality-container", filterState.municipalities);
                            // fetchSections(value);

                            if (filterState.municipalities.length === 1) {
                                let municipalityData = cacheStore.municipality;
                                if (municipalityData && municipalityData.bbox) {
                                    let [minX, minY, maxX, maxY] = municipalityData.bbox;
                                    map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 16 });
                                } else {
                                    map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
                                }
                            }
                        }
                        this.value = "";
                    });
                }
            }
        });
    }
    // Section Refresh Button Handler
const refreshSectionButton = root_element.querySelector('#refreshSectionButton');
if (refreshSectionButton) {
    refreshSectionButton.addEventListener('click', function() {
        // Hide button and show spinner
        this.style.display = 'none';
        const selectBox = root_element.querySelector('.select-box');
        const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
            <span class="sr-only">Loading...</span>
        </div>`;
        selectBox.insertAdjacentHTML('beforeend', loaderHTML);
        
        // Get selected municipalities
        let selectedValues = [];
        root_element.querySelectorAll('#multiselect-municipality-container .selected-item a').forEach(item => {
            selectedValues.push(item.dataset.value);
        });
        
        let tablebody = `<option value="">Select Section</option><option value="all_sections">All Sections</option>`;
        let completedCalls = 0;
        full_section = [];
        
        if (selectedValues.length > 0) {
            selectedValues.forEach(municipality => {
                frappe.call({
                    method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality',
                    args: { municipality: municipality },
                    callback: function(r) {
                        if (r.message) {
                            r.message.forEach(item => {
                                const value = `${municipality}:${item}`;
                                tablebody += `<option value="${value}">${item}</option>`;
                                full_section.push(value);
                            });
                        }
                        completedCalls++;
                        
                        // After all calls complete
                        if (completedCalls === selectedValues.length) {
                            const selectElement = root_element.querySelector('#multiSelectSection');
                            if (selectElement) selectElement.innerHTML = tablebody;
                            
                            // Restore button and remove spinner
                            refreshSectionButton.style.display = 'block';
                            const loader = selectBox.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        }
                    }
                });
            });
        } else {
            const selectElement = root_element.querySelector('#multiSelectSection');
            if (selectElement) selectElement.innerHTML = tablebody;
            
            refreshSectionButton.style.display = 'block';
            const loader = selectBox.querySelector('.spinner-border');
            if (loader) loader.remove();
            frappe.msgprint('Please select municipality first');
        }
    });
}


    
// Parcel Refresh Button Handler
const refreshParcelButton = root_element.querySelector('#refreshParcelButton');
if (refreshParcelButton) {
    refreshParcelButton.addEventListener('click', function() {
        this.style.display = 'none';
        const selectBoxParcel = root_element.querySelectorAll('.select-box')[1]; // Second select-box is for parcels
        const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
            <span class="sr-only">Loading...</span>
        </div>`;
        selectBoxParcel.insertAdjacentHTML('beforeend', loaderHTML);
        
        let selectedValues = [];
        root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
            selectedValues.push(item.dataset.value);
        });
        
        let tablebody = `<option value="">Select Parcel</option>`;
        let completedCalls = 0;
        
        if (selectedValues.length > 0) {
            selectedValues.forEach(sectionValue => {
                const parts = sectionValue.split(':');
                const municipality = parts[0];
                const section = parts[1];
                
                frappe.call({
                    method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section',
                    args: { municipality: municipality, section: section },
                    callback: function(r) {
                        if (r.message) {
                            r.message.forEach(item => {
                                tablebody += `<option value="${municipality}:${section}:${item}">${section}: ${item}</option>`;
                            });
                        }
                        completedCalls++;
                        
                        // After all calls complete
                        if (completedCalls === selectedValues.length) {
                            const selectElement = root_element.querySelector('#multiSelectParcel');
                            if (selectElement) selectElement.innerHTML = tablebody;
                            
                            // Restore button and remove spinner
                            refreshParcelButton.style.display = 'block';
                            const loader = selectBoxParcel.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        }
                    }
                });
            });
        } else {
            // No sections selected
            const selectElement = root_element.querySelector('#multiSelectParcel');
            if (selectElement) selectElement.innerHTML = tablebody;
            
            // Restore button and remove spinner
            refreshParcelButton.style.display = 'block';
            const loader = selectBoxParcel.querySelector('.spinner-border');
            if (loader) loader.remove();
            
            frappe.msgprint('Please select sections first');
        }
    });
}



    // ============================================================================
    // SECTION FILTER MANAGEMENT
    // ============================================================================

    const multiSelectSection = root_element.querySelector('#multiSelectSection');
    if (multiSelectSection) {
        multiSelectSection.addEventListener('change', function() {
            const value = this.value;
            if (value === "all_sections") {
                // Select all sections
                filterState.sections = [...full_section]; 
                renderSelectedItems("#multiselect-section-container", filterState.sections);
            }
            else{
            const parts = value.split(':');
            const mun = parts[0];
            const sect = parts[1];
            // const parcel = parts[2];
            resetParcel();

            if (value && !filterState.sections.includes(value)) {
                filterState.sections.push(value);
                renderSelectedItems("#multiselect-section-container", filterState.sections);

                // let municipality = filterState.municipalities[filterState.municipalities.length - 1];
                let municipality = mun
                if (municipality) {
                    // fetchParcels(municipality, value);
                    
                    if (filterState.sections.length === 1 && cacheStore.sections) {
                        let sec = sect;
                        let sectionData = cacheStore.sections[sec];      
                        if (sectionData && sectionData.bbox) {
                            let [minX, minY, maxX, maxY] = sectionData.bbox;
                            map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 17.5 });
                        } 
                    }
                    else {
                        map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
                    }
                }
            }
        }
            this.value = "";
            
        });
    }
    // function fetchSections(municipality) {
    //     frappe.call({
    //         method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
    //         args: { municipality },
    //         callback: function (r) {
    //             let sections = r.message || [];
    //             let options = '<option value="">' + __('Select Section') + '</option>';
    //             sections.forEach(item => {
    //                 options += `<option value="${item}">${item}</option>`;
    //             });

    //             const select = root_element.querySelector('#multiSelectSection');
    //             if (select) {
    //                 select.innerHTML = options;

    //                 select.addEventListener('change', function () {
    //                     const value = this.value;
    //                     resetParcel();

    //                     if (value && !filterState.sections.includes(value)) {
    //                         filterState.sections.push(value);
    //                         renderSelectedItems("#multiselect-section-container", filterState.sections);

    //                         let municipality = filterState.municipalities[filterState.municipalities.length - 1];
    //                         if (municipality) {
    //                             fetchParcels(municipality, value);
                                
    //                             if (filterState.sections.length === 1 && cacheStore.sections) {
    //                                 let sec = value;
    //                                 let sectionData = cacheStore.sections[sec];      
    //                                 if (sectionData && sectionData.bbox) {
    //                                     let [minX, minY, maxX, maxY] = sectionData.bbox;
    //                                     map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 17.5 });
    //                                 } else {
    //                                     map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
    //                                 }
    //                             }
    //                         }
    //                     }
    //                     this.value = "";
    //                 });
    //             }
    //         }
    //     });
    // }
    // // Refresh parcels when refresh button clicked
    // document.getElementById('refreshParcelButton').addEventListener('click', function() {
    //     const button = this;
    //     button.classList.add('rotate');
    //     let municipality = filterState.municipalities[filterState.municipalities.length - 1];
    //     let section = filterState.sections[filterState.sections.length - 1];
    //     if (municipality && section) {
    //         resetParcel();
    //         fetchParcels(municipality, section, function() {
    //             button.classList.remove('rotate');
    //         });
    //     }
    //     else {
    //         button.classList.remove('rotate');
    //         frappe.msgprint(__("Please select Municipality and Section first"));
    //     }
    // });


    // ============================================================================
    // PARCEL FILTER MANAGEMENT
    // ============================================================================

    const multiSelectParcel = root_element.querySelector('#multiSelectParcel');
    if (multiSelectParcel) {
        multiSelectParcel.addEventListener('change', function() {
            const value = this.value;
            const parts = value.split(':');
            const mun = parts[0];
            const sec = parts[1];
            const par = parts[2];
            // Reset dependent filters
            // filterState.parcel_status = [];
            // filterState.assigned = [];

            // const multiSelectParcelStatus = root_element.querySelector('#multiSelectParcelStatus');
            // const multiSelectAssigned = root_element.querySelector('#multiSelectAssigned');
            // const statusContainer = root_element.querySelector("#multiselect-parcel-status-container");
            // const assignedContainer = root_element.querySelector("#multiselect-assigned-container");

            // if (multiSelectParcelStatus) multiSelectParcelStatus.value = "";
            // if (multiSelectAssigned) multiSelectAssigned.value = "";
            // if (statusContainer) statusContainer.innerHTML = "";
            // if (assignedContainer) assignedContainer.innerHTML = "";

            // resetEnterprise();

            if (value && !filterState.parcels.includes(value)) {
                filterState.parcels.push(value);
                renderSelectedItems("#multiselect-parcel-container", filterState.parcels);

                let municipality = mun;
                let section = sec;
                
                if (municipality && section) {
                    if (filterState.parcels.length === 1) {
                        cacheStore.parcels = cacheStore.parcels;
                        let parcel = par;
                        let parcelData = cacheStore.parcels[section][parcel];
                        if (parcelData) {
                            map.flyTo([parcelData.lat, parcelData.lng], 21, { animate: true, duration: 1.5 });
                        } 
                    }
                    else {
                        map.flyTo(map.getCenter(), 17, { animate: true, duration: 1 });
                    }
                }
            }
            this.value = "";
        });
    }
    // function fetchParcels(municipality, section) {
    //     frappe.call({
    //         method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section",
    //         args: { municipality, section },
    //         callback: function (r) {
    //             let parcels = r.message || [];
    //             let options = '<option value="">' + __('Select Parcel') + '</option>';
    //             parcels.forEach(item => {
    //                 options += `<option value="${item}">${item}</option>`;
    //             });

    //             const select = root_element.querySelector('#multiSelectParcel');
    //             if (select) {
    //                 select.innerHTML = options;
    //                 select.addEventListener('change', function () {
    //                     const value = this.value;

    //                     // Reset dependent filters
    //                     filterState.parcel_status = [];
    //                     filterState.assigned = [];

    //                     const multiSelectParcelStatus = root_element.querySelector('#multiSelectParcelStatus');
    //                     const multiSelectAssigned = root_element.querySelector('#multiSelectAssigned');
    //                     const statusContainer = root_element.querySelector("#multiselect-parcel-status-container");
    //                     const assignedContainer = root_element.querySelector("#multiselect-assigned-container");

    //                     if (multiSelectParcelStatus) multiSelectParcelStatus.value = "";
    //                     if (multiSelectAssigned) multiSelectAssigned.value = "";
    //                     if (statusContainer) statusContainer.innerHTML = "";
    //                     if (assignedContainer) assignedContainer.innerHTML = "";

    //                     resetEnterprise();

    //                     if (value && !filterState.parcels.includes(value)) {
    //                         filterState.parcels.push(value);
    //                         renderSelectedItems("#multiselect-parcel-container", filterState.parcels);

    //                         let municipality = filterState.municipalities[filterState.municipalities.length - 1];
    //                         let section = filterState.sections[filterState.sections.length - 1];

    //                         if (municipality && section) {
    //                             if (filterState.parcels.length === 1) {
    //                                 cacheStore.parcels = cacheStore.parcels;
    //                                 let parcel = value;
    //                                 let parcelData = cacheStore.parcels[section][parcel];
    //                                 if (parcelData) {
    //                                     map.flyTo([parcelData.lat, parcelData.lng], 21, { animate: true, duration: 1.5 });
    //                                 } else {
    //                                     map.flyTo(map.getCenter(), 17.5, { animate: true, duration: 1 });
    //                                 }
    //                             }
    //                         }
    //                     }
    //                     this.value = "";
    //                 });
    //             }
    //         }
    //     });
    // }

    // ============================================================================
    // PARCEL STATUS FILTER MANAGEMENT
    // ============================================================================
    const parcelStatusSelect = root_element.querySelector('#multiSelectParcelStatus');
    if (parcelStatusSelect) {
        parcelStatusSelect.addEventListener('change', function () {
            const value = this.value;
            if (value && !filterState.parcel_status.includes(value)) {
                filterState.parcel_status.push(value);
                renderSelectedItems("#multiselect-parcel-status-container", filterState.parcel_status);
            }
            this.value = "";
            fetchStatusParcels(filterState.parcel_status);
        });
    }

    // ============================================================================
    // TAX PAYER STATUS FILTER MANAGEMENT
    // ============================================================================
    const taxPayerSelect = root_element.querySelector('#multiSelectTaxpayer');
    if (taxPayerSelect) {
        taxPayerSelect.addEventListener('change', function () {
            const value = this.value;
            if (value && !filterState.tax_payer.includes(value)) {
                filterState.tax_payer.push(value);
                renderSelectedItems("#multiselect-taxpayer-container", filterState.tax_payer);
            }
            this.value = "";
            fetchTaxPayer(filterState.tax_payer);
        });
    }

    // ============================================================================
    // ASSIGNED FILTER MANAGEMENT  
    // ============================================================================
    const assignedSelect = root_element.querySelector('#multiSelectAssigned');
    if (assignedSelect) {
        assignedSelect.addEventListener('change', function () {
            const value = this.value;
            if (value && !filterState.assigned.includes(value)) {
                filterState.assigned.push(value);
                renderSelectedItems("#multiselect-assigned-container", filterState.assigned);
            }
            this.value = "";
            fetchAssignedParcels(filterState.assigned);
        });
    }

    // ============================================================================
    // STATUS OF ENTERPRISE FILTER MANAGEMENT (IMPROVED TO MATCH TAXPAYER)
    // ============================================================================
    const entStatusSelect = root_element.querySelector('#multiSelectEntStatus');
    if (entStatusSelect) {
        entStatusSelect.addEventListener('change', function () {
            const value = this.value;
            if (value && !filterState.status_ent.includes(value)) {
                filterState.status_ent.push(value);
                renderSelectedItems("#multiselect-entstatus-container", filterState.status_ent);
            }
            this.value = "";
            fetchEntStatus(filterState.status_ent);
        });
    }

    // ============================================================================
    // ECONOMIC INACTIVITY FILTER MANAGEMENT FIXED
    // ============================================================================
    const noActivityYes = root_element.querySelector('#noActivityYes');
    const noActivityNo = root_element.querySelector('#noActivityNo');

    
    function fetchEconomicInactivityMarkers() {
        if (!filterState.economic_inactivity.length) {
            // remove all economic markers if nothing is selected
            Object.values(markerGroups.economic).forEach(group => {
                map.removeLayer(group);
            });
            markerGroups.economic = {}; // reset
            return;
        }
        fetchEconomicParcels(filterState.economic_inactivity);
    }

    // Update economic inactivity state and fetch markers
    function updateEconomicInactivity() {
        let selected = [];
        if (noActivityYes && noActivityYes.checked) selected.push('yes');
        if (noActivityNo && noActivityNo.checked) selected.push('no');

        filterState.economic_inactivity = selected;
        fetchEconomicInactivityMarkers();
    }

    // Assign event listeners if elements exist
    if (noActivityYes) noActivityYes.addEventListener('change', updateEconomicInactivity);
    if (noActivityNo) noActivityNo.addEventListener('change', updateEconomicInactivity);

    // ============================================================================
    // ACTIVITY FILTER MANAGEMENT
    // ============================================================================
    const enterpriseIdentification = root_element.querySelector('#enterpriseIdentification');
    const enterpriseControl = root_element.querySelector('#enterpriseControl');

    // Single, corrected function for fetching enterprise and identification markers  
    function fetchEnterpriseMarkers() {
        if (!filterState.activity.length) {
            // remove all enterprise and identification markers if nothing is selected
            Object.values(markerGroups.activity).forEach(group => {
                map.removeLayer(group);
            });
            markerGroups.activity = {}; // reset
            return;
        }
        fetchActivityParcels(filterState.activity);
    }

    // Update enterprise and identification state and fetch markers
    function updateEnterpriseActivity() {
        let selected = [];
        if (enterpriseControl && enterpriseControl.checked) selected.push('Enterprise');
        if (enterpriseIdentification && enterpriseIdentification.checked) selected.push('Enterprise Identification');

        filterState.activity = selected;
        fetchEnterpriseMarkers();
    }

    // Assign event listeners if elements exist
    if (enterpriseIdentification) enterpriseIdentification.addEventListener('change', updateEnterpriseActivity);
    if (enterpriseControl) enterpriseControl.addEventListener('change', updateEnterpriseActivity);

    // ============================================================================
    // UTILITY HELPER FUNCTIONS
    // ============================================================================
    function renderSelectedItems(containerSelector, items) {
        const container = root_element.querySelector(containerSelector);
        if (!container) return; // Safety check

        container.innerHTML = "";
        items.forEach(item => {
            container.innerHTML += `
                <span class="selected-item badge m-1 custom-multiselect-color">
                    ${item} <a href="#" data-value="${item}" class="remove-item">×</a>
                </span>`;
        });

        // Add event listeners to remove buttons
        container.querySelectorAll('.remove-item').forEach(el => {
            el.addEventListener('click', function (e) {
                e.preventDefault();
                const value = this.dataset.value;
                let key;

                if (containerSelector.includes('region')) {
                    key = "region";
                    filterState.region = null;
                    resetMunicipality();
                    $("#filterRegion").val("");
                    $(".selected-item").remove();
                } else if (containerSelector.includes('municipality')) {
                    key = "municipalities";
                    resetSection();
                    filterState.municipalities = filterState.municipalities.filter(i => i !== value);
                    map.flyTo(map.getCenter(), 13, { animate: true, duration: 1 });
                } else if (containerSelector.includes('section')) {
                    key = "sections";
                    resetParcel();
                    filterState.sections = filterState.sections.filter(i => i !== value);
                    map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
                } else if (containerSelector.includes('parcel') && !containerSelector.includes('status')) {
                    key = "parcels";
                    filterState.parcels = filterState.parcels.filter(i => i !== value);
                    map.flyTo(map.getCenter(), 17, { animate: true, duration: 1 });
                } else if (containerSelector.includes('assigned')) {
                    key = "assigned";
                    filterState.assigned = filterState.assigned.filter(i => i !== value);
                    if (markerGroups.assigned[value]) {
                        map.removeLayer(markerGroups.assigned[value]);
                        delete markerGroups.assigned[value];
                    }
                } else if (containerSelector.includes('parcel-status')) {
                    key = "parcel_status";
                    filterState.parcel_status = filterState.parcel_status.filter(i => i !== value);
                    fetchStatusParcels(filterState.parcel_status)
                } else if (containerSelector.includes('activity')) {
                    key = "activity";
                    filterState.activity = filterState.activity.filter(i => i !== value);
                    if (markerGroups.activity[value]) {
                        map.removeLayer(markerGroups.activity[value]);
                        delete markerGroups.activity[value];
                    }
                } else if (containerSelector.includes('entstatus')) {
                    key = "status_ent";
                    filterState.status_ent = filterState.status_ent.filter(i => i !== value);
                    if (markerGroups.status_ent[value]) {
                        map.removeLayer(markerGroups.status_ent[value]);
                        delete markerGroups.status_ent[value];
                    }
                } else if (containerSelector.includes('economic')) {
                    key = "economic_inactivity"; // Fixed: Use correct key
                    if (value === 'yes' || value === 'no') {
                        filterState.economic_inactivity = filterState.economic_inactivity.filter(i => i !== value);
                        if (markerGroups.economic[value]) {
                            map.removeLayer(markerGroups.economic[value]);
                            delete markerGroups.economic[value];
                        }

                        // Uncheck checkbox if this value was checked
                        if (value === 'yes' && noActivityYes) noActivityYes.checked = false;
                        if (value === 'no' && noActivityNo) noActivityNo.checked = false;
                    }
                } else if (containerSelector.includes('taxpayer')) {
                    key = "tax_payer";
                    filterState.tax_payer = filterState.tax_payer.filter(i => i !== value);
                    // Add marker removal logic if needed
                    if (markerGroups.tax_payer[value]) {
                        map.removeLayer(markerGroups.tax_payer[value]);
                        delete markerGroups.tax_payer[value];
                    }
                }

                renderSelectedItems(containerSelector, filterState[key] || []);
            });
        });
    }

    function showSectionLoader() {
        const loader = root_element.querySelector('.section-loader');
        if (loader) loader.classList.remove('hidden');
    }

    function hideSectionLoader() {
        const loader = root_element.querySelector('.section-loader');
        if (loader) loader.classList.add('hidden');
    }

    function setMonthStartEndDates() {
        let today = new Date();
        let start = new Date(today.getFullYear(), today.getMonth(), 1);
        let end = new Date(today.getFullYear(), today.getMonth() + 1, 0);
        let fmt = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
        
        filterState.start_date = fmt(start);
        filterState.end_date = fmt(end);

        const startDate = root_element.querySelector('#start-date');
        const endDate = root_element.querySelector('#end-date');

        if (startDate) startDate.value = filterState.start_date;
        if (endDate) endDate.value = filterState.end_date;

        if (startDate && endDate && !startDate.dataset.listenerAdded) {
            startDate.addEventListener('change', updateFilterDates);
            endDate.addEventListener('change', updateFilterDates);
            startDate.dataset.listenerAdded = "true";
        }
    }

    function updateFilterDates() {
        const startDate = root_element.querySelector('#start-date').value;
        const endDate = root_element.querySelector('#end-date').value;
    
        filterState.start_date = startDate;
        filterState.end_date = endDate;
    
        console.log("Updated filterState:", filterState);
    
        // Optional: auto-refresh data when dates change
        // $("#applyFilter").click();
    }

    // ============================================================================
    // FILTER RESET AND APPLY ACTIONS
    // ============================================================================
    $("#resetFilter").click(function () {
        filterState.region = null;
        resetMunicipality();
        $("#filterRegion").val("");
        $(".selected-item").remove();
        setMonthStartEndDates();
        setCardValues(0);
        map.flyTo([5.3063, -3.8026], 10, { animate: true, duration: 1.5 });
        disableBtn()
    });

    $("#applyFilter").click(function () {
        // if (!filterState.region){
        //     frappe.msgprint(__('Please select an Filter to apply.'))
        //     return
        // }
        console.log("Applied Filter:", filterState);
        setCardValues(1);
    });

    function setCardValues(value){
        showSectionLoader();
        let argsToSend = (value > 0) ? filterState : { default: true };

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_filtered_data",
            args: argsToSend,
            callback: function (r) {
                if (r.message) {
                    const data = r.message;
                    
                    // Dynamically update values
                    $(".total-parcel").text(data.total_parcels || 0);
                    $(".parcel-visited").text(data.visited_parcels || 0);
                    $(".enterprise-survey").text(data.ent_listed || 0);
                    $(".enterprise-control").text(data.ent_inspeted || 0);
                    $(".enterprise-identification").text(data.ent_idn || 0);
                } else {
                    // Optional: reset values if no data
                    $(".total-parcel").text(0);
                    $(".parcel-visited").text(0);
                }
                hideSectionLoader();
            },
            error: function () {
                hideSectionLoader();
            }
        });
    }
    function disableBtn(){
        const applyBtn = document.getElementById('applyFilter');
        const resetBtn = document.getElementById('resetFilter');
        applyBtn.disabled = true;
        resetBtn.disabled = true;
    }
    function enableBtn(){
        const applyBtn = document.getElementById('applyFilter');
        const resetBtn = document.getElementById('resetFilter');
        applyBtn.disabled = false;
        resetBtn.disabled = false;
    }

    // ============================================================================
    // INITIALIZATION
    // ============================================================================

    function init() {
        fetchRegion();
        setCardValues(0);
        setMonthStartEndDates();
        loadCadastralLayers();
        disableBtn()
    }

    init();
};
