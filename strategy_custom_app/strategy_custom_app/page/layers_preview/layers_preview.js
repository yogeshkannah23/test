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
                let style = `<style>
                    table {
                        width: 100%;
                        border-collapse: collapse;
                        margin: 20px 0;
                        font-size: 18px;
                        text-align: left;
                    }

                    th, td {
                        padding: 12px 15px;
                        border: 1px solid #ddd;
                    }

                    thead tr {
                        background-color: #f2f2f2;
                    }

                    tbody tr:nth-child(even) {
                        background-color: #f9f9f9;
                    }

                    tbody tr:hover {
                        background-color: #f1f1f1;
                    }

                    th {
                        background-color: #171717;
                        color: white;
                        
                    }

                    td a {
                        color: #3498db;
                        text-decoration: none;
                    }

                    td a:hover {
                        text-decoration: underline;
                    }
                </style>`

                let layers_html = style + '<table><thead><tr><th>Layer Name</th><th>URL</th></tr></thead><tbody>';
                
                layers.forEach(layer => {
                    layers_html += `<tr>
                                        <td>${layer.name}</td>
                                        <td><a href="${layer.href}" target="_blank">Click here</a></td>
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
