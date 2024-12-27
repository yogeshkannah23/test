# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
from frappe.model.document import Document
from requests.auth import HTTPBasicAuth
import json


from strategy_custom_app.strategy_custom_app.api.constant import get_address
from strategy_custom_app.strategy_custom_app.api.geoserver import (
    get_the_geospatial_data_section_wise, 
    get_the_geospatial_data_lots_wise,
    get_the_geospatial_data_ilots_wise,
    get_count_cads,
    get_geodata_cadastrals
    )

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

def get_permission_query_conditions(user):
    if user == 'Administrator' or "Survey Admin" in frappe.get_roles(frappe.session.user):
        return ""

    else:
        return f"""(`tabCadastral Parcel`.name IN (SELECT DISTINCT parent FROM `tabCadastral Emails`  as ts
        WHERE parentfield in ('said_chiefs', 'plate_investigators', 'supervisors', 'investigators') AND ts.email = '{user}')
        )"""


class CadastralParcel(Document):
    pass
	# def after_insert(self):
    #         frappe.enqueue('strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.short_set_details', 
    #                        args={'self': self},
    #                        queue='long',
    #                        timeout=20
    #                        )
		

def short_set_details(args):
    self = args['self']
    result = dict()
    if self.longitude and self.latitude:
        result['address'], result['region'], result['municipality'] = get_address(self.latitude,self.longitude)
        doc = frappe.get_doc('Cadastral Parcel', self.name)
        print(self.name)
        doc.cadastral_parcel_address = result['address']
        doc.region = result['region']
        doc.municipality = result['municipality']
        doc.save()
        frappe.db.commit()

@frappe.whitelist()
def get_enterpresis(parent):
	enterprises = frappe.db.get_list(
		"Enterprise",
		filters={"cadastral_parent": parent},
		fields=["name", "name_or_business_name"]
	)

	return {'enterprises': enterprises, "flag": len(enterprises) > 0}

    


@frappe.whitelist()
def fetch_geoserver_layers():
    try:
        url = (
            f"{GEO_SERVER_URL}/geoserver/donness_app_recensement/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            "layers=donness_app_recensement:donness_section_lots_ilots&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['SECTION']['geometries']
        response = [geometry['properties'].get('NOM SECTIO') for geometry in layer if geometry['properties'].get('NOM SECTIO')]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None


@frappe.whitelist()
def fetch_ilots_layers(section):
    try:
        url = (
            f"{GEO_SERVER_URL}/geoserver/donness_app_recensement/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            "layers=donness_app_recensement:donness_section_lots_ilots&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['ILOTS']['geometries']
        response = [geometry['properties'].get('NUM ILOTS') for geometry in layer if geometry['properties'].get('NUM SECTIO') == section ]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None
    

@frappe.whitelist()
def fetch_lots_layers(section, ilots):
    try:
        url = (
            f"{GEO_SERVER_URL}/geoserver/donness_app_recensement/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            "layers=donness_app_recensement:donness_section_lots_ilots&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['LOTS']['geometries']

        response = [geometry['id'] for geometry in layer 
                    if geometry['properties'].get('NUMERO SEC') == section and geometry['properties'].get('NUM ILOTS') == ilots]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None
    

@frappe.whitelist()
def fetch_cadastral_layers(lots):
    try:
        workspace = 'donness_app_recensement_updates'
        layer_name = 'donness_app_recensement_updates:lots'
        url = (
            f"{GEO_SERVER_URL}/geoserver/{workspace}/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            f"layers={layer_name}&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['LOTS']['geometries']

        response = [f"{geometry['properties'].get('NUM PARCEL')} {geometry['properties'].get('CODE')}" for geometry in layer 
                    if geometry['id'] == lots]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None

@frappe.whitelist()
def bulk_update_multi_select(docs, said_chiefs=[], supervisors=[], investigators=[], plate_investigators=[]):
    doc_list = json.loads(docs) 
    said_chiefs_data = json.loads(said_chiefs) if isinstance(said_chiefs, str) else said_chiefs
    supervisors_data = json.loads(supervisors) if isinstance(supervisors, str) else supervisors
    investigators_data = json.loads(investigators) if isinstance(investigators, str) else investigators
    plate_investigators_data = json.loads(plate_investigators) if isinstance(plate_investigators, str) else plate_investigators

    for docname in doc_list:
        doc = frappe.get_doc('Cadastral Parcel', docname.get('name'))

        for row in said_chiefs_data:
            doc.append('said_chiefs', {
                'email': row.get('email'),  
                'name': row.get('name')    
            })

        for row in supervisors_data:
            doc.append('supervisors', {
                'email': row.get('email'),
                'name': row.get('name')
            })

        for row in investigators_data:
            doc.append('investigators', {
                'email': row.get('email'),
                'name': row.get('name')
            })
        
        for row in plate_investigators_data:
            doc.append('plate_investigators', {
                'email': row.get('email'),
                'name': row.get('name')
            })
        
        doc.save()

    frappe.db.commit()  
    return True


@frappe.whitelist()
def get_user_list_based_on_role(role_name):
    user_data = frappe.get_all(
        "Has Role",
        filters={"role": role_name},
        fields=["parent"]
    )

    user_list = [user['parent'] for user in user_data]

    return user_list


@frappe.whitelist()
def get_municipality_based_on_region(region):
    municipality = frappe.db.get_list("Municipality", filters=[["region", "=", region]])
    return [m.name for m in municipality]

@frappe.whitelist()
def get_section_based_on_municipality(municipality):
    return get_the_geospatial_data_section_wise(municipality)

@frappe.whitelist()
def get_lots_based_on_section(municipality, section):
    return get_the_geospatial_data_lots_wise(municipality, section)

@frappe.whitelist()
def get_ilots_based_on_section(municipality, section):
    return get_the_geospatial_data_ilots_wise(municipality, section)

@frappe.whitelist()
def get_count(municipality, section=None, lots=None, ilots=None):
    return get_count_cads(municipality, section, lots, ilots)


@frappe.whitelist()
def create_cadastrals(region, municipality, section=None, lots=None, ilots=None, count=None):
    get_geodata_cadastrals(region, municipality, section, lots, ilots, count)