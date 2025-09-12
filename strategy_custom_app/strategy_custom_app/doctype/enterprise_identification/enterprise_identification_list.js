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
        add_menu_attach_cadastral_parcel_identification(listview);
    }
};
function add_menu_attach_cadastral_parcel_identification(listview) {
    listview.page.add_action_item(__('{0}/{1}', [__('Attach'), __('Detach')]), function() {
        handle_attach_detach_identification(listview);
    });
}

function handle_attach_detach_identification(listview) {
    let selected_items = listview.get_checked_items();
    
    if (selected_items.length === 0) {
        frappe.msgprint(__('Please select at least one Enterprise Identification'));
        return;
    }
    
    let dialog = new frappe.ui.Dialog({
        title: __('Attach/Detach Cadastral Parcel'),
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
                reqd: 0,
                hidden: 1,
                get_query: () => {
                    return {
                        query: "strategy_custom_app.strategy_custom_app.doctype.enterprise.enterprise.search_cadastral_parcel"
                    };
                }
            },
            {
                fieldname: 'selected_identifications',
                label: __('Selected Enterprise Identifications'),
                fieldtype: 'HTML'
            }
        ],
        primary_action_label: __('Execute'),
        primary_action: function(values) {
            execute_attach_detach_identification(values, selected_items, dialog, listview);
        }
    });
    
    // Display selected records
    let identification_names = selected_items.map(item => item.name);

    frappe.call({
        method: "strategy_custom_app.strategy_custom_app.doctype.enterprise_identification.enterprise_identification.get_cadastral_parents",
        args: { identification_names },
        callback: function(r) {
            if (r.message) {
                let selected_html = '<div class="table-responsive">';
                selected_html += '<table class="table table-bordered">';
                selected_html += `<thead>
                                    <tr>
                                        <th>${__('ID')}</th>
                                        <th>${__('Cadastral Parent')}</th>
                                        <th>${__('Cadastral Parcel')}</th>
                                    </tr>
                                  </thead><tbody>`;
                
                r.message.forEach(function(item) {
                    selected_html += `<tr>
                        <td>${item.name}</td>
                        <td>${item.cadastral_parent || ''}</td>
                        <td>${item.cadastral_parcel || ''}</td>
                    </tr>`;
                });

                selected_html += '</tbody></table></div>';

                dialog.fields_dict.selected_identifications.$wrapper.html(selected_html);
                dialog.show();
            }
        }
    });
}

function execute_attach_detach_identification(values, selected_items, dialog, listview) {
    let action = values.action_type;
    let cadastral_parcel = values.cadastral_parcel;
    
    if (action === 'attach' && !cadastral_parcel) {
        frappe.msgprint(__('Please select a Cadastral Parcel for attachment'));
        return;
    }

    let identification_names = selected_items.map(item => item.name);
    
    frappe.call({
        method: 'strategy_custom_app.strategy_custom_app.doctype.enterprise_identification.enterprise_identification.process_enterprise_identification_attachment',
        args: {
            'identification_names': identification_names,
            'action': action === 'attach' ? 'Attach' : 'Detach',
            'cadastral_parcel': cadastral_parcel
        },
        callback: function(response) {
            if (response.message) {
                frappe.show_alert({
                    message: action === 'attach'
                        ? __('Cadastral Parcel attached successfully')
                        : __('Cadastral Parcel detached successfully'),
                    indicator: 'green'
                });
        
                dialog.hide();
                listview.refresh();
            }
        }
    });
}
