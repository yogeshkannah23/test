frappe.listview_settings['Cadastral Parcel'] = {
    onload: function(listview) {
        if (frappe.user_roles && frappe.user_roles.includes('Administrator')){
            listview.page.add_menu_item(__('Bulk Update Multi-Select'), function() {
                let selected_docs = listview.get_checked_items();
                if (selected_docs.length > 0) {
                    frappe.prompt([{
                        fieldtype: 'Table MultiSelect',
                        label: 'SAID Chiefs',
                        fieldname: 'said_chiefs',
                        options: "Cadastral Emails"
                    }, {
                        fieldtype: 'Table MultiSelect',
                        label: 'Supervisors',
                        fieldname: 'supervisors',
                        options: "Cadastral Emails"
                    }, {
                        fieldtype: 'Table MultiSelect',
                        label: 'Investigators',
                        fieldname: 'investigators',
                        options: "Cadastral Emails"
                    }, {
                        fieldtype: 'Table MultiSelect',
                        label: 'Plate Investigators',
                        fieldname: 'plate_investigators',
                        options: "Cadastral Emails"
                    }], function(values) {
                        let args = {
                            docs: selected_docs
                        };
                        if (values.said_chiefs && values.said_chiefs.length > 0) {
                            args.said_chiefs = values.said_chiefs;
                        }
                    
                        if (values.supervisors && values.supervisors.length > 0) {
                            args.supervisors = values.supervisors;
                        }
                    
                        if (values.investigators && values.investigators.length > 0) {
                            args.investigators = values.investigators;
                        }
                    
                        if (values.plate_investigators && values.plate_investigators.length > 0) {
                            args.plate_investigators = values.plate_investigators;
                        }
                        frappe.call({
                            method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.bulk_update_multi_select',
                            args: args,
                            callback: function(r) {
                                if (r.message) {
                                    frappe.msgprint(__('Bulk update successful!'));
                                    listview.refresh();
                                }
                            }
                        });
                    });
                } else {
                    frappe.msgprint(__('Please select records to update.'));
                }
            });
        }
        
    }
};