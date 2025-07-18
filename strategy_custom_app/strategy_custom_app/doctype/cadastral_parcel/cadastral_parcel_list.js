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
            filter_map[filter[1]] = filter[2]; 
        });

        frappe.call({
            method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_count',
            args: {'filters': filters},
            async: true,
            callback: function(r) {
                if (r.message) {
                    unassigned_parcel_count = r.message['unassigned_parcel_count']
                    filtered_parcel_count = r.message['filter_parcel_count']

                    if (frappe.user_roles && frappe.user_roles.includes('Survey Admin')){
                        listview.page.add_menu_item(__('Mass assignment of investigations to a team'), function() {
                            let selected_docs = listview.get_checked_items();
                            
                            let sort_by = listview.sort_by
                            let sort_order = listview.sort_order

                            if (filters.length > 0) {
                                let prompt_fields = [
                                    {
                                        fieldname: "section_break_1",
                                        fieldtype: "Section Break"
                                    },
                                    {
                                        fieldname: "start_plot_number",
                                        fieldtype: "Int",
                                        label: __("Start Plot Number"),
                                    },
                                    {
                                        fieldname: "total_number_parcel",
                                        fieldtype: "Int",
                                        label: __("Total Number Parcel"),
                                        default: filtered_parcel_count
                                    },
                                    {
                                        fieldname: "column_break_2",
                                        fieldtype: "Column Break",
                                    },
                                    {
                                        fieldname: "end_plot_number",
                                        fieldtype: "Int",
                                        label: __("End Plot Number"),
                                    },
                                    {
                                        fieldname: "unassigned_parcel",
                                        fieldtype: "Int",
                                        label: __("Unassigned Parcel"),
                                        default: unassigned_parcel_count
                                    },
                                    {
                                        fieldname: "section_2",
                                        fieldtype: "Section Break",
                                    },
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
                                        label: 'Investigators',
                                        fieldname: 'investigators',
                                        options: "Cadastral Emails"
                                    },
                                    {
                                        fieldtype: 'Table MultiSelect',
                                        label: 'Tax Agent Investigators',
                                        fieldname: 'plate_investigators',
                                        options: "Cadastral Emails"
                                    }
                                ];

                                filters.forEach(filter => {
                                    prompt_fields.unshift({
                                        fieldname: filter[1],
                                        fieldtype: "Data",
                                        label: __(filter[1].charAt(0).toUpperCase() + filter[1].slice(1)), // Capitalize field name for label
                                        default: filter[3] || "",
                                        read_only: 1
                                    });
                                });

                                frappe.prompt(prompt_fields, function(values) {
                                    let args = {
                                        filters: filters,
                                        sort_by: sort_by,
                                        sort_order: sort_order
                                    };
                                    if (values.start_plot_number){
                                        args.start_plot_number = values.start_plot_number;
                                    }
                                    if (values.end_plot_number){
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
                                        callback: function(r) {
                                            if (r.message) {
                                                listview.refresh();
                                            }
                                        }
                                    });
                                });
                            } else {
                                frappe.msgprint(__('Please select the appropriate filter to update.'));
                            }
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
    }
}

frappe.realtime.on('cadastral_create_progress', function(data) {
    if (check_admin_user){
        const progressPercent = (data.count / data.total) * 100;
        frappe.show_progress(__('Creating Cadastral Records..'), progressPercent, 100, `${data.count} of ${data.total}`);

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