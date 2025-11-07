import frappe
from frappe import _
import pandas as pd
import json


# ============================================================================
# MAIN FILTER DATA FUNCTION - OPTIMIZED
# ============================================================================
@frappe.whitelist()
def get_filtered_data(region=None, municipalities=None, sections=None, parcels=None,
                     parcel_status=None, assigned=None, economic_inactivity=None,
                     start_date=None, end_date=None, default=False):

   default = str(default).lower() == "true"

   # ---------- Redis Cache Early Exit ----------
   cache = frappe.cache()
   cache_key = f"filtered_data:{region}:{municipalities}:{sections}:{parcels}"


   if default:
       cached = cache.get_value(cache_key)
       if cached:
           return frappe.parse_json(cached)


   # ---------- Parse JSON filters (optimized) ----------
   municipalities = set(json.loads(municipalities)) if municipalities else set()
   sections = json.loads(sections) if sections else []
   parcels = json.loads(parcels) if parcels else []
   parcel_status = set(json.loads(parcel_status)) if parcel_status else set()
   assigned = set(json.loads(assigned)) if assigned else set()
   economic_inactivity = set(json.loads(economic_inactivity)) if economic_inactivity else set()


   sections_only = set(s.split(":")[-1] for s in sections) if sections else set()


   # ---------- Preprocess parcels map ----------
   parcels_map = {}
   for p in parcels:
       parts = p.split(":")
       if len(parts) >= 3:
           _, sec, pno = parts
           parcels_map.setdefault(sec, set()).add(str(pno))


   # ---------- Build optimized SQL query with more filters ----------
   parcels_query = """
       SELECT
           name,
           creation,
           region,
           municipality,
           section,
           cadastral_parcel_number,
           status,
           assigned,
           is_absence_of_economic_activity
       FROM `tabCadastral Parcel`
       WHERE 1=1
   """
   args = []


   # Add filters to reduce dataset size early
   if region:
       parcels_query += " AND region=%s"
       args.append(region)


   if municipalities:
       placeholders = ",".join(["%s"] * len(municipalities))
       parcels_query += f" AND municipality IN ({placeholders})"
       args.extend(list(municipalities))


   if sections_only and not parcels_map:
       placeholders = ",".join(["%s"] * len(sections_only))
       parcels_query += f" AND section IN ({placeholders})"
       args.extend(list(sections_only))


   if parcel_status:
       placeholders = ",".join(["%s"] * len(parcel_status))
       parcels_query += f" AND status IN ({placeholders})"
       args.extend(list(parcel_status))


   if assigned:
       placeholders = ",".join(["%s"] * len(assigned))
       parcels_query += f" AND assigned IN ({placeholders})"
       args.extend(list(assigned))


   if economic_inactivity:
       placeholders = ",".join(["%s"] * len(economic_inactivity))
       parcels_query += f" AND is_absence_of_economic_activity IN ({placeholders})"
       args.extend(list(economic_inactivity))


   if start_date and end_date:
       parcels_query += " AND creation BETWEEN %s AND %s"
       args.extend([start_date, end_date])


   # Execute query
   parcels_data = frappe.db.sql(parcels_query, args, as_dict=True)


   if not parcels_data:
       result = {
           "total_parcels": 0,
           "visited_parcels": 0,
           "ent_listed": 0,
           "ent_inspeted": 0,
           "ent_idn": 0
       }
       if default:
           cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=6000)
       return result


   # Convert to DataFrame efficiently - fix for __array_struct__ error
   parcels_df = pd.DataFrame([dict(d) for d in parcels_data])
   parcels_df["parcel_no"] = parcels_df["cadastral_parcel_number"].astype(str)


   # ---------- Apply parcel-specific filters (only if needed) ----------
   if parcels_map:
       mask = pd.Series(False, index=parcels_df.index)
       for sec, pset in parcels_map.items():
           mask |= (parcels_df["section"] == sec) & (parcels_df["parcel_no"].isin(pset))
       parcels_df = parcels_df[mask]


   if parcels_df.empty:
       result = {
           "total_parcels": 0,
           "visited_parcels": 0,
           "ent_listed": 0,
           "ent_inspeted": 0,
           "ent_idn": 0
       }
       if default:
           cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=6000)
       return result


   # ---------- Fetch enterprise data with JOIN (OPTIMIZED) ----------
   parcel_names = tuple(parcels_df["name"].tolist())


   if len(parcel_names) == 0:
       result = {
           "total_parcels": len(parcels_df),
           "visited_parcels": 0,
           "ent_listed": 0,
           "ent_inspeted": 0,
           "ent_idn": 0
       }
       if default:
           cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=6000)
       return result


   # Single query to get both enterprise types
   placeholders = ",".join(["%s"] * len(parcel_names))
   enterprise_query = f"""
       SELECT cadastral_parent, 'Enterprise' as type
       FROM `tabEnterprise`
       WHERE cadastral_parent IN ({placeholders})
       UNION ALL
       SELECT cadastral_parent, 'Enterprise Identification' as type
       FROM `tabEnterprise Identification`
       WHERE cadastral_parent IN ({placeholders})
   """


   enterprise_data = frappe.db.sql(enterprise_query, parcel_names + parcel_names, as_dict=True)


   if not enterprise_data:
       ent_inspected = 0
       ent_idn = 0
       visited = parcels_df[parcels_df["is_absence_of_economic_activity"] == "Yes"]["name"].nunique()
   else:
       enterprise_df = pd.DataFrame([dict(d) for d in enterprise_data])

       type_counts = enterprise_df.groupby("type").size()
       ent_inspected = type_counts.get("Enterprise", 0)
       ent_idn = type_counts.get("Enterprise Identification", 0)

       visited_parcel_names = set(enterprise_df["cadastral_parent"].unique())

       parcels_df["visited"] = (
           parcels_df["name"].isin(visited_parcel_names) |
           (parcels_df["is_absence_of_economic_activity"] == "Yes")
       )
       visited = parcels_df["visited"].sum()


   result = {
       "total_parcels": len(parcels_df),
       "visited_parcels": int(visited),
       "ent_listed": int(ent_inspected + ent_idn),
       "ent_inspeted": int(ent_inspected),
       "ent_idn": int(ent_idn)
   }

   if default:
       cache.set_value(cache_key, frappe.as_json(result), expires_in_sec=6000)

   return result



