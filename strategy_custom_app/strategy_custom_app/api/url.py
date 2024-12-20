import os
from dotenv import load_dotenv

load_dotenv()

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")

GET_WORKSPACES = '/geoserver/rest/workspaces'
GET_THE_LAYERS_LIST = '/geoserver/rest/layers'
GET_WFS_LAYERS = f'{GEO_SERVER_URL}/geoserver/'

def get_geodata_formated(typeName, outputFormat, workspace):
    url = GET_WFS_LAYERS
    url = url + f'{workspace}/ows' + f"?service=WFS&version=1.0.0&request=GetFeature&typeName={typeName}&outputFormat={outputFormat}"
    return url

    