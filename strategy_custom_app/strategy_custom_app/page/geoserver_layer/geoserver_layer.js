frappe.pages['geoserver-layer'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'GeoServer Layer',
        single_column: true
    });

    $(frappe.render_template("geoserver_layer"), {}).appendTo(page.main);

    frappe.require('https://unpkg.com/leaflet/dist/leaflet.css', function() {
        frappe.require('https://unpkg.com/leaflet/dist/leaflet.js', function() {
            initializeMap(page);
        });
    });

    function initializeMap(page) {
    const currentUrl = window.location.href;
    const fullLayer = decodeURIComponent(currentUrl.split('/').pop())
    const [workspace, layer_name] = fullLayer.split(':');

    var map = L.map('map').setView([5.300, -3.950], 14);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    L.tileLayer.wms(`https://geoserver.groupstrategy7.com/geoserver/${workspace}/wms`, {
        layers: fullLayer,
        format: 'image/png',
        transparent: true,
        version: '1.1.0',
        attribution: "GeoServer WMS"
    }).addTo(map);
    }
    
}
