import pandas as pd
import frappe
import requests
import os
import re
import json

from shapely.geometry import Point, Polygon
from requests.auth import HTTPBasicAuth
from io import StringIO
from datetime import datetime
from strategy_custom_app.strategy_custom_app.api.url import get_geodata_formated
from strategy_custom_app.strategy_custom_app.api.geoserver_layers import get_address
from pyproj import Transformer
from frappe import _

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

def get_geodata_cadastrals(municipality, section, lots=None, ilots=None, count=None):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        create_cadastral_docs(municipality, response, section, lots, ilots, count)
        if count:
            frappe.msgprint(_("Successfully created the cadastrals"))
        else:
            frappe.msgprint(_("No matching cadastral records to create as they already exist."))

def get_layer_name(municipality):
    return frappe.get_value('Municipality', municipality, 'geoserver_layer_name')

def get_lots_from_dict(lots):
    if lots:
        lots_dict = json.loads(lots)
        return [l.get('option') for l in lots_dict]
    return []

def get_ilots_from_dict(ilots):
    if ilots:
        ilots_dict = json.loads(ilots)
        return [l.get('option') for l in ilots_dict]
    return []

def create_cadastral_docs(municipality, geo_data, section, lots=None, ilots=None, count=None):
    section_name, lots_name, ilots_name = frappe.db.get_value('Municipality', municipality, ['section', 'lots', 'ilots'])
    if section_name:
        if not (lots or ilots):
            geo_data = geo_data[(geo_data[section_name] == section)]
        else:
            geo_data = geo_data[(geo_data[section_name] == section) & (geo_data[lots_name].isin(get_lots_from_dict(lots))) | (geo_data[ilots_name].isin(get_ilots_from_dict(ilots)))]
        
        if count:
            frappe.publish_realtime(
                        event='cadastral_create_progress',
                        message={'count': 0, 'total': count},
                        user=frappe.session.user
                    )
            i = 0
        for index, data in geo_data.iterrows():
            req = get_request(data, municipality)
            if req:
                doc = frappe.get_doc(req)
                doc.insert()
                i = i+1    
                frappe.publish_realtime(
                    event='cadastral_create_progress',
                    message={'count': i, 'total': count},
                    user=frappe.session.user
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
        

def get_request(data, municipality):
    geom_name, section_name, lots_name, ilots_name, num_parcel, code = frappe.db.get_value('Municipality', municipality, ['geom', 'section', 'lots', 'ilots', 'num_parcel',  'code'])
    coordinates = get_avreage_latitude(data, geom_name ,num_parcel, code)
    if coordinates:
        longitude,latitude = coordinates[0],coordinates[1]
        return {
            "doctype": "Cadastral Parcel",
            "section": check_field_data_is_not_nan(data, section_name),
            "ilots": check_field_data_is_not_nan(data, ilots_name),
            "lots": check_field_data_is_not_nan(data, lots_name),
            "cadastral_parcel": get_cadastral_parcel(data, num_parcel, code),
            "survey": get_coordinate_json(coordinates),
            "longitude": longitude,
            "latitude": latitude,
            "status": "À faire",
            "created_datetime":datetime.now()
        }



def get_cadastral_parcel(data, num_parcel, code):
    return str(check_field_data_is_not_nan(data, num_parcel)) + ' ' + str(check_field_data_is_not_nan(data, code))
    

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

def get_avreage_latitude(data, geom_name, num_parcel, code):
    coordinates_str = data.get(geom_name)
    try:
        if coordinates_str:
            coordinates_str = coordinates_str.replace('MULTIPOLYGON ', '').strip('()')
            coordinates_list = coordinates_str.split(', ')
            coordinates = [get_coordinates_from_str(coord) for coord in coordinates_list]

            polygon = Polygon(coordinates)
            centroid_x, centroid_y = polygon.centroid.x, polygon.centroid.y

            transformer = Transformer.from_crs('EPSG:32630', "EPSG:4326", always_xy=True)
            centroid_lon, centroid_lat = transformer.transform(centroid_x, centroid_y)

            centroid = [centroid_lon, centroid_lat]
            if check_cadastral_created(centroid, data, num_parcel, code):
                return None
            return centroid
    except Exception as e:
        return None

def check_cadastral_created(centroid, data, num_parcel, code):
    
    centroid_str = str(centroid) 
    is_coordinate_exist = frappe.db.get_value('Cadastral Parcel', [['survey', 'LIKE', f"%{centroid_str}%"]], ['name'])
    geodata_cadastral_parcel = get_cadastral_parcel(data, num_parcel, code)
    is_cadastral_parcel = frappe.db.get_value('Cadastral Parcel', [['cadastral_parcel', '=', geodata_cadastral_parcel]], ['name'])
    return is_coordinate_exist or is_cadastral_parcel

def get_coordinates_from_str(coord):
    try:
        coords_split = coord.split(' ')
        coords_float =[float(coord) if coord else 0.0 for coord in coords_split]
        return coords_float
    except Exception as e:
        print("Error occured while cooridinate")


def get_api_data_from_municipality(muncipality):
    layer_name = get_layer_name(muncipality)
    if layer_name:
        workspace = layer_name.split(':')[0]
        url = get_geodata_formated(layer_name, 'csv', workspace)
        return url


def get_the_geospatial_data_section_wise(municipality):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        return process_and_get_specific_geo_data(response, municipality, 'section')


def get_the_geospatial_data_lots_wise(municipality, section_value):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        return process_and_get_specific_geo_data(response, municipality, 'lots', section_value)


def get_the_geospatial_data_ilots_wise(municipality, section_value):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        return process_and_get_specific_geo_data(response, municipality, 'ilots', section_value)


def get_count_cads(municipality, section=None, lots=None, ilots=None):
    url = get_api_data_from_municipality(municipality)
    if url:
        geo_data = get_data_from_api(url)
        section_name, lots_name, ilots_name, geom_name, num_parcel, code = frappe.db.get_value('Municipality', municipality, ['section', 'lots', 'ilots', 'geom', 'num_parcel', 'code'])
        if section_name:
            if not (json.loads(lots) or json.loads(ilots)):
                geo_data = geo_data[(geo_data[section_name] == section)]
            else:
                geo_data = geo_data[(geo_data[section_name] == section) & (geo_data[lots_name].isin(get_lots_from_dict(lots))) | (geo_data[ilots_name].isin(get_ilots_from_dict(ilots)))]
            total_valid_cads_count = sum(
                    1 for _, data in geo_data.iterrows() if get_avreage_latitude(data, geom_name, num_parcel, code)
                )
            return total_valid_cads_count

def process_and_get_specific_geo_data(geo_data, muncipality, attr, section_value = None):
    if attr == 'section':
        name = frappe.db.get_value('Municipality', muncipality, attr)
        if name:
            return geo_data[[name]].dropna().squeeze().unique()
    elif attr == 'lots':
        section_name, lots_name = frappe.db.get_value('Municipality', muncipality, ['section', 'lots'])
        if section_name and lots_name:
            try:
                return geo_data[geo_data[section_name] == section_value][[lots_name]].dropna().squeeze().unique()
            except AttributeError as e:
                geodata = geo_data[geo_data[section_name] == section_value][[lots_name]].dropna().squeeze()
                if type(geodata) == str:
                    return [geodata]

    elif attr == 'ilots':
        section_name, lots_name, ilots_name = frappe.db.get_value('Municipality', muncipality, ['section', 'lots', 'ilots'])
        if section_name and lots_name and ilots_name:
            try:
                return geo_data[(geo_data[section_name] == section_value)][[ilots_name]].dropna().squeeze().unique()
            except AttributeError as e:
                geodata =  geo_data[(geo_data[section_name] == section_value)][[ilots_name]].dropna().squeeze()
                if type(geodata) == str:
                    return [geodata]




@frappe.whitelist()
def create_cadastrals(municipality, section, lots=None, ilots=None, count=None):
    get_geodata_cadastrals(municipality, section, lots, ilots, count)