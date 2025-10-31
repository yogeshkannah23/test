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


@frappe.whitelist()
def get_thematic_layer_map_name_and_url():
    geoserver_layer_name_dict = frappe.db.get_list(
        'Municipality',
        fields=['geoserver_thematic_map_layer', 'default_style']
    )
    return {
        "url": GEO_SERVER_URL,
        "layers": [g['geoserver_thematic_map_layer'] for g in geoserver_layer_name_dict],
        "style": [g['default_style'] for g in geoserver_layer_name_dict]
    }

@frappe.whitelist()
def get_thematic_map_parcel_status(region, parcel_status):

    style_field = ""

    if isinstance(parcel_status, str):
        parcel_status = tuple(json.loads(parcel_status))
    else:
        parcel_status = tuple(parcel_status) if parcel_status else tuple()

    if parcel_status:
        if 'thematic_map' in parcel_status:
            style_field = 'default_style'
        elif "Visitée" in parcel_status and "À Visiter" not in parcel_status:
            style_field = "visited"
        elif "Visitée" not in parcel_status and "À Visiter" in parcel_status:
            style_field = "to_visit"
        elif "Visitée" in parcel_status and "À Visiter" in parcel_status:
            style_field = "visited_to_visit"

    if not style_field:
        frappe.throw(_('Layer Name Not Available'))

    # Dynamically include style_field in the query
    fields = ['geoserver_thematic_map_layer', style_field]

    geoserver_layer_name_dict = frappe.db.get_list(
        "Municipality",
        fields=fields,
        filters={"region": region}
    )

    return {
        "url": GEO_SERVER_URL,
        "layers": [g.get('geoserver_thematic_map_layer') for g in geoserver_layer_name_dict if g.get('geoserver_thematic_map_layer')],
        "style": [g.get(style_field) for g in geoserver_layer_name_dict if g.get(style_field)]
    }


@frappe.whitelist()
def get_thematic_map_assigned_status(region, assigned_status):

    style_field = ""

    if isinstance(assigned_status, str):
        assigned_status = tuple(json.loads(assigned_status))
    else:
        assigned_status = tuple(assigned_status) if assigned_status else tuple()

    if assigned_status:
        if 'thematic_map' in assigned_status:
            style_field = 'default_style'
        elif "Yes" in assigned_status and "No" not in assigned_status:
            style_field = "assigned_yes"
        elif "Yes" not in assigned_status and "No" in assigned_status:
            style_field = "assigned_no"
        elif "Yes" in assigned_status and "No" in assigned_status:
            style_field = "assigned_style"

    if not style_field:
        frappe.throw(_('Layer Name Not Available'))

    fields = ['geoserver_thematic_map_layer', style_field]

    geoserver_layer_name_dict = frappe.db.get_list(
        "Municipality",
        fields=fields,
        filters={"region": region}
    )

    return {
        "url": GEO_SERVER_URL,
        "layers": [g.get('geoserver_thematic_map_layer') for g in geoserver_layer_name_dict if g.get('geoserver_thematic_map_layer')],
        "style": [g.get(style_field) for g in geoserver_layer_name_dict if g.get(style_field)]
    }


@frappe.whitelist()
def get_thematic_map_economic_activity(region, economic_activity):

    style_field = ""

    if isinstance(economic_activity, str):
        economic_activity = tuple(json.loads(economic_activity))
    else:
        economic_activity = tuple(economic_activity) if economic_activity else tuple()

    if economic_activity:
        if 'thematic_map' in economic_activity:
            style_field = 'default_style'
        elif "Yes" in economic_activity and "No" not in economic_activity:
            style_field = "ecomonic_activity_yes"
        elif "Yes" not in economic_activity and "No" in economic_activity:
            style_field = "ecomonic_activity_no"
        elif "Yes" in economic_activity and "No" in economic_activity:
            style_field = "ecomonic_activity_both"

    if not style_field:
        frappe.throw(_('Layer Name Not Available'))

    fields = ['geoserver_thematic_map_layer', style_field]

    geoserver_layer_name_dict = frappe.db.get_list(
        "Municipality",
        fields=fields,
        filters={"region": region}
    )

    return {
        "url": GEO_SERVER_URL,
        "layers": [g.get('geoserver_thematic_map_layer') for g in geoserver_layer_name_dict if g.get('geoserver_thematic_map_layer')],
        "style": [g.get(style_field) for g in geoserver_layer_name_dict if g.get(style_field)]
    }

@frappe.whitelist()
def load_municipality_data(region_name: str):
    """Fetch municipality data dynamically based on mapping fields - OPTIMIZED"""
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

        # OPTIMIZATION 1: Use from_features with CRS set immediately
        gdf = gpd.GeoDataFrame.from_features(geojson["features"], crs="EPSG:4326")

        # OPTIMIZATION 2: Pre-compute centroids once (vectorized)
        gdf["centroid"] = gdf.geometry.centroid

        # OPTIMIZATION 3: Get total bounds once
        total_bounds = gdf.total_bounds.tolist()

        # Initialize result structure
        result = {
            "municipality": {"name": municipality.name, "bbox": total_bounds},
            "sections": {},
            "parcels": {},
        }

        section_col = municipality.section
        parcel_col = municipality.num_parcel

        # OPTIMIZATION 4: Filter valid rows once upfront
        if section_col in gdf.columns and parcel_col in gdf.columns:
            # Create boolean mask for valid rows
            valid_mask = (
                gdf[section_col].notna() & 
                gdf[parcel_col].notna() &
                (gdf[section_col].astype(str).str.strip() != '') &
                (gdf[parcel_col].astype(str).str.strip() != '') &
                gdf["centroid"].notna()
            )
            gdf_valid = gdf[valid_mask].copy()

            # OPTIMIZATION 5: Vectorized operations using groupby + apply
            if len(gdf_valid) > 0:
                # Compute section bboxes efficiently
                if section_col in gdf_valid.columns:
                    section_bounds = gdf_valid.groupby(section_col)['geometry'].apply(
                        lambda x: x.total_bounds.tolist()
                    )
                    result["sections"] = {
                        sec: {"bbox": bbox} 
                        for sec, bbox in section_bounds.items()
                    }

                # OPTIMIZATION 6: Build parcels dict using vectorized operations
                # Group by section first, then create nested dict
                gdf_parcels = gdf_valid[[section_col, parcel_col, "centroid", "geometry"]].copy()
                
                # Convert to records for faster iteration
                for sec, group in gdf_parcels.groupby(section_col):
                    result["parcels"][sec] = {
                        row[parcel_col]: {
                            "lat": row["centroid"].y,
                            "lng": row["centroid"].x,
                            "section": sec,
                            "bbox": list(row["geometry"].bounds)
                        }
                        for _, row in group.iterrows()
                    }

    except Exception:
        frappe.log_error(frappe.get_traceback(), "GeoServer WFS fetch failed")
        frappe.throw("Unable to fetch municipality data")

    # Cache the result for 10 minutes (600 seconds)
    cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)
    return result
