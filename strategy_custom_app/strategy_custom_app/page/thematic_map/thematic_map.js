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
        economic_inactivity: [],
        tax_payer:[],
        start_date: null,
        end_date: null
    };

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
    // MARKER MANAGEMENT SYSTEM (Grouped by filter type and value)
    // // ============================================================================
    // const markerColors = {
    //     assigned: { yes: "red", no: "orange" },
    //     status: { "à visiter": "yellow", 'visitée(s)': "green" },
    //     economic: { 'yes': "blue", 'no': "pink" },
    //     activity: { yes: "violet", no: "brown" }
    // };

    // // This will hold marker groups for all filter types and values
    // const markerGroups = {
    //     assigned: {},
    //     status: {},
    //     economic: {},
    //     activity: {}
    // };

    // const markerOffsets = {
    //     assigned:  { lat:  0.00004, lng:  0         }, // Up
    //     status:    { lat:  0,        lng: -0.00004  }, // Left
    //     economic:  { lat:  0,        lng:  0.00004  }, // Right
    //     activity:  { lat: -0.00004,  lng:  0        }, // Down
    // };
    

    // // Helper to compute marker size based on zoom
    // function getMarkerSize(zoom) {
    //     if (zoom < 14) return 0;
    //     if (zoom >= 14 && zoom <= 16) return 1;
    //     if (zoom >= 17 && zoom <= 19) return 3;
    //     if (zoom >= 21) return 10;
    //     return 6;
    // }

    // // Helper to update marker visibility/size on zoom
    // function updateMarkerVisibility() {
    //     const zoom = map.getZoom();
    //     Object.values(markerGroups).forEach(groupByValue => {
    //         Object.values(groupByValue).forEach(layerGroup => {
    //             layerGroup.eachLayer(marker => {
    //                 const newSize = getMarkerSize(zoom);
    //                 if (newSize === 0) {
    //                     marker.setStyle({ opacity: 0, fillOpacity: 0 });
    //                 } else {
    //                     marker.setStyle({
    //                         radius: newSize,
    //                         opacity: 1,
    //                         fillOpacity: 0.8
    //                     });
    //                 }
    //             });
    //         });
    //     });
    // }
    // map.on("zoomend", updateMarkerVisibility);

    // // Main function to render markers for a filter type
    // function renderMarkersForType(type, values, parcels) {
    //     // Remove groups that are not in values
    //     Object.keys(markerGroups[type]).forEach(val => {
    //         if (!values.includes(val)) {
    //             map.removeLayer(markerGroups[type][val]);
    //             delete markerGroups[type][val];
    //         }
    //     });
    
    //     // For each selected value, create/recreate marker group
    //     values.forEach(val => {
    //         if (markerGroups[type][val]) {
    //             map.removeLayer(markerGroups[type][val]);
    //         }
    //         const group = L.layerGroup();
    //         parcels
    //             .filter(parcel => {
    //                 let prop = parcel[type];
    //                 return prop && (prop.toLowerCase() === val.toLowerCase());
    //             })
    //             .forEach(parcel => {
    //                 const lat = parseFloat(parcel.latitude || parcel.lat);
    //                 const lng = parseFloat(parcel.longitude || parcel.lng);
    //                 if (isNaN(lat) || isNaN(lng)) return;
    //                 const color = markerColors[type]?.[(val.toLowerCase())] || "black";
    //                 const offset = markerOffsets[type] || {lat:0, lng:0};
    //                 const marker = L.circleMarker([
    //                     lat + offset.lat,
    //                     lng + offset.lng
    //                 ], {
    //                     radius: getMarkerSize(map.getZoom()),
    //                     color: color,
    //                     fillColor: color,
    //                     fillOpacity: 0.8
    //                 }).bindPopup(`
    //                     <b>Parcel:</b> ${parcel.name || ""}<br>
    //                     <b>Type:</b> ${type}<br>
    //                     <b>Value:</b> ${val}
    //                 `);
    //                 group.addLayer(marker);
    //             });
    //         markerGroups[type][val] = group;
    //         group.addTo(map);
    //     });
    //     updateMarkerVisibility();
    // }
    // ============================================================================
    // BACKEND DATA FETCHING FUNCTIONS
    // ============================================================================
    // Each fetch method below is adapted to use the correct renderMarkersForType logic

    // function fetchAssignedParcels(selectedValues) {
    //     if (!selectedValues.length) return;
    //     frappe.call({
    //         method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_assigned_parcels",
    //         args: {
    //             assigned: selectedValues,
    //             sections: filterState.sections
    //         },
    //         callback: function (res) {
    //             if (res.message) {
    //                 renderMarkersForType("assigned", selectedValues, res.message);
    //             }
    //         }
    //     });
    // }

    // function fetchStatusParcels(selectedValues) {
    //     if (!selectedValues.length) return;
    //     frappe.call({
    //         method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_status_parcels",
    //         args: {
    //             status: selectedValues,
    //             sections: filterState.sections
    //         },
    //         callback: function (res) {
    //             if (res.message) {
    //                 renderMarkersForType("status", selectedValues, res.message);
    //             }
    //         }
    //     });
    // }

    // function fetchEconomicParcels(selectedValues) {
    //     if (!selectedValues.length) return;
    //     frappe.call({
    //         method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_economic_parcels",
    //         args: {
    //             economic: selectedValues,
    //             sections: filterState.sections
    //         },
    //         callback: function (res) {
    //             if (res.message) {
    //                 renderMarkersForType("economic", selectedValues, res.message);
    //             }
    //         }
    //     });
    // }

    // function fetchActivityParcels(selectedValues) {
    //     if (!selectedValues.length) return;
    //     frappe.call({
    //         method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_activity_parcels",
    //         args: { activity: selectedValues },
    //         callback: function (res) {
    //             if (res.message) {
    //                 renderMarkersForType("activity", selectedValues, res.message);
    //             }
    //         }
    //     });
    // }

    // ============================================================================
    // FILTER RESET FUNCTIONS
    // ============================================================================

    // function clearAllMarkerGroups() {
    //     Object.values(markerGroups).forEach(groupByValue => {
    //         Object.values(groupByValue).forEach(layerGroup => {
    //             map.removeLayer(layerGroup);
    //         });
    //     });
    //     // Empty all markerGroups
    //     Object.keys(markerGroups).forEach(type => markerGroups[type] = {});
    // }

    function resetMunicipality() {
        filterState.municipalities = [];
        filterState.sections = [];
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        root_element.querySelector('#multiSelectMunicipality').innerHTML = '<option value="">' + __('Select Municipality') + '</option>';
        root_element.querySelector('#multiSelectSection').innerHTML = '<option value="">' + __('Select Section') + '</option>';
        root_element.querySelector('#multiSelectParcel').innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
        root_element.querySelector("#multiselect-municipality-container").innerHTML = "";
        root_element.querySelector("#multiselect-section-container").innerHTML = "";
        root_element.querySelector("#multiselect-parcel-container").innerHTML = "";
        root_element.querySelector('#multiSelectParcelStatus').value = "";
        root_element.querySelector('#multiSelectAssigned').value = "";
        root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
        root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
        resetEconomicInactivity();
        // clearAllMarkerGroups();
    }

    function resetSection() {
        filterState.sections = [];
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        root_element.querySelector('#multiSelectSection').innerHTML = '<option value="">' + __('Select Section') + '</option>';
        root_element.querySelector('#multiSelectParcel').innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
        root_element.querySelector("#multiselect-section-container").innerHTML = "";
        root_element.querySelector("#multiselect-parcel-container").innerHTML = "";
        root_element.querySelector('#multiSelectParcelStatus').value = "";
        root_element.querySelector('#multiSelectAssigned').value = "";
        root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
        root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
        resetEconomicInactivity();
        // clearAllMarkerGroups();
    }

    function resetParcel() {
        filterState.parcels = [];
        filterState.parcel_status = [];
        filterState.assigned = [];
        root_element.querySelector('#multiSelectParcel').innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
        root_element.querySelector("#multiselect-parcel-container").innerHTML = "";
        root_element.querySelector('#multiSelectParcelStatus').value = "";
        root_element.querySelector('#multiSelectAssigned').value = "";
        root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
        root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
        resetEconomicInactivity();
        // clearAllMarkerGroups();
    }

    function resetEconomicInactivity() {
        const noActivityYes = root_element.querySelector('#noActivityYes');
        const noActivityNo = root_element.querySelector('#noActivityNo');
        if (noActivityYes) noActivityYes.checked = false;
        if (noActivityNo) noActivityNo.checked = false;
        filterState.economic_inactivity = null;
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
                root_element.querySelector('#filterRegion').innerHTML = options;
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
        });
    }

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
        });
    }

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
                select.innerHTML = options;

                select.addEventListener('change', function () {
                    const value = this.value;
                    filterState.parcel_status = [];
                    filterState.assigned = [];
                    root_element.querySelector('#multiSelectParcelStatus').value = "";
                    root_element.querySelector('#multiSelectAssigned').value = "";
                    root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
                    root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
                    resetEconomicInactivity();

                    if (value && !filterState.parcels.includes(value)) {
                        filterState.parcels.push(value);
                        renderSelectedItems("#multiselect-parcel-container", filterState.parcels);

                        let municipality = filterState.municipalities[filterState.municipalities.length - 1];
                        let section = filterState.sections[filterState.sections.length - 1];

                        // if (municipality && section) {
                        //     if (filterState.parcels.length === 1 && cacheStore.parcels) {
                        //         let parcel = value;
                        //         let parcelData = cacheStore.parcels[section][parcel];
                        //         if (parcelData) {
                        //             map.flyTo([parcelData.lat, parcelData.lng], 21, { animate: true, duration: 1.5 });
                        //         }
                        //     } else {
                        //         map.flyTo(map.getCenter(), 17.5, { animate: true, duration: 1 });
                        //     }
                        // }
                    }
                    this.value = "";
                });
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
            fetchStatusParcels(filterState.tax_payer);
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
    // ECONOMIC INACTIVITY FILTER MANAGEMENT
    // ============================================================================

    const noActivityYes = root_element.querySelector('#noActivityYes');
    const noActivityNo = root_element.querySelector('#noActivityNo');

    function fetchEconomicInactivityMarkers() {
        let selected = [];
        if (filterState.economic_inactivity === 'yes') selected = ['yes'];
        else if (filterState.economic_inactivity === 'no') selected = ['no'];
        fetchEconomicParcels(filterState.economic_inactivity);
    }

    if (noActivityYes && noActivityNo) {
        function updateEconomicInactivity() {
            if (noActivityYes.checked) {
                filterState.economic_inactivity = 'yes';
            } else if (noActivityNo.checked) {
                filterState.economic_inactivity = 'no';
            } else {
                filterState.economic_inactivity = null;
            }
            // fetchEconomicInactivityMarkers();
        }
        noActivityYes.addEventListener('change', updateEconomicInactivity);
        noActivityNo.addEventListener('change', updateEconomicInactivity);
    }

    // ============================================================================
    // ACTIVITY FILTER MANAGEMENT (if any)
    // ============================================================================

    // If you have a select for activity, handle it similarly:
    const activitySelect = root_element.querySelector('#multiSelectActivity');
    if (activitySelect) {
        activitySelect.addEventListener('change', function () {
            const value = this.value;
            if (!filterState.activity) filterState.activity = [];
            if (value && !filterState.activity.includes(value)) {
                filterState.activity.push(value);
                renderSelectedItems("#multiselect-activity-container", filterState.activity);
            }
            this.value = "";
            fetchActivityParcels(filterState.activity);
        });
    }

    // ============================================================================
    // UTILITY HELPER FUNCTIONS
    // ============================================================================

    function renderSelectedItems(containerSelector, items) {
        const container = root_element.querySelector(containerSelector);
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
                    // Remove the marker group for this value
                    // if (markerGroups.assigned[value]) {
                    //     map.removeLayer(markerGroups.assigned[value]);
                    //     delete markerGroups.assigned[value];
                    // }
                }
                else if (containerSelector.includes("parcel-status")) {
                    key = "parcel_status";
                    filterState.parcel_status = filterState.parcel_status.filter(i => i !== value);
                    // if (markerGroups.status[value]) {
                    //     map.removeLayer(markerGroups.status[value]);
                    //     delete markerGroups.status[value];
                    // }
                }
                else if (containerSelector.includes("activity")) {
                    key = "activity";
                    filterState.activity = filterState.activity.filter(i => i !== value);
                    // if (markerGroups.activity[value]) {
                    //     map.removeLayer(markerGroups.activity[value]);
                    //     delete markerGroups.activity[value];
                    // }
                }
                else if (containerSelector.includes("economic")) {
                    key = "economic";
                    if (value === 'yes' || value === 'no') {
                        filterState.economic_inactivity = null;
                        // if (markerGroups.economic[value]) {
                        //     map.removeLayer(markerGroups.economic[value]);
                        //     delete markerGroups.economic[value];
                        // }
                        // Uncheck radio if this value was checked
                        if (value === 'yes') noActivityYes.checked = false;
                        if (value === 'no') noActivityNo.checked = false;
                    }
                }

                renderSelectedItems(containerSelector, filterState[key] || []);
            });
        });
    }

    function showSectionLoader() {
        root_element.querySelector('.section-loader').classList.remove('hidden');
    }
    function hideSectionLoader() {
        root_element.querySelector('.section-loader').classList.add('hidden');
    }
    function setMonthStartEndDates() {
        let today = new Date();
        let start = new Date(today.getFullYear(), today.getMonth(), 1);
        let end = new Date(today.getFullYear(), today.getMonth() + 1, 0);
        let fmt = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
        filterState.start_date = fmt(start);
        filterState.end_date = fmt(end);
        root_element.querySelector('#start-date').value = filterState.start_date;
        root_element.querySelector('#end-date').value = filterState.end_date;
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
        // showSectionLoader();
        // frappe.call({
        //     method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_filtered_data",
        //     args: filterState,
        //     callback: function (r) {
        //         const resultsCounter = root_element.querySelector('#results-counter');
        //         resultsCounter.innerText = `${r.message.total} ${__('Results')}`;
        //         hideSectionLoader();
        //     },
        //     error: function () {
        //         hideSectionLoader();
        //     }
        // });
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