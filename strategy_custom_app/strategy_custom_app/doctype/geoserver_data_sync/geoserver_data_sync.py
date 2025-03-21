# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from strategy_custom_app.strategy_custom_app.api.update_cadastral_from_geoserver import sync_cadastral_data_from_geoserver


class GeoserverDataSync(Document):
	def validate(self):
		
		frappe.enqueue('strategy_custom_app.strategy_custom_app.strategy_custom_app.api.update_cadastral_from_geoserver.sync_cadastral_data_from_geoserver', 
				args={'layer_name': self.layer_name,
						'municipality': self.municipality
				},
				queue='long',
				timeout=6200
				)
