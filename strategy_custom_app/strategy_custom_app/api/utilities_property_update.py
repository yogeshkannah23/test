import frappe
from xml.sax.saxutils import escape
import requests
import time
import os

GEO_SERVER_URL=os.getenv("GEO_SERVER_URL")
GEO_SERVER_USERNAME=os.getenv("GEO_SERVER_USERNAME")
GEO_SERVER_PASSWORD=os.getenv("GEO_SERVER_PASSWORD")


def update_cadastral_status(cadastral_parent,doc):
    if not cadastral_parent:
        return

    cadastral_data = frappe.db.sql("""
        SELECT cadastral_parcel, municipality
        FROM `tabCadastral Parcel`
        WHERE name = %s
    """, (cadastral_parent,), as_dict=True)

    if not cadastral_data:
        return

    cadastral_parcel = cadastral_data[0].get("cadastral_parcel")
    municipality = cadastral_data[0].get("municipality")
    layer_data = frappe.get_value(
        "Municipality",
        municipality,
        ["geoserver_thematic_map_layer", "code"],
        as_dict=True
    )

    if not layer_data:
        return
    
    layer_name = layer_data.get('geoserver_thematic_map_layer')
    filter_property = layer_data.get('code')

    if not layer_name or not filter_property:
        return

    workspace, layer = layer_name.split(":")
    centroid_clean = str(cadastral_parcel).split(" ")[-1].strip()
    if centroid_clean and centroid_clean != 'None':
        update_property_for_single_value(
            workspace, layer, 'PAR_STATUS',
            'Visited', filter_property, centroid_clean, 'Enterprise',doc
        )



def update_property_for_single_value(workspace, layer_name, property_to_update,
                                     new_value, filter_property, filter_value,doctype,doc_name,
                                     max_retries=3, delay=2):
    """
    Update a GeoServer layer property for a single filter value.
    Retries up to `max_retries` on failure and logs errors in Frappe.
    """
    geoserver_url = "https://geoserver.groupstrategy7.com/geoserver/wfs"
    auth = (GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
    headers = {"Content-Type": "text/xml", "Accept": "application/xml"}

    if filter_value is None:
        log_message = f"Error on Updating Layer Property of {doctype} - {doc_name}\n Attempt {attempt} - Status Code: {response.status_code}\nResponse: {response.text}"
        frappe.log_error(message=log_message, title="No Value Error")
        return

    filter_value_str = escape(str(filter_value).strip())
    filter_section = f"""
        <ogc:PropertyIsEqualTo>
            <ogc:PropertyName>{filter_property}</ogc:PropertyName>
            <ogc:Literal>{filter_value_str}</ogc:Literal>
        </ogc:PropertyIsEqualTo>
    """

    wfs_update = f"""<?xml version="1.0" encoding="UTF-8"?>
        <wfs:Transaction 
            service="WFS" version="1.1.0"
            xmlns:wfs="http://www.opengis.net/wfs"
            xmlns:ogc="http://www.opengis.net/ogc"
            xmlns:gml="http://www.opengis.net/gml"
            xmlns:{workspace}="{workspace}">
            <wfs:Update typeName="{workspace}:{layer_name}">
                <wfs:Property>
                    <wfs:Name>{property_to_update}</wfs:Name>
                    <wfs:Value>{escape(str(new_value))}</wfs:Value>
                </wfs:Property>
                <ogc:Filter>
                    {filter_section}
                </ogc:Filter>
            </wfs:Update>
        </wfs:Transaction>
    """

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(
                geoserver_url,
                data=wfs_update.encode("utf-8"),
                headers=headers,
                auth=auth
            )
            if response.status_code != 200 or "<wfs:Exception" in response.text or "<ows:Exception" in response.text:
                log_message = f"Error on Updating Layer Property of {doctype} - {doc_name}\n Attempt {attempt} - Status Code: {response.status_code}\nResponse: {response.text}"
                frappe.log_error(message=log_message, title="GeoServer Layer Property Error")
                time.sleep(delay)
                continue  
            return 

        except requests.RequestException as e:
            frappe.log_error(message=f"Error on Updating Layer Property of {doctype} - {doc_name}\nAttempt {attempt} - Exception: {str(e)}", title="GeoServer Layer Update Request Error")
            if attempt == max_retries:
                raise
            time.sleep(delay)

