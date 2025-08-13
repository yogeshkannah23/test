frappe.listview_settings['Cadastral Parcel'] = {
    refresh: function (listview) {
        $(".list-row-container .list-row").each(function (i, obj) {
            let link = $(obj).find("a.ellipsis[data-doctype='Cadastral Parcel']");
    
            let filterElement = $(obj).find("[data-filter^='assigned,=']");
    
            if (filterElement.length > 0 && link.length > 0) {
                let filterValue = filterElement.attr("data-filter");
    
                if (filterValue.includes("Yes")) {
                    link.css("color", "#FF3C00");
                }
            }
        });
    },
    
    
    

    async onload(listview) {
        add_custom_button_for_create_cadastrals(listview)
        hide_menu()
        const roles = ["SAID Chief", "Supervisor", "Investigator Assessment Agent", "Investigator"];
        const userLists = {};

        for (const role of roles) {
            userLists[role] = await get_user_list(role);
        }

        let filters = listview.filter_area.get();

        let filter_map = {};
        filters.forEach(filter => {
            filter_map[filter[1]] = filter[3]; 
        });

        frappe.call({
            method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_count',
            args: { 'filters': filters },
            async: true,
            callback: function (r) {
                if (r.message) {
                    let unassigned_parcel_count = r.message['unassigned_parcel_count'];
                    let filtered_parcel_count = r.message['filter_parcel_count'];
        
                    if (frappe.user_roles && frappe.user_roles.includes('Survey Admin')) {
                        listview.page.add_menu_item(__('Mass assignment of investigations to a team'), function () {
                            let selected_docs = listview.get_checked_items();
                            let sort_by = listview.sort_by;
                            let sort_order = listview.sort_order;
                            if (filters.length >= 0) {
                                let prompt_fields = [
                                    {
                                        fieldname: "region",
                                        fieldtype: "Link",
                                        label: __("Region"),
                                        options: "Region",
                                        reqd: 1
                                    },
                                    {
                                        fieldname: "municipality",
                                        fieldtype: "Select",
                                        label: __("Municipality"),
                                        options: [],
                                    },
                                    {
                                        fieldname: "section",
                                        fieldtype: "Select",
                                        label: __("Section"),
                                        options: [],
                                    },
                                    {
                                        fieldname: "total_number_parcel",
                                        fieldtype: "Int",
                                        label: __("Total Number Parcel"),
                                        default: filtered_parcel_count,
                                        read_only: 1
                                    },
                                    {
                                        fieldname: "unassigned_parcel",
                                        fieldtype: "Int",
                                        label: __("Unassigned Parcel"),
                                        default: unassigned_parcel_count,
                                        read_only: 1
                                    },
                                    {
                                        fieldname: "start_plot_number",
                                        fieldtype: "Int",
                                        label: __("Start Plot Number"),
                                    },
                                    {
                                        fieldname: "end_plot_number",
                                        fieldtype: "Int",
                                        label: __("End Plot Number"),
                                    },
                                    {fieldtype: "Column Break"},
                                    {
                                        fieldtype: 'Table MultiSelect',
                                        label: 'SAID Chiefs',
                                        fieldname: 'said_chiefs',
                                        options: "Cadastral Emails",
                                    },
                                    {
                                        fieldtype: 'Table MultiSelect',
                                        label: 'Supervisors',
                                        fieldname: 'supervisors',
                                        options: "Cadastral Emails"
                                    },
                                    {
                                        fieldtype: 'Table MultiSelect',
                                        label: 'Tax Agent Investigators',
                                        fieldname: 'plate_investigators',
                                        options: "Cadastral Emails"
                                    },
                                    {
                                        fieldtype: 'Table MultiSelect',
                                        label: 'Investigators',
                                        fieldname: 'investigators',
                                        options: "Cadastral Emails"
                                    },
                                    {fieldtype: "Section Break"},
                                
                                    {
                                        fieldname: "column_small_gap",
                                        fieldtype: "Column Break"
                                    },
                                    
                                    {fieldtype: "Section Break"},


                                    {
                                        fieldname: "column_right",
                                        fieldtype: "Column Break"
                                    },

                                    {
                                        fieldname: "column_small_gap",
                                        fieldtype: "Column Break"
                                    }
                                    
                                ];
                                
                                
        
                                let dialog = new frappe.ui.Dialog({
                                    title: __('Mass Assignment'),
                                    fields: prompt_fields,
                                    primary_action_label: __('Submit'),
                                    primary_action(values) {
                                        let updated_filters = [];
                                    
                                        if (values.region) {
                                            updated_filters.push(["Cadastral Parcel", "region", "=", values.region]);
                                        }
                                        if (values.municipality) {
                                            updated_filters.push(["Cadastral Parcel", "municipality", "=", values.municipality]);
                                        }
                                        if (values.section) {
                                            updated_filters.push(["Cadastral Parcel", "section", "=", values.section]);
                                        }
                                    
                                        let args = {
                                            filters: updated_filters,
                                            sort_by: sort_by,
                                            sort_order: sort_order
                                        };
                                    
                                        if (values.start_plot_number) {
                                            args.start_plot_number = values.start_plot_number;
                                        }
                                        if (values.end_plot_number) {
                                            args.end_plot_number = values.end_plot_number;
                                        }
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
                                            freeze: true,
                                            callback: function (r) {
                                                if (r.message) {
                                                    listview.refresh();
                                                    dialog.hide();
                                                }
                                            }
                                        });
                                    }
                                    
                                });

                                function refresh_parcel_counts() {
                                    const region = dialog.get_value("region");
                                    const municipality = dialog.get_value("municipality");
                                    const section = dialog.get_value("section");
                                    let updated_filters = [...filters];  

                                    updated_filters = updated_filters.filter(f =>
                                        !["region", "municipality", "section"].includes(f[1])
                                    );
                                
                                    if (region) {
                                        updated_filters.push(["Cadastral Parcel", "region", "=", region]);
                                    }
                                    if (municipality) {
                                        updated_filters.push(["Cadastral Parcel", "municipality", "=", municipality]);
                                    }
                                    if (section) {
                                        updated_filters.push(["Cadastral Parcel", "section", "=", section]);
                                    }
                                
                                    frappe.call({
                                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_count',
                                        args: { filters: updated_filters },
                                        freeze: true,
                                        callback: function (r) {
                                            if (r.message) {
                                                dialog.set_value('unassigned_parcel', r.message.unassigned_parcel_count);
                                                dialog.set_value('total_number_parcel', r.message.filter_parcel_count);
                                            }
                                        }
                                    });
                                }
                                   
                                dialog.fields_dict.region.df.onchange = () => {
                                    const region = dialog.get_value("region");
                                    if (region) {
                                        frappe.call({
                                            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
                                            args: { region },
                                            freeze: true,
                                            callback: function (r) {
                                                if (r.message) {
                                                    dialog.set_df_property("municipality", "options", r.message);
                                                    dialog.refresh_field("municipality");
                                                    refresh_parcel_counts();
                                                }
                                            }
                                        });
                                    }
                                };
        
                                dialog.fields_dict.municipality.$wrapper.on('change', function () {
                                    const municipality = dialog.get_value("municipality");
                                    if (municipality) {
                                        frappe.call({
                                            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
                                            args: { municipality },
                                            freeze: true,
                                            callback: function (r) {
                                                if (r.message) {
                                                    dialog.set_df_property("section", "options", r.message);
                                                    dialog.fields_dict.section.refresh();
                                                    refresh_parcel_counts();
                                                }
                                            }
                                        });
                                    }
                                });

                                dialog.fields_dict.section.df.onchange = () => {
                                    refresh_parcel_counts();
                                };
                                const pre_region = filter_map["region"];
                                const pre_municipality = filter_map["municipality"];
                                const pre_section = filter_map["section"];
        
                                if (pre_region) dialog.set_value("region", pre_region);
        
                                if (pre_region && pre_municipality) {
                                    frappe.call({
                                        method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
                                        args: { region: pre_region },
                                        callback: function (r1) {
                                            if (r1.message) {
                                                dialog.set_df_property("municipality", "options", r1.message);
                                                dialog.set_value("municipality", pre_municipality);
        
                                                frappe.call({
                                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
                                                    args: { municipality: pre_municipality },
                                                    callback: function (r2) {
                                                        if (r2.message) {
                                                            dialog.set_df_property("section", "options", r2.message);
                                                            dialog.fields_dict.section.refresh();
                                                            if (pre_section && r2.message.includes(pre_section)) {
                                                                dialog.set_value("section", pre_section);
                                                            }
                                                        }
                                                    }
                                                });
                                            }
                                        }
                                    });
                                }
        
                                dialog.show();        
                            } else {
                                frappe.msgprint(__('Please select the appropriate filter to update.'));
                            }
                        });
                        listview.page.add_menu_item(__('Mass unassignment of investigations to a user'), function () {
                            let dialog = new frappe.ui.Dialog({
                                title: __('Mass Unassignment'),
                                fields: [
                                    {
                                        fieldname: "region",
                                        fieldtype: "Link",
                                        label: __("Region"),
                                        options: "Region",
                                        onchange: function () {
                                            const region = dialog.get_value("region");
                                            console.log("Region filter changed to:", region, "at", new Date().toISOString());
                                            if (region) {
                                                frappe.call({
                                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
                                                    freeze: true,
                                                    args: { region },
                                                    callback: function (r) {
                                                        if (r.message) {
                                                            dialog.set_df_property("municipality", "options", r.message);
                                                            dialog.set_value("municipality", "");
                                                            dialog.set_df_property("section", "options", []);
                                                            dialog.set_value("section", "");
                                                        }
                                                        refreshParcels();
                                                    }
                                                });
                                            } else {
                                                dialog.set_df_property("municipality", "options", []);
                                                dialog.set_value("municipality", "");
                                                dialog.set_df_property("section", "options", []);
                                                dialog.set_value("section", "");
                                                refreshParcels();
                                            }
                                        }
                                    },
                                    {
                                        fieldname: "municipality",
                                        fieldtype: "Select",
                                        label: __("Municipality"),
                                        options: [],
                                        onchange: function () {
                                            const municipality = dialog.get_value("municipality");
                                            console.log("Municipality filter changed to:", municipality, "at", new Date().toISOString());
                                            if (municipality) {
                                                frappe.call({
                                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
                                                    freeze: true,
                                                    args: { municipality },
                                                    callback: function (r) {
                                                        if (r.message) {
                                                            dialog.set_df_property("section", "options", r.message);
                                                            dialog.set_value("section", "");
                                                        }
                                                        refreshParcels();
                                                    }
                                                });
                                            } else {
                                                dialog.set_df_property("section", "options", []);
                                                dialog.set_value("section", "");
                                                refreshParcels();
                                            }
                                        }
                                    },
                                    {
                                        fieldname: "section",
                                        fieldtype: "Select",
                                        label: __("Section"),
                                        options: [],
                                        onchange: function () {
                                            console.log("Section filter changed to:", dialog.get_value("section"), "at", new Date().toISOString());
                                            refreshParcels();
                                        }
                                    },
                                    {
                                        fieldname: "user",
                                        label: __("User"),
                                        fieldtype: "Link",
                                        options: "User",
                                        reqd: 1,
                                        onchange: function () {
                                            let user = dialog.get_value("user");
                                        
                                            if (!user) {
                                                const placeholder = `<p>${__("Select a user to load parcels.")}</p>`;
                                                dialog.set_df_property("parcel_html", "options", placeholder);
                                                $(dialog.$wrapper).find('[data-fieldname="parcel_html"]').html(placeholder);
                                                console.log("User cleared, parcel list reset");
                                                return;
                                            }
                                        
                                            refreshParcels();
                                        }
                                        
                                    },
                                    {
                                        fieldtype: "Button",
                                        fieldname: "clear_filters",
                                        label: __("Clear Filters"),
                                        click: function () {
                                            dialog.set_value("region", "");
                                            dialog.set_value("municipality", "");
                                            dialog.set_value("section", "");
                                            dialog.set_value("user", "");
                                            
                                    
                                            dialog.set_df_property("municipality", "options", []);
                                            dialog.set_df_property("section", "options", []);
                                    
                                            dialog.set_df_property("parcel_html", "options", `<p>${__("Select a user to load parcels.")}</p>`);
                                            $(dialog.$wrapper).find('[data-fieldname="parcel_html"]').html(`<p>${__("Select a user to load parcels.")}</p>`);
                                    
                                            console.log("Filters cleared at", new Date().toISOString());
                                        }
                                    },
                                    {
                                        fieldname: "parcel_html",
                                        fieldtype: "HTML",
                                        label: __("Parcels"),
                                        options: `<p>${__("Select a user to load parcels.")}</p>`
                                    }
                                    
                                ],
                                primary_action_label: __('Unassign'),
                                primary_action() {
                                    let selected = [];
                                    let checkboxes = $(dialog.wrapper).find(".parcel-checkbox:checked");
                                    checkboxes.each(function () {
                                        selected.push($(this).val());
                                    });
                        
                                    if (selected.length === 0) {
                                        frappe.msgprint(__("Please select at least one parcel."));
                                        return;
                                    }
                        
                                    dialog.hide();
                        
                                    frappe.show_progress(__('Unassigning Parcels'), 0, 100, __('Unassigning selected parcels...'));
                        
                                    frappe.call({
                                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.mass_unassign_parcels',
                                        args: {
                                            user: dialog.get_value("user"),
                                            parcels: selected
                                        },
                                        freeze: true,
                                        freeze_message: __("Unassigning parcels..."),
                                        callback: function () {
                                            frappe.realtime.on("unassign_progress", function (data) {
                                                if (!data || !data.count || !data.total) return;
                        
                                                const progress = (data.count / data.total) * 100;
                                                frappe.show_progress(__('Unassigning Parcels'), progress, 100, __("{0} of {1}", [data.count, data.total]));
                        
                                                if (progress >= 100) {
                                                    frappe.hide_progress();
                                                    frappe.show_alert({ message: __("Parcels unassigned successfully."), indicator: "green" });
                                                    listview.refresh();
                                                }
                                            });
                                        }
                                    });
                                }
                            });
                            function refreshParcels() {
                                const user = dialog.get_value("user");
                                const region = dialog.get_value("region") || null;
                                const municipality = dialog.get_value("municipality") || null;
                                const section = dialog.get_value("section") || null;
                            
                                if (!user) {
                                    const placeholder = `<p style='padding: 8px;'>${__("Select a user to load parcels.")}</p>`;
                                    dialog.set_df_property("parcel_html", "options", placeholder);
                                    $(dialog.$wrapper).find('[data-fieldname="parcel_html"]').html(placeholder);
                                    return;
                                }
                            
                                frappe.call({
                                    method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_user_parcel_map',
                                    args: { user, region, municipality, section },
                                    freeze: true,
                                    freeze_message: __("Loading parcels assigned to user..."),
                                    callback: function (r) {
                                        if (!dialog.get_value("user")) {
                                            console.log("User cleared after fetch. Skipping parcel rendering.");
                                            return;
                                        }
                            
                                        const parcels = r.message || [];
                            
                                        if (parcels.length === 0) {
                                            const html = `<p style='padding: 8px;'>${__("No parcels assigned to this user with current filters.")}</p>`;
                                            dialog.set_df_property("parcel_html", "options", html);
                                            $(dialog.$wrapper).find('[data-fieldname="parcel_html"]').html(html);
                                            return;
                                        }
                            
                                        let html = `
                                        <div style="padding: 5px;">
                                            <div style="margin-bottom: 8px; font-weight: 500;">
                                            ${__("Total Assigned Parcels")}: ${parcels.length}
                                            </div>
                                            <div class="checkbox" style="margin-bottom: 10px;">
                                                <label style="font-weight: 600;">
                                                    <input type="checkbox" id="select-all-parcels" style="margin-right: 6px;">${__("Select All")}
                                                </label>
                                            </div>
                                            <div style="max-height: 250px; overflow-y: auto; border: 1px solid #ddd; border-radius: 4px; padding: 8px; background-color: #f9f9f9;">
                                    `;
                                    
                                        parcels.forEach(parcel => {
                                            html += `
                                                <div class="checkbox" style="margin-bottom: 6px; padding: 4px 6px; border-bottom: 1px solid #eee;">
                                                    <label style="display: flex; align-items: center;">
                                                        <input type="checkbox" class="parcel-checkbox" value="${parcel.name}" style="margin-right: 8px;">
                                                        <span>${parcel.name}</span>
                                                    </label>
                                                </div>
                                            `;
                                        });
                            
                                        html += `</div></div>`;
                            
                                        dialog.set_df_property("parcel_html", "options", html);
                                        $(dialog.$wrapper).find('[data-fieldname="parcel_html"]').html(html);
                            
                                        setTimeout(() => {
                                            const wrapper = $(dialog.$wrapper);
                                            wrapper.off('change.parcelCheckboxes');
                                            wrapper.on('change.parcelCheckboxes', '#select-all-parcels', function () {
                                                const checked = $(this).is(':checked');
                                                wrapper.find('.parcel-checkbox').prop('checked', checked);
                                            });
                                        }, 100);
                                    }
                                });
                            }
                        
                            dialog.show();                            
                        });
                        
                        
                    }
                }
            }
        });
        

        
        cur_list.page.menu.find('[data-label="Mass%20assignment%20of%20investigations%20to%20a%20team"]').on('click', function() {
            get_the_user_list_for_multiselect_field(userLists)
        });
        data_label = '[data-label="Affectation%20en%20masse%20d\'enqu%C3%AAtes%20%C3%A0%20une%20%C3%A9quipe"]'
        cur_list.page.menu.find(data_label).on('click', function() {
            get_the_user_list_for_multiselect_field(userLists)
        });
    }
};

