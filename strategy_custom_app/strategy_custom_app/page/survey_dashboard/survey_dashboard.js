frappe.pages['survey-dashboard'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Survey Dashboard',
		single_column: true
	});
	$(wrapper).html(frappe.render_template("survey_dashboard", {}));

	let root_element = $(wrapper).get(0);
	// add_table_multiselect(root_element, "#multiSelectSection", "#multiselect-sectIon-container", fetchSection);
	// add_table_multiselect(root_element, "#multiSelectParcel", "#multiselect-parcel-container", fetchParcel);

	if (root_element) {


		// Trigger when updating end-date
		root_element.querySelector("#end-date").addEventListener("change", function (event) {
			let start_date = root_element.querySelector("#start-date").value
			let end_date = event.target.value
			if (start_date && end_date) {
				args={
					start_date: start_date,
					end_date: end_date
				}
				fetch_total_investigation_detail(args)
				intialize_the_tab()
			}
		})

		// Trigger when updating the start-date
		let startDateElement = root_element.querySelector("#start-date");
		if (startDateElement) {
			startDateElement.addEventListener("change", function (event) {
				let end_date = root_element.querySelector("#end-date").value
				let start_date = event.target.value
				if (start_date && end_date) {
					args={
						start_date: start_date,
						end_date: end_date
					}
					fetch_total_investigation_detail(args)
					intialize_the_tab()
				}
			})
		}		
		
	
		// Trigger when selecting multiselect Municiplaity fields 

		root_element.querySelector("#multiSelectMunicpality").addEventListener("change", function(event) {
			var value = root_element.querySelector("#multiSelectMunicpality").value
			add_table_multiselection_function(value, "#multiSelectMunicpality", "#multiselect-municipality-container", fetchMunicipality)
		})


		// Trigger when selecting multiselect Section fields

		root_element.querySelector("#multiSelectSection").addEventListener("change", function(event) {
			var value = root_element.querySelector("#multiSelectSection").value
			add_table_multiselection_function(value, "#multiSelectSection", "#multiselect-sectIon-container")
		})

		// Trigger when selecting multiselect Parcel Fields

		root_element.querySelector("#multiSelectParcel").addEventListener("change", function(event){
			var value = root_element.querySelector("#multiSelectParcel").value
			add_table_multiselection_function(value, "#multiSelectParcel", "#multiselect-parcel-container")
		})
		
		// Set start date and end date
		function setMonthStartEndDates() {
			let today = new Date();
			let start_date = new Date(today.getFullYear(), today.getMonth(), 1);
			let end_date = new Date(today.getFullYear(), today.getMonth() + 1, 0);
			let formatDate = (date) =>
				date.getFullYear() + "-" +
				String(date.getMonth() + 1).padStart(2, '0') + "-" +
				String(date.getDate()).padStart(2, '0');

			root_element.querySelector('#start-date').value = formatDate(start_date)
			let endDateElement = root_element.querySelector('#end-date')
			endDateElement.value = formatDate(end_date)

			initial_trigger_after_setting_date(formatDate(start_date), formatDate(end_date))
		}


		//filter by Region
		function fetchRegion() {

			frappe.call({
				method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_region",
				callback: function (r) {
					let data = r.message
                    let tablebody = '<option value="">' + __('Select Region') + '</option>';

					data.forEach(item => {
						tablebody += `<option value="${item}">${item} </option>`
					})
					root_element.querySelector('#filterRegion').innerHTML = tablebody
				}
			})


			//Trigger when selecting region
			const filterRegionElement = root_element.querySelector("#filterRegion");

			if (filterRegionElement) {
				filterRegionElement.addEventListener("change", function (event) {
					var region = filterRegionElement.value;
					fetchMunicipality(region)
					
					// if (region) {
					// 	removeAndFetchMunicipality(region);
					// }
				});
			} 
		}

		//filterMunicipality
		function fetchMunicipality(region) {
			frappe.call({
				method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region',
				args: {
					region: region
				},
				callback: function (r) {
					let data = r.message
                    let tablebody = '<option value="">' + __('Select Municipality') + '</option>';

					data.forEach(item => {
						tablebody += `<option value="${item}">${item} </option>`
					})
					root_element.querySelector('#multiSelectMunicpality').innerHTML = tablebody 
				}
			})

		}


		// Trigger When selecting refresh in section
		const filterSectionElement = root_element.querySelector("#refreshSectionButton")
		
		if (filterSectionElement){

				$('#refreshSectionButton').click(function(){

					root_element.querySelectorAll('#refreshSectionButton').forEach(function(el) {
						el.style.display = 'None';
						let loaderHTML = `
							<div class="spinner-border text-primary" role="status">
								<span class="sr-only">Loading...</span>
							</div>
						`;
						root_element.querySelector('.select-box-section').insertAdjacentHTML('beforeend', loaderHTML);
					});

					let selectedValues = $("#multiselect-municipality-container .selected-item")
					.map(function() {
					return $(this).find("a").data("value");
					})
					.get();

					let tablebody = '<option value="">' + __('Select Section') + '</option>';
					if (selectedValues.length > 0) {
						selectedValues.forEach(municipality => {
							frappe.call({
								method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality',
								args: {
									municipality: municipality
								},
								callback: function(r) {
				
									let data = r.message
													
									data.forEach(item => {
										tablebody += `<option value="${municipality}:${item}">${item} </option>`
									})
									root_element.querySelector('#multiSelectSection').innerHTML = tablebody
									root_element.querySelectorAll('#refreshSectionButton').forEach(function(el) {
										el.style.display = 'block'; 
										const loader = root_element.querySelector('.select-box-section .spinner-border');
										if (loader) {
											loader.remove();
										}
									});
								}
							})
						})
					}
					else{
						root_element.querySelector('#multiSelectSection').innerHTML = tablebody
						root_element.querySelectorAll('#refreshSectionButton').forEach(function(el) {
							el.style.display = 'block'; 
							const loader = root_element.querySelector('.select-box-section .spinner-border');
							if (loader) {
								loader.remove();
							}
						});
					}
					
				})
					
				

		}

		
		// Trigger When selecting refresh in parcel
		const filterParcelElement = root_element.querySelector("#refreshParcelButton")
		
		if (filterParcelElement){
			$('#refreshParcelButton').click(function(){
				let tablebody = '<option value="">' + __('Select Parcel') + '</option>';
				let selectedValues = $("#multiselect-sectIon-container .selected-item")
						.map(function() {
						  return $(this).find("a").data("value");
						})
						.get();

				root_element.querySelectorAll('#refreshParcelButton').forEach(function(el) {
					el.style.display = 'None';
					let loaderHTML = `
						<div class="spinner-border text-primary" role="status">
						<span class="sr-only">Loading...</span>
						</div>
					`;

					root_element.querySelector('.select-box-parcel').insertAdjacentHTML('beforeend', loaderHTML);
				});

				if (selectedValues.length > 0) {
					selectedValues.forEach(value => {
						let [municipality, section] = value.split(':')
						
						frappe.call({
							method: 'strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section',
							args: {
								municipality: municipality,
								section: section
							},
							callback: function(r) {
			
								let data = r.message
												
								data.forEach(item => {
									tablebody += `<option value="${municipality}:${section}:${item}">${item}</option>`
								})
								root_element.querySelector('#multiSelectParcel').innerHTML = tablebody
								root_element.querySelectorAll('#refreshParcelButton').forEach(function(el) {
									el.style.display = 'block'; 
									const loader = root_element.querySelector('.select-box-parcel .spinner-border');
									if (loader) {
										loader.remove();
									}
								});
							}
						})
					})
				}
				else {
					options = root_element.querySelector('#multiSelectParcel').innerHTML
					root_element.querySelector('#multiSelectParcel').innerHTML = options+tablebody
					root_element.querySelectorAll('#refreshParcelButton').forEach(function(el) {
						el.style.display = 'block'; 
						const loader = root_element.querySelector('.select-box-parcel .spinner-border');
						if (loader) {
							loader.remove();
						}
					});
				}
				
				
			})
		}


		// Add table multiselect functionality
		function add_table_multiselection_function(selectedOption, select_id, id_where_the_muti_select_show, func=null){
			let selectedValues = [];
			
			if (selectedOption && selectedValues.indexOf(selectedOption) === -1) {
				selectedValues.push(selectedOption);
				$(select_id + " option[value='" + selectedOption + "']").remove();
				$(id_where_the_muti_select_show).append(
					"<span class='selected-item'>" + selectedOption +
					" <a href='#' class='remove-item' id='"+ select_id.replace(/^#/, '') +"-removeitem' data-value='" + selectedOption + "'>x</a></span>"
				);
				if (func){
					func(selectedOption);
				}
			}
			
			$(root_element).off("click", ".remove-item").on("click", ".remove-item", function (e) {
				e.preventDefault();
				var value = $(this).data("value");
				var select_id_name = '#'+$(this).attr("id").replace(/-removeitem$/, '');
				selectedValues = selectedValues.filter(function (item) {
					return item !== value;
				});
				let option = value.split(':').pop();
				$(this).parent().remove();
				$(select_id_name).append("<option value='" + value + "'>" + option + "</option>");
				
			});
		}


		// Apply filter and send report
		$("#applyFilter").click(function() {
			async function runWithLoader() {
				showSectionLoader();
			  
				await get_total_investigation_detail_apply_filters();
				await get_top_ten_detail_apply_filters();
			  
				hideSectionLoader();
			  }
			  runWithLoader()
		});


		//Reset filter
		$("#resetFilter").click(function() {
			$('#filterRegion').val('');
			$('.selected-item').remove();
			$('#multiSelectSection').empty();
			$('#multiSelectParcel').empty();
			setMonthStartEndDates()
		})

		// Show and hide loader
		function showSectionLoader() {
			root_element.querySelector('#dataSection .section-loader').classList.remove('hidden');
		}
		
		function hideSectionLoader() {
			root_element.querySelector('#dataSection .section-loader').classList.add('hidden');
		}
		
		// Get total investigation by applying filter
		function get_total_investigation_detail_apply_filters(){
			let start_date = root_element.querySelector("#start-date").value
			let end_date = root_element.querySelector("#end-date").value

			
			let selectedParcelValues = $("#multiselect-parcel-container .selected-item")
				.map(function() {
				  return $(this).find("a").data("value");
				})
				.get();
			
			let selectedSectionValues = $("#multiselect-sectIon-container .selected-item")
				.map(function(){
					return $(this).find("a").data("value");
				})
				.get();

			
			let selectedMunicipalityValues = $("#multiselect-municipality-container .selected-item")
				.map(function(){
					return $(this).find("a").data("value");
				})
				.get();
			
			args={
				start_date: start_date,
				end_date: end_date
			}
			// If the filter is applied upto parcel
			if (selectedParcelValues.length > 0){
				args.based_on='parcel_based_list'
				args.based_list=selectedParcelValues
				fetch_total_investigation_detail(args)
			}

			// If the filter is applied upto section
			else if (selectedSectionValues.length > 0){
				args.based_on='section_based_list'
				args.based_list=selectedSectionValues
				fetch_total_investigation_detail(args)
			}
			
			// If the filter is applied upto Municipality
			else if (selectedMunicipalityValues.length > 0){

				args.municipality=selectedMunicipalityValues[0]
				fetch_total_investigation_detail(args)
			}
		}


		// Total Investgation detail part
		function fetch_total_investigation_detail({
			start_date, 
			end_date, 
			municipality=null, 
			section=null, 
			parcel_number=null,
			based_on=null,
			based_list=null
		}) {
			frappe.call({
				method: "strategy_custom_app.strategy_custom_app.api.dashboard.total_investigation_detail",
				args: {
					start_date: start_date,
					end_date: end_date,
					municipality: municipality,
					section: section,
					parcel_number:parcel_number,
					based_on: based_on,
					based_list: based_list
				},
				callback: function (r) {
					let data = r.message;
					Object.keys(data).forEach(key => {
						let id_name = '#' + key
						let element = root_element.querySelector(id_name)
						if (element) {
							element.innerHTML = data[key]
						}
					})
				}
			})
		}


		// Get total investigation by applying filter
		function get_top_ten_detail_apply_filters(){
			let start_date = root_element.querySelector("#start-date").value
			let end_date = root_element.querySelector("#end-date").value
			const activeTab = root_element.querySelector(".nav-tabs .nav-link.active");
			let tabName = activeTab.getAttribute("data-tab");
			

			let selectedParcelValues = $("#multiselect-parcel-container .selected-item")
				.map(function() {
				  return $(this).find("a").data("value");
				})
				.get();

			let selectedSectionValues = $("#multiselect-sectIon-container .selected-item")
			.map(function(){
				return $(this).find("a").data("value");
			})
			.get();

			let selectedMunicipalityValues = $("#multiselect-municipality-container .selected-item")
			.map(function(){
				return $(this).find("a").data("value");
			})
			.get();
			args={
				appliedFilter: tabName,
				start_date: start_date,
				end_date: end_date,
			  }

			// If the filter is applied upto parcel
			if (selectedParcelValues.length > 0){
				args.based_on = "parcel_based_list"
				args.based_list = selectedParcelValues
				fetchData(args)
			}

			// If the filter is applied upto section

			else if (selectedSectionValues.length > 0){
				args.based_on = "section_based_list"
				args.based_list = selectedSectionValues
				fetchData(args)
			}

			// If the filter is applied upto Municipality

			else if (selectedMunicipalityValues.length > 0){
				selectedMunicipalityValues.forEach(value => {
					let municipality = value
					args={
						appliedFilter: tabName,
						start_date: start_date,
						end_date: end_date,
						municipality:municipality
					}
					fetchData(args)
				})
			}

			else {
				fetchData(args)
			}
		}


		// Ranking report api call
		function fetchData({
			appliedFilter,
			start_date,
			end_date,
			municipality = null,
			section = null,
			parcel_number = null,
			based_on = null,
			based_list = null
		  }) {
			showSectionLoader();
			frappe.call({
				method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_the_top_10",
				args: {
					top_filter: appliedFilter,
					start_date: start_date,
					end_date: end_date,
					municipality: municipality,
					section: section,
					parcel_number: parcel_number,
					based_on: based_on,
					based_list: based_list
				},
				async: true,
				callback: function (response) {
					let data = response.message;
					let tableBody = '';

					if (data.length) {
						data.forEach(item => {
							tableBody += `<tr>
								<td>${item[0]}</td>
								<td>${item[1]}</td>
								<td>${item[2]}</td>
								<td data-bs-toggle="tooltip" data-bs-placement="top" title="${item[3]}">${item[5]}</td>
								<td data-bs-toggle="tooltip" data-bs-placement="top" title="${item[4]}">${item[6]}</td>
								<td data-bs-toggle="tooltip" data-bs-placement="top" title="${item[4]}">${item[7]}</td>
								<td data-bs-toggle="tooltip" data-bs-placement="top" title="${item[4]}">${item[8]}</td>
							</tr>`;
						});
						root_element.querySelector("#data-table").innerHTML = tableBody;
					}
					else {
						root_element.querySelector("#data-table").innerHTML = `<tr><td class="text-center" colspan="5">Aucune donnée à afficher</td></tr>`;
					}
				hideSectionLoader();
				}
			});
		}


		// Ranking Report selection

		const tabs = root_element.querySelectorAll(".nav-tabs .nav-link");
		const underline = root_element.querySelector(".tab-underline");
		const contentDiv = root_element.querySelector("#data-table");

		function moveUnderline(tab) {
			const tabRect = tab.getBoundingClientRect();
			const parentRect = tab.parentElement.parentElement.getBoundingClientRect();
			underline.style.width = `${tabRect.width}px`;
			underline.style.transform = `translateX(${tabRect.left - parentRect.left}px)`;
		}

		function updateContent(tab) {
			get_top_ten_detail_apply_filters()
		}

		// Initialize the first tab
		function intialize_the_tab() {
			const activeTab = root_element.querySelector(".nav-tabs .nav-link.active");
			if (activeTab) {
				updateContent(activeTab);
				moveUnderline(activeTab);
			}
		}



		tabs.forEach(tab => {
			tab.addEventListener("click", function () {
				tabs.forEach(t => t.classList.remove("active"));
				this.classList.add("active");
				updateContent(this);
				moveUnderline(this);
			});
		});



		// Initial triggers
		// After setting date initially it trigger
		function initial_trigger_after_setting_date(start_date, end_date) {
			async function runWithLoader() {	
				args={
					start_date: start_date,
					end_date: end_date
				}		  
				await fetch_total_investigation_detail(args)
				await intialize_the_tab()
				hideSectionLoader();
			  }
			  runWithLoader()
		}

		function initial_trigger_function() {
			fetchRegion()
			setMonthStartEndDates()
		}

		// Initial trigger function
		initial_trigger_function()
	}
}



