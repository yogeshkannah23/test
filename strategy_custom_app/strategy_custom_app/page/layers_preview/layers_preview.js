frappe.pages['layers-preview'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Layers Preview',
		single_column: true
	});

    let $layers_container = $(`
        <div class="layers-list">
            <ul id="layers"></ul>
        </div>
    `);
    page.main.append($layers_container);

    frappe.call({
        method: 'strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_layers',
        callback: function(response) {
            if (response && response.message) {
                let layers = response.message;

                let layers_html = '<table><thead><tr><th>Layer Name</th><th>URL</th></tr></thead><tbody>';
                
                layers.forEach(layer => {
                    layers_html += `<tr>
                                        <td>${layer.name}</td>
                                        <td><a class="redirect_link" onclick="window.open('/app/geoserver-layer/${layer.href}', '_blank', 'noopener noreferrer')">Click here</a></td>
                                    </tr>`;
                });
            
                layers_html += '</tbody></table>'; // Close the table
            
                $('#layers').html(layers_html);
            } else {
                $('#layers').html('<p>No layers found.</p>');
            }            
        }
    });
}