function get_the_user_list_for_multiselect_field(userLists){
    setTimeout(function() {
        let dialog = frappe.ui.open_dialogs[0];

        const fieldUserListMap = {
            'said_chiefs': 'SAID Chief',
            'supervisors': 'Supervisor',
            'investigators': 'Investigator',
            'plate_investigators': 'Investigator Assessment Agent',
        }

        if (dialog && dialog.fields_dict) {
            Object.keys(fieldUserListMap).forEach(field => {
                if (dialog.fields_dict[field]) {
                    dialog.fields_dict[field].get_query = function() {
                        return {
                            filters: {
                                name: ["IN", userLists[fieldUserListMap[field]]],
                            }
                        };
                    }
                }
            })
        };
    }, 500);
}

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

function add_custom_button_for_create_cadastrals(listview){
    if (frappe.user_roles.includes('Survey Admin') || frappe.session.user == 'Administrator'){
        listview.page.add_button(__('Create Cadastral from Municipality'), () => {
        
            const dialog = new frappe.ui.Dialog({
                title: __('Create Cadastral from Municipality'),
                fields: [
                    {
                        fieldname: "region",
                        fieldtype: "Link",
                        in_list_view: 1,
                        label: __("Region"),
                        options: "Region",
                        change: function () {
                            const region = dialog.get_value("region");
                            if (region) {
                                frappe.call({
                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
                                    args: { region: region },
                                    async: true,
                                    freeze: true,
                                    callback: function (r) {
                                        if (r.message) {
                                            dialog.fields_dict["municipality"].df.options = r.message;
                                            dialog.set_df_property(
                                                "municipality",
                                                "options",
                                                r.message
                                            );
                                        }
                                    },
                                });
                            }
                        },
                    },
                    {
                        fieldname: "municipality",
                        fieldtype: "Select",
                        in_list_view: 1,
                        label: __("Municipality"),
                        options: "",
                        change: function () {
                            const municipality = dialog.get_value("municipality");
                            if (municipality) {
                                frappe.call({
                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
                                    args: { municipality: municipality },
                                    async: true,
                                    freeze: true,
                                    callback: function (r) {
                                        if (r.message) {
                                            dialog.fields_dict["section"].df.options = r.message;
                                            dialog.set_df_property(
                                                "section",
                                                "options",
                                                r.message
                                            );
                                        }
                                    },
                                });
                            }
                        },
                    },
                    {
                        fieldname: "section",
                        fieldtype: "Select",
                        in_list_view: 1,
                        label: __("Section"),
                        options: "",
                        change: function () {
                            const municipality = dialog.get_value("municipality");
                            const section = dialog.get_value("section");
                            if (section) {
                                frappe.call({
                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_lots_based_on_section",
                                    args: { 
                                        municipality: municipality,
                                        section: section 
                                    },
                                    freeze: true,
                                    async: true,
                                    callback: function (r) {
                                        if (r.message) {
                                            dialog.fields_dict["lots"].df.options = r.message;
                                            dialog.fields_dict.lots.df.fields[0].options = r.message;
                                        }
                                    },
                                });
                                frappe.call({
                                    method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_ilots_based_on_section",
                                    args: { 
                                        municipality: municipality,
                                        section: section
                                    },
                                    freeze: true,
                                    async: true,
                                    callback: function (r) {
                                        if (r.message) {
                                            dialog.fields_dict["ilots"].df.options = r.message;
                                            dialog.fields_dict.ilots.df.fields[0].options = r.message;
                                        }
                                    },
                                });
                            }
                        },
                    },
                    {
                        fieldname: "lots",
                        fieldtype: 'Table',
                        in_list_view: 1,
                        label: __("Lots"),
                        fields: [
                            {
                                fieldname: 'option',
                                label: 'Option',
                                fieldtype: 'Select',
                                options: [],
                                in_list_view: 1,
                            }
                        ]
                        
                    },
                    {
                        fieldname: "ilots",
                        fieldtype: "Table",
                        in_list_view: 1,
                        label: __("Ilots"),
                        fields: [
                            {
                                fieldname: 'option',
                                label: 'Option',
                                fieldtype: 'Select',
                                options: [],
                                in_list_view: 1,
                            }
                        ]
                    },
                    {
                        fieldname: "see_count",
                        fieldtype: "Button",
                        in_list_view: 1,
                        label: __("See Count"),
                        click: function () {
                            const municipality = dialog.get_value("municipality");
                            const section = dialog.get_value("section");
                            const lots = dialog.get_value("lots");
                            const ilots = dialog.get_value("ilots")

                            frappe.call({
                                method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_count",
                                args: { 
                                    municipality: municipality,
                                    section: section,
                                    lots: lots,
                                    ilots: ilots
                                },
                                freeze: true,
                                async: true,
                                callback: function (r) {
                                    dialog.set_value('count', r.message)
                                },
                            });
                        }
                    },
                    {
                        fieldname: "count",
                        fieldtype: "Data",
                        in_list_view: 1,
                        label: __("Count")
                    }
                ],
                primary_action_label: __('Create'),
                primary_action: function (data) {
    
                    if (data.municipality) {
                        frappe.call({
                            method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.create_cadastrals",
                            args: {
                                'region': data.region,
                                'municipality': data.municipality,
                                'section': data.section,
                                'lots': data.lots,
                                'ilots': data.ilots,
                                'count': data.count
                            }
                        })
    
                        dialog.hide();
                    }
                }
            });
            dialog.show();
        });

        listview.page.add_button(__('Export Visited Parcels'), () => {
            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.export_visited_parcels_geojson",
                args: {},
                freeze: true,
                callback: function (r) {
                    if (r.message) {
                        const blob = new Blob([JSON.stringify(r.message, null, 2)], { type: "application/geo+json" });
                        const url = URL.createObjectURL(blob);
        
                        const a = document.createElement("a");
                        a.href = url;
                        a.download = "visited_parcels.geojson";
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);
        
                        URL.revokeObjectURL(url);
                    } else {
                        frappe.msgprint(__('No visited parcels found.'));
                    }
                }
            });
        });
    }
  
}

frappe.realtime.on('cadastral_create_progress', function(data) {
    if (check_admin_user) {
        const progressPercent = (data.count / data.total) * 100;
        const stageText = __('Stage') + ` ${data.batch_index}/${data.total_batches}`;
        const progressTitle = `${__('Creating Cadastral Records..')}<br>${stageText}`;
        frappe.show_progress(progressTitle, progressPercent, 100, `${data.count} of ${data.total}`);

        if (progressPercent === 100) {
            frappe.hide_progress();
        }
    }
});

frappe.realtime.on('cadastral_bulk_update', function(data) {
    if (check_admin_user){
        const progressPercent = (data.count / data.total) * 100;
        frappe.show_progress(__('Mass assignment of investigations to a team'), progressPercent, 100, `${data.count} of ${data.total}`)
        if (progressPercent === 100) {
            frappe.hide_progress()
        }
    }
})

hide_menu = () =>{
    if (!check_admin_user()){
        $('.menu-btn-group').css({
            'display': 'none'
        })
    }
}

check_admin_user = () => {
    return frappe.user_roles.includes('Survey Admin') || frappe.session.user == 'Administrator'
}

