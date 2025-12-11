frappe.pages['thematic-map'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Thematic Map'),
        single_column: true
    });
 
 
    $(wrapper).html(frappe.render_template("thematic_map", {}));
 
 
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
            parcels: [],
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

        this.filterState.allParcelsSelected = false;
        this.full_parcels = [];
 
 
        this.full_section = [];
        this.cacheStore = {
            municipality: null,
            sections: {},
            parcels: {}
        };
 
 
        // Map layers
        this.map = null;
        this.cadastralLayers = [];
 
 
        // Marker configurations
        this.markerColors = {
            enterprise: "#FFFFFF",
            enterprise_identification: "#FFFFFF",
            status_ent: {
                "pending verification": "#9370DB",  // Purple
                "pending supervisor validation": "#FFA500",  // Orange
                "supervisor rejected": "#8B0000",  // Dark red
                "said cheif rejected": "#DC143C",  // Red
                "pending said chief approval": "#4169E1",  // Blue
                "submitted": "#32CD32"  // Green (Soumis)
            },
            tax_payer: {
                "personne physique": "#C71585",  // Dark pink for Natural person border
                "personne morale": "#C71585"  // Dark pink for Legal entity border
            }
        };
 
 
        this.markerGroups = {
            enterprise: null,  // Single layer group for all enterprise markers
            enterprise_identification: null  // Single layer group for all enterprise identification markers
        };
 
 
        this.markerOffsets = {
            enterprise: { lat: 0, lng: 0 },
            enterprise_identification: { lat: -0.00004, lng: 0 }
        };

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
        this.initMarkerDetailsPopup();
        this.fetchRegion();
        this.setMonthStartEndDates();
        this.loadCadastralLayers();
        this.setCardValues(0);
        this.disableApplyResetButtons();
    }


    // ============================================================================
    // MARKER DETAILS POPUP INITIALIZATION
    // ============================================================================
    initMarkerDetailsPopup() {
        const closeBtn = this.root_element.querySelector('#closeMarkerDetails');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                this.closeMarkerDetailsPopup();
            });
        }
    }


    closeMarkerDetailsPopup() {
        const popup = this.root_element.querySelector('#markerDetailsPopup');
        if (popup) {
            popup.classList.add('hidden');
        }

        // Remove highlight from selected marker
        if (this.selectedMarker) {
            this.unhighlightMarker(this.selectedMarker);
            this.selectedMarker = null;
            this.selectedMarkerData = null;
        }
    }


    showMarkerDetailsPopup() {
        const popup = this.root_element.querySelector('#markerDetailsPopup');
        if (popup) {
            popup.classList.remove('hidden');
        }
    }


    async fetchAndDisplayMarkerDetails(entityName, entityType) {
        // Show loading state
        const loading = this.root_element.querySelector('#markerDetailsLoading');
        const content = this.root_element.querySelector('#markerDetailsContent');
        const title = this.root_element.querySelector('#markerDetailsTitle');

        if (loading) loading.classList.remove('hidden');
        if (content) content.classList.add('hidden');

        // Update title
        if (title) {
            title.textContent = __(entityType);
        }

        this.showMarkerDetailsPopup();

        try {
            const response = await new Promise((resolve, reject) => {
                frappe.call({
                    method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_marker_details",
                    args: {
                        entity_name: entityName,
                        entity_type: entityType
                    },
                    callback: (r) => {
                        if (r.message && r.message.success) {
                            resolve(r.message);
                        } else {
                            reject(r.message?.error || "Failed to fetch data");
                        }
                    },
                    error: (err) => {
                        reject(err);
                    }
                });
            });

            // Hide loading and show content
            if (loading) loading.classList.add('hidden');
            if (content) {
                content.classList.remove('hidden');
                this.renderMarkerDetails(response);
            }

        } catch (error) {
            console.error("Error fetching marker details:", error);
            if (loading) loading.classList.add('hidden');
            if (content) {
                content.classList.remove('hidden');
                content.innerHTML = `<div class="alert alert-danger">${__("Failed to load details")}: ${error}</div>`;
            }
        }
    }


    // Helper function to get status badge class
    getStatusClass(status) {
        if (!status) return '';
        const statusLower = status.toLowerCase();
        if (statusLower.includes('pending')) return 'pending';
        if (statusLower.includes('submitted') || statusLower.includes('approved')) return 'approved';
        if (statusLower.includes('rejected')) return 'rejected';
        return '';
    }


    // Helper method to update a field value in the DOM
    updateFieldValue(container, fieldName, value) {
        const element = container.querySelector(`[data-value="${fieldName}"]`);
        if (element) {
            element.textContent = value || '-';
        }
    }


    // Helper method to update status badge
    updateStatusBadge(container, status) {
        const statusElement = container.querySelector('[data-value="status"]');
        if (statusElement) {
            statusElement.textContent = __(status) || '-';
            statusElement.className = 'status-badge ' + this.getStatusClass(status);
        }
    }


    renderMarkerDetails(response) {
        const data = response.data;
        const type = response.type;
        const title = this.root_element.querySelector('#markerDetailsTitle');
        const content = this.root_element.querySelector('#markerDetailsContent');

        // Helper functions for date formatting
        const formatDate = (dateString) => {
            const date = new Date(dateString);
            const day = String(date.getDate()).padStart(2, '0');
            const month = String(date.getMonth() + 1).padStart(2, '0');
            const year = date.getFullYear();
            return `${day}-${month}-${year}`;
        };

        const formatDateTime = (dateString) => {
            const date = new Date(dateString);
            const day = String(date.getDate()).padStart(2, '0');
            const month = String(date.getMonth() + 1).padStart(2, '0');
            const year = date.getFullYear();
            const hours = String(date.getHours()).padStart(2, '0');
            const minutes = String(date.getMinutes()).padStart(2, '0');
            const seconds = String(date.getSeconds()).padStart(2, '0');
            return `${day}-${month}-${year} ${hours}:${minutes}:${seconds}`;
        };

        // Hide all active templates first
        const activeEnterpriseTemplate = content.querySelector('.active-enterprise-template');
        const activeIdentificationTemplate = content.querySelector('.active-identification-template');

        if (activeEnterpriseTemplate) {
            activeEnterpriseTemplate.style.display = 'none';
        }
        if (activeIdentificationTemplate) {
            activeIdentificationTemplate.style.display = 'none';
        }

        if (type === "Enterprise") {
            // Update title with dynamic name_or_business_name or fallback to "Enterprise"
            if (title) {
                title.textContent = data.name_or_business_name || __("Enterprise");
            }

            // Get template and clone it
            const template = this.root_element.querySelector('#enterpriseTemplate');
            if (!template) return;

            // Clone template for display
            let activeTemplate = content.querySelector('.active-enterprise-template');
            if (!activeTemplate) {
                activeTemplate = template.cloneNode(true);
                activeTemplate.id = '';
                activeTemplate.className = 'active-enterprise-template';
                activeTemplate.style.display = 'block';
                content.appendChild(activeTemplate);
            } else {
                activeTemplate.style.display = 'block';
            }

            // Update all field values
            this.updateFieldValue(activeTemplate, 'taxpayer_type', __(data.taxpayer_type));
            this.updateFieldValue(activeTemplate, 'cadastral_parcel', data.cadastral_parcel);
            this.updateFieldValue(activeTemplate, 'said', data.said);
            this.updateFieldValue(activeTemplate, 'name', data.name);
            if (data.date_and_time_of_the_inspection) {
                this.updateFieldValue(activeTemplate, 'date_and_time_of_the_inspection', formatDateTime(data.date_and_time_of_the_inspection));
            }
            // Update status with badge
            this.updateStatusBadge(activeTemplate, data.status);

            // Update NCC combined field
            const nccValue = `${data.ncc_taxpayer_account_number || '-'}\u00A0\u00A0${data.ncc_tan || '-'}`;
            this.updateFieldValue(activeTemplate, 'ncc_combined', nccValue);

            if (data.start_of_activity) {
                this.updateFieldValue(activeTemplate, 'start_of_activity', formatDate(data.start_of_activity)); // Format and update start_of_activity
            }
            this.updateFieldValue(activeTemplate, 'activity_type', data.activity_type);
            this.updateFieldValue(activeTemplate, 'main_activity', data.main_activity);
            this.updateFieldValue(activeTemplate, 'turnover', data.turnover);
            this.updateFieldValue(activeTemplate, 'tax_regime', __(data.tax_regime));
            this.updateFieldValue(activeTemplate, 'latitude', __(data.latitude));
            this.updateFieldValue(activeTemplate, 'longitude', __(data.longitude));
            this.updateFieldValue(activeTemplate, 'postal_address', data.postal_address);
            this.updateFieldValue(activeTemplate, 'region', data.region);
            this.updateFieldValue(activeTemplate, 'municipality', data.municipality);
            this.updateFieldValue(activeTemplate, 'cadastral_parcel_address', data.cadastral_parcel_address);
            this.updateFieldValue(activeTemplate, 'cadastral_parent', data.cadastral_parent);
        }

        else if (type === "Enterprise Identification") {
            // Update title with dynamic name_or_trade_name or fallback to "Enterprise Identification"
            if (title) {
                title.textContent = data.name_or_trade_name || __("Enterprise Identification");
            }

            // Get template and clone it
            const template = this.root_element.querySelector('#enterpriseIdentificationTemplate');
            if (!template) return;

            // Clone template for display
            let activeTemplate = content.querySelector('.active-identification-template');
            if (!activeTemplate) {
                activeTemplate = template.cloneNode(true);
                activeTemplate.id = '';
                activeTemplate.className = 'active-identification-template';
                activeTemplate.style.display = 'block';
                content.appendChild(activeTemplate);
            } else {
                activeTemplate.style.display = 'block';
            }

            // Update all field values
            this.updateFieldValue(activeTemplate, 'name_or_trade_name', __(data.name_or_trade_name));
            this.updateFieldValue(activeTemplate, 'cadastral_parcel', data.cadastral_parcel);
            this.updateFieldValue(activeTemplate, 'said', data.said);
            this.updateFieldValue(activeTemplate, 'name', data.name);
            if (data.date_and_time_of_the_appointment) {
                this.updateFieldValue(activeTemplate, 'date_and_time_of_the_appointment', formatDateTime(data.date_and_time_of_the_appointment));
            }

            // Update status with badge
            this.updateStatusBadge(activeTemplate, data.status);

            this.updateFieldValue(activeTemplate, 'investigator_name', data.investigator_name);
            this.updateFieldValue(activeTemplate, 'type_of_land', data.type_of_land);
            this.updateFieldValue(activeTemplate, 'geographical_location', data.geographical_location);
            this.updateFieldValue(activeTemplate, 'latitude', __(data.latitude));
            this.updateFieldValue(activeTemplate, 'longitude', __(data.longitude));
            this.updateFieldValue(activeTemplate, 'company_address', data.company_address);
            this.updateFieldValue(activeTemplate, 'region', data.region);
            this.updateFieldValue(activeTemplate, 'municipality', data.municipality);
            this.updateFieldValue(activeTemplate, 'cadastral_parcel_address', data.cadastral_parcel_address);
            this.updateFieldValue(activeTemplate, 'cadastral_parent', data.cadastral_parent);
        }
    }


    highlightMarker(marker) {
        if (marker && marker._path) {
            // Circle marker (Enterprise)
            marker._path.classList.add('marker-highlighted');
        } else if (marker && marker._icon) {
            // Icon marker (Enterprise Identification)
            const iconElement = marker._icon;

            // Store original styles to prevent movement
            if (!iconElement.dataset.originalTransform) {
                iconElement.dataset.originalTransform = iconElement.style.transform || '';
            }

            iconElement.classList.add('marker-highlighted');

            // Add background circle element positioned relative to the marker container
            if (!marker._icon.parentElement.querySelector('.marker-highlight-circle')) {
                const iconSize = iconElement.offsetWidth || 28;
                const circleSize = iconSize * 2.5;

                const circle = document.createElement('div');
                circle.className = 'marker-highlight-circle';
                circle.style.width = circleSize + 'px';
                circle.style.height = circleSize + 'px';
                circle.style.position = 'absolute';
                circle.style.left = '50%';
                circle.style.top = '50%';
                circle.style.transform = 'translate(-50%, -50%)';
                circle.style.pointerEvents = 'none';
                circle.style.zIndex = '-1';

                // Insert before the icon element to avoid layout shift
                iconElement.parentElement.insertBefore(circle, iconElement);
            }
        }
    }


    unhighlightMarker(marker) {
        if (marker && marker._path) {
            // Circle marker (Enterprise)
            marker._path.classList.remove('marker-highlighted');
        } else if (marker && marker._icon) {
            // Icon marker (Enterprise Identification)
            const iconElement = marker._icon;
            iconElement.classList.remove('marker-highlighted');

            // Restore original transform
            if (iconElement.dataset.originalTransform !== undefined) {
                iconElement.style.transform = iconElement.dataset.originalTransform;
                delete iconElement.dataset.originalTransform;
            }

            // Remove background circle element from parent
            const circle = iconElement.parentElement.querySelector('.marker-highlight-circle');
            if (circle) {
                circle.remove();
            }
        }
    }


    handleMarkerClick(marker, markerData) {
        // If clicking the same marker again, close the popup
        if (this.selectedMarker === marker) {
            this.closeMarkerDetailsPopup();
            return;
        }

        // Remove highlight from previously selected marker
        if (this.selectedMarker) {
            this.unhighlightMarker(this.selectedMarker);
        }

        // Set new selected marker
        this.selectedMarker = marker;
        this.selectedMarkerData = markerData;

        // Highlight the clicked marker
        this.highlightMarker(marker);

        // Fetch and display details
        const entityName = markerData.ent_name || markerData.ent_idn_name;
        const entityType = markerData.markerType === 'enterprise' ? 'Enterprise' : 'Enterprise Identification';

        this.fetchAndDisplayMarkerDetails(entityName, entityType);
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
 
 
        this.map.on("zoomend", () => this.updateMarkerVisibility());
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
 
 
    removeCadastralLayers() {
        this.cadastralLayers.forEach(layer => {
            this.map.removeLayer(layer);
        });
        this.cadastralLayers = [];
    }
 
 
    // ============================================================================
    // MARKER MANAGEMENT SYSTEM
    // ============================================================================

    // Distribute markers within a parcel's bounding box
    distributeMarkersInParcel(parcelList, markerType) {
        if (!parcelList || parcelList.length === 0) return [];

        const firstParcel = parcelList[0];

        // Note: Bounding box from cache could be used here in future for grid distribution
        // Currently using spiral pattern which works well for all cases

        const positions = [];
        const count = parcelList.length;

        // If we have only one marker, use original position
        if (count === 1) {
            const lat = parseFloat(firstParcel.latitude || firstParcel.lat);
            const lng = parseFloat(firstParcel.longitude || firstParcel.lng);
            positions.push({ lat, lng });
            return positions;
        }

        else {
            // Fallback: use spiral pattern around center point
            const centerLat = parseFloat(firstParcel.latitude || firstParcel.lat);
            const centerLng = parseFloat(firstParcel.longitude || firstParcel.lng);

            // Base radius in degrees (approximately 1-2 meters at equator)
            const baseRadius = 0.00001;  // Smaller base radius for tighter spacing
            const maxRadius = 0.0002;

            for (let i = 0; i < count; i++) {
                if (i === 0) {
                    positions.push({ lat: centerLat, lng: centerLng });
                } else {
                    // Golden angle for the spiral pattern
                    const angle = (i * 137.508) * (Math.PI / 180);

                    // Limit the radius growth by adjusting the scaling factor
                    let radius = baseRadius * Math.sqrt(i) * 0.8;

                    // Ensure the radius doesn't exceed the max limit
                    radius = Math.min(radius, maxRadius);

                    // Calculate the lat, lng position
                    const lat = centerLat + radius * Math.cos(angle);
                    const lng = centerLng + radius * Math.sin(angle);

                    positions.push({ lat, lng });
                }
            }
        }

        return positions;
    }

    getMarkerSize(zoom) {
        if (zoom < 14) return 0;
        if (zoom >= 14 && zoom <= 16) return 2;
        if (zoom >= 17 && zoom <= 19) return 5;
        if (zoom >= 20 && zoom <=21) return 7;
        if (zoom > 21) return 12;
        return 7;
    }
 
 
    // Get icon size based on zoom level (for Enterprise Identification)
    getIconSize(zoom) {
        if (zoom < 14) return [0, 0];
        if (zoom >= 14 && zoom <= 16) return [14, 14];
        if (zoom >= 17 && zoom <= 19) return [24, 24];
        if (zoom >= 20 && zoom <=21) return [26, 26];
        if (zoom > 21) return [30, 30];
        return [28, 28];
    }
 
 
    updateMarkerVisibility() {
        const zoom = this.map.getZoom();
 
 
        Object.values(this.markerGroups).forEach(layerGroup => {
            if (layerGroup) {
                layerGroup.eachLayer(marker => {
                    // Check if this is an icon marker (Enterprise Identification)
                    if (marker.options && marker.options.isIconMarker) {
                        const iconSize = this.getIconSize(zoom);
                        if (iconSize[0] === 0) {
                            // Hide icon marker
                            marker.setOpacity(0);
                        } else {
                            // Update icon size and show
                            const newIcon = L.icon({
                                iconUrl: 'https://portail-repae.com/files/Pasted%20image.png',
                                iconSize: iconSize,
                                iconAnchor: [iconSize[0] / 2, iconSize[1] / 2],
                                popupAnchor: [0, -iconSize[1] / 2]
                            });
                            marker.setIcon(newIcon);
                            marker.setOpacity(1);
                        }
                    } else {
                        // Regular shape markers (triangle, square, circle)
                        const newSize = this.getMarkerSize(zoom);
                        if (newSize === 0) {
                            marker.setStyle({ opacity: 0, fillOpacity: 0 });
                        } else {
                            marker.setStyle({
                                radius: newSize,
                                opacity: 1,
                                fillOpacity: 0.9
                            });
                        }
                    }
                });
            }
        });
    }
 
 
renderEnterpriseMarkers(parcels) {
        // Store enterprise data for combined rendering
        this.enterpriseData = parcels;

        // Trigger combined rendering of both marker types
        this.renderCombinedMarkers();
    }
 
 
    renderEnterpriseIdentificationMarkers(parcels) {
        // Store identification data for combined rendering
        this.enterpriseIdentificationData = parcels;

        // Trigger combined rendering of both marker types
        this.renderCombinedMarkers();
    }

    // Combined rendering method - distributes all markers together to avoid overlap
    // Uses chunking and async processing to prevent browser freezing
    async renderCombinedMarkers() {
        // Remove old marker layers
        if (this.markerGroups.enterprise) {
            this.map.removeLayer(this.markerGroups.enterprise);
        }
        if (this.markerGroups.enterprise_identification) {
            this.map.removeLayer(this.markerGroups.enterprise_identification);
        }

        

        // Create single unified MarkerCluster group for both Enterprise and Identification
        const unifiedMarkerGroup = L.markerClusterGroup({
            maxClusterRadius: 80,  // Cluster radius in pixels
            spiderfyOnMaxZoom: true,  // Spread markers at max zoom
            showCoverageOnHover: false,  // Don't show polygon on hover
            zoomToBoundsOnClick: true,  // Zoom when clicking cluster
            disableClusteringAtZoom: 18,  // Stop clustering at zoom 18 (show all markers)
            iconCreateFunction: function(cluster) {
                const markers = cluster.getAllChildMarkers();
                const count = markers.length;

                // Count enterprise vs identification markers in this cluster
                let enterpriseCount = 0;
                let identificationCount = 0;
                markers.forEach(marker => {
                    if (marker.options.markerType === 'enterprise') {
                        enterpriseCount++;
                    } else if (marker.options.markerType === 'enterprise_identification') {
                        identificationCount++;
                    }
                });

                // Determine size class based on total count
                let sizeClass = 'marker-cluster-small';
                if (count > 100) sizeClass = 'marker-cluster-large';
                else if (count > 10) sizeClass = 'marker-cluster-medium';

                // Create cluster icon showing total count and breakdown
                return L.divIcon({
                    html: '<div><span class="cluster-total">' + count + '</span></div>',
                    className: 'marker-cluster marker-cluster-unified ' + sizeClass,
                    iconSize: L.point(40, 40)
                });
            }
        });

        // Combine both datasets and group by parcel
        const parcelGroups = {};

        // Add enterprise markers to groups
        if (this.enterpriseData && this.enterpriseData.length > 0) {
            this.enterpriseData.forEach(parcel => {
                const parcelKey = parcel.name || `${parcel.latitude}_${parcel.longitude}`;
                if (!parcelGroups[parcelKey]) {
                    parcelGroups[parcelKey] = { enterprise: [], identification: [] };
                }
                parcelGroups[parcelKey].enterprise.push(parcel);
            });
        }

        // Add identification markers to groups
        if (this.enterpriseIdentificationData && this.enterpriseIdentificationData.length > 0) {
            this.enterpriseIdentificationData.forEach(parcel => {
                const parcelKey = parcel.name || `${parcel.latitude}_${parcel.longitude}`;
                if (!parcelGroups[parcelKey]) {
                    parcelGroups[parcelKey] = { enterprise: [], identification: [] };
                }
                parcelGroups[parcelKey].identification.push(parcel);
            });
        }

        // Convert to array for chunked processing
        const parcelKeys = Object.keys(parcelGroups);
        const totalParcels = parcelKeys.length;

        // Process in chunks to avoid freezing
        const CHUNK_SIZE = 50; // Process 50 parcels at a time
        let processedCount = 0;

        for (let i = 0; i < totalParcels; i += CHUNK_SIZE) {
            const chunk = parcelKeys.slice(i, i + CHUNK_SIZE);

            // Process chunk
            chunk.forEach(parcelKey => {
                const { enterprise, identification } = parcelGroups[parcelKey];

                // Combine both types into single array with type info
                const combinedMarkers = [];

                enterprise.forEach(parcel => {
                    combinedMarkers.push({ ...parcel, markerType: 'enterprise' });
                });

                identification.forEach(parcel => {
                    combinedMarkers.push({ ...parcel, markerType: 'enterprise_identification' });
                });

                // Mix/shuffle the array to alternate between types for better distribution
                this.shuffleArray(combinedMarkers);

                // Get total count and distribute positions for ALL markers at once
                const totalCount = combinedMarkers.length;
                if (totalCount > 0) {
                    const positions = this.distributeMarkersInParcel(combinedMarkers, 'combined');

                    // Create markers based on their type with assigned positions
                    // Add all markers to the unified cluster group
                    combinedMarkers.forEach((markerData, index) => {
                        let marker = null;
                        if (markerData.markerType === 'enterprise') {
                            marker = this.createEnterpriseMarker(markerData, positions[index]);
                        } else if (markerData.markerType === 'enterprise_identification') {
                            marker = this.createEnterpriseIdentificationMarker(markerData, positions[index]);
                        }

                        if (marker) {
                            // Store marker type in options for cluster icon function
                            marker.options.markerType = markerData.markerType;

                            // Add click handler to marker
                            marker.on('click', () => {
                                this.handleMarkerClick(marker, markerData);
                            });

                            unifiedMarkerGroup.addLayer(marker);
                        }
                    });
                }
            });

            processedCount += chunk.length;
            const progress = Math.round((processedCount / totalParcels) * 100);
           

            // Yield to browser every chunk to prevent freezing
            if (i + CHUNK_SIZE < totalParcels) {
                await this.sleep(0); // Let browser breathe
            }
        }

        // Add unified cluster group to map if we have any data
        if ((this.enterpriseData && this.enterpriseData.length > 0) ||
            (this.enterpriseIdentificationData && this.enterpriseIdentificationData.length > 0)) {

            // Store in both references for backward compatibility
            this.markerGroups.enterprise = unifiedMarkerGroup;
            this.markerGroups.enterprise_identification = unifiedMarkerGroup;

            unifiedMarkerGroup.addTo(this.map);
        }

        this.updateMarkerVisibility();


    }

    // Helper to yield to browser
    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    // Helper function to shuffle array for better marker mixing
    shuffleArray(array) {
        for (let i = array.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [array[i], array[j]] = [array[j], array[i]];
        }
    }
 
 
    createEnterpriseMarker(parcel, position) {
        // Use provided position or fall back to parcel coordinates
        let lat, lng;
        if (position) {
            lat = position.lat;
            lng = position.lng;
        } else {
            lat = parseFloat(parcel.latitude || parcel.lat);
            lng = parseFloat(parcel.longitude || parcel.lng);
        }
 
 
        if (isNaN(lat) || isNaN(lng)) return null;
 
 
        const offset = this.markerOffsets.enterprise;
 
 
        // Determine border color and style based on tax payer type
        let borderColor = this.markerColors.enterprise;  // Default
        let borderStyle = 'solid';
        let width = 0.5
        let fillColor = '#FFFFFF';  // Default: white fill
        let fillOpacity = 0;  // Default: transparent
 
 
        let popupInfo = `<b>${__("Enterprise")}:</b> ${parcel.ent_name || ""}<br><b>${__("Type")}:</b> ${__("Enterprise")}`;
 
 
        if (this.filterState.status_ent.length == 0 && this.filterState.tax_payer.length == 0){
            if (parcel.tax_payer) {
                const taxpayerLower = parcel.tax_payer.toLowerCase();
                borderColor = this.markerColors.tax_payer[taxpayerLower] || borderColor;
                width = 3
 
 
                // Dashed border for Natural Person, solid for Legal Entity
                if (taxpayerLower === 'personne physique') {
                    borderStyle = 'dashed';
                } else if (taxpayerLower === 'personne morale') {
                    borderStyle = 'solid';
                }
 
 
                popupInfo += `<br><b>${__("Tax Payer")}:</b> ${__(parcel.tax_payer)}`;
            }
            if (parcel.status_ent) {
                const statusLower = parcel.status_ent.toLowerCase();
                fillColor = this.markerColors.status_ent[statusLower] || fillColor;
                fillOpacity = 0.7;
                popupInfo += `<br><b>${__("Status")}:</b> ${__(parcel.status_ent)}`;
            }
        }
 
 
        // Set border color and style based on taxpayer type
        if (this.filterState.tax_payer.length > 0 && parcel.tax_payer) {
            const taxpayerLower = parcel.tax_payer.toLowerCase();
            borderColor = this.markerColors.tax_payer[taxpayerLower] || borderColor;
            width = 3
 
 
            // Dashed border for Natural Person, solid for Legal Entity
            if (taxpayerLower === 'personne physique') {
                borderStyle = 'dashed';
            } else if (taxpayerLower === 'personne morale') {
                borderStyle = 'solid';
            }
 
 
            popupInfo += `<br><b>${__("Tax Payer")}:</b> ${__(parcel.tax_payer)}`;
        }
 
 
        // Set fill color ONLY if status filter is applied AND parcel has status
        if (this.filterState.status_ent.length > 0 && parcel.status_ent) {
            const statusLower = parcel.status_ent.toLowerCase();
            fillColor = this.markerColors.status_ent[statusLower] || fillColor;
            fillOpacity = 0.7;
            popupInfo += `<br><b>${__("Status")}:</b> ${__(parcel.status_ent)}`;
        }
 
 
        const markerConfig = {
            radius: this.getMarkerSize(this.map.getZoom()),
            color: borderColor,
            weight: width,
            fillColor: fillColor,
            fillOpacity: fillOpacity,
            dashArray: borderStyle === 'dashed' ? '5, 5' : null
        };
 
 
        // Don't add offset if position was provided (already distributed)
        const finalLat = position ? lat : lat + offset.lat;
        const finalLng = position ? lng : lng + offset.lng;
        const marker = L.circleMarker([finalLat, finalLng], markerConfig);

        // Popup removed - replaced with custom popup window on click
        return marker;
    }
 
 
    createEnterpriseIdentificationMarker(parcel, position) {
        // Use provided position or fall back to parcel coordinates
        let lat, lng;
        if (position) {
            lat = position.lat;
            lng = position.lng;
        } else {
            lat = parseFloat(parcel.latitude || parcel.lat);
            lng = parseFloat(parcel.longitude || parcel.lng);
        }
 
 
        if (isNaN(lat) || isNaN(lng)) return null;
 
 
        const offset = this.markerOffsets.enterprise_identification;
        const iconSize = this.getIconSize(this.map.getZoom());
 
 
        const customIcon = L.icon({
            iconUrl: 'https://portail-repae.com/files/Pasted%20image.png',
            iconSize: iconSize,
            iconAnchor: [iconSize[0] / 2, iconSize[1] / 2],
            popupAnchor: [0, -iconSize[1] / 2]
        });
 
 
        // Don't add offset if position was provided (already distributed)
        const finalLat = position ? lat : lat + offset.lat;
        const finalLng = position ? lng : lng + offset.lng;
        const marker = L.marker([finalLat, finalLng], {
            icon: customIcon,
            isIconMarker: true
        });
 
 
        // Set initial opacity based on zoom
        if (iconSize[0] === 0) {
            marker.setOpacity(0);
        }

        // Popup removed - replaced with custom popup window on click
        return marker;
    }
 
 
    clearAllMarkerGroups() {
        // Close marker details popup if open
        this.closeMarkerDetailsPopup();

        Object.values(this.markerGroups).forEach(layerGroup => {
            if (layerGroup) {
                this.map.removeLayer(layerGroup);
            }
        });
        this.markerGroups.enterprise = null;
        this.markerGroups.enterprise_identification = null;
    }
 
 
    // ============================================================================
    // BACKEND DATA FETCHING FUNCTIONS
    // ============================================================================
    fetchAssignedParcels() {
        if (!this.filterState.sections.length || !this.filterState.municipalities.length) {
            frappe.msgprint(__("Select Municipality and Section"));
            this.resetParcel();
            return;
        }
 
 
        const values = this.filterState.assigned.length ? this.filterState.assigned : ['thematic_map'];
 
 
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_thematic_map_assigned_status",
            args: {
                region: this.filterState.region,
                assigned_status: values
            },
            callback: (r) => {
                if (r.message) {
                    this.removeCadastralLayers();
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
 
 
    fetchStatusParcels() {
        if (!this.filterState.sections.length || !this.filterState.municipalities.length) {
            frappe.msgprint(__("Select Municipality and Section"));
            this.resetParcel();
            return;
        }
 
 
        const values = this.filterState.parcel_status.length ? this.filterState.parcel_status : ['thematic_map'];
 
 
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_thematic_map_parcel_status",
            args: {
                region: this.filterState.region,
                parcel_status: values
            },
            callback: (r) => {
                if (r.message) {
                    this.removeCadastralLayers();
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
 
 
    fetchEconomicParcels() {
        if (!this.filterState.sections.length || !this.filterState.municipalities.length) {
            frappe.msgprint(__("Select Municipality and Section"));
            this.resetParcel();
            return;
        }
 
 
        const values = this.filterState.economic_inactivity.length ? this.filterState.economic_inactivity : ['thematic_map'];
 
 
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_thematic_map_economic_activity",
            args: {
                region: this.filterState.region,
                economic_activity: values
            },
            callback: (r) => {
                if (r.message) {
                    this.removeCadastralLayers();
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
 
 
    fetchEnterpriseMarkers() {
        if (!this.filterState.sections.length || !this.filterState.municipalities.length) {
            frappe.msgprint(__("Select Municipality and Section"));
            return;
        }
    
        // Store the translations (same as before)
        const translations = {
            "Pending Verification": "En attente de vérification", 
            "Pending Supervisor Validation": "En attente de validation du superviseur",
            "Supervisor Rejected": "Rejeté par le superviseur",
            "SAID Chief Rejected": "Rejeté par le Chef SAID",
            "Pending SAID Chief Approval": "En attente de l’approbation du Chef SAID",
            "Submitted": "Soumis"
        };
    
        // Convert translated values back to their English equivalents
        const englishStatuses = this.filterState.status_ent.map(status => {
            return Object.keys(translations).find(key => translations[key] === status) || status;
        });
    
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_enterprise_markers",
            args: {
                sections: this.filterState.sections,
                municipality: this.filterState.municipalities,
                status_ent: englishStatuses, // Send the English status values to the backend
                tax_payer: this.filterState.tax_payer
            },
            callback: (res) => {
                if (res.message) {
                    this.renderEnterpriseMarkers(res.message);
                }
            }
        });
    }
 
 
    fetchEnterpriseIdentificationMarkers() {
        if (!this.filterState.sections.length || !this.filterState.municipalities.length) {
            frappe.msgprint(__("Select Municipality and Section"));
            return;
        }
 
 
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_enterprise_identification_markers",
            args: {
                sections: this.filterState.sections,
                municipality: this.filterState.municipalities
            },
            callback: (res) => {
                if (res.message) {
                    this.renderEnterpriseIdentificationMarkers(res.message);
                }
            }
        });
    }
 
 
    // ============================================================================
    // FILTER RESET FUNCTIONS
    // ============================================================================
    resetEconomicInactivity() {
        const noActivityYes = this.root_element.querySelector('#noActivityYes');
        const noActivityNo = this.root_element.querySelector('#noActivityNo');


        if (noActivityYes) noActivityYes.checked = false;
        if (noActivityNo) noActivityNo.checked = false;


        this.filterState.economic_inactivity = [];
    }


    resetAssignedFilter() {
        this.filterState.assigned = [];
        const multiSelectAssigned = this.root_element.querySelector('#multiSelectAssigned');
        if (multiSelectAssigned) multiSelectAssigned.value = "";


        const assignedContainer = this.root_element.querySelector("#multiselect-assigned-container");
        if (assignedContainer) assignedContainer.innerHTML = "";
    }


    resetParcelStatusFilter() {
        this.filterState.parcel_status = [];
        const multiSelectParcelStatus = this.root_element.querySelector('#multiSelectParcelStatus');
        if (multiSelectParcelStatus) multiSelectParcelStatus.value = "";


        const statusContainer = this.root_element.querySelector("#multiselect-parcel-status-container");
        if (statusContainer) statusContainer.innerHTML = "";
    }


    resetAllCadastralLayerFilters() {
        // Reset all three cadastral layer filters (called only on region change)
        this.resetAssignedFilter();
        this.resetParcelStatusFilter();
        this.resetEconomicInactivity();
    }
 
 
    resetEnterprise() {
        const enterpriseControl = this.root_element.querySelector('#enterpriseControl');

        // Close marker details popup if open
        this.closeMarkerDetailsPopup();

        if (enterpriseControl) enterpriseControl.checked = false;
        this.filterState.enterprise = false;


        // Clear enterprise data and re-render combined markers
        this.enterpriseData = [];
        this.renderCombinedMarkers();


        // Reset filters
        this.resetEnterpriseFilters();
    }
 
 
    resetEnterpriseIdentification() {
        const enterpriseIdentification = this.root_element.querySelector('#enterpriseIdentification');

        // Close marker details popup if open
        this.closeMarkerDetailsPopup();

        if (enterpriseIdentification) enterpriseIdentification.checked = false;
        this.filterState.enterprise_identification = false;


        // Clear enterprise identification data and re-render combined markers
        this.enterpriseIdentificationData = [];
        this.renderCombinedMarkers();
    }
 
 
    resetEnterpriseFilters() {
        this.filterState.status_ent = [];
        const multiSelectEntStatus = this.root_element.querySelector('#multiSelectEntStatus');
        if (multiSelectEntStatus) multiSelectEntStatus.value = "";
 
 
        const entStatusContainer = this.root_element.querySelector("#multiselect-entstatus-container");
        if (entStatusContainer) entStatusContainer.innerHTML = "";
 
 
        this.filterState.tax_payer = [];
        const multiSelectTaxpayer = this.root_element.querySelector('#multiSelectTaxpayer');
        if (multiSelectTaxpayer) multiSelectTaxpayer.value = "";
 
 
        const taxpayerContainer = this.root_element.querySelector("#multiselect-taxpayer-container");
        if (taxpayerContainer) taxpayerContainer.innerHTML = "";
 
 
        // Disable the filter dropdowns
        if (multiSelectEntStatus) multiSelectEntStatus.disabled = true;
        if (multiSelectTaxpayer) multiSelectTaxpayer.disabled = true;
    }
 
 
    resetParcel() {
        this.filterState.parcels = [];


        const multiSelectParcel = this.root_element.querySelector('#multiSelectParcel');


        if (multiSelectParcel) multiSelectParcel.innerHTML = '<option value="">' + __('Select Parcel') + '</option>';


        const parcelContainer = this.root_element.querySelector("#multiselect-parcel-container");


        if (parcelContainer) parcelContainer.innerHTML = "";


        this.resetEnterprise();
        this.resetEnterpriseIdentification();
        this.clearAllMarkerGroups();
    }
 
 
    resetSection() {
        this.filterState.sections = [];
        this.filterState.parcels = [];
 
 
        const multiSelectSection = this.root_element.querySelector('#multiSelectSection');
        const sectionContainer = this.root_element.querySelector("#multiselect-section-container");
 
 
        if (multiSelectSection) multiSelectSection.innerHTML = '<option value="">' + __('Select Section') + '</option>';
        if (sectionContainer) sectionContainer.innerHTML = "";
 
 
        this.resetParcel();
    }
 
 
    resetMunicipality() {
        this.filterState.municipalities = [];
        this.filterState.sections = [];
        this.filterState.parcels = [];
 
 
        const multiSelectMunicipality = this.root_element.querySelector('#multiSelectMunicipality');
        const municipalityContainer = this.root_element.querySelector("#multiselect-municipality-container");
 
 
        if (multiSelectMunicipality) multiSelectMunicipality.innerHTML = '<option value="">' + __('Select Municipality') + '</option>';
        if (municipalityContainer) municipalityContainer.innerHTML = "";
 
 
        this.resetSection();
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
                    ${__(item)} <a href="#" data-value="${item}" class="remove-item">×</a>
                </span>`;
        });
 
 
        container.querySelectorAll('.remove-item').forEach(el => {
            el.addEventListener('click', (e) => this.handleRemoveItem(e, containerSelector));
        });
    }
 
 
    handleRemoveItem(e, containerSelector) {
        console.log("Here remove item called")
        e.preventDefault();
        const value = e.target.dataset.value;
 
 
        if (containerSelector.includes('region')) {
            console.log("region")
            this.filterState.region = null;
            this.resetMunicipality();
            $("#filterRegion").val("");
            $(".selected-item").remove();
        } else if (containerSelector.includes('municipality')) {
            console.log("municipality")
            this.resetSection();
            this.filterState.municipalities = this.filterState.municipalities.filter(i => i !== value);
            this.map.flyTo(this.map.getCenter(), 13, { animate: true, duration: 1 });
        } else if (containerSelector.includes('section')) {
            console.log("section")
            this.resetParcel();
            this.filterState.sections = this.filterState.sections.filter(i => i !== value);
            this.map.flyTo(this.map.getCenter(), 15, { animate: true, duration: 1 });
        } else if (containerSelector.includes('parcel') && !containerSelector.includes('status')) {
            console.log("parcel")
            this.filterState.parcels = this.filterState.parcels.filter(i => i !== value);
            this.map.flyTo(this.map.getCenter(), 17, { animate: true, duration: 1 });
        } else if (containerSelector.includes('assigned')) {
            console.log("assigned")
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
        } else if (containerSelector.includes('economic')) {
            if (value === 'yes' || value === 'no') {
                this.filterState.economic_inactivity = this.filterState.economic_inactivity.filter(i => i !== value);


                const noActivityYes = this.root_element.querySelector('#noActivityYes');
                const noActivityNo = this.root_element.querySelector('#noActivityNo');
                if (value === 'yes' && noActivityYes) noActivityYes.checked = false;
                if (value === 'no' && noActivityNo) noActivityNo.checked = false;

                this.fetchEconomicParcels();

            }
        } else if (containerSelector.includes('taxpayer')) {
            this.filterState.tax_payer = this.filterState.tax_payer.filter(i => i !== value);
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
        if (containerSelector.includes('parcel') && !containerSelector.includes('status')) return 'parcels';
        if (containerSelector.includes('assigned')) return 'assigned';
        if (containerSelector.includes('parcel-status')) return 'parcel_status';
        if (containerSelector.includes('entstatus')) return 'status_ent';
        if (containerSelector.includes('economic')) return 'economic_inactivity';
        if (containerSelector.includes('taxpayer')) return 'tax_payer';
        return null;
    }
 
 
    showSectionLoader() {
        const loader = this.root_element.querySelector('.section-loader');
        if (loader) loader.classList.remove('hidden');
    }
 
 
    hideSectionLoader() {
        const loader = this.root_element.querySelector('.section-loader');
        if (loader) loader.classList.add('hidden');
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
 
 
    setCardValues(value) {
        this.showSectionLoader();
        let argsToSend = (value > 0) ? this.filterState : { default: true };
 
 
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_filtered_data",
            args: argsToSend,
            callback: (r) => {
                if (r.message) {
                    const data = r.message;
                    $(".total-parcel").text(data.total_parcels || 0);
                    $(".parcel-visited").text(data.visited_parcels || 0);
                    $(".enterprise-survey").text(data.ent_listed || 0);
                    $(".enterprise-control").text(data.ent_inspeted || 0);
                    $(".enterprise-identification").text(data.ent_idn || 0);
                } else {
                    $(".total-parcel").text(0);
                    $(".parcel-visited").text(0);
                }
                this.hideSectionLoader();
            },
            error: () => {
                this.hideSectionLoader();
            }
        });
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
 
 
    // ============================================================================
    // EVENT LISTENERS
    // ============================================================================
    initEventListeners() {

        this.initToggleFiltersButton();
        this.initRegionFilter();
        this.initMunicipalityFilter();
        this.initSectionFilter();
        this.initParcelFilter();
        this.initParcelStatusFilter();
        this.initAssignedFilter();
        this.initEntStatusFilter();
        this.initTaxPayerFilter();
        this.initEconomicInactivityFilter();
        this.initActivityFilter();
        this.initDateFilters();
        this.initRefreshButtons();
        this.initApplyResetButtons();
    }

 
 
    initToggleFiltersButton() {
        const toggleBtn = this.root_element.querySelector("#toggleFiltersBtn");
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
    }
 
 
    initRegionFilter() {
        const filterRegionElement = this.root_element.querySelector('#filterRegion');
        if (filterRegionElement) {
            filterRegionElement.addEventListener('change', (e) => {
                this.filterState.region = e.target.value || null;
                this.enableApplyResetButtons();
                this.resetMunicipality();

                // Reset all cadastral layer filters when region changes
                this.resetAllCadastralLayerFilters();
                this.removeCadastralLayers();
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
                    this.resetParcel();
 
 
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
 
 
    initParcelFilter() {
    const multiSelectParcel = this.root_element.querySelector('#multiSelectParcel');
    if (multiSelectParcel) {
        multiSelectParcel.addEventListener('change', (e) => {
            const value = e.target.value;

            if (value === "all_parcels") {
                // EXACT SAME BEHAVIOR AS "ALL SECTIONS"
                this.filterState.parcels = [...this.full_parcels]; // Add ALL parcels to filter
                this.renderSelectedItems("#multiselect-parcel-container", this.filterState.parcels);

                // Optional: zoom out a bit to show context
                this.map.flyTo(this.map.getCenter(), 16, { animate: true, duration: 1 });

            } else if (value) {
                // Normal individual parcel
                const parts = value.split(':');
                const mun = parts[0];
                const sec = parts[1];
                const par = parts[2];

                if (!this.filterState.parcels.includes(value)) {
                    this.filterState.parcels.push(value);
                    this.renderSelectedItems("#multiselect-parcel-container", this.filterState.parcels);
                }

                // Zoom to first selected parcel
                if (this.filterState.parcels.length === 1) {
                    const parcelData = this.cacheStore.parcels[sec]?.[par];
                    if (parcelData) {
                        this.map.flyTo([parcelData.lat, parcelData.lng], 21, { animate: true, duration: 1.5 });
                    }
                } else {
                    this.map.flyTo(this.map.getCenter(), 17, { animate: true, duration: 1 });
                }
            }

            e.target.value = ""; // Reset dropdown
        });
    }
}
 
 
    initParcelStatusFilter() {
        const parcelStatusSelect = this.root_element.querySelector('#multiSelectParcelStatus');
        if (parcelStatusSelect) {
            parcelStatusSelect.addEventListener('change', (e) => {
                const value = e.target.value;
                if (value && !this.filterState.parcel_status.includes(value)) {
                    // Reset other parcel layer filters (mutual exclusivity)
                    this.resetAssignedFilter();
                    this.resetEconomicInactivity();


                    this.filterState.parcel_status.push(value);
                    this.renderSelectedItems("#multiselect-parcel-status-container", this.filterState.parcel_status);
                }
                e.target.value = "";
                this.fetchStatusParcels();
            });
        }
    }
 
 
    initAssignedFilter() {
        const assignedSelect = this.root_element.querySelector('#multiSelectAssigned');
        if (assignedSelect) {
            assignedSelect.addEventListener('change', (e) => {
                const value = e.target.value;
                if (value && !this.filterState.assigned.includes(value)) {
                    // Reset other parcel layer filters (mutual exclusivity)
                    this.resetParcelStatusFilter();
                    this.resetEconomicInactivity();


                    this.filterState.assigned.push(value);
                    this.renderSelectedItems("#multiselect-assigned-container", this.filterState.assigned);
                }
                e.target.value = "";
                this.fetchAssignedParcels();
            });
        }
    }
 
 
    initEntStatusFilter() {
        const entStatusSelect = this.root_element.querySelector('#multiSelectEntStatus');
        if (entStatusSelect) {
            entStatusSelect.addEventListener('change', (e) => {
                const value = e.target.value;
                if (value && !this.filterState.status_ent.includes(value)) {
                    this.filterState.status_ent.push(value);
                    this.renderSelectedItems("#multiselect-entstatus-container", this.filterState.status_ent);
 
 
                    // Re-fetch enterprise markers with updated filter
                    if (this.filterState.enterprise) {
                        this.fetchEnterpriseMarkers();
                    }
                }
                e.target.value = "";
            });
        }
    }
 
 
    initTaxPayerFilter() {
        const taxPayerSelect = this.root_element.querySelector('#multiSelectTaxpayer');
        if (taxPayerSelect) {
            taxPayerSelect.addEventListener('change', (e) => {
                const value = e.target.value;
                if (value && !this.filterState.tax_payer.includes(value)) {
                    this.filterState.tax_payer.push(value);
                    this.renderSelectedItems("#multiselect-taxpayer-container", this.filterState.tax_payer);
 
 
                    // Re-fetch enterprise markers with updated filter
                    if (this.filterState.enterprise) {
                        this.fetchEnterpriseMarkers();
                    }
                }
                e.target.value = "";
            });
        }
    }
 
 
    initEconomicInactivityFilter() {
        const noActivityYes = this.root_element.querySelector('#noActivityYes');
        const noActivityNo = this.root_element.querySelector('#noActivityNo');


        const updateEconomicInactivity = () => {
            // Reset other parcel layer filters (mutual exclusivity)
            this.resetAssignedFilter();
            this.resetParcelStatusFilter();


            let selected = [];
            if (noActivityYes && noActivityYes.checked) selected.push('Yes');
            if (noActivityNo && noActivityNo.checked) selected.push('No');


            this.filterState.economic_inactivity = selected;
            this.fetchEconomicParcels();
        };


        if (noActivityYes) noActivityYes.addEventListener('change', updateEconomicInactivity);
        if (noActivityNo) noActivityNo.addEventListener('change', updateEconomicInactivity);
    }
 
 
    initActivityFilter() {
        const enterpriseIdentification = this.root_element.querySelector('#enterpriseIdentification');
        const enterpriseControl = this.root_element.querySelector('#enterpriseControl');
        const multiSelectEntStatus = this.root_element.querySelector('#multiSelectEntStatus');
        const multiSelectTaxpayer = this.root_element.querySelector('#multiSelectTaxpayer');
 
 
        if (enterpriseControl) {
            enterpriseControl.addEventListener('change', (e) => {
                this.filterState.enterprise = e.target.checked;
 
 
                if (e.target.checked) {
                    // Enable filters
                    if (multiSelectEntStatus) multiSelectEntStatus.disabled = false;
                    if (multiSelectTaxpayer) multiSelectTaxpayer.disabled = false;
 
 
                    // Set default tax payer to "Legal entity" if none selected
                    if (this.filterState.tax_payer.length === 0) {
                        this.filterState.tax_payer = ["Personne morale"];
                        this.renderSelectedItems("#multiselect-taxpayer-container", this.filterState.tax_payer);
                    }
 
 
                    // Fetch markers
                    this.fetchEnterpriseMarkers();
                } else {
                    // Disable and reset filters
                    this.resetEnterprise();
                }
            });
        }
 
 
        if (enterpriseIdentification) {
            enterpriseIdentification.addEventListener('change', (e) => {
                this.filterState.enterprise_identification = e.target.checked;
 
 
                if (e.target.checked) {
                    // Fetch markers
                    this.fetchEnterpriseIdentificationMarkers();
                } else {
                    // Remove markers
                    this.resetEnterpriseIdentification();
                }
            });
        }
 
 
        // Initially disable the filter dropdowns
        if (multiSelectEntStatus) multiSelectEntStatus.disabled = true;
        if (multiSelectTaxpayer) multiSelectTaxpayer.disabled = true;
    }
 
 
    initDateFilters() {
        const startDate = this.root_element.querySelector('#start-date');
        const endDate = this.root_element.querySelector('#end-date');
 
 
        const updateFilterDates = () => {
            this.filterState.start_date = startDate.value;
            this.filterState.end_date = endDate.value;
        };
 
 
        if (startDate) startDate.addEventListener('change', updateFilterDates);
        if (endDate) endDate.addEventListener('change', updateFilterDates);
    }
 
 
    initRefreshButtons() {
        this.initSectionRefreshButton();
        this.initParcelRefreshButton();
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
 
 
                let tablebody = `<option value="">Select Section</option><option value="all_sections">All Sections</option>`;
                let completedCalls = 0;
                this.full_section = [];
 
 
                if (selectedValues.length > 0) {
                    selectedValues.forEach(municipality => {
                        frappe.call({
                            method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality',
                            args: { municipality: municipality },
                            callback: (r) => {
                                if (r.message) {
                                    r.message.forEach(item => {
                                        const value = `${municipality}:${item}`;
                                        tablebody += `<option value="${value}">${item}</option>`;
                                        this.full_section.push(value);
                                    });
                                }
                                completedCalls++;
 
 
                                if (completedCalls === selectedValues.length) {
                                    const selectElement = this.root_element.querySelector('#multiSelectSection');
                                    if (selectElement) selectElement.innerHTML = tablebody;
 
 
                                    refreshSectionButton.style.display = 'block';
                                    const loader = selectBox.querySelector('.spinner-border');
                                    if (loader) loader.remove();
                                }
                            }
                        });
                    });
                } else {
                    const selectElement = this.root_element.querySelector('#multiSelectSection');
                    if (selectElement) selectElement.innerHTML = tablebody;
 
 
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
            const selectBoxParcel = this.root_element.querySelectorAll('.select-box')[1];
            const loaderHTML = `<div class="spinner-border text-primary ms-2" role="status" style="width: 1.2rem; height: 1.2rem;">
                <span class="sr-only">Loading...</span>
            </div>`;
            selectBoxParcel.insertAdjacentHTML('beforeend', loaderHTML);

            let selectedValues = [];
            this.root_element.querySelectorAll('#multiselect-section-container .selected-item a').forEach(item => {
                selectedValues.push(item.dataset.value);
            });

            // Start with "All Parcels" + default option
            let tablebody = `<option value="">Select Parcel</option><option value="all_parcels">All Parcels</option>`;
            let completedCalls = 0;
            this.full_parcels = []; // We'll store all parcel keys here

            if (selectedValues.length > 0) {
                selectedValues.forEach(sectionValue => {
                    const parts = sectionValue.split(':');
                    const municipality = parts[0];
                    const section = parts[1];

                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section',
                        args: { municipality: municipality, section: section },
                        callback: (r) => {
                            if (r.message) {
                                r.message.forEach(item => {
                                    const fullValue = `${municipality}:${section}:${item}`;
                                    tablebody += `<option value="${fullValue}">${section}: ${item}</option>`;
                                    this.full_parcels.push(fullValue); // Collect all for "All Parcels"
                                });
                            }
                            completedCalls++;

                            if (completedCalls === selectedValues.length) {
                                const selectElement = this.root_element.querySelector('#multiSelectParcel');
                                if (selectElement) selectElement.innerHTML = tablebody;

                                refreshParcelButton.style.display = 'block';
                                const loader = selectBoxParcel.querySelector('.spinner-border');
                                if (loader) loader.remove();
                            }
                        }
                    });
                });
            } else {
                const selectElement = this.root_element.querySelector('#multiSelectParcel');
                if (selectElement) selectElement.innerHTML = tablebody;

                refreshParcelButton.style.display = 'block';
                const loader = selectBoxParcel.querySelector('.spinner-border');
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
                this.resetMunicipality();
                // Reset all cadastral layer filters when resetting all filters
                this.resetAllCadastralLayerFilters();
                $("#filterRegion").val("");
                $(".selected-item").remove();
                this.setMonthStartEndDates();
                this.setCardValues(0);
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
 }
 
 
 
 