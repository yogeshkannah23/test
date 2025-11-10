# Copyright (c) 2024, Oumar and contributors
# For license information, please see license.txt

import frappe
import requests
import os
import re
from frappe.model.document import Document
from requests.auth import HTTPBasicAuth
import json
import pandas as pd
from frappe import _ 


from strategy_custom_app.strategy_custom_app.api.constant import get_address
from strategy_custom_app.strategy_custom_app.api.geoserver import (
    get_the_geospatial_data_section_wise,
    get_the_geospatial_data_lots_wise,
    get_the_geospatial_data_ilots_wise,
    get_count_cads,
    get_geodata_cadastrals,
    get_parcel_based_on_section_wise,
    get_sections_batch,
    get_parcels_batch,
    get_lots_batch,
    get_ilots_batch
    )


GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")

def get_permission_query_conditions(user):
    if user == 'Administrator' or ("Survey Admin" in frappe.get_roles(frappe.session.user)) or ("Observer" in frappe.get_roles(frappe.session.user)):
        return ""

    else:
        return f"""(`tabCadastral Parcel`.name IN (SELECT DISTINCT parent FROM `tabCadastral Emails`  as ts
        WHERE parentfield in ('said_chiefs', 'plate_investigators', 'supervisors', 'investigators') AND ts.email = '{user}')
        )"""


class CadastralParcel(Document):
    def validate(self):
        if self.said_chiefs or self.plate_investigators or self.supervisors or self.investigators:
            self.assigned = "Yes"
        else:
            self.assigned = "No"
    
    def before_insert(self):
        exist_cp = frappe.db.exists("Cadastral Parcel", {"cadastral_parcel": self.cadastral_parcel})
        if exist_cp:
            frappe.throw(_("The Cadastral Parcel {0} already exists in {1}.").format(self.cadastral_parcel,exist_cp))		

def short_set_details(args):
    self = args['self']
    result = dict()
    if self.longitude and self.latitude:
        result['address'], result['region'], result['municipality'] = get_address(self.latitude,self.longitude)
        doc = frappe.get_doc('Cadastral Parcel', self.name)
        print(self.name)
        doc.cadastral_parcel_address = result['address']
        doc.region = result['region']
        doc.municipality = result['municipality']
        doc.save()
        frappe.db.commit()

@frappe.whitelist()
def get_enterpresis_and_identification(parent):
    result = {}
    enterprises = frappe.db.get_list(
        "Enterprise",
        filters={"cadastral_parent": parent},
        fields=["name", "name_or_business_name", "status"]
    )
    result['enterprises'] = {'enterprises': enterprises, "flag": len(enterprises) > 0}
    enterprises_identification = frappe.db.get_list(
        "Enterprise Identification",
        filters={"cadastral_parent": parent},
        fields=["name", "name_or_trade_name", "status"]
    )
    result['enterprise_identification'] = {'enterprises': enterprises_identification, "flag": len(enterprises_identification) > 0}
	
    
    return result

    


