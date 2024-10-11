frappe.pages['geoserver-layer'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'GeoServer Layer',
        single_column: true
    });

    // $(wrapper).find('.page-content').html(`
    //     <div id="map"></div>
    // `);
    $(frappe.render_template("geoserver_layer"), {}).appendTo(page.main);

    const urlParams = new URLSearchParams(window.location.search);
    const fullLayer = urlParams.get('layer');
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
