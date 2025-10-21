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
    cache_key = f"filtered_data:"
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


# @frappe.whitelist()
# def get_status_parcels(status , sections, municipality):
#    status = json.loads(status) if status else []
#    sections = json.loads(sections) if sections else []
#    sections= [s.split(":")[1] for s in sections]
#    municipality = json.loads(municipality) if municipality else []
#    if not sections:
#        frappe.msgprint(_("Select Sections to see the Status of Paarcel."))
#        return []
  
#    filters = {}
#    if status:
#        filters['status'] = ('in', status)
#    if sections:
#        filters['section'] = ('in', sections)
#    if municipality:
#        filters['municipality'] = ('in', municipality)


#    parcels_val = frappe.get_all(
#        "Cadastral Parcel",
#        filters=filters,
#        fields=["name", "municipality", "region","status","section","cadastral_parcel_number"]
#    )
#    if not parcels_val:
#        return []
#    df = pd.DataFrame([dict(d) for d in parcels_val])
#    cache = frappe.cache()
#    cache_key = f"municipality:{municipality[0]}"
#    cached = cache.get_value(cache_key)
#    cached_json = json.loads(cached)
#    polygon= cached_json.get('parcel_polygons')
#    centroids = pd.DataFrame()
#    if cached:
#        df['centroid'] = df.apply(lambda row: get_centroid_from_cache(row, polygon), axis=1)
#        centroids = df[df['centroid'].notnull()].copy()
#        centroids.reset_index(drop=True, inplace=True)
#        centroids_tuple = tuple(centroids['centroid'].tolist())
#    map_layer = 'aboisso_29_08_25:MAP_ABOISSO_VISITED'
#    df["status"] = df["status"].str.lower()
#    df["type"] = "status"
#    df["value"] = df["status"]
#    return map_layer, centroids_tuple




# def get_centroid_from_cache(row, cached):
#    section = row['section']
#    parcel_number = str(row['cadastral_parcel_number'])  # ensure string if keys are strings
#    try:
#        return cached[section][parcel_number]['centroide']
#    except KeyError:
#        return None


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


# @frappe.whitelist()
# def load_polygon_data(region_name: str):
#     user = frappe.session.user
#     cache = frappe.cache()
#     cache_key = f"region_data:{region_name}"
#     cached = cache.get_value(cache_key)
#     if cached:
#         return frappe.parse_json(cached)

#     # Fetch parcels data
#     parcels_data = frappe.get_all(
#         "Cadastral Parcel",
#         fields=[
#             'name', 'section', 'latitude', 'longitude', 'is_absence_of_economic_activity',
#             'cadastral_parcel_number', 'assigned'
#         ],
#         filters={
#             'status': 'À Visiter',
#             'region': region_name
#         }
#     )

#     # Fetch enterprise and identification data
#     enterprise_data = frappe.db.sql(
#         """
#         SELECT name, cadastral_parent, status, taxpayer_type
#         FROM `tabEnterprise`
#         """,
#         as_list=True
#     )

#     enterprise_idn_data = frappe.db.sql(
#         """
#         SELECT name, cadastral_parent
#         FROM `tabEnterprise Identification`
#         """,
#         as_list=True
#     )

#     # Convert to DataFrames
#     parcels_df = pd.DataFrame(dict(d) for d in parcels_data)
#     enterprise_df = pd.DataFrame(enterprise_data, columns=["enterprise", "cadastral_parent","status","taxpayer_type"])
#     idn_df = pd.DataFrame(enterprise_idn_data, columns=["idn", "cadastral_parent"])

#     # Add label column
#     parcels_df["label"] = parcels_df["section"] + " - " + parcels_df["cadastral_parcel_number"].astype(str)

#     # Filter parcels based on user
#     if user != "Administrator":
#         email_parcels = frappe.db.sql(
#             """
#             SELECT parent FROM `tabCadastral Emails`
#             WHERE email = %s
#             """,
#             (user,),
#             as_dict=True
#         )
#         email_df = pd.DataFrame(email_parcels)
#         parcels_df = parcels_df[parcels_df["name"].isin(email_df["parent"])]

#     if parcels_df.empty:
#         return {}

#     # Determine visited parcels
#     visited_parcels = pd.concat([
#         enterprise_df[["cadastral_parent"]],
#         idn_df[["cadastral_parent"]]
#     ]).drop_duplicates()

