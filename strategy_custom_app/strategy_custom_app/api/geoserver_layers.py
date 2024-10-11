import frappe
import os
import requests

from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.api import url as URL


def get_workspace():
    url = f"{GEO_SERVER_URL} + {url.GEO_SERVER_URL}"

@frappe.whitelist()
def get_layers():

    url = f"{GEO_SERVER_URL}{URL.GET_THE_LAYERS_LIST}"
    response = requests.get(url, auth=HTTPBasicAuth(USERNAME, PASSWORD))

    if response.status_code == 200:
        layers = response.json()['layers']['layer']
        layer_names = [{'name': lay['name'], 'href': '/app/geoserver-layer?layer='+lay['name']} for lay in layers]
        return layer_names
    else:
        frappe.logger().error("Unable to fetch geoserver layers")
        
        
