# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
from frappe.model.document import Document
from requests.auth import HTTPBasicAuth

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

class Enterprise(Document):
    def on_update(self):
        if self.cadastral_parent:
            frappe.get_doc({
            'doctype': 'Cadastral Parcel Enterprise',
            'enterprise': self.name,
            'parent': self.cadastral_parent,
            'parentfield': 'enterprise',
            'parenttype': 'Cadastral Parcel'
        }).insert(ignore_permissions=True)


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

        response = [f"{geometry['properties'].get('NUM PARCEL')} {geometry['properties'].get('CODE')}" for geometry in layer 
                    if geometry['id'] == lots]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None