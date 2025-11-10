import pandas as pd
import frappe
import requests
import os
import re
import json
import numpy as np

from shapely.geometry import Point, Polygon
from requests.auth import HTTPBasicAuth
from io import StringIO
from datetime import datetime
from strategy_custom_app.strategy_custom_app.api.url import get_geodata_formated
from strategy_custom_app.strategy_custom_app.api.geoserver_layers import get_address
from pyproj import Transformer
from frappe import _
GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

def get_geodata_cadastrals(args):
    region = args['region']
    municipality = args['municipality']
    section = args['section']
    lots = args['lots']
    ilots = args['ilots']
    count = args['count']
    batch_index = args.get('batch_index')
    total_batches = args.get('total_batches')

    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        create_cadastral_docs(region, municipality, response, section, lots, ilots, count,batch_index=batch_index, total_batches=total_batches)
        

def get_layer_name(municipality):
    return frappe.get_value('Municipality', municipality, 'geoserver_layer_name')

def get_lots_from_dict(lots):
    if lots:
        lots_dict = json.loads(lots)
        return [l.get('option') for l in lots_dict]
    return []

def get_ilots_from_dict(ilots):
    if ilots:
        ilots_dict = json.loads(ilots)
        return [l.get('option') for l in ilots_dict]
    return []
        
        
def create_cadastral_docs(region, municipality, geo_data, section, lots=None, ilots=None, count=None, user=None,batch_index=1, total_batches=1):
    section_name, lots_name, ilots_name, geom = frappe.db.get_value(
        'Municipality', municipality, ['section', 'lots', 'ilots', 'geom'])

    if section_name:
        geo_data, total_available = get_count_cads_t(municipality, section, lots, ilots)

        if count is not None:
            geo_data = geo_data.iloc[:count]
        else:
            count = len(geo_data)

        batch_size = 50
        processed_count = 0

        frappe.publish_realtime(
            event='cadastral_create_progress',
            message={'count': processed_count, 'total': count, 'batch_index': batch_index,'total_batches': total_batches},
            user=user or frappe.session.user
        )

        for batch_start in range(0, count, batch_size):
            batch_data = geo_data.iloc[batch_start:batch_start + batch_size]

            frappe.db.begin()
            try:
                for idx, data in batch_data.iterrows():
                    try:
                        req = get_request(region, data, municipality)
                        if req:
                            doc = frappe.get_doc(req)
                            doc.insert()
                            processed_count += 1
                            frappe.publish_realtime(
                                event='cadastral_create_progress',
                                message={'count': processed_count, 'total': count, 'batch_index': batch_index,'total_batches': total_batches},
                                user=frappe.session.user
                            )
                    except Exception as e:
                        frappe.log("Exception occured while creating a cadastral")
                frappe.db.commit()
            except Exception as e:
                frappe.db.rollback()
                frappe.log_error(f"Bulk Update Failed: {str(e)}")
                return False

        if processed_count:
            frappe.msgprint(_("Successfully created the cadastrals"))
        else:
            frappe.msgprint(_("No matching cadastral records to create as they already exist."))


def get_data_from_api(url):
    try:
        response = requests.request("GET", url, auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD))
        if response.status_code == 200:
            res_text = response.text
            geo_data = pd.read_csv(StringIO(res_text))
            return geo_data
    except Exception as e:
        frappe.throw("Geoserver connection issue", e)
        

def get_request(region, data, municipality):
    geom_name, section_name, lots_name, ilots_name, num_parcel, code, srs, said_field = frappe.db.get_value('Municipality', municipality, ['geom', 'section', 'lots', 'ilots', 'num_parcel',  'code', 'srs','said'])
    coordinates = get_avreage_latitude(data, geom_name ,num_parcel, code, srs)
    if coordinates:
        longitude,latitude = coordinates[0],coordinates[1]
        return {
            "doctype": "Cadastral Parcel",
            "section": check_field_data_is_not_nan(data, section_name),
            "ilots": check_field_data_is_not_nan(data, ilots_name),
            "lots": check_field_data_is_not_nan(data, lots_name),
            "cadastral_parcel": get_cadastral_parcel(data, num_parcel, code),
            "survey": get_coordinate_json(coordinates),
            "longitude": longitude,
            "latitude": latitude,
            "status": "À Visiter",
            "created_datetime":datetime.now(),
            "region": region,
            "municipality": municipality,
            "cadastral_parcel_number": check_field_data_is_not_nan(data, num_parcel),
            "cadastral_parcel_address": ','.join(str(x) if x is not None else '' for x in get_address(latitude, longitude)),
            "said": check_field_data_is_not_nan(data, said_field) if said_field else ""
        }