#     parcels_df["visited"] = (
#         parcels_df["name"].isin(visited_parcels["cadastral_parent"])
#         | (parcels_df["is_absence_of_economic_activity"] == "Yes")
#     )

#     # Prepare result
#     result = {
#         "visited_parcels": parcels_df[parcels_df["visited"]]["label"].tolist(),
#         "to_visit_parcel": parcels_df[~parcels_df["visited"]]["label"].tolist(),
#         "assigned_parcel": parcels_df[parcels_df["assigned"].notnull()]["label"].tolist(),
#         "enterprise_details": {
#             parcels_df.loc[parcels_df["name"] == row["cadastral_parent"], "label"].iloc[0]: {
#                 "status": row["status"],
#                 "taxpayer_type": row["taxpayer_type"]
#             }
#             for _, row in enterprise_df.iterrows()
#             if not parcels_df.loc[parcels_df["name"] == row["cadastral_parent"]].empty
#         },
#         "enterprise_identification": idn_df["cadastral_parent"].tolist()
#     }

#     # Cache the result
#     cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)

#     return result

# @frappe.whitelist()
# def load_polygon_data(municipality: str):
#     if len(municipality)<=0:
#         return
#     user = frappe.session.user
#     cache = frappe.cache()
#     cache_key = f"polygon_data:{municipality}"
#     cached = cache.get_value(cache_key)
#     if cached:
#         return frappe.parse_json(cached)

#     # Fetch parcel data
#     parcels_data = frappe.get_all(
#         "Cadastral Parcel",
#         fields=[
#             "name", "section", "latitude", "longitude",
#             "is_absence_of_economic_activity",
#             "cadastral_parcel_number", "assigned", "status", "region"
#         ],
#         filters={
#             "municipality": municipality
#         }
#     )

#     if not parcels_data:
#         return {}

#     # Fetch enterprise and identification data
#     enterprise_data = frappe.db.sql(
#         """SELECT name, cadastral_parent, status, taxpayer_type FROM `tabEnterprise`""",
#         as_list=True
#     )
#     enterprise_idn_data = frappe.db.sql(
#         """SELECT name, cadastral_parent FROM `tabEnterprise Identification`""",
#         as_list=True
#     )

#     parcels_df = pd.DataFrame(dict(d) for d in parcels_data)
#     enterprise_df = pd.DataFrame(enterprise_data, columns=["enterprise", "cadastral_parent","status","taxpayer_type"])
#     idn_df = pd.DataFrame(enterprise_idn_data, columns=["idn", "cadastral_parent"])

#     # Filter parcels based on user access
#     if user != "Administrator":
#         email_parcels = frappe.db.sql(
#             """SELECT parent FROM `tabCadastral Emails` WHERE email = %s""",
#             (user,),
#             as_dict=True
#         )
#         if email_parcels:
#             allowed = pd.DataFrame(email_parcels)["parent"]
#             parcels_df = parcels_df[parcels_df["name"].isin(allowed)]

#     if parcels_df.empty:
#         return {}

#     # Identify visited parcels
#     visited_parcels = pd.concat([
#         enterprise_df[["cadastral_parent"]],
#         idn_df[["cadastral_parent"]]
#     ]).drop_duplicates()

#     parcels_df["visited"] = (
#         parcels_df["name"].isin(visited_parcels["cadastral_parent"])
#         | (parcels_df["is_absence_of_economic_activity"] == "Yes")
#     )

#     def build_nested_dict(df):
#         nested = {}
#         for _, row in df.iterrows():
#             section = row["section"]
#             parcel_no = str(row["cadastral_parcel_number"])
#             nested.setdefault(section, {})
#             nested[section][parcel_no] = {
#                 "latitude": row["latitude"],
#                 "longitude": row["longitude"]
#             }
#         return nested

#     # Split into categories
#     visited_df = parcels_df[parcels_df["visited"]]
#     to_visit_df = parcels_df[~parcels_df["visited"]]
#     economic_yes_df = parcels_df[parcels_df["is_absence_of_economic_activity"] == "Yes"]
#     economic_no_df = parcels_df[parcels_df["is_absence_of_economic_activity"] == "No"]

#     # Final nested result
#     result = {
#         "visited_parcels": build_nested_dict(visited_df),
#         "to_visit_parcel": build_nested_dict(to_visit_df),
#         "economic_activity_yes": build_nested_dict(economic_yes_df),
#         "economic_activity_no": build_nested_dict(economic_no_df)
#     }

#     # Cache for 10 minutes
#     cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=600)

#     return result