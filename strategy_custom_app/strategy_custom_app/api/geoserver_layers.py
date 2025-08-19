import frappe
import os
import requests
import urllib.parse

from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.api import url as URL
from pyproj import Transformer
from geopy.geocoders import Nominatim
from frappe import _

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")


@frappe.whitelist()
def get_env():
    return {"url": GEO_SERVER_URL}

@frappe.whitelist()
def get_cadastral_parcel_layer_map_name_and_url():
    geoserver_layer_name_dict = frappe.db.get_list('Municipality',
        fields=['geoserver_layer_name']
    )
    return {"url": GEO_SERVER_URL, "layers": [g.geoserver_layer_name for g in geoserver_layer_name_dict]}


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
    result['address'], result['region'], municipality= get_address(lat, long)
    layer= None
    if municipality:
        layer = frappe.db.get_value('Municipality', municipality, 'geoserver_layer_name')
        if layer:
            result['municipality'] = municipality

    if not layer:
        region_municipality_map = {
        'Abidjan': 'Marcory',
        'Lagunes': 'Dabou',
        'Comoé': 'Aboisso',
        'Savanes': 'Korhogo'
        }
        mapped_municipality = region_municipality_map.get(result['region'])
        if mapped_municipality:
            layer = frappe.db.get_value('Municipality', mapped_municipality, 'geoserver_layer_name')
            if layer:
                result['municipality'] = mapped_municipality

    if layer:
        layer_part1, layer_part2 = layer.split(":")
        result.update(call_geoserver(bbox, layer_part1, layer, result['municipality']))
    else:
        result['error'] = "Municipality does not exist for the given coordinates."
    
    return result

def get_address(lat, long):
    geolocator = Nominatim(user_agent="strategy", timeout=60)
    state_loc= geolocator.reverse((lat, long), exactly_one=True, zoom=5)
    state_det=state_loc.raw.get('address',{})  
    location = geolocator.reverse((lat, long), exactly_one=True)
    address_detail = location.raw.get('address',{})    
    return location.address, state_det.get('state'), address_detail.get('city') or address_detail.get('village') or address_detail.get('town')


def call_geoserver(bbox, workspace, layer_name, municipality):
    url = f"{GEO_SERVER_URL}/geoserver/{workspace}/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetFeatureInfo&FORMAT=image%2Fpng&TRANSPARENT=true&QUERY_LAYERS={layer_name}&STYLES&LAYERS={layer_name}&exceptions=application%2Fvnd.ogc.se_inimage&INFO_FORMAT=application/json&FEATURE_COUNT=50&X=50&Y=50&SRS=EPSG%3A32630&WIDTH=101&HEIGHT=101&BBOX={bbox}"

    payload = {}
    headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8,fr;q=0.7',
    'Connection': 'keep-alive',
    'Cookie': 'GS_FLOW_CONTROL=GS_CFLOW_6a9434e0:19271e07ab2:-55c3; remember-me=YWRtaW4lNDBkZWZhdWx0OjE3Mjk3NTA2NzE1MTQ6OWU5NDM2ZTkzOWYzNjZkOTQ4YjJmZmI3YjQyYjkyMzU; JSESSIONID=3AE9E14688758C687876E19F6D256D61; GS_FLOW_CONTROL=GS_CFLOW_6a9434e0:19271e07ab2:-55c3',
    'Referer': f'{GEO_SERVER_URL}/geoserver/{workspace}/wms?service=WMS&version=1.1.0&request=GetMap&layers={layer_name}&bbox=389318.1550159744%2C582574.051204608%2C394296.992421971%2C588053.7373378754&width=697&height=768&srs=EPSG%3A32630&styles=&format=application/openlayers', 
    }

    response = requests.request("GET", url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD), headers=headers, data=payload)
    
    if response.status_code == 200:
        prop = response.json().get('features')
        if not prop:
            return {}
        prop = prop[0].get('properties')
        result = get_data_base_on_workspace(prop, municipality)

    else:
        result = {}
    return result

def get_data_base_on_workspace(prop, municipality):
    geom_name, section_name, lots_name, ilots_name, num_parcel, code, said = frappe.db.get_value('Municipality', municipality, ['geom', 'section', 'lots', 'ilots', 'num_parcel',  'code', 'said'])

    return {
        'cadastral_parcel': get_cadastral(prop, code, num_parcel),
        'lots': prop.get(lots_name) or '',
        'ilots': prop.get(ilots_name) or '',
        'section': prop.get(section_name) or '',
        'cadastral_parcel_number': prop.get(num_parcel) or '',
        'said': prop.get(said) or ''
    }

def get_section(prop):
    return prop.get('NUMERO_SEC') or prop.get('NOM_SECTIO') or prop.get('SECTIONS')

def get_cadastral(prop, code, num_parcel):
    code_val = prop.get(code)
    parcel_val = prop.get(num_parcel)

    if parcel_val and code_val:
        return f"{parcel_val} {code_val}"
    return parcel_val or code_val
    