def get_cadastral_parcel(data, num_parcel, code):
    return str(check_field_data_is_not_nan(data, num_parcel, force_int=True)) + ' ' + str(check_field_data_is_not_nan(data, code))
    

def check_field_data_is_not_nan(data, field, force_int=False):
    value = data[field]
    if pd.isna(value):
        return ''
    if force_int:

        try:
            int_value = int(value)
            return int_value
        except ValueError:
            try:
                float_value = float(value)
                if float_value.is_integer():
                    return float_value
            except ValueError:
                return value

        return int(value)
    return value

def get_coordinate_json(coordinates):
    return json.dumps({
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Point",
                    "coordinates": coordinates
                }
            }
        ]
    }).replace('"', '\"')

def get_avreage_latitude(data, geom_name, num_parcel, code, srs):
    coordinates_str = data.get(geom_name)
    try:
        if coordinates_str:
            if 'MULTIPOLYGON ' in coordinates_str:
                coordinates_str = coordinates_str.replace('MULTIPOLYGON ', '').strip('()')
                coordinates_list = coordinates_str.split(', ')
                coordinates = [get_coordinates_from_str(coord) for coord in coordinates_list]

                polygon = Polygon(coordinates)
                centroid_x, centroid_y = polygon.centroid.x, polygon.centroid.y

                transformer = Transformer.from_crs(srs, 'EPSG:4326', always_xy=True)
                centroid_lon, centroid_lat = transformer.transform(centroid_x, centroid_y)


            elif 'POINT' in coordinates_str:
                from shapely.wkt import loads as load_wkt
                point = load_wkt(coordinates_str)
                transformer = Transformer.from_crs(srs, 'EPSG:4326', always_xy=True)
                centroid_lon, centroid_lat = transformer.transform(point.x, point.y)


            centroid = [centroid_lon, centroid_lat]
            return centroid


    except Exception as e:
        return None



def get_coordinates_from_str(coord):
    try:
        coords_split = coord.split(' ')
        coords_float =[float(coord) if coord else 0.0 for coord in coords_split]
        return coords_float
    except Exception as e:
        print("Error occured while cooridinate")


def get_api_data_from_municipality(muncipality):
    layer_name = get_layer_name(muncipality)
    if layer_name:
        workspace = layer_name.split(':')[0]
        url = get_geodata_formated(layer_name, 'csv', workspace)
        return url


def get_the_geospatial_data_section_wise(municipality):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        return np.sort(process_and_get_specific_geo_data(response, municipality, 'section'))


def natural_key(value):
    """Sort key that handles numeric substrings properly."""
    return [int(s) if s.isdigit() else s.lower() for s in re.split(r'(\d+)', str(value))]

def get_parcel_based_on_section_wise(municipality, section_value):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        data = process_and_get_specific_geo_data(response, municipality, 'cadastral_parcel_number', section_value)
        cleaned_data = []
        for item in data:
            if item is not None and str(item).strip() != "":
                if isinstance(item, float) and item.is_integer():
                    cleaned_data.append(str(int(item)))  
                else:
                    cleaned_data.append(str(item).strip())
        
        return sorted(cleaned_data, key=natural_key)


def get_the_geospatial_data_lots_wise(municipality, section_value):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        return process_and_get_specific_geo_data(response, municipality, 'lots', section_value)


def get_the_geospatial_data_ilots_wise(municipality, section_value):
    url = get_api_data_from_municipality(municipality)
    if url:
        response = get_data_from_api(url)
        return process_and_get_specific_geo_data(response, municipality, 'ilots', section_value)
    
def get_all_created_cadastral(municipality):
    cadastral_parcel = frappe.db.get_all('Cadastral Parcel', [['municipality', '=', municipality]], ['name', 'cadastral_parcel'])
    return pd.DataFrame([dict(obj) for obj in cadastral_parcel])


