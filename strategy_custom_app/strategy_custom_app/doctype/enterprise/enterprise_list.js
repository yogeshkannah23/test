
frappe.listview_settings['Enterprise'] = {
    onload(listview) {
        add_menu_item_for_export_enterprise(listview);
        add_menu_attach_cadastral_parcel(listview);
        hide_menu();
    }
}

function add_menu_item_for_export_enterprise(listview) {
    listview.page.add_menu_item(__('Export Enterprise GeoJSON'), function() {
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
function add_menu_attach_cadastral_parcel(listview) {
    listview.page.add_action_item(__('{0}/{1}', [__('Attach'), __('Detach')]), function() {
        handle_attach_detach(listview);
    });
}

function handle_attach_detach(listview) {

    let selected_items = listview.get_checked_items();
    
    if (selected_items.length === 0) {
        frappe.msgprint(__('Please select at least one Enterprise'));
        return;
    }
    
    // Create dialog with selected Enterprise records
    let dialog = new frappe.ui.Dialog({
        title: __('Attach/Detach Associated Survey Number'),
        fields: [
            {
                fieldname: 'action_type',
                label: __('Action'),
                fieldtype: 'Select',
                options: [
                    { value: 'attach', label: __('Attach') },
                    { value: 'detach', label: __('Detach') }
                ],
                reqd: 1,
                onchange: function() {
                    let action = dialog.get_value('action_type');
                    if (action === 'attach') {   // lowercase value
                        dialog.get_field('cadastral_parcel').toggle(true);
                        dialog.get_field('cadastral_parcel').df.reqd = 1;
                    } else {
                        dialog.get_field('cadastral_parcel').toggle(false);
                        dialog.get_field('cadastral_parcel').df.reqd = 0;
                        dialog.set_value('cadastral_parcel', null);
                    }
                    dialog.refresh();
                }
            },
            {
                fieldname: "cadastral_parcel",
                fieldtype: "Link",
                label: __("Cadastral Parcel"),
                options: "Cadastral Parcel",
                reqd:0,
                hidden:1,
                get_query: () => {
                    return {
                        query: "strategy_custom_app.strategy_custom_app.doctype.enterprise.enterprise.search_cadastral_parcel"
                    };
                }
            },
            {
                fieldname: 'selected_enterprises',
                label: __('Selected Enterprises'),
                fieldtype: 'HTML'
            }
        ],
        primary_action_label: __('Execute'),
        primary_action: function(values) {
            execute_attach_detach(values, selected_items, dialog, listview);
        }
    });
    
    // Display selected Enterprise records in HTML
    let selected_html = '<div class="table-responsive">';
    selected_html += '<table class="table table-bordered">';
    selected_html += `<thead>
                        <tr>
                            <th>${__('ID')}</th>
                            <th>${__('Cadastral Parent')}</th>
                            <th>${__('Cadastral Parcel')}</th>
                        </tr>
                    </thead><tbody>`;

    selected_items.forEach(function(item) {
        selected_html += `<tr>
            <td>${item.name}</td>
            <td>${item.cadastral_parent || ''}</td>
            <td>${item.cadastral_parcel || ''}</td>
        </tr>`;
    });
    
    selected_html += '</tbody></table></div>';
    
    dialog.fields_dict.selected_enterprises.$wrapper.html(selected_html);
    
    dialog.show();
}

function execute_attach_detach(values, selected_items, dialog, listview) {
    let action = values.action_type;
    let cadastral_parcel = values.cadastral_parcel;
    
    if (action === 'attach' && !cadastral_parcel) {
        frappe.msgprint(__('Please select a Cadastral Parcel for attachment'));
        return;
    }

    let enterprise_names = selected_items.map(item => item.name);
    
    frappe.call({
        method: 'strategy_custom_app.strategy_custom_app.doctype.enterprise.enterprise.process_enterprise_attachment', // Replace with your server method
        args: {
            'enterprise_names': enterprise_names,
            'action': action === 'attach' ? 'Attach' : 'Detach',
            'cadastral_parcel': cadastral_parcel
        },
        callback: function(response) {
            if (response.message) {
                frappe.show_alert({
                    message: action === 'attach'
                        ? __('Associated Survey Number attached successfully')
                        : __('Associated Survey Number detached successfully'),
                    indicator: 'green'
                });
        
                dialog.hide();
                listview.refresh();
            }
        }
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