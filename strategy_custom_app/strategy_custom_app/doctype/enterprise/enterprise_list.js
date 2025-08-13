
frappe.listview_settings['Enterprise'] = {
     onload(listview) {
          add_custom_button_for_export_enterprise(listview)
          hide_menu()
     }
}

function add_custom_button_for_export_enterprise(listview) {
    listview.page.add_inner_button(__('Export GeoJSON Data'), function() {
        let filters = listview.filter_area.get();  

        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.enterprise.enterprise.export_enterprise_geojson",
            args: { filters: filters },
            freeze: true,
            callback: function(r) {
                if (r.message) {
                    const blob = new Blob([JSON.stringify(r.message, null, 2)], { type: "application/geo+json" });
                    const url = URL.createObjectURL(blob);

                    const a = document.createElement("a");
                    a.href = url;
                    a.download = "enterprise_data.geojson";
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


hide_menu = () =>{
     if (!check_admin_user()){
         $('.menu-btn-group').css({
             'display': 'none'
         })
         $('[data-label="Ajouter Entreprise"]').css({
          'display': 'none'
         })
         $('[data-label="Add Enterprise"]').css({
          'display': 'none'
         })
     }
 }
 
 check_admin_user = () => {
     return frappe.user_roles.includes('Survey Admin') || frappe.session.user == 'Administrator'
 }