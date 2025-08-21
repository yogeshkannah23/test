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
    municipality = args.get('municipality')
    user = args.get('user', 'Administrator')
    start_date = args.get('start_date')
    end_date = args.get('end_date')
    said_status = args.get('said_status')  

    conditions = ["municipality = %s"]
    values = [municipality]

    if start_date and end_date:
        conditions.append("DATE(creation) BETWEEN %s AND %s")
        values.extend([start_date, end_date])

    if said_status == "Without SAID":
        conditions.append("(said IS NULL OR said = '')")

    where_clause = " AND ".join(conditions)

    parcels = frappe.db.sql(f"""
        SELECT name, longitude, latitude
        FROM `tabCadastral Parcel`
        WHERE {where_clause}
    """, values, as_dict=True)

    total_parcels = len(parcels)
    batch_size = 50

    for i in range(0, total_parcels, batch_size):
        try:
            batch_data = parcels[i:i + batch_size]
            frappe.enqueue(
                'strategy_custom_app.strategy_custom_app.doctype.update_geospatial_data.update_geospatial_data.update_geo_data_queue',
                args={
                    'batch_data': batch_data,
                    'batch_size': batch_size,
                    'total_parcels': total_parcels,
                    'user': user
                },
                queue='long',
                timeout=600
            )
        except Exception as e:
            frappe.db.rollback()
            frappe.log_error(f"Bulk Update Failed: {str(e)}")
            return False


class UpdateGeoSpatialData(Document):
    def on_submit(self):
        update_geo_data({'municipality': self.municipality,
            'user': frappe.session.user,
            'start_date': self.start_date if hasattr(self, 'start_date') else None,
            'end_date': self.end_date if hasattr(self, 'end_date') else None,
            'said_status': getattr(self, 'said_status', None) 
        })
        

@frappe.whitelist()
def get_parcel_count(municipality, start_date=None, end_date=None, said_status=None):
    conditions = ["municipality = %s"]
    values = [municipality]

    if start_date and end_date:
        conditions.append("DATE(creation) BETWEEN %s AND %s")
        values.extend([start_date, end_date])

    if said_status == "Without SAID":
        conditions.append("(said IS NULL OR said = '')")

    query = f"""
        SELECT COUNT(*)
        FROM `tabCadastral Parcel`
        WHERE {" AND ".join(conditions)}
    """
    count = frappe.db.sql(query, values)[0][0]
    return count or 0


