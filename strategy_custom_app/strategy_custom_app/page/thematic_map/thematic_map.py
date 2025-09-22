import frappe
from frappe import _
import pandas as pd
import json

@frappe.whitelist()
def get_filtered_data(region=None, municipalities=None, sections=None, parcels=None,
                      parcel_status=None, assigned=None,economic_inactivity=None, start_date=None, end_date=None):

    if municipalities:
        municipalities = json.loads(municipalities)
    if sections:
        sections = json.loads(sections)
    if parcels:
        parcels = json.loads(parcels)
    if parcel_status:
        parcel_status = json.loads(parcel_status)
    if assigned:
        assigned = json.loads(assigned)
    if economic_inactivity:
        economic_inactivity = json.loads(economic_inactivity)
    filters = {}

    if region:
        filters["region"] = region
    if municipalities:
        filters["municipality"] = ("in", municipalities)
    if sections:
        filters["section"] = ("in", sections)
    if parcels:
        filters["name"] = ("in", parcels)
    if parcel_status:
        filters["status"] = ("in", parcel_status)
    if assigned:
        filters["assigned"] = ("in", assigned)
    if economic_inactivity:
        filters["is_absence_of_economic_activity"] = economic_inactivity

    if start_date and end_date:
        filters["creation"] = ["between", [start_date, end_date]]
        
    parcels_list = frappe.get_all("Cadastral Parcel", filters=filters, fields=["name","creation"])
    total = len(parcels_list)
    return {"total": total}


@frappe.whitelist()
def get_assigned_parcels(assigned, sections):
    values = json.loads(assigned) if assigned else []
    sections = json.loads(sections) if sections else []

    if not sections:
        frappe.msgprint(_("Select Sections to see the Assigned values."))
        return []

    filters = {}
    if values:
        filters['assigned'] = ('in', values)
    if sections:
        filters['section'] = ('in', sections)

    parcels_val = frappe.get_all(
        "Cadastral Parcel",
        filters=filters,
        fields=["name", "municipality", "region", "ilots", "lots", "latitude", "longitude", "assigned"]
    )

    if not parcels_val:
        return []

    # Convert to DataFrame
    df = pd.DataFrame([dict(d) for d in parcels_val])

    # Add type + value columns dynamically
    df["assigned"] = df["assigned"].str.lower()

    # Add type/value for frontend
    df["type"] = "assigned"
    df["value"] = df["assigned"]


    # Convert back to list of dicts for JS
    return df.to_dict(orient="records")

@frappe.whitelist()
def get_status_parcels(status , sections):
    status = json.loads(status) if status else []
    sections = json.loads(sections) if sections else []

    if not sections:
        frappe.msgprint(_("Select Sections to see the Status of Paarcel."))
        return []
    filters = {}
    if status:
        filters['status'] = ('in', status)
    if sections:
        filters['section'] = ('in', sections)

    parcels_val = frappe.get_all(
        "Cadastral Parcel",
        filters=filters,
        fields=["name", "municipality", "region", "ilots", "lots", "latitude", "longitude", "status"]
    )

    if not parcels_val:
        return []

    # Convert to DataFrame
    df = pd.DataFrame([dict(d) for d in parcels_val])

    # Add type + value columns dynamically
    df["status"] = df["status"].str.lower()

    # Add type/value for frontend
    df["type"] = "status"
    df["value"] = df["status"]


    # Convert back to list of dicts for JS
    return df.to_dict(orient="records")


@frappe.whitelist()
def get_economic_parcels(economic , sections):
    economic = json.loads(economic) if economic else []
    sections = json.loads(sections) if sections else []

    if not sections:
        frappe.msgprint(_("Select Sections to see the Status of Paarcel."))
        return []
    filters = {}
    if economic:
        filters['is_absence_of_economic_activity'] = ('in', economic)
    if sections:
        filters['section'] = ('in', sections)

    parcels_val = frappe.get_all(
        "Cadastral Parcel",
        filters=filters,
        fields=["name", "municipality", "region", "ilots", "lots", "latitude", "longitude", "is_absence_of_economic_activity"]
    )

    if not parcels_val:
        return []

    # Convert to DataFrame
    df = pd.DataFrame([dict(d) for d in parcels_val])

    # Add type + value columns dynamically
    df["is_absence_of_economic_activity"] = df["is_absence_of_economic_activity"].str.lower()

    # Add type/value for frontend
    df["type"] = "economic"
    df["value"] = df["is_absence_of_economic_activity"]


    # Convert back to list of dicts for JS
    return df.to_dict(orient="records")