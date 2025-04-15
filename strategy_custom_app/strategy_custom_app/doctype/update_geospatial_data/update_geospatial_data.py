# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from strategy_custom_app.strategy_custom_app.api.geoserver_layers import geospatial_data


		
def update_geo_data(args):
	municipality=args['municipality']
	user = args.get('user', 'Administrator')
	
	parcels = frappe.get_all(
		'Cadastral Parcel',
		filters={'municipality': municipality},
		fields=['name','longitude','latitude']
		)	
	total_parcels=len(parcels)
	batch_size=50
	updated_count=0
	
	frappe.publish_realtime(
				event='updating_cadastral_progress',
				message={'count': 0, 'total': total_parcels},
				user=user
			)
	
	for i in range(0, total_parcels, batch_size):
	
		try:
			batch_data=parcels[i:i + batch_size]
			for par in batch_data:
				try:
					updated_data=geospatial_data(par.get('latitude'),par.get('longitude'))

					frappe.db.set_value('Cadastral Parcel',par.get('name') , {
						'lots': updated_data.get('lots'),
						'ilots': updated_data.get('ilots'),
						'section':updated_data.get('section'),
						'cadastral_parcel_number':updated_data.get('cadastral_parcel_number'),
						'cadastral_parcel':updated_data.get('cadastral_parcel')
						})
					updated_count+=1
					frappe.publish_realtime(
						event='updating_cadastral_progress',
						message={'count': updated_count, 'total':total_parcels},
						user=user
						)
				except Exception as e:
					frappe.log_error("Exception occurred while updating cadastral parcel: " + str(e))
			
		except Exception as e:
			frappe.db.rollback()  # Rollback in case of an error
			frappe.log_error(f"Bulk Update Failed: {str(e)}")
			return False
		
class UpdateGeoSpatialData(Document):
	def on_submit(self):
		frappe.enqueue('strategy_custom_app.strategy_custom_app.doctype.update_geospatial_data.update_geospatial_data.update_geo_data',
				 args={'municipality':self.municipality,
		   'user': frappe.session.user},
				 queue='long',
				 timeout=600
                        )