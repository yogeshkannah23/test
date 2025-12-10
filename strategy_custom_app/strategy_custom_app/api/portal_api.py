import frappe
import pandas as pd
import json

@frappe.whitelist()
def get_sections_by_region(region=None, municipality=None):
    frappe.flags.ignore_csrf = True 
    sections = frappe.db.sql(f"""
       SELECT distinct section from `tabCadastral Parcel`
        where region = '{region}'
        and municipality = '{municipality}'
        """, as_dict=True)
    
    return {"data": [data['section'] for data in sections if data['section']]}


@frappe.whitelist()
def get_lots_by_region(region=None, municipality=None):
    frappe.flags.ignore_csrf = True
    
    sections = frappe.request.args.getlist("section")

    query = """
        SELECT DISTINCT lots
        FROM `tabCadastral Parcel`
        WHERE region = %s
        AND municipality = %s
    """
    values = [region, municipality]

    if sections and "ALL" not in sections:
        query += " AND section IN (%s)" % ", ".join(["%s"] * len(sections))
        values.extend(sections)

    rows = frappe.db.sql(query, values, as_dict=True)
    return {"data": [r["lots"] for r in rows if r["lots"]]}



@frappe.whitelist()
def get_ilots_by_region(region=None, municipality=None):
    frappe.flags.ignore_csrf = True

    sections = frappe.request.args.getlist("section")
    lots = frappe.request.args.getlist("lot")

    if "ALL" in sections:
        sections = []
    if "ALL" in lots:
        lots = []

    query = """
        SELECT DISTINCT ilots
        FROM `tabCadastral Parcel`
        WHERE region = %s
        AND municipality = %s
    """

    values = [region, municipality]

    if sections:
        query += " AND section IN (%s)" % ", ".join(["%s"] * len(sections))
        values.extend(sections)

    if lots:
        query += " AND lots IN (%s)" % ", ".join(["%s"] * len(lots))
        values.extend(lots)

    rows = frappe.db.sql(query, values, as_dict=True)

    return {"data": [r["ilots"] for r in rows if r["ilots"]]}

