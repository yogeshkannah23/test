frappe.pages['cadastral-parcels-report'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Cadastral Parcels Report'),
        single_column: true
    });
 
 
    $(wrapper).html(frappe.render_template("cadastral_parcels_report", {}));
 
 
    // Initialize the Thematic Map Application
    new ThematicMapApp(wrapper);
 };
 
 
 // ============================================================================
 // MAIN APPLICATION CLASS
 // ============================================================================
 class ThematicMapApp {
    constructor(wrapper) {
        this.wrapper = wrapper;
        this.root_element = $(wrapper).get(0);
 
 
        // State management
        this.filterState = {
            region: null,
            municipalities: [],
            sections: [],
            lots: [],
            ilots: [],
            parcels: [],
            parcel_numbers: [],
            parcel_addresses: [],
            parcel_status: [],
            assigned: [],
            enterprise: false,  // Changed from activity array to boolean
            enterprise_identification: false,  // New separate field
            economic_inactivity: [],
            status_ent: [],  // Now used as filter for enterprise
            tax_payer: [],   // Now used as filter for enterprise
            start_date: null,
            end_date: null
        };


        this.full_section = [];
        this.full_lots = [];
        this.full_ilots = [];
        this.full_parcel_ids = [];
        this.full_parcel_addresses = [];
        this.cacheStore = {
            municipality: null,
            sections: {},
            parcels: {}
        };
 
 
        // Map layers
        this.map = null;
        this.cadastralLayers = [];


        // Store marker data for combined rendering
        this.enterpriseData = [];
        this.enterpriseIdentificationData = [];

        // Track selected marker for popup and highlighting
        this.selectedMarker = null;
        this.selectedMarkerData = null;


        // Initialize the application
        this.init();
    }
 
 
    // ============================================================================
    // INITIALIZATION
    // ============================================================================
    init() {
        this.initMap();
        this.initEventListeners();
        this.fetchRegion();
        this.setMonthStartEndDates();
        this.loadCadastralLayers();
    }


    // ============================================================================
    // MAP SETUP AND CONFIGURATION
    // ============================================================================
    initMap() {
        this.map = L.map('cadastral-map', {
            zoomControl: false,
            maxZoom: 22
        }).setView([5.3063, -3.8026], 10);
 
 
        L.control.zoom({
            position: 'topright'
        }).addTo(this.map);
 
 
        setTimeout(() => this.map.invalidateSize(), 200);
 
 
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; OpenStreetMap contributors'
        }).addTo(this.map);
 
 
        // this.map.on("zoomend", () => this.updateMarkerVisibility());
    }
 
 
    async loadCadastralLayers() {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_thematic_layer_map_name_and_url",
            callback: (r) => {
                if (r.message) {
                    let { url: geoserver_url, layers, style } = r.message;
 
 
                    layers.forEach((layer, index) => {
                        const namespace = layer.split(':')[0];
                        const layerName = layer.split(':')[1];
                        const layerStyle = style[index] || 'polygon';
 
 
                        const tileLayer = this.createTileLayer(geoserver_url, namespace, layerName, layerStyle);
                        tileLayer.addTo(this.map);
                    });
                }
            }
        });
    }
 
 
    createTileLayer(geoserver_url, workspace, layer_name, style) {
        const layer = L.tileLayer.wms(`${geoserver_url}/geoserver/${workspace}/wms`, {
            maxZoom: 35,
            styles: style,
            layers: layer_name,
            format: 'image/png',
            transparent: true,
            version: '1.1.0',
            attribution: 'GeoServer WMS'
        });
 
 
        this.cadastralLayers.push(layer);
        return layer;
    }
 


 
    setMonthStartEndDates() {
        let today = new Date();
        let start = new Date(today.getFullYear(), today.getMonth(), 1);
        let end = new Date(today.getFullYear(), today.getMonth() + 1, 0);
        let fmt = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
 
 
        this.filterState.start_date = fmt(start);
        this.filterState.end_date = fmt(end);
 
 
        const startDate = this.root_element.querySelector('#start-date');
        const endDate = this.root_element.querySelector('#end-date');
 
 
        if (startDate) startDate.value = this.filterState.start_date;
        if (endDate) endDate.value = this.filterState.end_date;
    }


    // ============================================================================
    // EVENT LISTENERS
    // ============================================================================
    initEventListeners() {

        this.initToggleFiltersButton();
        this.initCollapsibleSections();
        this.initCollapsibleSections2();
        this.initCollapsibleSections3();
        this.initRegionFilter();
        this.initMunicipalityFilter();
        this.initSectionFilter();
        this.initLotFilter();
        this.initIlotFilter();
        this.initParcelNumberFilter();
        this.initParcelAddressFilter();
        this.initRefreshButtons();
        this.initApplyResetButtons();
    }

 
    initToggleFiltersButton() {
        const toggleBtn = this.root_element.querySelector("#toggleFiltersBtn");
        const filterBtnPanel = this.root_element.querySelector("#reportFilterPanel");
        if (toggleBtn) {
            toggleBtn.addEventListener("click", () => {
                const section = this.root_element.querySelector(".my-section");
                const icon = this.root_element.querySelector("#toggleIcon");
 
 
                section.classList.toggle("active");
                toggleBtn.classList.toggle("active");
 
 
                if (icon.classList.contains("fa-chevron-right")) {
                    icon.classList.remove("fa-chevron-right");
                    icon.classList.add("fa-chevron-left");
                } else {
                    icon.classList.remove("fa-chevron-left");
                    icon.classList.add("fa-chevron-right");
                }
            });
        }

        if (filterBtnPanel) {
            console.log("asdasdassad")
            filterBtnPanel.addEventListener("click", () => {
                console.log("asdasdassad")
                const section = this.root_element.querySelector(".my-section");
                const icon = this.root_element.querySelector("#toggleIcon");

                section.classList.toggle("active");
                toggleBtn.classList.toggle("active");

                if (icon.classList.contains("fa-chevron-right")) {
                    icon.classList.remove("fa-chevron-right");
                    icon.classList.add("fa-chevron-left");
                } else {
                    icon.classList.remove("fa-chevron-left");
                    icon.classList.add("fa-chevron-right");
                }
            });
        }
    }

    initCollapsibleSections() {
        const header = this.root_element.querySelector("#reportFiltersHeader");
        const content = this.root_element.querySelector("#reportFiltersContent");

        if (header && content) {
            header.addEventListener("click", () => {
                header.classList.toggle("collapsed");
                content.classList.toggle("collapsed");
            });
        }
    }

    initCollapsibleSections2() {
        const header = this.root_element.querySelector("#reportFiltersHeader2");
        const content = this.root_element.querySelector("#reportFiltersContent2");

        if (header && content) {
            header.addEventListener("click", () => {
                header.classList.toggle("collapsed");
                content.classList.toggle("collapsed");
            });
        }
    }

    initCollapsibleSections3() {
        const header = this.root_element.querySelector("#reportFiltersHeader3");
        const content = this.root_element.querySelector("#reportFiltersContent3");

        if (header && content) {
            header.addEventListener("click", () => {
                header.classList.toggle("collapsed");
                content.classList.toggle("collapsed");
            });
        }
    }

    // ============================================================================
    // REGION FILTER MANAGEMENT
    // ============================================================================
    fetchRegion() {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_region",
            callback: (r) => {
                let regions = r.message || [];
                let options = '<option value="">' + __('Select Region') + '</option>';
                regions.forEach(item => {
                    options += `<option value="${item}">${item}</option>`;
                });
 
 
                const filterRegion = this.root_element.querySelector('#filterRegion');
                if (filterRegion) filterRegion.innerHTML = options;
            }
        });
    }

     // ============================================================================
    // MUNICIPALITY FILTER MANAGEMENT
    // ============================================================================
    fetchMunicipality(region) {
        if (!region) return;
 
 
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
            args: { region },
            callback: (r) => {
                let municipalities = r.message || [];
                let options = '<option value="">' + __('Select Municipality') + '</option>';
                municipalities.forEach(item => {
                    options += `<option value="${item}">${item}</option>`;
                });
 
 
                const select = this.root_element.querySelector('#multiSelectMunicipality');
                if (select) {
                    select.innerHTML = options;
                }
            }
        });
    }


    initRegionFilter() {
        const filterRegionElement = this.root_element.querySelector('#filterRegion');
        if (filterRegionElement) {
            filterRegionElement.addEventListener('change', (e) => {
                this.filterState.region = e.target.value || null;
                // this.enableApplyResetButtons();
                // this.resetMunicipality();

                // Reset all cadastral layer filters when region changes
                // this.resetAllCadastralLayerFilters();
                // this.removeCadastralLayers();
                this.loadCadastralLayers();


                if (e.target.value) {
                    this.fetchMunicipality(e.target.value);
                    this.showSectionLoader();


                    frappe.call({
                        method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.load_municipality_data",
                        args: { region_name: e.target.value },
                        callback: (res) => {
                            if (res.message) {
                                this.cacheStore.municipality = res.message.municipality;
                                this.cacheStore.sections = res.message.sections;
                                this.cacheStore.parcels = res.message.parcels;
                            }
                            this.hideSectionLoader();
                        },
                        error: () => {
                            this.hideSectionLoader();
                        }
                    });
                    this.loadCadastralLayers();
                }
            });
        }
    }

     
    initSectionFilter() {
        const multiSelectSection = this.root_element.querySelector('#multiSelectSection');
        if (multiSelectSection) {
            multiSelectSection.addEventListener('change', (e) => {
                const value = e.target.value;
 
 
                if (value === "all_sections") {
                    this.filterState.sections = [...this.full_section];
                    this.renderSelectedItems("#multiselect-section-container", this.filterState.sections);
                } else {
                    const parts = value.split(':');
                    const mun = parts[0];
                    const sect = parts[1];
                    // this.resetParcel();
 
 
                    if (value && !this.filterState.sections.includes(value)) {
                        this.filterState.sections.push(value);
                        this.renderSelectedItems("#multiselect-section-container", this.filterState.sections);
 
 
                        let municipality = mun;
                        if (municipality) {
                            if (this.filterState.sections.length === 1 && this.cacheStore.sections) {
                                let sec = sect;
                                let sectionData = this.cacheStore.sections[sec];
                                if (sectionData && sectionData.bbox) {
                                    let [minX, minY, maxX, maxY] = sectionData.bbox;
                                    this.map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 17.5 });
                                }
                            } else {
                                this.map.flyTo(this.map.getCenter(), 15, { animate: true, duration: 1 });
                            }
                        }
                    }
                }
                e.target.value = "";
            });
        }
    }

    initLotFilter() {
        const multiSelectLot = this.root_element.querySelector('#multiSelectLots');
        if (multiSelectLot) {
            multiSelectLot.addEventListener('change', (e) => {
                const value = e.target.value;

                if (value === "all_lots") {
                    this.filterState.lots = [...this.full_lots];
                    this.renderSelectedItems("#multiselect-lots-container", this.filterState.lots);
                } else if (value && !this.filterState.lots.includes(value)) {
                    this.filterState.lots.push(value);
                    this.renderSelectedItems("#multiselect-lots-container", this.filterState.lots);
                }
                e.target.value = "";
            });
        }
    }

    initIlotFilter() {
        const multiSelectIlot = this.root_element.querySelector('#multiSelectIlots');
        if (multiSelectIlot) {
            multiSelectIlot.addEventListener('change', (e) => {
                const value = e.target.value;

                if (value && !this.filterState.ilots.includes(value)) {
                    this.filterState.ilots.push(value);
                    this.renderSelectedItems("#multiselect-ilots-container", this.filterState.ilots);
                }
                e.target.value = "";
            });
        }
    }

    initParcelNumberFilter() {
        const multiSelectParcelNumber = this.root_element.querySelector('#multiSelectParcelNumber');
        if (multiSelectParcelNumber) {
            multiSelectParcelNumber.addEventListener('change', (e) => {
                const value = e.target.value;

                if (value && !this.filterState.parcel_numbers.includes(value)) {
                    this.filterState.parcel_numbers.push(value);
                    this.renderSelectedItems("#multiselect-parcel-number-container", this.filterState.parcel_numbers);
                }
                e.target.value = "";
            });
        }
    }

    initParcelAddressFilter() {
        const multiSelectParcelAddress = this.root_element.querySelector('#multiSelectParcelAddress');
        if (multiSelectParcelAddress) {
            multiSelectParcelAddress.addEventListener('change', (e) => {
                const value = e.target.value;

                if (value && !this.filterState.parcel_addresses.includes(value)) {
                    this.filterState.parcel_addresses.push(value);
                    this.renderSelectedItems("#multiselect-parcel-address", this.filterState.parcel_addresses);
                }
                e.target.value = "";
            });
        }
    }

    initRefreshButtons() {
        this.initSectionRefreshButton();
        this.initParcelRefreshButton();
        this.initLotRefreshButton();
        this.initIlotRefreshButton();
        this.initParcelNumberRefreshButton();
        this.initParcelAddressRefreshButton();
    }

    initMunicipalityFilter() {
        const select = this.root_element.querySelector('#multiSelectMunicipality');
        if (select) {
            select.addEventListener('change', (e) => {
                const value = e.target.value;
 
 
                if (value && !this.filterState.municipalities.includes(value)) {
                    this.filterState.municipalities.push(value);
                    this.renderSelectedItems("#multiselect-municipality-container", this.filterState.municipalities);
 
 
                    if (this.filterState.municipalities.length === 1) {
                        let municipalityData = this.cacheStore.municipality;
                        if (municipalityData && municipalityData.bbox) {
                            let [minX, minY, maxX, maxY] = municipalityData.bbox;
                            this.map.flyToBounds([[minY, minX], [maxY, maxX]], { duration: 1, maxZoom: 16 });
                        } else {
                            this.map.flyTo(this.map.getCenter(), 15, { animate: true, duration: 1 });
                        }
                    }
                }
                e.target.value = "";
            });
        }
    }

    initSectionRefreshButton() {
        const refreshSectionButton = this.root_element.querySelector('#refreshSectionButton');
        if (refreshSectionButton) {
            refreshSectionButton.addEventListener('click', () => {
                refreshSectionButton.style.display = 'none';
                const selectBox = this.root_element.querySelector('.select-box');
                const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                    <span class="sr-only">Loading...</span>
                </div>`;
                selectBox.insertAdjacentHTML('beforeend', loaderHTML);


                let selectedValues = [];
                this.root_element.querySelectorAll('#multiselect-municipality-container .selected-item a').forEach(item => {
                    selectedValues.push(item.dataset.value);
                });


                if (selectedValues.length > 0) {
                    // OPTIMIZED: Single batch API call instead of multiple calls
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_sections_batch_api',
                        args: { municipalities: selectedValues },
                        callback: (r) => {
                            let tablebody = `<option value="">Select Section</option><option value="all_sections">All Sections</option>`;
                            this.full_section = [];

                            if (r.message) {
                                // Process results from batch API
                                Object.keys(r.message).forEach(municipality => {
                                    const sections = r.message[municipality];
                                    sections.forEach(item => {
                                        const value = `${municipality}:${item}`;
                                        tablebody += `<option value="${value}">${item}</option>`;
                                        this.full_section.push(value);
                                    });
                                });
                            }

                            const selectElement = this.root_element.querySelector('#multiSelectSection');
                            if (selectElement) selectElement.innerHTML = tablebody;

                            refreshSectionButton.style.display = 'block';
                            const loader = selectBox.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        },
                        error: () => {
                            refreshSectionButton.style.display = 'block';
                            const loader = selectBox.querySelector('.spinner-border');
                            if (loader) loader.remove();
                            frappe.msgprint('Error fetching sections');
                        }
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectSection');
                    if (selectElement) selectElement.innerHTML = `<option value="">Select Section</option><option value="all_sections">All Sections</option>`;

                    refreshSectionButton.style.display = 'block';
                    const loader = selectBox.querySelector('.spinner-border');
                    if (loader) loader.remove();
                    frappe.msgprint('Please select municipality first');
                }
            });
        }
    }
 
 
    initParcelRefreshButton() {
        const refreshParcelButton = this.root_element.querySelector('#refreshParcelButton');
        if (refreshParcelButton) {
            refreshParcelButton.addEventListener('click', () => {
                refreshParcelButton.style.display = 'none';
                const selectBoxParcel = this.root_element.querySelectorAll('.select-box')[3];
                const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                    <span class="sr-only">Loading...</span>
                </div>`;
                selectBoxParcel.insertAdjacentHTML('beforeend', loaderHTML);


                let selectedValues = [];
                this.root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
                    selectedValues.push(item.dataset.value);
                });


                if (selectedValues.length > 0) {
                    // Parse sections into format needed for batch API
                    const sectionsData = selectedValues.map(sectionValue => {
                        const parts = sectionValue.split(':');
                        return {
                            municipality: parts[0],
                            section: parts[1]
                        };
                    });

                    // OPTIMIZED: Single batch API call instead of multiple calls
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_cadastral_parcel_ids_batch_api',
                        args: { sections_data: sectionsData },
                        callback: (r) => {
                            let tablebody = `<option value="">Select Parcel</option>`;

                            if (r.message) {
                                // Process results from batch API
                                Object.keys(r.message).forEach(key => {
                                    const parcels = r.message[key];
                                    const parts = key.split(':');
                                    const municipality = parts[0];
                                    const section = parts[1];

                                    parcels.forEach(item => {
                                        tablebody += `<option value="${municipality}:${section}:${item}">${section}: ${item}</option>`;
                                    });
                                });
                            }

                            const selectElement = this.root_element.querySelector('#multiSelectParcel');
                            if (selectElement) selectElement.innerHTML = tablebody;

                            refreshParcelButton.style.display = 'block';
                            const loader = selectBoxParcel.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        },
                        error: () => {
                            refreshParcelButton.style.display = 'block';
                            const loader = selectBoxParcel.querySelector('.spinner-border');
                            if (loader) loader.remove();
                            frappe.msgprint('Error fetching parcels');
                        }
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectParcel');
                    if (selectElement) selectElement.innerHTML = `<option value="">Select Parcel</option>`;


                    refreshParcelButton.style.display = 'block';
                    const loader = selectBoxParcel.querySelector('.spinner-border');
                    if (loader) loader.remove();


                    frappe.msgprint('Please select sections first');
                }
            });
        }
    }

    initLotRefreshButton() {
        const refreshLotButton = this.root_element.querySelector('#refreshLotsButton');
        if (refreshLotButton) {
            refreshLotButton.addEventListener('click', () => {
                refreshLotButton.style.display = 'none';
                const selectBoxLot = this.root_element.querySelectorAll('.select-box')[1];
                const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                    <span class="sr-only">Loading...</span>
                </div>`;
                selectBoxLot.insertAdjacentHTML('beforeend', loaderHTML);


                let selectedValues = [];
                this.root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
                    selectedValues.push(item.dataset.value);
                });


                if (selectedValues.length > 0) {
                    // Parse sections into format needed for batch API
                    const sectionsData = selectedValues.map(sectionValue => {
                        const parts = sectionValue.split(':');
                        return {
                            municipality: parts[0],
                            section: parts[1]
                        };
                    });

                    // OPTIMIZED: Single batch API call instead of multiple calls
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_lots_batch_api',
                        args: { sections_data: sectionsData },
                        callback: (r) => {
                            let tablebody = `<option value="">Select LOTS</option><option value="all_lots">All LOTS</option>`;
                            this.full_lots = [];

                            if (r.message) {
                                // Process results from batch API
                                Object.keys(r.message).forEach(key => {
                                    const lots = r.message[key];
                                    const parts = key.split(':');
                                    const municipality = parts[0];
                                    const section = parts[1];

                                    lots.forEach(item => {
                                        const value = `${municipality}:${section}:${item}`;
                                        tablebody += `<option value="${value}">${section}: ${item}</option>`;
                                        this.full_lots.push(value);
                                    });
                                });
                            }

                            const selectElement = this.root_element.querySelector('#multiSelectLots');
                            if (selectElement) selectElement.innerHTML = tablebody;

                            refreshLotButton.style.display = 'block';
                            const loader = selectBoxLot.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        },
                        error: () => {
                            refreshLotButton.style.display = 'block';
                            const loader = selectBoxLot.querySelector('.spinner-border');
                            if (loader) loader.remove();
                            frappe.msgprint('Error fetching lots');
                        }
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectLots');
                    if (selectElement) selectElement.innerHTML = `<option value="">Select LOTS</option>`;


                    refreshLotButton.style.display = 'block';
                    const loader = selectBoxLot.querySelector('.spinner-border');
                    if (loader) loader.remove();


                    frappe.msgprint('Please select sections first');
                }
            });
        }
    }

    initIlotRefreshButton() {
        const refreshIlotButton = this.root_element.querySelector('#refreshIlotsButton');
        if (refreshIlotButton) {
            refreshIlotButton.addEventListener('click', () => {
                refreshIlotButton.style.display = 'none';
                const selectBoxIlot = this.root_element.querySelectorAll('.select-box')[2];
                const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                    <span class="sr-only">Loading...</span>
                </div>`;
                selectBoxIlot.insertAdjacentHTML('beforeend', loaderHTML);


                let selectedValues = [];
                this.root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
                    selectedValues.push(item.dataset.value);
                });


                if (selectedValues.length > 0) {
                    // Parse sections into format needed for batch API
                    const sectionsData = selectedValues.map(sectionValue => {
                        const parts = sectionValue.split(':');
                        return {
                            municipality: parts[0],
                            section: parts[1]
                        };
                    });

                    // OPTIMIZED: Single batch API call instead of multiple calls
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_ilots_batch_api',
                        args: { sections_data: sectionsData },
                        callback: (r) => {
                            let tablebody = `<option value="">Select ILOTS</option><option value="all_ilots">All ILOTS</option>`;
                            this.full_ilots = [];

                            if (r.message) {
                                // Process results from batch API
                                Object.keys(r.message).forEach(key => {
                                    const ilots = r.message[key];
                                    const parts = key.split(':');
                                    const municipality = parts[0];
                                    const section = parts[1];

                                    ilots.forEach(item => {
                                        const value = `${municipality}:${section}:${item}`;
                                        tablebody += `<option value="${value}">${section}: ${item}</option>`;
                                        this.full_ilots.push(value);
                                    });
                                });
                            }

                            const selectElement = this.root_element.querySelector('#multiSelectIlots');
                            if (selectElement) selectElement.innerHTML = tablebody;

                            refreshIlotButton.style.display = 'block';
                            const loader = selectBoxIlot.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        },
                        error: () => {
                            refreshIlotButton.style.display = 'block';
                            const loader = selectBoxIlot.querySelector('.spinner-border');
                            if (loader) loader.remove();
                            frappe.msgprint('Error fetching ilots');
                        }
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectIlots');
                    if (selectElement) selectElement.innerHTML = `<option value="">Select ILOTS</option>`;


                    refreshIlotButton.style.display = 'block';
                    const loader = selectBoxIlot.querySelector('.spinner-border');
                    if (loader) loader.remove();


                    frappe.msgprint('Please select sections first');
                }
            });
        }
    }

    initParcelNumberRefreshButton() {
        const refreshParcelNumberButton = this.root_element.querySelector('#refreshParcelNumberButton');
        if (refreshParcelNumberButton) {
            refreshParcelNumberButton.addEventListener('click', () => {
                refreshParcelNumberButton.style.display = 'none';
                const selectBoxParcelNumber = this.root_element.querySelectorAll('.select-box')[4];
                const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                    <span class="sr-only">Loading...</span>
                </div>`;
                selectBoxParcelNumber.insertAdjacentHTML('beforeend', loaderHTML);


                let selectedValues = [];
                this.root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
                    selectedValues.push(item.dataset.value);
                });


                if (selectedValues.length > 0) {
                    // Parse sections into format needed for batch API
                    const sectionsData = selectedValues.map(sectionValue => {
                        const parts = sectionValue.split(':');
                        return {
                            municipality: parts[0],
                            section: parts[1]
                        };
                    });

                    // OPTIMIZED: Single batch API call to fetch from database
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcels_batch_api',
                        args: { sections_data: sectionsData },
                        callback: (r) => {
                            let tablebody = `<option value="">Select Parcel Number</option>`;

                            if (r.message) {
                                // Process results from batch API
                                Object.keys(r.message).forEach(key => {
                                    const parcelIds = r.message[key];
                                    const parts = key.split(':');
                                    const municipality = parts[0];
                                    const section = parts[1];

                                    parcelIds.forEach(parcelId => {
                                        tablebody += `<option value="${municipality}:${section}:${parcelId}">${section}: ${parcelId}</option>`;
                                    });
                                });
                            }

                            const selectElement = this.root_element.querySelector('#multiSelectParcelNumber');
                            if (selectElement) selectElement.innerHTML = tablebody;

                            refreshParcelNumberButton.style.display = 'block';
                            const loader = selectBoxParcelNumber.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        },
                        error: () => {
                            refreshParcelNumberButton.style.display = 'block';
                            const loader = selectBoxParcelNumber.querySelector('.spinner-border');
                            if (loader) loader.remove();
                            frappe.msgprint('Error fetching parcel numbers');
                        }
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectParcelNumber');
                    if (selectElement) selectElement.innerHTML = `<option value="">Select Parcel Number</option>`;


                    refreshParcelNumberButton.style.display = 'block';
                    const loader = selectBoxParcelNumber.querySelector('.spinner-border');
                    if (loader) loader.remove();


                    frappe.msgprint('Please select sections first');
                }
            });
        }
    }

    initParcelAddressRefreshButton() {
        const refreshParcelAddressButton = this.root_element.querySelector('#refreshParcelAddressButton');
        if (refreshParcelAddressButton) {
            refreshParcelAddressButton.addEventListener('click', () => {
                refreshParcelAddressButton.style.display = 'none';
                const selectBoxParcelAddress = this.root_element.querySelectorAll('.select-box')[5];
                const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                    <span class="sr-only">Loading...</span>
                </div>`;
                selectBoxParcelAddress.insertAdjacentHTML('beforeend', loaderHTML);


                let selectedValues = [];
                this.root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
                    selectedValues.push(item.dataset.value);
                });


                if (selectedValues.length > 0) {
                    // Parse sections into format needed for batch API
                    const sectionsData = selectedValues.map(sectionValue => {
                        const parts = sectionValue.split(':');
                        return {
                            municipality: parts[0],
                            section: parts[1]
                        };
                    });

                    // OPTIMIZED: Single batch API call to fetch from database
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_cadastral_parcel_addresses_batch_api',
                        args: { sections_data: sectionsData },
                        callback: (r) => {
                            let tablebody = `<option value="">Select Parcel Address</option>`;

                            if (r.message) {
                                // Process results from batch API
                                Object.keys(r.message).forEach(key => {
                                    const parcels = r.message[key];
                                    const parts = key.split(':');
                                    const municipality = parts[0];
                                    const section = parts[1];

                                    parcels.forEach(parcel => {
                                        const displayText = parcel.address
                                            ? `${section}: ${parcel.name} - ${parcel.address}`
                                            : `${section}: ${parcel.name}`;
                                        tablebody += `<option value="${municipality}:${section}:${parcel.name}">${displayText}</option>`;
                                    });
                                });
                            }

                            const selectElement = this.root_element.querySelector('#multiSelectParcelAddress');
                            if (selectElement) selectElement.innerHTML = tablebody;

                            refreshParcelAddressButton.style.display = 'block';
                            const loader = selectBoxParcelAddress.querySelector('.spinner-border');
                            if (loader) loader.remove();
                        },
                        error: () => {
                            refreshParcelAddressButton.style.display = 'block';
                            const loader = selectBoxParcelAddress.querySelector('.spinner-border');
                            if (loader) loader.remove();
                            frappe.msgprint('Error fetching parcel addresses');
                        }
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectParcelAddress');
                    if (selectElement) selectElement.innerHTML = `<option value="">Select Parcel Address</option>`;


                    refreshParcelAddressButton.style.display = 'block';
                    const loader = selectBoxParcelAddress.querySelector('.spinner-border');
                    if (loader) loader.remove();


                    frappe.msgprint('Please select sections first');
                }
            });
        }
    }

    initApplyResetButtons() {
        const applyBtn = this.root_element.querySelector("#applyFilter");
        const resetBtn = this.root_element.querySelector("#resetFilter");
 
 
        if (resetBtn) {
            resetBtn.addEventListener("click", () => {
                this.filterState.region = null;
                // this.resetMunicipality();
                // Reset all cadastral layer filters when resetting all filters
                // this.resetAllCadastralLayerFilters();
                $("#filterRegion").val("");
                $(".selected-item").remove();
                this.setMonthStartEndDates();
                this.map.flyTo([5.3063, -3.8026], 10, { animate: true, duration: 1.5 });
                this.disableApplyResetButtons();
            });
        }
 
 
        if (applyBtn) {
            applyBtn.addEventListener("click", () => {
                console.log("Applied Filter:", this.filterState);
                this.setCardValues(1);
            });
        }
    }



    // ============================================================================
    // UTILITY HELPER FUNCTIONS
    // ============================================================================
    renderSelectedItems(containerSelector, items) {
        const container = this.root_element.querySelector(containerSelector);
        if (!container) return;
 
 
        container.innerHTML = "";
        items.forEach(item => {
            container.innerHTML += `
                <span class="selected-item badge m-1 custom-multiselect-color">
                    ${item} <a href="#" data-value="${item}" class="remove-item">×</a>
                </span>`;
        });
 
 
        container.querySelectorAll('.remove-item').forEach(el => {
            el.addEventListener('click', (e) => this.handleRemoveItem(e, containerSelector));
        });
    }

    handleRemoveItem(e, containerSelector) {
        e.preventDefault();
        const value = e.target.dataset.value;
 
 
        if (containerSelector.includes('region')) {
            this.filterState.region = null;
            this.resetMunicipality();
            $("#filterRegion").val("");
            $(".selected-item").remove();
        } else if (containerSelector.includes('municipality')) {
            this.resetSection();
            this.filterState.municipalities = this.filterState.municipalities.filter(i => i !== value);
            this.map.flyTo(this.map.getCenter(), 13, { animate: true, duration: 1 });
        } else if (containerSelector.includes('section')) {
            this.resetParcel();
            this.filterState.sections = this.filterState.sections.filter(i => i !== value);
            this.map.flyTo(this.map.getCenter(), 15, { animate: true, duration: 1 });
        } else if (containerSelector.includes('lots')) {
            this.filterState.lots = this.filterState.lots.filter(i => i !== value);
        } else if (containerSelector.includes('ilots')) {
            this.filterState.ilots = this.filterState.ilots.filter(i => i !== value);
        } else if (containerSelector.includes('parcel-number')) {
            this.filterState.parcel_numbers = this.filterState.parcel_numbers.filter(i => i !== value);
        } else if (containerSelector.includes('parcel-address')) {
            this.filterState.parcel_addresses = this.filterState.parcel_addresses.filter(i => i !== value);
        } else if (containerSelector.includes('parcel') && !containerSelector.includes('status')) {
            this.filterState.parcels = this.filterState.parcels.filter(i => i !== value);
            this.map.flyTo(this.map.getCenter(), 17, { animate: true, duration: 1 });
        } else if (containerSelector.includes('assigned')) {
            this.filterState.assigned = this.filterState.assigned.filter(i => i !== value);
            this.fetchAssignedParcels();

        } else if (containerSelector.includes('parcel-status')) {
            this.filterState.parcel_status = this.filterState.parcel_status.filter(i => i !== value);
            this.fetchStatusParcels();

        } else if (containerSelector.includes('entstatus')) {
            this.filterState.status_ent = this.filterState.status_ent.filter(i => i !== value);
            // Re-fetch enterprise markers with updated filter
            if (this.filterState.enterprise) {
                this.fetchEnterpriseMarkers();
            }
        }  
 
        const key = this.getFilterStateKey(containerSelector);
        if (key) {
            this.renderSelectedItems(containerSelector, this.filterState[key] || []);
        }
    }

    

    getFilterStateKey(containerSelector) {
        if (containerSelector.includes('municipality')) return 'municipalities';
        if (containerSelector.includes('section')) return 'sections';
        if (containerSelector.includes('lots')) return 'lots';
        if (containerSelector.includes('ilots')) return 'ilots';
        if (containerSelector.includes('parcel-number')) return 'parcel_numbers';
        if (containerSelector.includes('parcel-address')) return 'parcel_addresses';
        if (containerSelector.includes('parcel-status')) return 'parcel_status';
        if (containerSelector.includes('parcel') && !containerSelector.includes('status')) return 'parcels';
        if (containerSelector.includes('assigned')) return 'assigned';
        if (containerSelector.includes('entstatus')) return 'status_ent';
        if (containerSelector.includes('economic')) return 'economic_inactivity';
        if (containerSelector.includes('taxpayer')) return 'tax_payer';
        return null;
    }

    resetSection() {
        this.filterState.sections = [];
        this.filterState.lots = [];
        this.filterState.ilots = [];
        this.filterState.parcels = [];
        this.filterState.parcel_numbers = [];
        this.filterState.parcel_addresses = [];


        const multiSelectSection = this.root_element.querySelector('#multiSelectSection');
        const sectionContainer = this.root_element.querySelector("#multiselect-section-container");


        if (multiSelectSection) multiSelectSection.innerHTML = '<option value="">' + __('Select Section') + '</option>';
        if (sectionContainer) sectionContainer.innerHTML = "";

        // Reset lots
        const multiSelectLots = this.root_element.querySelector('#multiSelectLots');
        const lotsContainer = this.root_element.querySelector("#multiselect-lots-container");
        if (multiSelectLots) multiSelectLots.innerHTML = '<option value="">' + __('Select LOTS') + '</option>';
        if (lotsContainer) lotsContainer.innerHTML = "";

        // Reset ilots
        const multiSelectIlots = this.root_element.querySelector('#multiSelectIlots');
        const ilotsContainer = this.root_element.querySelector("#multiselect-ilots-container");
        if (multiSelectIlots) multiSelectIlots.innerHTML = '<option value="">' + __('Select ILOTS') + '</option>';
        if (ilotsContainer) ilotsContainer.innerHTML = "";

        // Reset parcel numbers
        const multiSelectParcelNumber = this.root_element.querySelector('#multiSelectParcelNumber');
        const parcelNumberContainer = this.root_element.querySelector("#multiselect-parcel-number-container");
        if (multiSelectParcelNumber) multiSelectParcelNumber.innerHTML = '<option value="">' + __('Select Parcel Number') + '</option>';
        if (parcelNumberContainer) parcelNumberContainer.innerHTML = "";

        // Reset parcel addresses
        const multiSelectParcelAddress = this.root_element.querySelector('#multiSelectParcelAddress');
        const parcelAddressContainer = this.root_element.querySelector("#multiselect-parcel-address");
        if (multiSelectParcelAddress) multiSelectParcelAddress.innerHTML = '<option value="">' + __('Select Parcel Address') + '</option>';
        if (parcelAddressContainer) parcelAddressContainer.innerHTML = "";


        this.resetParcel();
    }

    resetParcel() {
        this.filterState.parcels = [];


        const multiSelectParcel = this.root_element.querySelector('#multiSelectParcel');


        if (multiSelectParcel) multiSelectParcel.innerHTML = '<option value="">' + __('Select Parcel') + '</option>';


        const parcelContainer = this.root_element.querySelector("#multiselect-parcel-container");


        if (parcelContainer) parcelContainer.innerHTML = "";


        // this.resetEnterprise();
        // this.resetEnterpriseIdentification();
        // this.clearAllMarkerGroups();
    }

    showSectionLoader() {
        const loader = this.root_element.querySelector('.section-loader');
        if (loader) loader.classList.remove('hidden');
    }

    hideSectionLoader() {
        const loader = this.root_element.querySelector('.section-loader');
        if (loader) loader.classList.add('hidden');
    }

    disableApplyResetButtons() {
        const applyBtn = this.root_element.querySelector('#applyFilter');
        const resetBtn = this.root_element.querySelector('#resetFilter');
        if (applyBtn) applyBtn.disabled = true;
        if (resetBtn) resetBtn.disabled = true;
    }
 
 
    enableApplyResetButtons() {
        const applyBtn = this.root_element.querySelector('#applyFilter');
        const resetBtn = this.root_element.querySelector('#resetFilter');
        if (applyBtn) applyBtn.disabled = false;
        if (resetBtn) resetBtn.disabled = false;
    }
 
}
