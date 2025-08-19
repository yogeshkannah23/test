frappe.listview_settings['Enterprise Identification'] = {
    onload(listview) {
        listview.page.add_menu_item(__('Export Identification GeoJSON'), function() {
            let filters = listview.filter_area.get(); 

            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.doctype.enterprise_identification.enterprise_identification.export_enterprise_identification_geojson",
                args: { filters: filters },
                freeze: true,
                callback: function(r) {
                    if (r.message) {
                        const blob = new Blob([JSON.stringify(r.message, null, 2)], { type: "application/geo+json" });
                        const url = URL.createObjectURL(blob);

                        const a = document.createElement("a");
                        a.href = url;
                        a.download = "enterprise_identification.geojson";
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);

                        URL.revokeObjectURL(url);
                    } else {
                        frappe.msgprint(__('No data found.'));
                    }
                }
            });
        });
    }
};