def get_count_cads(municipality, section=None, lots=None, ilots=None):
    url = get_api_data_from_municipality(municipality)
    if url:
        geo_data = get_data_from_api(url)
        section_name, lots_name, ilots_name, geom_name, num_parcel, code, srs = frappe.db.get_value('Municipality', municipality, ['section', 'lots', 'ilots', 'geom', 'num_parcel', 'code', 'srs'])
        if section_name:
            if not (get_lots_from_dict(lots) or get_lots_from_dict(ilots)) and section:
                geo_data = geo_data[(geo_data[section_name] == section)]
            elif (json.loads(lots) or json.loads(ilots)) and section:
                geo_data = geo_data[(geo_data[section_name] == section) & (geo_data[lots_name].isin(get_lots_from_dict(lots))) | (geo_data[ilots_name].isin(get_ilots_from_dict(ilots)))]

            geo_data_unique = geo_data.drop_duplicates(subset=[geom_name])
            
            valid_rows = []
            for _, data in geo_data_unique.iterrows():
                centroid = get_avreage_latitude(data, geom_name, num_parcel, code, srs)
                parcel = get_cadastral_parcel(data, num_parcel, code)
                if centroid:
                    data_with_centroid = data.copy()
                    data_with_centroid["centroid"] = centroid
                    data_with_centroid["cadastral_parcel"]=parcel
                    valid_rows.append(data_with_centroid)

            final_geo_data = pd.DataFrame(valid_rows)
            cp = get_all_created_cadastral(municipality)
            if not cp.empty and not final_geo_data.empty:
                final_geo_data = final_geo_data.merge(cp, on='cadastral_parcel', how='left', indicator=True)
                final_geo_data = final_geo_data[final_geo_data['_merge'] == 'left_only'].drop(columns=['_merge'])

            final_geo_data = final_geo_data.drop_duplicates(subset=['centroid'])
            final_geo_data = final_geo_data.drop_duplicates(subset=[code])
            total_valid_cads_count = len(final_geo_data) or 0
            return total_valid_cads_count
        
            # total_valid_cads_count = sum(
            #         1 for _, data in geo_data.drop_duplicates(subset=[geom_name]).iterrows() if get_avreage_latitude(data, geom_name, num_parcel, code, srs)
            #     ) or 0
            # return total_valid_cads_count
    return 0

def get_count_cads_t(municipality, section=None, lots=None, ilots=None):
    url = get_api_data_from_municipality(municipality)
    if url:
        geo_data = get_data_from_api(url)
        section_name, lots_name, ilots_name, geom_name, num_parcel, code, srs = frappe.db.get_value('Municipality', municipality, ['section', 'lots', 'ilots', 'geom', 'num_parcel', 'code', 'srs'])
        if section_name:
            if not (lots or ilots) and section:
                geo_data = geo_data[(geo_data[section_name] == section)]
            elif (lots or ilots) and section:
                geo_data = geo_data[(geo_data[section_name] == section) & (geo_data[lots_name].isin(get_lots_from_dict(lots))) | (geo_data[ilots_name].isin(get_ilots_from_dict(ilots)))]
            geo_data_unique = geo_data.drop_duplicates(subset=[geom_name])

            valid_rows = []
            for _, data in geo_data_unique.iterrows():
                centroid = get_avreage_latitude(data, geom_name, num_parcel, code, srs)
                parcel = get_cadastral_parcel(data, num_parcel, code)
                if centroid:
                    data_with_centroid = data.copy()
                    data_with_centroid["centroid"] = centroid
                    data_with_centroid["cadastral_parcel"]=parcel
                    valid_rows.append(data_with_centroid)

            final_geo_data = pd.DataFrame(valid_rows)
            cp = get_all_created_cadastral(municipality)
            if not cp.empty and not final_geo_data.empty:
                final_geo_data = final_geo_data.merge(cp, on='cadastral_parcel', how='left', indicator=True)
                final_geo_data = final_geo_data[final_geo_data['_merge'] == 'left_only'].drop(columns=['_merge'])

            final_geo_data = final_geo_data.drop_duplicates(subset=['centroid'])
            final_geo_data = final_geo_data.drop_duplicates(subset=[code])
            total_valid_cads_count = len(final_geo_data) or 0
            return final_geo_data, total_valid_cads_count
    return pd.DataFrame([]), 0