@frappe.whitelist()
def get_said_by_region():
    conditions = []
    values = {}
    filters = frappe.local.form_dict

        # Build WHERE conditions
    if filters.get("region"):
        conditions.append("region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipality"):
        conditions.append("municipality = %(municipality)s")
        values["municipality"] = filters.get("municipality")

    if filters.get("section"):
        conditions.append("section = %(section)s")
        values["section"] = filters.get("section")

    if filters.get("lot"):
        conditions.append("lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot") and isinstance(filters.get("ilot"), list):
        ilots = tuple(filters["ilot"])
        if ilots:
            conditions.append("ilots IN %(ilots)s")
            values["ilots"] = ilots
    elif filters.get("ilot"):
        conditions.append("ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    where_clause = " AND ".join(conditions) if conditions else "1=1"
    
    query = f"""
       SELECT distinct said from `tabCadastral Parcel`
        where  {where_clause}
        """
    saids = frappe.db.sql(query, values, as_dict=True)
    
    return {"data": [data['said'] for data in saids if data['said']]}

@frappe.whitelist()
def get_cadastral_parcels(filters=None, page=1, page_size=20):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    page = int(page)
    page_size = int(page_size)
    offset = (page - 1) * page_size

    conditions = []
    values = {}

    # ------- BUILD FILTER CONDITIONS -------
    if filters.get("region"):
        conditions.append("region = %(region)s")
        values["region"] = filters["region"]

    if filters.get("municipalities"):
        conditions.append("municipality = %(municipality)s")
        values["municipality"] = filters["municipalities"]

    # Handle sections filter: Ignore if "ALL"
    if filters.get("sections") and filters["sections"] != "ALL":
        if isinstance(filters["sections"], list):
            sections = tuple(filters["sections"])
            conditions.append("section IN %(sections)s")
            values["sections"] = sections
        else:
            conditions.append("section = %(sections)s")
            values["sections"] = filters["sections"]

    # Handle lot filter: Ignore if "ALL"
    if filters.get("lot") and filters["lot"] != "ALL":
        if isinstance(filters["lot"], list):
            lots = tuple(filters["lot"])
            conditions.append("lots IN %(lot)s")
            values["lot"] = lots
        else:
            conditions.append("lots = %(lot)s")
            values["lot"] = filters["lot"]

    # Handle ilot filter: Ignore if "ALL"
    if filters.get("ilot") and filters["ilot"] != "ALL":
        if isinstance(filters["ilot"], list):
            ilots = tuple(filters["ilot"])
            conditions.append("ilots IN %(ilot)s")
            values["ilot"] = ilots
        else:
            conditions.append("ilots = %(ilot)s")
            values["ilot"] = filters["ilot"]

    # Handle other filters
    if filters.get("said"):
        conditions.append("said = %(said)s")
        values["said"] = filters["said"]

    if filters.get("creationStartDate") and filters.get("creationEndDate"):
        conditions.append("creation BETWEEN %(creation_start)s AND %(creation_end)s")
        values["creation_start"] = filters["creationStartDate"]
        values["creation_end"] = filters["creationEndDate"]

    if filters.get("modificationStartDate") and filters.get("modificationEndDate"):
        conditions.append("modified BETWEEN %(modification_start)s AND %(modification_end)s")
        values["modification_start"] = filters["modificationStartDate"]
        values["modification_end"] = filters["modificationEndDate"]

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # ---- Query total count ----
    total = frappe.db.sql(
        f"""SELECT COUNT(*) AS total
            FROM `tabCadastral Parcel`
            WHERE {where_clause}""",
        values,
        as_dict=True,
    )[0].total

    # ---- Query paginated data ----
    parcels = frappe.db.sql(
        f"""
        SELECT 
            name, status, section, cadastral_parcel,
            cadastral_parcel_address, region, municipality,
            said, is_absence_of_economic_activity, ilots
        FROM `tabCadastral Parcel`
        WHERE {where_clause}
        LIMIT {page_size} OFFSET {offset}
        """,
        values,
        as_dict=True,
    )

    if not parcels:
        return {
            "data": [],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": -(-total // page_size),
        }

    parcel_ids = [p["name"] for p in parcels]

    id_tuple = tuple(parcel_ids)

    # ---- Join with related data ----
    combined = frappe.db.sql(
        """
        SELECT 
            cp.name AS parcel_id,
            COUNT(DISTINCT ent.name) AS total_number_of_audits,
            COUNT(DISTINCT idn.name) AS total_number_of_identification_investigations
        FROM `tabCadastral Parcel` cp
        LEFT JOIN `tabEnterprise` ent
            ON ent.cadastral_parent = cp.name
        LEFT JOIN `tabEnterprise Identification` idn
            ON idn.cadastral_parent = cp.name
        WHERE cp.name IN %(ids)s
        GROUP BY cp.name
        """,
        {"ids": id_tuple},
        as_dict=True,
    )

    combined_map = {
        row["parcel_id"]: row for row in combined
    }

    for row in parcels:
        cid = row["name"]

        stats = combined_map.get(cid, {
            "total_number_of_audits": 0,
            "total_number_of_identification_investigations": 0
        })

        row["is_absence"] = row.pop("is_absence_of_economic_activity")
        row["total_number_of_audits"] = stats["total_number_of_audits"]
        row["total_number_of_identification_investigations"] = stats["total_number_of_identification_investigations"]

        # Safely handle 'ilots' if the column is missing in the row
        row["ilots"] = row.get("ilots", [])

    return {
        "data": parcels,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": -(-total // page_size),
    }


@frappe.whitelist()
def get_enterprise(filters=None, page=1, page_size=20):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    page = int(page)
    page_size = int(page_size)

    offset = (page - 1) * page_size

    conditions = []
    values = {}

    # Build WHERE conditions
    if filters.get("region"):
        conditions.append("tcp.region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipalities"):
        conditions.append("tcp.municipality = %(municipality)s")
        values["municipality"] = filters.get("municipalities")

    if filters.get("sections") and isinstance(filters.get("sections"), list):
        sections = tuple(filters["sections"])
        if sections:
            conditions.append("tcp.section IN %(sections)s")
            values["sections"] = sections
    elif filters.get("sections"):
        conditions.append("tcp.section = %(sections)s")
        values["sections"] = filters.get("sections")

    if filters.get("lot") and isinstance(filters.get("lot"), list):
        lots = tuple(filters["lot"])
        if lots:
            conditions.append("tcp.lots IN %(lots)s")
            values["lots"] = lots
    elif filters.get("lot"):
        conditions.append("tcp.lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot") and isinstance(filters.get("ilot"), list):
        ilots = tuple(filters["ilot"])
        if ilots:
            conditions.append("tcp.ilots IN %(ilots)s")
            values["ilots"] = ilots
    elif filters.get("ilot"):
        conditions.append("tcp.ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    if filters.get("legalForm"):
        conditions.append("te.legal_form = %(legalForm)s")
        values["legalForm"] = filters.get("legalForm")
    
    if filters.get("companyName"):
        conditions.append("te.name_or_business_name = %(companyName)s")
        values["companyName"] = filters.get("companyName")

    if filters.get("mainActivity"):
        conditions.append("tma.libel = %(mainActivity)s")
        values["mainActivity"] = filters.get("mainActivity")

    if filters.get("sectors") and isinstance(filters.get("sectors"), list):
        sectors = tuple(filters["sectors"])

        if sectors:
            conditions.append("te.activity_type IN %(sectors)s")
            values["sectors"] = sectors
    
    if filters.get("status") and isinstance(filters.get("status"), list):
        status = tuple(filters["status"])

        if status:
            conditions.append("te.status IN %(status)s")
            values["status"] = status
        
    if filters.get("creationStartDate") and filters.get("creationEndDate"):
        conditions.append("te.creation BETWEEN %(creation_start)s AND %(creation_end)s")
        values["creation_start"] = filters.get("creationStartDate")
        values["creation_end"] = filters.get("creationEndDate")

    if filters.get("modificationStartDate") and filters.get("modificationEndDate"):
        conditions.append("te.modification BETWEEN %(modification_start)s AND %(modification_end)s")
        values["modification_start"] = filters.get("modificationStartDate")
        values["modification_end"] = filters.get("modificationEndDate")


    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # # ---- Query total count ----
    total_query = f"""
        select COUNT(*) AS total from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        WHERE {where_clause}
    """
    total = frappe.db.sql(total_query, values, as_dict=True)[0].total

    # ---- Query paginated data ----
    data_query = f"""
        select te.name, te.status, tcp.section, tcp.cadastral_parcel,
        tcp.cadastral_parcel_address, tcp.region, tcp.municipality, tcp.said from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        join `tabEnterprise Main Activity` tma on tma.name = te.main_activity 
        WHERE {where_clause}
        LIMIT {page_size} OFFSET {offset}
    """

    data = frappe.db.sql(data_query, values, as_dict=True)

    return {
        "data": data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": -(-total // page_size)  
    }


@frappe.whitelist()
def get_parcel_details():
    filters = frappe.local.form_dict
    if filters.get('parcel_id'):    
        data = frappe.db.sql(f"""
            SELECT 
                tcp.*,
                COUNT(DISTINCT te.name) AS enterprise_count,
                COUNT(DISTINCT ti.name) AS enterprise_identification_count
            FROM `tabCadastral Parcel` tcp
            LEFT JOIN `tabEnterprise` te
                ON tcp.name = te.cadastral_parent
            LEFT JOIN `tabEnterprise Identification` ti
                ON tcp.name = ti.cadastral_parent
            where tcp.name = '{filters.get('parcel_id')}' 
            GROUP BY tcp.name
        """, as_dict=True)

        return data[0] if data else []
    return None


@frappe.whitelist()
def get_attached_files():
    filters = frappe.local.form_dict
    if filters.get('parcel_id'):    
        data = frappe.db.sql(f"""
             SELECT file_name,file_type, is_private, file_url
            FROM `tabFile`
            WHERE attached_to_doctype = 'Cadastral Parcel'
            AND attached_to_name = '{filters.get('parcel_id')}' 
        """, as_dict=True)
        
        return data if data else []
    
    if filters.get('enterprise_id'):    
        data = frappe.db.sql(f"""
             SELECT file_name,file_type, is_private, file_url
            FROM `tabFile`
            WHERE attached_to_doctype = 'Enterprise'
            AND attached_to_name = '{filters.get('enterprise_id')}' 
        """, as_dict=True)
        
        return data if data else []
    return None


@frappe.whitelist()
def get_legal_form(filters=None):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    conditions = []
    values = {}

    # Build WHERE conditions
    if filters.get("region"):
        conditions.append("tcp.region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipalities"):
        conditions.append("tcp.municipality = %(municipality)s")
        values["municipality"] = filters.get("municipalities")

    if filters.get("sections") and isinstance(filters.get("sections"), list):
        sections = tuple(filters["sections"])
        if sections:
            conditions.append("tcp.section IN %(sections)s")
            values["sections"] = sections
    elif filters.get("sections"):
        conditions.append("tcp.section = %(sections)s")
        values["sections"] = filters.get("sections")

    if filters.get("lot") and isinstance(filters.get("lot"), list):
        lots = tuple(filters["lot"])
        if lots:
            conditions.append("tcp.lots IN %(lots)s")
            values["lots"] = lots
    elif filters.get("lot"):
        conditions.append("tcp.lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot") and isinstance(filters.get("ilot"), list):
        ilots = tuple(filters["ilot"])
        if ilots:
            conditions.append("tcp.ilots IN %(ilots)s")
            values["ilots"] = ilots
    elif filters.get("ilot"):
        conditions.append("tcp.ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    if filters.get("sectors") and isinstance(filters.get("sectors"), list):
        sectors = tuple(filters["sectors"])

        if sectors:
            conditions.append("te.activity_type IN %(sectors)s")
            values["sectors"] = sectors
        
    if filters.get("creationStartDate") and filters.get("creationEndDate"):
        conditions.append("te.creation BETWEEN %(creation_start)s AND %(creation_end)s")
        values["creation_start"] = filters.get("creationStartDate")
        values["creation_end"] = filters.get("creationEndDate")

    if filters.get("modificationStartDate") and filters.get("modificationEndDate"):
        conditions.append("te.modification BETWEEN %(modification_start)s AND %(modification_end)s")
        values["modification_start"] = filters.get("modificationStartDate")
        values["modification_end"] = filters.get("modificationEndDate")


    where_clause = " AND ".join(conditions) if conditions else "1=1"


    # ---- Query paginated data ----
    legal_form = f"""
        select Distinct te.legal_form from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        WHERE {where_clause}
    """

    legal_form = frappe.db.sql(legal_form, values, as_dict=True)

    return {
        "legal_form": [form.get('legal_form') for form in legal_form]
    }

@frappe.whitelist()
def get_main_activity(filters=None):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    conditions = []
    values = {}

    # Build WHERE conditions
    if filters.get("region"):
        conditions.append("tcp.region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipalities"):
        conditions.append("tcp.municipality = %(municipality)s")
        values["municipality"] = filters.get("municipalities")

    if filters.get("sections") and isinstance(filters.get("sections"), list):
        sections = tuple(filters["sections"])
        if sections:
            conditions.append("tcp.section IN %(sections)s")
            values["sections"] = sections
    elif filters.get("sections"):
        conditions.append("tcp.section = %(sections)s")
        values["sections"] = filters.get("sections")

    if filters.get("lot") and isinstance(filters.get("lot"), list):
        lots = tuple(filters["lot"])
        if lots:
            conditions.append("tcp.lots IN %(lots)s")
            values["lots"] = lots
    elif filters.get("lot"):
        conditions.append("tcp.lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot") and isinstance(filters.get("ilot"), list):
        ilots = tuple(filters["ilot"])
        if ilots:
            conditions.append("tcp.ilots IN %(ilots)s")
            values["ilots"] = ilots
    elif filters.get("ilot"):
        conditions.append("tcp.ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    if filters.get("sectors") and isinstance(filters.get("sectors"), list):
        sectors = tuple(filters["sectors"])

        if sectors:
            conditions.append("te.activity_type IN %(sectors)s")
            values["sectors"] = sectors
        
    if filters.get("creationStartDate") and filters.get("creationEndDate"):
        conditions.append("te.creation BETWEEN %(creation_start)s AND %(creation_end)s")
        values["creation_start"] = filters.get("creationStartDate")
        values["creation_end"] = filters.get("creationEndDate")

    if filters.get("modificationStartDate") and filters.get("modificationEndDate"):
        conditions.append("te.modification BETWEEN %(modification_start)s AND %(modification_end)s")
        values["modification_start"] = filters.get("modificationStartDate")
        values["modification_end"] = filters.get("modificationEndDate")


    where_clause = " AND ".join(conditions) if conditions else "1=1"


    main_activity = f"""
        select Distinct tma.libel from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        join `tabEnterprise Main Activity` tma on tma.name = te.main_activity
        WHERE {where_clause}
    """
    main_activity = frappe.db.sql(main_activity, values, as_dict=True)
    return {
        "main_activity":  [form.get('libel') for form in main_activity]
    }


@frappe.whitelist()
def get_name_or_business_name(filters=None):
    frappe.flags.ignore_csrf = True
    import json

    # Parse JSON if needed
    if isinstance(filters, str):
        filters = json.loads(filters)

    filters = filters or {}

    conditions = []
    values = {}

    # Build WHERE conditions
    if filters.get("region"):
        conditions.append("tcp.region = %(region)s")
        values["region"] = filters.get("region")

    if filters.get("municipalities"):
        conditions.append("tcp.municipality = %(municipality)s")
        values["municipality"] = filters.get("municipalities")

    if filters.get("sections") and isinstance(filters.get("sections"), list):
        sections = tuple(filters["sections"])
        if sections:
            conditions.append("tcp.section IN %(sections)s")
            values["sections"] = sections
    elif filters.get("sections"):
        conditions.append("tcp.section = %(sections)s")
        values["sections"] = filters.get("sections")

    if filters.get("lot") and isinstance(filters.get("lot"), list):
        lots = tuple(filters["lot"])
        if lots:
            conditions.append("tcp.lots IN %(lots)s")
            values["lots"] = lots
    elif filters.get("lot"):
        conditions.append("tcp.lots = %(lots)s")
        values["lots"] = filters.get("lot")

    if filters.get("ilot") and isinstance(filters.get("ilot"), list):
        ilots = tuple(filters["ilot"])
        if ilots:
            conditions.append("tcp.ilots IN %(ilots)s")
            values["ilots"] = ilots
    elif filters.get("ilot"):
        conditions.append("tcp.ilots = %(ilots)s")
        values["ilots"] = filters.get("ilot")

    if filters.get("sectors") and isinstance(filters.get("sectors"), list):
        sectors = tuple(filters["sectors"])

        if sectors:
            conditions.append("te.activity_type IN %(sectors)s")
            values["sectors"] = sectors
        
    if filters.get("creationStartDate") and filters.get("creationEndDate"):
        conditions.append("te.creation BETWEEN %(creation_start)s AND %(creation_end)s")
        values["creation_start"] = filters.get("creationStartDate")
        values["creation_end"] = filters.get("creationEndDate")

    if filters.get("modificationStartDate") and filters.get("modificationEndDate"):
        conditions.append("te.modification BETWEEN %(modification_start)s AND %(modification_end)s")
        values["modification_start"] = filters.get("modificationStartDate")
        values["modification_end"] = filters.get("modificationEndDate")


    where_clause = " AND ".join(conditions) if conditions else "1=1"

    name_or_business_name = f"""
        select Distinct te.name_or_business_name from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        WHERE {where_clause}
    """
    name_or_business_name = frappe.db.sql(name_or_business_name, values, as_dict=True)

    return {
        "name_or_business_name": [form.get('name_or_business_name') for form in name_or_business_name]
    }

@frappe.whitelist()
def get_enterprise_details():
    filters = frappe.local.form_dict
    if filters.get('enterprise_id'):    
        data = frappe.db.sql(f"""
            SELECT 
                *
            FROM `tabEnterprise` te 
            where te.name = '{filters.get('enterprise_id')}'
        """, as_dict=True)

        return data[0] if data else []
    return None


@frappe.whitelist()
def get_linked_enterprise_of_cp(filters):
    enterprises = f"""
        select te.date_and_time_of_the_inspection,te.name_or_business_name,tma.libel, te.name, te.status from `tabCadastral Parcel` tcp 
        join tabEnterprise te on tcp.name = te.cadastral_parent
        join `tabEnterprise Main Activity` tma on tma.name = te.main_activity
        WHERE tcp.name = '{filters}'
    """

    enterprises = frappe.db.sql(enterprises, as_dict=True)
    return enterprises


@frappe.whitelist()
def get_linked_enterprise_identification_of_cp(filters):
    enterprise_identifications = frappe.db.sql(f"""
            SELECT 
                ti.name_or_trade_name,
                ti.date_and_time_of_the_appointment,
                ti.survey_admin__check_carried_out_time
            FROM `tabCadastral Parcel` tcp
            JOIN `tabEnterprise Identification` ti
                ON tcp.name = ti.cadastral_parent
            where tcp.name = '{filters}' 
        """, as_dict=True)

    return enterprise_identifications

@frappe.whitelist()
def get_user_language(username):
    if not username:
        return None

    user = frappe.db.get_value("User", {"username": username}, "language")
    return user or None


@frappe.whitelist()
def get_enterprise_markers(parcel_id=None):

    if not parcel_id:
        frappe.msgprint(_("Please select a Cadastral Parcel."))
        return []

    try:
        parcel_id = json.loads(parcel_id)
    except:
        pass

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
        WHERE cp.name = %(parcel)s
    """

    results = frappe.db.sql(query, {"parcel": parcel_id}, as_dict=True)

    return results or []


@frappe.whitelist()
def get_enterprise_identification_markers(parcel_id=None):
    """
    Get Enterprise Identification markers for a specific cadastral parcel
    """

    if not parcel_id:
        frappe.msgprint(_("Please select a Cadastral Parcel."))
        return []

    # If parcel_id comes as JSON, decode it
    try:
        parcel_id = json.loads(parcel_id)
    except:
        pass

    query = """
        SELECT
            cp.name,
            ei.name as ent_idn_name,
            ei.status,
            cp.latitude,
            cp.longitude,
            cp.cadastral_parcel_number
        FROM `tabCadastral Parcel` cp
        INNER JOIN `tabEnterprise Identification` ei ON cp.name = ei.cadastral_parent
        WHERE cp.name = %(parcel_id)s
    """

    results = frappe.db.sql(query, {"parcel_id": parcel_id}, as_dict=True)

    return results or []
