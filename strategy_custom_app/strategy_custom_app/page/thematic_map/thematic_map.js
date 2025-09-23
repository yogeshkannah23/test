frappe.pages['thematic-map'].on_page_load = function (wrapper) {
    
    // ============================================================================
    // PAGE INITIALIZATION
    // ============================================================================
    
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Thematic Map',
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
        activity:[],
        economic_inactivity: [], 
        status_ent:[],
        tax_payer: [],
        start_date: null,
        end_date: null
    };
    const legend = {
        assigned: { 
            Yes: __("Assigned"), 
            No: __("Not Assigned") 
        },         
        status: { 
            "à visiter": __("To Visit"), 
            "visitée(s)": __("Visited") 
        }, 
        economic: { 
            yes: __("Economic Inactivity - Yes"), 
            no: __("Economic Inactivity - No") 
        },        
        activity: { 
            'enterprise identification': __("Enterprise Identification"), 
            'enterprise': __("Enterprise") 
        },     
        status_ent: {},
        tax_payer: {
            'personne physique': '#2E8B57',
            'personne morale': "#3C1414"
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
    
    let map = L.map('cadastral-map').setView([5.3063, -3.8026], 10);
    setTimeout(() => map.invalidateSize(), 200);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    function tilelayer(geoserver_url, workspace, layer_name) {
        return L.tileLayer.wms(`${geoserver_url}/geoserver/${workspace}/wms`, {
            maxZoom: 35,
            layers: layer_name,
            format: 'image/png',
            transparent: true,
            version: '1.1.0',
            attribution: 'GeoServer WMS'
        });
    }

    function loadCadastralLayers() {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_cadastral_parcel_layer_map_name_and_url",
            callback: function (r) {
                if (r.message) {
                    let { url: geoserver_url, layers } = r.message;
                    layers.forEach(layer => {
                        const namespace = layer.split(':')[0];
                        tilelayer(geoserver_url, namespace, layer).addTo(map);
                    });
                }
            }
        });
    }

    // ============================================================================
    // MARKER MANAGEMENT SYSTEM
    // ============================================================================
    const markerColors = {
        assigned: { yes: "#d41919", no: "#008B8B" },         
        status: { "à visiter": "#f3be20", "visitée(s)": "Green" }, 
        economic: { yes: "Blue", no: "#8B008B" },        
        activity: { 'enterprise identification': "#3C1414", 'enterprise': "#34495E" },     
        status_ent:{},
        tax_payer:{'personne physique':'#2E8B57','personne morale':"#3C1414"}
    };
    
    const markerGroups = {
        assigned: {},
        status: {},
        economic: {},
        activity: {},
        status_ent:{},
        tax_payer:{}
    };

    const markerOffsets = {
        assigned: { lat: 0.00004, lng: 0 },        // Up
        status: { lat: 0, lng: -0.00004 },         // Left
        economic: { lat: 0, lng: 0.00004 },        // Right
        activity: { lat: -0.00004, lng: 0 },        // Down
        status_ent: { lat:  0.00004, lng: -0.00004 }, // Up-Left (diagonal)
        tax_payer:  { lat:  0.00004, lng:  0.00004 }  // Up-Right (diagonal)
    };

    // Helper to compute marker size based on zoom
    function getMarkerSize(zoom) {
        if (zoom < 14) return 0;
        if (zoom >= 14 && zoom <= 16) return 2;
        if (zoom >= 17 && zoom <= 19) return 5;
        if (zoom >= 21) return 12;
        return 7;
    }

    // Helper to update marker visibility/size on zoom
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

    // Main function to render markers for a filter type
    function renderMarkersForType(type, values, parcels) {
        // Remove groups that are not in values
        Object.keys(markerGroups[type]).forEach(val => {
            if (!values.includes(val)) {
                map.removeLayer(markerGroups[type][val]);
                delete markerGroups[type][val];
            }
        });

        // For each selected value, create/recreate marker group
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
                    let marker
                    if (type == 'status') {
                        // Built-in square marker
                        marker = L.shapeMarker([
                            lat + offset.lat,
                            lng + offset.lng
                        ], {
                            shape: "square",
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2, 
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    }
                    else if (type == 'activity') {

                        marker = L.shapeMarker([
                            lat + offset.lat,
                            lng + offset.lng
                        ], {
                            shape: "triangle",
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2, 
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    }
                    else if (type == 'economic') {

                        marker = L.shapeMarker([
                            lat + offset.lat,
                            lng + offset.lng
                        ], {
                            shape: "diamond",
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2, 
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    }
                    else {
                        // Default circle marker
                        marker = L.circleMarker([
                            lat + offset.lat,
                            lng + offset.lng
                        ], {
                            radius: getMarkerSize(map.getZoom()),
                            color: color,
                            weight: 2, 
                            fillColor: color,
                            fillOpacity: 0.9
                        });
                    }
                    
                    const legendLabel = legend[type] && legend[type][val] 
                    ? legend[type][val] 
                    : val; // fallback if not found
                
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
            frappe.msgprint(_("Select Municipality and Section"));
            return;
        };
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_assigned_parcels",
            args: {
                assigned: selectedValues,
                sections: filterState.sections,
                municipality:filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("assigned", selectedValues, res.message);
                }
            }
        });
    }

    function fetchStatusParcels(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections) || (!filterState.municipalities)) {
            frappe.msgprint(_("Select Municipality and Section"));
            return;
        };
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_status_parcels",
            args: {
                status: selectedValues,
                sections: filterState.sections,
                municipality:filterState.municipalities
            },
            callback: function (res) {
                if (res.message) {
                    renderMarkersForType("status", selectedValues, res.message);
                }
            }
        });
    }

    function fetchEconomicParcels(selectedValues) {
        if (!selectedValues.length) return;
        if ((!filterState.sections) || (!filterState.municipalities)) {
            frappe.message(_("Select Municipality and Section"));
            return;
        };
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_economic_parcels",
            args: {
                economic: selectedValues,
                sections: filterState.sections,
                municipality:filterState.municipalities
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
        if ((!filterState.sections) || (!filterState.municipalities)) {
            frappe.message(_("Select Municipality and Section"));
            return;
        };
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_activity_parcels",
            args: { activity: selectedValues,
                sections: filterState.sections,
                municipality:filterState.municipalities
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
        if ((!filterState.sections) || (!filterState.municipalities)) {
            frappe.message(_("Select Municipality and Section"));
            if ((!filterState.sections) || (!filterState.municipalities)) {
                frappe.message(_("Select Municipality and Section"));
                return;
            };
        }
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_tax_payer",
            args: {
                tax_payer: selectedValues,
                sections: filterState.sections,
                municipality:filterState.municipalities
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
        // Empty all markerGroups
        Object.keys(markerGroups).forEach(type => markerGroups[type] = {});
    }

    function resetEconomicInactivity() {
        const noActivityYes = root_element.querySelector('#noActivityYes');
        const noActivityNo = root_element.querySelector('#noActivityNo');
        if (noActivityYes) noActivityYes.checked = false;
        if (noActivityNo) noActivityNo.checked = false;
        filterState.economic_inactivity = []; // Fixed: Always reset to array
    }

    function resetParcel() {
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        
        const multiSelectParcel = root_element.querySelector('#multiSelectParcel');
        const multiSelectParcelStatus = root_element.querySelector('#multiSelectParcelStatus');
        const multiSelectAssigned = root_element.querySelector('#multiSelectAssigned');
        
        if (multiSelectParcel) multiSelectParcel.innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
        if (multiSelectParcelStatus) multiSelectParcelStatus.value = "";
        if (multiSelectAssigned) multiSelectAssigned.value = "";
        
        const parcelContainer = root_element.querySelector("#multiselect-parcel-container");
        const statusContainer = root_element.querySelector('#multiselect-parcel-status-container');
        const assignedContainer = root_element.querySelector('#multiselect-assigned-container');
        
        if (parcelContainer) parcelContainer.innerHTML = "";
        if (statusContainer) statusContainer.innerHTML = "";
        if (assignedContainer) assignedContainer.innerHTML = "";
        
        resetEconomicInactivity();
        clearAllMarkerGroups();
    }

    function resetSection() {
        filterState.sections = [];
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        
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
            filterRegionElement.addEventListener("change", function () {
                filterState.region = this.value || null;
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
                        resetSection();

                        if (value && !filterState.municipalities.includes(value)) {
                            filterState.municipalities.push(value);
                            renderSelectedItems("#multiselect-municipality-container", filterState.municipalities);
                            fetchSections(value);
                            
                            if (filterState.municipalities.length === 1) {
                                let municipalityData = cacheStore.municipality;
                                if (municipalityData && municipalityData.bbox) {
                                    let [minX, minY, maxX, maxY] = municipalityData.bbox;
                                    map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 16 });
                                }
                            } else {
                                map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
                            }
                        }
                        this.value = "";
                    });
                }
            }
        });
    }
    // // Refresh parcels when refresh button clicked
    // document.getElementById('refreshSectionButton').addEventListener('click', function() {
    //     const button = this;
    //     button.classList.add('rotate'); // Start animation
    //     let municipality = filterState.municipalities[filterState.municipalities.length - 1];
    //     if (municipality) {
    //         resetSection();
    //         fetchSections(municipality, function() {
    //             button.classList.remove('rotate'); // Stop animation after fetch
    //         });
    //     }
    //     else {
    //         button.classList.remove('rotate');
    //         frappe.msgprint(__("Please select Municipality and Section first"));
    //     }
    // });


    // ============================================================================
    // SECTION FILTER MANAGEMENT
    // ============================================================================

    function fetchSections(municipality) {       
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
            args: { municipality },
            callback: function (r) {
                let sections = r.message || [];
                let options = '<option value="">' + __('Select Section') + '</option>';
                sections.forEach(item => {
                    options += `<option value="${item}">${item}</option>`;
                });

                const select = root_element.querySelector('#multiSelectSection');
                if (select) {
                    select.innerHTML = options;

                    select.addEventListener('change', function () {
                        const value = this.value;
                        resetParcel();

                        if (value && !filterState.sections.includes(value)) {
                            filterState.sections.push(value);
                            renderSelectedItems("#multiselect-section-container", filterState.sections);

                            let municipality = filterState.municipalities[filterState.municipalities.length - 1];
                            if (municipality) {
                                fetchParcels(municipality, value);
                                
                                if (filterState.sections.length === 1 && cacheStore.sections) {
                                    let sec = value;
                                    let sectionData = cacheStore.sections[sec];
                                    if (sectionData && sectionData.bbox) {
                                        let [minX, minY, maxX, maxY] = sectionData.bbox;
                                        map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 17.5 });
                                    }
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

    function fetchParcels(municipality, section) {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section",
            args: { municipality, section },
            callback: function (r) {
                let parcels = r.message || [];
                let options = '<option value="">' + __('Select Parcel') + '</option>';
                parcels.forEach(item => {
                    options += `<option value="${item}">${item}</option>`;
                });

                const select = root_element.querySelector('#multiSelectParcel');
                if (select) {
                    select.innerHTML = options;

                    select.addEventListener('change', function () {
                        const value = this.value;
                        filterState.parcel_status = [];
                        filterState.assigned = [];
                        
                        const multiSelectParcelStatus = root_element.querySelector('#multiSelectParcelStatus');
                        const multiSelectAssigned = root_element.querySelector('#multiSelectAssigned');
                        const statusContainer = root_element.querySelector('#multiselect-parcel-status-container');
                        const assignedContainer = root_element.querySelector('#multiselect-assigned-container');
                        
                        if (multiSelectParcelStatus) multiSelectParcelStatus.value = "";
                        if (multiSelectAssigned) multiSelectAssigned.value = "";
                        if (statusContainer) statusContainer.innerHTML = "";
                        if (assignedContainer) assignedContainer.innerHTML = "";
                        
                        resetEconomicInactivity();

                        if (value && !filterState.parcels.includes(value)) {
                            filterState.parcels.push(value);
                            renderSelectedItems("#multiselect-parcel-container", filterState.parcels);

                            let municipality = filterState.municipalities[filterState.municipalities.length - 1];
                            let section = filterState.sections[filterState.sections.length - 1];

                            if (municipality && section) {
                                if (filterState.parcels.length === 1 && cacheStore.parcels) {
                                    let parcel = value;
                                    let parcelData = cacheStore.parcels[section][parcel];
                                    if (parcelData) {
                                        map.flyTo([parcelData.lat, parcelData.lng], 21, { animate: true, duration: 1.5 });
                                    }
                                } else {
                                    map.flyTo(map.getCenter(), 17.5, { animate: true, duration: 1 });
                                }
                            }
                        }
                        this.value = "";
                    });
                }
            }
        });
    }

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
            // fetchTaxPayer(filterState.tax_payer); // Note: This might need its own fetch function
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
    // ECONOMIC INACTIVITY FILTER MANAGEMENT (FIXED)
    // ============================================================================

    const noActivityYes = root_element.querySelector('#noActivityYes');
    const noActivityNo = root_element.querySelector('#noActivityNo');

    // Single, corrected function for fetching economic inactivity markers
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
        if (noActivityYes && noActivityYes.checked) {
            selected.push('yes');
        }
        if (noActivityNo && noActivityNo.checked) {
            selected.push('no');
        }
        filterState.economic_inactivity = selected;
        fetchEconomicInactivityMarkers();
    }

    // Assign event listeners if elements exist
    if (noActivityYes) {
        noActivityYes.addEventListener('change', updateEconomicInactivity);
    }
    if (noActivityNo) {
        noActivityNo.addEventListener('change', updateEconomicInactivity);
    }

    // ============================================================================
    // ACTIVITY FILTER MANAGEMENT
    // ============================================================================

    const enterpriseIdentification = root_element.querySelector('#enterpriseIdentification');
    const enterpriseControl = root_element.querySelector('#enterpriseControl');

    // Single, corrected function for fetching enetrprise and identification markers
    function fetchenterpriseMarkers() {
        if (!filterState.activity.length) {
            // remove all enetrprise and identification markers if nothing is selected
            Object.values(markerGroups.activity).forEach(group => {
                map.removeLayer(group);
            });
            markerGroups.activity = {}; // reset
            return;
        }
        fetchActivityParcels(filterState.activity);
    }
    // Update enetrprise and identification state and fetch markers
    function updateEnterpriseactivity() {
        let selected = [];
        if (enterpriseControl && enterpriseControl.checked) {
            selected.push('Enterprise');
        }
        if (enterpriseIdentification && enterpriseIdentification.checked) {
            selected.push('Enterprise Identification');
        }
        filterState.activity = selected;
        fetchenterpriseMarkers();
    }

    // Assign event listeners if elements exist
    if (enterpriseIdentification) {
        enterpriseIdentification.addEventListener('change', updateEnterpriseactivity);
    }
    if (enterpriseControl) {
        enterpriseControl.addEventListener('change', updateEnterpriseactivity);
    }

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

        container.querySelectorAll(".remove-item").forEach(el => {
            el.addEventListener("click", function (e) {
                e.preventDefault();
                const value = this.dataset.value;
                let key;

                if (containerSelector.includes("region")) {
                    key = "region";
                    filterState.region = null;
                    resetMunicipality();
                    $('#filterRegion').val('');
                    $('.selected-item').remove();
                }
                else if (containerSelector.includes("municipality")) {
                    key = "municipalities";
                    resetSection();
                    filterState.municipalities = filterState.municipalities.filter(i => i !== value);
                    map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
                }
                else if (containerSelector.includes("section")) {
                    key = "sections";
                    resetParcel();
                    filterState.sections = filterState.sections.filter(i => i !== value);
                    map.flyTo(map.getCenter(), 15, { animate: true, duration: 1 });
                }
                else if (containerSelector.includes("parcel") && !containerSelector.includes("status")) {
                    key = "parcels";
                    filterState.parcels = filterState.parcels.filter(i => i !== value);
                    map.flyTo(map.getCenter(), 17.5, { animate: true, duration: 1 });
                }
                else if (containerSelector.includes("assigned")) {
                    key = "assigned";
                    filterState.assigned = filterState.assigned.filter(i => i !== value);
                    if (markerGroups.assigned[value]) {
                        map.removeLayer(markerGroups.assigned[value]);
                        delete markerGroups.assigned[value];
                    }
                }
                else if (containerSelector.includes("parcel-status")) {
                    key = "parcel_status";
                    filterState.parcel_status = filterState.parcel_status.filter(i => i !== value);
                    if (markerGroups.status[value]) {
                        map.removeLayer(markerGroups.status[value]);
                        delete markerGroups.status[value];
                    }
                }
                else if (containerSelector.includes("activity")) {
                    key = "activity";
                    filterState.activity = filterState.activity.filter(i => i !== value);
                    if (markerGroups.activity[value]) {
                        map.removeLayer(markerGroups.activity[value]);
                        delete markerGroups.activity[value];
                    }
                }
                else if (containerSelector.includes("economic")) {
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
                }
                else if (containerSelector.includes("taxpayer")) {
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
    }

    // ============================================================================
    // FILTER RESET AND APPLY ACTIONS
    // ============================================================================

    $("#resetFilter").click(function () {
        filterState.region = null;
        resetMunicipality();
        $('#filterRegion').val('');
        $('.selected-item').remove();
        setMonthStartEndDates();
        map.flyTo([5.3063, -3.8026], 10, { animate: true, duration: 1.5 });
    });

    $("#applyFilter").click(function () {
        console.log("Applied Filter:", filterState);
        showSectionLoader();
        
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_filtered_data",
            args: filterState,
            callback: function (r) {
                const resultsCounter = root_element.querySelector('#results-counter');
                if (resultsCounter && r.message) {
                    resultsCounter.innerText = `${r.message.total} ${__('Results')}`;
                }
                hideSectionLoader();
            },
            error: function () {
                hideSectionLoader();
            }
        });
    });

    // ============================================================================
    // INITIALIZATION
    // ============================================================================

    function init() {
        fetchRegion();
        setMonthStartEndDates();
        loadCadastralLayers();
    }

    init();
};
