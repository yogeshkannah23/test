frappe.pages['geoserver-layer'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'GeoServer Layer',
        single_column: true
    });

    
    $(wrapper).find('.layout-main-section').append('<div id="mapDiv" style="height: 500px;"></div>');

    $(document).ready(function() {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_env",
            callback: function(r){
                if (r.message){
                    const currentUrl = window.location.href;
                    const fullLayer = decodeURIComponent(currentUrl.split('/').pop())
                    const [workspace, layer_name] = fullLayer.split(':');
                    var map = L.map('mapDiv').setView([5.300, -3.950], 14);

                    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                        maxZoom: 19,
                        attribution: '© OpenStreetMap contributors'
                    }).addTo(map);

                    L.tileLayer.wms(`${r.message['url']}/geoserver/${workspace}/wms`, {
                        layers: fullLayer,
                        format: 'image/png',
                        transparent: true,
                        version: '1.1.0',
                        attribution: "GeoServer WMS"
                    }).addTo(map);
                }
            }
        })
		
    });
    
}
