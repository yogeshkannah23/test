frappe.listview_settings['Cadastral Parcel'] = {
    async onload(listview) {
        const roles = ["SAID Chief", "Supervisor", "Investigator Assessment Agent", "Investigator"];
        const userLists = {};

        for (const role of roles) {
            userLists[role] = await get_user_list(role);
        }
        if (frappe.user_roles && frappe.user_roles.includes('Survey Admin')){
            listview.page.add_menu_item(__('Bulk Update Multi-Select'), function() {
                let selected_docs = listview.get_checked_items();
                if (selected_docs.length > 0) {
                    frappe.prompt([{
                        fieldtype: 'Table MultiSelect',
                        label: 'SAID Chiefs',
                        fieldname: 'said_chiefs',
                        options: "Cadastral Emails",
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
        cur_list.page.menu.find('[data-label="Bulk%20Update%20Multi-Select"]').on('click', function() {
            setTimeout(function() {
                let dialog = frappe.ui.open_dialogs[0];
                if (dialog && dialog.fields_dict) {
                    dialog.fields_dict['said_chiefs'].get_query = function() {
                        return {
                            filters: {
                                name: ["IN", userLists["SAID Chief"]],
                            }
                        };
                    };
                    dialog.fields_dict['supervisors'].get_query = function() {
                        return {
                            filters: {
                                name: ["IN", userLists["Supervisor"]],
                            }
                        };
                    };
                    dialog.fields_dict['investigators'].get_query = function() {
                        return {
                            filters: {
                                name: ["IN", userLists["Investigator"]],
                            }
                        };
                    };
                    dialog.fields_dict['plate_investigators'].get_query = function() {
                        return {
                            filters: {
                                name: ["IN", userLists["Investigator Assessment Agent"]],
                            }
                        };
                    };
                }
            }, 500);
        });
    }
};



function get_user_list(role) {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_user_list_based_on_role",
            args: { role_name: role },
            callback: function(r) {
                if (r.message) {
                    resolve(r.message);
                } else {
                    reject("No data found");
                }
            },
            error: function(err) {
                reject(err);
            }
        });
    });
}
