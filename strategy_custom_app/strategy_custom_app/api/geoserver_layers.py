import frappe
import os
import requests
import urllib.parse
from shapely.geometry import shape
from requests.auth import HTTPBasicAuth
from strategy_custom_app.strategy_custom_app.api import url as URL
from pyproj import Transformer
from geopy.geocoders import Nominatim
from frappe import _
import geopandas as gpd
import json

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

# def update_the_property(cadastral_parcel,code):
#     municipality = frappe.get_value("Cadastral Parcel", cadastral_parcel, "municipality")
#     layer_name = frappe.get_value("Municipality",municipality,'visited_to_visit')
#     workspace, layer = layer_name.split(":")

#     update_single_centroid(workspace, layer_name, property_to_update, 'Visited', filter_property, cadastral_parcel)

@frappe.whitelist()
def get_thematic_layer_map_name_and_url():
    geoserver_layer_name_dict = frappe.db.get_list('Municipality',
        fields=['geoserver_thematic_map_layer']
    )
    return {"url": GEO_SERVER_URL, "layers": [g.geoserver_thematic_map_layer for g in geoserver_layer_name_dict]}


@frappe.whitelist()
def get_thematic_map_polygons_and_url(region, parcel_status=None, economic_activity=None):
    field_name = ""

    parcel_status = set(json.loads(parcel_status)) if parcel_status else set()
    if isinstance(parcel_status, str):
        parcel_status = tuple(json.loads(parcel_status))
    else:
        parcel_status = tuple(parcel_status) if parcel_status else tuple()

    if parcel_status:
        if 'thematic_map' in parcel_status:
            field_name = 'geoserver_thematic_map_layer'
        elif "Visitée(s)" in parcel_status and "À Visiter" not in parcel_status:
            field_name = "visited"
        elif "Visitée(s)" not in parcel_status and "À Visiter" in parcel_status:
            field_name = "to_visit"
        elif "Visitée(s)" in parcel_status and "À Visiter" in parcel_status:
            field_name = "visited_to_visit"

    if not field_name:
        frappe.throw(_('Layer Name Not Available'))

    geoserver_layer_name_dict = frappe.db.get_list(
        "Municipality",
        fields=[field_name],
        filters={"region": region}
    )

    return {
        "url": GEO_SERVER_URL,
        "layers": [g.get(field_name) for g in geoserver_layer_name_dict if g.get(field_name)],
    }


@frappe.whitelist()
def load_municipality_data(region_name: str):
    """Fetch municipality data dynamically based on mapping fields"""
    municipality = frappe.get_value(
        "Municipality",
        filters={"region": region_name},
        fieldname=["name", "section", "lots", "geom", "ilots", "num_parcel"],
        as_dict=True
    )
    if not municipality:
        frappe.throw(f"No municipality found for region {region_name}")

    cache = frappe.cache()
    cache_key = f"municipality:{municipality.name}"
    cached = cache.get_value(cache_key)
    if cached:
        return frappe.parse_json(cached)

    # Build dynamic propertyName string
    property_names = ",".join(
        f for f in [
            municipality.geom,
            municipality.section,
            municipality.lots,
            municipality.ilots,
            municipality.num_parcel
        ] if f
    )

    # Fetch GeoServer layer
    layer_name = frappe.db.get_value("Municipality", municipality.name, "geoserver_thematic_map_layer")
    if not layer_name:
        frappe.throw(f"GeoServer layer not found for {municipality.name}")

    workspace, layer = layer_name.split(":")
    wfs_url = f"{GEO_SERVER_URL}/geoserver/{workspace}/ows"

    params = {
        "service": "WFS",
        "version": "1.1.0",
        "request": "GetFeature",
        "typeName": layer_name,
        "outputFormat": "application/json",
        "srsName": "EPSG:4326",
        "propertyName": property_names
    }

    try:
        resp = requests.get(wfs_url, params=params, timeout=60)
        resp.raise_for_status()
        geojson = resp.json()

        # Load GeoJSON into GeoDataFrame
        gdf = gpd.GeoDataFrame.from_features(geojson["features"])

        # Ensure proper CRS
        gdf = gdf.set_crs("EPSG:4326", allow_override=True)

        # Initialize result structure
        result = {
            "municipality": {"name": municipality.name, "bbox": gdf.total_bounds.tolist()},
            "sections": {},
            "parcels": {},
        }

        # Vectorized spatial operations
        # Add section bounding boxes (bounding box for the whole section)
        if municipality.section in gdf.columns:
            section_groups = gdf.groupby(municipality.section)
            for sec, group in section_groups:
                # Compute the bounding box for the section (min/max bounds)
                bbox = group.total_bounds.tolist()
                result["sections"][sec] = {"bbox": bbox}

        # Add parcel centroids and organize them by section
        if municipality.num_parcel in gdf.columns:
            gdf["centroid"] = gdf.geometry.centroid
            gdf_parcels = gdf[[municipality.section, municipality.num_parcel, "centroid"]].copy()

            gdf_parcels = gdf_parcels.dropna(subset=[municipality.section, municipality.num_parcel, "centroid"])
            gdf_parcels = gdf_parcels[
                (gdf_parcels[municipality.section].astype(str).str.strip() != '') &
                (gdf_parcels[municipality.num_parcel].astype(str).str.strip() != '')
            ]

            if "parcels" not in result:
                result["parcels"] = {}

            for idx, row in gdf_parcels.iterrows():
                sec = row[municipality.section]
                parcel = row[municipality.num_parcel]
                centroid = row["centroid"]
                
                # Store centroid and parcel info
                if sec not in result["parcels"]:
                    result["parcels"][sec] = {}

                result["parcels"][sec][parcel] = {
                    "lat": centroid.y,
                    "lng": centroid.x,
                    "section": sec
                }

    except Exception:
        frappe.log_error(frappe.get_traceback(), "GeoServer WFS fetch failed")
        frappe.throw("Unable to fetch municipality data")

    # Cache the result for 10 minutes (600 seconds)
    cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)
    return result
