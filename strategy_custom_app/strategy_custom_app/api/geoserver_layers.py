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

    result = call_geoserver(bbox)
    result['address'] = get_address(lat, long)
    return result

def get_address(lat, long):
    geolocator = Nominatim(user_agent="strategy")
    location = geolocator.reverse((lat, long), exactly_one=True)
    return location.address

def call_geoserver(bbox):
    url = f"https://geoserver.groupstrategy7.com/geoserver/donness_app_recensement/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetFeatureInfo&FORMAT=image%2Fpng&TRANSPARENT=true&QUERY_LAYERS=donness_app_recensement%3ALOTS&STYLES&LAYERS=donness_app_recensement%3ALOTS&exceptions=application%2Fvnd.ogc.se_inimage&INFO_FORMAT=application/json&FEATURE_COUNT=50&X=50&Y=50&SRS=EPSG%3A32630&WIDTH=101&HEIGHT=101&BBOX={bbox}"

    payload = {}
    headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8,fr;q=0.7',
    'Connection': 'keep-alive',
    'Cookie': 'GS_FLOW_CONTROL=GS_CFLOW_6a9434e0:19271e07ab2:-55c3; remember-me=YWRtaW4lNDBkZWZhdWx0OjE3Mjk3NTA2NzE1MTQ6OWU5NDM2ZTkzOWYzNjZkOTQ4YjJmZmI3YjQyYjkyMzU; JSESSIONID=3AE9E14688758C687876E19F6D256D61; GS_FLOW_CONTROL=GS_CFLOW_6a9434e0:19271e07ab2:-55c3',
    'Referer': 'https://geoserver.groupstrategy7.com/geoserver/donness_app_recensement/wms?service=WMS&version=1.1.0&request=GetMap&layers=donness_app_recensement%3ALOTS&bbox=389318.1550159744%2C582574.051204608%2C394296.992421971%2C588053.7373378754&width=697&height=768&srs=EPSG%3A32630&styles=&format=application/openlayers',    # 'Sec-Fetch-Dest': 'iframe',
    # 'Sec-Fetch-Mode': 'navigate',
    # 'Sec-Fetch-Site': 'same-origin',
    # 'Sec-Fetch-User': '?1',
    # 'Upgrade-Insecure-Requests': '1',
    # 'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36',
    # 'sec-ch-ua': '"Google Chrome";v="129", "Not=A?Brand";v="8", "Chromium";v="129"',
    # 'sec-ch-ua-mobile': '?0',
    # 'sec-ch-ua-platform': '"Linux"'
    }

    response = requests.request("GET", url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD), headers=headers, data=payload)
    
    if response.status_code == 200:
        prop = response.json().get('features')
        if not prop:
            return {}
        prop = prop[0].get('properties')
        result = {
            'cadastral_parcel': prop.get('NUM PARCEL') + " " + prop.get('CODE'),
            'lots': prop.get('NUM LOTS'),
            'ilots': prop.get('NUM ILOTS'),
            'section': prop.get('NUMERO SEC')
        }

    else:
        result = {}
    return result

