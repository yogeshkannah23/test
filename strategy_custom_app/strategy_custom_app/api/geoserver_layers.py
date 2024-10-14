import frappe
import os
import requests
import urllib.parse

from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.api import url as URL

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
