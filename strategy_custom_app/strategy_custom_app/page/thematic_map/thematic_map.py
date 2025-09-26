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
        filters["is_absence_of_economic_activity"] = ("in", economic_inactivity)

    if start_date and end_date:
        filters["creation"] = ["between", [start_date, end_date]]
        
    parcels_list = frappe.get_all("Cadastral Parcel", filters=filters, fields=["name","creation"])
    total = len(parcels_list)
    if total <= 0:
        frappe.msgprint(_("No Data"))
        return {"total": 0}
    return {"total": total}


@frappe.whitelist()
def get_assigned_parcels(assigned, sections, municipality):
    values = json.loads(assigned) if assigned else []
    sections = json.loads(sections) if sections else []
    sections= [s.split(":")[1] for s in sections]
    municipality = json.loads(municipality) if municipality else []

    if not sections:
        frappe.msgprint(_("Select Sections to see the Assigned values."))
        return []

    filters = {}
    if values:
        filters['assigned'] = ('in', values)
    if sections:
        filters['section'] = ('in', sections)
    if municipality:
        filters['municipality'] = ('in', municipality)

    parcels_val = frappe.get_all(
        "Cadastral Parcel",
        filters=filters,
        fields=["name", "municipality", "region", "ilots", "lots", "latitude", "longitude", "assigned"]
    )

    if not parcels_val:
        return []
    df = pd.DataFrame([dict(d) for d in parcels_val])
    df["assigned"] = df["assigned"].str.lower()
    df["type"] = "assigned"
    df["value"] = df["assigned"]
    return df.to_dict(orient="records")


@frappe.whitelist()
def get_status_parcels(status , sections, municipality):
    status = json.loads(status) if status else []
    sections = json.loads(sections) if sections else []
    sections= [s.split(":")[1] for s in sections]
    municipality = json.loads(municipality) if municipality else []
    if not sections:
        frappe.msgprint(_("Select Sections to see the Status of Paarcel."))
        return []
    
    filters = {}
    if status:
        filters['status'] = ('in', status)
    if sections:
        filters['section'] = ('in', sections)
    if municipality:
        filters['municipality'] = ('in', municipality)

    parcels_val = frappe.get_all(
        "Cadastral Parcel",
        filters=filters,
        fields=["name", "municipality", "region", "ilots", "lots", "latitude", "longitude", "status"]
    )
    if not parcels_val:
        return []
    df = pd.DataFrame([dict(d) for d in parcels_val])
    df["status"] = df["status"].str.lower()
    df["type"] = "status"
    df["value"] = df["status"]
    return df.to_dict(orient="records")


@frappe.whitelist()
def get_economic_parcels(economic , sections, municipality):
    economic = json.loads(economic) if economic else []
    sections = json.loads(sections) if sections else []
    sections= [s.split(":")[1] for s in sections]
    municipality = json.loads(municipality) if municipality else []
    if not sections:
        frappe.msgprint(_("Select Sections to see the Status of Paarcel."))
        return []
    
    filters = {}
    if economic:
        filters['is_absence_of_economic_activity'] = ('in', economic)
    if sections:
        filters['section'] = ('in', sections)
    if municipality:
        filters['municipality'] = ('in', municipality)

    parcels_val = frappe.get_all(
        "Cadastral Parcel",
        filters=filters,
        fields=["name", "municipality", "region", "ilots", "lots", "latitude", "longitude", "is_absence_of_economic_activity"]
    )
    if not parcels_val:
        return []
    df = pd.DataFrame([dict(d) for d in parcels_val])
    df["is_absence_of_economic_activity"] = df["is_absence_of_economic_activity"].str.lower()
    df["type"] = "economic"
    df["value"] = df["is_absence_of_economic_activity"]
    df.rename(columns={"is_absence_of_economic_activity": "economic"}, inplace=True)
    return df.to_dict(orient="records")