# ============================================================================
# ASSIGNED PARCELS 
# ============================================================================
@frappe.whitelist()
def get_assigned_parcels(assigned, sections, municipality):
   
   values = json.loads(assigned) if assigned else []
   sections = json.loads(sections) if sections else []
   sections = [s.split(":")[1] for s in sections]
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
       fields=["name", "municipality", "region", "latitude", "longitude", "assigned"]
   )

   if not parcels_val:
       return []


   for parcel in parcels_val:
       parcel["assigned"] = parcel["assigned"].lower() if parcel["assigned"] else ""
       parcel["type"] = "assigned"
       parcel["value"] = parcel["assigned"]


   return parcels_val



# ============================================================================
# ECONOMIC PARCELS 
# ============================================================================
@frappe.whitelist()
def get_economic_parcels(economic, sections, municipality):
   
   economic = json.loads(economic) if economic else []
   sections = json.loads(sections) if sections else []
   sections = [s.split(":")[1] for s in sections]
   municipality = json.loads(municipality) if municipality else []

   if not sections:
       frappe.msgprint(_("Select Sections to see the Status of Parcel."))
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
       fields=["name", "municipality", "region", "latitude", "longitude", "is_absence_of_economic_activity"]
   )

   if not parcels_val:
       return []


   for parcel in parcels_val:
       activity = parcel.get("is_absence_of_economic_activity", "")
       parcel["economic"] = activity.lower() if activity else ""
       parcel["type"] = "economic"
       parcel["value"] = parcel["economic"]
       del parcel["is_absence_of_economic_activity"]

   return parcels_val



# ============================================================================
# ENTERPRISE MARKERS 
# ============================================================================
@frappe.whitelist()
def get_enterprise_markers(sections, municipality, status_ent=None, tax_payer=None):

   sections = json.loads(sections) if sections else []
   sections = [s.split(":")[1] for s in sections]
   municipality = json.loads(municipality) if municipality else []
   status_ent = json.loads(status_ent) if status_ent else []
   tax_payer = json.loads(tax_payer) if tax_payer else []


   if not sections:
       frappe.msgprint(_("Select Sections to see the Enterprise markers."))
       return []
   if not municipality:
       frappe.msgprint(_("Select Municipality to see the Enterprise markers."))
       return []


   # Build query with filters
   query = """
       SELECT
           cp.name,
           e.name as ent_name,
           cp.latitude,
           cp.longitude,
           e.status as status_ent,
           e.taxpayer_type as tax_payer,
           cp.cadastral_parcel_number
       FROM `tabCadastral Parcel` cp
       INNER JOIN `tabEnterprise` e ON cp.name = e.cadastral_parent
       WHERE cp.section IN %(sections)s
         AND cp.municipality IN %(municipality)s
   """


   params = {
       "sections": tuple(sections),
       "municipality": tuple(municipality)
   }


   # Add optional filters
   if status_ent:
       query += " AND e.status IN %(status_ent)s"
       params["status_ent"] = tuple(status_ent)


   if tax_payer:
       query += " AND e.taxpayer_type IN %(tax_payer)s"
       params["tax_payer"] = tuple(tax_payer)


   results = frappe.db.sql(query, params, as_dict=True)


   if not results:
       return []


   # Process results efficiently
   for row in results:
       if row.get("status_ent"):
           row["status_ent"] = row["status_ent"]
       if row.get("tax_payer"):
           row["tax_payer"] = row["tax_payer"]


   return results