def process_and_get_specific_geo_data(geo_data, muncipality, attr, section_value = None):
    if attr == 'section':
        name = frappe.db.get_value('Municipality', muncipality, attr)
        if name:
            return geo_data[[name]].dropna().squeeze().unique()
    elif attr == 'lots':
        section_name, lots_name = frappe.db.get_value('Municipality', muncipality, ['section', 'lots'])
        if section_name and lots_name:
            try:
                return geo_data[geo_data[section_name] == section_value][[lots_name]].dropna().squeeze().unique()
            except AttributeError as e:
                geodata = geo_data[geo_data[section_name] == section_value][[lots_name]].dropna().squeeze()
                if type(geodata) == str:
                    return [geodata]

    elif attr == 'ilots':
        section_name, lots_name, ilots_name = frappe.db.get_value('Municipality', muncipality, ['section', 'lots', 'ilots'])
        if section_name and lots_name and ilots_name:
            try:
                return geo_data[(geo_data[section_name] == section_value)][[ilots_name]].dropna().squeeze().unique()
            except AttributeError as e:
                geodata =  geo_data[(geo_data[section_name] == section_value)][[ilots_name]].dropna().squeeze()
                if type(geodata) == str:
                    return [geodata]
                
    elif attr == 'cadastral_parcel_number':
        section_name, lots_name, ilots_name, cadastral_parcel_number = frappe.db.get_value('Municipality', muncipality, ['section', 'lots', 'ilots', 'num_parcel'])
        if section_name and lots_name and ilots_name and cadastral_parcel_number:
            try:
                return geo_data[(geo_data[section_name] == section_value)][[cadastral_parcel_number]].dropna().squeeze().unique()
            except AttributeError as e:
                geodata =  geo_data[(geo_data[section_name] == section_value)][[cadastral_parcel_number]].dropna().squeeze()
                if type(geodata) == str:
                    return [geodata]


# ============================================================================
# OPTIMIZED BATCH FUNCTIONS FOR BETTER PERFORMANCE
# ============================================================================

def get_sections_batch(municipalities):
    """
    Get sections for multiple municipalities in one optimized call.

    Args:
        municipalities (list): List of municipality names

    Returns:
        dict: {municipality: [sections]}
    """
    result = {}
    for municipality in municipalities:
        try:
            sections = get_the_geospatial_data_section_wise(municipality)
            result[municipality] = list(sections) if sections is not None else []
        except Exception as e:
            frappe.log_error(f"Error fetching sections for {municipality}: {str(e)}")
            result[municipality] = []

    return result


def get_parcels_batch(sections_data):
    """
    Get parcels for multiple sections in an optimized way.
    Groups sections by municipality to minimize API calls.

    Args:
        sections_data (list): List of dicts with 'municipality' and 'section' keys
        Example: [{'municipality': 'MUN1', 'section': 'SEC1'}, ...]

    Returns:
        dict: {municipality:section: [parcels]}
    """
    # Group sections by municipality
    municipality_sections = {}
    for item in sections_data:
        mun = item['municipality']
        sec = item['section']
        if mun not in municipality_sections:
            municipality_sections[mun] = []
        municipality_sections[mun].append(sec)

    result = {}

    # Process each municipality only once
    for municipality, sections in municipality_sections.items():
        try:
            url = get_api_data_from_municipality(municipality)
            if not url:
                continue

            # Fetch data once for this municipality
            geo_data = get_data_from_api(url)

            # Get column names
            section_name, cadastral_parcel_number = frappe.db.get_value(
                'Municipality',
                municipality,
                ['section', 'num_parcel']
            )

            if not section_name or not cadastral_parcel_number:
                continue

            # Process all sections for this municipality
            for section_value in sections:
                try:
                    # Filter data for this section
                    section_data = geo_data[geo_data[section_name] == section_value][[cadastral_parcel_number]].dropna()

                    if section_data.empty:
                        parcels = []
                    else:
                        parcels_raw = section_data.squeeze().unique()

                        # Clean the data
                        cleaned_data = []
                        for item in parcels_raw:
                            if item is not None and str(item).strip() != "":
                                if isinstance(item, float) and item.is_integer():
                                    cleaned_data.append(str(int(item)))
                                else:
                                    cleaned_data.append(str(item).strip())

                        parcels = sorted(cleaned_data, key=natural_key)

                    key = f"{municipality}:{section_value}"
                    result[key] = parcels

                except Exception as e:
                    frappe.log_error(f"Error processing section {section_value} in {municipality}: {str(e)}")
                    result[f"{municipality}:{section_value}"] = []

        except Exception as e:
            frappe.log_error(f"Error fetching data for municipality {municipality}: {str(e)}")

    return result