@frappe.whitelist()
def get_activity_parcels(activity, sections, municipality):
    activity = json.loads(activity) if activity else []
    sections = json.loads(sections) if sections else []
    sections= [s.split(":")[1] for s in sections]
    municipality = json.loads(municipality) if municipality else []
    
    if not sections:
        frappe.msgprint(_("Select Sections to see the Economic activity census surveys."))
        return []
    if not municipality:
        frappe.msgprint(_("Select Municipality to see the Economic activity census surveys."))
        return []

    combined_df = pd.DataFrame()
    activity_map = {
        "Enterprise": "Enterprise",
        "Enterprise Identification": "Enterprise Identification"
    }
    for act in activity:
        doctype = activity_map.get(act)
        if not doctype:
            continue
        
        parcels = frappe.get_all(
            "Cadastral Parcel",
            filters={
                "section": ("in", sections),
                "municipality":("in",municipality),
                "name": ("in", frappe.get_all(doctype, pluck="cadastral_parent"))
                
            },
            fields=["name", "latitude", "longitude"]
        )

        if parcels:
            df = pd.DataFrame(dict(d) for d in parcels)
            df["activity"] = act
            combined_df = pd.concat([combined_df, df], ignore_index=True)

    if combined_df.empty:
        return []
    combined_df["activity"] = combined_df["activity"].str.lower()
    combined_df["type"] = "economic"
    combined_df["value"] = combined_df["activity"]
    return combined_df.to_dict(orient="records")


@frappe.whitelist()
def get_tax_payer(tax_payer, sections, municipality):
    sections = json.loads(sections) if sections else []
    sections= [s.split(":")[1] for s in sections]
    tax_payer = json.loads(tax_payer) if tax_payer else []
    municipality = json.loads(municipality) if municipality else []

    if not sections:
        frappe.msgprint(_("Select Sections to see the Status of Parcel."))
        return []
    if not municipality:
        frappe.msgprint(_("Select Municipality to see the Economic activity census surveys."))
        return []

    combined_df = pd.DataFrame()

    parcels = frappe.db.sql("""
        SELECT 
            cp.name,
            cp.latitude,
            cp.longitude,
            e.taxpayer_type
        FROM `tabCadastral Parcel` cp
        INNER JOIN `tabEnterprise` e 
            ON cp.name = e.cadastral_parent
        WHERE cp.section IN %(sections)s
          AND cp.municipality IN %(municipality)s
          AND e.taxpayer_type IN %(taxpayer_type)s
    """, {"sections": tuple(sections), "municipality": tuple(municipality),"taxpayer_type": tuple(tax_payer)},as_dict=True)

    if parcels:
        df = pd.DataFrame(dict(d) for d in parcels)
        df["taxpayer_type"] = df["taxpayer_type"].str.lower()
        df["type"] = "tax_payer"
        df["value"] = df["taxpayer_type"]
        df.rename(columns={"taxpayer_type": "tax_payer"}, inplace=True)
        combined_df = pd.concat([combined_df, df], ignore_index=True)

    if combined_df.empty:
        return []

    return combined_df.to_dict(orient="records")


@frappe.whitelist()
def get_enetrprise_status_parcels(status_ent, sections, municipality):
    sections = json.loads(sections) if sections else []
    sections= [s.split(":")[1] for s in sections]
    status_ent = json.loads(status_ent) if status_ent else []
    municipality = json.loads(municipality) if municipality else []

    if not sections:
        frappe.msgprint(_("Select Sections to see the Status of Parcel."))
        return []
    if not municipality:
        frappe.msgprint(_("Select Municipality to see the Economic activity census surveys."))
        return []

    combined_df = pd.DataFrame()

    parcels = frappe.db.sql("""
        SELECT 
            cp.name,
            cp.latitude,
            cp.longitude,
            e.status as status_ent
        FROM `tabCadastral Parcel` cp
        INNER JOIN `tabEnterprise` e 
            ON cp.name = e.cadastral_parent
        WHERE cp.section IN %(sections)s
          AND cp.municipality IN %(municipality)s
          AND e.status IN %(status_ent)s
    """, {"sections": tuple(sections), "municipality": tuple(municipality),"status_ent": tuple(status_ent)},as_dict=True)

    if parcels:
        df = pd.DataFrame(dict(d) for d in parcels)
        df["status_ent"] = df["status_ent"].str.lower()
        df["type"] = "status_ent"
        df["value"] = df["status_ent"]
        df.rename(columns={"status_ent": "status_ent"}, inplace=True)
        combined_df = pd.concat([combined_df, df], ignore_index=True)

    if combined_df.empty:
        return []

    return combined_df.to_dict(orient="records")