@frappe.whitelist()
def fetch_geoserver_layers():
    try:
        url = (
            f"{GEO_SERVER_URL}/geoserver/donness_app_recensement/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            "layers=donness_app_recensement:donness_section_lots_ilots&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['SECTION']['geometries']
        response = [geometry['properties'].get('NOM SECTIO') for geometry in layer if geometry['properties'].get('NOM SECTIO')]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None


@frappe.whitelist()
def fetch_ilots_layers(section):
    try:
        url = (
            f"{GEO_SERVER_URL}/geoserver/donness_app_recensement/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            "layers=donness_app_recensement:donness_section_lots_ilots&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['ILOTS']['geometries']
        response = [geometry['properties'].get('NUM ILOTS') for geometry in layer if geometry['properties'].get('NUM SECTIO') == section ]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None
    

@frappe.whitelist()
def fetch_lots_layers(section, ilots):
    try:
        url = (
            f"{GEO_SERVER_URL}/geoserver/donness_app_recensement/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            "layers=donness_app_recensement:donness_section_lots_ilots&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['LOTS']['geometries']

        response = [geometry['id'] for geometry in layer 
                    if geometry['properties'].get('NUMERO SEC') == section and geometry['properties'].get('NUM ILOTS') == ilots]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None
    

@frappe.whitelist()
def fetch_cadastral_layers(lots):
    try:
        workspace = 'donness_app_recensement_updates'
        layer_name = 'donness_app_recensement_updates:lots'
        url = (
            f"{GEO_SERVER_URL}/geoserver/{workspace}/wms?"
            "service=WMS&version=1.1.0&request=GetMap&"
            f"layers={layer_name}&"
            "bbox=389318.1550159744,582574.051204608,394434.9157468257,588058.5403378756&"
            "width=716&height=768&srs=EPSG:32630&styles=&"
            "format=application/json;type=topojson"
        )

        response = requests.get(
            url,
            auth=HTTPBasicAuth(GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
        )
        layer = response.json()['objects']['LOTS']['geometries']

        response = [f"{geometry['properties'].get('NUM PARCEL')} {geometry['properties'].get('CODE')}" for geometry in layer 
                    if geometry['id'] == lots]
        
        return response

    except requests.exceptions.RequestException as e:
        frappe.logger().error(f"Unable to fetch geoserver layers: {e}")
        return None

@frappe.whitelist()
def bulk_update_multi_select(filters, sort_by, sort_order, start_plot_number, end_plot_number, said_chiefs=[], supervisors=[], investigators=[], plate_investigators=[]):
    cleaned_str = re.sub(r'\["Cadastral Parcel",', '[', filters)
    filters = json.loads(cleaned_str)
    frappe_filters = {
        f[0]: f[2] if f[1].lower() == '=' else [f[1].lower(), f[2]]
        for f in filters
    }
    doc_list = frappe.db.get_all(
        "Cadastral Parcel", 
        filters=frappe_filters, 
        fields=["name", "municipality", "section", "cadastral_parcel"], 
        order_by=f"{sort_by} {sort_order}")

    doc_list = doc_list[int(start_plot_number):int(end_plot_number)]
    said_chiefs_data = json.loads(said_chiefs) if isinstance(said_chiefs, str) else said_chiefs
    supervisors_data = json.loads(supervisors) if isinstance(supervisors, str) else supervisors
    investigators_data = json.loads(investigators) if isinstance(investigators, str) else investigators
    plate_investigators_data = json.loads(plate_investigators) if isinstance(plate_investigators, str) else plate_investigators
    frappe.enqueue('strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.bulk_update_queue', 
                        args={'doc_list': doc_list,
                              'said_chiefs_data': said_chiefs_data,
                              'supervisors_data': supervisors_data,
                              'investigators_data': investigators_data,
                              'plate_investigators_data': plate_investigators_data},
                        queue='long',
                        timeout=6200
                        )
    return True
    
    
def bulk_update_queue(args):
    doc_list=args['doc_list']
    said_chiefs_data=args['said_chiefs_data']
    supervisors_data = args['supervisors_data']
    investigators_data = args['investigators_data']
    plate_investigators_data = args['plate_investigators_data']

    batch_size = 50 
    total_docs = len(doc_list)

    j = 1
    for i in range(0, total_docs, batch_size):
        frappe.db.begin()
        try:
            for docname in doc_list[i:i + batch_size]:
                frappe.publish_realtime(
                    event='cadastral_bulk_update',
                    message={'count': j, 'total': total_docs},
                    user=frappe.session.user
                )
                j = j+1
                doc = frappe.get_doc('Cadastral Parcel', docname.get('name'))

                for row in said_chiefs_data:
                    doc.append('said_chiefs', {
                        'email': row.get('email'),  
                        'name': row.get('name')    
                    })

                for row in supervisors_data:
                    doc.append('supervisors', {
                        'email': row.get('email'),
                        'name': row.get('name')
                    })

                for row in investigators_data:
                    doc.append('investigators', {
                        'email': row.get('email'),
                        'name': row.get('name')
                    })
                
                for row in plate_investigators_data:
                    doc.append('plate_investigators', {
                        'email': row.get('email'),
                        'name': row.get('name')
                    })
                
                doc.save()

            frappe.db.commit() 
        except Exception as e:
            frappe.db.rollback()  # Rollback in case of an error
            frappe.log_error(f"Bulk Update Failed: {str(e)}")
            return False 
        
    return True


@frappe.whitelist()
def get_user_list_based_on_role(role_name):
    user_data = frappe.get_all(
        "Has Role",
        filters={"role": role_name},
        fields=["parent"]
    )

    user_list = [user['parent'] for user in user_data]

    return user_list


@frappe.whitelist()
def get_municipality_based_on_region(region):
    municipality = frappe.db.get_list("Municipality", filters=[["region", "=", region]])
    return [m.name for m in municipality]

@frappe.whitelist()
def get_parcel_based_on_section(municipality, section):
    return get_parcel_based_on_section_wise(municipality, section)

@frappe.whitelist()
def get_section_based_on_municipality(municipality):
    return get_the_geospatial_data_section_wise(municipality)

@frappe.whitelist()
def get_lots_based_on_section(municipality, section):
    return get_the_geospatial_data_lots_wise(municipality, section)

@frappe.whitelist()
def get_ilots_based_on_section(municipality, section):
    return get_the_geospatial_data_ilots_wise(municipality, section)

@frappe.whitelist()
def get_count(municipality, section=None, lots=None, ilots=None):
    return get_count_cads(municipality, section, lots, ilots)


# ============================================================================
# OPTIMIZED BATCH API ENDPOINTS FOR BETTER PERFORMANCE
# ============================================================================

@frappe.whitelist()
def get_sections_batch_api(municipalities):
    """
    Batch API to get sections for multiple municipalities.

    Args:
        municipalities (str or list): JSON string or list of municipality names

    Returns:
        dict: {municipality: [sections]}
    """
    if isinstance(municipalities, str):
        municipalities = json.loads(municipalities)

    return get_sections_batch(municipalities)


@frappe.whitelist()
def get_parcels_batch_api(sections_data):
    """
    Batch API to get parcels for multiple sections.
    Optimized to minimize API calls by grouping sections by municipality.

    Args:
        sections_data (str or list): JSON string or list of dicts with 'municipality' and 'section' keys
        Example: '[{"municipality": "MUN1", "section": "SEC1"}, ...]'

    Returns:
        dict: {municipality:section: [parcels]}
    """
    if isinstance(sections_data, str):
        sections_data = json.loads(sections_data)

    return get_parcels_batch(sections_data)


@frappe.whitelist()
def get_lots_batch_api(sections_data):
    """
    Batch API to get lots for multiple sections.
    Optimized to minimize API calls by grouping sections by municipality.

    Args:
        sections_data (str or list): JSON string or list of dicts with 'municipality' and 'section' keys

    Returns:
        dict: {municipality:section: [lots]}
    """
    if isinstance(sections_data, str):
        sections_data = json.loads(sections_data)

    return get_lots_batch(sections_data)


@frappe.whitelist()
def get_ilots_batch_api(sections_data):
    """
    Batch API to get ilots for multiple sections.
    Optimized to minimize API calls by grouping sections by municipality.

    Args:
        sections_data (str or list): JSON string or list of dicts with 'municipality' and 'section' keys

    Returns:
        dict: {municipality:section: [ilots]}
    """
    if isinstance(sections_data, str):
        sections_data = json.loads(sections_data)

    return get_ilots_batch(sections_data)


@frappe.whitelist()
def get_cadastral_parcel_ids_batch_api(sections_data):
    """
    Batch API to get cadastral parcel IDs (name field) for multiple sections.
    Fetches from database instead of GeoServer for better performance.

    Args:
        sections_data (str or list): JSON string or list of dicts with 'municipality' and 'section' keys

    Returns:
        dict: {municipality:section: [parcel IDs]}
    """
    if isinstance(sections_data, str):
        sections_data = json.loads(sections_data)

    result = {}

    # Group sections by municipality for efficient querying
    municipality_sections = {}
    for item in sections_data:
        mun = item['municipality']
        sec = item['section']
        if mun not in municipality_sections:
            municipality_sections[mun] = []
        municipality_sections[mun].append(sec)

    # Query database for each municipality
    for municipality, sections in municipality_sections.items():
        try:
            # Fetch all cadastral parcels for this municipality and sections in one query
            parcels = frappe.db.get_all(
                'Cadastral Parcel',
                filters={
                    'municipality': municipality,
                    'section': ['in', sections]
                },
                fields=['name', 'section'],
                order_by='section, name'
            )

            # Group results by section
            for section in sections:
                section_parcels = [p['name'] for p in parcels if p['section'] == section]
                key = f"{municipality}:{section}"
                result[key] = section_parcels

        except Exception as e:
            frappe.log_error(f"Error fetching parcel IDs for {municipality}: {str(e)}")
            # Return empty lists for failed sections
            for section in sections:
                result[f"{municipality}:{section}"] = []

    return result


@frappe.whitelist()
def get_cadastral_parcel_addresses_batch_api(sections_data):
    """
    Batch API to get cadastral parcel addresses for multiple sections.
    Fetches from database instead of GeoServer for better performance.

    Args:
        sections_data (str or list): JSON string or list of dicts with 'municipality' and 'section' keys

    Returns:
        dict: {municipality:section: [{name, address}]}
    """
    if isinstance(sections_data, str):
        sections_data = json.loads(sections_data)

    result = {}

    # Group sections by municipality for efficient querying
    municipality_sections = {}
    for item in sections_data:
        mun = item['municipality']
        sec = item['section']
        if mun not in municipality_sections:
            municipality_sections[mun] = []
        municipality_sections[mun].append(sec)

    # Query database for each municipality
    for municipality, sections in municipality_sections.items():
        try:
            # Fetch all cadastral parcels with addresses for this municipality and sections
            parcels = frappe.db.get_all(
                'Cadastral Parcel',
                filters={
                    'municipality': municipality,
                    'section': ['in', sections]
                },
                fields=['name', 'section', 'cadastral_parcel_address'],
                order_by='section, name'
            )

            # Group results by section
            for section in sections:
                section_parcels = [
                    {
                        'name': p['name'],
                        'address': p.get('cadastral_parcel_address') or ''
                    }
                    for p in parcels if p['section'] == section
                ]
                key = f"{municipality}:{section}"
                result[key] = section_parcels

        except Exception as e:
            frappe.log_error(f"Error fetching parcel addresses for {municipality}: {str(e)}")
            # Return empty lists for failed sections
            for section in sections:
                result[f"{municipality}:{section}"] = []

    return result


@frappe.whitelist()
def create_cadastrals(region, municipality, section=None, lots=None, ilots=None, count=None):
    # Old Queue without split
    # frappe.enqueue('strategy_custom_app.strategy_custom_app.api.geoserver.get_geodata_cadastrals', 
    #                     args={'region': region,
    #                           'municipality': municipality,
    #                           'section': section,
    #                           'lots': lots,
    #                           'ilots': ilots,
    #                           'count': count},
    #                     queue='long',
    #                     timeout=600
    #                     )
    try:
        count = int(count) if count is not None else None
    except (ValueError, TypeError):
        count = None
    BATCH_SIZE = 200
    if count is None or count <= BATCH_SIZE:
        frappe.enqueue('strategy_custom_app.strategy_custom_app.api.geoserver.get_geodata_cadastrals',
                      args={
                          'region': region,
                          'municipality': municipality,
                          'section': section,
                          'lots': lots,
                          'ilots': ilots,
                          'count': count,
                          'batch_index': 1,
                          'total_batches': 1
                      },
                      queue='long',
                      timeout=600)
    
    elif count >= BATCH_SIZE:
        num_batches = (count + BATCH_SIZE - 1) // BATCH_SIZE  
        for i in range(num_batches):
            batch_count = min(BATCH_SIZE, count - i * BATCH_SIZE)
            frappe.enqueue('strategy_custom_app.strategy_custom_app.api.geoserver.get_geodata_cadastrals',
                         args={
                             'region': region,
                             'municipality': municipality,
                             'section': section,
                             'lots': lots,
                             'ilots': ilots,
                             'count': batch_count,
                             'batch_index': i+1,
                             'total_batches':num_batches
                         },
                         queue='long',
                         timeout=600)
                    
            
@frappe.whitelist()
def get_parcel_count(filters):
   
    filters = filters.replace(",false", "")
    filters = json.loads(filters)
    
    filter_parcel_count = frappe.db.count(
            "Cadastral Parcel", 
            filters=filters,
        )
    
    if "assigned" not in filters:
        filters.append(["Cadastral Parcel","assigned","=","No"])

    unassigned_parcel_count = frappe.db.count(
        "Cadastral Parcel",
        filters=filters
    )
    
    return {
        'unassigned_parcel_count': unassigned_parcel_count,
        'filter_parcel_count': filter_parcel_count
    }


@frappe.whitelist()
def get_user_parcel_map(user, region=None, municipality=None, section=None):
    parcels = frappe.db.sql("""
        SELECT name, cadastral_parcel AS display, region, municipality, section
        FROM `tabCadastral Parcel`
    """, as_dict=True)

    emails = frappe.db.sql("""
        SELECT parent, email
        FROM `tabCadastral Emails`
    """, as_dict=True)

    # Step 2: Convert to DataFrames
    df_parcels = pd.DataFrame([dict(row) for row in parcels])
    df_emails = pd.DataFrame([dict(row) for row in emails])

    # Step 3: Filter by user email
    user_parcels = df_emails[df_emails["email"] == user][["parent"]]

    # Step 4: Merge with parcels
    df = df_parcels.merge(user_parcels, left_on="name", right_on="parent")

    df = df.drop_duplicates(subset=["name"])
    # Step 5: Apply extra filters in memory
    if region:
        df = df[df["region"] == region]
    if municipality:
        df = df[df["municipality"] == municipality]
    if section:
        df = df[df["section"] == section]

    # Step 6: Return dicts
    return df[["name", "display"]].to_dict(orient="records")


@frappe.whitelist()
def mass_unassign_parcels(user, parcels):
    if isinstance(parcels, str):
        parcels = json.loads(parcels)

    frappe.enqueue(
        "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.process_unassign_queue",
        queue="long",
        timeout=6200,
        job_name=f"Unassign parcels for {user}",
        user=user,
        parcels=parcels,
    )
    return True


def process_unassign_queue(user, parcels):
    child_fields = ["investigators", "plate_investigators", "said_chiefs", "supervisors"]

    batch_size = 50
    total = len(parcels)
    j = 1

    for i in range(0, total, batch_size):
        frappe.db.begin()
        try:
            for parcel_name in parcels[i:i + batch_size]:
                doc = frappe.get_doc("Cadastral Parcel", parcel_name)
                updated = False

                for fieldname in child_fields:
                    if hasattr(doc, fieldname):
                        rows = doc.get(fieldname) or []
                        new_rows = [row for row in rows if row.email != user]
                        if len(new_rows) < len(rows):
                            doc.set(fieldname, new_rows)
                            updated = True

                if updated:
                    doc.save(ignore_permissions=True)

                frappe.publish_realtime(
                    event="unassign_progress",
                    message={"count": j, "total": total},
                    user=frappe.session.user
                )
                j += 1

            frappe.db.commit()  
        except Exception as e:
            frappe.db.rollback()
            frappe.log_error(f"Unassign Failed: {frappe.get_traceback()}", "Unassign Parcels Queue")
            return False

    return True


@frappe.whitelist()
def export_visited_parcels_geojson():
    # Step 1: Get all parcels
    parcels = frappe.db.sql("""
        SELECT *
        FROM `tabCadastral Parcel`
    """, as_dict=True)

    if not parcels:
        return None

    # Step 2: Get visited sources
    enterprise = frappe.get_all("Enterprise", fields=["cadastral_parent"])
    idn = frappe.get_all("Enterprise Identification", fields=["cadastral_parent"])

    visited_ids = set([e.cadastral_parent for e in enterprise] + [i.cadastral_parent for i in idn])

    visited_features = []
    for p in parcels:
        is_visited = (
            p.name in visited_ids
            or p.is_absence_of_economic_activity == "Yes"
        )
        if not is_visited:
            continue

        # Step 3: Geometry handling
        geom = None

        if p.get("longitude") and p.get("latitude"):
            geom = {
                "type": "Point",
                "coordinates": [p.longitude, p.latitude]
            }

        # Step 4: Build Feature
        feature = {
            "type": "Feature",
            "properties": {k: v for k, v in p.items() if k != "geometry"},
            "geometry": geom
        }
        visited_features.append(feature)

    # Step 5: Build final GeoJSON with CRS and name
    geojson = {
        "type": "FeatureCollection",
        "name": "visited_parcels_gjson",
        "crs": {
            "type": "name",
            "properties": {
                "name": "urn:ogc:def:crs:OGC:1.3:CRS84"
            }
        },
        "features": visited_features
    }

    # Step 6: Return as downloadable file
    return geojson