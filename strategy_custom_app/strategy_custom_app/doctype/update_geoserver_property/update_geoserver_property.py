# Copyright (c) 2025, Oumar and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
import json
import requests
import os
from xml.sax.saxutils import escape
import pandas as pd

GEO_SERVER_URL = 'https://geoserver.groupstrategy7.com/'
GEO_SERVER_USERNAME = 'admin'
GEO_SERVER_PASSWORD = 'strategy@123'

BATCH_SIZE = 1000


class UpdateGeoserverProperty(Document):

    def validate(self):
        if not self.municipality:
            frappe.throw(_("Select municipality"))

    def after_insert(self):
        self.update_geoserver_layer()

    def update_geoserver_layer(self):
        """
        Build separate queues for visited and not_visited centroids.
        """
        centroids_by_status = get_centroid_values(self.municipality, self.sql)

        visited_vals = centroids_by_status.get("visited", [])
        not_visited_vals = centroids_by_status.get("not_visited", [])

        if not visited_vals and not_visited_vals:
            frappe.msgprint(_("No records found to update."))
            return {"status": "success", "details": "No records found to update."}

        total_records = len(visited_vals) + len(not_visited_vals)
        
        # Calculate total batches for progress tracking
        visited_batches = len([visited_vals[i:i + BATCH_SIZE] for i in range(0, len(visited_vals), BATCH_SIZE)]) if visited_vals else 0
        not_visited_batches = len([not_visited_vals[i:i + BATCH_SIZE] for i in range(0, len(not_visited_vals), BATCH_SIZE)]) if not_visited_vals else 0
        total_batches = visited_batches + not_visited_batches

        # Send initial progress update
        frappe.publish_realtime(
            event="geoserver_update_progress",
            message={
                "doc_name": self.name,
                "status": "started",
                "total_records": total_records,
                "total_batches": total_batches,
                "completed_batches": 0,
                "progress_percentage": 0
            },
            user=frappe.session.user
        )

        # Enqueue visited → "Visited"
        _enqueue_category_batches(
            workspace=self.workspace,
            layer_name=self.layer_name,
            property_to_update=self.property_to_update,
            new_value="Visited",
            filter_property=self.filter_property,
            values=visited_vals,
            batch_size=BATCH_SIZE,
            doc_name=self.name,
            category_label="visited",
            total_batches=total_batches
        )

        # Enqueue not_visited → "To Visit"
        _enqueue_category_batches(
            workspace=self.workspace,
            layer_name=self.layer_name,
            property_to_update=self.property_to_update,
            new_value="To Visit",
            filter_property=self.filter_property,
            values=not_visited_vals,
            batch_size=BATCH_SIZE,
            doc_name=self.name,
            category_label="not_visited",
            total_batches=total_batches
        )

        return {
            "status": "queued",
            "details": "Queued batches for visited and not_visited",
            "total_records": total_records,
            "total_batches": total_batches
        }


def _enqueue_category_batches(workspace, layer_name, property_to_update, new_value,
                              filter_property, values, batch_size, doc_name, category_label, total_batches):
    """
    Split a category list into batches and enqueue each batch.
    """
    if not values:
        return

    batches = [values[i:i + batch_size] for i in range(0, len(values), batch_size)]
    frappe.msgprint(_(f"Queuing {len(values)} {category_label} records in {len(batches)} batches of {batch_size}"))

    for idx, batch in enumerate(batches, 1):
        frappe.enqueue(
            method="strategy_custom_app.strategy_custom_app.doctype.update_geoserver_property.update_geoserver_property.process_geoserver_batch",
            queue="long",
            timeout=6200,
            is_async=True,
            workspace=workspace,
            layer_name=layer_name,
            property_to_update=property_to_update,
            new_value=new_value,
            filter_property=filter_property,
            filter_values=batch,
            batch_number=idx,
            total_batches=total_batches,
            doc_name=doc_name,
            category_label=category_label
        )
        # process_geoserver_batch(
        #     workspace=workspace,
        #     layer_name=layer_name,
        #     property_to_update=property_to_update,
        #     new_value=new_value,
        #     filter_property=filter_property,
        #     filter_values=batch,
        #     batch_number=idx,
        #     total_batches=total_batches,
        #     doc_name=doc_name
        # )


