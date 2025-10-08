import frappe
from frappe import _
import pandas as pd
import json

@frappe.whitelist()
def get_filtered_data(region=None, municipalities=None, sections=None, parcels=None,
                      parcel_status=None, assigned=None, economic_inactivity=None,
                      start_date=None, end_date=None, default=False):

    default = str(default).lower() == "true"

    # ---------- Redis Cache Early Exit ----------
    cache = frappe.cache()
    cache_key = f"filtered_data:all"
    if default:
        cached = cache.get_value(cache_key)
        if cached:
            return frappe.parse_json(cached)

    # ---------- Parse JSON filters ----------
    municipalities = set(json.loads(municipalities)) if municipalities else set()
    sections = json.loads(sections) if sections else []
    parcels = json.loads(parcels) if parcels else []
    parcel_status = set(json.loads(parcel_status)) if parcel_status else set()
    assigned = set(json.loads(assigned)) if assigned else set()
    economic_inactivity = set(json.loads(economic_inactivity)) if economic_inactivity else set()

    sections_only = set(s.split(":")[-1] for s in sections)

    # ---------- Preprocess parcels map (section -> set(parcel_no)) ----------
    parcels_map = {}
    for p in parcels:
        parts = p.split(":")
        if len(parts) >= 3:
            _, sec, pno = parts
            parcels_map.setdefault(sec, set()).add(str(pno))

    # ---------- Fetch parcels with minimal filtering in SQL ----------
    parcels_query = "SELECT name, creation, region, municipality, section, cadastral_parcel_number, status, assigned, is_absence_of_economic_activity FROM `tabCadastral Parcel` WHERE 1=1"
    args = []

    if region:
        parcels_query += " AND region=%s"
        args.append(region)
    if municipalities:
        parcels_query += " AND municipality IN (%s)" % ",".join(["%s"]*len(municipalities))
        args.extend(list(municipalities))
    if start_date and end_date:
        parcels_query += " AND creation BETWEEN %s AND %s"
        args.extend([start_date, end_date])

    parcels_data = frappe.db.sql(parcels_query, args, as_dict=True)

    if not parcels_data:
        result = {"total_parcels": 0, "visited_parcels": 0, "ent_listed": 0, "ent_inspeted": 0, "ent_idn": 0}
        if default:
            cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)
        return result

    parcels_df = pd.DataFrame(dict(d) for d in parcels_data)
    parcels_df["parcel_no"] = parcels_df["cadastral_parcel_number"].astype(str)

    # ---------- Apply remaining filters in Python ----------
    mask = pd.Series(True, index=parcels_df.index)

    if parcels_map:
        mask2 = pd.Series(False, index=parcels_df.index)
        for sec, pset in parcels_map.items():
            mask2 |= (parcels_df["section"] == sec) & (parcels_df["parcel_no"].isin(pset))
        mask &= mask2
    elif sections_only:
        mask &= parcels_df["section"].isin(sections_only)

    if assigned:
        mask &= parcels_df["assigned"].isin(assigned)
    if economic_inactivity:
        mask &= parcels_df["is_absence_of_economic_activity"].isin(economic_inactivity)
    if parcel_status:
        mask &= parcels_df["status"].isin(parcel_status)

    assigned_df = parcels_df[mask]

    if assigned_df.empty:
        result = {"total_parcels": 0, "visited_parcels": 0, "ent_listed": 0, "ent_inspeted": 0, "ent_idn": 0}
        if default:
            cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)
        return result

    # ---------- Fetch enterprise data ----------
    enterprise_df = pd.DataFrame(frappe.db.sql(
        "SELECT name, cadastral_parent FROM `tabEnterprise`", as_list=True), columns=["enterprise", "cadastral_parent"])
    idn_df = pd.DataFrame(frappe.db.sql(
        "SELECT name, cadastral_parent FROM `tabEnterprise Identification`", as_list=True), columns=["idn", "cadastral_parent"])

    # ---------- Compute results ----------
    ent_inspected = enterprise_df[enterprise_df["cadastral_parent"].isin(assigned_df["name"])].shape[0]
    ent_idn = idn_df[idn_df["cadastral_parent"].isin(assigned_df["name"])].shape[0]

    visited_parcels = pd.concat([
        enterprise_df[["cadastral_parent"]],
        idn_df[["cadastral_parent"]]
    ]).drop_duplicates()

    assigned_df["visited"] = (
        assigned_df["name"].isin(visited_parcels["cadastral_parent"])
        | (assigned_df["is_absence_of_economic_activity"] == "Yes")
    )

    visited = assigned_df[assigned_df["visited"]]["name"].nunique()

    result = {
        "total_parcels": len(assigned_df),
        "visited_parcels": visited,
        "ent_listed": ent_inspected + ent_idn,
        "ent_inspeted": ent_inspected,
        "ent_idn": ent_idn
    }

    if default:
        cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)

    return result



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
