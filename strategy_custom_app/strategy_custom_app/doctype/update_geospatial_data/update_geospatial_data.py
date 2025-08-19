# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from strategy_custom_app.strategy_custom_app.api.geoserver_layers import geospatial_data

def update_geo_data_queue(args):
	total_parcels=args.get('total_parcels')
	user=args.get('user')
	batch_data=args.get('batch_data')

		
	for par in batch_data:
		try:
			updated_data=geospatial_data(par.get('latitude'),par.get('longitude'))

			frappe.db.set_value('Cadastral Parcel',par.get('name') , {
				'lots': updated_data.get('lots'),
				'ilots': updated_data.get('ilots'),
				'section':updated_data.get('section'),
				'cadastral_parcel_number':updated_data.get('cadastral_parcel_number'),
				'cadastral_parcel':updated_data.get('cadastral_parcel'),
				'said':updated_data.get('said')
				})
			updated_count+=1
		except Exception as e:
			frappe.log_error("Exception occurred while updating cadastral parcel: " + str(e))
	

		
def update_geo_data(args):
	municipality=args.get('municipality')
	user = args.get('user', 'Administrator')
	
	parcels = frappe.get_all(
		'Cadastral Parcel',
		filters={'municipality': municipality},
		fields=['name','longitude','latitude']
		)	
	total_parcels=len(parcels)
	batch_size=50

	for i in range(0, total_parcels, batch_size):
		try:
			batch_data=parcels[i:i + batch_size]
			frappe.enqueue('strategy_custom_app.strategy_custom_app.doctype.update_geospatial_data.update_geospatial_data.update_geo_data_queue',
					args={'parcels':parcels,
		   		'batch_data':batch_data,
				'batch_size': batch_size,
				'total_parcels':total_parcels,
				'user':user},
					queue='long',
					timeout=600
							)
		except Exception as e:
			frappe.db.rollback()
			frappe.log_error(f"Bulk Update Failed: {str(e)}")
			return False	

class UpdateGeoSpatialData(Document):
	def on_submit(self):
		update_geo_data({'municipality':self.municipality,
		   'user': frappe.session.user})