@frappe.whitelist()
def process_geoserver_batch(workspace, layer_name, property_to_update,
                            new_value, filter_property, filter_values,
                            batch_number, total_batches, doc_name, category_label=""):
    """
    Process a single batch of GeoServer updates (runs in background queue).
    """
    try:
        result = update_geoserver_properties(
            workspace=workspace,
            layer_name=layer_name,
            property_to_update=property_to_update,
            new_value=new_value,
            filter_property=filter_property,
            filter_values=filter_values
        )

        # # Add progress comment to the doc
        # doc = frappe.get_doc("Update Geoserver Property", doc_name)
        # doc.add_comment(
        #     "Comment",
        #     f"Batch {batch_number}/{total_batches} completed: {len(filter_values)} records updated (new_value='{new_value}')"
        # )

        # Calculate progress percentage
        progress_percentage = int((batch_number / total_batches) * 100)

        # Push progress to the client in real-time
        frappe.publish_realtime(
            event="geoserver_update_progress",
            message={
                "doc_name": doc_name,
                "batch": batch_number,
                "total_batches": total_batches,
                "records_updated": len(filter_values),
                "status": "processing",
                "progress_percentage": progress_percentage,
                "new_value": new_value,
                "category_label": category_label
            },
            user=frappe.session.user
        )

        # If this is the last batch, send completion message
        if batch_number == total_batches:
            frappe.publish_realtime(
                event="geoserver_update_progress",
                message={
                    "doc_name": doc_name,
                    "status": "completed",
                    "progress_percentage": 100,
                    "total_batches": total_batches
                },
                user=frappe.session.user
            )

        return result

    except Exception as e:
        frappe.log_error(
            message=str(e),
            title=f"GeoServer Batch Update Failed - Batch {batch_number}/{total_batches}"
        )

        # Notify client of failure
        frappe.publish_realtime(
            event="geoserver_update_progress",
            message={
                "doc_name": doc_name,
                "batch": batch_number,
                "total_batches": total_batches,
                "status": "error",
                "error": str(e)
            },
            user=frappe.session.user
        )

        raise


def update_geoserver_properties(workspace, layer_name, property_to_update,
                                new_value, filter_property, filter_values):
    """
    Generic function to update GeoServer layer properties.
    Expects filter_values: list[str] (e.g., centroid strings).
    """
    geoserver_url = "https://geoserver.groupstrategy7.com/geoserver/wfs"
    auth = (GEO_SERVER_USERNAME, GEO_SERVER_PASSWORD)
    headers = {"Content-Type": "text/xml", "Accept": "application/xml"}

    conditions = []
    for v in filter_values:
        if v is None:
            continue
        v_str = escape(str(v).strip())
        conditions.append(f"""
            <ogc:PropertyIsEqualTo>
                <ogc:PropertyName>{filter_property}</ogc:PropertyName>
                <ogc:Literal>{v_str}</ogc:Literal>
            </ogc:PropertyIsEqualTo>
        """)

    if not conditions:
        return {"status": "success", "details": "Nothing to update (empty filter_values)."}

    filter_section = conditions[0] if len(conditions) == 1 else f"<ogc:Or>{''.join(conditions)}</ogc:Or>"

    prefix = workspace.lower().replace(" ", "_")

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


    response = requests.post(
        geoserver_url,
        data=wfs_update.encode("utf-8"),
        headers=headers,
        auth=auth
    )

    if response.status_code == 200:
        if "<wfs:Exception" in response.text or "<ows:Exception" in response.text:
            frappe.log_error(message=response.text, title="GeoServer WFS Exception")
            frappe.throw(_("GeoServer WFS Exception occurred."))
        return {
            "status": "success",
            "details": f"Updated {len(filter_values)} records successfully.",
            "layer": layer_name,
            "records_updated": len(filter_values)
        }

    error_msg = (
        f"Failed to update GeoServer layer: {layer_name}\n"
        f"Status: {response.status_code}\nResponse: {response.text}"
    )
    frappe.log_error(message=error_msg, title="GeoServer Update Failed")
    frappe.throw(_(error_msg))


def get_centroid_values(municipality, sql_conditions=None):
    """
    Get visited and not visited centroid values for a municipality.
    """
    enterprise_data = frappe.db.sql("""
        SELECT name, cadastral_parent FROM `tabEnterprise`
    """, as_list=True)

    enterprise_idn_data = frappe.db.sql("""
        SELECT name, cadastral_parent FROM `tabEnterprise Identification`
    """, as_list=True)

    parcels_data = frappe.db.sql("""
        SELECT name, cadastral_parcel, municipality, is_absence_of_economic_activity
        FROM `tabCadastral Parcel` 
        WHERE municipality = %s
    """, (municipality,), as_list=True)

    enterprise_df = pd.DataFrame(enterprise_data, columns=["enterprise", "cadastral_parent"])
    idn_df = pd.DataFrame(enterprise_idn_data, columns=["idn", "cadastral_parent"])
    parcels_df = pd.DataFrame(parcels_data, columns=["parcel", "cadastral_parcel", "municipality", "is_absence"])

    if parcels_df.empty:
        frappe.throw(_("No Cadastral Parcels"))

    parcels_df = parcels_df[parcels_df["municipality"] == municipality]

    visited_parcels = pd.concat([
        enterprise_df[["cadastral_parent"]],
        idn_df[["cadastral_parent"]]
    ]).drop_duplicates()

    parcels_df["visited"] = (
        parcels_df["parcel"].isin(visited_parcels["cadastral_parent"]) |
        (parcels_df["is_absence"] == "Yes")
    )

    parcels_df["centroid_clean"] = parcels_df["cadastral_parcel"].astype(str).str.split(" ").str[-1].str.strip()

    visited_centroids = parcels_df.loc[parcels_df["visited"], "centroid_clean"].dropna().astype(str).loc[lambda x: x != "None"].tolist()
    not_visited_centroids = parcels_df.loc[~parcels_df["visited"], "centroid_clean"].dropna().astype(str).loc[lambda x: x != "None"].tolist()

    return {
        "visited": visited_centroids,
        "not_visited": not_visited_centroids
    }