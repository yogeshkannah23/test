# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
from frappe.model.document import Document
from requests.auth import HTTPBasicAuth
import re

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

class Enterprise(Document):
    def validate(self):
        self.validate_ncc_tan()
        self.sanitize_fields(['ncc_tan', 'acronym', 'rccm_trade_and_personal_property_credit_register',
                              'unique_land_identifier_of_ivory_coast'])
        self.validate_unique_land_identifier()


    def validate_ncc_tan(self):
        if self.ncc_taxpayer_account_number == 'NCC existant':
            ncc_tan_value = self.ncc_tan
            ncc_pattern = r"^[A-Z][0-9]{7}$"

            if not re.match(ncc_pattern, ncc_tan_value):
                frappe.throw("Invalid NCC TAN format. It should start with a letter followed by 7 digits.")


    def sanitize_fields(self, fields):
        for field in fields:
            if hasattr(self, field):
                field_value = getattr(self, field)
                if not re.match(r'^[a-zA-Z0-9]*$', field_value):
                    frappe.throw(f"Invalid value for {field}. Only alphanumeric characters are allowed.")


    def validate_unique_land_identifier(doc):
        value = doc.unique_land_identifier_of_ivory_coast
        
        if len(value) > 20:
            truncated_value = value[:20]
            doc.unique_land_identifier_of_ivory_coast = truncated_value 
            frappe.throw("Only 20 characters are allowed. The value has been truncated.")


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