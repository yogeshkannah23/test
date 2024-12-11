GET_WORKSPACES = '/geoserver/rest/workspaces'
GET_THE_LAYERS_LIST = '/geoserver/rest/layers'
GET_WFS_LAYERS = f'https://geoserver.groupstrategy7.com/geoserver/'

def get_geodata_formated(typeName, outputFormat, workspace):
    url = GET_WFS_LAYERS
    url = url + f'{workspace}/ows' + f"?service=WFS&version=1.0.0&request=GetFeature&typeName={typeName}&outputFormat={outputFormat}"
    return url

    