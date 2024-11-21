import frappe
import os
import requests
import urllib.parse

from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.api import url as URL
from pyproj import Proj, Transformer
from geopy.geocoders import Nominatim


GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")
GEO_SERVER_URL = 'https://geoserver.groupstrategy7.com'
GEO_SERVER_USERNAME='admin'
GEO_SERVER_PASSWORD='strategy@123'

@frappe.whitelist()
def get_layers():
    try:
        url = f"{GEO_SERVER_URL}{URL.GET_THE_LAYERS_LIST}"
        response = requests.get(url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD))

        if response.status_code == 200:
            layers = response.json()['layers']['layer']
            layer_names = [{'name': lay['name'], 'href': '/app/geoserver-layer/'+urllib.parse.quote(lay['name'])} for lay in layers]
            return layer_names
        else:
            frappe.logger().error("Unable to fetch geoserver layers")
    except Exception as e:
        pass

@frappe.whitelist()
def geospatial_data(lat, long):
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)

    x, y = transformer.transform(long, lat)
    buffer = 10
    min_x = x - buffer
    min_y = y - buffer
    max_x = x + buffer
    max_y = y + buffer

    bbox = f"{min_x},{min_y},{max_x},{max_y}"
    result = {}
    result['address'], result['region'], result['municipality'] = get_address(lat, long)
    if result['municipality'] == 'Aboisso':
        result.update(call_geoserver(bbox, 'lots_abiosso_update', 'lots_abiosso_update:Lot_Aboisso'))
    if result['municipality'] == 'Marcory':
        result.update(call_geoserver(bbox, 'donness_app_recensement_updates', 'donness_app_recensement_updates:lots'))
    if result['municipality'] == 'Dabou':
        result.update(call_geoserver(bbox, 'lots_dabou_update', 'lots_dabou_update:Ilot_Dabou'))
    
    return result

def get_address(lat, long):
    geolocator = Nominatim(user_agent="strategy")
    location = geolocator.reverse((lat, long), exactly_one=True)
    address_details = location.raw.get('address', {})
    return location.address, address_details.get('state'), address_details.get('city') or address_details.get('town') or address_details.get('village')

def call_geoserver(bbox, workspace, layer_name):
    url = f"https://geoserver.groupstrategy7.com/geoserver/{workspace}/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetFeatureInfo&FORMAT=image%2Fpng&TRANSPARENT=true&QUERY_LAYERS={layer_name}&STYLES&LAYERS={layer_name}&exceptions=application%2Fvnd.ogc.se_inimage&INFO_FORMAT=application/json&FEATURE_COUNT=50&X=50&Y=50&SRS=EPSG%3A32630&WIDTH=101&HEIGHT=101&BBOX={bbox}"

    payload = {}
    headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8,fr;q=0.7',
    'Connection': 'keep-alive',
    'Cookie': 'GS_FLOW_CONTROL=GS_CFLOW_6a9434e0:19271e07ab2:-55c3; remember-me=YWRtaW4lNDBkZWZhdWx0OjE3Mjk3NTA2NzE1MTQ6OWU5NDM2ZTkzOWYzNjZkOTQ4YjJmZmI3YjQyYjkyMzU; JSESSIONID=3AE9E14688758C687876E19F6D256D61; GS_FLOW_CONTROL=GS_CFLOW_6a9434e0:19271e07ab2:-55c3',
    'Referer': f'https://geoserver.groupstrategy7.com/geoserver/{workspace}/wms?service=WMS&version=1.1.0&request=GetMap&layers={layer_name}&bbox=389318.1550159744%2C582574.051204608%2C394296.992421971%2C588053.7373378754&width=697&height=768&srs=EPSG%3A32630&styles=&format=application/openlayers', 
    }

    response = requests.request("GET", url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD), headers=headers, data=payload)
    
    if response.status_code == 200:
        prop = response.json().get('features')
        if not prop:
            return {}
        prop = prop[0].get('properties')
        result = get_data_base_on_workspace(prop, workspace)

    else:
        result = {}
    return result

def get_data_base_on_workspace(prop, workspace):
    if workspace == 'donness_app_recensement_updates':
        return {
            'cadastral_parcel': prop.get('NUM_PARCEL') + " " + prop.get('CODE'),
            'lots': prop.get('NUM_LOTS'),
            'ilots': prop.get('NUM_ILOTS'),
            'section': prop.get('NUMERO_SEC')
        }
    elif workspace == 'lots_dabou_update':
        return {
                'cadastral_parcel': prop.get('NUM_PARCEL') + " " + prop.get('CENTROIDE'),
                'lots': prop.get('NUM_LOTS'),
                'ilots': prop.get('NUM_ILOTS'),
                'section': prop.get('NOM_SECTIO')
            }
    else:
        return {
                'cadastral_parcel': prop.get('NUM_PARC') + " " + prop.get('CENTROIDE'),
                'lots': prop.get('NUM_LOTS'),
                'ilots': prop.get('NUM_ILOTS'),
                'section': prop.get('SECTIONS')
            }