# ============================================================================
# ENTERPRISE IDENTIFICATION MARKERS - NEW OPTIMIZED FUNCTION
# ============================================================================
@frappe.whitelist()
def get_enterprise_identification_markers(sections, municipality):
   """
   Get Enterprise Identification markers (Legal entity only)
   """
   sections = json.loads(sections) if sections else []
   sections = [s.split(":")[1] for s in sections]
   municipality = json.loads(municipality) if municipality else []


   if not sections:
       frappe.msgprint(_("Select Sections to see the Enterprise Identification markers."))
       return []
   if not municipality:
       frappe.msgprint(_("Select Municipality to see the Enterprise Identification markers."))
       return []


   # Query for Enterprise Identification with Legal entity filter
   query = """
       SELECT
           cp.name,
           ei.name as ent_idn_name,
           cp.latitude,
           cp.longitude,
           cp.cadastral_parcel_number
       FROM `tabCadastral Parcel` cp
       INNER JOIN `tabEnterprise Identification` ei ON cp.name = ei.cadastral_parent
       WHERE cp.section IN %(sections)s
         AND cp.municipality IN %(municipality)s
   """


   params = {
       "sections": tuple(sections),
       "municipality": tuple(municipality)
   }


   results = frappe.db.sql(query, params, as_dict=True)


   return results if results else []




