import pandas as pd
import frappe
import requests
import os
import re
import json

from requests.auth import HTTPBasicAuth
from io import StringIO

from strategy_custom_app.strategy_custom_app.api.url import get_geodata_formated

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")
GEO_SERVER_URL = 'https://geoserver.groupstrategy7.com'
GEO_SERVER_USERNAME='admin'
GEO_SERVER_PASSWORD='strategy@123'

def get_geodata_cadastrals(municipality):
    layer_name = get_layer_name(municipality)
    if layer_name:
        workspace = layer_name.split(':')[0]
        url = get_geodata_formated(layer_name, 'csv', workspace)
        response = get_data_from_api(url)
        create_cadastral_docs(response)
        frappe.msgprint("Successfully created the cadastrals")

def get_layer_name(municipality):
    return frappe.get_value('Municipality', municipality, 'geoserver_layer_name')

def create_cadastral_docs(geo_data):
    total = len(geo_data)
    frappe.publish_realtime(
                event='cadastral_create_progress',
                message={'count': 0, 'total': total}
            )
    for index, data in geo_data.iterrows():
        req = get_request(data)
        if req:
            doc = frappe.get_doc(req)
            doc.insert()
            print("Inserted", index, total)
        if index%50 == 0:
            frappe.publish_realtime(
                event='cadastral_create_progress',
                message={'count': index, 'total': total}
            )
    frappe.publish_realtime(
                event='cadastral_close_progress',
                message={'count': 0, 'total': total}
            )    

        
def get_data_from_api(url):
    try:
        response = requests.request("GET", url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD))
        if response.status_code == 200:
            res_text = response.text
            geo_data = pd.read_csv(StringIO(res_text))
            return geo_data
    except Exception as e:
        frappe.throw("Geoserver connection issue", e)
        

def get_request(data):
    coordinates = get_avreage_latitude(data)
    if coordinates:
        return {
            "doctype": "Cadastral Parcel",
            "section": get_section(data),
            "ilots": get_ilots(data),
            "lots": get_lots(data),
            "cadastral_parcel": get_cadastral_parcel(data),
            "survey": get_coordinate_json(coordinates),
            "cadastral_parcel_address": "Centre de tests PCR COVID-19, Rue Abli Mathieu, Cité Hibiscus, Échangeur Félix Houphouët Boigny (FHB), Marcory, Abidjan, Côte d’Ivoire",
            "user": "keerthana.murugesan@softsuave.com",
            "longitude": -3.989341,
            "latitude": 5.297222,
            "created_datetime": "2024-10-29 11:31:36",
            "status": "À faire"
        }
    
def get_section(data):
    name = ''
    if data.get('NUMERO_SEC'):
        name = 'NUMERO_SEC'

    elif data.get('SECTIONS'):
        name = 'SECTIONS'

    elif data.get('NOM_SECTIO'):
        name = 'NOM_SECTIO'

    if name:
        return check_field_data_is_not_nan(data, name)
    return ''

def get_ilots(data):
    if data.get('NUM_ILOTS'):
        return check_field_data_is_not_nan(data, 'NUM_ILOTS')
    return ''

def get_lots(data):
    name = ''

    if data.get('NUM_LOTS'):
        name = 'NUM_LOTS'

    if name:
        return check_field_data_is_not_nan(data, name)
    return ''

def get_cadastral_parcel(data):
    num_lots = ''
    num_parcel = ''

    if data.get('NUM_LOTS'):
        num_lots = check_field_data_is_not_nan(data, 'NUM_LOTS')
    if data.get('NUM_PARCEL'):
        num_parcel = check_field_data_is_not_nan(data, 'NUM_PARCEL')
    if data.get('NUM_PARC'):
        num_parcel = check_field_data_is_not_nan(data, 'NUM_PARC')


    if num_lots and num_parcel:
        return str(num_lots) + ' ' + str(num_parcel)
    return ''
    

def check_field_data_is_not_nan(data, field):
    return '' if pd.isna(data[field]) else data[field]

def get_coordinate_json(coordinates):
    return json.dumps({
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Point",
                    "coordinates": coordinates
                }
            }
        ]
    }).replace('"', '\"')

def get_avreage_latitude(data):
    coordinates_str = data.get('geom')
    try:
        if coordinates_str:
            coordinates_str = coordinates_str.replace('MULTIPOLYGON ', '').strip('()')
            coordinates_list = coordinates_str.split(', ')
            coordinates = [get_coordinates_from_str(coord) for coord in coordinates_list]

            avg_longitude = sum(coord[0] for coord in coordinates) / len(coordinates)
            avg_latitude = sum(coord[1] for coord in coordinates) / len(coordinates)

            centroid = [avg_longitude, avg_latitude]
            if check_cadastral_created(centroid, data):
                return None
            return centroid
    except Exception as e:
        return None

def check_cadastral_created(centroid, data):
    centroid_str = str(centroid) 
    is_coordinate_exist = frappe.db.get_value('Cadastral Parcel', [['survey', 'LIKE', f"%{centroid_str}%"]], ['name'])
    geodata_cadastral_parcel = get_cadastral_parcel(data)
    is_cadastral_parcel = frappe.db.get_value('Cadastral Parcel', [['cadastral_parcel', '=', geodata_cadastral_parcel]], ['name'])
    return is_coordinate_exist or is_cadastral_parcel

def get_coordinates_from_str(coord):
    try:
        coords_split = coord.split(' ')
        coords_float =[float(coord) if coord else 0.0 for coord in coords_split]
        return coords_float
    except Exception as e:
        print("Error occured while cooridinate")

@frappe.whitelist()
def create_cadastrals(municipality):
    get_geodata_cadastrals(municipality)