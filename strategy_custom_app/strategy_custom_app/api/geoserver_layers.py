import frappe
import os
import requests

from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.api import url as URL

# env_data = frappe.get_hooks()

# GEO_SERVER_URL = env_data.get("GEO_SERVER_URL")[0] if env_data.get("GEO_SERVER_URL") else None
# GEO_SERVER_USERNAME = env_data.get("GEO_SERVER_USERNAME")[0] if env_data.get("GEO_SERVER_USERNAME") else None
# GEO_SERVER_PASSWORD = env_data.get("GEO_SERVER_PASSWORD")[0] if env_data.get("GEO_SERVER_PASSWORD") else None

GEO_SERVER_URL = 'https://geoserver.groupstrategy7.com'
GEO_SERVER_USERNAME='admin'
GEO_SERVER_PASSWORD='strategy@123'

@frappe.whitelist()
def get_layers():

    url = f"{GEO_SERVER_URL}{URL.GET_THE_LAYERS_LIST}"
    response = requests.get(url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD))

    if response.status_code == 200:
        layers = response.json()['layers']['layer']
        layer_names = [{'name': lay['name'], 'href': '/app/geoserver-layer?layer='+lay['name']} for lay in layers]
        return layer_names
    else:
        frappe.logger().error("Unable to fetch geoserver layers")


@frappe.whitelist(allow_guest=True)
def get_env_variables():
    GEO_SERVER_URL= os.getenv('GEO_SERVER_URL')
    GEO_SERVER_USERNAME= os.getenv('GEO_SERVER_USERNAME')
    GEO_SERVER_PASSWORD= os.getenv('GEO_SERVER_PASSWORD')

    return {
        "GEO_SERVER_URL": GEO_SERVER_URL,
        "GEO_SERVER_USERNAME": GEO_SERVER_USERNAME,
        "GEO_SERVER_PASSWORD": GEO_SERVER_PASSWORD
    }