# ============================================================================
# TAX PAYER - OPTIMIZED
# ============================================================================
@frappe.whitelist()
def get_tax_payer(tax_payer, sections, municipality):
   """Already optimized with single JOIN query"""
   sections = json.loads(sections) if sections else []
   sections = [s.split(":")[1] for s in sections]
   tax_payer = json.loads(tax_payer) if tax_payer else []
   municipality = json.loads(municipality) if municipality else []


   if not sections:
       frappe.msgprint(_("Select Sections to see the Status of Parcel."))
       return []
   if not municipality:
       frappe.msgprint(_("Select Municipality to see the Economic activity census surveys."))
       return []


   if not tax_payer:
       return []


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
   """, {
       "sections": tuple(sections),
       "municipality": tuple(municipality),
       "taxpayer_type": tuple(tax_payer)
   }, as_dict=True)


   if not parcels:
       return []


   # Process efficiently without DataFrame
   for parcel in parcels:
       taxpayer = parcel.get("taxpayer_type", "")
       parcel["tax_payer"] = taxpayer.lower() if taxpayer else ""
       parcel["type"] = "tax_payer"
       parcel["value"] = parcel["tax_payer"]
       del parcel["taxpayer_type"]


   return parcels


# ============================================================================
# GET ENTERPRISE OR ENTERPRISE IDENTIFICATION DETAILS - NEW FUNCTION
# ============================================================================
@frappe.whitelist()
def get_marker_details(entity_name, entity_type):
    """
    Get detailed information for Enterprise or Enterprise Identification
    Args:
        entity_name: Name of the Enterprise or Enterprise Identification
        entity_type: Either "Enterprise" or "Enterprise Identification"
    Returns:
        Dictionary with detailed information
    """
    try:
        if entity_type == "Enterprise":
            # Fetch Enterprise details with related information
            enterprise = frappe.get_doc("Enterprise", entity_name)

            # Get cadastral parcel info
            parcel_info = frappe.db.get_value(
                "Cadastral Parcel",
                enterprise.cadastral_parent,
                ["municipality", "section","said", "region","cadastral_parcel","cadastral_parcel_address"],
                as_dict=True
            ) if enterprise.cadastral_parent else {}

            # Fetch the label for tax regime using the tax_regime code
            if enterprise.tax_regime:
                tax_regime_label = frappe.db.get_value(
                    "Enterprise Tax Regime",
                    {"name": enterprise.tax_regime},
                    "libelle_regime"
                )
                tax_regime = tax_regime_label if tax_regime_label else enterprise.tax_regime
            else:
                tax_regime = ""

            # Fetch the label for main activity using the main_activity code
            if enterprise.main_activity:
                main_activity_label = frappe.db.get_value(
                    "Enterprise Main Activity",
                    {"name": enterprise.main_activity},
                    "libel"
                )
                main_activity = main_activity_label if main_activity_label else enterprise.main_activity
            else:
                main_activity = ""

            return {
                "success": True,
                "type": "Enterprise",
                "data": {
                    "name": enterprise.name,
                    "name_or_business_name": enterprise.name_or_business_name or "",
                    "taxpayer_type": enterprise.taxpayer_type or "",
                    "status": enterprise.status or "",
                    "ncc_tan": enterprise.ncc_tan or "",
                    "ncc_taxpayer_account_number": enterprise.ncc_taxpayer_account_number or "",
                    "postal_address": enterprise.postal_address or "",
                    "date_and_time_of_the_inspection": enterprise.date_and_time_of_the_inspection or "",
                    "said": parcel_info.get("said", ""),
                    "cadastral_parent": enterprise.cadastral_parent or "",
                    "cadastral_parcel": parcel_info.get("cadastral_parcel", ""),
                    "start_of_activity": str(enterprise.start_of_activity) if enterprise.start_of_activity else "",
                    "main_activity": main_activity,
                    "activity_type": enterprise.activity_type or "",
                    "turnover": enterprise.turnover or "",
                    "tax_regime": tax_regime,
                    "latitude": enterprise.latitude or "",
                    "longitude": enterprise.longitude or "",
                    "region": parcel_info.get("region", ""),
                    "municipality": parcel_info.get("municipality", ""),
                    "cadastral_parcel_address": parcel_info.get("cadastral_parcel_address", ""),
                }
            }

        elif entity_type == "Enterprise Identification":
            # Fetch Enterprise Identification details
            ent_idn = frappe.get_doc("Enterprise Identification", entity_name)

            # Get cadastral parcel info
            parcel_info = frappe.db.get_value(
                "Cadastral Parcel",
                ent_idn.cadastral_parent,
                ["municipality", "section","region","said","cadastral_parcel_address","cadastral_parcel"],
                as_dict=True
            ) if ent_idn.cadastral_parent else {}

            return {
                "success": True,
                "type": "Enterprise Identification",
                "data": {
                    "name": ent_idn.name,
                    "status": ent_idn.status or "",
                    "company_address": ent_idn.company_address or "",
                    "date_and_time_of_the_appointment": ent_idn.date_and_time_of_the_appointment or "",
                    "said": parcel_info.get("said", ""),
                    "cadastral_parent": ent_idn.cadastral_parent or "",
                    "cadastral_parcel": parcel_info.get("cadastral_parcel", ""),
                    "converted_to_enterprise": ent_idn.converted_to_enterprise or "",
                    "name_or_trade_name": ent_idn.name_or_trade_name or "",
                    "geographical_location": ent_idn.geographical_location or "",
                    "type_of_land": ent_idn.type_of_land or "",
                    "investigator_name": ent_idn.investigator_name or "",
                    "latitude": ent_idn.latitude or "",
                    "longitude": ent_idn.longitude or "",
                    "region": parcel_info.get("region", ""),
                    "municipality": parcel_info.get("municipality", ""),
                    "cadastral_parcel_address": parcel_info.get("cadastral_parcel_address", ""),
                }
            }

        else:
            return {
                "success": False,
                "error": "Invalid entity type"
            }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Marker Details Error")
        return {
            "success": False,
            "error": str(e)
        }


# ============================================================================
# ENTERPRISE STATUS PARCELS - OPTIMIZED
# ============================================================================
@frappe.whitelist()
def get_enetrprise_status_parcels(status_ent, sections, municipality):
   """Already optimized with single JOIN query"""
   sections = json.loads(sections) if sections else []
   sections = [s.split(":")[1] for s in sections]
   status_ent = json.loads(status_ent) if status_ent else []
   municipality = json.loads(municipality) if municipality else []


   if not sections:
       frappe.msgprint(_("Select Sections to see the Status of Parcel."))
       return []
   if not municipality:
       frappe.msgprint(_("Select Municipality to see the Economic activity census surveys."))
       return []


   if not status_ent:
       return []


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
   """, {
       "sections": tuple(sections),
       "municipality": tuple(municipality),
       "status_ent": tuple(status_ent)
   }, as_dict=True)


   if not parcels:
       return []


   # Process efficiently without DataFrame
   for parcel in parcels:
       status = parcel.get("status_ent", "")
       parcel["status_ent"] = status.lower() if status else ""
       parcel["type"] = "status_ent"
       parcel["value"] = parcel["status_ent"]


   return parcels