def get_lots_batch(sections_data):
    """
    Get lots for multiple sections in an optimized way.
    Groups sections by municipality to minimize API calls.

    Args:
        sections_data (list): List of dicts with 'municipality' and 'section' keys

    Returns:
        dict: {municipality:section: [lots]}
    """
    # Group sections by municipality
    municipality_sections = {}
    for item in sections_data:
        mun = item['municipality']
        sec = item['section']
        if mun not in municipality_sections:
            municipality_sections[mun] = []
        municipality_sections[mun].append(sec)

    result = {}

    # Process each municipality only once
    for municipality, sections in municipality_sections.items():
        try:
            url = get_api_data_from_municipality(municipality)
            if not url:
                continue

            # Fetch data once for this municipality
            geo_data = get_data_from_api(url)

            # Get column names
            section_name, lots_name = frappe.db.get_value(
                'Municipality',
                municipality,
                ['section', 'lots']
            )

            if not section_name or not lots_name:
                continue

            # Process all sections for this municipality
            for section_value in sections:
                try:
                    # Filter data for this section
                    section_data = geo_data[geo_data[section_name] == section_value][[lots_name]].dropna()

                    if section_data.empty:
                        lots = []
                    else:
                        lots_raw = section_data.squeeze().unique()
                        # Handle single value case
                        if isinstance(lots_raw, str):
                            lots = [lots_raw]
                        else:
                            lots = list(lots_raw)

                    key = f"{municipality}:{section_value}"
                    result[key] = lots

                except Exception as e:
                    frappe.log_error(f"Error processing section {section_value} in {municipality}: {str(e)}")
                    result[f"{municipality}:{section_value}"] = []

        except Exception as e:
            frappe.log_error(f"Error fetching data for municipality {municipality}: {str(e)}")

    return result


def get_ilots_batch(sections_data):
    """
    Get ilots for multiple sections in an optimized way.
    Groups sections by municipality to minimize API calls.

    Args:
        sections_data (list): List of dicts with 'municipality' and 'section' keys

    Returns:
        dict: {municipality:section: [ilots]}
    """
    # Group sections by municipality
    municipality_sections = {}
    for item in sections_data:
        mun = item['municipality']
        sec = item['section']
        if mun not in municipality_sections:
            municipality_sections[mun] = []
        municipality_sections[mun].append(sec)

    result = {}

    # Process each municipality only once
    for municipality, sections in municipality_sections.items():
        try:
            url = get_api_data_from_municipality(municipality)
            if not url:
                continue

            # Fetch data once for this municipality
            geo_data = get_data_from_api(url)

            # Get column names
            section_name, ilots_name = frappe.db.get_value(
                'Municipality',
                municipality,
                ['section', 'ilots']
            )

            if not section_name or not ilots_name:
                continue

            # Process all sections for this municipality
            for section_value in sections:
                try:
                    # Filter data for this section
                    section_data = geo_data[geo_data[section_name] == section_value][[ilots_name]].dropna()

                    if section_data.empty:
                        ilots = []
                    else:
                        ilots_raw = section_data.squeeze().unique()
                        # Handle single value case
                        if isinstance(ilots_raw, str):
                            ilots = [ilots_raw]
                        else:
                            ilots = list(ilots_raw)

                    key = f"{municipality}:{section_value}"
                    result[key] = ilots

                except Exception as e:
                    frappe.log_error(f"Error processing section {section_value} in {municipality}: {str(e)}")
                    result[f"{municipality}:{section_value}"] = []

        except Exception as e:
            frappe.log_error(f"Error fetching data for municipality {municipality}: {str(e)}")

    return result



