import frappe
import requests
from requests.auth import HTTPBasicAuth
from frappe import _
from frappe.utils import escape_html

USERNAME= 'admin'
PASSWORD= 'myawesomegeoserver'
# GEO_SERVER_URL = 'http://0.0.0.0:8600/geoserver/rest'
GEO_SERVER_URL = 'https://rnril-183-83-49-10.a.free.pinggy.link/geoserver/rest'


@frappe.whitelist()
def get_geoserver_data():
    username = 'admin'
    password = 'myawesomegeoserver'
    
    # try:
    #     data = requests.get("http://0.0.0.0:8600/geoserver/rest/layers", auth=(username, password))
    # except Exception as e:
    #     print(e)

    return "success"
    

@frappe.whitelist()
def create_workspace(workspace_name='my_workspace_1'):
    url = f"{GEO_SERVER_URL}/workspaces"
    xml = f"<workspace><name>{workspace_name}</name></workspace>"
    headers = {'Content-Type': 'application/xml'}
    response = requests.post(url, data=xml, headers=headers, auth=HTTPBasicAuth(USERNAME, PASSWORD))
    
    if response.status_code == 201:
        return(f"Workspace '{workspace_name}' created successfully.")
    else:
        return(f"Failed to create workspace: {response.text}")
    

@frappe.whitelist()
def create_datastore(workspace_name='my_workspace', datastore_name='test-1', shapefile_path='./SECTION_NET.shp'):
    url = f"{GEO_SERVER_URL}/workspaces/{workspace_name}/datastores"
    xml = f"""
    <dataStore>
        <name>{datastore_name}</name>
        <type>Shapefile</type>
        <connectionParameters>
            <param>url</param>
            <value>file:{shapefile_path}</value>
        </connectionParameters>
    </dataStore>
    """
    headers = {'Content-Type': 'application/xml'}
    response = requests.post(url, data=xml, headers=headers, auth=HTTPBasicAuth(USERNAME, PASSWORD))
    
    if response.status_code == 201:
        print(f"Data store '{datastore_name}' created successfully.")
    else:
        print(f"Failed to create data store: {response.text}")

# # Example usage:
# create_datastore('my_workspace', 'my_datastore', '/path/to/your/cadastral_plot.shp')
