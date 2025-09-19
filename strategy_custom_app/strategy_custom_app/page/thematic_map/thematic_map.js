frappe.pages['thematic-map'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Thematic Map',
		single_column: true
	});
	$(wrapper).html(frappe.render_template("thematic_map", {}));

	let root_element = $(wrapper).get(0);
	if (!root_element) return;

	// ---------------- State Store ----------------
	const filterState = {
		region: null,
		municipalities: [],
		sections: [],
		parcels: [],
		parcel_status: [],
		assigned: [],
		economic_inactivity: null,
		start_date: null,
		end_date: null
	};
	//cache store
	const cacheStore = {
		municipality: null,
		sections: {},
		parcels: {}
	};
	// Cache for WMS tile layers
	const cadastralTileLayers = {};
	// ---------------- Map Setup ----------------
	let map = L.map('cadastral-map').setView([5.3063, -3.8026], 10);
	setTimeout(() => map.invalidateSize(), 200);

	L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {attribution: '&copy; OpenStreetMap contributors'}).addTo(map);


	function tilelayer(geoserver_url, workspace, layer_name) {
		return L.tileLayer.wms(`${geoserver_url}/geoserver/${workspace}/wms`, {
			maxZoom: 35,
			layers: layer_name,
			format: 'image/png',
			transparent: true,
			version: '1.1.0',
			attribution: 'GeoServer WMS'
		});
	}


	function loadCadastralLayers() {
		frappe.call({
			method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.get_cadastral_parcel_layer_map_name_and_url",
			callback: function (r) {
				if (r.message) {
					let { url: geoserver_url, layers } = r.message;
					layers.forEach(layer => {
						const namespace = layer.split(':')[0];
						tilelayer(geoserver_url, namespace, layer).addTo(map);
					});
				}
			}
		});
	}


	// ---------------- Reset Helpers ----------------
	function resetMunicipality() {
		filterState.municipalities = [];
		filterState.sections = [];
		filterState.parcels = [];
		filterState.parcel_status = [];
		filterState.assigned = [];
		root_element.querySelector('#multiSelectMunicipality').innerHTML = '<option value="">' + __('Select Municipality') + '</option>';
		root_element.querySelector('#multiSelectSection').innerHTML = '<option value="">' + __('Select Section') + '</option>';
		root_element.querySelector('#multiSelectParcel').innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
		root_element.querySelector("#multiselect-municipality-container").innerHTML = "";
		root_element.querySelector("#multiselect-section-container").innerHTML = "";
		root_element.querySelector("#multiselect-parcel-container").innerHTML = "";
		root_element.querySelector('#multiSelectParcelStatus').value = "";
		root_element.querySelector('#multiSelectAssigned').value = "";
		root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
		root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
		resetEconomicInactivity();
	}

	function resetSection() {
		filterState.sections = [];
		filterState.parcels = [];
		filterState.parcel_status = [];
		filterState.assigned = [];
		root_element.querySelector('#multiSelectSection').innerHTML = '<option value="">' + __('Select Section') + '</option>';
		root_element.querySelector('#multiSelectParcel').innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
		root_element.querySelector("#multiselect-section-container").innerHTML = "";
		root_element.querySelector("#multiselect-parcel-container").innerHTML = "";
		root_element.querySelector('#multiSelectParcelStatus').value = "";
		root_element.querySelector('#multiSelectAssigned').value = "";
		root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
		root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
		resetEconomicInactivity();
	}

	function resetParcel() {
		filterState.parcels = [];
		filterState.parcel_status = [];
		filterState.assigned = [];
		root_element.querySelector('#multiSelectParcel').innerHTML = '<option value="">' + __('Select Parcel') + '</option>';
		root_element.querySelector("#multiselect-parcel-container").innerHTML = "";
		root_element.querySelector('#multiSelectParcelStatus').value = "";
		root_element.querySelector('#multiSelectAssigned').value = "";
		root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
		root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
		resetEconomicInactivity();
	}

	function resetEconomicInactivity() {
		const noActivityYes = root_element.querySelector('#noActivityYes');
		const noActivityNo = root_element.querySelector('#noActivityNo');
		if (noActivityYes) noActivityYes.checked = false;
		if (noActivityNo) noActivityNo.checked = false;
		filterState.economic_inactivity = null;
	}


	// ---------------- Region ----------------
	function fetchRegion() {
		frappe.call({
			method: "strategy_custom_app.strategy_custom_app.api.dashboard.get_all_region",
			callback: function (r) {
				let regions = r.message || [];
				let options = '<option value="">' + __('Select Region') + '</option>';
				regions.forEach(item => options += `<option value="${item}">${item}</option>`);
				root_element.querySelector('#filterRegion').innerHTML = options;
			}
		});

		const filterRegionElement = root_element.querySelector('#filterRegion');
		if (filterRegionElement) {
			filterRegionElement.addEventListener("change", function () {
				filterState.region = this.value || null;
				resetMunicipality();
	
				if (this.value) {
					fetchMunicipality(this.value);
					showSectionLoader();  
					frappe.call({
						method: "strategy_custom_app.strategy_custom_app.api.geoserver_layers.load_municipality_data",
						args: { region_name: this.value },   
						callback: function (res) {
							if (res.message) {
								cacheStore.municipality = res.message.municipality;
								cacheStore.sections = res.message.sections;
								cacheStore.parcels = res.message.parcels;
							}
							hideSectionLoader();
						},
						error: function() {
							hideSectionLoader();  // Hide loader if error occurs
						}
					});
				}
			});
		}
	}
	

	// ---------------- Municipality ----------------
	function fetchMunicipality(region) {
		if (!region) return;
		frappe.call({
			method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_municipality_based_on_region",
			args: { region },
			callback: function (r) {
				let municipalities = r.message || [];
				let options = '<option value="">' + __('Select Municipality') + '</option>';
				municipalities.forEach(item => options += `<option value="${item}">${item}</option>`);

				const select = root_element.querySelector('#multiSelectMunicipality');
				select.innerHTML = options;

				select.addEventListener('change', function () {
					const value = this.value;
					resetSection();
					if (value && !filterState.municipalities.includes(value)) {
						filterState.municipalities.push(value);
						renderSelectedItems("#multiselect-municipality-container", filterState.municipalities);
						fetchSections(value);
						if (filterState.municipalities.length === 1) {
							let municipalityData = cacheStore.municipality;
							if (municipalityData && municipalityData.bbox) {
								let [minX, minY, maxX, maxY] = municipalityData.bbox;
								map.flyToBounds([[minY, minX], [maxY, maxX]], {
									padding: [50, 50],
									duration: 1,
									maxZoom: 14
								});
							}

						} 
						else {
							map.flyTo(map.getCenter(), 13, {
								animate: true,
								duration: 1
							});
						}
					}
					this.value = "";
				});
			}
		});
	}


	// ---------------- Section ----------------
	function fetchSections(municipality) {
		frappe.call({
			method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_section_based_on_municipality",
			args: { municipality },
			callback: function (r) {
				let sections = r.message || [];
				let options = '<option value="">' + __('Select Section') + '</option>';
				sections.forEach(item => options += `<option value="${item}">${item}</option>`);

				const select = root_element.querySelector('#multiSelectSection');
				select.innerHTML = options;

				select.addEventListener('change', function () {
					const value = this.value;
					resetParcel();
					if (value && !filterState.sections.includes(value)) {
						filterState.sections.push(value);
						renderSelectedItems("#multiselect-section-container", filterState.sections);
						let municipality = filterState.municipalities[filterState.municipalities.length - 1];
						if (municipality) {
							// fetchParcels(municipality, value);
							if (filterState.sections.length === 1 && cacheStore.sections) {
								let sec = value;
								let sectionData = cacheStore.sections[sec];
								if (sectionData && sectionData.bbox) {
									let [minX, minY, maxX, maxY] = sectionData.bbox;
									map.flyToBounds([[minY, minX], [maxY, maxX]], {
										padding: [50, 50],
										duration: 1,
										maxZoom: 17
									});
								}
							} else {
								map.flyTo(map.getCenter(), 15, {
									animate: true,
									duration: 1
								});
							}
						}
					}
					this.value = "";
				});
			}
		});
	}


	// // ---------------- Parcel ----------------
	// function fetchParcels(municipality, section) {
	// 	frappe.call({
	// 		method: "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_parcel_based_on_section",
	// 		args: { municipality, section },
	// 		callback: function (r) {
	// 			let parcels = r.message || [];
	// 			let options = '<option value="">' + __('Select Parcel') + '</option>';
	// 			parcels.forEach(item => options += `<option value="${item}">${item}</option>`);

	// 			const select = root_element.querySelector('#multiSelectParcel');
	// 			select.innerHTML = options;

	// 			// select.addEventListener('change', function () {
	// 			// 	const value = this.value;
	// 			// 	filterState.parcel_status = [];
	// 			// 	filterState.assigned = [];
	// 			// 	root_element.querySelector('#multiSelectParcelStatus').value = "";
	// 			// 	root_element.querySelector('#multiSelectAssigned').value = "";
	// 			// 	root_element.querySelector('#multiselect-parcel-status-container').innerHTML = "";
	// 			// 	root_element.querySelector('#multiselect-assigned-container').innerHTML = "";
	// 			// 	resetEconomicInactivity();
	// 			// 	if (value && !filterState.parcels.includes(value)) {
	// 			// 		filterState.parcels.push(value);
	// 			// 		renderSelectedItems("#multiselect-parcel-container", filterState.parcels);
	// 			// 		let municipality = filterState.municipalities[filterState.municipalities.length - 1];
	// 			// 		let section = filterState.sections[filterState.sections.length - 1];
	// 			// 		if (municipality && section) {
	// 			// 			if (filterState.parcels.length === 1 && cacheStore.parcels) {
	// 			// 				let parcel = value;
	// 			// 				let parcelData = cacheStore.parcels[section][parcel];
	// 			// 				if (parcelData) {
	// 			// 					map.flyTo([parcelData.lat, parcelData.lng], 21, {
	// 			// 						animate: true,
	// 			// 						duration: 1.5
	// 			// 					});
	// 			// 				}
	// 			// 			} else {
	// 			// 				map.flyTo(map.getCenter(), 17, {
	// 			// 					animate: true,
	// 			// 					duration: 1
	// 			// 				});
	// 			// 			}
	// 			// 		}
	// 			// 	}
	// 			// 	this.value = "";
	// 			// });
	// 		}
	// 	});
	// }

	
	// // ---------------- Parcel Status ----------------
	// const parcelStatusSelect = root_element.querySelector('#multiSelectParcelStatus');
	// if (parcelStatusSelect) {
	// 	parcelStatusSelect.addEventListener('change', function () {
	// 		const value = this.value;
	// 		if (value && !filterState.parcel_status.includes(value)) {
	// 			filterState.parcel_status.push(value);
	// 			renderSelectedItems("#multiselect-parcel-status-container", filterState.parcel_status);
	// 		}
	// 		this.value = "";
	// 	});
	// }


	// // ---------------- Assigned ----------------
	// const assignedSelect = root_element.querySelector('#multiSelectAssigned');
	// if (assignedSelect) {
	// 	assignedSelect.addEventListener('change', function () {
	// 		const value = this.value;
	// 		if (value && !filterState.assigned.includes(value)) {
	// 			filterState.assigned.push(value);
	// 			renderSelectedItems("#multiselect-assigned-container", filterState.assigned);
	// 		}
	// 		this.value = "";
	// 	});
	// }

	
	// // ---------------- Economic Inactivity ----------------
	// const noActivityYes = root_element.querySelector('#noActivityYes');
	// const noActivityNo = root_element.querySelector('#noActivityNo');
	// if (noActivityYes && noActivityNo) {
	// 	function updateEconomicInactivity() {
	// 		if (noActivityYes.checked) filterState.economic_inactivity = 'yes';
	// 		else if (noActivityNo.checked) filterState.economic_inactivity = 'no';
	// 		else filterState.economic_inactivity = null;
	// 	}
	// 	noActivityYes.addEventListener('change', function () {
	// 		// if (this.checked) noActivityNo.checked = false;
	// 		updateEconomicInactivity();
	// 	});
	// 	noActivityNo.addEventListener('change', function () {
	// 		// if (this.checked) noActivityYes.checked = false;
	// 		updateEconomicInactivity();
	// 	});
	// }

	// ---------------- Helpers ----------------
	function renderSelectedItems(containerSelector, items) {
		const container = root_element.querySelector(containerSelector);
		container.innerHTML = "";
		items.forEach(item => {
			container.innerHTML += `
				<span class="selected-item badge m-1 custom-multiselect-color">
					${item} <a href="#" data-value="${item}" class="remove-item">×</a>
				</span>`;
		});
	
		container.querySelectorAll(".remove-item").forEach(el => {
			el.addEventListener("click", function (e) {
				e.preventDefault();
				const value = this.dataset.value;
				let key;
	
				if (containerSelector.includes("region")) {
					key = "region";
					filterState.region = null;
					resetMunicipality();
					$('#filterRegion').val('');
					$('.selected-item').remove();
				} 
				else if (containerSelector.includes("municipality")) {
					key = "municipalities";
					resetSection();
					filterState.municipalities = filterState.municipalities.filter(i => i !== value);
					map.flyTo(map.getCenter(), 13, {
						animate: true,
						duration: 1
					});
				} 
				else if (containerSelector.includes("section")) {
					key = "sections";
					resetParcel();
					filterState.sections = filterState.sections.filter(i => i !== value);
					map.flyTo(map.getCenter(), 15, {
						animate: true,
						duration: 1
					});
				} 
				else if (containerSelector.includes("parcel") && !containerSelector.includes("status")) {
					key = "parcels";
					filterState.parcels = filterState.parcels.filter(i => i !== value);
					map.flyTo(map.getCenter(), 17, {
						animate: true,
						duration: 1
					});
				} 
				else if (containerSelector.includes("assigned")) {
					key = "assigned";
					filterState.assigned = filterState.assigned.filter(i => i !== value);
				} 
				else if (containerSelector.includes("parcel-status")) {
					key = "parcel_status";
					filterState.parcel_status = filterState.parcel_status.filter(i => i !== value);
				}
	
				renderSelectedItems(containerSelector, filterState[key] || []);
			});
		});
	}
	function showSectionLoader() {
		root_element.querySelector('.section-loader').classList.remove('hidden');
	}
	
	function hideSectionLoader() {
		root_element.querySelector('.section-loader').classList.add('hidden');
	}
	
	function setMonthStartEndDates() {
		let today = new Date();
		let start = new Date(today.getFullYear(), today.getMonth(), 1);
		let end = new Date(today.getFullYear(), today.getMonth() + 1, 0);
		let fmt = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
		filterState.start_date = fmt(start);
		filterState.end_date = fmt(end);
		root_element.querySelector('#start-date').value = filterState.start_date;
		root_element.querySelector('#end-date').value = filterState.end_date;
	}

	// ---------------- Reset & Apply ----------------
	$("#resetFilter").click(function () {
		filterState.region = null;
		resetMunicipality();
		$('#filterRegion').val('');
		$('.selected-item').remove();
		setMonthStartEndDates();
		// map.flyTo([5.3063, -3.8026], 10, {
		// 	animate: true,
		// 	duration: 1.5
		// });
	});

	$("#applyFilter").click(function () {
		console.log("Applied Filter:", filterState);
		// frappe.call({
		// 	method: "strategy_custom_app.strategy_custom_app.page.thematic_map.thematic_map.get_filtered_data",
		// 	args: filterState,
		// 	callback: function (r) {
		// 		const resultsCounter = root_element.querySelector('#results-counter');
		// 		resultsCounter.innerText = `${r.message.total} ${__('Results')}`;
		// 	}
		// });
	});

	// ---------------- Init ----------------
	function init() {
		fetchRegion();
		setMonthStartEndDates();
		loadCadastralLayers();
	}
	init();
};
