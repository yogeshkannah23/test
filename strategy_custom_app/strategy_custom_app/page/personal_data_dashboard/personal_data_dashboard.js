frappe.pages['personal-data-dashboard'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Personal Data Dashboard',
        single_column: true
    });
    $(wrapper).html(frappe.render_template("personal_data_dashboard", {}));

    let root_element = $(wrapper).get(0);
    if (root_element) {
        // Pagination variables
        let current_page = 1;
        const records_per_page = 10;
        let summary_current_page = 1;
        const summary_records_per_page = 10;

        // Date formatting helper function
        function formatDateToDDMMYYYY(dateStr) {
            if (!dateStr) return '-';
            const date = new Date(dateStr);
            if (isNaN(date.getTime())) return '-';
            const day = String(date.getDate()).padStart(2, '0');
            const month = String(date.getMonth() + 1).padStart(2, '0');
            const year = date.getFullYear();
            return `${day}/${month}/${year}`;
        }

        // Set start date and end date (current month)
        function setMonthStartEndDates() {
            let today = new Date();
            let start_date = new Date(today.getFullYear(), today.getMonth(), 1);
            let end_date = new Date(today.getFullYear(), today.getMonth() + 1, 0);
            let formatDate = (date) =>
                date.getFullYear() + "-" +
                String(date.getMonth() + 1).padStart(2, '0') + "-" +
                String(date.getDate()).padStart(2, '0');

            root_element.querySelector('#start-date').value = formatDate(start_date);
            root_element.querySelector('#end-date').value = formatDate(end_date);

            fetchTableData(formatDate(start_date), formatDate(end_date), current_page);
            fetchSummaryTableData(formatDate(start_date), formatDate(end_date), summary_current_page);
        }

        // Trigger when updating start-date or end-date
        ['#start-date', '#end-date'].forEach(selector => {
            root_element.querySelector(selector).addEventListener("change", function(event) {
                let start_date = root_element.querySelector("#start-date").value;
                let end_date = root_element.querySelector("#end-date").value;
                if (start_date && end_date) {
                    fetchTableData(start_date, end_date, 1);
                    fetchSummaryTableData(start_date, end_date, 1);
                }
            });
        });

        // Trigger when selecting region
        root_element.querySelector("#filterRegion").addEventListener("change", function(event) {
            var region = this.value;
            fetchMunicipality(region);
            let filters = getCurrentFilterValues();
            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
            fetchTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        });

        // Trigger when selecting multiselect Municipality
        root_element.querySelector("#multiSelectMunicpality").addEventListener("change", function(event) {
            var value = this.value;
            add_table_multiselection_function(value, "#multiSelectMunicpality", "#multiselect-municipality-container", fetchMunicipality);
            let filters = getCurrentFilterValues();
            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
            fetchTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        });

        // Trigger when selecting multiselect Section
        root_element.querySelector("#multiSelectSection").addEventListener("change", function(event) {
            var value = this.value;
            add_table_multiselection_function(value, "#multiSelectSection", "#multiselect-section-container");
            let filters = getCurrentFilterValues();
            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
            fetchTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        });

        // Trigger when selecting multiselect Parcel
        root_element.querySelector("#multiSelectParcel").addEventListener("change", function(event) {
            var value = this.value;
            add_table_multiselection_function(value, "#multiSelectParcel", "#multiselect-parcel-container");
            let filters = getCurrentFilterValues();
            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
            fetchTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        });

        // Trigger when selecting multiselect SAID
        root_element.querySelector("#multiSelectSaid").addEventListener("change", function(event) {
            var value = this.value;
            add_table_multiselection_function(value, "#multiSelectSaid", "#multiselect-said-container");
            fetchTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        });

        // Trigger when selecting multiselect SAID Name
        root_element.querySelector("#multiSelectSaidName").addEventListener("change", function(event) {
            var value = this.value;
            add_table_multiselection_function(value, "#multiSelectSaidName", "#multiselect-said-name-container");
            fetchTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        });

        // Trigger when clicking refresh section button
        $('#refreshSectionButton').click(function() {
            root_element.querySelectorAll('#refreshSectionButton').forEach(function(el) {
                el.style.display = 'none';
                let loaderHTML = `
                    <div class="spinner-border text-primary" role="status">
                        <span class="sr-only">Loading...</span>
                    </div>
                `;
                root_element.querySelector('.select-box-section').insertAdjacentHTML('beforeend', loaderHTML);
            });

            let selectedValues = $("#multiselect-municipality-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();

            let tablebody = '<option value="">' + __('Select Section') + '</option>';
            if (selectedValues.length > 0) {
                selectedValues.forEach(municipality => {
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality',
                        args: { municipality: municipality },
                        callback: function(r) {
                            let data = r.message;
                            data.forEach(item => {
                                tablebody += `<option value="${municipality}:${item}">${item}</option>`;
                            });
                            root_element.querySelector('#multiSelectSection').innerHTML = tablebody;
                            let filters = getCurrentFilterValues();
                            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
                            root_element.querySelectorAll('#refreshSectionButton').forEach(function(el) {
                                el.style.display = 'block';
                                const loader = root_element.querySelector('.select-box-section .spinner-border');
                                if (loader) loader.remove();
                            });
                            fetchSummaryTableData(
                                root_element.querySelector("#start-date").value,
                                root_element.querySelector("#end-date").value,
                                1
                            );
                        }
                    });
                });
            } else {
                root_element.querySelector('#multiSelectSection').innerHTML = tablebody;
                root_element.querySelectorAll('#refreshSectionButton').forEach(function(el) {
                    el.style.display = 'block';
                    const loader = root_element.querySelector('.select-box-section .spinner-border');
                    if (loader) loader.remove();
                });
                fetchSummaryTableData(
                    root_element.querySelector("#start-date").value,
                    root_element.querySelector("#end-date").value,
                    1
                );
            }
        });

        // Trigger when clicking refresh parcel button
        $('#refreshParcelButton').click(function() {
            let tablebody = '<option value="">' + __('Select Parcel') + '</option>';
            let selectedValues = $("#multiselect-section-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();

            root_element.querySelectorAll('#refreshParcelButton').forEach(function(el) {
                el.style.display = 'none';
                let loaderHTML = `
                    <div class="spinner-border text-primary" role="status">
                        <span class="sr-only">Loading...</span>
                    </div>
                `;
                root_element.querySelector('.select-box-parcel').insertAdjacentHTML('beforeend', loaderHTML);
            });

            if (selectedValues.length > 0) {
                selectedValues.forEach(value => {
                    let [municipality, section] = value.split(':');
                    frappe.call({
                        method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section',
                        args: { municipality: municipality, section: section },
                        callback: function(r) {
                            let data = r.message;
                            data.forEach(item => {
                                tablebody += `<option value="${municipality}:${section}:${item}">${item}</option>`;
                            });
                            root_element.querySelector('#multiSelectParcel').innerHTML = tablebody;
                            let filters = getCurrentFilterValues();
                            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
                            root_element.querySelectorAll('#refreshParcelButton').forEach(function(el) {
                                el.style.display = 'block';
                                const loader = root_element.querySelector('.select-box-parcel .spinner-border');
                                if (loader) loader.remove();
                            });
                            fetchSummaryTableData(
                                root_element.querySelector("#start-date").value,
                                root_element.querySelector("#end-date").value,
                                1
                            );
                        }
                    });
                });
            } else {
                root_element.querySelector('#multiSelectParcel').innerHTML = tablebody;
                root_element.querySelectorAll('#refreshParcelButton').forEach(function(el) {
                    el.style.display = 'block';
                    const loader = root_element.querySelector('.select-box-parcel .spinner-border');
                    if (loader) loader.remove();
                });
                fetchSummaryTableData(
                    root_element.querySelector("#start-date").value,
                    root_element.querySelector("#end-date").value,
                    1
                );
            }
        });

        // Fetch regions
        function fetchRegion() {
            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_region",
                callback: function(r) {
                    let data = r.message;
                    let tablebody = '<option value="">' + __('Select Region') + '</option>';
                    data.forEach(item => {
                        tablebody += `<option value="${item}">${item}</option>`;
                    });
                    root_element.querySelector('#filterRegion').innerHTML = tablebody;
                }
            });
        }


        // Fetch municipalities based on region
        function fetchMunicipality(region) {
            frappe.call({
                method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region',
                args: { region: region },
                callback: function(r) {
                    let data = r.message;
                    let tablebody = '<option value="">' + __('Select Municipality') + '</option>';
                    data.forEach(item => {
                        tablebody += `<option value="${item}">${item}</option>`;
                    });
                    root_element.querySelector('#multiSelectMunicpality').innerHTML = tablebody;
                }
            });
        }

        // Fetch SAID emails
        function fetchSaidNames() {
            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_said_emails",
                callback: function(r) {
                    let data = r.message;
                    let tablebody = '<option value="">' + __('Select Email of SAID') + '</option>';
                    data.forEach(item => {
                        let escapedItem = item.replace(/'/g, "\\'");
                        tablebody += `<option value="${escapedItem}">${item}</option>`;
                    });
                    root_element.querySelector('#multiSelectSaid').innerHTML = tablebody;
                }
            }); 
        }

        // Fetch SAID 
        function fetchSaidNameList(region = null, municipality = [], section = [], parcel = []) {
            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_said_names",
                args: {
                    region: region,
                    municipality: municipality,
                    section: section,
                    parcel: parcel
                },
                callback: function(r) {
                    let data = r.message || [];
                    let tablebody = '<option value="">' + __('Select SAID') + '</option>';
                    data.forEach(item => {
                        tablebody += `<option value="${item}">${item}</option>`;
                    });
                    root_element.querySelector('#multiSelectSaidName').innerHTML = tablebody;
                }
            });
        }

        // Get current selected values
        function getCurrentFilterValues() {
            let region = root_element.querySelector("#filterRegion").value;
            let municipality = $("#multiselect-municipality-container .selected-item a").map(function() {
                return $(this).data("value");
            }).get();
            let section = $("#multiselect-section-container .selected-item a").map(function() {
                return $(this).data("value");
            }).get();
            let parcel = $("#multiselect-parcel-container .selected-item a").map(function() {
                return $(this).data("value");
            }).get();
            let said_emails = $("#multiselect-said-container .selected-item a").map(function() {
                return $(this).data("value");
            }).get();
            let said_names = $("#multiselect-said-name-container .selected-item a").map(function() {
                return $(this).data("value");
            }).get();

            return { region, municipality, section, parcel, said_emails, said_names };
        }

        // Multi-select functionality
        function add_table_multiselection_function(selectedOption, select_id, id_where_the_muti_select_show, func = null) {
            let selectedValues = [];
            if (selectedOption && !selectedValues.includes(selectedOption)) {
                selectedValues.push(selectedOption);
                $(select_id + " option[value='" + selectedOption + "']").remove();
                $(id_where_the_muti_select_show).append(
                    `<span class='selected-item'>${selectedOption} <a href='#' class='remove-item' id='${select_id.replace(/^#/, '')}-removeitem' data-value='${selectedOption}'>x</a></span>`
                );
                root_element.querySelector(select_id).value = '';
                if (func) func(selectedOption);

                // If it's SAID Name dropdown, refresh table immediately on add
                if (select_id === '#multiSelectSaidName') {
                    fetchTableData(
                        root_element.querySelector("#start-date").value,
                        root_element.querySelector("#end-date").value,
                        1
                    );
                    fetchSummaryTableData(
                        root_element.querySelector("#start-date").value,
                        root_element.querySelector("#end-date").value,
                        1
                    );
                }
            }

            $(root_element).off("click", ".remove-item").on("click", ".remove-item", function(e) {
                e.preventDefault();
                var value = $(this).data("value");
                var select_id_name = '#' + $(this).attr("id").replace(/-removeitem$/, '');
                selectedValues = selectedValues.filter(item => item !== value);
                let option = value.split(':').pop();
                $(this).parent().remove();
                $(select_id_name).append(`<option value='${value}'>${option}</option>`);
                let filters = getCurrentFilterValues();
                fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);

                // If it's SAID Name dropdown, refresh table immediately on remove
                if (select_id_name === '#multiSelectSaidName') {
                    fetchTableData(
                        root_element.querySelector("#start-date").value,
                        root_element.querySelector("#end-date").value,
                        1
                    );
                    fetchSummaryTableData(
                        root_element.querySelector("#start-date").value,
                        root_element.querySelector("#end-date").value,
                        1
                    );
                }
            });
        }

        // Apply filter
        $("#applyFilter").click(function() {
            let start_date = root_element.querySelector("#start-date").value;
            let end_date = root_element.querySelector("#end-date").value;
            fetchTableData(start_date, end_date, 1);
            fetchSummaryTableData(start_date, end_date, 1);
        });

        // Reset filter
        $("#resetFilter").click(function() {
            $('#filterRegion').val('');
            $('.selected-item').remove();
            $('#multiSelectSection').html('<option value="">' + __('Select Section') + '</option>');
            $('#multiSelectParcel').html('<option value="">' + __('Select Parcel') + '</option>');
            $('#multiSelectSaid').html('<option value="">' + __('Select Email of SAID') + '</option>');            
            fetchSaidNames();
            setMonthStartEndDates();
        });

        $("#exportCsvBtn").click(function() {
            let start_date = root_element.querySelector("#start-date").value;
            let end_date = root_element.querySelector("#end-date").value;
            let region = root_element.querySelector("#filterRegion").value;
            let selectedMunicipalityValues = $("#multiselect-municipality-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSectionValues = $("#multiselect-section-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedParcelValues = $("#multiselect-parcel-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidValues = $("#multiselect-said-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidNameValues = $("#multiselect-said-name-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();

            let args = {
                start_date: start_date,
                end_date: end_date,
                user_email: frappe.session.user
            };

            if (selectedParcelValues.length > 0) {
                args.based_on = 'parcel_based_list';
                args.based_list = selectedParcelValues;
            } else if (selectedSectionValues.length > 0) {
                args.based_on = 'section_based_list';
                args.based_list = selectedSectionValues;
            } else if (selectedMunicipalityValues.length > 0) {
                args.municipality = selectedMunicipalityValues[0];
            } else if (region) {
                args.region = region;
            }

            if (selectedSaidValues.length > 0) {
                args.said_emails = selectedSaidValues;
            }
            if (selectedSaidNameValues.length > 0) {
                args.said_names = selectedSaidNameValues;
            }
            

            // Show loading spinner
            const button = $(this);
            button.prop('disabled', true);
            button.append('<span class="spinner-border spinner-border-sm ml-2" role="status" aria-hidden="true"></span>');

            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.export_personal_data_to_csv",
                args: args,
                callback: function(r) {
                    button.prop('disabled', false);
                    button.find('.spinner-border').remove();

                    if (r.message && r.message.csv_content) {
                        const blob = new Blob([r.message.csv_content], { type: 'text/csv;charset=utf-8;' });
                        const link = document.createElement("a");
                        const url = URL.createObjectURL(blob);
                        link.setAttribute("href", url);
                        link.setAttribute("download", `personal_data_${start_date}_to_${end_date}.csv`);
                        link.style.visibility = 'hidden';
                        document.body.appendChild(link);
                        link.click();
                        document.body.removeChild(link);
                        URL.revokeObjectURL(url);
                    } else {
                        frappe.msgprint(__("No data available to export."));
                    }
                },
                error: function() {
                    button.prop('disabled', false);
                    button.find('.spinner-border').remove();
                    frappe.msgprint(__("An error occurred while exporting the data."));
                }
            });
        });

        // Fetch table data with pagination
        function fetchTableData(start_date, end_date, page) {
            current_page = page;
            let selectedParcelValues = $("#multiselect-parcel-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSectionValues = $("#multiselect-section-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedMunicipalityValues = $("#multiselect-municipality-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidValues = $("#multiselect-said-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidNameValues = $("#multiselect-said-name-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
                
            let region = root_element.querySelector("#filterRegion").value;

            let args = {
                start_date: start_date,
                end_date: end_date,
                page: page,
                records_per_page: records_per_page,
                user_email: frappe.session.user,
                said_names: selectedSaidNameValues
            };

            showSectionLoader();
            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_personal_data",
                args: args,
                callback: function(r) {
                    hideSectionLoader();
                    let data = r.message.data;
                    let total_records = r.message.total;
                    let tableBody = '';

                    if (data.length) {
                        data.forEach(item => {
                            let EP = item.enterprise_name || '-';
                            let region = item.Region || '-';
                            let commune = item.Commune || '-';
                            let said = item.SAID || '-';
                            let nameofSAID = item.NameofSAID || '-';
                            let section = item.Section || '-';
                            let plot = item.Plot || '-';
                            let ncc = item.NCC || '-';
                            let company_name = item.Company_name || '-';
                            let legal_form = item.Legal_Form || '-';
                            let location = item.Location || '-';
                            let activities = item.Activities || '-';
                            let telephone = item.Telephone || '-';
                            let email = item.Email || '-';
                            let idufici = item.IDUFICI || '-';
                            let date = formatDateToDDMMYYYY(item.Date);
                            let reason = item.Reason_for_Rejection || '-';
                            tableBody += `<tr>
                                <td>${EP}</td>
                                <td>${region}</td>
                                <td>${commune}</td>
                                <td>${said}</td>
                                <td>${nameofSAID}</td>
                                <td>${section}</td>
                                <td>${plot}</td>
                                <td>${ncc}</td>
                                <td>${company_name}</td>
                                <td>${legal_form}</td>
                                <td class="address-column">${location}</td>
                                <td class="activities-column">${activities}</td>
                                <td>${telephone}</td>
                                <td>${email}</td>
                                <td>${idufici}</td>
                                <td>${date}</td>
                                <td>${reason}</td>
                            </tr>`;
                        });
                    } else {
                        tableBody = `<tr><td class="text-center" colspan="14">Aucune donnée à afficher</td></tr>`;
                    }

                    root_element.querySelector("#data-table").innerHTML = tableBody;

                    let total_pages = Math.ceil(total_records / records_per_page);
                    let pagination = '';
                    if (total_pages > 1) {
                        pagination += `<nav><ul class="pagination justify-content-center">`;
                        pagination += `
                            <li class="page-item ${current_page === 1 ? 'disabled' : ''}">
                                <a class="page-link" href="#" data-page="${current_page - 1}">&laquo; ${__('Previous')}</a>
                            </li>`;
                        const delta = 2;
                        let range = [];
                        for (let i = Math.max(2, current_page - delta); i <= Math.min(total_pages - 1, current_page + delta); i++) {
                            range.push(i);
                        }
                        if (current_page - delta > 2) {
                            range.unshift("...");
                        }
                        if (current_page + delta < total_pages - 1) {
                            range.push("...");
                        }
                        range.unshift(1);
                        if (total_pages > 1) range.push(total_pages);
                        for (let i of range) {
                            if (i === "...") {
                                pagination += `<li class="page-item disabled"><span class="page-link">…</span></li>`;
                            } else {
                                pagination += `
                                    <li class="page-item ${i === current_page ? 'active' : ''}">
                                        <a class="page-link" href="#" data-page="${i}">${i}</a>
                                    </li>`;
                            }
                        }
                        pagination += `
                            <li class="page-item ${current_page === total_pages ? 'disabled' : ''}">
                                <a class="page-link" href="#" data-page="${current_page + 1}">${__('Next')} &raquo;</a>
                            </li>
                        </ul></nav>`;
                        const showing_from = (current_page - 1) * records_per_page + 1;
                        const showing_to = Math.min(current_page * records_per_page, total_records);
                        pagination += `
                        <div class="text-muted text-center" style="margin-top: -15px;">
                            ${__('Showing {0}–{1} of {2} results', [showing_from, showing_to, total_records])}
                        </div>`;
                    }

                    root_element.querySelector("#pagination").innerHTML = pagination;

                    root_element.querySelectorAll('.page-link').forEach(link => {
                        link.addEventListener('click', function(e) {
                            e.preventDefault();
                            let new_page = parseInt(this.getAttribute('data-page'));
                            if (!isNaN(new_page) && new_page !== current_page && new_page > 0 && new_page <= total_pages) {
                                fetchTableData(start_date, end_date, new_page);
                            }
                        });
                    });
                }
            });
        }

        // Fetch summary table data with pagination
        function fetchSummaryTableData(start_date, end_date, page) {
            summary_current_page = page;
            let selectedParcelValues = $("#multiselect-parcel-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSectionValues = $("#multiselect-section-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedMunicipalityValues = $("#multiselect-municipality-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidValues = $("#multiselect-said-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidNameValues = $("#multiselect-said-name-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let region = root_element.querySelector("#filterRegion").value;

            let args = {
                start_date: start_date,
                end_date: end_date,
                page: page,
                records_per_page: summary_records_per_page,
                user_email: frappe.session.user,
                region: region,
                municipality: selectedMunicipalityValues,
                section: selectedSectionValues,
                parcel: selectedParcelValues,
                said_emails: selectedSaidValues,
                // said_names: selectedSaidNameValues
            };

            showSummarySectionLoader();
            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_summary_data",
                args: args,
                callback: function(r) {
                    hideSummarySectionLoader();
                    let data = r.message.data;
                    let total_records = r.message.total;
                    let tableBody = '';

                    if (data.length) {
                        data.forEach(item => {
                            tableBody += `<tr>
                            <td>${item.region || '-'}</td>
                            <td>${item.municipality || '-'}</td>
                            <td>${item.said || '-'}</td>
                            <td>${item.total_sections || 0}</td>
                            <td>${item.assigned_sections || 0}</td>
                            <td>${item.total_parcels || 0}</td>
                            <td>${item.assigned_parcels || 0}</td>
                            <td>${item.visited || 0}</td>
                            <td>${item.not_visited || 0}</td>
                            <td>${item.visits_completed || 0}</td>
                            <td>${item.conducted || 0}</td>
                            <td>${item.enterprises_without_ncc || 0}</td>
                            </tr>`;
                        });
                    } else {
                        tableBody = `<tr><td class="text-center" colspan="12">Aucune donnée à afficher</td></tr>`;
                    }

                    root_element.querySelector("#summary-table").innerHTML = tableBody;

                    let total_pages = Math.ceil(total_records / summary_records_per_page);
                    let pagination = '';
                    if (total_pages > 1) {
                        pagination += `<nav><ul class="pagination justify-content-center">`;
                        pagination += `
                            <li class="page-item ${summary_current_page === 1 ? 'disabled' : ''}">
                                <a class="page-link" href="#" data-page="${summary_current_page - 1}">&laquo; ${__('Previous')}</a>
                            </li>`;
                        const delta = 2;
                        let range = [];
                        for (let i = Math.max(2, summary_current_page - delta); i <= Math.min(total_pages - 1, summary_current_page + delta); i++) {
                            range.push(i);
                        }
                        if (summary_current_page - delta > 2) {
                            range.unshift("...");
                        }
                        if (summary_current_page + delta < total_pages - 1) {
                            range.push("...");
                        }
                        range.unshift(1);
                        if (total_pages > 1) range.push(total_pages);
                        for (let i of range) {
                            if (i === "...") {
                                pagination += `<li class="page-item disabled"><span class="page-link">…</span></li>`;
                            } else {
                                pagination += `
                                    <li class="page-item ${i === summary_current_page ? 'active' : ''}">
                                        <a class="page-link" href="#" data-page="${i}">${i}</a>
                                    </li>`;
                            }
                        }
                        pagination += `
                            <li class="page-item ${summary_current_page === total_pages ? 'disabled' : ''}">
                                <a class="page-link" href="#" data-page="${summary_current_page + 1}">${__('Next')} &raquo;</a>
                            </li>
                        </ul></nav>`;
                        const showing_from = (summary_current_page - 1) * summary_records_per_page + 1;
                        const showing_to = Math.min(summary_current_page * summary_records_per_page, total_records);
                        pagination += `
                        <div class="text-muted text-center" style="margin-top: -15px;">
                            ${__('Showing {0}–{1} of {2} results', [showing_from, showing_to, total_records])}
                        </div>`;
                    }

                    root_element.querySelector("#summary-pagination").innerHTML = pagination;

                    root_element.querySelectorAll('#summary-pagination .page-link').forEach(link => {
                        link.addEventListener('click', function(e) {
                            e.preventDefault();
                            let new_page = parseInt(this.getAttribute('data-page'));
                            if (!isNaN(new_page) && new_page !== summary_current_page && new_page > 0 && new_page <= total_pages) {
                                fetchSummaryTableData(start_date, end_date, new_page);
                            }
                        });
                    });
                }
            });
        }

        // Export summary table to CSV
        $("#exportSummaryCsvBtn").click(function() {
            const button = $(this);
            button.prop('disabled', true);
            button.append('<span class="spinner-border spinner-border-sm ml-2" role="status" aria-hidden="true"></span>');

            let start_date = root_element.querySelector("#start-date").value;
            let end_date = root_element.querySelector("#end-date").value;
            let region = root_element.querySelector("#filterRegion").value;
            let selectedMunicipalityValues = $("#multiselect-municipality-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSectionValues = $("#multiselect-section-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedParcelValues = $("#multiselect-parcel-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidValues = $("#multiselect-said-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();
            let selectedSaidNameValues = $("#multiselect-said-name-container .selected-item")
                .map(function() { return $(this).find("a").data("value"); })
                .get();

            let args = {
                start_date: start_date,
                end_date: end_date,
                user_email: frappe.session.user,
                region: region,
                municipality: selectedMunicipalityValues,
                section: selectedSectionValues,
                parcel: selectedParcelValues,
                said_emails: selectedSaidValues,
                said_names: selectedSaidNameValues
            };

            frappe.call({
                method: "strategy_custom_app.strategy_custom_app.api.dashboard.export_summary_data_to_csv",
                args: args,
                callback: function(r) {
                    button.prop('disabled', false);
                    button.find('.spinner-border').remove();

                    if (r.message && r.message.csv_content) {
                        const blob = new Blob([r.message.csv_content], { type: 'text/csv;charset=utf-8;' });
                        const link = document.createElement("a");
                        const url = URL.createObjectURL(blob);
                        link.setAttribute("href", url);
                        link.setAttribute("download", `summary_data_${start_date}_to_${end_date}.csv`);
                        link.style.visibility = 'hidden';
                        document.body.appendChild(link);
                        link.click();
                        document.body.removeChild(link);
                        URL.revokeObjectURL(url);
                    } else {
                        frappe.msgprint(__("No data available to export."));
                    }
                },
                error: function() {
                    button.prop('disabled', false);
                    button.find('.spinner-border').remove();
                    frappe.msgprint(__("An error occurred while exporting the summary data."));
                }
            });
        });

        // Show and hide loader
        function showSectionLoader() {
            root_element.querySelector('#dataSection .section-loader').classList.remove('hidden');
        }

        function hideSectionLoader() {
            root_element.querySelector('#dataSection .section-loader').classList.add('hidden');
        }

        // Show and hide loader for summary table
        function showSummarySectionLoader() {
            root_element.querySelector('#summarySection .section-loader').classList.remove('hidden');
        }

        function hideSummarySectionLoader() {
            root_element.querySelector('#summarySection .section-loader').classList.add('hidden');
        }

        // Initial trigger
        function initial_trigger_function() {
            fetchRegion();
            fetchSaidNames();
            setMonthStartEndDates();
            let filters = getCurrentFilterValues();
            fetchSaidNameList(filters.region, filters.municipality, filters.section, filters.parcel);
            fetchSummaryTableData(
                root_element.querySelector("#start-date").value,
                root_element.querySelector("#end-date").value,
                1
            );
        }

        function updatePersonalDataHeading() {
            const selectedItems = Array.from(
                root_element.querySelectorAll('#multiselect-said-name-container .selected-item')
            ).map(item => item.textContent.replace(/\s*x$/, '').trim());
        
            const subtitleEl = root_element.querySelector('#selected-said-names');
        
            if (selectedItems.length > 0) {
                subtitleEl.textContent = selectedItems.join(", ");
            } else {
                subtitleEl.textContent = "";
            }
        }

        root_element.querySelector("#multiSelectSaidName")
            .addEventListener("change", updatePersonalDataHeading);

        root_element.addEventListener("click", function (e) {
            if (e.target.classList.contains("remove-item")) {
                setTimeout(updatePersonalDataHeading, 0);
            }
        });

        initial_trigger_function();
    }
};